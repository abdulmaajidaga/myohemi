# Impairment modelling

Post-stroke deficits as switchable modifiers on MyoSuite's extension points.

| Deficit | Module | Form |
|---|---|---|
| Weakness | `weakness.py` | peak-force scaling (muscle loss) or `ActivationCeiling` excitation stage (reduced drive) |
| Co-contraction | `cocontraction.py` | `CoContraction` excitation stage: antagonist drive = k × agonist drive, plus tonic floor |
| Flexor synergy | — | to do (cross-joint coupling; same matrix form as co-contraction) |
| Spasticity | — | to do (stretch reflex on fibre length and velocity) |

Muscle groups come from each model's moment arms (`weakness.muscle_groups`), so
the stages work on the vendored MyoArm and on MyoSuite 3.1's own arm env.
Decisions and evidence: `notes/decision.md` §9, §9b.
