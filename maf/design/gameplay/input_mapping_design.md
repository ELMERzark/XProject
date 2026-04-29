# Input Mapping Design (M1)

## Mapping Table
| Input Source | Action | Mapped Behavior | Note |
| :--- | :--- | :--- | :--- |
| WASD | Continuous | Move (RequestMove) | Creates movement vector relative to camera. |
| Mouse X | Continuous | Camera Yaw | Rotates player and camera horizontally. |
| Mouse Y | Continuous | Camera Pitch | Only tilts camera, no head rotation. |
| Left Click | Press | Attack (RequestAttack) | Immediate mode, not hold. |
| Space | Press | Dodge (RequestDodge) | Immediate mode, not hold. |

## Input Mode
- All actions use `Press` (immediate) input mode.
- No hold, charge, or release mechanics in M1.

## Implementation Guidance
- PlayerControllerComponent subscribes to O3DE InputChannel events.
- On each input trigger, it calls the corresponding EBus event on PlayerStateComponent.
- For movement, it calculates a camera-relative vector and passes it to RequestMove.
