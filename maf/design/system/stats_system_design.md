# Stats System Design (M1)

## EBus Interfaces

### XXProjectStatsRequestBus
- `float GetCurrentHP() const`
- `float GetMaxHP() const`
- `float GetCurrentStamina() const`
- `float GetMaxStamina() const`
- `float GetAttackPower() const`
- `bool TryConsumeStamina(float amount)` — Deducts stamina if available; returns true/false.
- `void ModifyHP(float delta)` — Adds/subtracts HP; triggers events.
- `void SetStunned(float duration)` — Sets a stun flag used by player state machine.
- `bool IsStunned() const` — Returns true if currently stunned.

### XXProjectStatsNotificationBus
- `void OnHPChanged(float newHP, float delta)`
- `void OnStaminaChanged(float newStamina, float delta)`
- `void OnActorDeath()`
- `void OnStaminaDepleted()`  // Event for when TryConsumeStamina returns false

## Component Data (StatsComponent)

**Runtime Data (non-serialized):**
```
m_currentHP : float
m_currentStamina : float
m_isStunned : bool
m_stunnedTimer : float
```

**Config Data (serialized, editable in Editor):**
```
m_maxHP : float = 100.0
m_maxStamina : float = 100.0
m_attackPower : float = 10.0
m_staminaRegenRate : float = 15.0
m_staminaRegenPause : float = 0.5
m_hitStunDuration : float = 0.2
```

## StaminaRegenerationSystemComponent
- Global AZ::Component; one instance per level (or game mode).
- On `OnStaminaChanged` event, reset a 0.5s pause timer.
- On `OnTick`, if pause timer is 0 and current stamina < max, add `m_staminaRegenRate * deltaTime` to stamina, clamp to max.
- Do not regen if `m_isStunned` is true.

## Data Flow Example: Player Attack
1. Player presses left click -> StateMachine enters Attack state.
2. StateMachine calls `StatsComponent::TryConsumeStamina(20.0f)`.
3. If false -> state enters "stamina depleted" -> OnStaminaDepleted fired.
4. If true -> stamina deducted, OnStaminaChanged fired, attack animation (simulated by moving attack hitbox) begins.
5. On collision with enemy -> call `enemyStats->ModifyHP(-30.0f)`.
6. `ModifyHP` clamps HP, fires OnHPChanged, and if HP <=0 fires OnActorDeath.