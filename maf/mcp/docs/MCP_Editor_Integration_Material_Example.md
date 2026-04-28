# MAF MCP 与 O3DE Editor 交互确认点：材质修改示例

## 已确认决策

1. 第一版 Editor MCP transport 使用 HTTP。
2. 材质修改走 Editor Python API + Atom Material API。
3. 材质修改目标不由桥接层硬猜。对应 Agent 必须基于项目记忆确认该模块用了什么材质、旧材质是否合理、应该改源材质、材质变体还是实体实例。
4. 资产路径统一使用 `Assets/...` 源资产路径。
5. 审批策略：老材质先由对应 Agent 确认是否合理，再进入 dry-run；保存资产必须人工确认。

## 当前边界

MAF 使用自身的 Agent / Workflow 框架负责需求拆解、记忆、路由、审批和风险控制。O3DE Editor 的真实修改必须通过项目启动后拉起的 MCP Server 进入 Editor Python 3.10。

模型 Agent 不直接改 Editor；它只提出意图。中间层负责把意图变成可审计、可 dry-run、可审批的 MCP Tool 调用。

## 推荐中间层

```text
MAF Agent 意图
  -> EditorMCPBridge         # 校验、风险、参数标准化、确认问题
  -> MCPToolGateway          # 统一审批和 dry-run 策略
  -> MCPHttpClientAdapter    # HTTP payload / POST adapter
  -> O3DE Editor MCP Server  # Editor Python 3.10 内运行
  -> Editor Python API + Atom Material API
  -> O3DE Editor / Atom Material / AssetProcessor
```

当前示例代码：

- `maf/code/xxproject_maf/editor_mcp_bridge.py`
- `maf/code/xxproject_maf/mcp_http_client.py`
- `maf/code/examples/material_edit_example.py`

## 新增 Tool

```text
o3de_material_set_properties
```

风险级别：`batch_write`。
审批策略：`human_required`。
原因：材质修改可能影响多个实体、资产、Prefab 或关卡视觉状态；保存资产前必须 dry-run 和人工确认。

## Env

```dotenv
O3DE_MCP_HTTP_URL=http://127.0.0.1:8765/mcp
O3DE_MCP_HTTP_API_KEY=
```

## 示例调用

```bat
G:/AXX/O3DE/Projects/XXProject/maf_venv/Scripts/python.exe -B G:/AXX/O3DE/Projects/XXProject/maf/code/examples/material_edit_example.py
```

示例只生成 dry-run MCP 调用计划和 HTTP payload 预览，不会真正改 Editor。

核心请求形态：

```python
request = MaterialEditRequest(
    material_asset="Assets/Materials/Prototype/Crate.material",
    target_scope="agent_decides",
    owning_agent="EnvironmentArtAgent",
    usage_memory_hint="该材质用于可拾取箱子，需要和道具高亮/可交互提示保持一致。",
    entity_id="{selected-entity-id}",
    reason="让可拾取箱子更容易被玩家识别。",
    save_asset=False,
    create_variant=True,
    changes=(
        MaterialPropertyChange("baseColor.color", [0.2, 0.75, 1.0, 1.0], "color_rgba"),
        MaterialPropertyChange("roughness.factor", 0.45, "float"),
    ),
)
```

## Editor MCP Server 需要实现的 HTTP 端点建议

```text
POST /mcp/tools/call
```

请求 JSON：

```json
{
  "operation_id": "op_xxx",
  "actor": "EditorToolsAgent",
  "tool": "o3de_material_set_properties",
  "dry_run": true,
  "arguments": {
    "material_asset": "Assets/Materials/Prototype/Crate.material",
    "target_scope": "agent_decides",
    "owning_agent": "EnvironmentArtAgent",
    "changes": []
  }
}
```

Editor Server dry-run 要检查：

1. `Assets/...` 源资产路径是否存在。
2. 材质是否可由 Atom Material API 打开。
3. 属性路径是否存在且值类型合法。
4. `target_scope=agent_decides` 时，是否已有对应 Agent 的确认结论。
5. 创建材质变体时，目标变体路径是否冲突。
6. `save_asset=True` 时，是否带有人工批准标记。

## 重要约束

- 默认 `target_scope=agent_decides`，由对应 Agent 基于记忆确认旧材质是否合理。
- 默认创建材质变体，避免覆盖源材质。
- `save_asset=True` 必须进入人工确认。
- 任何 Editor 修改都必须有 operation id、actor、参数、dry-run 结果和最终执行结果。
- 如果材质修改和 Gameplay 系统有关，例如拾取物高亮材质，应由 `EngineIntegrationAgent` 判断是否需要 EBus 契约或统一的 Gameplay Visual State 接口。