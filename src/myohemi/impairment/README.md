# Impairment modelling

Post-stroke deficits as switchable modifiers on MyoSuite's extension points.

| Deficit | Module | Form |
|---|---|---|
| Weakness | `weakness.py` | peak-force scaling (muscle loss) or `ActivationCeiling` excitation stage (reduced drive) |
| Co-contraction | `cocontraction.py` | `CoContraction` excitation stage: antagonist drive = k × agonist drive, plus tonic floor |
| Flexor synergy | `synergy.py` | `FlexorSynergy` excitation stage: abduction effort × k added to elbow/forearm/wrist/finger flexors (external rotators off by default) |
| Spasticity | `spasticity.py` | `SpasticReflex`: delayed TSRT stretch reflex on fibre length and velocity; env-aware stage (`wrap`), CPU only |

Muscle groups come from each model's moment arms (`weakness.muscle_groups`), so
the stages work on our MyoArm (`models/myoarm`) and on MyoSuite 3.1's own arm env.
Co-contraction and synergy share `coupling.LinearCoupling`. Decisions and evidence: `notes/decision.md` §9, §9b, §9c, §9d.
