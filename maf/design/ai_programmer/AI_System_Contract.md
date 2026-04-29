# AI System Contract (Blueprint for M3)

## Goal
Define the component and EBus architecture for future AI enemy behavior systems. This document must be adopted by TechnicalDirector to ensure M1 static enemy can be seamlessly replaced by an AI-driven enemy in M3.

## Core Component: `AIEnemyControllerComponent`
- **Will replace**: `M1StaticEnemyComponent`
- **Sub-Components (future)**:
    - `NavigationComponent` (for pathfinding, using Navigation Gem)
    - `AIDecisionComponent` (for behavior tree or state machine decision-making)
    - `PerceptionComponent` (for detecting player via sight/sound)

## Core EBus: `EnemyStateBus`
- **BusId**: AZ::EntityId for the enemy entity
- **Events** (Functions to call on the enemy):
    - `GetEnemyState() -> EnemyState`
    - `SetEnemyState(EnemyState newState)`
- **Events (Notifications from the enemy)**:
    - `OnEnemyStateChanged(EnemyState oldState, EnemyState newState)`
    - `OnDeath()`
- **EnemyState Enum**:
    - `Idle`
    - `Patrol`
    - `Alert` (acquired detection)
    - `Combat` (actively engaged)
    - `Death`

## Integration with M1
- `M1StaticEnemyComponent` will implement the `OnDeath()` notification via `EnemyStateBus::Events::OnDeath` (if the bus exists). If not, it will just deactivate.
- The M3 AI system will call `EnemyStateBus::SetEnemyState(Combat)` to start the AI state machine.

## Data Flow (M3 detailed)
- AI component reads `StatsBus` for HP.
- AI component writes to `CombatBus` to perform attack.
- AI component listens to `DamageReceivedBus` for incoming damage.