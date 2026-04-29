# Combat Parameters Design Doc (M1)

## Key Decisions on ProducerAgent Blocking Questions
- **Attributes (Q1)**: Player only needs HP, Stamina, AttackPower(10). Enemy only needs HP(100). No defense, weight.
- **Input Mapping (Q2)**: WASD + Mouse + Left Click (Attack) + Space (Dodge). No other keys.
- **Hit Detection (Q3)**: Box Collider. Size: (2.0m, 1.0m, 1.0m). Offset: 1.0m in front of player cube. Always active during attack state.

## Core Numeric Table (M1.2)

| Parameter | Player | Enemy | Note |
| :--- | :--- | :--- | :--- |
| Initial HP | 100 | 100 | |
| Initial Stamina | 100 | - | |
| Attack Power | 10 (constant) | 10 (constant) | |
| Attack Stamina Cost | 20 | - | |
| Dodge Stamina Cost | 15 | - | |
| Stamina Regeneration Rate | 15/s | - | Auto. Pauses for 0.5s after action. |
| Damage Per Hit | 30 | 10 | Player: 3 hit kill. Enemy: 10 hit kill (for next milestone). |