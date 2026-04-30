# M2 Enemy AI Behavior Design

## 1. Goal
Define the enemy AI finite state machine (FSM), transition conditions, and numeric parameters so that implementers can build a deterministic, tunable AI system. The design references the existing public API headers (`EnemyBus.h`, `AIPerceptionBus.h`, `CombatBus.h`, `StaminaBus.h`) and does not introduce new EBus methods.

## 2. Input / Output (EBus Contracts)

### Inputs (events the AI listens to)
| Source | Event | Signature | Purpose |
|--------|-------|-----------|---------|
| `AIPerceptionNotificationBus` | `OnPlayerSpotted` | `(AZ::EntityId playerId)` | Transition to Alert/Combat |
| `AIPerceptionNotificationBus` | `OnPlayerLost` | `(AZ::EntityId playerId)` | Transition back to Search/Patrol |
| `AIPerceptionNotificationBus` | `OnTargetDetected` | `(AZ::EntityId targetId)` | General target detection |
| `AIPerceptionNotificationBus` | `OnTargetLost` | `(AZ::EntityId targetId)` | General target loss |
| `CombatNotificationBus` | `OnHitReceived` | `(float damage)` | React to being hit (damage taken) |
| `CombatNotificationBus` | `OnDeath` | `()` | Transition to Dead state |
| `StaminaNotificationBus` | `OnStaminaDepleted` | `()` | Force block end, affect attack decisions |
| `StaminaNotificationBus` | `OnStaminaRestored` | `()` | Allow block/attack again |

### Outputs (actions the AI triggers)
| Target | Event | Signature | Purpose |
|--------|-------|-----------|---------|
| `EnemyNotificationBus` | `OnAlerted` | `()` | Notify listeners (e.g., audio, VFX) |
| `EnemyNotificationBus` | `OnDealerted` | `()` | Notify listeners |
| `EnemyNotificationBus` | `OnDeath` | `()` | Notify listeners |
| `EnemyNotificationBus` | `OnPlayerSpotted` | `(AZ::EntityId playerId)` | Notify listeners |
| `EnemyNotificationBus` | `OnPlayerLost` | `(AZ::EntityId playerId)` | Notify listeners |
| `EnemyNotificationBus` | `OnPatrolPathCompleted` | `()` | Notify listeners |
| `CombatRequestBus` | `PerformAttack` | `()` | Execute attack |
| `CombatRequestBus` | `ToggleBlock` | `()` | Toggle blocking |
| `StaminaRequestBus` | `SpendStamina` | `(float amount)` | Spend stamina for attacks/blocks |

## 3. State Machine

### States
```mermaid
stateDiagram-v2
    [*] --> Idle
    Idle --> Patrol : OnPatrolPathSet
    Patrol --> Alert : OnPlayerSpotted
    Patrol --> Search : OnTargetDetected (non-player)
    Alert --> Combat : OnTargetInAttackRange
    Alert --> Search : OnPlayerLost
    Search --> Patrol : OnTargetLost + timer expired
    Search --> Alert : OnPlayerSpotted
    Combat --> Search : OnPlayerLost + timer expired
    Combat --> Dead : OnDeath
    Dead --> [*]
```

### State Descriptions

#### Idle
- **Entry**: Enemy spawned, no patrol path set.
- **Behavior**: Stand still, look around.
- **Exit**: When `SetPatrolPath` is called via `EnemyRequestBus`.

#### Patrol
- **Entry**: Patrol path assigned.
- **Behavior**: Move along patrol waypoints at `PatrolSpeed`. Pause at each waypoint for `PatrolWaitTime` seconds.
- **Exit**: 
  - `OnPlayerSpotted` → Alert
  - `OnTargetDetected` (non-player) → Search
- **Numeric Rules**:
  - `PatrolSpeed`: 2.0 m/s (range 1.0–4.0)
  - `PatrolWaitTime`: 2.0 s (range 0.5–5.0)

#### Alert
- **Entry**: Player spotted.
- **Behavior**: Face player, play alert animation, start `AlertDuration` timer. If player enters `AttackRange`, transition to Combat.
- **Exit**:
  - `OnPlayerLost` → Search (if timer expired)
  - Player in `AttackRange` → Combat
- **Numeric Rules**:
  - `AlertDuration`: 3.0 s (range 1.0–5.0)
  - `AttackRange`: 2.5 m (range 1.5–4.0)

#### Search
- **Entry**: Target lost.
- **Behavior**: Move to last known target position, look around for `SearchDuration` seconds. If target not reacquired, return to Patrol.
- **Exit**:
  - `OnPlayerSpotted` → Alert
  - `OnTargetLost` + `SearchDuration` expired → Patrol
- **Numeric Rules**:
  - `SearchDuration`: 5.0 s (range 3.0–10.0)
  - `SearchSpeed`: 1.5 m/s (range 1.0–3.0)

#### Combat
- **Entry**: Player in attack range and alert.
- **Behavior**: 
  - If stamina > `AttackStaminaCost`, perform attack via `CombatRequestBus::PerformAttack`.
  - If stamina < `BlockStaminaThreshold`, toggle block via `CombatRequestBus::ToggleBlock`.
  - If `OnHitReceived` is triggered, consider retreating (move backward at `RetreatSpeed` for `RetreatDuration`).
- **Exit**:
  - `OnPlayerLost` → Search (after `CombatSearchDelay`)
  - `OnDeath` → Dead
- **Numeric Rules**:
  - `AttackCooldown`: 1.5 s (range 0.8–3.0)
  - `AttackStaminaCost`: 20.0 (range 10–40)
  - `BlockStaminaThreshold`: 30.0 (range 20–50)
  - `RetreatSpeed`: 1.0 m/s (range 0.5–2.0)
  - `RetreatDuration`: 1.0 s (range 0.5–2.0)
  - `CombatSearchDelay`: 3.0 s (range 1.0–5.0)

#### Dead
- **Entry**: `OnDeath` received.
- **Behavior**: Play death animation, disable collision, remove after `DeathCleanupDelay`.
- **Exit**: None (terminal state).
- **Numeric Rules**:
  - `DeathCleanupDelay`: 5.0 s (range 3.0–10.0)

## 4. Numeric Tables

### Perception Parameters
| Parameter | Default | Min | Max | Unit |
|-----------|---------|-----|-----|------|
| `DetectionRange` | 15.0 | 5.0 | 30.0 | meters |
| `FieldOfView` | 90.0 | 45.0 | 180.0 | degrees |
| `HearingRange` | 10.0 | 5.0 | 20.0 | meters |
| `DetectionHeightTolerance` | 2.0 | 0.5 | 5.0 | meters |

### Movement Parameters
| Parameter | Default | Min | Max | Unit |
|-----------|---------|-----|-----|------|
| `PatrolSpeed` | 2.0 | 1.0 | 4.0 | m/s |
| `ChaseSpeed` | 4.0 | 2.0 | 6.0 | m/s |
| `SearchSpeed` | 1.5 | 1.0 | 3.0 | m/s |
| `RetreatSpeed` | 1.0 | 0.5 | 2.0 | m/s |
| `RotationSpeed` | 180.0 | 90.0 | 360.0 | degrees/s |

### Combat Parameters
| Parameter | Default | Min | Max | Unit |
|-----------|---------|-----|-----|------|
| `AttackRange` | 2.5 | 1.5 | 4.0 | meters |
| `AttackCooldown` | 1.5 | 0.8 | 3.0 | seconds |
| `AttackStaminaCost` | 20.0 | 10.0 | 40.0 | stamina |
| `BlockStaminaThreshold` | 30.0 | 20.0 | 50.0 | stamina |
| `RetreatDuration` | 1.0 | 0.5 | 2.0 | seconds |
| `CombatSearchDelay` | 3.0 | 1.0 | 5.0 | seconds |

### Timing Parameters
| Parameter | Default | Min | Max | Unit |
|-----------|---------|-----|-----|------|
| `PatrolWaitTime` | 2.0 | 0.5 | 5.0 | seconds |
| `AlertDuration` | 3.0 | 1.0 | 5.0 | seconds |
| `SearchDuration` | 5.0 | 3.0 | 10.0 | seconds |
| `DeathCleanupDelay` | 5.0 | 3.0 | 10.0 | seconds |

## 5. Transition Conditions (Detailed)

### Idle → Patrol
- Condition: `EnemyRequestBus::SetPatrolPath` called with non-empty path.
- Action: Start moving to first waypoint.

### Patrol → Alert
- Condition: `AIPerceptionNotificationBus::OnPlayerSpotted` received.
- Action: Stop patrol, face player, start alert timer.

### Patrol → Search
- Condition: `AIPerceptionNotificationBus::OnTargetDetected` received with non-player target.
- Action: Move toward detected target.

### Alert → Combat
- Condition: Distance to player <= `AttackRange`.
- Action: Enter combat behavior loop.

### Alert → Search
- Condition: `AIPerceptionNotificationBus::OnPlayerLost` received AND `AlertDuration` timer expired.
- Action: Move to last known player position.

### Search → Patrol
- Condition: `AIPerceptionNotificationBus::OnTargetLost` received AND `SearchDuration` timer expired.
- Action: Resume patrol from nearest waypoint.

### Search → Alert
- Condition: `AIPerceptionNotificationBus::OnPlayerSpotted` received.
- Action: Transition to Alert state.

### Combat → Search
- Condition: `AIPerceptionNotificationBus::OnPlayerLost` received AND `CombatSearchDelay` timer expired.
- Action: Move to last known player position.

### Combat → Dead
- Condition: `CombatNotificationBus::OnDeath` received.
- Action: Play death animation, disable AI.

## 6. Acceptance Criteria

1. **State transitions**: All transitions in the state diagram are implemented and trigger correctly based on EBus events and timers.
2. **Numeric tuning**: All parameters in the numeric tables are exposed as configurable values (via `EnemyRequestBus` setters or component properties).
3. **Perception**: Enemy correctly detects player within `DetectionRange` and `FieldOfView`.
4. **Combat**: Enemy attacks when in range and has stamina; blocks when stamina is low; retreats when hit.
5. **Death**: Enemy transitions to Dead state and is cleaned up after `DeathCleanupDelay`.
6. **Patrol**: Enemy follows patrol path and pauses at waypoints.
7. **Search**: Enemy searches last known position before returning to patrol.

## 7. Open Questions

- TODO: Should the enemy have a "friendly fire" check to avoid attacking other enemies? (Currently assumed no friendly fire.)
- TODO: Should the enemy have a "cover" state for ranged combat? (Not in scope for M2.)
- TODO: How should multiple players be handled? (Currently assumes single player; `OnPlayerSpotted` provides player ID.)
- TODO: Should the enemy have a "stunned" state after being hit? (Not in scope for M2; can be added later.)
