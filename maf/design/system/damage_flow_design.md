# Damage Flow Design (M1)

## Hit Detection Flow
1. CombatComponent's hitbox collides with enemy via PhysicsComponent's `OnCollisionBegin`.
2. CombatComponent gets the attacking StatsComponent (via EBus) and calls `GetAttackPower()` = 10.
3. CombatComponent gets the defender's StatsComponent via `AZ::Interface`, calls `ModifyHP(-30.0f)`.
4. On the defender, `ModifyHP` updates `m_currentHP`, clamps to 0, fires `OnHPChanged`.
5. If HP <= 0, fires `OnActorDeath`.
6. Defender's `SetStunned(0.2f)` is called to enter stun state.

## Stamina Consumption Flow
1. Player state machine requests stamina consumption via `TryConsumeStamina` before entering Attack/Dodge state.
2. If `TryConsumeStamina` returns false, state machine must NOT enter the action state; instead it should enter an "idle" or "stamina-depleted" state.
3. Visual feedback: Console log message "Not enough stamina!" (placeholder for future UI).

## Player Death Flow
1. When player `OnActorDeath` fires, the player controller should disable input, and the player cube should sink and turn dark red over 2s (simulating death).
2. After 2s, the level could restart or show a "Game Over" placeholder (future UI).

## Interaction with CombatDesignerAgent's Design
- CombatDesignerAgent defines the hitbox (position, size, activation frames).
- My design defines what happens when that hitbox actually hits another entity.
- The two designs join at the point where CombatComponent calls `ModifyHP`.