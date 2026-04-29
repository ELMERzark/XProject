# M1 Performance Budget Table

**Target Platform:** Medium PC (GTX 1060, i5-8400, 16GB RAM, SSD)

| Resource | Budget | Unit | Notes |
| :--- | :--- | :--- | :--- |
| CPU Total Frame Time | ≤ 16.0 | ms | 60 FPS target. Total frame may exceed once Editor UI renders. |
| CPU M1 Logic Tick Time | < 1.0 | ms | Includes Player Controller, State Machine, Combat, Stats update. |
| GPU Total Frame Time | ≤ 16.0 | ms | Negligible in M1 due to default cubes. Budget reserved for future. |
| Total Memory Usage | < 512 | MB | Engine Core ~400MB. Game content (cubes, components) < 50MB. |
| Startup Load Time | < 10 | s | Engine + scene load. Not including Editor launch. |
| Stamina Get/Set Latency | < 0.001 | ms | Must use direct member access; no EBus per frame. |
| Box Shape Collision Query | < 0.1 | ms | Single box collider; PhysX Broadphase cost. |

## Recommendations for Code Agents
- **StatsComponent** must expose `float GetCurrentStamina() const AZ_PURE_FUNCTION;` as a header-only inline function that reads a cached `float m_currentStamina` member variable. Do not use EBus for per-frame property reads.
- **PlayerStateComponent::OnTick()** must measure its own tick time using `AZ_PROFILE_SCOPE_DYNAMIC("PlayerStateMachine::Tick")`.
- **Collision box** should use AzPhysics::ColliderConfiguration with `m_trigger = false` and `m_isSimulated = false` (static environment collision only for M1).