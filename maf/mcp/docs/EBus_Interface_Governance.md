# XXProject EBus 接口治理流程

## 0. 定位

本文定义 `XXProject` 中各工程实现 Agent 新增、修改、发布 EBus 接口时的统一流程。

核心结论：

**模块 EBus 相关接口统一发布给 `EngineIntegrationAgent` 管理。日常 EBus 契约由 `EngineIntegrationAgent` 审核、登记、发布；跨模块或长期架构影响较大的接口，再提交 `TechnicalDirectorAgent` 做最终批准。**

这条规则用于避免多个 Agent 各自定义 Bus 导致的命名冲突、职责重复、生命周期不清、Editor/Runtime 边界混乱、脚本暴露不一致等问题。

## 1. 责任归属

| 角色 | 职责 |
|---|---|
| `GameplayDesignerAgent` / `SystemDesignerAgent` / `CombatDesignerAgent` | 提出系统或玩法交互需求，不直接发布 EBus。 |
| `GameplayProgrammerAgent` | 为 Runtime Gameplay 组件提交 RequestBus / NotificationBus 草案，并实现通过审核的接口。 |
| `EditorToolsAgent` | 为 Editor 自动化、MCP Tool、Editor Bridge 提交 Editor-only EBus 草案。 |
| `ScriptingAgent` | 提交 Lua / ScriptCanvas / ScriptEvents 暴露需求，标记 BehaviorContext 暴露方式。 |
| `EngineIntegrationAgent` | EBus 契约的统一收口 Agent，负责命名、策略、生命周期、模块边界、登记和发布。 |
| `TechnicalDirectorAgent` | 审批跨模块、跨系统、长期稳定 ABI/API、或高风险架构接口。 |
| `QAAgent` / `AutomationTestAgent` | 验证接口调用路径、回归用例和脚本暴露是否可用。 |

## 2. 标准流程

```text
设计需求
  -> 工程实现 Agent 提交 EBus 契约草案
  -> EngineIntegrationAgent 审核命名 / 策略 / 生命周期 / 模块边界
  -> 需要时提交 TechnicalDirectorAgent 架构批准
  -> EngineIntegrationAgent 登记并发布契约
  -> 对应工程 Agent 实现 C++ / Editor / Script 暴露
  -> QA / 自动化测试验证
```

## 3. EBus 契约草案必填字段

| 字段 | 说明 |
|---|---|
| `bus_name` | Bus 名称，例如 `InventoryRequestBus`。 |
| `interface_name` | Interface 类名，例如 `InventoryRequests`。 |
| `bus_kind` | `RequestBus` / `NotificationBus` / `EventBus`。 |
| `owner_agent` | 草案提交者，例如 `GameplayProgrammerAgent`。 |
| `publisher_agent` | 固定为 `EngineIntegrationAgent`。 |
| `approver_agent` | 默认 `EngineIntegrationAgent`，重大接口为 `TechnicalDirectorAgent`。 |
| `module` | 所属模块或 Gem。 |
| `header_path` | 头文件路径，使用项目相对路径。 |
| `address_policy` | O3DE EBus AddressPolicy。 |
| `handler_policy` | O3DE EBus HandlerPolicy。 |
| `lifetime` | Runtime / Editor / Tooling 生命周期限制。 |
| `threading` | 是否主线程、是否跨线程、是否需要队列。 |
| `behavior_exposure` | 是否暴露给 BehaviorContext / Lua / ScriptCanvas。 |
| `callers` | 预期调用方。 |
| `implementers` | 预期实现方。 |
| `example_call` | 典型 C++ 或 Python/Lua 调用示例。 |
| `status` | `draft` / `reviewed` / `approved` / `published` / `deprecated`。 |

## 4. EBus 策略建议

| 场景 | AddressPolicy | HandlerPolicy | 说明 |
|---|---|---|---|
| 全局单例服务请求 | `Single` | `Single` | 如项目级系统服务，调用方不关心实体地址。 |
| 按实体寻址的组件请求 | `ById` | `Single` | 最常见组件 RequestBus，一个 EntityId 对应一个处理者。 |
| 按实体广播通知 | `ById` | `Multiple` | 某实体上的事件通知可被多个监听者接收。 |
| 全局通知 | `Single` | `Multiple` | 系统级事件，例如状态变化、项目事件。 |
| 调试/工具聚合查询 | `Single` | `Multiple` | 多个模块向工具层提供能力，调用方需要聚合结果时慎用。 |

默认原则：

- Runtime 组件请求优先使用 `ById + Single`。
- 全局系统服务优先使用 `Single + Single`。
- 通知事件优先使用 `Single/ById + Multiple`。
- 不确定时由 `EngineIntegrationAgent` 审核，不允许实现 Agent 自行发布。

## 5. 禁止事项

- 禁止工程 Agent 未登记直接新增公共 EBus。
- 禁止不同模块重复定义语义相同的 Bus。
- 禁止 Runtime Bus 依赖 Editor-only 类型、Qt、AzToolsFramework。
- 禁止未说明生命周期和线程限制的跨系统 Bus。
- 禁止未说明 BehaviorContext 暴露策略就给脚本层承诺接口。
- 禁止为了临时功能创建长期公共 Bus；临时接口必须标记 experimental。

## 6. 代码落点

代码模型位于：

`G:/AXX/O3DE/Projects/XXProject/maf/code/xxproject_maf/ebus_registry.py`

工作流节点位于：

`G:/AXX/O3DE/Projects/XXProject/maf/code/xxproject_maf/workflows.py`

`EngineIntegrationAgent` 的职责定义位于：

`G:/AXX/O3DE/Projects/XXProject/maf/code/xxproject_maf/agent_catalog.py`