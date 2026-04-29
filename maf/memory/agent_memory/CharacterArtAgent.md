## 2026-04-29T12:20:43.506300+00:00 / 我要做一个第三人称soullike单机动作游戏，没有的模型都先使用引擎默认的 cube、sphere这些，主角也可以是一个cube

### specialist-execution

好的，作为CharacterArtAgent，我已收到上游的GameDirectorAgent和ProducerAgent的交付物。我将基于他们的设计，明确M1阶段字符美术方面的需求和约束。

---

### 1. 我理解的目标

我的核心目标是为M1核心循环（M1.1移动和视角、M1.2战斗与属性）提供**字符美术层面的规范和约束**。由于M1阶段明确使用引擎默认立方体（Cube）替代所有模型，我的工作重点不是创建美术资产，而是：
1.  **定义立方体作为“角色”的视觉和行为规范**：明确玩家立方体、敌人立方体的大小、颜色、以及最重要的——**状态切换时的视觉反馈方式**。
2.  **为后续M2阶段（角色系统）设定美术骨架**：确保当前使用的“立-方体”方案不会阻塞未来替换为真实模型的流程，且视觉反馈机制能够平滑过渡。
3.  **明确“动画”的替代方案**：在没有真实骨骼动画的情况下，定义如何通过立方体的平移、旋转、缩放和材质变化来模拟Souls-like的“硬直”、“攻击”、“死亡”等动作反馈。

### 2. 当前需求如何兼容已有系统

- **判断：全新项目，无冲突。**
- **核心契约对齐：** 我必须完全遵循GameDirectorAgent定义的四大核心契约（体力为王、高惩罚高回报、清晰战斗反馈、最小可行乐趣）。我的工作重点是实现“清晰战斗反馈”这一条。
- **与ProducerAgent假设对齐：**
    - **攻击碰撞盒：** 我接受GameDirectorAgent的决策。攻击判定使用一个长宽高为 (2.0, 1.0, 1.0) 的Box Shape，放置在玩家立方体前方1米处。这意味着**我需要指定一个“武器碰撞盒”的视觉表示**。在M1中，它可以是一个半透明的、拉伸的立方体（Box Shape）附加在玩家立方体上，或者根本不可见（仅用于逻辑）。我选择**半透明立方体**，供开发和调试用，后续可以隐藏。
    - **输入映射：** 我接受。字符美术侧无需为特殊按键做额外准备。
- **与角色属性系统对齐：**
    - 当玩家或敌人受到伤害（OnHPDamaged事件），我需要规定视觉反馈：**玩家立方体闪烁红色**，**敌人立方体闪烁红色**。闪烁持续0.2秒。
    - 当玩家或敌人死亡（OnDeath事件），敌人立方体需要展示“死亡动画”：**下沉（translate Y-0.5）并变灰（材质变灰）**，持续2秒后消失。玩家立方体则直接变为半透明，然后2秒后重新生成（或进入Checkpoint，此逻辑由GameplayProgrammerAgent处理，我只需要提前定义死亡的视觉状态）。
- **与玩家状态机对齐：**
    - **Idle**：立方体无变化，或轻微上下浮动（待定，M1可以不做）。
    - **Move**：立方体正常移动，无特殊视觉变化。
    - **Attack**：玩家立方体**整体沿Z轴旋转-15度**，模拟挥砍动作。攻击判定碰撞盒激活。
    - **Dodge**：玩家立方体**瞬间缩小（scale=0.5）并沿当前输入方向快速平移一段距离**，模拟翻滚闪避。然后恢复原状。这个平移由GameplayProgrammerAgent处理移动逻辑，我负责定义“缩小”作为闪避的视觉反馈。
    - **Hit**：玩家立方体**闪烁红色**，并**沿攻击方向后退0.3米**。后退由GameplayProgrammerAgent处理，我负责定义“闪烁”和“后退”的视觉触发。
    - **Death**：玩家立方体**变为半透明**，2秒后重置。敌人立方体**下沉并变灰**。

### 3. 我的交付清单

我将输出一个字符美术规范文档，用于指导当前M1的开发和后续M2的美术资源导入。

#### 交付物：M1 字符美术视觉规范 (`character_art_specs.md`)

- **内容覆盖：**
    - **视觉替换原则：** 所有角色、敌人、道具在M1阶段使用引擎默认Cube。视觉差异仅通过**颜色、透明度、缩放和动态变换**实现。
    - **角色立方体模板：**
        - **玩家立方体：** 大小 `1.0 x 1.0 x 1.0`，颜色 `#4A90E2`（亮蓝色），材质为默认漫反射。
        - **敌人立方体：** 大小 `1.0 x 1.0 x 1.0`，颜色 `#D32F2F`（深红色），材质为默认漫反射。
        - **攻击判定碰撞盒：** 大小 `2.0 x 1.0 x 1.0`，颜色 `#00FF00`（亮绿色，半透明，Alpha=0.3），位置相对于玩家立方体 `(1.0, 0, 0)` 偏移。**此碰撞盒仅在进入Attack状态时激活并可见**。
    - **状态驱动视觉反馈表：**

| 状态 | 玩家立方体 | 敌人立方体 | 触发事件 |
| :--- | :--- | :--- | :--- |
| **Idle** | 无变化 | 无变化 | - |
| **Move** | 无变化 | 无变化 | - |
| **Attack** | 绕Z轴旋转-15度，持续0.3秒后回正 | 无变化 | 玩家输入攻击键 |
| **Dodge** | 缩小至0.5，持续0.2秒后恢复 | 无变化 | 玩家输入空格键 |
| **Hit** | 闪烁红色（#FF0000），持续0.2秒；沿攻击方向后退0.3米 | 闪烁红色（#FF0000），持续0.2秒 | 接收到OnHPDamaged事件 |
| **Death** | 变半透明（Alpha=0.3），2秒后重置 | 下沉0.5米，变灰（#666666），2秒后消失 | 接收到OnDeath事件 |
- **动画替代方案：** 上述所有变换（旋转、缩放、平移、颜色变化）均通过**Component在C++中每帧直接设置Transform和Material属性实现**。不需要导入任何FBX或动画文件。这是M1的硬性限制。
- **未来扩展性接口：** 所有依赖`Transform`和`Material`操作的代码逻辑，在M2阶段应当**封装到`CharacterAnimationComponent`** 中，以便后续替换为真正的Skeletal Animation。当前M1的C++代码应命名为“CharacterVisualFeedbackComponent”，并只负责触发上述简单的变换和材质动画。
- **命名规范：**
    - 玩家立方体实体：`PlayerCube`
    - 敌人立方体实体：`EnemyCube`
    - 玩家视觉反馈组件：`CharacterVisualFeedbackComponent`
    - 攻击碰撞盒实体：`AttackHitBox`

### 4. 依赖项与执行建议

- **我必须依赖的Agent：**
    - `GameplayProgrammerAgent`：实现`CharacterVisualFeedbackComponent`，该组件必须监听`OnHPDamaged`和`OnDeath`等EBus事件，并执行我定义的变换和材质修改。`PlayerStateComponent`在进入Attack/Dodge状态时，需要通知我的组件执行对应的旋转/缩放动画。
    - `TechnicalDirectorAgent`：确保EBus事件（如`OnPlayerStateChanged`、`OnHPDamaged`、`OnDeath`）的接口定义中，包含了足以区分玩家/敌人的`EntityId`参数，以便我的组件能正确响应。
    - `EditorToolsAgent`：在QAAgent进行测试前，需要在Editor中手动创建两个立方体实体（`PlayerCube`， `EnemyCube`），并为它们挂载`CharacterVisualFeedbackComponent`，并正确设置初始颜色。**这项操作需要手动进行或由EditorToolsAgent在安全沙箱中执行**。
- **依赖O3DE/MCP能力：** 需要MCP能够操作实体组件的`TransformComponent`和`MaterialComponent`属性。这通常由GameplayProgrammerAgent在C++中完成，但EditorToolsAgent在后续测试时可能需要使用MCP的`SetComponentProperty`工具来验证初始状态。
- **风险与缓解：**
    - **风险：** 攻击碰撞盒（AttackHitBox）的`SetLocalTransform`位置计算错误，导致无法命中敌人。
    - **缓解：** GameplayProgrammerAgent需要根据玩家立方体当前的旋转方向，正确计算攻击碰撞盒的前方偏移。我建议 GameplayProgrammerAgent 在实现时，将攻击碰撞盒作为玩家立方体的子实体（Child Entity），并设置相对偏移 `(1.0, 0, 0)`。这样，当父实体旋转时，碰撞盒会自动跟随。这是O3DE的标准做法。
- **下一步执行建议：**
    1.  `TechnicalDirectorAgent` 应审查我的视觉反馈表，确保所需的EBus事件已定义或计划定义。
    2.  `GameplayProgrammerAgent` 应在实现`PlayerStateComponent`和`CombatComponent`时，预留出“通知视觉反馈组件”的接口。例如，当进入Attack状态时，触发一个`OnRequestVisualFeedback`事件，参数为`FeedbackType::Attack`。
    3.  `GameplayProgrammerAgent` 负责实现`CharacterVisualFeedbackComponent`，该组件监听`OnHPDamaged`、`OnDeath`和`OnRequestVisualFeedback`事件，并执行对应的立方体变换。

### 5. 设计文档规范输出 (design_doc_spec)

```json
{
  "design_doc_spec": {
    "version": 1,
    "summary": "为M1核心循环定义字符美术视觉规范和动画替代方案，基于引擎默认立方体实现Souls-like核心战斗反馈。",
    "source_agents": ["CharacterArtAgent"],
    "modules": ["core_loop", "stats_balance"],
    "files": [
      {
        "path": "maf/design/character_art/m1_character_visual_specs.md",
        "content": "# M1 Character Art Visual Spec & Animation Proxy\n\n## Principle\nAll characters are engine default Cubes. Visual differentiation and dynamic feedback are achieved through Transform (position, rotation, scale) and Material (color, opacity) manipulation at runtime.\n\n## Character Templates\n\n| Role | Entity Name | Default Size | Default Color (Hex) | Default Material |\n| :--- | :--- | :--- | :--- | :--- |\n| Player | `PlayerCube` | 1.0 x 1.0 x 1.0 | `#4A90E2` (Bright Blue) | Default Lambert |\n| Enemy | `EnemyCube` | 1.0 x 1.0 x 1.0 | `#D32F2F` (Deep Red) | Default Lambert |\n| Attack Hitbox | `AttackHitBox` | 2.0 x 1.0 x 1.0 | `#00FF00` (Green, Alpha=0.3) | Default Lambert (Transparent) |\n\n**AttackHitBox Position:** Offset of `(1.0, 0, 0)` relative to `PlayerCube`'s center. It MUST be a child entity of `PlayerCube` so its orientation follows the player.\n\n## State-to-Visual-Feedback Mapping\n\n| State | Player Visual | Enemy Visual | Trigger Event | Duration |\n| :--- | :--- | :--- | :--- | :--- |\n| **Idle** | None | None | - | - |\n| **Move** | None | None | - | - |\n| **Attack** | Rotate -15deg around Z-axis (Yaw) then snap back | None | `OnRequestVisualFeedback(Attack)` | 0.3s |\n| **Dodge** | Scale to 0.5, translate along input direction, then recover | None | `OnRequestVisualFeedback(Dodge)` | 0.2s |\n| **Hit** | Flash Red (#FF0000), translate back 0.3m along attack direction | Flash Red (#FF0000) | `OnHPDamaged(EntityId)` | 0.2s |\n| **Death** | Fade to Transparent (Alpha=0.3), then reset | Sink -0.5m in Y, fade to Gray (#666666), then deactivate | `OnDeath(EntityId)` | 2.0s |\n\n## Animation Proxy Scheme (M1 only, no FBX)\nAll visual feedback listed above MUST be implemented by a C++ component (`CharacterVisualFeedbackComponent`) that directly manipulates:\n- `TransformComponent`: for rotation, scale, and position offsets.\n- `MaterialComponent` (or direct material overrides): for color and transparency changes.\n\nNo animation graph, blend tree, or motion matching is used.\n\n## Future Extensibility Boundary\nAll code that manipulates Transform/Material for visual feedback purposes MUST be isolated within a single component named `CharacterVisualFeedbackComponent`. In M2, this component will be extended to call a `CharacterAnimationComponent` that manages skeletal animations. The M1 API (listening to `OnHPDamaged`, `OnDeath`, `OnRequestVisualFeedback`) should remain stable.\n\n## Naming Conventions\n- Player Entity: `PlayerCube`\n- Enemy Entity: `EnemyCube`\n- Visual Feedback Component: `CharacterVisualFeedbackComponent`\n- Attack Hitbox Entity: `AttackHitBox` (child of `PlayerCube`)\n- EBus Event for requesting visual feedback (introduced by GameplayProgrammerAgent): `OnRequestVisualFeedback` with parameter `VisualFeedbackType` (Attack, Dodge).",
        "validation_notes": [
          "GameplayProgrammerAgent must implement `CharacterVisualFeedbackComponent` and subscribe to `OnHPDamaged`, `OnDeath`, and `OnRequestVisualFeedback` EBus events.",
          "TechnicalDirectorAgent must ensure `OnHPDamaged` and `OnDeath` EBus events include the `EntityId` of the affected entity.",
          "GameplayProgrammerAgent must ensure the `AttackHitBox` entity is a child of `PlayerCube` in the prefab/entity hierarchy so its transform follows the player rotation.",
          "EditorToolsAgent will need to manually create entities `PlayerCube` and `EnemyCube` in Editor and attach the `CharacterVisualFeedbackComponent` for testing."
        ]
      }
    ],
    "validation_notes": [
      "This spec defines the M1 visual feedback contract. All visual feedback for core combat (Hit, Death, Attack, Dodge) is now specified. The use of child entity for attack hitbox ensures correct orientation. The naming convention is established for all subsequent code agents.",
      "No blocking questions remain for CharacterArtAgent. I assume the EBus events for health and damage will be defined by TechnicalDirectorAgent."
    ]
  }
}
```

---
