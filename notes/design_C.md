# Design C: a patient model that predicts its own movement (design note, 2026-12-18; not built)

Design A predicts *where* the simulated patient holds the arm (Pick, sip) under an assistance law.
Design B moves the arm between those postures along a prescribed minimum-jerk path in a fixed time
(1.576 s, the healthy mean). Neither predicts *how* a patient moves: timing, path, the early elbow
flexion of real reaches, or that a weak patient slows down. Design C would. This note records why it
is needed, what it would have to reproduce, the options, and the recommended first step. Nothing here
is implemented.

## Why (evidence from B, decision.md §16)

- **Two of seven stroke models (S1, S3) cannot follow the healthy-timed plan** with zero device torque:
  the weakened forearm and wrist muscles fall short from ≈0.15 s (reserve slack up to 146 / 82 N m,
  received drive 1.26 / 1.16); S3 ends 58.5 mm from the rim. S1's own measured Pick→Drink time is
  4.02 s, 2.6× the imposed one. A patient that cannot choose its speed fails where a real one slows.
- **The elbow path is not min-jerk:** B vs IK elbow RMS 34–36°, of which ≈19° is shape alone (the
  measured elbow flexes early); shoulder and trunk shapes are adequate (shoulder r 0.98 healthy).
- **Half of A's benefit of gravity support comes from the patient changing posture** (B fixed plan
  0.43–0.59 of A's change, replanned ≈1.0). How fast and along which path the patient adopts the
  assisted posture is what a device designer would want next; B cannot answer it.

## What C must reproduce (validation targets fixed now, before building)

1. Healthy: Pick→Drink duration 1.58 ± 0.45 s (18 subjects, `output/envs/b4_durations.csv`); joint
   paths of shoulder elevation, elbow, trunk (B4 metrics: RMS and r, time-normalised), in particular
   the early elbow flexion. Fitted on healthy only (as A).
2. Stroke, not fitted: the direction of the duration change per patient (S1 slower; group mean
   1.92 ± 1.07 s, not different on average, p 0.98), and that every cohort model completes the task.
3. Consistency with A: the end posture of C's movement at the sip equals A's sip posture (as B
   replanned), so the static bench stays the reference for posture.
4. Muscle level: direction only, as A (EMG onset order is not available: MHH EMG takes are not
   synchronised with the kinematics, B4).

## Options

| Option | What it is | For | Against |
|---|---|---|---|
| **C1: free-time trajectory optimisation (direct collocation)** on the same model: minimise ∫(effort + reserve) dt + λ·T, endpoints from A, deficits as in A; λ (cost of time) calibrated on healthy durations only | The movement-time trade-off of Shadmehr's "cost of time" view: a weaker arm pays more effort per unit speed, so it moves slower | Same cost and deficits as A and B; one new parameter (λ) fitted on healthy only; predicts the stroke slow-down without fitting patients; deterministic and inspectable | Collocation on a 30+-DoF muscle model (MuJoCo has no built-in transcription; needs CasADi/OpenSim Moco-like setup or a shooting method on MuJoCo); minutes–hours per solve |
| **C2: B's CMC with a time-scaling law** (the plan's duration chosen per patient so the reserve slack stays 0) | Minimal change to B: the slowest feasible T for the min-jerk path, or the fastest T with zero slack | Cheap, uses B as is; answers "can this patient do it, and how fast" | No path prediction (still min-jerk); "fastest feasible" is a heuristic, not a cost |
| **C3: learned policy** (MyoSuite RL on `DrinkMuscleEnv`, reward = task + effort + time) | A neural controller through the impairment stages | Reactive, works with any device law, MyoSuite-native | Reward weights are free parameters; results vary with seeds and training; hard to validate and to explain; static consistency with A not guaranteed |

## Recommendation

1. **First C2**, as a diagnostic in B (days, not weeks): per patient, the shortest T at which the CMC
   patient tracks the plan without reserve slack. Report it against the measured durations (S1 4.02 s).
   This turns B's failure in S1/S3 into a measurement, and tells whether weakness alone explains the
   duration differences. Decision before running: T grid 1.0–6.0 s in 0.25 s steps, criterion "max
   reserve slack < 1 N m and max received drive ≤ 1".
2. **Then C1**, if C2 shows that time matters for the patients: the same cost as A plus λ·T, λ from the
   healthy durations by leave-one-subject-out (as w and the trunk factor, decision.md §11d). Stroke
   durations and paths are then predictions.
3. C3 only as a user-facing option (`DrinkMuscleEnv` already allows it), not as the reference patient.

## Risks and what would stop it

- The healthy elbow's early flexion may need a cost term A does not have (e.g. glass orientation or
  obstacle clearance over the table); if C1 cannot reproduce it on healthy subjects with λ alone, stop
  and report rather than add terms fitted to the data.
- Measured durations include the patients' hesitation and grasp time, not only mechanics; a small cohort
  (7, possibly 13 with the left-arm replication, decision.md §17) limits what a duration test can show.
