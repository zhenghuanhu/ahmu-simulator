# AHMU 仿真器 — 技术债与重构点清单

> 生成日期：2026-12-08 ｜ 依据：规范驱动重构（OpenSpec）探索阶段
> 说明：本清单仅作识别与建议，不直接改动业务代码。优先级定义：P0=已修复需回归，P1=影响运行稳定性/资源，P2=影响可维护性/可扩展性，P3=完善性。

## 代码规模基线

| 目录 | 文件数 | 行数 | 说明 |
| --- | --- | --- | --- |
| `backend/app/core` | 17 | 3880 | 硬件 Mock、ICD 解析、共享内存、WebSocket 等 |
| `backend/app/services` | 20 | 9761 | 业务服务（故障/参数/构型/配平/ACARS 等） |
| `backend/app/api` | 2 | 1441 | `routes.py` 单文件承载全部路由 |
| `backend/app/models` | 1 | 1 | **空置**（ORM 模型实际全部在 `database.py`） |
| `backend/app/schemas` | 1 | 1 | **空置**（Pydantic 校验未独立拆分） |
| `backend/app/utils` | 0 | 0 | **空置** |
| **合计** | — | **约 15084** | |

---

## P0 — 已修复，需回归验证

| 编号 | 问题 | 现状 | 处置 |
| --- | --- | --- | --- |
| P0-1 | UDP 服务循环崩溃 | 9 个 UDP 收发循环使用 Python 3.8 已移除的 `loop.sock_recvfrom()/sock_sendto()`，启动即抛 `AttributeError` | **已修复**（`run_in_executor` + `setblocking(True)`），见 CHANGELOG.md |

---

## P1 — 高优先级（运行稳定性 / 资源占用）

| 编号 | 问题 | 现状与影响 | 建议方案 | 涉及文件 |
| --- | --- | --- | --- | --- |
| P1-1 | 日志级别 DEBUG | `config.py:33 DEBUG=True`，`LOG_CONFIG.level` 跟随 DEBUG；高频 UDP 收包（engine_trim 200ms/条）叠加 DEBUG 日志形成日志风暴，加重磁盘 I/O | 生产/联调默认 `DEBUG=False`；按需通过环境变量 `AHMU_DEBUG` 切换 | `backend/app/config.py` |
| P1-2 | 5 张历史表无 TTL 清理 | `engine_trim_data`（200ms/条）、`config_reports`、`config_error_reports`、`aircraft_status_records`（1Hz）、`param_snapshots` 只增不减，曾累积 931 万行 / 2.42GB | 增加定时 TTL 清理/归档任务（如 APScheduler，按保留周期删除）；对只写不读的表整表清空 + 保留最新 N 条 | `backend/app/database.py` + 各 service |
| P1-3 | WAL 未设 `wal_autocheckpoint` | 默认 1000 页（约 4MB）自动 checkpoint，大库下周期性合并写放大 | 显式设置 `PRAGMA wal_autocheckpoint=N`（如 256），配合 P1-2 控制 WAL 增长 | `backend/app/database.py` |

---

## P2 — 中优先级（可维护性 / 可扩展性）

| 编号 | 问题 | 现状与影响 | 建议方案 | 涉及文件 |
| --- | --- | --- | --- | --- |
| P2-1 | `routes.py` 单文件过大 | `api/routes.py` 1440 行，全部 REST + WebSocket 路由集中一处，定位与协作困难 | 按业务域拆分为多个 router（`fault.py`、`config.py`、`params.py`、`acars.py`…），`routes.py` 仅做聚合注册 | `backend/app/api/routes.py` |
| P2-2 | `database.py` 职责过重 | 单文件 809 行，含全部 36+ 张表 ORM 模型 + schema 迁移逻辑 | 拆分：`models/`（ORM 模型按域分文件）、`database.py` 仅保留引擎/session/迁移 | `backend/app/database.py` → `backend/app/models/` |
| P2-3 | `models/`、`schemas/`、`utils/` 空置 | 目录已声明但未使用，ORM 模型与 Pydantic 校验散落在 `database.py` / 路由内 | 启用这三个目录：模型入 `models/`、Pydantic 请求/响应模型入 `schemas/`、公共工具函数入 `utils/` | 目录结构 |
| P2-4 | 超大服务文件 | `fault_diagnosis.py` 1092 行、`param_monitor.py` 1066 行、`config_management.py` 804 行、`aircraft_status.py` 711 行 | 按职责拆分子模块（如 `fault_diagnosis/` 包：接收循环、报告生成、历史检索分离），单个文件控制在 500 行内 | 各 service |
| P2-5 | 配置集中单文件 | `config.py` 364 行，全部功能配置 + 全局常量混排 | 保留全局常量，按功能域拆分（`config/fault.py`、`config/trim.py`…）或用 dataclass 分组 | `backend/app/config.py` |

---

## P3 — 低优先级（完善性）

| 编号 | 问题 | 现状与影响 | 建议方案 |
| --- | --- | --- | --- |
| P3-1 | 缺单元测试 | 无 `tests/` 目录的 pytest 用例，重构缺回归保障 | 为关键纯函数（ICD 解码、构型比对、飞行阶段判定）补 pytest |
| P3-2 | 缓存/输出清理策略缺失 | `cache/uploaded_*.xml`、`data/printlog/*.ps`、`lifecycle_storage` 无清理机制 | 增加定期清理，防止磁盘持续增长 |
| P3-3 | 类型注解与 docstring 不统一 | 部分函数缺类型注解 / docstring | 按 `.cursorrules` 规则逐步补齐，优先新代码与核心路径 |
| P3-4 | `config.py` 中 `RELOAD=True` | 生产/交付环境无热重载需求 | 与 DEBUG 一起改为环境变量驱动 |

---

## 建议实施顺序

1. **P1 先行**（运行稳定性）：P1-1 日志级别 → P1-2 历史表 TTL → P1-3 WAL checkpoint，三者共同解决磁盘 100% 的治本问题。
2. **P2 架构拆分**（可维护性）：按「低耦合、可回退」原则，先 `models/`/`schemas/` 落地，再 `routes.py` 拆分，最后超大 service 拆分。每步独立提交、独立验证。
3. **P3 收尾**（完善性）：补测试与清理策略。

> 注：上述 P1/P2 项均为「工程规范层」识别的重构点，具体实施应遵循 `.cursorrules` 与 OpenSpec 规范流程，逐项提案、逐项归档，避免大范围一次性改动。
