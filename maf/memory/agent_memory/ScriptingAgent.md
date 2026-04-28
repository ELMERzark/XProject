## 2026-04-28T09:29:21.941660+00:00 / 我要做一个第三人称动作原型

### specialist-execution

好的，ScriptingAgent 已接收任务。

---

### 1. 我理解的目标

根据 ProducerAgent 的任务拆解和上游 CreativeDirector/GameDirector 的设计输入，我的具体职责是：

- 为“攻击命中反馈”这一特定游戏性逻辑，编写一个 **Lua 脚本**。
- 该脚本将在 **命中事件发生时被触发**，并驱动一系列非核心逻辑的反馈行为（视觉、音效、摄像机震动）。
- 作为 ScriptingAgent，我的产出是 `/scripts/HitReaction.lua`，它将被挂载到玩家角色或专用的反馈管理器上。

### 2. 当前需求如何兼容已有系统（道具、背包、交互、数据和 EBus 契约）

- **道具/背包系统**：本原型无道具/背包系统，无冲突。
- **交互系统**：本原型仅涉及攻击-受击交互，无复杂的通用交互系统（如对话、拾取），无冲突。
- **数据和命名**：我将严格遵循上游定义的命名规范。
    - **命名**：遵循 `Player_`, `Combat_`, `Feedback_` 等前缀。
    - **EBus 事件**：我将监听 `CombatBus` 的 `OnHit` 事件，并调用 `CameraBus` 和 `AudioBus` 来触发反馈。
    - **脚本文件名**：我的脚本将被命名为 `HitReaction.lua`，符合 CreativeDirector 的严肃基调（而非 `FunnyHit.lua`）。
- **EBus 契约**：我的脚本是 **EBus 事件的消费者**。我依赖于已有定义（或即将由 SystemDesignerAgent 定义）的 EBus 契约：
    - **输入契约（我监听什么）**：
        - `CombatBus.OnHit` (带有参数：`TargetId`, `HitPoint`, `Damage`)。
    - **输出契约（我调用什么）**：
        - `CameraBus.Shake` (参数：强度、持续时间)。
        - `AudioBus.PlaySound` (参数：SoundAssetId, Position)。
        - `ParticleBus.Spawn` (参数：EffectId, Transform)。
    - **兼容性声明**：我的脚本纯粹基于事件和接口，不依赖任何具体组件或 Actor 的实现细节。只要 `CombatBus.OnHit` 被正确广播，我的脚本就能工作。这确保了与未来系统升级的兼容性。

### 3. 我的交付清单

**交付物 1：`/scripts/HitReaction.lua`**

这是一个简单的 Lua 脚本，逻辑流程如下：

```lua
-- HitReaction.lua - 监听 CombatBus.OnHit 事件并触发多通道反馈

local HitReaction = {
    Properties = {
        CameraShakeIntensity = 0.05,
        CameraShakeDuration = 0.1,
        HitSoundAssetId = "sounds/hit_default.wav",
        HitParticleEffectId = "particles/hit_spark.pfx",
    }
}

function HitReaction:OnActivate()
    -- 1. 连接到 CombatBus，监听攻击命中事件
    self.combatBusHandler = CombatBus.Connect(self, self.entityId)
end

function HitReaction:OnDeactivate()
    -- 2. 断开总线连接
    if self.combatBusHandler then
        self.combatBusHandler:Disconnect()
        self.combatBusHandler = nil
    end
end

function HitReaction:OnHit(targetId, hitPosition, damage)
    -- 3. 触发摄像机震动（通过 CameraBus）
    local cameraComponent = CameraBus.GetCameraComponent()
    if cameraComponent then
        CameraBus.Shake(cameraComponent, self.Properties.CameraShakeIntensity, self.Properties.CameraShakeDuration)
    end

    -- 4. 在世界空间播放音效（通过 AudioBus）
    AudioBus.PlaySound(self.Properties.HitSoundAssetId, hitPosition)

    -- 5. 在命中位置生成粒子特效（通过 ParticleBus）
    ParticleBus.Spawn(self.Properties.HitParticleEffectId, Transform.CreateFromPosition(hitPosition))

    -- 6. 打印日志，方便调试和 QA 验证
    Debug.Log("HitReaction: Hit detected on " .. tostring(targetId) .. " at " .. tostring(hitPosition))
end

return HitReaction
```

**交付物 2：`/design/ScriptSpec_HitReaction.md`（触发条件与参数表）**

如果工程师需要更详细的脚本规格，我会产出此文档，清晰描述脚本的触发条件、输入输出参数和可配置的属性（通过 Properties 表暴露）。

### 4. 依赖哪些其他 Agent 或 O3DE/MCP 能力

- **依赖的 Agent**：
    - **SystemDesignerAgent**：必须由它最终产出 `SystemBusContract.md`，确认 `CombatBus`、`CameraBus`、`AudioBus`、`ParticleBus` 上具体的事件名称和参数类型。我的脚本完全基于这些契约。
    - **GameplayProgrammerAgent**：它负责在 C++ 层的 `CombatComponent` 中实际广播 `CombatBus.OnHit` 事件。我的脚本需要其事件正确发出才能被触发。
    - **EnvironmentArtAgent / EditorToolsAgent**：它们需要创建好音效资产 (`hit_default.wav`) 和粒子特效资产 (`hit_spark.pfx`) 并放置在正确的路径下，我的脚本才能加载它们。
- **O3DE/MCP 能力**：
    - 本轮**不需要** MCP 操作。我的工作仅涉及编写文本文件，不涉及直接在 O3DE Editor 中创建实体或组件。
    - **如果需要测试脚本**，我可以将其标记为 `dry-run / needs approval` 状态，建议 MCP 在 O3DE Editor 中创建一个 `Script Canvas` 组件并挂载此 Lua 脚本，但这应属于 QA 或 AutomationTestAgent 的职责范围。

### 5. 风险、验证方式、下一步执行建议

- **风险1：Lua 脚本无法连接到 EBus**。
    - **原因**：如果 EBus 名称写错（如大小写不匹配），或实体没有必要的 EBus 组件支持。
    - **验证方式**：编写一个`nil`安全检查（如检查`CameraBus.Shake`是否存在）。Artificially 触发`OnHit`事件并查看日志是否正常输出。QA 测试时应确保脚本属性被正确配置。
- **风险2：反馈延迟**。
    - **原因**：如果 Lua 脚本逻辑过于复杂（虽然本脚本极简），或引擎帧率过低。
    - **验证方式**：在 `HitReaction:OnHit()` 函数内增加时间戳日志，对比攻击触发时间与反馈实际执行时间。延迟应小于 50ms。如果不是，考虑将回调逻辑移至 C++ 层。
- **风险3：属性路径错误**。
    - **原因**：`HitSoundAssetId` 和 `HitParticleEffectId` 属性是字符串，如果资产路径或 ID 错误，反馈将无声/无画面。
    - **验证方式**：在脚本启用时，尝试对每个资产进行一次预加载验证（例如通过 `AudioBus.IsValidSoundAssetId`），若无效，输出清晰的警告日志。
- **下一步执行建议**：
    1.  **立即行动**：我将输出 `/scripts/HitReaction.lua` 文件。
    2.  **等待输入**：我需要等待 **SystemDesignerAgent** 的 `SystemBusContract.md` 最终版本，以便确认我脚本中使用的 EBus 事件名称和参数类型是否完全匹配。
    3.  **启动下游**：当我确定契约后，我的脚本可以直接被 **GameplayProgrammerAgent** 集成到其攻击逻辑中，作为 `OnHit` 事件的回调。
    4.  **测试计划**：建议 **QAAgent** 在 `QA_TestPlan.md` 中增加一个测试用例：*“测试攻击木桩后，屏幕是否震动、音效是否播放、粒子是否在命中位置生成”*。
