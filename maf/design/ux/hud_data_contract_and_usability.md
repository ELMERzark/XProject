# HUD Data Contract and Usability Criteria (M1)

## 1. Ebus Events for Future UI (M3)

To ensure a smooth transition from console feedback to a real HUD, the following Ebus events **must** be implemented by the backend components. The UI module (M3) will simply listen to these same events.

### Required Ebus Events (from StatsComponent / CombatComponent)

| Event Name | Parameters | Description | Consumer (M3) |
| :--- | :--- | :--- | :--- |
| `OnHPChanged` | `float currentHP, float maxHP` | Broadcast whenever player HP changes. | Update HP bar. |
| `OnStaminaChanged` | `float currentStamina, float maxStamina` | Broadcast whenever player Stamina changes. | Update Stamina bar. |
| `OnMaxHPChanged` | `float newMaxHP` | Broadcast when max HP changes. | Update HP bar max value. |
| `OnMaxStaminaChanged` | `float newMaxStamina` | Broadcast when max Stamina changes. | Update Stamina bar max value. |
| `OnStaminaDepleted` | `None` | Broadcast when player tries an action with insufficient stamina. | Trigger stamina depletion warning. |
| `OnPlayerDeath` | `None` | Broadcast when player HP <= 0. | Show Death Screen. |
| `OnHitCaused` | `float damage` | Broadcast when player successfully hits an enemy. | Show damage number. |
| `OnHitTaken` | `float damage` | Broadcast when player takes damage. | Show damage number, screen shake. |
| `OnStaminaRegenStart` | `float regenRate` | Broadcast when stamina starts auto-recovering. | Show regen animation (e.g., glow). |
| `OnStaminaRegenStop` | `None` | Broadcast when stamina regen is interrupted (by action). | Stop regen animation. |

### Data Contract Notes

- All Ebus events must be dispatched on the **main thread** (e.g., via `EBusEventQueue` or direct call) to ensure feedback is immediate.
- Parameters must be **value types** (float, int, string) to avoid object lifetime issues.

## 2. Usability Criteria (M1 & M3)

### Latency
- **Requirement:** Feedback must appear within 1 frame (approx. 16.67ms @ 60fps) of the triggering event.
- **Violation:** Any noticeable delay between action and feedback will be flagged as a P0 (blocking) bug.

### Feedback Clarity
- **Requirement:** All console messages must be prefixed with `[HUD]` for easy filtering in the console window.
- **Requirement:** Color coding (see `hud_interaction_flow_design.md`) must be consistent and immediately convey the event's significance (green = good, red = bad, yellow = warning).

### State Visibility
- **Requirement:** The player must be able to perceive when stamina is regenerating vs. static. The `[HUD] Stamina regenerating` / `[HUD] Stamina regen stopped` console messages fulfill this in M1. In M3, this should be a visual indicator around the stamina bar.

### Non-blocking
- **Requirement:** No HUD feedback should block or delay any player action. All feedback is purely informational and runs as a side-effect.