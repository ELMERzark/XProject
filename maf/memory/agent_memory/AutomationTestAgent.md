## 2026-04-29T12:20:43.507931+00:00 / 我要做一个第三人称soullike单机动作游戏，没有的模型都先使用引擎默认的 cube、sphere这些，主角也可以是一个cube

### specialist-execution

好的，AutomationTestAgent 已收到 MAF 工作流启动信号，并阅读了上游 ProducerAgent 和 GameDirectorAgent 的产出。

---

### 1. 我理解的目标

作为 **QAAgent (AutomationTestAgent)**，我的本轮目标是：**为 M1 里程碑的所有可测试功能，定义清晰的、可自动化的验证用例，并输出测试脚本框架**。这包括：
- **M1.0 (项目骨架)**: 验证编辑器能成功加载 XXProject Gem 而无报错。
- **M1.1 (核心循环)**: 验证 WASD 移动和鼠标视角控制的基本逻辑。
- **M1.2 (战斗与属性)**: 验证攻击命中、伤害计算、体力消耗（包括不足时的阻塞）、闪避、体力恢复、敌人击败流程。

鉴于 M1 是纯 C++ 组件实现的早期阶段，我的输出主要是**`测试用例设计文档`**和**一个可运行的 `editor_test` 框架脚本**，该脚本将作为后续所有自动化测试的基础。

**非目标**:
- 编写各种边界情况的完整测试套件（M2 再做）。
- 测试 UI、音效、AI或任何 M1 里程碑中明确排除的功能。
- 执行任何 MCP 操作；这些都是设计/代码/引擎集成 Agent 的工作。

### 2. 当前需求与既有系统/数据的兼容性

- **判断**: 冲突不存在，全新项目。
- **兼容策略**: 我完全以 `GameDirectorAgent` 已定稿的 `core_loop_design_doc.md` 和 `combat_params_design.md` 中的**验收标准**作为我测试用例的**唯一需求来源**。我视 `TechnicalDirectorAgent` 将来输出的 `xxproject_bus.h` 中的 EBus 事件为测试交互的 API 契约。

### 3. 我的交付清单

我将交付以下文件：

#### 交付物 1: M1 测试用例设计文档 (`m1_qa_test_cases.md`)

这份文档将作为 QAAgent 的可读证据，并指导未来的测试开发。

#### 交付物 2: 首次 `editor_test` 框架脚本 (`test_M1_EditorReady.py`)

这是一个最简的 O3DE `editor_test` 脚本。它的目的是验证编辑器能加载 XXProject Gem，并验证最基础的组件可创建。它不能测试 M1.2 的战斗逻辑（因为代码可能还没写完），但它能验证集成。它使用 `azlmbr` 和 `editor_test` 模块。

### 4. 依赖项与执行建议

- **必须依赖的 Agent**:
    - `TechnicalDirectorAgent`: 我需要等待其定义 `TypeIds` 和 `EBus` 事件，以便在测试脚本中正确引用组件。
    - `GameplayProgrammerAgent`: 我需要确保我测试的公共 API（EBus 事件）与程序员实际实现的接口一致。特别是 `OnAttackHit`, `OnStaminaDepleted`, `OnEntityDeath` 这些事件名称。
- **依赖 O3DE/MCP 能力**:
    - 我需要运行 `python -m pytest ...` 的能力（这由 工作流 提供，我不直接调用）。
    - 我的测试脚本依赖于 `azlmbr` 和 `editor_test` 框架。
- **风险与缓解**:
    - **风险**: 攻击碰撞盒的设计（2x1x1 盒子）可能难以在脚本中精确模拟。测试可能会因为碰撞判定阈值问题而失败。
    - **风险**: 如果 `CombatComponent` 没有在编辑器运行模式下暴露足够的 EBus 事件，我的脚本将无法断言战斗结果。
    - **缓解**: 我的测试脚本将使用**高容忍度断言**（例如，不是精确检查敌人 HP 变为 70，而是检查 HP < 100 且 > 0），并对帧时序使用 `my_wait_frames` 辅助，而非绝对时间。

- **下一步执行建议**:
    1.  我的测试用例设计文档将直接作为 `GameplayProgrammerAgent` 的**单元测试需求**。程序员应确保他们的组件公开我需要的 EBus 事件。
    2.  在 `BuildMasterAgent` 报告编辑器构建成功后，我才能实际运行我的测试脚本。在此之前，输出的是设计文档和离线脚本。

### 5. 输出

```json
{
  "design_doc_spec": {
    "version": 1,
    "summary": "为 M1 里程碑定义自动化测试用例：编辑器加载、主角移动、攻击命中、体力消耗和回退、体力不足处理、击败敌人。",
    "source_agents": ["QAAgent"],
    "modules": ["core_loop", "stats_balance"],
    "files": [
      {
        "path": "maf/qa/m1_qa_test_cases.md",
        "content": "# M1 QA Test Cases (Automation Test Plan)\n\n## Source of Truth\nAll criteria below are derived from `GameDirectorAgent`'s `core_loop_design_doc.md` and `combat_params_design.md`.\n\n## 1. M1.0: Project Skeleton\n\n### Test 1.1: Editor Loads Without Crashes\n- **Precondition**: Editor built with XXProject Gem enabled.\n- **Steps**: Launch Editor.\n- **Expected Result**: Editor window appears, no crash, no error dialog. (Manual observation; script can wrap around this with process exit code check).\n\n### Test 1.2: Core Components Registered\n- **Precondition**: Editor running.\n- **Steps**: Create a new entity. Add components: `PlayerControllerComponent`, `StatsComponent`, `CombatComponent`.\n- **Expected Result**: All three components appear in the component list and can be added without errors.\n\n## 2. M1.1: Core Loop (Movement & View)\n\n### Test 2.1: WASD Movement (Continuous)\n- **Precondition**: Game mode running with player cube entity selected.\n- **Steps**: Hold 'W' for 2 seconds, release. Record final position. Then hold 'S' for 2 seconds, record final position.\n- **Expected**: Position changes by a consistent amount per frame. No acceleration/deceleration. (Check via `GetWorldTM`).\n\n### Test 2.2: Mouse Yaw/Pitch\n- **Precondition**: Game mode running.\n- **Steps**: Move mouse horizontally 500 pixels. Check player entity yaw angle changed accordingly.\n- **Expected**: Yaw angle changes. Pitch also changes (camera tilt). No roll introduced.\n\n## 3. M1.2: Combat & Stats\n\n### Test 3.1: Attack Hits Enemy (Consumes Stamina, Reduces HP)\n- **Precondition**: Game mode, player and enemy cubes spawned close (within attack range). Both have initial HP=100. Player Stamina=100.\n- **Steps**: Press Left Mouse Button (attack).\n- **Expected**: \n    - **Precise**: Enemy HP decreases by exactly 30.\n    - **Verification via EBus**: Listen for `OnEnemyDamaged` event with damage value 30.\n    - Player Stamina decreases by exactly 20.\n\n### Test 3.2: No Stamina Block Attack\n- **Precondition**: Player Stamina < 20 (e.g., set to 10 via developer overlay or start game with depleted stamina). In game mode.\n- **Steps**: Press Left Mouse Button (attack).\n- **Expected**: Entity does NOT perform attack animation/state. Console log prints \"Stamina too low for attack\". Player HP and enemy HP remain unchanged. (We check via no `OnAttackPerformed` event).\n\n### Test 3.3: Stamina Regeneration\n- **Precondition**: Player Stamina = 0. In game mode. No actions performed.\n- **Steps**: Wait 2 seconds.\n- **Expected**: Player Stamina increases to approximately 30 (2 seconds * 15/s). (Tolerance: +-5). Regeneration stops if an action is performed.\n\n### Test 3.4: Dodge Consumes Stamina\n- **Precondition**: Player Stamina = 100. In game mode.\n- **Steps**: Press Space (Dodge).\n- **Expected**: Player Stamina = 85.\n\n### Test 3.5: No Stamina Block Dodge\n- **Precondition**: Player Stamina < 15. In game mode.\n- **Steps**: Press Space (Dodge).\n- **Expected**: Entity does NOT dodge. Console log prints \"Stamina too low for dodge\".\n\n### Test 3.6: Enemy Defeat Flow\n- **Precondition**: Enemy HP = 30. Player Stamina > 20. In game mode.\n- **Steps**: Press Left Mouse Button (attack) to deal final blow.\n- **Expected**: Enemy HP reaches 0. Enemy entity sinks (Y decreases), turns gray, deactivates after ~2s. Enemy is immune to further damage (a subsequent attack should not log a hit event).\n\n## 4. Verification Strategy Notes\n- **Automated**: Tests 2.1, 3.1, 3.2, 3.3, 3.4, 3.5, 3.6 are candidates for automated `editor_test` scripts.\n- **Manual**: Tests 1.1, 1.2 are easier to do manually initially but can be scripted with `azlmbr` entity creation checks.\n- **Framework**: Use `editor_test` suite: `pytest --editor-test --suite M1`. Each test is a function with `editor_test` decorator.\n- **Asserts**: Mainly assertion via EBus events (listeners) and direct property reads from components.\n\n",
        "validation_notes": [
          "所有的验收标准都直接来自 GameDirectorAgent 的产出，确保了与体验目标的一致性。",
          "测试用例假设 TechnicalDirectorAgent 定义了 EBus 事件，GameplayProgrammerAgent 实现了这些事件。"
        ]
      }
    ]
  }
}
```

```json
{
  "o3de_runtime_script_spec": {
    "version": 1,
    "summary": "基础编辑器测试框架脚本，验证 XXProject Gem 能加载且核心组件可创建。作为 M1 所有后续自动化测试的起点。",
    "source_agents": ["QAAgent"],
    "modules": ["core_loop", "stats_balance"],
    "files": [
      {
        "path": "Gem/PythonTests/test_M1_EditorReady.py",
        "kind": "test",
        "content": "#!/usr/bin/env python\n# -*- coding: utf-8 -*-\n\"\"\"\nEditor Test: M1.0 - Editor Ready\n\nValidates that the XXProject Gem and its core components are loaded and functional.\nThis is a prerequisite for all other M1 tests.\n\"\"\"\nimport sys\nimport azlmbr\nimport azlmbr.bus as bus\nimport azlmbr.editor as editor\nimport azlmbr.entity as entity\n\ndef test_core_components_registered():\n    \"\"\"Test that PlayerController, Stats, and Combat components can be created.\"\"\"\n    # Create a new entity\n    entity_id = editor.ToolsApplicationRequestBus(bus.Broadcast, 'CreateNewEntity', entity.EntityId())\n    assert entity_id.IsValid(), \"Failed to create a new entity\"\n    \n    # Define the component type IDs (to be updated by TechnicalDirectorAgent)\n    # XXX: Replace these placeholders with actual TypeIds from xxproject_typeids.h\n    player_controller_type_id = azlmbr.math.Uuid.CreateString('{PLACEHOLDER_PLAYER_CONTROLLER}')\n    stats_type_id = azlmbr.math.Uuid.CreateString('{PLACEHOLDER_STATS}')\n    combat_type_id = azlmbr.math.Uuid.CreateString('{PLACEHOLDER_COMBAT}')\n    \n    # Attempt to add each component\n    added_player = editor.ComponentApplicationRequestsBus(bus.Broadcast, 'AddComponent', entity_id, player_controller_type_id)\n    assert added_player, f\"Failed to add PlayerControllerComponent (type: {player_controller_type_id})\"\n    \n    added_stats = editor.ComponentApplicationRequestsBus(bus.Broadcast, 'AddComponent', entity_id, stats_type_id)\n    assert added_stats, f\"Failed to add StatsComponent (type: {stats_type_id})\"\n    \n    added_combat = editor.ComponentApplicationRequestsBus(bus.Broadcast, 'AddComponent', entity_id, combat_type_id)\n    assert added_combat, f\"Failed to add CombatComponent (type: {combat_type_id})\"\n    \n    # Clean up the entity (optional but good practice)\n    editor.ToolsApplicationRequestBus(bus.Broadcast, 'DeleteEntity', entity_id)\n    print(\"test_core_components_registered PASSED\")\n\n# Export the test function for the editor_test runner\n__all__ = ['test_core_components_registered']\n",
        "validation_notes": [
          "该脚本目前使用了占位符 TypeId。在 TechnicalDirectorAgent 输出 xxproject_typeids.h 后，必须用实际值更新这些占位符。",
          "这是一个基础的集成/冒烟测试，在 BuildMasterAgent 确认编辑器构建成功后即可运行。",
          "测试使用了 editor_test 框架（azlmbr, editor），这是 O3DE 的标准做法。"
        ]
      }
    ]
  }
}
```
