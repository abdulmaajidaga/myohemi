# Design C: a patient model that predicts its own movement (design note, 2026-12-18; C2 run, C1/C3 not built)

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

## C2 result (2026-12-18, decision.md §16; `analysis/c2_feasible_duration.py`)

Run as fixed above (grid 1.0–6.0 s, slack < 1 N m, drive ≤ 1 over movement + hold; zero torque; first
trials; B's plans). `output/envs/c2_feasible_duration.csv`.

| Subject | T_min (s) | Measured, mean / first trial (s) | Limiter just below T_min |
|---|---|---|---|
| Healthy, 17 of 18 | ≤ 1.0 | 0.65–2.60 | none on the grid |
| Healthy 23 | 2.0 (non-monotone) | 1.13 / 0.98 | pro_sup 1.0 N m, PQ at full drive, at a BIClong wrap jump |
| S11, S12, S13, S16, S4 | ≤ 1.0 | 2.26, 2.29, 1.26, 1.07, 0.97 | none on the grid |
| S3 | 3.25 (3.75 with drive tolerance 1e-6) | 1.56 / 1.18 | anconeus, triceps lateral/medial > full drive, PT at full drive (early in the movement) |
| S1 | none ≤ 6 s | 4.02 / 2.11 | dynamic: PT, EDC4, ECU (at 1.576 s); slow: BIClong wrap jump, path infeasible at rest for s 0.15–0.38; without it, ≥ 2.25 s (2.75 s strict) |

- Healthy durations are not strength-limited: the model could move every healthy subject in ≤ 1.0 s
  except 23 (artefact) and possibly 03 (0.65 s, below the grid). Duration is a choice, which a
  feasibility rule cannot predict.
- Weakness alone does not predict the slower patients: S11 and S12 (2.3 s) are unconstrained at 1.0 s;
  the one patient the model slows (S3, 3.25 s) is measured at normal speed; S1 is masked by a model
  artefact (its dynamic bound, ≥ 2.25 s, is in the measured direction).
- New artefact found: MyoArm's BIClong path jumps 70–90 mm on the plan path of the three arms scaled
  ≥ 1.05 with a low, wide Pick (S1, S3, 23). Open; needs its own decision (decision.md §7).

**Is C1 warranted by its rule ("if C2 shows that time matters for the patients")? Not yet.** Time binds
in the model for 2 of 7 patients only, and in both the binding limit is not credible (S3 contradicts
its measured time, S1 is an artefact). C2 did show that durations are chosen below the strength limit,
which is the case a cost-of-time model (C1) is for, but C1 would run on the same discontinuous BIClong
geometry (a wrap jump also breaks gradient-based collocation) and with S3's modelled weakness, which its measured speed contradicts. Order:
decide the BIClong wrap artefact, rerun C2 (S1, S3, 23), then decide C1.

## Risks and what would stop it

- The healthy elbow's early flexion may need a cost term A does not have (e.g. glass orientation or
  obstacle clearance over the table); if C1 cannot reproduce it on healthy subjects with λ alone, stop
  and report rather than add terms fitted to the data.
- Measured durations include the patients' hesitation and grasp time, not only mechanics; a small cohort
  (7, possibly 13 with the left-arm replication, decision.md §17) limits what a duration test can show.
