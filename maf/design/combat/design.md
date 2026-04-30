# Combat System Design

## Goal

Define the player combat system for XXProject, including stamina management, attack/block/hit/sprint mechanics, and the state machine governing transitions. This document serves as the single source of truth for numerical values and state behavior for the implementation in `Gem/Source/Combat/` and `Gem/Source/Stats/`.

## Non-Goals

- AI combat behavior (enemy state machines are separate)
- Weapon-specific attack animations or hitboxes (handled by animation system)
- Network replication (single-player only for now)
- UI display of stamina bar (handled by HUD gem)

## Stamina System

### Stamina Component (`StaminaComponent`)

- **Max Stamina**: 100.0
- **Initial Stamina**: 100.0
- **Regen Rate**: 15.0 per second (while not sprinting or blocking)
- **Regen Delay**: 1.0 second after last stamina-consuming action

### Stamina Costs

| Action   | Cost (flat) | Notes                        |
|----------|-------------|------------------------------|
| Attack   | 10.0        | Deducted on swing start      |
| Block    | 5.0 per sec | Deducted each second while blocking |
| Sprint   | 8.0 per sec | Deducted each second while sprinting |
| Hit      | 0.0         | No stamina cost on receiving hit |

### Stamina Recovery

- When not sprinting or blocking, stamina regenerates at 15.0/s after a 1.0s delay from last cost.
- If stamina reaches 0.0, the player cannot attack, block, or sprint until stamina > 10.0.

## Attack Damage & Block Mitigation

### Attack Damage

- **Base Attack Damage**: 25.0
- **Damage Multiplier**: 1.0 (no modifiers in base system)
- **Attack Range**: 2.0 meters (sphere cast from camera forward)
- **Attack Cooldown**: 0.6 seconds (prevents spam)

### Block Mitigation

- **Block Damage Reduction**: 0.7 (70% reduction)
- **Blocked Damage Formula**: `finalDamage = incomingDamage * (1.0 - blockMitigation)`
- **Block Stamina Drain**: 5.0 per second while holding block
- **Block Break**: If stamina reaches 0 while blocking, block is forcibly released and player enters hit state for 0.5s

### Hit Reaction

- **Hit Stun Duration**: 0.3 seconds (player cannot act)
- **Hit Knockback**: 1.0 meter (applied as impulse)
- **Invincibility Frames**: 0.1 seconds after hit (prevents multi-hit from same attack)

## Sprint System

### Sprint Mechanics

- **Sprint Speed Multiplier**: 1.5x base movement speed
- **Sprint Stamina Cost**: 8.0 per second
- **Sprint Activation**: Requires stamina > 10.0
- **Sprint Deactivation**: Stamina reaches 0.0 or player releases sprint input
- **Sprint Cooldown**: None (can re-sprint immediately if stamina > 10.0)

## State Machine

### States

| State   | ID  | Description                                      |
|---------|-----|--------------------------------------------------|
| Idle    | 0   | Default state, can transition to any action      |
| Attack  | 1   | Performing attack animation, deals damage on hit frame |
| Block   | 2   | Holding block, reduces incoming damage           |
| Hit     | 3   | Receiving damage, stun lock, no actions          |
| Sprint  | 4   | Moving at increased speed, consumes stamina      |

### Transitions

| From    | To      | Trigger Condition                                |
|---------|---------|--------------------------------------------------|
| Idle    | Attack  | Attack input pressed, stamina >= 10.0            |
| Idle    | Block   | Block input held, stamina > 0.0                  |
| Idle    | Sprint  | Sprint input held, stamina > 10.0                |
| Attack  | Idle    | Attack animation complete (0.6s)                 |
| Attack  | Hit     | Hit received during attack (no block)            |
| Block   | Idle    | Block input released                             |
| Block   | Hit     | Stamina reaches 0.0 while blocking (block break) |
| Block   | Hit     | Hit received (block reduces damage)              |
| Hit     | Idle    | Hit stun duration expires (0.3s)                 |
| Sprint  | Idle    | Sprint input released or stamina <= 0.0          |
| Sprint  | Hit     | Hit received while sprinting                     |
| Sprint  | Attack  | Attack input pressed (stops sprint, costs stamina) |

### State Machine Diagram (text)

```
          +--------+       attack input       +----------+
          |  Idle  | -----------------------> |  Attack  |
          +--------+                          +----------+
              |  ^                                |    |
              |  | animation end                  |    |
              |  +--------------------------------+    |
              |                                        |
              | block input                            | hit received
              v                                        v
          +--------+                              +----------+
          | Block  | --------------------------> |   Hit    |
          +--------+   stamina=0 or hit          +----------+
              |                                        |
              | block release                          | stun end
              +----------------------------------------+
              |                                        |
              | sprint input                           |
              v                                        |
          +--------+                                   |
          | Sprint | ----------------------------------+
          +--------+   sprint release or stamina=0
```

## EBus Interfaces

### `CombatBus` (defined in `Gem/Include/XXProject/CombatBus.h`)

| Event Name          | Signature                                      | Description                          |
|---------------------|------------------------------------------------|--------------------------------------|
| OnAttack            | `void OnAttack()`                              | Called when attack input is pressed  |
| OnBlockStart        | `void OnBlockStart()`                          | Called when block input is held      |
| OnBlockEnd          | `void OnBlockEnd()`                            | Called when block input is released  |
| OnHitReceived       | `void OnHitReceived(float damage)`             | Called when player receives a hit    |
| OnSprintStart       | `void OnSprintStart()`                         | Called when sprint input is held     |
| OnSprintEnd         | `void OnSprintEnd()`                           | Called when sprint input is released |
| GetState            | `int GetState()`                               | Returns current state ID             |

### `StaminaBus` (defined in `Gem/Include/XXProject/StaminaBus.h`)

| Event Name          | Signature                                      | Description                          |
|---------------------|------------------------------------------------|--------------------------------------|
| GetStamina          | `float GetStamina()`                           | Returns current stamina value        |
| GetMaxStamina       | `float GetMaxStamina()`                        | Returns max stamina value            |
| ConsumeStamina      | `void ConsumeStamina(float amount)`            | Deducts stamina, triggers regen delay |
| IsStaminaEmpty      | `bool IsStaminaEmpty()`                        | Returns true if stamina <= 0.0       |
| CanAfford           | `bool CanAfford(float amount)`                 | Returns true if stamina >= amount    |

## Open Questions

- Should block have a directional component (e.g., only block attacks from front)? Currently assumed omnidirectional.
- Should sprint have a minimum duration before stamina drain starts? Currently drains immediately.
- Should attack have different damage values for light/heavy attacks? Currently single attack type.

## References

- Implementation: `Gem/Source/Combat/CombatComponent.h`, `Gem/Source/Combat/CombatComponent.cpp`
- Implementation: `Gem/Source/Combat/LocomotionComponent.h`, `Gem/Source/Combat/LocomotionComponent.cpp`
- Implementation: `Gem/Source/Stats/StaminaComponent.h`, `Gem/Source/Stats/StaminaComponent.cpp`
- EBus: `Gem/Include/XXProject/CombatBus.h`
- EBus: `Gem/Include/XXProject/StaminaBus.h`
