# Mixing Requirements (M1 Prototype)

## O3DE Audio Integration Strategy
For M1, we will create a lightweight `AudioControllerComponent` (C++ Gem component) that:
- Has no dependency on O3DE's full Audio System (no ATL, no preload banks).
- Listens to EBus events directly and writes to console log.
- Provides an interface (through an EBus or direct function) for future integration with `AudioTriggerComponent`.

## SFX Placeholder Trigger Naming Convention
All future SFX triggers will follow the pattern:
`<actor>_<action>_<variant>`
e.g.: `player_attack_01`, `enemy_hit_01`, `ui_confirm_01`.

M1 implementation will store these names in a config list within `AudioControllerComponent` but will not play them.

## Dynamic Mix State Concept (M1 placeholder)
We define two mix states:
- `MIX_STATE_GAMEPLAY_NORMAL` (default)
- `MIX_STATE_BATTLE_ACTIVE` (entered when player is within 5m of an alive enemy cube)

In M1, these states only change the prefix printed in log lines:
- Normal: `[AUDIO: NORMAL] Player hit! HP: 70`
- Battle: `[AUDIO: BATTLE] Player hit! HP: 70`

This prepares the code path for real mixing logic (e.g., ducking ambient volume) in M2.

## Dependencies on GameDirectorAgent's Core Tenets
- **Stamina is King**: The `StaminaDepleted` event is assigned Priority 9, the highest non-victory priority, reflecting its gameplay importance.
- **High Risk Reward**: The `AttackHit` event is Priority 8, ensuring its auditory (log) presence stands out.
- **Clear Feedback**: All combat events (Hit, Miss, Stun) have clear, one-line log messages with relevant data.

## Summary of Mixing Rules for M1
1. All audio logs are printed synchronously; no queuing or filtering for M1.
2. The `CriticallyLowHP` warning is triggered only once per health threshold crossing to avoid log spam.
3. The `AudioControllerComponent` will NOT be ticked. It is event-driven only.
4. No spatial audio, no 3D positioning. All feedback is global.