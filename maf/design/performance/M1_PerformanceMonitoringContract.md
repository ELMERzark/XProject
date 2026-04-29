# M1 Performance Monitoring Contract

## Mandatory Counters (to be injected by code agents)
- `PerformanceAgent/StaminaGetCallCount` (uint64, increment each `GetCurrentStamina()` call)
- `PerformanceAgent/StaminaSetCallCount` (uint64, increment each `SetCurrentStamina()` call)
- `PerformanceAgent/PlayerStateMachineTickTime` (float, average ms per frame)
- `Physics/ActiveColliders` (int, number of colliders in scene)
- `Physics/CollisionQueriesPerFrame` (int, total queries)

## Profiling Tools
- Use `AZ_PROFILE_FUNCTION_STALL` around the `OnTick` of `PlayerStateComponent` to capture stalls.
- Use `MetricsSystem` to register a custom metric `PlayerController::TickTime` for continuous recording.
- Editor: Run `CTRL+C` to start Metrics capture; stop after 60 seconds.

## QA Test Case Template
```
Test ID: T_PERF_001
Title: Performance baseline capture under empty movement
Setup: Create player cube, one enemy cube. No combat.
Steps: 1. Run game (CTRL+R). 2. Wait 5s for loading. 3. Move player with WASD for 60s.
Expected: CPU frame time ≤ 16ms. Stamina get/set latency ≤ 0.001ms avg.
Metrics: Record all counters above.
```