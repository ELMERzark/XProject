# Project XXProject - Creative Style Guide (M1)

## Style Declaration
- **Theme**: Abstract Geometric Hardcore Action.
- **Inspiration**: Minimalist sculpture, early-PS1 low-poly (clean), abstract spaces in *Returnal*.
- **Core Principle**: The cube IS the character. All feedback is communicated through color, material, and form changes.

## M1 Color Palette
| Element | Color | Material | Purpose |
| :--- | :--- | :--- | :--- |
| Player Cube | Cobalt Blue (#0044FF) | High gloss, shiny | Represents order, control. Visually hero. |
| Enemy Cube | Rust Red (#8B0000) | Matte, rough | Represents threat, decay. Visually hostile. |
| Ground Plane | Neutral Gray (#333333) | Flat, matte | Stable visual base. Non-distracting. |
| Attack Hitbox (Active) | Translucent Pale Blue (#AADDFF, A=0.4) | Semi-transparent edge glow | Indicates active attack frame. |
| Hit Flash (Enemy) | Bright White flash (0.1s) | Specular burst | Clear hit confirmation. |
| Stamina Depleted | Player cube turns Gray (#666666) for 0.3s | Matte, desaturated | Action-blocking state signal. |
| Death | Pure Black (#000000), shrink & sink | Dark, dissolving | Defeat state. |

## Narrative Tone
- **Core Conflict**: Order (Blue) vs Chaos (Red). A cyclical, silent struggle.
- **Storytelling**: Environmental only. No NPCs, dialogue, or cutscenes.
- **Player Role**: The last surviving blue cube in a sea of red. Survival is the narrative.

## Visual Feedback Rules (M1)
1. **Hit**: Enemy flashes white. (Code: Set enemy material base color to white for 1 frame).
2. **Hurt**: Player screen flash red (if feasible, else console log "Damaged").
3. **Stamina Block**: Player cube turns gray. (Code: Set player material base color to #666666 when Stamina < cost).
4. **Death**: Cube turns black, shrink scale to 0, sink Y by -0.5 over 1 second, then deactivate.
5. **Attack Active**: The attack hitbox is a semi-transparent box, visible only during the attack state.

## Constraints for Other Designers
- **No decorative elements**: Every placed object must serve a gameplay or spatial orientation purpose.
- **UI as last resort**: Prefer cube color/texture state over text HUD.
- **Abstraction**: When proposing a new visual feature, it must fit within this abstract palette. No realistic blood, fire, or elemental effects in M1.