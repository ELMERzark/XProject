# M1 Balance Table

## Player Stats
- HP: 100
- Stamina: 100
- AttackPower: 10 (constant)
- Defense: 0 (placeholder for future)

## Enemy Stats
- HP: 100
- AttackPower: 10 (constant)
- Defense: 0

## Action Stamina Cost
| Action | Stamina Cost | Note |
|--------|-------------|------|
| Attack (Light)| 20 | Default; no weapon differentiation in M1 |
| Dodge | 15 | |
| Run | 0 | Not implemented in M1 |
| Block | 0 | Not implemented in M1 |

## Damage Formula
`FinalDamage = AttackPower * 3`
- Player damage per hit: 10 * 3 = 30
- Enemy damage per hit: 10 * 3 = 30 (but enemy attack not implemented in M1; placeholder)
- Enemy HP threshold: Player needs 3 hits to kill enemy (100 / 30 ≈ 3.33 → 3 hits for <0 HP)
- Player HP threshold: Enemy needs 10 hits to kill player (with attack power 10 → 10 damage per hit → 100 / 10 = 10 hits) — **enemy attack not active in M1**

## Stamina Regen Curve
- Type: Linear
- Rate: 15 points per second
- Pause after action: 0.5 seconds (regen starts 0.5s after action ends)
- Reset condition: If player performs any new action during regen, the 0.5s pause timer restarts
- Max: 100 (capped)

## Decision Window (Player)
- Full stamina allows 5 continuous attacks (100/20=5)
- Full stamina allows 6 continuous dodges (100/15≈6.66 → 6 dodges)
- One attack + one dodge consumes 35 stamina, leaving 65 → requires ~4.3s to fully regen
- If player attacks twice (40 stamina) and then wants to dodge (15 stamina), they need 55 stamina → must wait ~3.67s after pause

## Reserved Scaling Slots (for future modules)
| Slot Name | Default Value | Module Introduced | Description |
|-----------|--------------|-------------------|-------------|
| `weapon_damage_multiplier`| 1.0 | M2 (Weapons) | Multiplies base AttackPower |
| `skill_stamina_cost_modifier`| 0.0 | M2 (Skills) | Percentage reduction of stamina cost |
| `enemy_attack_multiplier`| 1.0 | M3 (Enemy AI) | Multiplies enemy base AttackPower |
| `defense_reduction_percent`| 0.0 | M2 (Weapons/Items) | Damage reduction percentage |
| `stamina_regen_rate_modifier`| 1.0 | M2 (Skills/Items) | Scales regen rate |

## Validation Checkpoints (for QAAgent)
| ID | Test Scenario | Expected Result |
|----|---------------|----------------|
| B01| Full stamina, attack 5 times | After 5th attack, stamina == 0 |
| B02| After B01, attempt 6th attack | Attack rejected; console log "Not enough stamina" |
| B03| After B01, wait 5s (stamina regen) | After 5s, stamina == 75 (15/s * 5s = 75) |
| B04| Player attack hits enemy 3 times | Enemy HP <= 0 after 3rd hit |
| B05| Full stamina, dodge 6 times | After 6th dodge, stamina == 10 |
| B06| After B05, attempt 7th dodge | Dodge rejected; console log "Not enough stamina" |

## Compatibility Notes
- All values in this table must match the `XXProjectCombatConfig` struct in TechnicalDirectorAgent's EBus definition.
- The reserved slots (`weapon_damage_multiplier`, etc.) should be initialized to their default values even if not used, to avoid null references in future module integrations.
- Any adjustment to regen rate or stamina costs will directly impact the "decision window" table above; recalculate before committing changes.