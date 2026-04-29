# M1 Character Art Visual Spec & Animation Proxy

## Principle
All characters are engine default Cubes. Visual differentiation and dynamic feedback are achieved through Transform (position, rotation, scale) and Material (color, opacity) manipulation at runtime.

## Character Templates

| Role | Entity Name | Default Size | Default Color (Hex) | Default Material |
| :--- | :--- | :--- | :--- | :--- |
| Player | `PlayerCube` | 1.0 x 1.0 x 1.0 | `#4A90E2` (Bright Blue) | Default Lambert |
| Enemy | `EnemyCube` | 1.0 x 1.0 x 1.0 | `#D32F2F` (Deep Red) | Default Lambert |
| Attack Hitbox | `AttackHitBox` | 2.0 x 1.0 x 1.0 | `#00FF00` (Green, Alpha=0.3) | Default Lambert (Transparent) |

**AttackHitBox Position:** Offset of `(1.0, 0, 0)` relative to `PlayerCube`'s center. It MUST be a child entity of `PlayerCube` so its orientation follows the player.

## State-to-Visual-Feedback Mapping

| State | Player Visual | Enemy Visual | Trigger Event | Duration |
| :--- | :--- | :--- | :--- | :--- |
| **Idle** | None | None | - | - |
| **Move** | None | None | - | - |
| **Attack** | Rotate -15deg around Z-axis (Yaw) then snap back | None | `OnRequestVisualFeedback(Attack)` | 0.3s |
| **Dodge** | Scale to 0.5, translate along input direction, then recover | None | `OnRequestVisualFeedback(Dodge)` | 0.2s |
| **Hit** | Flash Red (#FF0000), translate back 0.3m along attack direction | Flash Red (#FF0000) | `OnHPDamaged(EntityId)` | 0.2s |
| **Death** | Fade to Transparent (Alpha=0.3), then reset | Sink -0.5m in Y, fade to Gray (#666666), then deactivate | `OnDeath(EntityId)` | 2.0s |

## Animation Proxy Scheme (M1 only, no FBX)
All visual feedback listed above MUST be implemented by a C++ component (`CharacterVisualFeedbackComponent`) that directly manipulates:
- `TransformComponent`: for rotation, scale, and position offsets.
- `MaterialComponent` (or direct material overrides): for color and transparency changes.

No animation graph, blend tree, or motion matching is used.

## Future Extensibility Boundary
All code that manipulates Transform/Material for visual feedback purposes MUST be isolated within a single component named `CharacterVisualFeedbackComponent`. In M2, this component will be extended to call a `CharacterAnimationComponent` that manages skeletal animations. The M1 API (listening to `OnHPDamaged`, `OnDeath`, `OnRequestVisualFeedback`) should remain stable.

## Naming Conventions
- Player Entity: `PlayerCube`
- Enemy Entity: `EnemyCube`
- Visual Feedback Component: `CharacterVisualFeedbackComponent`
- Attack Hitbox Entity: `AttackHitBox` (child of `PlayerCube`)
- EBus Event for requesting visual feedback (introduced by GameplayProgrammerAgent): `OnRequestVisualFeedback` with parameter `VisualFeedbackType` (Attack, Dodge).