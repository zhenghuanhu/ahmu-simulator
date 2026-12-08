# 修改记录 (CHANGELOG)

## [2026-12-08] 修复 Windows 启动后 UDP 服务循环崩溃

### 一、问题现象

Windows 下双击 `start.bat` 启动后，后端日志大量抛出：

```
AttributeError: '...EventLoop' object has no attribute 'sock_recvfrom'
```

9 个 UDP 接收/发送循环启动即崩溃退出。HTTP 服务虽正常（页面可访问），但所有 UDP 接收功能（故障诊断、构型管理、启动测试、ACARS、打印、发动机配平、飞机状态、设备状态等）全部失效。

### 二、根因

各 UDP 收发循环使用了 `loop.sock_recvfrom()` / `loop.sock_sendto()`，而这两个方法**自 Python 3.8 起已从 `asyncio` 标准库中移除**（任何事件循环——Proactor 或 Selector——都不再提供）。本机 Python 3.8.10 下运行即抛 `AttributeError`。该移除是跨平台的，Linux 部署的 Python 3.8+ 同样受影响。

### 三、修改内容

#### 1. UDP 收发改用 `loop.run_in_executor`（8 个服务文件，共 11 处）

将已移除的异步 socket API 替换为线程池阻塞调用，语义等价：

- `loop.sock_recvfrom(sock, 65535)` → `loop.run_in_executor(None, sock.recvfrom, 65535)`（9 处）
- `loop.sock_sendto(sock, data, addr)` → `loop.run_in_executor(None, sock.sendto, data, addr)`（2 处）

涉及文件：

| 文件 | 修改点 |
| --- | --- |
| `backend/app/services/fault_diagnosis.py` | 接收 ×1 |
| `backend/app/services/config_management.py` | 接收 ×2 |
| `backend/app/services/startup_test.py` | 接收 ×1 |
| `backend/app/services/acars.py` | 接收 ×1、发送 ×1 |
| `backend/app/services/print_mgr.py` | 接收 ×1、发送 ×1 |
| `backend/app/services/engine_trim.py` | 接收 ×1 |
| `backend/app/services/aircraft_status.py` | 接收 ×1 |
| `backend/app/services/equip_status.py` | 接收 ×1 |

#### 2. 接收 socket 改回阻塞模式（9 处）

`setblocking(False)` → `setblocking(True)`，使 `run_in_executor` 线程中的 `recvfrom` 真正阻塞等待数据，消除非阻塞模式下 `WSAEWOULDBLOCK`（WinError 10035）导致的忙等空转。

#### 3. 统一 Windows 事件循环为 SelectorEventLoop

- 新增 `backend/run_server.py`：在 uvicorn 创建事件循环前设置 `WindowsSelectorEventLoopPolicy`，作为独立启动入口。
- 修改 `start.py`：启动命令由 `python -m uvicorn app.main:app --host --port` 改为 `python run_server.py`。
- 修改 `backend/app/main.py`：import 后增加兜底的 policy 设置，覆盖直接 `python -m app.main` 启动的场景。

### 四、影响范围

- **启动链路**：`start.bat` → `start.py` → `backend/run_server.py` → uvicorn。
- **UDP 服务**：8 个服务的收发底层实现（监听端口、报文协议、业务逻辑均未变化，仅内部 socket 调用方式改变）。
- **跨平台一致性**：`run_in_executor` 与事件循环类型无关（Proactor/Selector 均支持），Windows 与 Linux 行为对齐。

### 五、注意事项

1. **运行环境**：依赖 Python 3.8+（`loop.run_in_executor` 为 asyncio 长期稳定 API）。Linux 部署默认即 SelectorEventLoop，`run_server.py` 仅 Windows 使用，Linux 仍走 `start.sh`。
2. **线程池容量**：每个接收循环占用默认线程池 1 个线程（共 9 个）。默认池上限 `min(32, cpu_count+4)`，建议部署机 CPU ≥ 5 核；16 核开发机默认 20 线程，余量充足。
3. **停止行为**：服务 `stop()` 时关闭 socket 会唤醒阻塞中的 `recvfrom` 线程（抛 OSError 后退出），无需额外改动停止逻辑。
4. **数据库不纳入版本控制**：`backend/data/`、`*.db` 已在 `.gitignore` 排除。本次同步进行的数据库大表清理（`ahmu.db` 2.42 GB → 7.5 MB）属运维操作，不涉及代码提交。
5. **可选优化**：若未来要彻底规避线程池依赖，可迁移到 `asyncio.DatagramProtocol` + `loop.create_datagram_endpoint`（官方推荐 UDP 方案）。本次未采用，以避免大范围重构。
