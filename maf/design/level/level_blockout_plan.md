# M1 灰盒布局计划: Prototype_Level

## 1. 目标
构建一个最小可行的 3D 空间，用于测试 M1 核心循环（移动 + 战斗）。所有对象均为灰盒（默认材质/颜色）。

## 2. 设计方案：罗马竞技场
- **结构**：一个巨大的平坦圆形或方形竞技场（此处采用方形以简化操作）。
- **大小**：50m x 50m x 0.5m 的地面，四周为 50m x 3m x 0.5m 的墙壁。总空间约 2500 平方米，远大于战斗所需空间，确保玩家不会感到局促。
- **材质**：所有立方体使用 `Base` 材质（默认灰色），无需自定义。

## 3. 实体放置清单（供 EditorToolsAgent 使用）

### 3.1 静态场景实体（无自定义组件）

| 实体名称 | 类型 | 位置 (x,y,z) | 缩放 (w,d,h) | 旋转 | 组件 | 描述 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `Ground` | Cube | (0, 0, -0.25) | (50, 50, 0.5) | (0,0,0) | 无 | 灰色扁平地面 |
| `Wall_North` | Cube | (0, 25, 1.5) | (50, 0.5, 3) | (0,0,0) | 无 | 北墙 |
| `Wall_South` | Cube | (0, -25, 1.5) | (50, 0.5, 3) | (0,0,0) | 无 | 南墙 |
| `Wall_East` | Cube | (25, 0, 1.5) | (0.5, 50, 3) | (0,0,0) | 无 | 东墙 |
| `Wall_West` | Cube | (-25, 0, 1.5) | (0.5, 50, 3) | (0,0,0) | 无 | 西墙 |

### 3.2 游戏实体（需要挂载自定义组件）

| 实体名称 | 类型 | 位置 (x,y,z) | 缩放 (w,d,h) | 旋转 | 所需组件 (GameplayProgrammer 代码编译后) | 描述 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `PlayerCube` | Cube | (0, 0, 1) | (1, 1, 1) | (0,0,0) | `PlayerControllerComponent`, `PlayerStateComponent`, `StatsComponent`, `CombatComponent`, `BoxShapeComponent` (攻击碰撞盒) | 玩家角色 |
| `EnemyCube` | Cube | (10, 0, 1) | (1, 1, 1) | (0, -90, 0) (面向玩家) | `StatsComponent`, `CombatComponent`, `BoxShapeComponent` (攻击碰撞盒) | 单个测试敌人，面向玩家 |

**重要执行说明**：
1.  `PlayerCube` 和 `EnemyCube` **必须**在 `BuildMasterAgent` 确认所有自定义 C++ 组件成功编译并注册到 Editor 后，才能挂载这些组件。
2.  如果代码尚未编译，`EditorToolsAgent` 应先创建这些实体并赋予 `ShapeComponent`（Cube），使其在场景中可见。
3.  攻击碰撞盒 `BoxShape` 是相对于 `PlayerCube` 的本地坐标，无需在场景中单独放置。

## 4. 光照设置
- **类型**: 默认的 `Directional Light` (DirectionLight) 和 `Sky Box` (SkyDome) 即可。无需额外设置。
- **配置**: 方向光亮度为 1.0，角度为 (45, -45, 0) 以形成基础阴影。

## 5. 风险
- **碰撞体积问题**：玩家或敌人的碰撞盒可能与墙壁发生非预期的碰撞。如果出现此问题，可以扩大竞技场空间或调整碰撞盒参数。
- **攻击判定范围**：GameDirectorAgent 设定了 2m x 1m x 1m 的攻击碰撞盒，并偏移 1m。这将决定玩家是否能在第一次攻击时命中 10 米外的敌人。如果距离过远，敌人位置可能需要调整到 (5, 0, 1) 或更近。

## 6. 下一步
将此文档作为 `EditorToolsAgent` 的行动指南，用于构建 `Prototype_Level`。
