# Core Loop Design Doc (M1)

## Player Experience Goals
- **Immediate Understanding**: player grasps WASD + mouse look within 3s of start.
- **Stamina Introduction**: First attack clearly consumes stamina (20 pts).
- **Consequence Learning**: Player connects stamina depletion with inability to dodge/attack after exhausting stamina.
- **Triumph**: Defeating the gray cube (after 3 successful attacks) gives a sense of "I mastered the rules".

## Combat Logic Tone
- **Hit Detection**: Use a box-shaped collision trigger (2.0 x 1.0 x 1.0) placed 1m in front of the player cube. It is active whenever the player enters the Attack state. This is a **blocking assumption** for programmers.
- **Hit Reaction**: On hit, both the player and enemy cube briefly stop movement (0.2s stun). Enemy flashes red.
- **Defeat Flow**: When enemy HP reaches 0, the enemy cube sinks (Y decreases by 0.5) and fades to gray over 2s, then is deactivated.

## M1.2 Acceptance Criteria (Combat)
1. Player attack reduces enemy HP by 30 and its own Stamina by 20.
2. If Stamina < 20, pressing attack key logs a message to console but does NOT execute the attack.
3. Dodge consumes 15 Stamina; if Stamina < 15, dodge is ignored.
4. Stamina regens at 15/s when not actively attacking or dodging. Regeneration stops for 0.5s after any action.
5. A killed enemy cube is immune to further damage.

## M1.1 Acceptance Criteria (Movement)
1. WASD provides continuous movement at constant speed.
2. Mouse X controls yaw (heading), mouse Y controls pitch. No roll.
3. No inertia or acceleration, stop and start are instant.

## Core Tenets for All Designers
- **Stamina is King**: Every meaningful verb costs stamina.
- **High Risk Reward**: Attack commits the player; the damage must feel impactful.
- **Clear Feedback**: Hit/stamina depletion must be instantly communicated (color, console log, or UI placeholder).