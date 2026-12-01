# 架构扫描检查报告

- 扫描日期：2026-12-01
- 目标仓库：ahmu-simulator（AHMU 航电仿真器，FastAPI 后端 + Vue3 前端）
- 扫描基准：`main` @ `482e2dc`（扫描时最新提交）
- 交付分支：`refactor/member-catalog-decouple`（独立于 main，未在 main 提交）

---

## 1. 扫描范围

| 层次 | 路径 | 内容 |
| --- | --- | --- |
| 入口/装配 | `backend/app/main.py`、`backend/start.py` | 生命周期装配、维护模式权限中间件、WS 端点 |
| 路由层 | `backend/app/api/routes.py` | 154 条 REST/WS 路由 |
| 服务层 | `backend/app/services/*.py`（18 个服务） | 故障诊断、构型管理、生命周期、参数监控、NVM 下载/重置、设备标识状态、ACARS、打印等 |
| 核心层 | `backend/app/core/*.py`（15 个模块） | ICD 解析、共享内存、WS 管理器、Mock 硬件、快捷列表算法等 |
| 基础设施 | `backend/app/config.py`、`database.py` | 配置、ORM 模型、schema 迁移 |
| 前端契约 | `frontend/src/composables/useWebSocket.js`、部分 view | WS 消息格式与事件名对齐 |

扫描方式：分层静态分析 + 依赖方向 Grep 溯源（`core` 是否反向依赖 `services`、`services` 间交叉 import、`api` 是否被反向引用）+ config 键使用一致性核对 + 前端/后端 WS 契约比对。

## 2. 判定标准

1. **依赖方向**：`services → core → stdlib/第三方` 为正向；`core → services`、`api → services 内部实现`、平级 `service → service`（仅为拿共享数据）视为违规。
2. **职责越界**：领域服务不得承担跨服务共享参考数据/基础设施的「唯一权威来源」，否则视为 god-module。
3. **契约一致性**：config 定义的键必须被代码实际消费；WS 事件名/消息结构前后端一致；同一概念只应有一处权威定义。
4. **死代码/逻辑矛盾**：重复定义、`if False` 分支、引用后置定义符号、定义未使用，均视为可安全清理项。
5. **模块边界**：算法/纯数据模块应位于 `core`，与具体服务解耦。

## 3. 发现项（已处理，纳入 PR）

### P1（高）：成员系统名录职责越界 + 依赖方向错误

- **定位依据**：`backend/app/services/lifecycle.py:44/100` 定义 `MEMBER_SYSTEMS` / `MEMBER_SYSTEM_MAP`，被 **7 个平级服务** 反向 import：

  ```text
  services/config_management.py:23  from app.services.lifecycle import MEMBER_SYSTEMS, MEMBER_SYSTEM_MAP
  services/equip_status.py:40       from app.services.lifecycle import MEMBER_SYSTEMS, MEMBER_SYSTEM_MAP
  services/fault_diagnosis.py:27    from app.services.lifecycle import MEMBER_SYSTEMS, MEMBER_SYSTEM_MAP
  services/fault_history.py:21      from app.services.lifecycle import MEMBER_SYSTEMS
  services/nvm_reset.py:43          from app.services.lifecycle import MEMBER_SYSTEMS, MEMBER_SYSTEM_MAP
  services/param_monitor.py:29      from app.services.lifecycle import MEMBER_SYSTEMS
  services/nvm_download.py:46       from app.services.lifecycle import MEMBER_SYSTEMS, MEMBER_SYSTEM_MAP
  ```

- **问题本质**：跨服务共享的领域参考数据（成员名录）被「生命周期服务」这一领域服务独揽权威，形成 `service → service` 反向依赖；新增服务（如 2026-11 引入的 `equip_status`）继续沿袭该反模式，问题仍在扩大。
- **修复**：抽取到 `core/member_catalog.py`（共享内核，纯数据、零依赖），7 处 import 统一改为 `core.member_catalog`，`lifecycle.py` 改为从共享模块导入。
- **影响**：消除 7 条反向依赖，恢复 `services → core` 正确方向；名录单一权威来源，后续服务不再依赖 lifecycle。

### P2（中）：config.py 数据库 URL 死代码 / 逻辑矛盾

- **定位依据**：`backend/app/config.py:24-29`：

  ```python
  DATABASE_URL = f"sqlite:///{DATABASE_URL_PATH(DATABASE_PATH)}" if False else f"sqlite:///{DATABASE_PATH}"

  def DATABASE_URL_PATH(p):
      return str(p).replace("\\", "/")

  DATABASE_URL = f"sqlite:///{DATABASE_PATH.as_posix()}"
  ```

- **问题本质**：`DATABASE_URL` 被定义两次；第一处 `if False` 分支引用**后置定义**的 `DATABASE_URL_PATH`（若条件翻转为 True 将触发 `NameError`）；`DATABASE_URL_PATH` 仅被这处死代码引用。
- **修复**：收敛为单次 `DATABASE_URL = f"sqlite:///{DATABASE_PATH.as_posix()}"`，删除 `DATABASE_URL_PATH`。

### 说明：P0（阻塞性语法错误）已在 main 中修复，不在本 PR 范围

上一轮扫描发现的 `fault_diagnosis.py` 中 `@dataclas；s`（全角分号）笔误，经核实已被后续提交修复（现为 `@dataclass`），故不再纳入。

## 4. 发现项（未处理，低置信/需更大重构/非本次最小改动范围）

| # | 类型 | 位置 | 说明 | 未处理原因 |
| --- | --- | --- | --- | --- |
| U1 | 死代码 | `core/arinc_mock.py` | `HardwareInterface` 及 3 个 Mock 通道类仅 `initialize/shutdown/is_initialized` 被用，服务层实际各自用独立 UDP socket；`ARINC429/825MockChannel` 未在 `__init__` 初始化 `_running` | 删除属较大重构，非最小改动 |
| U2 | 契约不一致 | `config.py` `NORMAL_MODE_CONDITIONS` / `MAINTENANCE_MODE_CONDITIONS` | `NORMAL_MODE_CONDITIONS` 定义未使用；`MAINTENANCE_MODE_CONDITIONS` 仅 `hold_duration_sec` 生效，阈值硬编码于 `maintenance_mode.py` | 涉及行为语义，需确认需求 |
| U3 | 依赖方向 | 多服务函数内延迟 `from app.services.X import` | `acars→aircraft_status`、`engine_trim→fault_diagnosis`、`nvm_reset→print_mgr`、`fault_history→fault_history_tftp` 等 | 需引入共享接口/事件总线，改动面大 |
| U4 | 冗余 | `routes.py` 未使用 `OAuth2PasswordBearer` import | 仅 1 行，低影响 | 与 P1/P2 无关，避免无关重写 |
| U5 | 文档不一致 | `fault_diagnosis.py` 注释「真实48」vs 实际 51 | 名录实为 51 条（`fault_history.py` 注释「51 个」正确） | 纯注释，低置信收益 |

## 5. 结论

扫描在 main 最新状态上确认了 2 项高置信度、影响明确且可安全修复的架构违规（P1 成员名录职责越界/依赖方向错误、P2 config 死代码），已在独立分支 `refactor/member-catalog-decouple` 上以最小改动完成重构，未触碰无关代码。其余 5 项为低置信或需更大重构/需求确认，记录于「未处理项」，未在本次 PR 中处理。

**验证结果**（venv Python 3.8.10）：

- `import app.main` 通过，注册 154 条路由；
- 名录 51 条 / 映射 51 条数据一致，8 个模块（lifecycle + 7 服务）共享同一份对象，无拷贝漂移；
- `DATABASE_URL` 正确（`sqlite:///...ahmu.db`，无反斜杠）；
- `fault_history` 成员目录构建 400 条正常。

本次改动为纯数据搬迁 + 死代码删除，属行为保持型重构。
