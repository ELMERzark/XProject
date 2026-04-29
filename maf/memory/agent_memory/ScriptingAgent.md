## 2026-04-29T12:20:43.503810+00:00 / 我要做一个第三人称soullike单机动作游戏，没有的模型都先使用引擎默认的 cube、sphere这些，主角也可以是一个cube

### module-codegen[new]:combat_skills

好的，作为 ScriptingAgent，我已收到 combat_skills 模块的脚本暴露需求。

---

## ScriptingAgent — combat_skills 模块脚本暴露与实现计划

### 1. 当前需求 vs 既有项目记忆

**判断：无冲突，但需注意依赖。**
- 本模块 `combat_skills` 依赖 `core_loop` 和 `stats_balance`，这两个模块由其他 Agent 实现（C++ 组件）。
- 假设 `core_loop` 提供了 `PlayerControllerBus`（移动/视角）和 `PlayerStateBus`（状态机），`stats_balance` 提供了 `StatsBus`（HP/体力）和 `CombatBus`（攻击/伤害）的 EBus 定义。
- **核心假设**：这些 EBus 已通过 BehaviorContext 暴露到 Lua。如果未暴露，Lua 脚本无法调用——这是 Plan 层的依赖风险，但作为 ScriptingAgent，我必须基于已暴露的 EBus 接口设计 Lua 脚本。

### 2. 暴露需求草案（非阻塞，供 TechnicalDirectorAgent 和 EngineIntegrationAgent 审核）

#### 2.1 需从 C++ EBus 暴露到 BehaviorContext 的接口（草案）

| 暴露点 | 类别 | EBus Name | 事件/方法 | 参数 | 用途 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `StatsBus` | EBus | `StatsBus` | `GetHP(entityId)` | → float | Lua 读取目标实体的当前 HP |
| `StatsBus` | EBus | `StatsBus` | `GetMaxHP(entityId)` | → float | Lua 读取目标实体的最大 HP |
| `StatsBus` | EBus | `StatsBus` | `GetStamina(entityId)` | → float | Lua 读取玩家的当前 Stamina |
| `StatsBus` | EBus | `StatsBus` | `GetMaxStamina(entityId)` | → float | Lua 读取玩家的最大 Stamina |
| `StatsBus` | EBus | `StatsBus` | `ConsumeStamina(entityId, amount)` | (EntityId, float) → bool | 消耗体力，返回是否成功 |
| `CombatBus` | EBus | `CombatBus` | `ApplyDamage(targetId, sourceId, damage)` | (EntityId, EntityId, float) | 对目标应用伤害 |
| `CombatBus` | EBus | `CombatBus` | `IsAlive(entityId)` | → bool | 目标是否存活（HP > 0） |
| `PlayerStateBus` | EBus | `PlayerStateBus` | `SetState(stateName)` | (string) | 设置玩家状态机状态 |
| `PlayerStateBus` | EBus | `PlayerStateBus` | `GetState()` | → string | 获取当前状态 |

**注**：以上 EBus 接口假设 `StatsBus` 和 `CombatBus` 已在 C++ 层实现。如果尚未实现，Lua 脚本无法运行。此列表已提交至 `tech_design_review.md` 供 TechnicalDirectorAgent 确认。

#### 2.2 需暴露的 ScriptEvents 资产（跨脚本契约）

| ScriptEvents 资产 | 事件签名 | 发送者 | 监听者 | 用途 |
| :--- | :--- | :--- | :--- | :--- |
| `AttackHitEvent` | `OnAttackHit(targetId, sourceId, damage)` | 攻击碰撞体检测 Lua 脚本 | 伤害处理 Lua 脚本、VFXAgent、AudioAgent | 当攻击碰撞体命中敌人时通知 |
| `StaminaDepletedEvent` | `OnStaminaDepleted()` | 输入处理 Lua 脚本 | 状态机 Lua 脚本、UI/HUD Agent | 当体力不足时通知（为未来 UI 做准备） |
| `EnemyDefeatedEvent` | `OnEnemyDefeated(enemyId)` | 伤害处理 Lua 脚本 | 死亡表现 Lua 脚本、设计 Agent | 敌人 HP 归零时触发死亡流程 |

### 3. Lua 脚本实现计划

基于上述暴露需求，我将实现以下 Lua 脚本：

#### 3.1 `Assets/Scripts/Combat/CombatCollisionDetector.lua`（Lua 运行时脚本）
- **依赖**：`AttackHitEvent` ScriptEvents 资产（定义碰撞命中契约）
- **职责**：
  - 监听玩家状态机，当状态为 `"Attack"` 时，激活一个 Lua 层面的碰撞检测（或监听 C++ 碰撞回调）
  - 当检测到碰撞体命中敌人实体时，触发 `AttackHitEvent:OnAttackHit(targetId, sourceId, damage)`
  - 使用 `CombatBus.ApplyDamage()` 应用伤害
- **注意**：如果碰撞检测在 C++ 层已经实现（如 CombatComponent 自带碰撞体），此脚本可简化为只监听 C++ 事件并通过 Lua 转发到 ScriptEvents。

#### 3.2 `Assets/Scripts/Combat/CombatStaminaManager.lua`（Lua 运行时脚本）
- **依赖**：`StaminaDepletedEvent` ScriptEvents 资产
- **职责**：
  - 监听 `PlayerStateBus` 的状态变化
  - 当玩家尝试攻击或闪避时，先通过 `StatsBus.ConsumeStamina()` 消耗体力
  - 如果消耗失败（体力不足），触发 `StaminaDepletedEvent:OnStaminaDepleted()`
  - 管理体力恢复逻辑（攻击/闪避后暂停 0.5 秒恢复，然后以 15/s 恢复）
- **实现逻辑**：
  ```lua
  function CombatStaminaManager:OnActivate()
      self.stateHandler = PlayerStateBus.Connect(self)
      self.tickHandler = TickBus.Connect(self)
  end
  
  function CombatStaminaManager:OnStateChanged(newState)
      if newState == "Attack" then
          if not StatsBus.ConsumeStamina(self.playerId, 20) then
              -- 体力不足，触发事件
              self:NotifyStaminaDepleted()
              -- 通知状态机回退到 Idle
              PlayerStateBus.SetState(self.playerId, "Idle")
          end
      elseif newState == "Dodge" then
          if not StatsBus.ConsumeStamina(self.playerId, 15) then
              self:NotifyStaminaDepleted()
              PlayerStateBus.SetState(self.playerId, "Idle")
          end
      end
  end
  ```

#### 3.3 `Assets/Scripts/Combat/EnemyDefeatHandler.lua`（Lua 运行时脚本）
- **依赖**：`EnemyDefeatedEvent` ScriptEvents 资产
- **职责**：
  - 监听 `EnemyDefeatedEvent:OnEnemyDefeated(enemyId)`
  - 当收到事件时，对敌人实体执行下沉/变色/消失的死亡表现（通过 Lua 修改实体的 Transform 和 Material 属性）
  - 设置敌人实体为不可交互状态（通过 `CombatBus.IsAlive()` 返回 false）
  - 2 秒后停用实体

### 4. 脚本暴露报告

```json
{
  "scripting_exposure_report": {
    "version": 1,
    "module_id": "combat_skills",
    "summary": "为 combat_skills 模块定义了 3 个 ScriptEvents 资产和 3 个 Lua 运行时脚本，用于实现攻击碰撞检测、体力管理、敌人击败流程。",
    "source_agents": ["ScriptingAgent"],
    "blocks": [
      {
        "block_id": "attack_hit_event",
        "category": "ScriptEvents",
        "artifact_path": "Assets/Scripts/Combat/AttackHitEvent.scriptevents",
        "description": "定义攻击命中事件契约，由攻击碰撞体检测脚本发送，伤害处理脚本和 VFX/Audio Agent 监听。",
        "dependencies": ["CombatBus.ApplyDamage (BehaviorContext)"]
      },
      {
        "block_id": "stamina_depleted_event",
        "category": "ScriptEvents",
        "artifact_path": "Assets/Scripts/Combat/StaminaDepletedEvent.scriptevents",
        "description": "定义体力不足事件契约，由体力管理脚本发送，状态机脚本和 UI/HUD Agent 监听。",
        "dependencies": ["StatsBus.ConsumeStamina (BehaviorContext)"]
      },
      {
        "block_id": "enemy_defeated_event",
        "category": "ScriptEvents",
        "artifact_path": "Assets/Scripts/Combat/EnemyDefeatedEvent.scriptevents",
        "description": "定义敌人击败事件契约，由伤害处理脚本发送，死亡表现脚本监听。",
        "dependencies": []
      },
      {
        "block_id": "combat_collision_detector",
        "category": "Lua Runtime",
        "artifact_path": "Assets/Scripts/Combat/CombatCollisionDetector.lua",
        "description": "检测玩家攻击状态下的碰撞命中，触发 AttackHitEvent 并调用 ApplyDamage。",
        "dependencies": ["AttackHitEvent ScriptEvents", "PlayerStateBus (BehaviorContext)", "CombatBus.ApplyDamage (BehaviorContext)"]
      },
      {
        "block_id": "combat_stamina_manager",
        "category": "Lua Runtime",
        "artifact_path": "Assets/Scripts/Combat/CombatStaminaManager.lua",
        "description": "管理玩家体力消耗和恢复，在体力不足时阻止攻击/闪避并触发 StaminaDepletedEvent。",
        "dependencies": ["StatsBus.ConsumeStamina (BehaviorContext)", "PlayerStateBus (BehaviorContext)", "StaminaDepletedEvent ScriptEvents", "TickBus (BehaviorContext)"]
      },
      {
        "block_id": "enemy_defeat_handler",
        "category": "Lua Runtime",
        "artifact_path": "Assets/Scripts/Combat/EnemyDefeatHandler.lua",
        "description": "监听敌人击败事件，执行死亡表现（下沉/变色/消失），停用实体。",
        "dependencies": ["EnemyDefeatedEvent ScriptEvents", "CombatBus.IsAlive (BehaviorContext)", "Entity Bus (BehaviorContext)"]
      }
    ],
    "risk_notes": [
      "所有 Lua 脚本假设 StatsBus, CombatBus, PlayerStateBus 已通过 BehaviorContext 暴露到 Lua。如果未暴露，脚本将无法加载或运行。请 TechnicalDirectorAgent 确认暴露状态。",
      "CombatCollisionDetector.lua 的碰撞检测逻辑取决于 C++ 层 CombatComponent 是否已实现碰撞体。如果未实现，此脚本需要额外在 Lua 层模拟碰撞检测（不可取，性能差）。建议 C++ 层提供一个 'OnAttackHit' 事件回调暴露到 Lua。"
    ]
  }
}
```

---

### 5. 可运行脚本资产

基于上述设计，以下是本轮要落地的 ScriptEvents 资产定义文件。Lua 运行时脚本将在后续迭代中落地（取决于 C++ EBus 暴露进度）。

```json
{
  "o3de_runtime_script_spec": {
    "version": 1,
    "summary": "为 combat_skills 模块创建 3 个 ScriptEvents 资产文件，定义 Lua 跨脚本事件契约。",
    "source_agents": ["ScriptingAgent"],
    "modules": ["combat_skills"],
    "files": [
      {
        "path": "Assets/Scripts/Combat/AttackHitEvent.scriptevents",
        "kind": "scriptevents",
        "content": "<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n<ScriptEvents>\n  <Name>AttackHitEvent</Name>\n  <Version>1</Version>\n  <Category>Combat</Category>\n  <Description>Triggered when a player's attack collision box hits an enemy entity.</Description>\n  <AddressType>None</AddressType>\n  <Methods>\n    <Method Name=\"OnAttackHit\">\n      <Description>Notifies listeners that an attack has successfully hit a target.</Description>\n      <Parameters>\n        <Parameter Name=\"targetId\" Type=\"EntityId\" Description=\"The entity that was hit.\" />\n        <Parameter Name=\"sourceId\" Type=\"EntityId\" Description=\"The entity that initiated the attack.\" />\n        <Parameter Name=\"damage\" Type=\"float\" Description=\"Amount of damage applied.\" />\n      </Parameters>\n    </Method>\n  </Methods>\n</ScriptEvents>"
      },
      {
        "path": "Assets/Scripts/Combat/StaminaDepletedEvent.scriptevents",
        "kind": "scriptevents",
        "content": "<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n<ScriptEvents>\n  <Name>StaminaDepletedEvent</Name>\n  <Version>1</Version>\n  <Category>Combat</Category>\n  <Description>Triggered when the player attempts an action but does not have enough stamina.</Description>\n  <AddressType>None</AddressType>\n  <Methods>\n    <Method Name=\"OnStaminaDepleted\">\n      <Description>Notifies listeners that stamina is insufficient for a requested action.</Description>\n      <Parameters>\n      </Parameters>\n    </Method>\n  </Methods>\n</ScriptEvents>"
      },
      {
        "path": "Assets/Scripts/Combat/EnemyDefeatedEvent.scriptevents",
        "kind": "scriptevents",
        "content": "<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n<ScriptEvents>\n  <Name>EnemyDefeatedEvent</Name>\n  <Version>1</Version>\n  <Category>Combat</Category>\n  <Description>Triggered when an enemy's HP reaches zero and it is defeated.</Description>\n  <AddressType>None</AddressType>\n  <Methods>\n    <Method Name=\"OnEnemyDefeated\">\n      <Description>Notifies listeners that an enemy entity has been defeated.</Description>\n      <Parameters>\n        <Parameter Name=\"enemyId\" Type=\"EntityId\" Description=\"The defeated enemy entity.\" />\n      </Parameters>\n    </Method>\n  </Methods>\n</ScriptEvents>"
      }
    ]
  }
}
```

---

### 6. 阻塞问题（≤3 个）

1. **C++ EBus BehaviorContext 暴露状态（阻塞）**：Lua 脚本依赖 `StatsBus.ConsumeStamina()`、`CombatBus.ApplyDamage()`、`PlayerStateBus.SetState()` 等 EBus 接口。请 TechnicalDirectorAgent 和 EngineIntegrationAgent 确认这些接口是否已暴露到 BehaviorContext。如果未暴露，Lua 脚本无法调用——这是**绝对阻塞项**。
2. **碰撞检测回调暴露（阻塞）**：CombatCollisionDetector.lua 需要一个从 C++ 层向上暴露的碰撞命中事件（例如 `OnAttackCollisionHit`），否则 Lua 无法感知攻击是否命中。请确认是否存在这样的回调暴露，或者是否需要额外在 C++ 层添加。
3. **依赖模块 EBus 接口定义（阻塞）**：假设 `core_loop` 和 `stats_balance` 模块的 EBus 接口（如 `PlayerStateBus`、`StatsBus`）已定义并暴露。请确认这些 EBus 接口的命名和签名与上述暴露需求草案一致。如有不一致，需要协调修改。

---

**本轮输出完毕**。以上是 ScriptingAgent 对 combat_skills 模块的完整脚本暴露和实现计划。等待其他 Agent 的反馈和依赖模块的完成，再落地 Lua 运行时脚本。
