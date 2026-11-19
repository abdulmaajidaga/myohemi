# Modelling stroke at the neuromusculoskeletal level

How the project models post-stroke behaviour, and the plan. Decisions and their
evidence are in [`decision.md`](decision.md); literature in
[`literature_review.md`](literature_review.md).

## The idea

A movement passes through a chain:

```
brain (plan) → descending pathways → spinal cord → muscle excitation → muscle force → skeleton → motion
                                          ↑                                    |
                                          └──── stretch reflexes (spindles) ←──┘
```

A stroke damages the brain, mainly the cortex and the corticospinal tract. The
muscles and bones start out healthy. Every symptom comes from what that damage does
further down the chain:

| What happens after stroke | Level in the chain | Simplest model |
|---|---|---|
| Less voluntary drive reaches the muscles | descending pathways | **cap** the command each muscle can receive (weakness) |
| The brain leans on older, cruder pathways (reticulospinal) that fire muscles together | descending pathways | **couple** commands: driving one muscle also drives others |
| → antagonists fire with agonists | same joint | coupling within a joint (**co-contraction**) |
| → shoulder abduction drags in elbow, wrist and finger flexors | across joints | coupling across joints (**flexor synergy**) |
| Spinal reflexes lose inhibition and over-respond to fast stretch | spinal cord | **feedback** from muscle length and velocity into the command (**spasticity**) |
| Muscles waste and stiffen over months | muscle | change muscle **properties**: peak force, passive stiffness |

The key simplification: **keep one controller that moves a healthy arm well, and
insert the stroke between that controller and the muscles.** The controller is the
intact plan. The impairment layer distorts the command before it reaches the
muscles:

```
u_muscles = clip( min(ceiling, u_controller + C·u_controller + reflex(length, velocity)), 0, 1 )
```

- `ceiling`: weakness (reduced neural drive). Muscle loss is modelled separately,
  as a lower peak force.
- `C`: a coupling matrix. Entries within one joint are co-contraction; entries
  across joints are flexor synergy.
- `reflex`: spasticity.

MyoSuite already passes every muscle command through a chain of "excitation stages"
(`myosuite.envs.muscle_stages.ExcitationStage`), so each deficit is one stage you
can switch on or off. No custom simulator is needed, and the stages run unchanged
in MyoSuite's own environments.

## The plan

### Step 1: the four deficits, each switchable and anchored in data or literature

| Deficit | Status | Module | Anchor |
|---|---|---|---|
| Weakness | built: muscle-loss form and reduced-drive form | `impairment/weakness.py` | strengths still to fit per muscle to measured paretic strength (McCrea et al. 2003; Beer et al. 1999) |
| Co-contraction | built, tested inside MyoSuite | `impairment/cocontraction.py` | patient EMG: elbow gain 0.25 healthy → 0.70 stroke (p = 0.002); CCI 0.40 → 0.74 (p = 0.010) |
| Flexor synergy | built, tested inside MyoSuite; gains to calibrate | `impairment/synergy.py` | Dewald & Beer 2001; deltoid–biceps coupling in the patient EMG |
| Spasticity | built (TSRT reflex), tested inside MyoSuite; parameters to set from literature | `impairment/spasticity.py` | Lance 1980; SpasticMyoElbow 2024 |

### Step 2: a controller that reproduces healthy drinking

The controller optimises muscle effort plus a force-reserve cost (Faity et al.
2024, which predicts trunk compensation under shoulder weakness). It is validated
first against the 18 healthy subjects' kinematics and EMG. This is the hardest
step, and nothing is impaired yet.

### Step 3: validation against the patients

Keep the controller fixed and add the deficits. Then test whether the simulated
motion shifts towards the 7 chronic patients (partial FMA 16–20 out of 20; not the 66-point scale):

- less shoulder elevation
- trunk lean
- elbow and forearm patterns, and timing
- EMG patterns (co-contraction, synergy), at pattern level because the EMG is not
  synchronised with the kinematics

Ablating one deficit at a time shows which deficit explains which feature, and that
comparison is the paper's main result. Report per subject (leave-one-subject-out).

## Why this design is credible

The controller never sees stroke data. If the stroke-like motion emerges only from
deficits measured elsewhere (literature strength, EMG coupling), the model really
behaves like a stroke arm. Tuning it until it matches would only show it can be
fitted.

## Assumption to state in the paper

The controller here is idealised. In reality the brain also re-plans after a
stroke, for example by choosing to lean the trunk. With an optimal controller,
compensation like that should emerge on its own (Faity's argument), but it is an
assumption, not a result.

## Open choices

- ~~What the co-contraction gain `k` stands for~~: **decided 2026-11-19.** Normal
  coupling is part of healthy physiology (both groups); the stroke stage adds only
  the excess. Both are calibrated by measuring the simulated arm with the same
  analysis as the EMG, never copied from it (the controller reacts to the added
  drive). Applies to co-contraction and synergy. See `decision.md` §9b.
- Where co-contraction sits relative to the weakness ceiling: if the ceiling comes
  after it, the ceiling also caps the co-activated drive.
