# M1 Static Enemy Design

## Overview
- **Component**: `M1StaticEnemyComponent` (temporary, will be replaced by `AIEnemyControllerComponent` in M3).
- **Responsibility**: Handles hit reaction, death animation (sink + gray out), and basic turn-to-face-player logic.
- **Dependencies**:
    - `StatsRequestBus` (reads HP)
    - `TransformBus` (positions, rotations)
    - `MaterialComponentBus` / `MeshComponentBus` (color change on hit & death)
    - `PlayerEntityRequestBus` (assumed, provides player entity ID for facing logic)

## Death Flow
1. HP reaches 0.
2. Component enters `Death` state.
3. Over 1 second, entity sinks downward (Y axis) at 0.5 units/s via `TransformComponentBus::MoveEntity()` in Tick().
4. Material changes to gray over the same duration.
5. After 2 seconds, entity deactivated via `EntityBus::DeactivateEntity()`.

## Hit Reaction
- On `OnDamageReceived(float)` event (from CombatComponent):
    1. Flash the material red for 0.2 seconds.
    2. Short stun (movement stop) for 0.1 seconds.

## Facing Behavior
- Every 1 second, query player entity position. If found, set entity's forward direction to face player. Keep level horizontal (no pitch/roll).

## EBus Contracts
- **Subscribes to**:
    - `DamageReceivedBus::Handler<OnDamageReceived(float)>` (requires definition from TechnicalDirector)
    - `StatsNotificationBus::Handler<OnHPChanged(float)>` (alternative, fallback)
- **Publishes**:
    - `EnemyStateBus::OnDeath()` (for potential future UI / scoring)

## Safety Fallback
If `DamageReceivedBus` is not defined, the component will poll `StatsRequestBus::GetHP()` every frame and compare to last frame value to detect damage. This is less efficient but ensures functionality.