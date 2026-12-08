# AGENTS.md — AHMU 仿真器

> 本文件是项目说明书，供 AI 编码助手（及新成员）快速了解项目全貌、约定与边界。修改代码前请先阅读本文档与 `.cursorrules`。

## 一、项目概述

AHMU（Airplane Health Management Unit，飞机健康管理单元）仿真器，基于 B/S 架构，用于航电系统实验室的原理集成试验。后端 FastAPI + 前端 Vue 3，以 **Mock ARINC**（A664/A429/A825，UDP 单播承载 JSON）进行开发联调；Windows 本地开发测试，最终目标 Linux（CentOS 7.9）生产部署，以真实板卡 SDK 替换 Mock 接口。

## 二、技术栈

| 层 | 技术 | 版本 / 说明 |
| --- | --- | --- |
| 后端语言 | Python | 3.8.10（64 位）；3.8.10 用 `requirements-py38.txt` |
| 后端框架 | FastAPI + Uvicorn | 0.141 / 0.52（ASGI 异步） |
| ORM / 数据库 | SQLAlchemy 2.0 + SQLite | WAL 模式，Python 内置 sqlite3，无独立数据库服务 |
| 数据校验 | Pydantic | 2.x |
| 日志 | Loguru | 循环覆盖，1GB 上限 |
| 定时任务 | APScheduler | 3.x |
| 二进制缓存 | msgpack | — |
| 前端 | Vue 3 + Element Plus + Vite | 已构建为 `dist`，运行时无需 Node.js |

## 三、项目结构

```
ahmu-simulator/
├── start.py / start.bat        # Windows 一键启动（start.bat → start.py → backend/run_server.py）
├── start.sh                    # Linux 启动（下位机）
├── backend/
│   ├── run_server.py           # Windows 启动入口（先设 SelectorEventLoop 再启动 uvicorn）
│   ├── requirements.txt        # 依赖清单（py38 兼容见 requirements-py38.txt）
│   ├── app/
│   │   ├── main.py             # FastAPI 入口，lifespan 中启动全部服务
│   │   ├── config.py           # 全局配置（端口/数据库路径/各功能参数）
│   │   ├── database.py         # SQLite 引擎 + 全部 ORM 模型 + schema 迁移
│   │   ├── api/routes.py       # REST API + WebSocket 路由（当前集中，待拆分）
│   │   ├── core/               # 硬件 Mock、ICD 解析、共享内存、WebSocket、日志
│   │   ├── services/           # 业务服务（故障/参数/构型/配平/ACARS/打印…）
│   │   ├── models/             # （预留）ORM 模型，当前模型仍在 database.py
│   │   └── schemas/            # （预留）Pydantic 请求/响应模型
│   ├── data/                   # SQLite 数据库（不纳入版本控制）
│   ├── cache/                  # ICD 快照 / 上传 XML（运行时生成）
│   └── logs/                   # 日志（运行时生成）
├── frontend/
│   ├── src/                    # Vue 源码（App/main/router/composables/views）
│   └── dist/                   # 构建产物（后端静态服务）
├── docs/                       # 文档（部署说明、技术债清单等）
├── CHANGELOG.md                # 修改记录
└── openspec/                   # OpenSpec 规范驱动产出
```

## 四、核心功能模块

| 模块 | API 前缀 | 说明 |
| --- | --- | --- |
| 用户认证 | `/api/v1/auth` | TEST/123456 |
| 系统状态 | `/api/v1/system` | 实时状态总览 |
| 故障诊断 | `/api/v1/fault` | 故障/失效报告、历史检索、手动注入 |
| 参数监控 | `/api/v1/params` | 参数列表、历史、快捷列表 |
| 构型管理 | `/api/v1/config` | 构型报告、批量验证（400 成员） |
| 启动测试 | `/api/v1/groundtest` | ARINC624 状态机、ACK |
| 数据加载 | `/api/v1/dataload` | ARINC615A 加载、进度推送 |
| 生命周期 | `/api/v1/lifecycle` | 批量获取（200 成员） |
| ICD 管理 | `/api/v1/icd` | 导入、解析、冲突检测 |
| ACARS | `/api/v1/acars` | 上下行链路、优先级 |
| 打印管理 | `/api/v1/print` | ARINC744A 协议仿真 |
| WebSocket | `ws://…/ws/ahmu` | 实时推送（故障/参数/状态） |

## 五、编码规范

- **类型注解与 docstring**：公开函数必须有类型注解；docstring 说明 Args / Returns / Raises。
- **异步 IO**：用 asyncio；UDP 收发统一用 `loop.run_in_executor(None, sock.recvfrom/sendto, …)`，对应 socket 必须 `setblocking(True)`。
- **错误处理**：捕获具体异常类型（禁用裸 `except`），返回统一 JSON 结构，错误信息包含上下文。
- **数据库**：使用 SQLAlchemy ORM，写操作走事务；会话经 `get_db()` 依赖注入。
- **日志**：用 Loguru，关键操作（启动、收发、入库、异常）有日志。

## 六、禁止事项（务必遵守）

- **不要使用 `loop.sock_recvfrom()` / `loop.sock_sendto()`** —— Python 3.8 起已从 asyncio 移除，运行即抛 `AttributeError`。
- **不要修改数据库迁移逻辑**（`database.py` 的 `_migrate_schema`）与既有表结构，避免破坏存量数据。
- **不要引入新的第三方依赖**（除非明确必要并经确认）。
- **不要将运行时产物纳入版本控制**：`backend/data/`、`cache/`、`logs/`、`venv/`、`frontend/dist/` 已在 `.gitignore` 排除。
- **不要使用裸 `except`**，必须捕获具体异常类型。
- **不要删除现有测试用例或既有 API 接口**（保持向后兼容，新增参数必须有默认值）。

## 七、开发流程

- **新功能**：先写提示词（五要素：背景/需求/范围/约束/验收标准）→ AI 生成 → 人工审查 → 测试验证。
- **Bug 修复**：描述问题 + 错误信息 → 最小化修改 → 验证修复 → 记录 CHANGELOG。
- **存量迭代**：先读后改 → 最小化修改 → 渐进式迭代 → 防御性编程。
- **较大重构**：走 OpenSpec 规范驱动（`/openspec-propose` → `apply` → `archive`），先写 spec 再改代码。

## 八、启动与验证

- Windows：双击 `start.bat`，浏览器自动打开 `http://127.0.0.1:8443`（登录 TEST/123456）。
- 手动后端：`cd backend && venv\Scripts\python run_server.py`。
- 验证 UDP 服务：`netstat -ano | findstr "34850 34840 34841 34830 34810 34802 34860 34820 34870"` 应均处于监听状态。
- API 文档：`http://127.0.0.1:8443/docs`。
