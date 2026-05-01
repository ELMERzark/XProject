# M3 物品系统设计文档

## Goal

定义 XXProject 中物品系统的分类体系、数值设计基线、装备槽位布局以及系统架构（组件 + EBus 交互）。

## Non-Goals

- 不涉及物品掉落/拾取的具体实现（由 `ItemPickupComponent` 处理）。
- 不涉及 UI 表现（背包界面、装备栏渲染）。
- 不涉及物品合成/分解系统。

## 物品分类

物品按功能分为以下三大类，每类下细分若干子类型。

| 大类 | 子类型 | 示例 | 堆叠上限 | 是否可装备 |
|------|--------|------|----------|------------|
| 武器 | 单手剑 | 铁剑 | 1 | 是（主手/副手） |
| 武器 | 双手剑 | 巨剑 | 1 | 是（主手，占用双手） |
| 武器 | 弓 | 短弓 | 1 | 是（主手） |
| 武器 | 法杖 | 学徒法杖 | 1 | 是（主手） |
| 防具 | 头盔 | 铁盔 | 1 | 是（头盔） |
| 防具 | 胸甲 | 锁子甲 | 1 | 是（胸甲） |
| 防具 | 护腿 | 皮护腿 | 1 | 是（护腿） |
| 防具 | 靴子 | 铁靴 | 1 | 是（靴子） |
| 防具 | 盾牌 | 木盾 | 1 | 是（副手） |
| 消耗品 | 药水 | 生命药水 | 10 | 否 |
| 消耗品 | 食物 | 面包 | 20 | 否 |
| 消耗品 | 弹药 | 箭矢 | 50 | 否 |
| 消耗品 | 材料 | 铁矿石 | 99 | 否 |
| 钥匙 | 钥匙 | 地牢钥匙 | 1 | 否 |

## 数值设计基线

### 攻击力（Weapon Attack）

| 物品等级 | 单手剑 | 双手剑 | 弓 | 法杖 |
|----------|--------|--------|-----|------|
| 普通 | 5-8 | 10-15 | 4-7 | 6-10 |
| 优秀 | 9-13 | 16-22 | 8-12 | 11-16 |
| 稀有 | 14-19 | 23-30 | 13-18 | 17-23 |
| 史诗 | 20-26 | 31-40 | 19-25 | 24-31 |

### 防御力（Armor Defense）

| 物品等级 | 头盔 | 胸甲 | 护腿 | 靴子 | 盾牌 |
|----------|------|------|------|------|------|
| 普通 | 2-3 | 5-8 | 3-5 | 2-3 | 4-6 |
| 优秀 | 4-5 | 9-13 | 6-8 | 4-5 | 7-10 |
| 稀有 | 6-8 | 14-19 | 9-12 | 6-8 | 11-15 |
| 史诗 | 9-11 | 20-26 | 13-16 | 9-11 | 16-20 |

### 堆叠上限

| 物品类型 | 堆叠上限 |
|----------|----------|
| 武器/防具/钥匙 | 1 |
| 药水 | 10 |
| 食物 | 20 |
| 弹药 | 50 |
| 材料 | 99 |

### 重量（Weight）

| 物品类型 | 基础重量（单位） |
|----------|------------------|
| 单手剑 | 2.0 |
| 双手剑 | 5.0 |
| 弓 | 2.5 |
| 法杖 | 3.0 |
| 头盔 | 1.5 |
| 胸甲 | 5.0 |
| 护腿 | 3.0 |
| 靴子 | 1.5 |
| 盾牌 | 4.0 |
| 药水 | 0.5 |
| 食物 | 0.3 |
| 弹药 | 0.1 |
| 材料 | 0.5 |

### 价值（Value，金币）

| 物品等级 | 基础价值范围 |
|----------|--------------|
| 普通 | 5-20 |
| 优秀 | 25-60 |
| 稀有 | 70-150 |
| 史诗 | 180-400 |

## 装备槽位

每个角色实体拥有以下固定装备槽位：

| 槽位名称 | 可装备类型 | 说明 |
|----------|------------|------|
| `MainHand` | 武器（单手/双手）、法杖、弓 | 主手武器槽。双手武器占用此槽且禁止副手装备。 |
| `OffHand` | 盾牌、单手武器 | 副手槽。当主手为双手武器时此槽不可用。 |
| `Helmet` | 头盔 | 头部防具。 |
| `Chest` | 胸甲 | 躯干防具。 |
| `Legs` | 护腿 | 腿部防具。 |
| `Boots` | 靴子 | 脚部防具。 |

### 槽位约束

- 每个槽位同时只能装备一个物品。
- 双手武器装备到 `MainHand` 时，`OffHand` 必须为空，且 `EquipItem` 调用会返回 false 如果 `OffHand` 非空。
- 装备/卸下操作通过 `EquipmentRequestBus` 完成。

## 系统架构

### 组件职责

| 组件 | 文件 | 职责 |
|------|------|------|
| `ItemComponent` | `Gem/Source/Items/ItemComponent.{h,cpp}` | 管理单个物品实体（名称、堆叠、重量、价值、类型）。订阅 `ItemRequestBus` 处理使用/丢弃。 |
| `InventoryComponent` | `Gem/Source/Items/InventoryComponent.{h,cpp}` | 管理背包（物品列表、容量）。订阅 `InventoryRequestBus`，调用 `ItemNotificationBus` 通知物品状态变化。 |
| `EquipmentComponent` | `Gem/Source/Items/EquipmentComponent.{h,cpp}` | 管理装备槽位。订阅 `EquipmentRequestBus`，调用 `InventoryRequestBus` 检查物品是否存在。 |
| `ItemPickupComponent` | `Gem/Source/Items/ItemPickupComponent.{h,cpp}` | 碰撞触发拾取，通过 `InventoryRequestBus::AddItem` 将物品加入背包。 |

### EBus 交互流程

```
[玩家实体]                    [物品实体]
    |                             |
    |-- InventoryRequestBus::AddItem(itemId) --> InventoryComponent
    |                                   |
    |                                   |-- ItemNotificationBus::OnItemPickedUp(playerId) --> ItemComponent
    |                                   |
    |<-- InventoryNotificationBus::OnItemAdded(itemId) --> 其他监听者

[玩家实体]                    [物品实体]
    |                             |
    |-- EquipmentRequestBus::EquipItem(itemId, "MainHand") --> EquipmentComponent
    |                                   |
    |                                   |-- InventoryRequestBus::ContainsItem(itemId) --> InventoryComponent
    |                                   |-- InventoryRequestBus::RemoveItem(itemId) --> InventoryComponent
    |                                   |
    |<-- EquipmentNotificationBus::OnItemEquipped(itemId, "MainHand") --> 其他监听者

[玩家实体]                    [物品实体]
    |                             |
    |-- ItemRequestBus::UseItem() --> ItemComponent
    |                                   |
    |<-- ItemNotificationBus::OnItemUsed() --> 其他监听者
```

### 关键接口签名

所有接口签名严格遵循已定义的 Bus header：

- `ItemRequestBus`：`UseItem()`、`DropItem()`、`GetItemName()`、`GetStackCount()`、`SetStackCount(int)`、`GetMaxStackSize()`、`IsStackable()`、`GetWeight()`、`GetValue()`、`GetItemType()`
- `ItemNotificationBus`：`OnItemUsed()`、`OnItemDropped()`、`OnStackCountChanged(int, int)`、`OnItemPickedUp(AZ::EntityId)`
- `InventoryRequestBus`：`AddItem(AZ::EntityId)`、`RemoveItem(AZ::EntityId)`、`GetItemCount(AZ::EntityId)`、`GetOccupiedSlots()`、`GetCapacity()`、`SetCapacity(int)`、`HasRoomFor(AZ::EntityId)`、`ContainsItem(AZ::EntityId)`、`GetAllItems()`
- `InventoryNotificationBus`：`OnItemAdded(AZ::EntityId)`、`OnItemRemoved(AZ::EntityId)`、`OnCapacityChanged(int, int)`、`OnInventoryFull()`、`OnInventoryNoLongerFull()`
- `EquipmentRequestBus`：`EquipItem(AZ::EntityId, const AZStd::string&)`、`UnequipItem(const AZStd::string&)`、`GetEquippedItem(const AZStd::string&)`、`GetEquippedItems()`、`IsSlotOccupied(const AZStd::string&)`、`GetSlotNames()`、`GetEquippedCount()`
- `EquipmentNotificationBus`：`OnItemEquipped(AZ::EntityId, const AZStd::string&)`、`OnItemUnequipped(AZ::EntityId, const AZStd::string&)`、`OnEquipmentChanged()`

## Open Questions

1. 是否支持物品耐久度系统？当前设计未包含耐久度数值。
2. 是否支持物品随机词缀（如 +5 火焰伤害）？当前设计仅包含基础攻击/防御数值。
3. 双手武器占用双手的规则是否需要在 `EquipmentComponent` 中硬编码，还是通过配置表驱动？
4. 是否允许同一物品同时存在于多个背包中（如共享仓库）？当前设计假设每个物品实体唯一属于一个背包。

## 相关文件

- [ItemBus.h](../../../Gem/Include/XXProject/ItemBus.h)
- [InventoryBus.h](../../../Gem/Include/XXProject/InventoryBus.h)
- [EquipmentBus.h](../../../Gem/Include/XXProject/EquipmentBus.h)
- [ItemComponent.h](../../../Gem/Source/Items/ItemComponent.h)
- [InventoryComponent.h](../../../Gem/Source/Items/InventoryComponent.h)
- [EquipmentComponent.h](../../../Gem/Source/Items/EquipmentComponent.h)
- [ItemPickupComponent.h](../../../Gem/Source/Items/ItemPickupComponent.h)
