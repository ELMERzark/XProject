# L3 Specialist Prompt Library

每个 `<role>.md` 文件是一名 L3 specialist 的 system prompt 片段。文件名（不含 `.md`）就是角色 ID（snake_case），与 FeatureSupervisor 在 task 蓝图里写的 `specialist_role` 一一对应。

**加载入口**：[`prompt_library.load_prompts()`](../xxproject_maf/supervisors/prompt_library.py)
**工厂入口**：[`prompt_library.build_domain_lead()`](../xxproject_maf/supervisors/prompt_library.py)

## 当前角色

| Role | 关注领域 |
|---|---|
| [`generic`](generic.md) | 默认通用程序员；其他角色不匹配时的 fallback |
| [`gameplay_programmer`](gameplay_programmer.md) | C++ Gameplay Component 实现（Activate/Tick/Reflect） |
| [`engine_integration`](engine_integration.md) | EBus 契约 + glue 头文件 + module 注册 |
| [`system_designer`](system_designer.md) | 数值平衡 / 系统规则 / config 文件 |
| [`level_designer`](level_designer.md) | 关卡 / 场景 / encounter 设计 |
| [`test_writer`](test_writer.md) | 自动化测试（pytest / editor_test） |
| [`script_writer`](script_writer.md) | Lua / ScriptEvents（注意 ScriptCanvas 不在范围） |
| [`doc_writer`](doc_writer.md) | 设计文档 / runbook / ADR |

## 编写约定

1. 每个文件从一句"你是 X"开始，明确 persona。
2. 列出该角色**关注**的输出（文件类型、目录、规范）。
3. 列出该角色**不该做**的事（避免越权 / 重叠）。
4. **不要**重复 `LLMSpecialist` 已经在内部追加的输出 schema —— 那个由 `_OUTPUT_FORMAT` 强制 JSON 包装。这里只写人格 + 关注点。
5. 文件下划线 / 点号开头会被加载器跳过（这份 README 就是用 `_README.md` 命名）。
