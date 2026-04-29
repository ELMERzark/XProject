# Content Consistency Review Rules (M1)

## Review Scope
All design and code outputs for M1 modules (`core_loop`, `stats_balance`, `level_world`).

## Review Checklist for Agent Outputs
1. **Color Palette Compliance**: Does the output propose any color outside the M1 palette? If yes, reject and ask to use an approved color from `creative_style_guide.md`.
2. **Functional Justification**: Every visual feedback suggestion must be linked to a game event (attack, dodge, hit, death). No purely aesthetic requests.
3. **Abstraction Test**: Can the proposed UI element (like a health bar) be replaced by a color change on the cube itself? If yes, mandate the abstraction.
4. **Conservation of Cube**: Do not add geometric complexity to the hero or enemy cubes in M1. They remain simple boxes. All state is in material.

## Enforcement
This document is the final word on creative direction for M1. Any agent output that violates these rules will be blocked by CreativeDirectorAgent until corrected.

## M1.2 Expected Visual Flow (Dry Run)
1. Player presses LMB -> Player state = Attack -> Semi-transparent hitbox spawns in front.
2. Hitbox collides with Enemy -> Enemy material base color set to White -> Enemy HP -= 30 -> Player Stamina -= 20.
3. When Stamina < 20 -> Player attempts LMB -> No attack state -> Player cube set to Gray for 0.3s -> Console log "Stamina depleted!".
4. When Enemy HP <= 0 -> Enemy material base color set to Black -> Scale over 1s to 0.5 -> Y pos -0.5 -> Deactivate.