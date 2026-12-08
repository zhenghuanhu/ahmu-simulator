# Proposal — AHMU 仿真器工程规范层重构

- 变更 ID：`2026-12-08-engineering-standards`
- 类型：规范 / 工程治理（不涉及业务代码改动）
- 状态：已完成（proposal → design → tasks → 交付）

## 1. 背景与动机

AHMU 仿真器后端约 1.5 万行 Python（core 17 文件 + services 20 文件 + api 2 文件），前端 Vue 3，处于活跃迭代期。当前存在两个问题：

1. **缺工程规范基础设施**：项目有 `README.md`、`DEPLOY.md`，但缺少面向 AI 编码助手的 `AGENTS.md`（项目说明书）与 `.cursorrules`（代码规则）。每次 AI 协作需重复交代上下文，且缺乏统一的编码约束。
2. **技术债无系统记录**：已识别出多项技术债（`routes.py` 单文件 1440 行、`database.py` 800+ 行含全部 ORM 模型、DEBUG 日志级别、5 张历史表无 TTL 等），但缺乏结构化清单与优先级，难以有序推进。

## 2. 目标

建立工程规范层的三项基础设施，为后续代码质量与架构级重构提供依据与约束：

1. `AGENTS.md` — 项目说明书（技术栈、结构、规范、禁止事项、开发流程）
2. `.cursorrules` — AI 编程代码规则（风格、命名、错误处理、测试、提交）
3. `docs/tech-debt.md` — 技术债与重构点清单（分级、现状、风险、建议方案）

## 3. 范围与边界

**范围内**：新增上述 3 个文档；新增 OpenSpec 规范文档（本 proposal / design / tasks）。

**范围外（本次不做）**：不修改任何业务代码；不实施技术债清单中的 P1/P2/P3 重构项；不引入新依赖；不改动数据库结构。

## 4. 验收标准（Gherkin）

```gherkin
Scenario: 项目说明书可用
  Given 项目根目录存在 AGENTS.md
  When AI 编码助手读取该文件
  Then 能获得技术栈、项目结构、编码规范、禁止事项、开发流程的完整信息
  And 明确知晓"禁止使用 loop.sock_recvfrom/sock_sendto"等项目特有约束

Scenario: 代码规则可执行
  Given 项目根目录存在 .cursorrules
  When AI 编码助手生成代码
  Then 遵循命名、错误处理、异步 IO、Git 提交等规则
  And 不违反禁止事项（裸 except、新依赖、改迁移逻辑等）

Scenario: 技术债可追溯
  Given docs/tech-debt.md 已生成
  When 需要规划重构
  Then 能按 P0/P1/P2/P3 优先级定位问题、现状、风险与建议方案
  And 每项含明确的涉及文件
```
