# Player State Machine Design (M1)

## States
- **Idle**: Stationary, full stamina regen.
- **Move**: WASD-driven, continuous movement. Can be interrupted by Attack or Dodge.
- **Attack**: 0.4s animation lock. Consumes 20 Stamina. Hitbox active. Cannot be interrupted by Dodge, but CAN be interrupted by being Hit.
- **Dodge**: 0.2s quick step. Consumes 15 Stamina. Cannot be interrupted.
- **Hit**: 0.2s stun forced by incoming damage. Highest priority interrupt.
- **Death**: Triggered when HP <= 0. 2s sink-fade effect, then game over.

## State Transition Rules
- **Idle -> Move** (WASD Pressed)
- **Idle -> Attack** (Left Click && Stamina >= 20)
- **Idle -> Dodge** (Space && Stamina >= 15)
- **Move -> Idle** (No WASD)
- **Move -> Attack** (Left Click && Stamina >= 20)
- **Move -> Dodge** (Space && Stamina >= 15)
- **Attack -> Idle** (Attack timer expired)
- **Attack -> Hit** (Received damage while in Attack state)
- **Dodge -> Idle** (Dodge timer expired)
- **Dodge -> Hit** (Received damage just after dodge ends; not true i-frames in M1)
- **Hit -> Idle** (Hit timer expired)
- **Hit -> Death** (HP <= 0 after hit)
- **Death -> (End)**

## Blocking Conditions (Stamina Check)
- Cannot enter Attack if Stamina < 20.
- Cannot enter Dodge if Stamina < 15.
- If blocked, state machine stays in current state (Idle or Move).

## Priority Hierarchy (Interrupts)
1. Hit (highest)
2. Attack / Dodge
3. Move
4. Idle (lowest)

## Required EBus Events (Input for Tech Director)
- `OnStateEnter(PlayerState newState)`
- `OnStateExit(PlayerState oldState)`
- `RequestAttack()`
- `RequestDodge()`
- `RequestMove(Vector2 direction)`
- `OnHitReceived(float damage)`

## Input Mapping (for PlayerControllerComponent)
| Device | Action | Behavior |
| :--- | :--- | :--- |
| WASD | Continuous Press | Move (triggers RequestMove) |
| Mouse X | Move | Camera Yaw (head look) |
| Mouse Y | Move | Camera Pitch |
| Left Click | Press | Attack (triggers RequestAttack) |
| Space | Press | Dodge (triggers RequestDodge) |

## Validation Notes
- The Attack state cannot be cancelled by Dodge. This is intentional for Soulslika risk/reward.
- The Stamina check happens at the moment of input; if stamina regens mid-press, it does NOT retroactively allow the action.
- Hit state must interrupt Attack/Dodge immediately upon receiving damage event.
