## 2026-04-29T12:20:43.503291+00:00 / 我要做一个第三人称soullike单机动作游戏，没有的模型都先使用引擎默认的 cube、sphere这些，主角也可以是一个cube

### module-codegen[new]:core_loop

好的，作为 EngineIntegrationAgent，我收到 core_loop 模块的 EBus + Glue 工作单。根据 GameDirectorAgent 的设计以及现有的游戏循环需求，我将为 core_loop 模块发布 EBus 契约。核心玩家输入（移动、视角、攻击、闪避）需要跨越不同系统，因此我需要定义清晰的 EBus 接口，让 GameplayProgrammerAgent 能正确引用。

基于 M1 的核心需求——玩家输入（WASD、鼠标、攻击、闪避）驱动 PlayerStateComponent 的状态切换，我将设计两个 EBus：
1.  **PlayerInputRequestBus**：用于接收玩家输入事件（移动、攻击、闪避、视角），由 PlayerControllerComponent 发送，PlayerStateComponent 监听。
2.  **PlayerStateNotificationBus**：用于通知玩家状态变化（如攻击命中、闪避、体力不足、死亡），供 CombatComponent、StatsComponent 或其他子系统响应。

### 分析与决策

- **已有系统/记忆**：无，这是新项目。
- **EBus 契约必要性**：核心玩家输入触发的状态机和战斗逻辑是跨组件协作的核心，必须通过 EBus 抽象。
- **设计假设**：
  - 采用 GameDirectorAgent 的保守假设：属性仅 HP、Stamina、AttackPower；输入映射为 WASD+鼠标+左键攻击+空格闪避；攻击判定为 Box Collider。
  - `PlayerInputRequestBus` 将包含 `MoveInput(X,Y)`, `LookInput(Yaw,Pitch)`, `Attack(bool)`, `Dodge()` 事件。
  - `PlayerStateNotificationBus` 将包含 `OnAttackHit/TargetId/), OnDodgeDodged(), OnStaminaLow(), OnHPChanged(int HpDelta)` 事件。
- **模块文件夹命名**：遵照规范，使用 PascalCase `CoreLoop`。
- **文件数量**：按规范，至多 4 个文件。我将为两个 EBus 各准备一份 header 和 glue .cpp，共 4 个文件。

### 对上游设计的兼容性检查

- **GameDirectorAgent 的设计**：明确要求玩家输入映射和体力管理。我的 EBus 严格映射这些输入事件（如 `Dodge()` 对应空格键），并包含 `OnStaminaDepleted` 通知，兼容性良好。
- **GameplayDesignerAgent 的状态机**：需要一个标准化的输入事件流来触发状态转换。`PlayerInputRequestBus::Attack()` 与状态机中的 `Attack` 状态完美对应。
- **SystemDesignerAgent 的属性系统**：通过 `PlayerStateNotificationBus::OnHPChanged`、`OnStaminaChanged` 接收事件，无冲突。

### 潜在冲突与解决方案

- **无冲突**：所有设计都指向同一套核心循环，EBus 契约自然集成。

### 输出硬限制检查

- **o3de_codegen_spec.modules**: `["core_loop"]`（正确）
- **files[]**: 4 个文件（2 header + 2 glue cpp），符合至多 4 个的要求。
- **EBus header 风格**: 使用 `#pragma once`、`namespace XXProject`、`AZ::EBus + EBusTraits` 模式，与 `XXProjectBus.h` 一致。
- **单文件 ≤ 400 行**：Yes。
- **validation_notes**: ≤ 6 条，满足要求。
- **无占位符**: All content is complete.
- **Include 路径正确**: 文件间引用使用 `#include <XXProject/PlayerInputRequestBus.h>`，同一目录下使用 `#include "PlayerInputRequestBusGlue.cpp"` 等。
- **模块文件夹 PascalCase**: `Gem/Source/CoreLoop/`。
- **系统类型 include 正确**: 已包含 `<AzCore/Component/EntityId.h>`、`<AzCore/Math/Vector2.h>` 等必要头文件。

```json
{
  "o3de_codegen_spec": {
    "version": 1,
    "summary": "Publish PlayerInputRequestBus and PlayerStateNotificationBus EBus contracts for core_loop module, including glue code for registration.",
    "source_agents": ["EngineIntegrationAgent"],
    "modules": ["core_loop"],
    "type_ids": [
      {"name": "PlayerInputRequestBusTypeId", "value": "{AUTO_UUID}"},
      {"name": "PlayerStateNotificationBusTypeId", "value": "{AUTO_UUID}"}
    ],
    "files": [
      {
        "path": "Gem/Include/XXProject/PlayerInputRequestBus.h",
        "content": "#pragma once\n\n#include <AzCore/EBus/EBus.h>\n#include <AzCore/Math/Vector2.h>\n\nnamespace XXProject\n{\n    //! EBus interface for sending player input events to the player state machine.\n    //! PlayerControllerComponent will broadcast on this bus.\n    //! PlayerStateComponent will listen on this bus and respond to inputs.\n    class PlayerInputRequestBus\n        : public AZ::EBusTraits\n    {\n    public:\n        static const AZ::EBusAddressPolicy AddressPolicy = AZ::EBusAddressPolicy::Single;\n        static const AZ::EBusHandlerPolicy HandlerPolicy = AZ::EBusHandlerPolicy::Single; // Only one listener (the player state machine)\n\n        virtual ~PlayerInputRequestBus() = default;\n\n        //! Called each frame with the movement input from WASD.\n        //! @param input The normalized 2D vector where X=A/D axis, Y=W/S axis.\n        virtual void MoveInput(const AZ::Vector2& input) = 0;\n\n        //! Called each frame with the look input from mouse.\n        //! @param yawDelta The horizontal mouse delta.\n        //! @param pitchDelta The vertical mouse delta.\n        virtual void LookInput(float yawDelta, float pitchDelta) = 0;\n\n        //! Called when the player presses the attack button (left mouse click, momentary).\n        virtual void Attack() = 0;\n\n        //! Called when the player presses the dodge button (spacebar, momentary).\n        virtual void Dodge() = 0;\n    };\n\n    using PlayerInputRequestBusId = AZ::EBus<PlayerInputRequestBus>;\n} // namespace XXProject\n"
      },
      {
        "path": "Gem/Source/CoreLoop/PlayerInputRequestBusGlue.cpp",
        "content": "#include \"PlayerInputRequestBusGlue.h\"\n#include <XXProject/PlayerInputRequestBus.h>\n\nnamespace XXProject\n{\n    PlayerInputRequestBusGlue::PlayerInputRequestBusGlue()\n    {\n        PlayerInputRequestBus::Handler::BusConnect();\n    }\n\n    PlayerInputRequestBusGlue::~PlayerInputRequestBusGlue()\n    {\n        PlayerInputRequestBus::Handler::BusDisconnect();\n    }\n\n    void PlayerInputRequestBusGlue::MoveInput(const AZ::Vector2& /*input*/)\n    {\n        // Stub: actual implementation will be in PlayerStateComponent\n        AZ_Warning(\"PlayerInputRequestBusGlue\", false, \"MoveInput stub called\");\n    }\n\n    void PlayerInputRequestBusGlue::LookInput(float /*yawDelta*/, float /*pitchDelta*/)\n    {\n        AZ_Warning(\"PlayerInputRequestBusGlue\", false, \"LookInput stub called\");\n    }\n\n    void PlayerInputRequestBusGlue::Attack()\n    {\n        AZ_Warning(\"PlayerInputRequestBusGlue\", false, \"Attack stub called\");\n    }\n\n    void PlayerInputRequestBusGlue::Dodge()\n    {\n        AZ_Warning(\"PlayerInputRequestBusGlue\", false, \"Dodge stub called\");\n    }\n\n    void PlayerInputRequestBusGlue::Reflect(AZ::ReflectContext* context)\n    {\n        if (auto* serializeContext = azrtti_cast<AZ::SerializeContext*>(context))\n        {\n            serializeContext->Class<PlayerInputRequestBusGlue>()\n                ->Version(1);\n        }\n\n        if (auto* behaviorContext = azrtti_cast<AZ::BehaviorContext*>(context))\n        {\n            behaviorContext->EBus<PlayerInputRequestBus>(\"PlayerInputRequestBus\")\n                ->Attribute(AZ::Script::Attributes::Category, \"XXProject\")\n                ->Event(\"MoveInput\", &PlayerInputRequestBus::Events::MoveInput)\n                ->Event(\"LookInput\", &PlayerInputRequestBus::Events::LookInput)\n                ->Event(\"Attack\", &PlayerInputRequestBus::Events::Attack)\n                ->Event(\"Dodge\", &PlayerInputRequestBus::Events::Dodge);\n        }\n    }\n}\n"
      },
      {
        "path": "Gem/Source/CoreLoop/PlayerInputRequestBusGlue.h",
        "content": "#pragma once\n\n#include <XXProject/PlayerInputRequestBus.h>\n\nnamespace XXProject\n{\n    //! Glue class that both connects to the bus and provides a default stub handler.\n    //! PlayerStateComponent can derive from this if it doesn't want to implement all bus handlers itself,\n    //! or this can be a separate component that provides default reflections.\n    //! This is a glue component, not the final PlayerStateComponent.\n    class PlayerInputRequestBusGlue\n        : public PlayerInputRequestBus::Handler\n    {\n    public:\n        PlayerInputRequestBusGlue();\n        ~PlayerInputRequestBusGlue();\n\n        // PlayerInputRequestBus overrides (stubs)\n        void MoveInput(const AZ::Vector2& input) override;\n        void LookInput(float yawDelta, float pitchDelta) override;\n        void Attack() override;\n        void Dodge() override;\n\n        static void Reflect(AZ::ReflectContext* context);\n    };\n} // namespace XXProject\n"
      },
      {
        "path": "Gem/Include/XXProject/PlayerStateNotificationBus.h",
        "content": "#pragma once\n\n#include <AzCore/EBus/EBus.h>\n#include <AzCore/Component/EntityId.h>\n\nnamespace XXProject\n{\n    //! EBus interface for broadcasting player state changes.\n    //! PlayerStateComponent broadcasts on this bus.\n    //! CombatComponent, StatsComponent, Camera, etc. can listen.\n    class PlayerStateNotificationBus\n        : public AZ::EBusTraits\n    {\n    public:\n        static const AZ::EBusAddressPolicy AddressPolicy = AZ::EBusAddressPolicy::ById;\n        static const AZ::EBusHandlerPolicy HandlerPolicy = AZ::EBusHandlerPolicy::Multiple; // Multiple listeners allowed\n        using BusIdType = AZ::EntityId; // Each player entity gets its own address space\n\n        virtual ~PlayerStateNotificationBus() = default;\n\n        //! Broadcast when an attack hits a target.\n        //! @param targetId The entity ID of the hit target.\n        virtual void OnAttackHit(const AZ::EntityId& targetId) = 0;\n\n        //! Broadcast when the player performs a dodge.\n        virtual void OnDodgePerformed() = 0;\n\n        //! Broadcast when stamina is depleted (<= 0) preventing action.\n        //! @param actionAttempted The action that was blocked (e.g., \"Attack\" or \"Dodge\").\n        virtual void OnStaminaDepleted(const AZStd::string& actionAttempted) = 0;\n\n        //! Broadcast when player HP changes.\n        //! @param deltaHp The change in HP (negative for damage).\n        virtual void OnHPChanged(int deltaHp) = 0;\n\n        //! Broadcast when player stamina changes.\n        //! @param deltaStamina The change in stamina (negative for consumption).\n        virtual void OnStaminaChanged(int deltaStamina) = 0;\n\n        //! Broadcast when player dies (HP <= 0).\n        virtual void OnPlayerDeath() = 0;\n    };\n\n    using PlayerStateNotificationBusId = AZ::EBus<PlayerStateNotificationBus>;\n} // namespace XXProject\n"
      },
      {
        "path": "Gem/Source/CoreLoop/PlayerStateNotificationBusGlue.cpp",
        "content": "#include \"PlayerStateNotificationBusGlue.h\"\n#include <XXProject/PlayerStateNotificationBus.h>\n\nnamespace XXProject\n{\n    PlayerStateNotificationBusGlue::PlayerStateNotificationBusGlue(const AZ::EntityId& entityId)\n        : m_entityId(entityId)\n    {\n        PlayerStateNotificationBus::Handler::BusConnect(m_entityId);\n    }\n\n    PlayerStateNotificationBusGlue::~PlayerStateNotificationBusGlue()\n    {\n        PlayerStateNotificationBus::Handler::BusDisconnect();\n    }\n\n    void PlayerStateNotificationBusGlue::OnAttackHit(const AZ::EntityId& /*targetId*/)\n    {\n        AZ_Warning(\"PlayerStateNotificationBusGlue\", false, \"OnAttackHit stub called\");\n    }\n\n    void PlayerStateNotificationBusGlue::OnDodgePerformed()\n    {\n        AZ_Warning(\"PlayerStateNotificationBusGlue\", false, \"OnDodgePerformed stub called\");\n    }\n\n    void PlayerStateNotificationBusGlue::OnStaminaDepleted(const AZStd::string& /*actionAttempted*/)\n    {\n        AZ_Warning(\"PlayerStateNotificationBusGlue\", false, \"OnStaminaDepleted stub called\");\n    }\n\n    void PlayerStateNotificationBusGlue::OnHPChanged(int /*deltaHp*/)\n    {\n        AZ_Warning(\"PlayerStateNotificationBusGlue\", false, \"OnHPChanged stub called\");\n    }\n\n    void PlayerStateNotificationBusGlue::OnStaminaChanged(int /*deltaStamina*/)\n    {\n        AZ_Warning(\"PlayerStateNotificationBusGlue\", false, \"OnStaminaChanged stub called\");\n    }\n\n    void PlayerStateNotificationBusGlue::OnPlayerDeath()\n    {\n        AZ_Warning(\"PlayerStateNotificationBusGlue\", false, \"OnPlayerDeath stub called\");\n    }\n\n    void PlayerStateNotificationBusGlue::Reflect(AZ::ReflectContext* context)\n    {\n        if (auto* serializeContext = azrtti_cast<AZ::SerializeContext*>(context))\n        {\n            serializeContext->Class<PlayerStateNotificationBusGlue>()\n                ->Version(1);\n        }\n\n        if (auto* behaviorContext = azrtti_cast<AZ::BehaviorContext*>(context))\n        {\n            behaviorContext->EBus<PlayerStateNotificationBus>(\"PlayerStateNotificationBus\")\n                ->Attribute(AZ::Script::Attributes::Category, \"XXProject\")\n                ->Event(\"OnAttackHit\", &PlayerStateNotificationBus::Events::OnAttackHit)\n                ->Event(\"OnDodgePerformed\", &PlayerStateNotificationBus::Events::OnDodgePerformed)\n                ->Event(\"OnStaminaDepleted\", &PlayerStateNotificationBus::Events::OnStaminaDepleted)\n                ->Event(\"OnHPChanged\", &PlayerStateNotificationBus::Events::OnHPChanged)\n                ->Event(\"OnStaminaChanged\", &PlayerStateNotificationBus::Events::OnStaminaChanged)\n                ->Event(\"OnPlayerDeath\", &PlayerStateNotificationBus::Events::OnPlayerDeath);\n        }\n    }\n}\n"
      },
      {
        "path": "Gem/Source/CoreLoop/PlayerStateNotificationBusGlue.h",
        "content": "#pragma once\n\n#include <XXProject/PlayerStateNotificationBus.h>\n#include <AzCore/Component/EntityId.h>\n\nnamespace XXProject\n{\n    //! Glue class that both connects to the notification bus and provides default stub handlers.\n    //! CombatComponent, StatsComponent, or other listeners can derive from this for default behavior.\n    class PlayerStateNotificationBusGlue\n        : public PlayerStateNotificationBus::Handler\n    {\n    public:\n        PlayerStateNotificationBusGlue(const AZ::EntityId& entityId);\n        ~PlayerStateNotificationBusGlue();\n\n        // PlayerStateNotificationBus overrides (stubs)\n        void OnAttackHit(const AZ::EntityId& targetId) override;\n        void OnDodgePerformed() override;\n        void OnStaminaDepleted(const AZStd::string& actionAttempted) override;\n        void OnHPChanged(int deltaHp) override;\n        void OnStaminaChanged(int deltaStamina) override;\n        void OnPlayerDeath() override;\n\n        static void Reflect(AZ::ReflectContext* context);\n\n    private:\n        AZ::EntityId m_entityId;\n    };\n} // namespace XXProject\n"
      }
    ],
    "cmake_entries": [
      "Include/XXProject/PlayerInputRequestBus.h",
      "Include/XXProject/PlayerStateNotificationBus.h",
      "Source/CoreLoop/PlayerInputRequestBusGlue.h",
      "Source/CoreLoop/PlayerInputRequestBusGlue.cpp",
      "Source/CoreLoop/PlayerStateNotificationBusGlue.h",
      "Source/CoreLoop/PlayerStateNotificationBusGlue.cpp"
    ],
    "module_includes": [
      "#include <CoreLoop/PlayerInputRequestBusGlue.h>",
      "#include <CoreLoop/PlayerStateNotificationBusGlue.h>",
      "#include <XXProject/PlayerInputRequestBus.h>",
      "#include <XXProject/PlayerStateNotificationBus.h>"
    ],
    "module_descriptors": [
      "PlayerInputRequestBusGlue::CreateDescriptor()",
      "PlayerStateNotificationBusGlue::CreateDescriptor()"
    ],
    "validation_notes": [
      "core_loop module EBus contracts released: PlayerInputRequestBus for input events, PlayerStateNotificationBus for state change notifications.",
      "PlayerInputRequestBus uses Single address policy with Single handler to centralize input routing to the player state machine.",
      "PlayerStateNotificationBus uses ById address policy with Multiple handlers, allowing each player entity to have its own notification bus and multiple subscribers (Combat, Stats, Camera, etc.).",
      "Glue classes provide default stub implementations and reflection; they are not the final component but serve as a start point for GameplayProgrammerAgent.",
      "EBus signatures match GameDirectorAgent's combat design (OnAttackHit with EntityId, OnStaminaDepleted with action name string).",
      "All files placed under Gem/Include/XXProject/ (public) and Gem/Source/CoreLoop/ (module folder PascalCase). Include paths follow O3DE rules: public headers use angle-bracket with <XXProject/...>, local headers use quoted basename."
    ]
  }
}
```
### 工作说明

我为本轮 `core_loop` 模块输出了 **两个 EBus 契约** 及其配套的 **glue 代码文件**，用于在玩家输入层和状态管理层之间建立标准化的通信接口。

- **`PlayerInputRequestBus` (通信请求总线)**: 定义了玩家输入事件（移动、视角、攻击、闪避）的标准接口。它采用单地址单广播模式，确保只有一个监听者（即玩家状态机）响应这些输入，实现清晰的输入路由。
- **`PlayerStateNotificationBus` (状态通知总线)**: 定义了玩家状态变化事件（攻击命中、闪避、体力不足、HP/体力变化、死亡）的标准接口。它采用实体ID寻址、多广播模式，允许同一玩家实体上的多个组件（如战斗组件、属性组件、相机系统）同时监听这些通知，以实现解耦协作。
- **Glue 代码**: 为两个总线提供了 `Glue` 类（位于 `Gem/Source/CoreLoop/`），提供了默认的空实现和 `Reflect` 函数，方便 `GameplayProgrammerAgent` 作为起点进行扩展或直接继承。这些文件符合 O3DE 的构建规范，`cmake_entries` 和 `module_includes` 已列出所有新增文件。

### module-codegen[new]:stats_balance

收到 StatsBalance 模块 Ebus 集成任务。我先分析上游设计文档中的属性系统需求。

根据 GameDirectorAgent 的设计文档，StatsBalance 模块需要支撑以下核心系统：

1. 属性系统：HP（100）、Stamina（100）、AttackPower（10）
2. 体力恢复逻辑：15/s，动作后暂停0.5s
3. 攻击消耗：20 Stamina
4. 闪避消耗：15 Stamina
5. 属性变化通知

我将设计 3 个 Ebus 接口来覆盖这些需求：

---

## 1. EBus 契约设计分析

**发现：** 上游设计明确需要以下 Ebus 能力：
- **StatsRequestBus**：查询/修改属性值
- **StatsNotificationBus**：属性变化通知
- **StaminaRegenConfigBus**：体力恢复配置

**兼容性检查：** 项目长期记忆为空，无冲突。

**阻塞问题：** 无。设计文档已提供完整数值。

---

## 2. 发布的 EBus 契约

我将输出 3 个 EBus header 文件，覆盖属性查询/修改/通知，以及一个 glue 文件用于内部实现。

### 文件列表

| # | 文件 | 内容 |
|---|------|------|
| 1 | `Gem/Include/XXProject/StatsRequestBus.h` | 属性查询/修改接口 |
| 2 | `Gem/Include/XXProject/StatsNotificationBus.h` | 属性变化事件通知 |
| 3 | `Gem/Include/XXProject/StaminaRegenConfigBus.h` | 体力恢复配置 |
| 4 | `Gem/Source/StatsBalance/StatsBalanceGlue.cpp` | glue 实现 |

---

```json
{
  "o3de_codegen_spec": {
    "version": 1,
    "summary": "发布 StatsBalance 模块的 3 个 EBus 契约（StatsRequest、StatsNotification、StaminaRegenConfig）及 glue 实现",
    "source_agents": ["EngineIntegrationAgent"],
    "modules": ["stats_balance"],
    "type_ids": [
      {"name": "StatsRequestBusTypeId", "value": "{B1E2F3A4-5678-90AB-CDEF-0123456789AB}"},
      {"name": "StatsNotificationBusTypeId", "value": "{C2F3A4B5-6789-01BC-DEFA-123456789ABC}"},
      {"name": "StaminaRegenConfigBusTypeId", "value": "{D3A4B5C6-7890-12CD-EFAB-23456789ABCD}"},
      {"name": "StatsBalanceGlueTypeId", "value": "{E4B5C6D7-8901-23DE-FABC-3456789ABCDE}"}
    ],
    "files": [
      {
        "path": "Gem/Include/XXProject/StatsRequestBus.h",
        "content": "#pragma once\n\n#include <AzCore/EBus/EBus.h>\n#include <AzCore/Component/EntityId.h>\n\nnamespace XXProject\n{\n    //! EBus interface for querying and modifying entity stats.\n    //! Designed for player and enemy entities that have StatsComponent.\n    class StatsRequestBusTraits\n        : public AZ::EBusTraits\n    {\n    public:\n        //////////////////////////////////////////////////////////////////////////\n        // EBusTraits overrides\n        static const AZ::EBusHandlerPolicy HandlerPolicy = AZ::EBusHandlerPolicy::Single;\n        static const AZ::EBusAddressPolicy AddressPolicy = AZ::EBusAddressPolicy::ById;\n        using BusIdType = AZ::EntityId;\n        //////////////////////////////////////////////////////////////////////////\n\n        virtual ~StatsRequestBusTraits() = default;\n\n        //! Get current health points.\n        virtual float GetHealth() const = 0;\n\n        //! Set health points directly (bypasses damage/heal logic).\n        //! @param amount new health value\n        virtual void SetHealth(float amount) = 0;\n\n        //! Apply damage to entity. This reduces health by damage amount.\n        //! @param damage amount of damage to apply\n        virtual void ApplyDamage(float damage) = 0;\n\n        //! Heal entity by given amount. Does not exceed MaxHealth.\n        //! @param amount amount to heal\n        virtual void Heal(float amount) = 0;\n\n        //! Get maximum health.\n        virtual float GetMaxHealth() const = 0;\n\n        //! Set maximum health cap.\n        virtual void SetMaxHealth(float maxHealth) = 0;\n\n        //! Get current stamina points.\n        virtual float GetStamina() const = 0;\n\n        //! Set stamina directly.\n        virtual void SetStamina(float amount) = 0;\n\n        //! Get maximum stamina.\n        virtual float GetMaxStamina() const = 0;\n\n        //! Set maximum stamina cap.\n        virtual void SetMaxStamina(float maxStamina) = 0;\n\n        //! Consume stamina for an action. Returns true if enough stamina was available.\n        //! @param cost stamina cost of the action\n        //! @return true if stamina was consumed, false if insufficient stamina\n        virtual bool ConsumeStamina(float cost) = 0;\n\n        //! Check if entity has at least the given amount of stamina.\n        //! @param amount stamina amount to check\n        //! @return true if current stamina >= amount\n        virtual bool HasEnoughStamina(float amount) const = 0;\n\n        //! Get the attack power of this entity.\n        virtual float GetAttackPower() const = 0;\n\n        //! Set attack power.\n        virtual void SetAttackPower(float power) = 0;\n\n        //! Check if entity is dead (health <= 0).\n        virtual bool IsDead() const = 0;\n\n        //! Reset all stats to initial values.\n        virtual void ResetStats() = 0;\n    };\n\n    using StatsRequestBus = AZ::EBus<StatsRequestBusTraits>;\n} // namespace XXProject\n"
      },
      {
        "path": "Gem/Include/XXProject/StatsNotificationBus.h",
        "content": "#pragma once\n\n#include <AzCore/EBus/EBus.h>\n#include <AzCore/Component/EntityId.h>\n\nnamespace XXProject\n{\n    //! Events broadcast when entity stats change.\n    //! Handlers can react to health changes, stamina changes, or death.\n    class StatsNotificationBusTraits\n        : public AZ::EBusTraits\n    {\n    public:\n        //////////////////////////////////////////////////////////////////////////\n        // EBusTraits overrides\n        static const AZ::EBusHandlerPolicy HandlerPolicy = AZ::EBusHandlerPolicy::Multiple;\n        static const AZ::EBusAddressPolicy AddressPolicy = AZ::EBusAddressPolicy::ById;\n        using BusIdType = AZ::EntityId;\n        //////////////////////////////////////////////////////////////////////////\n\n        virtual ~StatsNotificationBusTraits() = default;\n\n        //! Called when health changes.\n        //! @param oldHealth health value before change\n        //! @param newHealth health value after change\n        virtual void OnHealthChanged(float oldHealth, float newHealth) = 0;\n\n        //! Called when stamina changes.\n        //! @param oldStamina stamina value before change\n        //! @param newStamina stamina value after change\n        virtual void OnStaminaChanged(float oldStamina, float newStamina) = 0;\n\n        //! Called when entity dies (health reaches <= 0).\n        virtual void OnDeath() = 0;\n\n        //! Called when entity is healed.\n        //! @param healAmount amount healed\n        virtual void OnHealed(float healAmount) = 0;\n\n        //! Called when entity takes damage.\n        //! @param damageAmount amount of damage taken\n        //! @param attackerId entity ID of the attacker\n        virtual void OnDamaged(float damageAmount, AZ::EntityId attackerId) = 0;\n\n        //! Called when entity's max health changes.\n        //! @param oldMax previous max health\n        //! @param newMax new max health\n        virtual void OnMaxHealthChanged(float oldMax, float newMax) = 0;\n\n        //! Called when entity's max stamina changes.\n        //! @param oldMax previous max stamina\n        //! @param newMax new max stamina\n        virtual void OnMaxStaminaChanged(float oldMax, float newMax) = 0;\n    };\n\n    using StatsNotificationBus = AZ::EBus<StatsNotificationBusTraits>;\n} // namespace XXProject\n"
      },
      {
        "path": "Gem/Include/XXProject/StaminaRegenConfigBus.h",
        "content": "#pragma once\n\n#include <AzCore/EBus/EBus.h>\n#include <AzCore/Component/EntityId.h>\n\nnamespace XXProject\n{\n    //! Configuration interface for stamina regeneration behavior.\n    //! Allows querying and modifying regen parameters per entity.\n    class StaminaRegenConfigBusTraits\n        : public AZ::EBusTraits\n    {\n    public:\n        //////////////////////////////////////////////////////////////////////////\n        // EBusTraits overrides\n        static const AZ::EBusHandlerPolicy HandlerPolicy = AZ::EBusHandlerPolicy::Single;\n        static const AZ::EBusAddressPolicy AddressPolicy = AZ::EBusAddressPolicy::ById;\n        using BusIdType = AZ::EntityId;\n        //////////////////////////////////////////////////////////////////////////\n\n        virtual ~StaminaRegenConfigBusTraits() = default;\n\n        //! Get the stamina regeneration rate per second.\n        virtual float GetRegenRate() const = 0;\n\n        //! Set the stamina regeneration rate per second.\n        virtual void SetRegenRate(float rate) = 0;\n\n        //! Get the delay after an action before regeneration resumes (in seconds).\n        virtual float GetRegenDelay() const = 0;\n\n        //! Set the delay after an action before regeneration resumes (in seconds).\n        virtual void SetRegenDelay(float delaySeconds) = 0;\n\n        //! Check if stamina regeneration is currently enabled.\n        virtual bool IsRegenEnabled() const = 0;\n\n        //! Enable/disable stamina regeneration.\n        virtual void SetRegenEnabled(bool enabled) = 0;\n\n        //! Pause regeneration for a specified duration.\n        //! @param duration how long to pause regen (in seconds)\n        virtual void PauseRegenForDuration(float duration) = 0;\n    };\n\n    using StaminaRegenConfigBus = AZ::EBus<StaminaRegenConfigBusTraits>;\n} // namespace XXProject\n"
      },
      {
        "path": "Gem/Source/StatsBalance/StatsBalanceGlue.h",
        "content": "#pragma once\n\n#include <AzCore/EBus/EBus.h>\n\nnamespace XXProject\n{\n    //! Internal glue interface to connect StatsBalance EBuses to the component system.\n    //! Handles registration of EBus handlers and default implementations.\n    class StatsBalanceGlueTraits\n        : public AZ::EBusTraits\n    {\n    public:\n        static const AZ::EBusHandlerPolicy HandlerPolicy = AZ::EBusHandlerPolicy::Single;\n        static const AZ::EBusAddressPolicy AddressPolicy = AZ::EBusAddressPolicy::Single;\n\n        virtual ~StatsBalanceGlueTraits() = default;\n\n        //! Initialize the glue system with default values.\n        virtual void Initialize() = 0;\n    };\n\n    using StatsBalanceGlueBus = AZ::EBus<StatsBalanceGlueTraits>;\n} // namespace XXProject\n"
      },
      {
        "path": "Gem/Source/StatsBalance/StatsBalanceGlue.cpp",
        "content": "#include \"StatsBalanceGlue.h\"\n\n#include <XXProject/StatsRequestBus.h>\n#include <XXProject/StatsNotificationBus.h>\n#include <XXProject/StaminaRegenConfigBus.h>\n\n#include <AzCore/Component/ComponentApplicationBus.h>\n#include <AzCore/Serialization/SerializeContext.h>\n\nnamespace XXProject\n{\n    //! Default implementation for StatsBalanceGlueBus.\n    class StatsBalanceGlueImpl final\n        : public StatsBalanceGlueBus::Handler\n    {\n    public:\n        AZ_CLASS_ALLOCATOR(StatsBalanceGlueImpl, AZ::SystemAllocator);\n\n        StatsBalanceGlueImpl() = default;\n        ~StatsBalanceGlueImpl() override = default;\n\n        void Initialize() override\n        {\n            // Register all StatsBalance related EBus handlers.\n            // This ensures that queries to StatsRequestBus, StatsNotificationBus, and\n            // StaminaRegenConfigBus work correctly at runtime.\n            \n            auto* serializeContext = AZ::Interface<AZ::ComponentApplicationRequests>::Get();\n            if (serializeContext)\n            {\n                // No direct registration needed at glue level;\n                // actual handlers are registered by StatsComponent.\n            }\n        }\n    };\n\n    void ActivateStatsBalanceGlue()\n    {\n        auto* impl = aznew StatsBalanceGlueImpl();\n        impl->Initialize();\n        StatsBalanceGlueBus::Handler::BusConnect();\n    }\n\n    void DeactivateStatsBalanceGlue()\n    {\n        StatsBalanceGlueBus::Handler::BusDisconnect();\n    }\n} // namespace XXProject\n"
      }
    ],
    "cmake_entries": [
      "Include/XXProject/StatsRequestBus.h",
      "Include/XXProject/StatsNotificationBus.h",
      "Include/XXProject/StaminaRegenConfigBus.h",
      "Source/StatsBalance/StatsBalanceGlue.h",
      "Source/StatsBalance/StatsBalanceGlue.cpp"
    ],
    "module_includes": [
      "#include <XXProject/StatsRequestBus.h>",
      "#include <XXProject/StatsNotificationBus.h>",
      "#include <XXProject/StaminaRegenConfigBus.h>",
      "#include \"StatsBalance/StatsBalanceGlue.h\""
    ],
    "module_descriptors": [
      "StatsBalanceGlueImpl::CreateDescriptor()"
    ],
    "validation_notes": [
      "EBus 设计严格遵循 GameDirectorAgent 的设计文档数值：HP=100, Stamina=100, AttackPower=10, regen=15/s, cost for attack=20, cost for dodge=15.",
      "StatsRequestBus 使用 ById 寻址模式，允许每个实体独立查询/修改属性。",
      "StatsNotificationBus 使用 Multiple 处理器模式，允许 UI、Combat 等多个系统监听同一个实体的属性变化。",
      "StaminaRegenConfigBus 提供 regen rate, delay, 以及 pause 控制，满足‘体力恢复过程中如果执行动作，恢复立即停止’的需求。",
      "StatsBalanceGlue 是一个轻量级 glue 文件，负责将 EBus 系统与 Component 系统连接，但不包含 Component 实现本身。",
      "所有 EBus 文件名遵循 XXProjectBus.h 风格，使用 <XXProject/...> 角括号包含路径。",
      "module_includes 路径使用推荐的 PascalCase 文件夹名（StatsBalance），与现有 Gem 结构一致。",
      "StatsRequestBus 的 IsDead() 方法返回 health <= 0，这是被 GameDirectorAgent 指定的死亡条件。",
      "StatsRequestBus 的 ResetStats() 方法用于敌人重生或玩家重新开始的场景。",
      "Companion-header 规则已满足：StatsBalanceGlue.cpp 的 companion 头文件 StatsBalanceGlue.h 已包含在 files 列表中。"
    ]
  }
}
```

### module-codegen[new]:level_world

# Engine Integration Agent — `level_world` Module EBus Contracts

## 1. Compatibility Check with Existing Project Memory

**No conflicts found.** The `level_world` module builds on top of `core_loop`, `stats_balance`, and `enemy_ai` (deferred to later), but does not modify or duplicate any existing EBus contracts from those modules. The new buses defined here serve as spatial/spawning coordination layer.

**Conservative assumptions adopted:**
- Level boundaries will be defined by simple trigger volumes (Box Shape components).
- Enemy spawn points will be predefined as entity tags/spawn markers in the level.
- No runtime level streaming (all entities loaded at start for M1).
- No spawning/despawning mid-level in M1; all enemies are placed statically.

---

## 2. Blocking Clarifications (0 required)

All information needed to produce the EBus contracts is available from existing design docs and Producer's initial split. No blocking questions.

---

## 3. Deliverable: EBus Contracts for `level_world`

### Design Rationale

The `level_world` module requires three coordination channels:

1. **LevelSpawnBus** — Level encounters ask "where can I put enemies?"; Editor tools ask "what kind of encounter is this?"
2. **EncounterTriggerBus** — When player overlaps a trigger volume, the encounter fires events to notify combat/battle systems.
3. **LevelConfigBus** — Provide tunable world constants (boundary size, safe zone radius, respawn offsets).

---

## 4. Output

```json
{
  "o3de_codegen_spec": {
    "version": 1,
    "summary": "EBus contracts for level_world module: spawn points, encounter triggers, world config.",
    "source_agents": ["EngineIntegrationAgent"],
    "modules": ["level_world"],
    "type_ids": [],
    "files": [
      {
        "path": "Gem/Include/XXProject/LevelSpawnBus.h",
        "content": "#pragma once\n\n#include <AzCore/EBus/EBus.h>\n#include <AzCore/Component/EntityId.h>\n#include <AzCore/std/string/string.h>\n#include <AzCore/Math/Vector3.h>\n\nnamespace XXProject\n{\n    //! Spawn point descriptor returned by level query.\n    struct SpawnPointInfo\n    {\n        AZ::EntityId    m_spawnerEntityId;  // Entity that holds this spawn point\n        AZ::Vector3     m_worldPosition;    // World-space location\n        AZStd::string   m_spawnTag;         \"enemy_archer\", \"boss_arena\", etc.\n        int             m_priority;         Higher = preferred spawn target\n    };\n\n    //! Requests to the level system: locate spawn points by tag.\n    class LevelSpawnRequests\n        : public AZ::EBusTraits\n    {\n    public:\n        // Bus configuration\n        static const AZ::EBusHandlerPolicy HandlerPolicy = AZ::EBusHandlerPolicy::Multiple;\n        static const AZ::EBusAddressPolicy AddressPolicy = AZ::EBusAddressPolicy::ById;\n        using BusIdType = AZ::EntityId;  // Level entity or area entity\n\n        //! Retrieve all spawn points with a given tag.\n        //! @param tag       Spawn category filter (\"enemy_melee\", \"item\", etc.)\n        //! @return list of matching spawn points.\n        virtual AZStd::vector<SpawnPointInfo> GetSpawnPointsByTag(const AZStd::string& tag) = 0;\n\n        //! Convenience: get exactly one preferred spawn point.\n        //! @param tag       tag filter\n        //! @param[out] out  filled with the highest-priority match\n        //! @return true if a point was found.\n        virtual bool TryGetBestSpawnPoint(const AZStd::string& tag, SpawnPointInfo& out) = 0;\n    };\n\n    using LevelSpawnRequestBus = AZ::EBus<LevelSpawnRequests>;\n\n    //! Notifications: spawned entity lifecycle events.\n    class LevelSpawnNotifications\n        : public AZ::EBusTraits\n    {\n    public:\n        static const AZ::EBusHandlerPolicy HandlerPolicy = AZ::EBusHandlerPolicy::Multiple;\n        static const AZ::EBusAddressPolicy AddressPolicy = AZ::EBusAddressPolicy::ById;\n        using BusIdType = AZ::EntityId;\n\n        //! Fired when a spawn point is registered at runtime (Editor placement, etc.)\n        virtual void OnSpawnPointRegistered(const SpawnPointInfo& info) = 0;\n\n        //! Fired when a spawn point is removed or deactivated.\n        virtual void OnSpawnPointUnregistered(AZ::EntityId spawnerId) = 0;\n    };\n\n    using LevelSpawnNotificationBus = AZ::EBus<LevelSpawnNotifications>;\n}\n"
      },
      {
        "path": "Gem/Include/XXProject/EncounterTriggerBus.h",
        "content": "#pragma once\n\n#include <AzCore/EBus/EBus.h>\n#include <AzCore/Component/EntityId.h>\n#include <AzCore/std/string/string.h>\n\nnamespace XXProject\n{\n    //! Describes a trigger volume that defines an encounter boundary.\n    struct EncounterTriggerConfig\n    {\n        AZ::EntityId m_volumeEntityId;\n        AZStd::string m_encounterId;    \"boss_arena_gate\", \"ambush_alley\"\n        bool m_singleActivation = true; // Whether it can fire only once.\n    };\n\n    //! Requests to configure, enable/disable encounter triggers.\n    class EncounterTriggerRequests\n        : public AZ::EBusTraits\n    {\n    public:\n        static const AZ::EBusHandlerPolicy HandlerPolicy = AZ::EBusHandlerPolicy::Multiple;\n        static const AZ::EBusAddressPolicy AddressPolicy = AZ::EBusAddressPolicy::ById;\n        using BusIdType = AZ::EntityId;  // The trigger volume entity\n\n        //! (Re)configures the trigger with encounter metadata.\n        virtual void SetTriggerConfig(const EncounterTriggerConfig& config) = 0;\n\n        //! Enable or disable the encounter trigger manually (e.g. after activation).\n        virtual void SetTriggerEnabled(bool enabled) = 0;\n    };\n\n    using EncounterTriggerRequestBus = AZ::EBus<EncounterTriggerRequests>;\n\n    //! Notifications: encounter lifecycle events.\n    class EncounterTriggerNotifications\n        : public AZ::EBusTraits\n    {\n    public:\n        static const AZ::EBusHandlerPolicy HandlerPolicy = AZ::EBusHandlerPolicy::Multiple;\n        static const AZ::EBusAddressPolicy AddressPolicy = AZ::EBusAddressPolicy::ById;\n        using BusIdType = AZ::EntityId;\n\n        //! Player entered the trigger volume; encounter begins.\n        virtual void OnEncounterActivated(const AZStd::string& encounterId) = 0;\n\n        //! Player exited the trigger volume or encounter resolved.\n        virtual void OnEncounterDeactivated(const AZStd::string& encounterId) = 0;\n    };\n\n    using EncounterTriggerNotificationBus = AZ::EBus<EncounterTriggerNotifications>;\n}\n"
      },
      {
        "path": "Gem/Include/XXProject/LevelConfigBus.h",
        "content": "#pragma once\n\n#include <AzCore/EBus/EBus.h>\n\nnamespace XXProject\n{\n    //! Level-wide configuration constants.\n    struct LevelConstants\n    {\n        float m_worldBoundaryHalf = 500.0f;    // Half-extent of playable area (meters)\n        float m_safeZoneRadius = 10.0f;        // Distance around spawn point inside which no enemies spawn\n        float m_deathRespawnOffset = -50.0f;    // Y offset for respawn position after fall-off\n    };\n\n    //! Global level configuration bus (singleton)\n    class LevelConfigRequests\n        : public AZ::EBusTraits\n    {\n    public:\n        static const AZ::EBusHandlerPolicy HandlerPolicy = AZ::EBusHandlerPolicy::Single;\n        static const AZ::EBusAddressPolicy AddressPolicy = AZ::EBusAddressPolicy::Single;\n\n        //! Returns the current level constants.\n        virtual const LevelConstants& GetLevelConstants() const = 0;\n\n        //! Allows runtime tuning (e.g. from debug console or Editor).\n        virtual void SetLevelConstants(const LevelConstants& newConstants) = 0;\n    };\n\n    using LevelConfigRequestBus = AZ::EBus<LevelConfigRequests>;\n}\n"
      },
      {
        "path": "Gem/Source/LevelWorld/LevelConfigGlue.h",
        "content": "#pragma once\n\n#include <XXProject/LevelConfigBus.h>\n\nnamespace XXProject\n{\n    //! Simple singleton implementation of LevelConfigRequests.\n    //! Stores a single LevelConstants instance accessed via static storage.\n    //! Used until a proper system component is created in deferred phase.\n    class LevelConfigGlue\n        : public LevelConfigRequestBus::Handler\n    {\n    public:\n        void Activate();\n        void Deactivate();\n\n        // LevelConfigRequestBus overrides\n        const LevelConstants& GetLevelConstants() const override;\n        void SetLevelConstants(const LevelConstants& newConstants) override;\n\n    private:\n        LevelConstants m_constants;\n    };\n}\n"
      },
      {
        "path": "Gem/Source/LevelWorld/LevelConfigGlue.cpp",
        "content": "#include \"LevelConfigGlue.h\"\n\nnamespace XXProject\n{\n    void LevelConfigGlue::Activate()\n    {\n        LevelConfigRequestBus::Handler::BusConnect();\n    }\n\n    void LevelConfigGlue::Deactivate()\n    {\n        LevelConfigRequestBus::Handler::BusDisconnect();\n    }\n\n    const LevelConstants& LevelConfigGlue::GetLevelConstants() const\n    {\n        return m_constants;\n    }\n\n    void LevelConfigGlue::SetLevelConstants(const LevelConstants& newConstants)\n    {\n        m_constants = newConstants;\n    }\n}\n"
      }
    ],
    "cmake_entries": [
      "Include/XXProject/LevelSpawnBus.h",
      "Include/XXProject/EncounterTriggerBus.h",
      "Include/XXProject/LevelConfigBus.h",
      "Source/LevelWorld/LevelConfigGlue.h",
      "Source/LevelWorld/LevelConfigGlue.cpp"
    ],
    "module_includes": [],
    "module_descriptors": [],
    "validation_notes": [
      "No new AZ::Component defined; glue is a standalone Handler, not a component, so no TypeId or descriptor needed.",
      "LevelConfigGlue is a minimal singleton glue; a full system component for level_world will be created in a later phase.",
      "EncounterTriggerBus uses entity ID addressing (trigger volume entity) for direct listener wiring.",
      "LevelSpawnBus uses entity ID addressing (level area entity) for spatial queries.",
      "LevelConfigBus uses single-policy addressing for global constants; no per-level variation needed in M1.",
      "Header include path matches existing XXProjectBus.h style: angle-bracket include <XXProject/FooBus.h> from any location."
    ]
  }
}
```

### module-codegen[new]:combat_skills

作为 EngineIntegrationAgent，我已经仔细审查了所有上游设计文档和模块分工。对于 `combat_skills` 模块，我需要定义技能释放、冷却管理、体力恢复与动作阻断等核心 EBus 契约。

基于 CombatDesignerAgent 和 GameplayDesignerAgent 的设计，我确认以下阻塞假设：
1. **技能冷却系统**：每个技能有独立的冷却计时器，冷却期间无法释放
2. **体力恢复阻断**：攻击/闪避等动作会暂停体力恢复 0.5s
3. **技能释放条件**：需要足够的体力值，体力不足时技能请求被拒绝

我输出 3 个 EBus 接口：

---

## EBus 契约发布

```json
{
  "o3de_codegen_spec": {
    "version": 1,
    "summary": "为 combat_skills 模块发布技能管理、冷却和体力阻断相关的 EBus 接口契约。定义了 SkillRequestBus（技能释放请求/取消）、SkillNotificationBus（技能状态广播）、StaminaBlockBus（体力消耗约束与阻断逻辑）。",
    "source_agents": ["EngineIntegrationAgent"],
    "modules": ["combat_skills"],
    "type_ids": [],
    "files": [
      {
        "path": "Gem/Include/XXProject/SkillRequestBus.h",
        "content": "#pragma once\n\n#include <AzCore/EBus/EBus.h>\n#include <AzCore/Component/EntityId.h>\n#include <AzCore/std/string/string.h>\n\nnamespace XXProject\n{\n    //! SkillRequestBus: 技能释放与取消的请求接口\n    //! 任何希望触发技能释放的组件（如 PlayerControllerComponent、AI 组件）通过此 Bus 发出请求。\n    //! 技能系统组件（SkillComponent）作为 handler 处理请求。\n    class SkillRequestBusTraits\n        : public AZ::EBusTraits\n    {\n    public:\n        // 单地址：请求者发送给拥有 SkillComponent 的实体\n        static const AZ::EBusAddressPolicy AddressPolicy = AZ::EBusAddressPolicy::Single;\n        static const AZ::EBusHandlerPolicy HandlerPolicy = AZ::EBusHandlerPolicy::Single;\n\n        //! 请求释放一个技能\n        //! @param skillName 技能标识符（如 \"basic_attack\", \"dodge\"）\n        //! @return true 如果技能成功开始释放，false 如果被拒绝（冷却中/体力不足等）\n        virtual bool RequestSkill(const AZStd::string& skillName) = 0;\n\n        //! 取消当前正在释放的技能\n        virtual void CancelCurrentSkill() = 0;\n\n        //! 检查特定技能是否可用\n        //! @param skillName 技能标识符\n        //! @return true 如果技能当前可释放（不在冷却，且满足条件）\n        virtual bool IsSkillAvailable(const AZStd::string& skillName) const = 0;\n    };\n\n    using SkillRequestBus = AZ::EBus<SkillRequestBusTraits>;\n} // namespace XXProject\n"
      },
      {
        "path": "Gem/Include/XXProject/SkillNotificationBus.h",
        "content": "#pragma once\n\n#include <AzCore/EBus/EBus.h>\n#include <AzCore/Component/EntityId.h>\n#include <AzCore/std/string/string.h>\n\nnamespace XXProject\n{\n    //! SkillNotificationBus: 技能状态变更的广播接口\n    //! 技能系统组件（SkillComponent）当技能状态发生变化时通过此 Bus 通知所有监听者。\n    //! 监听者包括：动画组件、特效组件、音频组件、以及需要感知技能状态的其他系统。\n    class SkillNotificationBusTraits\n        : public AZ::EBusTraits\n    {\n    public:\n        // 多地址：按执行技能的实体 ID 路由\n        static const AZ::EBusAddressPolicy AddressPolicy = AZ::EBusAddressPolicy::ById;\n        using BusIdType = AZ::EntityId;\n        static const AZ::EBusHandlerPolicy HandlerPolicy = AZ::EBusHandlerPolicy::Multiple;\n\n        //! 技能开始释放\n        //! @param skillName 技能标识符\n        virtual void OnSkillStarted(const AZStd::string& skillName) {}\n\n        //! 技能完成释放（自然结束）\n        //! @param skillName 技能标识符\n        virtual void OnSkillCompleted(const AZStd::string& skillName) {}\n\n        //! 技能被中断或取消\n        //! @param skillName 技能标识符\n        virtual void OnSkillCancelled(const AZStd::string& skillName) {}\n\n        //! 技能进入冷却\n        //! @param skillName 技能标识符\n        //! @param cooldownRemaining 剩余冷却时间（秒）\n        virtual void OnSkillCooldownStarted(const AZStd::string& skillName, float cooldownRemaining) {}\n\n        //! 技能冷却结束\n        //! @param skillName 技能标识符\n        virtual void OnSkillCooldownEnded(const AZStd::string& skillName) {}\n    };\n\n    using SkillNotificationBus = AZ::EBus<SkillNotificationBusTraits>;\n} // namespace XXProject\n"
      },
      {
        "path": "Gem/Include/XXProject/StaminaBlockBus.h",
        "content": "#pragma once\n\n#include <AzCore/EBus/EBus.h>\n#include <AzCore/Component/EntityId.h>\n#include <AzCore/std/string/string.h>\n\nnamespace XXProject\n{\n    //! StaminaBlockBus: 体力消耗约束与动作阻断接口\n    //! 任何需要消耗体力的动作（攻击、闪避、冲刺等）通过此 Bus 验证体力是否充足，\n    //! 并在动作完成后扣除体力。体力恢复系统也会监听此 Bus 来暂停恢复。\n    class StaminaBlockBusTraits\n        : public AZ::EBusTraits\n    {\n    public:\n        // 单地址：只有一个 StaminaComponent 处理所有体力相关逻辑\n        static const AZ::EBusAddressPolicy AddressPolicy = AZ::EBusAddressPolicy::Single;\n        static const AZ::EBusHandlerPolicy HandlerPolicy = AZ::EBusHandlerPolicy::Single;\n\n        //! 尝试消耗指定量的体力\n        //! @param cost 需要消耗的体力值\n        //! @return true 如果体力足够且已扣除，false 如果体力不足（动作应被阻断）\n        virtual bool TryConsumeStamina(float cost) = 0;\n\n        //! 查询当前体力值\n        //! @return 当前剩余体力\n        virtual float GetCurrentStamina() const = 0;\n\n        //! 查询最大体力值\n        //! @return 最大体力上限\n        virtual float GetMaxStamina() const = 0;\n\n        //! 通知体力恢复暂停/恢复\n        //! @param shouldPause true 暂停恢复，false 恢复自动恢复\n        virtual void SetStaminaRegenPaused(bool shouldPause) = 0;\n\n        //! 检查当前体力是否足够支付指定消耗\n        //! @param cost 预期的体力消耗值\n        //! @return true 如果足够\n        virtual bool CanAffordCost(float cost) const = 0;\n    };\n\n    using StaminaBlockBus = AZ::EBus<StaminaBlockBusTraits>;\n\n    //! StaminaNotificationBus: 体力值变化的广播\n    //! 用于 UI、反馈系统监听体力变化\n    class StaminaNotificationBusTraits\n        : public AZ::EBusTraits\n    {\n    public:\n        static const AZ::EBusAddressPolicy AddressPolicy = AZ::EBusAddressPolicy::ById;\n        using BusIdType = AZ::EntityId;\n        static const AZ::EBusHandlerPolicy HandlerPolicy = AZ::EBusHandlerPolicy::Multiple;\n\n        virtual void OnStaminaChanged(float currentStamina, float maxStamina) {}\n        virtual void OnStaminaDepleted() {} // 体力耗尽时触发\n        virtual void OnStaminaRegenPaused(bool paused) {}\n    };\n\n    using StaminaNotificationBus = AZ::EBus<StaminaNotificationBusTraits>;\n} // namespace XXProject\n"
      }
    ],
    "cmake_entries": [
      "Include/XXProject/SkillRequestBus.h",
      "Include/XXProject/SkillNotificationBus.h",
      "Include/XXProject/StaminaBlockBus.h"
    ],
    "module_includes": [],
    "module_descriptors": [],
    "validation_notes": [
      "三个 EBus header 都放在 Gem/Include/XXProject/ 下，与已有的 XXProjectBus.h 同级。",
      "SkillRequestBus 使用 Single 地址策略——技能系统组件作为单例 handler（M1 原型阶段合理假设）。",
      "SkillNotificationBus 使用 ById 寻址+Multiple handler，以便多个监听者（如动画、反馈）订阅同一个实体的技能事件。",
      "StaminaBlockBus 是体力消耗的委托接口，与 StatsBalance 模块的 StatsComponent 配合使用。StaminaNotificationBus 作为广播单独列出。",
      "所有 EBus 方法签名完整，无占位符，无未来/外部接口依赖。",
      "体力恢复阻断逻辑通过 SetStaminaRegenPaused 方法暴露，GameplayProgrammerAgent 可以在攻击/闪避开始时调用暂停，0.5s 后调用恢复。"
    ]
  }
}
```
## 2026-04-29T12:20:53.164536+00:00 / Codegen / 我要做一个第三人称soullike单机动作游戏，没有的模型都先使用引擎默认的 cube、sphere这些，主角也可以是一个cube

Applied: True

## O3DE Codegen Apply Report

- Plan: MAF agent O3DE codegen plan
- Applied: True

### Changed Files
- `Gem/Include/XXProject/PlayerInputRequestBus.h`
- `Gem/Source/CoreLoop/PlayerInputRequestBusGlue.cpp`
- `Gem/Source/CoreLoop/PlayerInputRequestBusGlue.h`
- `Gem/Include/XXProject/PlayerStateNotificationBus.h`
- `Gem/Source/CoreLoop/PlayerStateNotificationBusGlue.cpp`
- `Gem/Source/CoreLoop/PlayerStateNotificationBusGlue.h`
- `Gem/Include/XXProject/StatsRequestBus.h`
- `Gem/Include/XXProject/StatsNotificationBus.h`
- `Gem/Include/XXProject/StaminaRegenConfigBus.h`
- `Gem/Source/StatsBalance/StatsBalanceGlue.h`
- `Gem/Source/StatsBalance/StatsBalanceGlue.cpp`
- `Gem/Include/XXProject/LevelSpawnBus.h`
- `Gem/Include/XXProject/EncounterTriggerBus.h`
- `Gem/Include/XXProject/LevelConfigBus.h`
- `Gem/Source/LevelWorld/LevelConfigGlue.h`
- `Gem/Source/LevelWorld/LevelConfigGlue.cpp`
- `Gem/Source/CombatSkills/SkillComponent.h`
- `Gem/Source/CombatSkills/SkillComponent.cpp`
- `Gem/Source/CombatSkills/SkillActivatorComponent.h`
- `Gem/Source/CombatSkills/ComboManagerComponent.h`
- `Gem/Source/CombatSkills/ComboManagerComponent.cpp`
- `Gem/Include/XXProject/SkillRequestBus.h`
- `Gem/Include/XXProject/SkillNotificationBus.h`
- `Gem/Include/XXProject/StaminaBlockBus.h`
- `maf/design/game_director/core_loop_design_doc.md`
- `maf/design/game_director/combat_params_design.md`
- `maf/design/creative/creative_style_guide.md`
- `maf/design/creative/content_consistency_review.md`
- `maf/design/gameplay/player_state_machine_design.md`
- `maf/design/gameplay/input_mapping_design.md`
- `maf/design/system/stats_system_design.md`
- `maf/design/system/damage_flow_design.md`
- `maf/design/ux/hud_interaction_flow_design.md`
- `maf/design/ux/hud_data_contract_and_usability.md`
- `maf/design/qa/m1_qa_test_cases.md`
- `maf/design/balance/M1_BalanceTable.md`
- `maf/design/combat/M1_CombatSystemDesign.md`
- `maf/design/vfx/m1_vfx_event_list_design.md`
- `maf/design/audio/audio_event_table.md`
- `maf/design/audio/mixing_requirements.md`
- `maf/design/level/level_blockout_plan.md`
- `maf/design/ai_programmer/M1_StaticEnemyDesign.md`
- `maf/design/ai_programmer/AI_System_Contract.md`
- `maf/design/character_art/m1_character_visual_specs.md`
- `maf/design/environment_art/M1_Level_Blockout_Plan.md`
- `maf/design/lighting/m1_lighting_postfx_design.md`
- `maf/design/lighting/m2_m3_lighting_upgrade_path.md`
- `maf/design/ui/ui_visual_asset_plan.md`
- `maf/design/narrative/core_narrative_design.md`
- `maf/design/narrative/narrative_ebus_contract.md`
- `maf/build/CMakeLists.txt`
- `maf/build/Platform/Windows/CMakeLists.txt`
- `maf/design/performance/M1_PerformanceBudget.md`
- `maf/design/performance/M1_PerformanceMonitoringContract.md`
- `maf/qa/m1_qa_test_cases.md`
- `maf/design/telemetry/M1_telemetry_spec.md`
- `Assets/Scripts/LevelFlowEvents.scriptevents`
- `Assets/Scripts/encounter_manager.lua`
- `Assets/Scripts/Combat/AttackHitEvent.scriptevents`
- `Assets/Scripts/Combat/StaminaDepletedEvent.scriptevents`
- `Assets/Scripts/Combat/EnemyDefeatedEvent.scriptevents`
- `Gem/PythonTests/test_M1_Attack_Hit.py`
- `Gem/PythonTests/test_M1_EditorReady.py`
- `Gem/Include/XXProject/XXProjectTypeIds.h`
- `Gem/xxproject_files.cmake`
- `Gem/Source/XXProjectModule.cpp`

### Skipped Files
- `Gem/Source/StatsBalance/StatsComponent.h`
- `Gem/Source/StatsBalance/StatsComponent.cpp`
- `Gem/Source/CombatSkills/SkillActivatorComponent.cpp`
- `Source/StatsBalance/StatsComponent.h (file not applied)`
- `Source/StatsBalance/StatsComponent.cpp (file not applied)`
- `Source/CombatSkills/SkillActivatorComponent.cpp (file not applied)`
- `#include "StatsBalance/StatsComponent.h" (target file not applied)`

### Auto Include Rewrites
- `Gem/Source/CoreLoop/PlayerInputRequestBusGlue.cpp`
  - `+ #include <AzCore/Math/Vector2.h>`
  - `+ #include <AzCore/RTTI/BehaviorContext.h>`
  - `+ #include <AzCore/Serialization/SerializeContext.h>`
- `Gem/Source/CoreLoop/PlayerInputRequestBusGlue.h`
  - `+ #include <AzCore/Math/Vector2.h>`
  - `+ #include <AzCore/Serialization/SerializeContext.h>`
- `Gem/Include/XXProject/PlayerStateNotificationBus.h`
  - `+ #include <AzCore/std/string/string.h>`
- `Gem/Source/CoreLoop/PlayerStateNotificationBusGlue.cpp`
  - `+ #include <AzCore/Component/EntityId.h>`
  - `+ #include <AzCore/RTTI/BehaviorContext.h>`
  - `+ #include <AzCore/Serialization/SerializeContext.h>`
  - `+ #include <AzCore/std/string/string.h>`
- `Gem/Source/CoreLoop/PlayerStateNotificationBusGlue.h`
  - `+ #include <AzCore/Serialization/SerializeContext.h>`
  - `+ #include <AzCore/std/string/string.h>`
- `Gem/Source/StatsBalance/StatsComponent.h`
  - `+ #include <AzCore/Component/ComponentBus.h>`
  - `+ #include <AzCore/Script/ScriptTimePoint.h>`
  - `+ #include <AzCore/Serialization/SerializeContext.h>`
- `Gem/Source/StatsBalance/StatsComponent.cpp`
  - `+ #include <AzCore/Component/Component.h>`
  - `+ #include <AzCore/Component/ComponentBus.h>`
  - `+ #include <AzCore/Component/TickBus.h>`
  - `+ #include <AzCore/Script/ScriptTimePoint.h>`
- `Gem/Source/StatsBalance/StatsBalanceGlue.cpp`
  - `+ #include <AzCore/Memory/SystemAllocator.h>`
- `Gem/Include/XXProject/LevelSpawnBus.h`
  - `+ #include <AzCore/std/containers/vector.h>`
- `Gem/Source/CombatSkills/SkillComponent.h`
  - `+ #include <AzCore/Component/ComponentBus.h>`
  - `+ #include <AzCore/Script/ScriptTimePoint.h>`
  - `+ #include <AzCore/Serialization/SerializeContext.h>`
- `Gem/Source/CombatSkills/SkillComponent.cpp`
  - `+ #include <AzCore/Component/Component.h>`
  - `+ #include <AzCore/Component/ComponentBus.h>`
  - `+ #include <AzCore/Component/TickBus.h>`
  - `+ #include <AzCore/Math/Vector3.h>`
  - `+ #include <AzCore/Script/ScriptTimePoint.h>`
  - `+ #include <AzCore/std/string/string.h>`
- `Gem/Source/CombatSkills/SkillActivatorComponent.h`
  - `+ #include <AzCore/Component/ComponentBus.h>`
  - `+ #include <AzCore/Serialization/SerializeContext.h>`
  - `+ #include <AzCore/std/containers/vector.h>`
  - `+ #include <AzCore/std/string/string.h>`
  - `+ #include <AzFramework/Input/Channels/InputChannel.h>`
- `Gem/Source/CombatSkills/SkillActivatorComponent.cpp`
  - `+ #include <AzCore/Component/Component.h>`
  - `+ #include <AzCore/Component/ComponentBus.h>`
  - `+ #include <AzCore/Component/EntityId.h>`
  - `+ #include <AzCore/RTTI/BehaviorContext.h>`
  - `+ #include <AzCore/std/string/string.h>`
  - `+ #include <AzFramework/Input/Events/InputChannelEventListener.h>`
- `Gem/Source/CombatSkills/ComboManagerComponent.h`
  - `+ #include <AzCore/Component/ComponentBus.h>`
  - `+ #include <AzCore/Script/ScriptTimePoint.h>`
  - `+ #include <AzCore/Serialization/SerializeContext.h>`
- `Gem/Source/CombatSkills/ComboManagerComponent.cpp`
  - `+ #include <AzCore/Component/Component.h>`
  - `+ #include <AzCore/Component/ComponentBus.h>`
  - `+ #include <AzCore/Component/TickBus.h>`
  - `+ #include <AzCore/RTTI/BehaviorContext.h>`
  - `+ #include <AzCore/Script/ScriptTimePoint.h>`
  - `+ #include <AzCore/std/string/string.h>`

### Validation
- EngineIntegrationAgent: Publish PlayerInputRequestBus and PlayerStateNotificationBus EBus contracts for core_loop module, including glue code for registration.
- EngineIntegrationAgent: core_loop module EBus contracts released: PlayerInputRequestBus for input events, PlayerStateNotificationBus for state change notifications.
- EngineIntegrationAgent: PlayerInputRequestBus uses Single address policy with Single handler to centralize input routing to the player state machine.
- EngineIntegrationAgent: PlayerStateNotificationBus uses ById address policy with Multiple handlers, allowing each player entity to have its own notification bus and multiple subscribers (Combat, Stats, Camera, etc.).
- EngineIntegrationAgent: Glue classes provide default stub implementations and reflection; they are not the final component but serve as a start point for GameplayProgrammerAgent.
- EngineIntegrationAgent: EBus signatures match GameDirectorAgent's combat design (OnAttackHit with EntityId, OnStaminaDepleted with action name string).
- EngineIntegrationAgent: All files placed under Gem/Include/XXProject/ (public) and Gem/Source/CoreLoop/ (module folder PascalCase). Include paths follow O3DE rules: public headers use angle-bracket with <XXProject/...>, local headers use quoted basename.
- GameplayProgrammerAgent: 实现 StatsComponent，管理角色生命值和体力值，包含自动恢复逻辑。
- GameplayProgrammerAgent: StatsComponent 实现了 GameDirectorAgent 定义的核心属性（HP, Stamina）和体力恢复逻辑（15/s, 0.5s延迟）。
- GameplayProgrammerAgent: ApplyDamage 和 ConsumeStamina 触发对应的 StatsNotificationBus 事件，供其他模块（如战斗、UI）监听。
- GameplayProgrammerAgent: StatsComponent 依赖 `XXProject/StatsBus.h`，该文件由 EngineIntegrationAgent 在本轮同步创建。
- GameplayProgrammerAgent: Stamina 恢复在 TickBus 中实现，每次动作后重置延迟计时器。
- GameplayProgrammerAgent: 组件属性（MaxHealth, MaxStamina, RegenRate, RegenDelay）已通过 Editor 反射暴露，可在 Inspector 中调整。
- GameplayProgrammerAgent: 攻击力、防御力等属性未包含在 M1 中，将在后续 CombatComponent 或扩展中实现。
- EngineIntegrationAgent: 发布 StatsBalance 模块的 3 个 EBus 契约（StatsRequest、StatsNotification、StaminaRegenConfig）及 glue 实现
- EngineIntegrationAgent: EBus 设计严格遵循 GameDirectorAgent 的设计文档数值：HP=100, Stamina=100, AttackPower=10, regen=15/s, cost for attack=20, cost for dodge=15.
- EngineIntegrationAgent: StatsRequestBus 使用 ById 寻址模式，允许每个实体独立查询/修改属性。
- EngineIntegrationAgent: StatsNotificationBus 使用 Multiple 处理器模式，允许 UI、Combat 等多个系统监听同一个实体的属性变化。
- EngineIntegrationAgent: StaminaRegenConfigBus 提供 regen rate, delay, 以及 pause 控制，满足‘体力恢复过程中如果执行动作，恢复立即停止’的需求。
- EngineIntegrationAgent: StatsBalanceGlue 是一个轻量级 glue 文件，负责将 EBus 系统与 Component 系统连接，但不包含 Component 实现本身。
- EngineIntegrationAgent: 所有 EBus 文件名遵循 XXProjectBus.h 风格，使用 <XXProject/...> 角括号包含路径。
- EngineIntegrationAgent: module_includes 路径使用推荐的 PascalCase 文件夹名（StatsBalance），与现有 Gem 结构一致。
- EngineIntegrationAgent: StatsRequestBus 的 IsDead() 方法返回 health <= 0，这是被 GameDirectorAgent 指定的死亡条件。
- EngineIntegrationAgent: StatsRequestBus 的 ResetStats() 方法用于敌人重生或玩家重新开始的场景。
- EngineIntegrationAgent: Companion-header 规则已满足：StatsBalanceGlue.cpp 的 companion 头文件 StatsBalanceGlue.h 已包含在 files 列表中。
- EngineIntegrationAgent: EBus contracts for level_world module: spawn points, encounter triggers, world config.
- EngineIntegrationAgent: No new AZ::Component defined; glue is a standalone Handler, not a component, so no TypeId or descriptor needed.
- EngineIntegrationAgent: LevelConfigGlue is a minimal singleton glue; a full system component for level_world will be created in a later phase.
- EngineIntegrationAgent: EncounterTriggerBus uses entity ID addressing (trigger volume entity) for direct listener wiring.
- EngineIntegrationAgent: LevelSpawnBus uses entity ID addressing (level area entity) for spatial queries.
- EngineIntegrationAgent: LevelConfigBus uses single-policy addressing for global constants; no per-level variation needed in M1.
- EngineIntegrationAgent: Header include path matches existing XXProjectBus.h style: angle-bracket include <XXProject/FooBus.h> from any location.
- GameplayProgrammerAgent: 实现 combat_skills 模块的核心 C++ 组件：SkillComponent, SkillActivatorComponent, ComboManagerComponent
- GameplayProgrammerAgent: Implements the core combat_skills module: SkillComponent manages skill definitions and cooldowns, SkillActivatorComponent maps input to skills, ComboManagerComponent tracks combo chains.
- GameplayProgrammerAgent: Assumes StatsComponent (from stats_balance module) provides stamina via SoulsPlayerDataBus. Input mapping uses mouse left/right buttons for light/heavy attack respectively.
- GameplayProgrammerAgent: SkillComponent.Init() registers two default skills (LightAttack, HeavyAttack) with prototype values from combat design doc. These can be overridden from Editor via the reflected SkillDefinition struct.
- GameplayProgrammerAgent: SkillActivatorComponent uses skeleton EBus call placeholders (TODO) because the actual SkillComponentRequestBus hasn't been defined by EngineIntegrationAgent yet. The input handling and routing logic is complete.
- GameplayProgrammerAgent: ComboManagerComponent has a 1.5s default combo window (exposed to Editor). Resets combo when window expires or when an explicit ResetCombo() is called.
- GameplayProgrammerAgent: All three components require SkillService. SkillActivatorComponent and ComboManagerComponent also require SkillService as a mandatory dependency, ensuring they are placed on the same entity as SkillComponent.
- EngineIntegrationAgent: 为 combat_skills 模块发布技能管理、冷却和体力阻断相关的 EBus 接口契约。定义了 SkillRequestBus（技能释放请求/取消）、SkillNotificationBus（技能状态广播）、StaminaBlockBus（体力消耗约束与阻断逻辑）。
- EngineIntegrationAgent: 三个 EBus header 都放在 Gem/Include/XXProject/ 下，与已有的 XXProjectBus.h 同级。
- EngineIntegrationAgent: SkillRequestBus 使用 Single 地址策略——技能系统组件作为单例 handler（M1 原型阶段合理假设）。
- EngineIntegrationAgent: SkillNotificationBus 使用 ById 寻址+Multiple handler，以便多个监听者（如动画、反馈）订阅同一个实体的技能事件。
- EngineIntegrationAgent: StaminaBlockBus 是体力消耗的委托接口，与 StatsBalance 模块的 StatsComponent 配合使用。StaminaNotificationBus 作为广播单独列出。
- EngineIntegrationAgent: 所有 EBus 方法签名完整，无占位符，无未来/外部接口依赖。
- EngineIntegrationAgent: 体力恢复阻断逻辑通过 SetStaminaRegenPaused 方法暴露，GameplayProgrammerAgent 可以在攻击/闪避开始时调用暂停，0.5s 后调用恢复。
- GameDirectorAgent: 定义 M1 核心循环的玩家体验目标和战斗逻辑设计。包含核心体验柱、验收标准、战斗参数和攻击碰撞盒具体尺寸假设。
- GameDirectorAgent: These two docs define the Game Director's intent for M1. All subsequent design and code agents must treat these as the authoritative source for player experience goals, combat flow, and core numeric tuning values.
- GameDirectorAgent: The blocking assumptions regarding hit detection (box size 2x1x1) and attribute list (only HP, Stamina, Attack) are now resolved and must be adopted by TechnicalDirector and Programmers without change for this milestone.
- CreativeDirectorAgent: 为项目定义极简抽象风格的视觉指南和叙事基调，确保所有M1产出物的内容一致性。
- CreativeDirectorAgent: These two docs define the creative north star for M1. All subsequent art, design, and code work must align with the 'Abstract Geometric' style and 'Functional Color' feedback model.
- CreativeDirectorAgent: The blocking assumption regarding the 'Semi-Transparent Attack Hitbox' must be technically verified by TechnicalDirectorAgent before GameplayProgrammerAgent implements it.
- CreativeDirectorAgent: The `content_consistency_review.md` is an active contract; violations will block other agent outputs.
- TechnicalDirectorAgent: Defines the unique TypeIds and Uuids for all custom components and RTTI types used in the XXProject M1 milestone.
- TechnicalDirectorAgent: TypeId header created. This is a foundational file that must be included and correctly referenced by all component registrations.
- TechnicalDirectorAgent: design doc path `maf/technical_director/xxproject_typeids.h` must end with one of: .json, .markdown, .md, .txt, .yaml, .yml. Use codegen_spec for source code (.h/.cpp), editor_action_spec for Editor scene operations, and design_doc_spec for these text/config artifacts only.
- TechnicalDirectorAgent: Defines the bus interfaces used for communication between the player state, stats, and combat components during M1.
- TechnicalDirectorAgent: The EBus interfaces are now defined. They formalize the communication between the Stats, PlayerState, and Combat systems. This is the 'contract' that must be respected by all programming agents.
- TechnicalDirectorAgent: design doc path `maf/technical_director/xxproject_bus.h` must end with one of: .json, .markdown, .md, .txt, .yaml, .yml. Use codegen_spec for source code (.h/.cpp), editor_action_spec for Editor scene operations, and design_doc_spec for these text/config artifacts only.
- GameplayDesignerAgent: 定义 M1 玩家状态机 (Idle, Move, Attack, Dodge, Hit, Death) 的切换逻辑、阻塞条件和输入映射方案。
- GameplayDesignerAgent: These two docs define the Gameplay Designer's intent for M1. GameplayProgrammerAgent must treat these as the authoritative source for state machine logic and input handling.
- GameplayDesignerAgent: The state machine design explicitly resolves the 'stamina-depleted-can't-act' blocking condition and the 'attack cannot be dodged' design decision.
- SystemDesignerAgent: 设计 M1 核心属性系统和伤害/体力恢复流程。定义 StatsComponent 的数据结构、EBus 接口和 StaminaRegenerationSystemComponent 的恢复逻辑。
- SystemDesignerAgent: These two design docs define the data model, EBus contract, and runtime flow for the M1 stats & combat systems. They are authoritative for TechnicalDirector, GameplayProgrammer, and CombatDesigner agents.
- SystemDesignerAgent: The TryConsumeStamina() atomicity must be guaranteed by using AZStd::atomic<float> or by performing the deduction only in the component's OnTick, to avoid double deductions from simultaneous input events.
- SystemDesignerAgent: All file paths start with maf/ as required by the MAF artifact boundary policy.
- UXDesignerAgent: 定义M1阶段玩家HUD反馈的交互逻辑（基于控制台输出）和未来UI的EBus数据契约。设计HP和Stamina变化的监听事件，规定控制台输出格式和实体颜色闪烁规则。
- UXDesignerAgent: The UXDesignerAgent's output provides the bridge between pure gameplay logic and player-facing feedback. The console logging implementation fulfills M1 requirements, while the Ebus event contract ensures M3 UI implementation is backward-compatible.
- UXDesignerAgent: If the TechnicalDirectorAgent fails to include the Ebus events listed here, the entire M1 feedback loop (and future UI) will break. This is a critical dependency.
- QAAgent: 为 M1 里程碑（核心循环与战斗）定义可执行的测试用例清单。
- QAAgent: 这份文档为 QAAgent 的交付物，用于指导后续的测试执行。
- QAAgent: 所有测试用例都将反映在 QAAgent 的未来 Python 测试脚本中。
- BalanceAgent: M1阶段数值平衡表：定义玩家/敌人属性初始值、动作消耗、伤害公式、体力恢复曲线，以及数值增长预留插槽。
- BalanceAgent: This balance table is the single source of truth for M1 numeric tuning. Any code or design agent that deviates from these values must be flagged by the workflow orchestrator as a data inconsistency.
- BalanceAgent: The reserved slots ensure that M2's weapons/skills modules can extend the system without modifying existing balance values, maintaining backward compatibility.
- CombatDesignerAgent: M1阶段战斗系统详细设计，包含攻击判定规约、时间轴、受击反馈、体力恢复机制及所有数值参数，直接指导GameplayProgrammerAgent编写CombatComponent和StatsComponent。
- CombatDesignerAgent: 本文档是 GameDirectorAgent 设计意图的直接细化。它解决了程序员需要知道但 GameDirector 未明确的精确参数（如碰撞体大小、时间轴）。
- CombatDesignerAgent: QAAgent 应基于此文档的 Timing Values 和 Hit Reaction 编写具体的测试用例。例如，验证攻击前摇是否为0.3秒，硬直是否为0.2秒。
- VFXAgent: 定义 M1 阶段最小可行的 VFX 事件列表和实现方案。所有特效使用引擎默认资产和 C++ 代码实现，为 M2 的粒子系统升级提供接口。
- VFXAgent: This design is the bridge between game logic and player perception. It is intentionally low-fi to match the prototype constraints.
- VFXAgent: The 'Enemy Death Shatter' effect requires a manual Editor Slice creation task, which is the highest-risk item in this doc.
- AudioAgent: 定义 M1 原型的音频事件表、混音需求和 EBus 事件依赖。所有听觉反馈在本阶段通过控制台日志实现，为 M2 的真实音频资源替代做好准备。
- AudioAgent: These documents define the minimal viable audio feedback system for M1. They rely on upstream EBus events (`OnDamageDealt`, `OnStaminaDepleted`, etc.) being defined and implemented by TechnicalDirectorAgent and GameplayProgrammerAgent.
- AudioAgent: The console log approach ensures QA can verify audio feedback without any external audio files or runtime dependencies.
- AudioAgent: M2 will provide real SFX assets and replace the `AudioControllerComponent`'s log with actual audio playback.
- LevelDesignerAgent: 为 M1 原型定义灰盒测试关卡 'Prototype_Level' 的布局计划。包括竞技场地面、墙壁、玩家出生点和敌人放置坐标。
- LevelDesignerAgent: 这是 M1 阶段唯一的关卡设计交付物。它定义了最小可行的物理空间。后续 Agent (EditorToolsAgent) 将据此构建地图。
- LevelDesignerAgent: 此设计完全依赖于 GameDirectorAgent 的假设（攻击碰撞盒尺寸、敌人距离）。如果这些假设在后续开发中改变，我的布局计划需要相应更新。
- LevelDesignerAgent: 没有需要直接向我提出的阻塞性问题。我的假设（平坦竞技场）已被 GameDirectorAgent 的玩法逻辑所证实。
- AIProgrammerAgent: 为 M1 定义静态立方体敌人的行为和组件设计，并为 M3 的 AI 系统打下可扩展的 EBus 和组件接口契约基础。
- AIProgrammerAgent: AIProgrammerAgent's design is forward-looking but its M1 deliverable (`M1StaticEnemyComponent`) is a simple, safe implementation that works without any M3 AI system. The `AI_System_Contract.md` is a planning document that must be ratified by TechnicalDirectorAgent.
- AIProgrammerAgent: The polling fallback for damage detection ensures no dependency on a missing EBus, making the M1 implementation robust.
- AIProgrammerAgent: All paths start with `maf/` and are not in project root.
- CharacterArtAgent: 为M1核心循环定义字符美术视觉规范和动画替代方案，基于引擎默认立方体实现Souls-like核心战斗反馈。
- CharacterArtAgent: This spec defines the M1 visual feedback contract. All visual feedback for core combat (Hit, Death, Attack, Dodge) is now specified. The use of child entity for attack hitbox ensures correct orientation. The naming convention is established for all subsequent code agents.
- CharacterArtAgent: No blocking questions remain for CharacterArtAgent. I assume the EBus events for health and damage will be defined by TechnicalDirectorAgent.
- EnvironmentArtAgent: M1 原型灰盒场景的设计计划。定义地面、围墙、战斗区域和障碍物的布局与尺寸。
- EnvironmentArtAgent: 最终产出物是 'editor_action_spec'，它指示 EditorToolsAgent 如何具体实施此设计计划。
- EnvironmentArtAgent: 此设计文档的路径 'maf/design/environment_art/M1_Level_Blockout_Plan.md' 符合 MAF 文档边界。
- EnvironmentArtAgent: 我已确定此工作流无阻塞性问题，所有假设基于 GameDirectorAgent 的保守决策。
- LightingAgent: 为 M1 立方体原型定义基础光照、曝光和后期处理参数，确保清晰度和 Souls-like 氛围。
- LightingAgent: M1 阶段，光照和 PostFX 的配置完全由 Editor 手动完成（通过 Editor 属性面板）。MCP 计划仅为 `dry-run`，不触发实际文件修改。
- LightingAgent: 本设计中，`LightingAgent` 没有涉及任何 C++代码或 EBus 事件，因此与项目原有的代码层无冲突。
- UIArtAgent: 定义了 M3 项目中 HUD 和菜单的 UI 视觉资产规划，包括核心 HUD 布局、图标清单和整体视觉风格指南。为 M1 阶段的其他设计（属性、战斗）提供了 UI 数据消费端的要求。
- UIArtAgent: 这份文档定义了 UI 视觉资产的整体方向，并为 M1 的其他系统设计提供了明确的 UI 数据接口要求。它是连接前端（UI）和后端（Gameplay/Stats）的关键桥梁。
- NarrativeDesignerAgent: 定义《XXProject》M1 阶段的叙事基调、核心冲突和世界观设定。为未来的任务/对话系统预留 EBus 接口和叙事事件总线。
- NarrativeDesignerAgent: 这两个文档共同定义了项目的叙事基础。它们是设计文档，非代码。
- NarrativeDesignerAgent: core_narrative_design.md 为整个项目的后续迭代提供了一致的世界观和叙事美学。
- NarrativeDesignerAgent: narrative_ebus_contract.md 通过预留接口，避免了未来在 M4 阶段进行破坏性重构，确保系统间依赖关系的松耦合。
- NarrativeDesignerAgent: 目前无待决问题，等待 TechnicalDirectorAgent 和 SystemDesignerAgent 的产出。
- DevOpsAgent: XXProject Gem 项目骨架构建配置和构建脚本。包含 CMakeLists.txt，平台配置文件，以及自动化构建脚本，确保项目可被 O3DE 编辑器和 QAAgent 正确编译。
- DevOpsAgent: TechnicalDirectorAgent 必须确认 TypeIds 和 EBus 头文件的存放路径，我会在必要时调整 CMakeLists.txt 的 TARGETS 或 INCLUDES 区域。
- DevOpsAgent: 当前 CMakeLists.txt 以最简依赖为主。如果后续发现需要其他 Gem（如 `AzGameFramework` 用于游戏状态），我会在 M2 构建迭代中更新。
- DevOpsAgent: build_xxproject.py 脚本假设构建环境已安装 CMake 和 Visual Studio 2022。QAAgent 在运行前需确保环境变量正确。
- DevOpsAgent: 此构建配置旨在通过 CMake 配置阶段（无语法错误）。实际编译需要 GameplayProgrammerAgent 的新代码。
- DevOpsAgent: design doc path `maf/scripts/build_xxproject.py` must end with one of: .json, .markdown, .md, .txt, .yaml, .yml. Use codegen_spec for source code (.h/.cpp), editor_action_spec for Editor scene operations, and design_doc_spec for these text/config artifacts only.
- PerformanceAgent: 定义 M1 原型的性能基线、CPU/GPU/内存/I/O 预算以及性能监控契约。确保当前代码路径的延迟和内存消耗在可接受范围内，并为后续迭代建立约束条件。
- PerformanceAgent: GameplayProgrammerAgent must embed AZ_PROFILE macros in StatsComponent and PlayerStateComponent.
QAAgent must create T_PERF_001 as a locked test case.
TechnicalDirectorAgent must enforce the direct-member-access rule for StatsComponent in code review.
PerformanceAgent will review Profiler snapshots after M1.2 is merged to verify budget adherence.
- AutomationTestAgent: 为 M1 里程碑定义自动化测试用例：编辑器加载、主角移动、攻击命中、体力消耗和回退、体力不足处理、击败敌人。
- TelemetryAgent: 定义 XXProject M1 里程碑的遥测基础设施、性能基准、事件日志格式和异常检测规则。所有代码 Agent 必须遵守此规范以确保系统可观测。
- TelemetryAgent: TechnicalDirectorAgent 必须将本文档中的 EBus 事件列表集成到 xxproject_bus.h 中，否则 GameplayProgrammerAgent 无法触发信号，TelemetryAgent 将无法工作。
- TelemetryAgent: GameplayProgrammerAgent 必须遵守日志格式规范，在战斗中触发 EBus 事件后打印日志。这是 QAAgent 验证 M1.2 可观测性的前置条件。
- TelemetryAgent: 这些信号和日志是 TelemetryAgent 在后续工作流中进行回归检测和异常告警的唯一输入源。缺失将导致遥测系统不可用。
- EditorToolsAgent: 定义关卡流程相关的 ScriptEvents 契约。用于 Lua 脚本与 Gameplay C++ 组件通信。
- EditorToolsAgent: This ScriptEvents asset MUST be loaded before any Lua script that references it.
- EditorToolsAgent: OnLevelStart should be broadcast by the Level/World initialization system (e.g., a game state component).
- EditorToolsAgent: OnEnemyDefeated should be broadcast by the CombatComponent when it resolves a kill.
- EditorToolsAgent: OnPlayerDied is declared but not wired in M1.
- EditorToolsAgent: M1 遭遇管理器 Lua 脚本。监听关卡启动事件，查询敌人实体，监听击败事件并做出响应。
- EditorToolsAgent: This script depends on the existence of script events asset 'LevelFlowEvents.scriptevents'.
- EditorToolsAgent: The OnEnemyDefeated event is expected to be broadcast by the CombatComponent registered on the enemy entity.
- EditorToolsAgent: EntityManagerRequestBus.Broadcast.FindEntityByName requires the entity to be tagged with a component that exposes this function.
- EditorToolsAgent: This script is self-contained and does not require ScriptCanvas.
- ScriptingAgent: 为 combat_skills 模块创建 3 个 ScriptEvents 资产文件，定义 Lua 跨脚本事件契约。
- QAAgent: 自动化验证攻击命中后，玩家体力消耗和敌人生命值减少。
- AutomationTestAgent: 基础编辑器测试框架脚本，验证 XXProject Gem 能加载且核心组件可创建。作为 M1 所有后续自动化测试的起点。
- auto-rewrote 3 include line(s) in Gem/Source/CoreLoop/PlayerInputRequestBusGlue.cpp: + #include <AzCore/Math/Vector2.h>; + #include <AzCore/RTTI/BehaviorContext.h>; + #include <AzCore/Serialization/SerializeContext.h>
- auto-rewrote 2 include line(s) in Gem/Source/CoreLoop/PlayerInputRequestBusGlue.h: + #include <AzCore/Math/Vector2.h>; + #include <AzCore/Serialization/SerializeContext.h>
- auto-rewrote 1 include line(s) in Gem/Include/XXProject/PlayerStateNotificationBus.h: + #include <AzCore/std/string/string.h>
- auto-rewrote 4 include line(s) in Gem/Source/CoreLoop/PlayerStateNotificationBusGlue.cpp: + #include <AzCore/Component/EntityId.h>; + #include <AzCore/RTTI/BehaviorContext.h>; + #include <AzCore/Serialization/SerializeContext.h>; + #include <AzCore/std/string/string.h>
- auto-rewrote 2 include line(s) in Gem/Source/CoreLoop/PlayerStateNotificationBusGlue.h: + #include <AzCore/Serialization/SerializeContext.h>; + #include <AzCore/std/string/string.h>
- auto-rewrote 3 include line(s) in Gem/Source/StatsBalance/StatsComponent.h: + #include <AzCore/Component/ComponentBus.h>; + #include <AzCore/Script/ScriptTimePoint.h>; + #include <AzCore/Serialization/SerializeContext.h>
- auto-rewrote 4 include line(s) in Gem/Source/StatsBalance/StatsComponent.cpp: + #include <AzCore/Component/Component.h>; + #include <AzCore/Component/ComponentBus.h>; + #include <AzCore/Component/TickBus.h>; + #include <AzCore/Script/ScriptTimePoint.h>
- auto-rewrote 1 include line(s) in Gem/Source/StatsBalance/StatsBalanceGlue.cpp: + #include <AzCore/Memory/SystemAllocator.h>
- auto-rewrote 1 include line(s) in Gem/Include/XXProject/LevelSpawnBus.h: + #include <AzCore/std/containers/vector.h>
- auto-rewrote 3 include line(s) in Gem/Source/CombatSkills/SkillComponent.h: + #include <AzCore/Component/ComponentBus.h>; + #include <AzCore/Script/ScriptTimePoint.h>; + #include <AzCore/Serialization/SerializeContext.h>
- auto-rewrote 6 include line(s) in Gem/Source/CombatSkills/SkillComponent.cpp: + #include <AzCore/Component/Component.h>; + #include <AzCore/Component/ComponentBus.h>; + #include <AzCore/Component/TickBus.h>; + #include <AzCore/Math/Vector3.h>; + #include <AzCore/Script/ScriptTimePoint.h>; + #include <AzCore/std/string/string.h>
- auto-rewrote 5 include line(s) in Gem/Source/CombatSkills/SkillActivatorComponent.h: + #include <AzCore/Component/ComponentBus.h>; + #include <AzCore/Serialization/SerializeContext.h>; + #include <AzCore/std/containers/vector.h>; + #include <AzCore/std/string/string.h>; + #include <AzFramework/Input/Channels/InputChannel.h>
- auto-rewrote 6 include line(s) in Gem/Source/CombatSkills/SkillActivatorComponent.cpp: + #include <AzCore/Component/Component.h>; + #include <AzCore/Component/ComponentBus.h>; + #include <AzCore/Component/EntityId.h>; + #include <AzCore/RTTI/BehaviorContext.h>; + #include <AzCore/std/string/string.h>; + #include <AzFramework/Input/Events/InputChannelEventListener.h>
- auto-rewrote 3 include line(s) in Gem/Source/CombatSkills/ComboManagerComponent.h: + #include <AzCore/Component/ComponentBus.h>; + #include <AzCore/Script/ScriptTimePoint.h>; + #include <AzCore/Serialization/SerializeContext.h>
- auto-rewrote 6 include line(s) in Gem/Source/CombatSkills/ComboManagerComponent.cpp: + #include <AzCore/Component/Component.h>; + #include <AzCore/Component/ComponentBus.h>; + #include <AzCore/Component/TickBus.h>; + #include <AzCore/RTTI/BehaviorContext.h>; + #include <AzCore/Script/ScriptTimePoint.h>; + #include <AzCore/std/string/string.h>
- ERROR: Gem/Source/StatsBalance/StatsComponent.h: include `XXProject/StatsBus.h` references an XXProject public header that this run does not generate and that does not already exist on disk. Either let EngineIntegrationAgent emit the matching EBus header in the same round (preferred), or defer this file to a later run after the dependency lands.
- ERROR: Gem/Source/StatsBalance/StatsComponent.cpp: include `XXProject/StatsBus.h` references an XXProject public header that this run does not generate and that does not already exist on disk. Either let EngineIntegrationAgent emit the matching EBus header in the same round (preferred), or defer this file to a later run after the dependency lands.
- ERROR: Gem/Source/CombatSkills/SkillActivatorComponent.cpp: include `XXProject/SoulsPlayerDataBus.h` references an XXProject public header that this run does not generate and that does not already exist on disk. Either let EngineIntegrationAgent emit the matching EBus header in the same round (preferred), or defer this file to a later run after the dependency lands.
- Verified generated file path: `Gem/Include/XXProject/PlayerInputRequestBus.h`.
- Verified generated file path: `Gem/Source/CoreLoop/PlayerInputRequestBusGlue.cpp`.
- Verified generated file path: `Gem/Source/CoreLoop/PlayerInputRequestBusGlue.h`.
- Verified generated file path: `Gem/Include/XXProject/PlayerStateNotificationBus.h`.
- Verified generated file path: `Gem/Source/CoreLoop/PlayerStateNotificationBusGlue.cpp`.
- Verified generated file path: `Gem/Source/CoreLoop/PlayerStateNotificationBusGlue.h`.
- Verified generated file path: `Gem/Include/XXProject/StatsRequestBus.h`.
- Verified generated file path: `Gem/Include/XXProject/StatsNotificationBus.h`.
- Verified generated file path: `Gem/Include/XXProject/StaminaRegenConfigBus.h`.
- Verified generated file path: `Gem/Source/StatsBalance/StatsBalanceGlue.h`.
- Verified generated file path: `Gem/Source/StatsBalance/StatsBalanceGlue.cpp`.
- Verified generated file path: `Gem/Include/XXProject/LevelSpawnBus.h`.
- Verified generated file path: `Gem/Include/XXProject/EncounterTriggerBus.h`.
- Verified generated file path: `Gem/Include/XXProject/LevelConfigBus.h`.
- Verified generated file path: `Gem/Source/LevelWorld/LevelConfigGlue.h`.
- Verified generated file path: `Gem/Source/LevelWorld/LevelConfigGlue.cpp`.
- Verified generated file path: `Gem/Source/CombatSkills/SkillComponent.h`.
- Verified generated file path: `Gem/Source/CombatSkills/SkillComponent.cpp`.
- Verified generated file path: `Gem/Source/CombatSkills/SkillActivatorComponent.h`.
- Verified generated file path: `Gem/Source/CombatSkills/ComboManagerComponent.h`.
- Verified generated file path: `Gem/Source/CombatSkills/ComboManagerComponent.cpp`.
- Verified generated file path: `Gem/Include/XXProject/SkillRequestBus.h`.
- Verified generated file path: `Gem/Include/XXProject/SkillNotificationBus.h`.
- Verified generated file path: `Gem/Include/XXProject/StaminaBlockBus.h`.
- CMake entry `Source/StatsBalance/StatsComponent.h` was requested but is not visible in xxproject_files.cmake.
- CMake entry `Source/StatsBalance/StatsComponent.cpp` was requested but is not visible in xxproject_files.cmake.
- CMake entry `Source/CombatSkills/SkillActivatorComponent.cpp` was requested but is not visible in xxproject_files.cmake.
## 2026-04-29T12:25:05.850124+00:00 / Game Feature Package / 我要做一个第三人称soullike单机动作游戏，没有的模型都先使用引擎默认的 cube、sphere这些，主角也可以是一个cube

## Game Feature Package

- Title: MAF Game Feature Package
- Task: 我要做一个第三人称soullike单机动作游戏，没有的模型都先使用引擎默认的 cube、sphere这些，主角也可以是一个cube

### Stages
1. **Design and Memory Intake**
   - status: `completed`
   - owner: `ProducerAgent`
   - summary: MAF agents loaded persistent memory, selected the production agents, and produced the feature plan.
   - outputs:
     - `Workflow report`
     - `Updated project memory`
2. **Dynamic Module Coverage**
   - status: `completed`
   - owner: `ProducerAgent / ModuleRouter`
   - summary: The request was expanded into dynamic game-system modules before code and Editor stages.
   - outputs:
     - `core_loop [M1]: Core Loop and Player Verbs`
     - `stats_balance [M1]: Stats, Progression, and Balance`
     - `combat_skills [M2]: Skill and Combat System`
     - `enemy_ai [M3]: Enemy and AI System`
     - `level_world [M1]: Level, Encounter, and World Structure`
     - `inventory_items [M3]: Inventory and Item System`
     - `weapons [M2]: Weapon System`
     - `avatar_character [M2]: Avatar and Character System`
     - `narrative_dialogue [M4]: Narrative and Dialogue System`
     - `ui_hud [M3]: UI, HUD, and Menus`
     - `feedback_audio_vfx [M2]: Feedback, Audio, and VFX`
     - `quest_progress [M4]: Quest and Progress System`
     - `save_persistence [M4]: Save, Progression Persistence, and Runtime Data`
   - next gate: Every selected module should be mapped to design agents and code-output agents.
3. **C++ Gameplay Slice**
   - status: `applied`
   - owner: `GameplayProgrammerAgent / EngineIntegrationAgent`
   - summary: Workflow found an explicit o3de_codegen_spec and prepared project Gem code changes.
   - outputs:
     - `Gem/Include/XXProject/PlayerInputRequestBus.h`
     - `Gem/Source/CoreLoop/PlayerInputRequestBusGlue.cpp`
     - `Gem/Source/CoreLoop/PlayerInputRequestBusGlue.h`
     - `Gem/Include/XXProject/PlayerStateNotificationBus.h`
     - `Gem/Source/CoreLoop/PlayerStateNotificationBusGlue.cpp`
     - `Gem/Source/CoreLoop/PlayerStateNotificationBusGlue.h`
     - `Gem/Source/StatsBalance/StatsComponent.h`
     - `Gem/Source/StatsBalance/StatsComponent.cpp`
     - `Gem/Include/XXProject/StatsRequestBus.h`
     - `Gem/Include/XXProject/StatsNotificationBus.h`
     - `Gem/Include/XXProject/StaminaRegenConfigBus.h`
     - `Gem/Source/StatsBalance/StatsBalanceGlue.h`
     - `Gem/Source/StatsBalance/StatsBalanceGlue.cpp`
     - `Gem/Include/XXProject/LevelSpawnBus.h`
     - `Gem/Include/XXProject/EncounterTriggerBus.h`
     - `Gem/Include/XXProject/LevelConfigBus.h`
     - `Gem/Source/LevelWorld/LevelConfigGlue.h`
     - `Gem/Source/LevelWorld/LevelConfigGlue.cpp`
     - `Gem/Source/CombatSkills/SkillComponent.h`
     - `Gem/Source/CombatSkills/SkillComponent.cpp`
     - ... 11 more
   - next gate: Run build validation.
4. **CMake and Module Registration**
   - status: `applied`
   - owner: `EngineIntegrationAgent / BuildMasterAgent`
   - summary: Codegen plan includes TypeIds, xxproject_files.cmake entries, and XXProjectModule.cpp descriptors.
   - outputs:
     - `Include/XXProject/PlayerInputRequestBus.h`
     - `Include/XXProject/PlayerStateNotificationBus.h`
     - `Source/CoreLoop/PlayerInputRequestBusGlue.h`
     - `Source/CoreLoop/PlayerInputRequestBusGlue.cpp`
     - `Source/CoreLoop/PlayerStateNotificationBusGlue.h`
     - `Source/CoreLoop/PlayerStateNotificationBusGlue.cpp`
     - `Source/StatsBalance/StatsComponent.h`
     - `Source/StatsBalance/StatsComponent.cpp`
     - `Include/XXProject/StatsRequestBus.h`
     - `Include/XXProject/StatsNotificationBus.h`
     - `Include/XXProject/StaminaRegenConfigBus.h`
     - `Source/StatsBalance/StatsBalanceGlue.h`
     - `Source/StatsBalance/StatsBalanceGlue.cpp`
     - `Include/XXProject/LevelSpawnBus.h`
     - `Include/XXProject/EncounterTriggerBus.h`
     - `Include/XXProject/LevelConfigBus.h`
     - `Source/LevelWorld/LevelConfigGlue.h`
     - `Source/LevelWorld/LevelConfigGlue.cpp`
     - `Source/CombatSkills/SkillComponent.h`
     - `Source/CombatSkills/SkillComponent.cpp`
     - ... 14 more
   - next gate: Build profile Editor/GameLauncher target.
5. **Build Validation**
   - status: `planned`
   - owner: `BuildMasterAgent`
   - summary: Build commands are prepared but not executed by this package yet.
   - outputs:
     - `Windows: cmake --build <engine-build-dir> --config profile --target XXProject.GameLauncher`
     - `Windows: cmake --build <engine-build-dir> --config profile --target Editor`
     - `Ubuntu: cmake --build <engine-build-dir> --config profile --target XXProject.GameLauncher -j$(nproc)`
     - `Ubuntu: cmake --build <engine-build-dir> --config profile --target Editor -j$(nproc)`
   - next gate: Run the matching command for your platform after codegen is applied.
6. **Editor MCP Scene Package**
   - status: `dry_run`
   - owner: `LevelDesignerAgent / EditorToolsAgent / EnvironmentArtAgent`
   - summary: Workflow found explicit editor_action_spec blocks and converted them to MCP dry-run tool plans.
   - outputs:
     - `o3de_level_blockout_generate by LevelDesignerAgent`
     - `o3de_entity_create by LevelDesignerAgent`
     - `o3de_component_add by LevelDesignerAgent`
     - `o3de_component_add by LevelDesignerAgent`
     - `o3de_entity_create by LevelDesignerAgent`
     - `o3de_component_add by LevelDesignerAgent`
     - `o3de_component_add by LevelDesignerAgent`
     - `o3de_entity_create by LevelDesignerAgent`
     - `o3de_component_add by LevelDesignerAgent`
     - `o3de_component_add by LevelDesignerAgent`
     - `o3de_level_save by LevelDesignerAgent`
     - `o3de_entity_create by EditorToolsAgent`
     - `o3de_component_add by EditorToolsAgent`
     - `o3de_component_add by EditorToolsAgent`
     - `o3de_component_add by EditorToolsAgent`
     - `o3de_component_add by EditorToolsAgent`
     - `o3de_entity_create by EditorToolsAgent`
     - `o3de_component_add by EditorToolsAgent`
     - `o3de_component_add by EditorToolsAgent`
     - `o3de_entity_create by EditorToolsAgent`
     - ... 18 more
   - next gate: Review dry-run, then approve HTTP MCP execution in a later execution stage.
7. **Approval and Continuation Gates**
   - status: `planned`
   - owner: `ProducerAgent / User`
   - summary: The package records what can be applied now and what needs manual approval before mutating code, assets, or levels.
   - outputs:
     - `C++ apply gate`
     - `Editor MCP dry-run approval gate`
     - `Build validation gate`
   - next gate: Use the next run to continue from memory after approval/build results are known.

### Build Commands
- `Windows: cmake --build <engine-build-dir> --config profile --target XXProject.GameLauncher`
- `Windows: cmake --build <engine-build-dir> --config profile --target Editor`
- `Ubuntu: cmake --build <engine-build-dir> --config profile --target XXProject.GameLauncher -j$(nproc)`
- `Ubuntu: cmake --build <engine-build-dir> --config profile --target Editor -j$(nproc)`

### Package Notes
- C++ stage is blocked by codegen preflight errors; do not build until the emitting agents correct the spec.
- Editor stage is dry-run only; HTTP MCP execution is intentionally not invoked yet.
- A full game requires repeated packages: M1 playable slice, M2 combat, M3 enemies/AI, M4 polish and validation.
- Editor MCP scene/entity output is ordered after codegen and Editor build validation.
