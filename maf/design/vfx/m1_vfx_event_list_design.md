# M1 VFX Event List Design

## Design Principles
- Prototype friendly: All effects must be implementable using default engine assets within 15 minutes.
- High contrast: Use stark colors (red for damage, gray for failure) against the default white/gray cubes.
- Performance light: No dynamic particle systems. All effects are static or scripted visual changes.

## VFX Event Table

| Game Event | Triggered VFX | Implementation (O3DE Native) | Duration | Priority |
| :--- | :--- | :--- | :--- | :--- |
| **Attack Hit Enemy** | **Hit Flash**: Enemy cube flashes bright red, slightly scales up (1.1), then recovers. | Directly modify Material Component color and Transform Component Scale in CombatComponent C++ code. | 0.2s | High |
| **Attack Missed / No Stamina** | **Invalid Action Feedback**: Player cube flashes a dull gray and wobbles (Z-axis rotate 5 deg then return). | Modify Player Material to gray and apply a small rotation using C++ or a minimal script. | 0.15s | Medium |
| **Successful Dodge** | **Afterimage / Dash Trail**: Spawn a semi-transparent copy of the player cube at start and end of dodge, which fades out over 0.3s. | PlayerControllerComponent spawns temporary entities (Slices) with Material Component (pre-set transparency) and a self-destroy timer script. | 0.3s | Medium |
| **Player Takes Damage** | **Hit Screen Effect**: A brief (0.1s) full-screen red semi-transparent overlay. | On `OnHPDamaged` event, send a message to the UI layer (or a full-screen entity) to trigger a red material flash. | 0.1s | High |
| **Enemy Defeated** | **Death Shatter**: Enemy cube breaks into 8 smaller cubes that scatter outwards with PhysX forces and disappear after 1.5s. | CombatComponent defeat logic spawns a pre-made Slice containing 8 small cube entities. Each has a random PhysX RigidBody impulse and a self-destruct timer. | 1.5s | High |

## Requirements for Other Agents
- **GameplayProgrammerAgent**: Implement EBus events for the above VFX triggers in StatsComponent and CombatComponent. The initial VFX logic (color change, spawn) can be hardcoded in the component for now.
- **EditorToolsAgent**: Please create the "Enemy Death Shatter" Entity Slice with 8 small cubes, RigidBody components, and a Timer script for cleanup.

## Upgradability to M2
- The EBus event IDs (e.g., `OnRequestVFX::FlashHit`) defined here will be the *only* interface M2's particle system needs to listen to. The hardcoded C++ logic is just a placeholder.