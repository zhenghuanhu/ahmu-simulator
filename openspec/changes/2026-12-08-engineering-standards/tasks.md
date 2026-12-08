# Tasks — 工程规范层重构任务拆解

> 任务粒度控制在 2-5 分钟，可独立验证。

## 已完成（本次 change）

- [x] T1 探索项目现状：读取 README / DEPLOY，统计代码规模，识别技术债
- [x] T2 产出技术债清单 `docs/tech-debt.md`（P0/P1/P2/P3 分级）
- [x] T3 建立 `AGENTS.md`（技术栈 / 结构 / 规范 / 禁止事项 / 开发流程）
- [x] T4 建立 `.cursorrules`（风格 / 命名 / 错误处理 / 测试 / 提交）
- [x] T5 产出 OpenSpec 规范文档（proposal / design / tasks）

## 后续（对应技术债清单，另行建 change）

- [ ] P1-1 日志级别 `DEBUG=True` → 环境变量驱动
- [ ] P1-2 5 张历史表加 TTL 清理 / 归档
- [ ] P1-3 WAL 显式设置 `wal_autocheckpoint`
- [ ] P2-1 `routes.py` 按业务域拆分 router
- [ ] P2-2 `database.py` 拆分 ORM 模型至 `models/`
- [ ] P2-3 启用 `models/` / `schemas/` / `utils/` 目录
- [ ] P2-4 超大 service 文件拆分（fault_diagnosis / param_monitor 等）
- [ ] P2-5 `config.py` 按功能域拆分
- [ ] P3-1 补 pytest 用例
- [ ] P3-2 缓存 / 输出目录清理策略
