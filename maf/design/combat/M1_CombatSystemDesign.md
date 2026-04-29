# M1 Combat System Design Document

## 1. Attack Hitbox Specification
- **Trigger**: Shape Collider (Box) attached to a child entity.
- **Size**: 2.0m (length) x 1.0m (height) x 1.0m (width).
- **Offset from Player Center**: (1.5m, 0.0m, 0.0m) along player forward direction.
- **Activation**: Active only during `PlayerState == Attack`.
- **Target Filter**: Physis collision events. Filter for entities with Tag `"Enemy"`.

## 2. Timing Values
| Action | Windup (s) | Active (s) | Recovery (s) | Total (s) | Notes |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Attack | 0.3 | 0.2 | 0.3 | 0.8 | Player cannot move/dodge during any phase. |
| Dodge | N/A | 0.4 (iframes) | 0.1 | 0.5 | Player cannot attack during dodge. |

## 3. Hit Reaction & Knockback
- **On Player Hit**: Enemy stun for 0.2s.
- **On Enemy Hit**: Enemy stun for 0.2s. Knockback: 2m/s for 0.2s opposite player facing.

## 4. Stamina Regen Specification
- **Rate**: 15 / second.
- **Condition**: Player in `Idle` or `Move` state. Not in `Attack`, `Dodge`, `Hit` or any sub-state (`Windup`, `Recovery`).
- **Delay**: After completing an attack/dodge, regen is blocked for 0.5s.

## 5. Numeric Alignment Table
| Parameter | Player | Enemy |
| :--- | :--- | :--- |
| Initial HP | 100 | 100 |
| Attack Power | 10 | 10 |
| Damage Per Hit | 30 | 10 |
| Attack Stamina Cost | 20 | N/A |
| Dodge Stamina Cost | 15 | N/A |
| Stamina Regen Rate | 15/s | N/A |

## 6. EBus Event Placeholders
- `OnStaminaChanged(float)`
- `OnStaminaDepleted()`
- `OnHPChanged(float, float)`
- `OnEnemyDefeated(EntityId)`

## 7. 程序员执行指南
- `CombatComponent` 应实现攻击碰撞体的创建和生命周期管理。
- `StatsComponent` 应处理体力恢复逻辑和体力不足检查。
- 通过 Physics EBus 监听碰撞事件，过滤目标敌人。
- 使用自定义 `GameplayTag` 组件标记敌人实体。