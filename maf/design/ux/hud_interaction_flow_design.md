# HUD Interaction Flow Design (M1)

## 1. Console Output as Placeholder UI

Since M1 explicitly excludes actual UI elements (no HP/Stamina bars), feedback will be delivered via:
- **`AZ::Debug::LogWindow` / `AZ_Printf`** messages.
- **Entity visual reaction** (cube color flash).

### Console Output Format Specification

| Event | Trigger | Output Format | Color | Priority |
| :--- | :--- | :--- | :--- | :--- |
| **Stamina Depleted** | Player presses Action but Stamina < Cost. | `[HUD] Stamina exhausted!` | Yellow | High |
| **Attack Hit** | Player cube hit-box overlaps enemy cube. | `[HUD] Hit! Enemy HP: [current_HP]/[max_HP]` | Green | High |
| **Player Hit** | Player cube is hit by enemy action. | `[HUD] Hit taken! Player HP: [current_HP]/[max_HP]` | Red | High |
| **Player Death** | Player HP <= 0. | `[HUD] You Died` | Red (flashing) | Critical |
| **Stamina Regen Start** | Stamina starts regenerating. | `[HUD] Stamina regenerating` | Cyan | Low |
| **Stamina Regen Stop** | Stamina regen stops due to action. | `[HUD] Stamina regen stopped` | Magenta | Low |

### Entity Visual Feedback

| Entity | Event | Visual Reaction | Duration |
| :--- | :--- | :--- | :--- |
| **Enemy Cube** | `OnHitReceived` | Material color flashes red (RGB: 1.0, 0.0, 0.0) | 0.2 seconds |
| **Player Cube** | `OnHitTaken` | Material color flashes white (RGB: 1.0, 1.0, 1.0) | 0.1 seconds |

## 2. Interaction Flow Diagram (Textual)

```
[Input] Player presses Left Click (Attack)
    |
    v
[PlayerStateComponent] State = Attack
    |
    v
[CombatComponent] Check Stamina >= Cost (20)
    |    (If NO): Broadcast OnStaminaDepleted() -> Console prints [HUD] Stamina exhausted!
    |    (If YES): Deduct Stamina (20) -> Broadcast OnAttackPerformed()
    |       |
    |       v
    |    [PlayerCubeHitbox] Check overlap with Enemy trigger box
    |       |    (If YES): Broadcast OnHitCaused(30)
    |       |       |
    |       |       v
    |       |    [EnemyStatsComponent] Deduct HP -> Broadcast OnHPChanged(newEnemyHP)
    |       |       |
    |       |       v
    |       |    [HUDListener] Console prints [HUD] Hit! Enemy HP: ...
    |       |    [EnemyCube] Flash red for 0.2s
    |       |
    |       v
    |    [StatsComponent] Broadcast OnStaminaChanged(newStamina)
    |       |
    |       v
    |    [HUDListener] No direct print for stamina change (only for depletion)
    |
    v
[Action Complete]
```