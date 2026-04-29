# M1 QA Test Cases (Automation Test Plan)

## Source of Truth
All criteria below are derived from `GameDirectorAgent`'s `core_loop_design_doc.md` and `combat_params_design.md`.

## 1. M1.0: Project Skeleton

### Test 1.1: Editor Loads Without Crashes
- **Precondition**: Editor built with XXProject Gem enabled.
- **Steps**: Launch Editor.
- **Expected Result**: Editor window appears, no crash, no error dialog. (Manual observation; script can wrap around this with process exit code check).

### Test 1.2: Core Components Registered
- **Precondition**: Editor running.
- **Steps**: Create a new entity. Add components: `PlayerControllerComponent`, `StatsComponent`, `CombatComponent`.
- **Expected Result**: All three components appear in the component list and can be added without errors.

## 2. M1.1: Core Loop (Movement & View)

### Test 2.1: WASD Movement (Continuous)
- **Precondition**: Game mode running with player cube entity selected.
- **Steps**: Hold 'W' for 2 seconds, release. Record final position. Then hold 'S' for 2 seconds, record final position.
- **Expected**: Position changes by a consistent amount per frame. No acceleration/deceleration. (Check via `GetWorldTM`).

### Test 2.2: Mouse Yaw/Pitch
- **Precondition**: Game mode running.
- **Steps**: Move mouse horizontally 500 pixels. Check player entity yaw angle changed accordingly.
- **Expected**: Yaw angle changes. Pitch also changes (camera tilt). No roll introduced.

## 3. M1.2: Combat & Stats

### Test 3.1: Attack Hits Enemy (Consumes Stamina, Reduces HP)
- **Precondition**: Game mode, player and enemy cubes spawned close (within attack range). Both have initial HP=100. Player Stamina=100.
- **Steps**: Press Left Mouse Button (attack).
- **Expected**: 
    - **Precise**: Enemy HP decreases by exactly 30.
    - **Verification via EBus**: Listen for `OnEnemyDamaged` event with damage value 30.
    - Player Stamina decreases by exactly 20.

### Test 3.2: No Stamina Block Attack
- **Precondition**: Player Stamina < 20 (e.g., set to 10 via developer overlay or start game with depleted stamina). In game mode.
- **Steps**: Press Left Mouse Button (attack).
- **Expected**: Entity does NOT perform attack animation/state. Console log prints "Stamina too low for attack". Player HP and enemy HP remain unchanged. (We check via no `OnAttackPerformed` event).

### Test 3.3: Stamina Regeneration
- **Precondition**: Player Stamina = 0. In game mode. No actions performed.
- **Steps**: Wait 2 seconds.
- **Expected**: Player Stamina increases to approximately 30 (2 seconds * 15/s). (Tolerance: +-5). Regeneration stops if an action is performed.

### Test 3.4: Dodge Consumes Stamina
- **Precondition**: Player Stamina = 100. In game mode.
- **Steps**: Press Space (Dodge).
- **Expected**: Player Stamina = 85.

### Test 3.5: No Stamina Block Dodge
- **Precondition**: Player Stamina < 15. In game mode.
- **Steps**: Press Space (Dodge).
- **Expected**: Entity does NOT dodge. Console log prints "Stamina too low for dodge".

### Test 3.6: Enemy Defeat Flow
- **Precondition**: Enemy HP = 30. Player Stamina > 20. In game mode.
- **Steps**: Press Left Mouse Button (attack) to deal final blow.
- **Expected**: Enemy HP reaches 0. Enemy entity sinks (Y decreases), turns gray, deactivates after ~2s. Enemy is immune to further damage (a subsequent attack should not log a hit event).

## 4. Verification Strategy Notes
- **Automated**: Tests 2.1, 3.1, 3.2, 3.3, 3.4, 3.5, 3.6 are candidates for automated `editor_test` scripts.
- **Manual**: Tests 1.1, 1.2 are easier to do manually initially but can be scripted with `azlmbr` entity creation checks.
- **Framework**: Use `editor_test` suite: `pytest --editor-test --suite M1`. Each test is a function with `editor_test` decorator.
- **Asserts**: Mainly assertion via EBus events (listeners) and direct property reads from components.

