"""
AHMU 仿真器 - FastAPI 主应用
B/S架构后端入口, 负责启动所有服务模块
"""
import os
import sys
import asyncio
import json
from datetime import datetime
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from loguru import logger

from app.config import HOST, PORT, DEBUG, RELOAD, WS_PATH, BASE_DIR
from app.core.logger import setup_logging
from app.core.websocket_manager import ws_manager
from app.core.arinc_mock import hardware
from app.core.icd_parser import icd_parser
from app.core.shared_memory import shm_channel
from app.database import init_database
from app.api.routes import router as api_router

# Windows 上显式使用 SelectorEventLoop, 与 Linux 默认一致, 规避 Proactor
# 与裸 socket/select 系 API 的兼容差异。
# 注意: 各服务 UDP 收发已改用 loop.run_in_executor() (Python 3.8 移除了
# loop.sock_recvfrom/sock_sendto), 此处 policy 设置为兼容性兜底。
# start.py 走 run_server.py 启动, 已在 uvicorn 前设置; 此处兜底覆盖
# 直接运行 `python -m app.main` 的场景。
if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期: 启动与关闭"""
    # ==================== 启动 ====================
    setup_logging()
    logger.info("=" * 60)
    logger.info("AHMU 仿真器启动中...")
    logger.info("=" * 60)

    # 1. 初始化数据库
    init_database()
    logger.info("数据库已初始化 (SQLite + WAL)")

    # 2. 初始化硬件接口 (Mock)
    await hardware.initialize()

    # 3. 加载ICD数据 (优先从快照加载, 无快照则保持空态由用户手动导入)
    if icd_parser.load_cache():
        logger.info("ICD快照加载成功, 跳过重复解析")
    else:
        logger.info("无 ICD 快照, 保持空态 (用户可通过 ICD 管理页导入)")

    # 4. 初始化共享内存
    shm_channel.initialize()

    # 5. 启动业务服务
    from app.services.fault_diagnosis import fault_service
    from app.services.fault_history import fault_history_service
    from app.services.param_monitor import param_service
    from app.services.config_management import config_service
    from app.services.startup_test import startup_test_service
    from app.services.data_load import data_load_service
    from app.services.maintenance_mode import maintenance_service
    from app.services.lifecycle import lifecycle_service
    from app.services.acars import acars_service
    from app.services.print_mgr import print_service
    from app.services.engine_trim import engine_trim_service
    from app.services.nvm_reset import nvm_reset_service
    from app.services.nvm_download import nvm_download_service
    from app.services.aircraft_status import aircraft_status_service
    from app.services.comm_security import comm_security_service
    from app.services.equip_status import equip_status_service

    await fault_service.start()
    await fault_history_service.start()
    await param_service.start()
    # 启动 AFDX/A664 参数监控接收通道 (UDP 监听 + ICD 信号解码)
    from app.services.afdx_receiver import afdx_receiver
    afdx_receiver.start(loop=asyncio.get_running_loop())
    await config_service.start()
    await startup_test_service.start()
    await data_load_service.start()
    await maintenance_service.start()
    # 启动维护模式 UDP 接收器 (监听 Aircraft_Status_Msg 端口 34896)
    from app.services.maintenance_rx import maintenance_rx
    maintenance_rx.start_udp_receiver()
    await lifecycle_service.start()
    # 启动生命周期 UDP 接收器 (监听飞控模块 FCS_OutputData_TO_OMS_BLK_5 端口 31696)
    lifecycle_service.start_udp_receiver()
    await acars_service.start()
    await print_service.start()
    await engine_trim_service.start()
    await nvm_reset_service.start()
    await nvm_download_service.start()
    await aircraft_status_service.start()
    await comm_security_service.start()
    await equip_status_service.start()

    logger.info("=" * 60)
    logger.info("AHMU 仿真器启动完成!")
    logger.info(f"  服务地址: http://{HOST}:{PORT}")
    logger.info(f"  API文档: http://{HOST}:{PORT}/docs")
    logger.info(f"  WebSocket: ws://{HOST}:{PORT}{WS_PATH}")
    logger.info("=" * 60)

    yield

    # ==================== 关闭 ====================
    logger.info("AHMU 仿真器关闭中...")

    await fault_service.stop()
    await fault_history_service.stop()
    await param_service.stop()
    from app.services.afdx_receiver import afdx_receiver
    afdx_receiver.stop()
    await config_service.stop()
    await startup_test_service.stop()
    await data_load_service.stop()
    await maintenance_service.stop()
    from app.services.maintenance_rx import maintenance_rx
    maintenance_rx.stop_udp_receiver()
    await lifecycle_service.stop()
    lifecycle_service.stop_udp_receiver()
    await acars_service.stop()
    await print_service.stop()
    await engine_trim_service.stop()
    await nvm_reset_service.stop()
    await nvm_download_service.stop()
    await aircraft_status_service.stop()
    await comm_security_service.stop()
    await equip_status_service.stop()

    await hardware.shutdown()
    shm_channel.close()

    logger.info("AHMU 仿真器已关闭")


# 创建FastAPI应用
app = FastAPI(
    title="AHMU 仿真器",
    description="AHMU仿真器 B/S架构 - Python后端 (Windows本地测试版)",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS配置 (允许前端开发服务器跨域)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册API路由
app.include_router(api_router)


# ==================== 维护模式权限校验 ====================

# 维护模式下允许访问的 API 前缀 (对应 5 个维护功能 + 打印 + 系统端点 + 登录)
MAINTENANCE_ALLOWED_API_PREFIXES = (
    "/api/v1/system",        # 系统 (模式查询/切换/信号)
    "/api/v1/auth",          # 登录
    "/api/v1/maintenance",   # 维护模式控制 (接收飞机状态消息, 需始终可用以支持退出维护模式)
    "/api/v1/groundtest",    # 启动测试
    "/api/v1/dataload",      # 数据加载
    "/api/v1/nvm-reset",     # 数据重置
    "/api/v1/nvm-download",  # 数据下载
    "/api/v1/lifecycle",     # 生命周期
    "/api/v1/print",         # 打印管理 (维护模式下需查看打印任务/提交打印结果)
)


@app.middleware("http")
async def maintenance_mode_guard(request: Request, call_next):
    """维护模式权限校验中间件:
    维护模式下仅放行启动测试/数据加载/数据重置/数据下载/生命周期相关 API,
    其余功能 API 返回 403, 杜绝"仅隐藏前端入口但可直接调用后端接口"的绕过。
    """
    path = request.url.path
    if path.startswith("/api/v1"):
        from app.services.maintenance_mode import maintenance_service
        if maintenance_service.current_mode == "maintenance":
            if not any(path.startswith(p) for p in MAINTENANCE_ALLOWED_API_PREFIXES):
                return JSONResponse(
                    status_code=403,
                    content={
                        "status": "error",
                        "code": "maintenance_mode_restricted",
                        "message": "维护模式下仅可执行启动测试、数据加载、数据重置、数据下载、生命周期相关功能",
                    },
                )
    return await call_next(request)


# ==================== WebSocket端点 ====================

@app.websocket(WS_PATH)
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket实时推送通道"""
    connected = await ws_manager.connect(websocket)
    if not connected:
        return

    try:
        while True:
            # 接收前端消息
            data = await websocket.receive_json()
            msg_type = data.get("type", "")

            if msg_type == "ping":
                await ws_manager.send_to(websocket, "pong", {"timestamp": datetime.utcnow().isoformat()})

            elif msg_type == "subscribe":
                # 订阅特定事件
                event = data.get("event", "")
                logger.info(f"客户端订阅事件: {event}")

            elif msg_type == "command":
                # 处理前端命令
                command = data.get("command", "")
                logger.info(f"收到命令: {command}")

    except WebSocketDisconnect:
        ws_manager.disconnect(websocket)
    except Exception as e:
        logger.error(f"WebSocket异常: {e}")
        ws_manager.disconnect(websocket)


# ==================== 静态文件与前端 ====================

# 前端构建产物目录
frontend_dist = BASE_DIR.parent / "frontend" / "dist"

# 始终挂载assets (如果存在)
if (frontend_dist / "assets").exists():
    app.mount("/assets", StaticFiles(directory=str(frontend_dist / "assets")), name="assets")

@app.get("/")
async def serve_root():
    """根路径返回前端index.html"""
    index_path = frontend_dist / "index.html"
    if index_path.exists():
        # index.html 不缓存: 确保每次刷新都能取到最新构建 (assets 为 hash 文件名可长期缓存)
        return FileResponse(str(index_path), headers={"Cache-Control": "no-cache"})
    return HTMLResponse("<h1>AHMU Simulator Backend</h1><p>Frontend not built. Run: cd frontend && npm run build</p>")

@app.get("/{full_path:path}")
async def serve_frontend(full_path: str):
    """SPA前端路由 - 所有非API路径返回index.html"""
    if full_path.startswith(("api", "docs", "ws", "openapi", "redoc", "assets")):
        return HTMLResponse("Not Found", status_code=404)
    index_path = frontend_dist / "index.html"
    if index_path.exists():
        return FileResponse(str(index_path), headers={"Cache-Control": "no-cache"})
    return HTMLResponse("Not Found", status_code=404)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host=HOST,
        port=PORT,
        reload=RELOAD,
        log_level="info",
    )
