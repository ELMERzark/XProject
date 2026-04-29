# UI 视觉资产规划文档

## 1. 整体视觉风格
- **主题**: 采用 Souls-like 游戏常见的**低饱和度、黑暗幻想**风格，配合高对比度的 UI 元素，确保在激烈战斗中清晰可读。
- **颜色方案**:
  - 主色: 深灰 (#2a2a2a)、暗金 (#cda85e)
  - 强调色: 红色 (#ff3333) - 用于生命值；黄色 (#ffd700) - 用于体力值
  - 文字色: 白色 (#ffffff) - 用于关键信息；浅灰 (#aaaaaa) - 用于次要信息
- **字体**: 使用 O3DE 默认字体 `VeraMono` 或系统字体，优先保证清晰度。
- **素材策略**: M1 阶段所有 UI 元素使用 O3DE 内置的 `Label`、`Image` 组件及引擎默认的方形、圆形几何体作为占位符。M3 及以后会替换为实际制作的贴图素材。

## 2. M1 核心 HUD 布局需求 (运行时必须展示)

布局设计：一个“精简”的 HUD，展示玩家最关键的生存和资源信息。

### 2.1 生命值 (HP) 条
- **位置**: 屏幕底部中央偏左，水平放置。
- **视觉表现**:
  - 背景: 一个深灰色半透明长条。
  - 前景: 红色长条，宽度根据当前 HP / 最大 HP 缩放。
  - 数字显示: 在血条右侧，显示为 `当前HP / 最大HP` (例如 `75 / 100`)。
- **状态反馈**:
  - 当受到伤害时：红条快速减少，并触发**短暂闪烁** (约 0.3 秒)。
  - 当生命值低于 30% 时：红条边缘变为更亮的红色，并轻微脉冲动画。

### 2.2 体力值 (Stamina) 条
- **位置**: 位于生命值血条正下方。
- **视觉表现**:
  - 背景: 一个深灰色半透明长条。
  - 前景: 黄色长条，宽度根据当前 Stamina / 最大 Stamina 缩放。
- **状态反馈**:
  - 当使用攻击/闪避时：黄条瞬间减少。
  - 当体力恢复时：黄条平滑填充。
  - 当体力耗尽 (<15) 时：黄条变为灰色，并持续闪烁，提示玩家无法动作。
  - **无需数字显示**（通过横条长度直观感知）。

### 2.3 目标锁定指示器 (M1 预留，M2 实现)
- **位置**: 屏幕正中央。
- **视觉表现**: 一个小型、动态的十字准星或圆圈，当玩家锁定敌人时出现并环绕敌人。M1 阶段保持隐藏。

## 3. UI 资产清单
| 资产名称 | 类型 | 用途 | 创建策略 | 当前状态 |
| :--- | :--- | :--- | :--- | :--- |
| HP_Bar_Background | 2D 贴图/UI Element | 血条背景 | M1: 使用引擎默认的深灰矩形；M3: 替换为带边框的纹理。 | M1 占位 |
| HP_Bar_Fill | 2D 贴图/UI Element | 血条填充 | M1: 使用红色填充的矩形；M3: 替换为红色渐变色纹理。 | M1 占位 |
| Stamina_Bar_Background | 2D 贴图/UI Element | 体力条背景 | M1: 使用引擎默认的深灰矩形；M3: 替换为带纹理的圆角矩形。 | M1 占位 |
| Stamina_Bar_Fill | 2D 贴图/UI Element | 体力条填充 | M1: 使用黄色填充的矩形；M3: 替换为闪烁/流动特效的纹理。 | M1 占位 |
| Lock_On_Indicator | 2D 贴图/UI Element | 目标锁定准星 | M2 实现。M1 不创建。 | 无 |
| Damage_Vignette | 2D 贴图 | 受伤时屏幕边缘泛红效果 | M1: 使用半透明红色圆形渐变覆盖层，受伤时透明度变化，模拟 UI 反馈。 | M1 占位 |
| UI_Font | 字体文件 | 显示 HP 数字 | 使用 O3DE 默认字体 `VeraMono.ttf`。 | 引擎自带 |

## 4. 图标需求 (M3 及以后)
虽然 M1 不实现图标，但提前规划图标清单，以便后续系统设计参考：

| 图标名称 | 用途 | 尺寸 (px) | 风格 | 备注 |
| :--- | :--- | :--- | :--- | :--- |
| icon_weapon_sword | 武器栏位 | 64x64 | 高对比度，扁平，金属质感 | |
| icon_item_estus | 血瓶道具 | 64x64 | 发光玻璃瓶 | |
| icon_buff_strength | 增益状态 | 32x32 | 简单图形符号 | |
| icon_debuff_poison | 减益状态 | 32x32 | 紫色骷髅头 | |
| icon_equipment_slot | 装备槽位 | 48x48 | 带虚线边框的空槽 | |

## 5. EBus 事件需求 (UI 层消费)
为了驱动上述 UI 状态，我要求 `SystemDesignerAgent` 和 `CombatDesignerAgent` 在设计 EBus 事件时，务必包含以下用于 UI 更新的通知（Notifies）：

| EBus 事件名 | 发送时机 | 负载 (Payload) | 消费 UI 组件 |
| :--- | :--- | :--- | :--- |
| `OnPlayerHpChanged` | HP 属性变化时 | `float newHp`, `float maxHp` | HP_Bar (更新宽度和数值) |
| `OnPlayerStaminaChanged` | Stamina 属性变化时 | `float newStamina`, `float maxStamina` | Stamina_Bar (更新宽度) |
| `OnPlayerHpCritical` | HP 低于 30% 时 | `float currentHp`, `float maxHp` | HP_Bar (触发脉冲动画) |
| `OnPlayerStaminaEmpty` | Stamina 耗尽 (<15) 时 | `float currentStamina` | Stamina_Bar (触发闪烁动画) |
| `OnPlayerTakeDamage` | 玩家受到伤害时 | `float damageAmount`, `AZ::EntityId attacker` | Damage_Vignette (触发透明度变化) |
| `OnEnemyLocked` | 玩家锁定敌人时 | `AZ::EntityId targetEntity` | Lock_On_Indicator (显示并更新位置) |
| `OnEnemyUnlocked` | 玩家解锁敌人时 | `(void)` | Lock_On_Indicator (隐藏) |

> **说明**: 这些 EBus 事件是 UI 层消费的必需品。请 TechnicalDirectorAgent 在定义 TypeIds 和 EBus 接口时，将这些事件纳入契约，以确保 UI 系统能在 M1/M2 阶段正确接收到数据。