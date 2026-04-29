# Audio Event Table (M1 Prototype)

## Overview
M1 uses console log lines for audio feedback. Real SFX will replace them in M2.
All events are triggered by specific EBus notifications.

## EBus Event Dependencies (required by AudioControllerComponent)
- `OnDamageDealt`: `(EntityId attacker, EntityId target, float damage)`
- `OnDamageTaken`: `(EntityId target, EntityId attacker, float damage)`
- `OnStaminaDepleted`: `(EntityId actor)`
- `OnEnemyDefeated`: `(EntityId enemy)`
- `OnPlayerStateChanged`: `(PlayerState oldState, PlayerState newState)`  <- used to detect cycle of attack/dodge/idle

## Event to Log Mapping Table

| Event Name | Trigger Condition | Console Log Output | Priority Out of 10 | Future Replacement Trigger Name |
| :--- | :--- | :--- | :--- | :--- |
| `PlayerAttack` | PlayerState enters "Attack" state | `[AUDIO] Player initiated attack (Stamina: {stamina})` | 7 | `player_attack_01` |
| `PlayerDodge` | PlayerState enters "Dodge" state | `[AUDIO] Player dodged (Stamina: {stamina})` | 8 | `player_dodge_01` |
| `PlayerHit` | `OnDamageTaken` on Player | `[AUDIO] Player hit! HP: {hp}. Damage: {damage}` | 9 | `player_hit_01` |
| `AttackHit` | `OnDamageDealt` from Player | `[AUDIO] Attack hit enemy! Damage: {damage}` | 8 | `hit_confirm_01` |
| `StaminaDepleted` | `OnStaminaDepleted` fired | `[AUDIO] Player stamina depleted! Action cancelled.` | 9 | `stamina_depleted_01` |
| `EnemyDefeated` | `OnEnemyDefeated` fired | `[AUDIO] Enemy defeated!` | 10 | `enemy_defeat_01` |
| `WalkStep` | PlayerState is "Moving" | `[AUDIO] Footstep` (printed every 0.5s while moving) | 3 | `player_walk_step_01` |
| `CriticallyLowHP` | Player HP < 30 (triggered on any damage event) | `[AUDIO] Warning: Low health!` (once per new low-HP threshold) | 7 | `player_low_hp_warning` |

## Notes
- The `AudioControllerComponent` will subscribe to all listed EBus events.
- On receiving each event, it extracts necessary data from the event payload and writes the log line.
- Priority 1-3 = background / ambient; 4-6 = minor feedback; 7-10 = critical / combat feedback.
- For `WalkStep`, the component will use a simple world time timer to avoid spamming logs. The timer resets when the player stops moving.