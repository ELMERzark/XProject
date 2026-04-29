# 叙事系统 EBus 接口预留契约 (M1)

## 总则
本文件定义了两个在未来(M4)将被实现的叙事相关 EBus 接口。在本轮 M1 中，它们**只被声明但不实现**。

**兼容性声明**：此 EBus 接口不与任何现有 M1 组件(StatsComponent, CombatComponent, PlayerControllerComponent)冲突。它们是独立的观察者总线。

## 1. 任务系统请求总线 (XXQuestSystemRequestBus)
- **职责**：创建、更新、查询任务进度。
- **命名法**：使用 `XX` 作为项目前缀。
- **接口定义** (仅用于类型展示，不会被编译)：
```cpp
// XXQuestSystemRequestBus
// 未来将被用于管理任务。
// 方法示例:
// virtual AZ::u64 CreateQuest(const AZStd::string& questId);
// virtual bool UpdateObjective(const AZ::u64 questHandle, const AZStd::string& objectiveKey, int progressDelta);
// virtual bool IsQuestCompleted(const AZ::u64 questHandle);
```

## 2. 叙事事件通知总线 (XXNarrativeEventBus)
- **职责**：广播高层级的叙事事件，供任务系统、UI、成就系统等监听。
- **事件定义** (本轮 M1 代码安全可调用的高层事件)：
  - `OnEnemyDefeated(const AZ::EntityId& enemyId, const AZStd::string& enemyType)` - 敌人被击败时触发。
  - `OnPlayerDied()` - 玩家死亡时触发。
  - `OnItemAcquired(const AZStd::string& itemId, int count)` - 未来物品拾取时触发。
  - `OnRegionEntered(const AZStd::string& regionTag)` - 未来进入特定区域时触发。

## 3. M1 中的安全使用规则
- `CombatComponent` 和 `StatsComponent` 在敌人被击败或玩家死亡时，可以安全地调用 `XXNarrativeEventBus::OnEnemyDefeated(...)` 或 `XXNarrativeEventBus::OnPlayerDied()`。
- 即使没有 handler 监听，这些调用也是安全的，不会导致崩溃。
- **任何 M1 代码都不应该尝试监听这些事件**，因为监听方还不存在。这是为 M4 准备的接口。

## 4. 对 TechnicalDirectorAgent 的要求
- 请在 `xxproject_bus.h` 文件中以注释形式或 `#ifdef XX_FUTURE` 块的形式包含这些接口的未来声明，以防止与未来其他系统（如 `inventory_items`）产生命名冲突。
- 确保 `XXNarrativeEventBus` 和 `XXQuestSystemRequestBus` 的命名空间不与任何现有/计划中的系统冲突。