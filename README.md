# myohemi

**A hemiparetic musculoskeletal simulation platform for post-stroke upper-limb control.**

---

## What this project is

Stroke survivors with upper-limb hemiparesis compensate for reduced arm range of
motion by leaning the trunk forward — a well-documented strategy (Cirstea &
Levin, 2000) that clinicians track as a marker of impairment. This project:

1. **Recovers that compensation** from sparse clinical motion capture, using a
   two-step weighted inverse-kinematics method (SVD trunk prescription from a
   chest-plate cluster, then a two-tier damped-least-squares arm solve).
2. **Is being built toward a benchmark platform** where anyone can test a
   controller against a *hemiparetic* musculoskeletal arm, with impairment
   severity (Fugl-Meyer score) as a difficulty knob.

The second goal is the point. Today, if you want to test assistive control,
rehabilitation robotics, or a motor-control hypothesis against an impaired human,
there is no standard environment to do it in. MyoSuite 3.1 ships healthy models
plus four generic muscle conditions -- sarcopenia (every muscle's peak force times
one factor), 3CC-r fatigue, motor noise and reafferentation -- and an
"excitation stage" extension point for custom transforms of the muscle commands.
It has nothing stroke-specific: no weakness that differs by muscle group, no
spasticity, no abnormal flexor synergy, no co-contraction, and no severity tied to
the Fugl-Meyer score. That gap is the contribution, built on MyoSuite's own
extension points rather than beside them.

### Data

The MHH subset of the U-Limb dataset (Averta et al., 2021): a standardised
sagittal drinking task (reach, lift to mouth, return), 200 Hz Vicon capture,
21 markers (chest plate, acromion triad, upper-arm and forearm clusters,
epicondyles, wrist bar), 3 s of rest before and after each task.

| Group | Trials used | Subjects | FMA-UE |
|---|---|---|---|
| Stroke | 24 | **9** | 16–20 (severe) |
| Healthy | 52 | **18** | 66 |

**Right arms only.** The used trials are the top-level CSVs. Set-aside folders
hold 40 more trials: 30 left-arm trials (healthy 02 and 10; stroke S2, S6–S9,
S18, S20, S21, i.e. 8 more stroke patients) that would need mirroring onto the
right-arm model, plus right-arm trials marked corrupted or outlier. `dl`/`tl` in
folder names are dominant / tested limb (confirmed against the protocol paper).

---

## Current state

| Component | State |
|---|---|
| `data/audit.py` | Stage 1. Measures the raw data: cohort, gaps, chest plate, noise. |
| `data/preprocess.py` | Stage 2. Raw markers with no filter or interpolation; marker names assigned by position; `ELB_M` rebuilt by rigid body where needed. |
| `kinematics/landmark_angles.py` | Stage 3. Model-free joint angles from landmarks: the independent reference. |
| `kinematics/ik.py` | Stage 4. IK on MyoSuite's MyoArm, scaled and calibrated per subject. 76 trials, marker RMS 5.2 mm healthy / 4.8 mm stroke; agrees with stage 3 at r = 0.99–1.00 (trunk, elbow) and 0.99 (shoulder elevation). |
| `viz/replay.py` | Renders the IK motion on MyoArm (MP4 or live MuJoCo viewer). |
| `paper/` | Manuscript. **Rejected from Journal of Biomechanics.** Every number in it came from the old pipeline (below). |
| `impairment/weakness.py` | Phase 1, mechanism 1 of 4. Group-specific weakness as muscle loss (peak force) or reduced neural drive (activation ceiling, a MyoSuite excitation stage); muscle groups derived from each model's moment arms. Works on the vendored MyoArm and MyoSuite 3.1's own arm env. |
| `envs/` | **Empty.** |

**Every decision from the raw files to the IK, with its evidence, is in
[`notes/decision.md`](notes/decision.md).** Read it before changing a stage.

### Problems with the rejected manuscript

1. **The cohort counts are trials, not participants.** It claims "73 participants:
   24 individuals with chronic unilateral stroke and 49 healthy controls". The data
   holds **9 stroke patients** and 18 healthy subjects. Every group statistic treats
   repeated trials from one patient as independent (pseudoreplication).
2. **The headline baseline is a straw man.** "Standard IK" was run with no damping
   and a free trunk (>300 mm error). Properly scaled IK on sparse markers gives
   15–30 mm.
3. **The trunk angle was prescribed, not solved**, while the title claims IK.
4. **One validation is circular:** the plate orientation correlated with its own
   markers (r = 0.977).
5. **Numbers disagree between files** (3-tier vs 2-tier damping; different trunk gaps).
6. **The pipeline that produced every number was wrong in ways that change the
   results:** it assumed Y was up (the lab is Z-up), averaged `SA_1, SA_3, SA_3`
   for the shoulder, used acromion labels that are swapped in 5 trials, widened
   MyoSuite's joint ranges and bent the wrist to hide marker error, rotated each
   trial so the resting upper arm hung vertically (tilting gravity ~65°), filled
   `ELB_M` gaps by straight lines (one trial from a single frame), and low-passed
   real movement at 2 Hz. The old pipeline was removed on 2026-11-18; it is in git
   history before that date. Details and evidence: `notes/decision.md`.

---

## Roadmap: the platform

The blocker is that **impairment is currently kinematic, not physiological.** The
pipeline produces joint angles that *look* impaired. A benchmark needs the deficit
modelled at the muscle and neural level, so that a controller interacting with the
model encounters real impaired dynamics rather than a replayed trajectory.

### Phase 1 — Parameterise the deficit
Implement each mechanism in `src/myohemi/impairment/` as an independent, switchable
modifier of the MuJoCo model:

| Mechanism | Implementation handle | Literature anchor |
|---|---|---|
| Weakness | scale `actuator_gainprm` / max isometric force per muscle group | Fugl-Meyer correlates with strength loss |
| Spasticity | velocity-dependent reflex torque; stretch-velocity threshold | Lance 1980 definition |
| Flexor synergy | enforced coupling: elbow flexion → pronation + shoulder abduction | McPherson & Dewald 2022 |
| Co-contraction | antagonist activation floor | elevated CCI post-stroke |

Follow `myosuite.physics.fatigue` (the 3CC-r model) as the precedent for how
MyoSuite parameterises a progressive physiological deficit.

### Phase 2 — Calibrate against real patients
**This is the research contribution.** Fit the Phase-1 parameters so that
simulated reaching reproduces the FMA-stratified kinematics in `data/`. Use
`myosuite.biomechanics.static_optimization` and `inverse_dynamics` (new in 3.1 —
do not re-implement them) to compare simulated and measured muscle activations
and joint torques. Report fit quality honestly per FMA level; with 9 patients,
leave-one-subject-out is the only defensible validation.

### Phase 3 — Wrap as an environment
A Gymnasium env in `src/myohemi/envs/`: drinking task, `myoarm_ik.xml` (MyoArm + trunk),
`fma_score` as a constructor argument that sets the Phase-1 parameters. Fixed
episode length, a documented reward, a scripted baseline policy, and a scoring
script so results are comparable across users.

### Phase 4 — Make it usable by others
Pinned dependencies, one-command install, a worked example that trains something
small, and a short "how to submit a controller" doc. A benchmark nobody can run
is not a benchmark.

---

## Roadmap: the paper

**Do not resubmit the current manuscript as-is.** Its novelty is thin (prescribing
trunk orientation from a marker plate is standard practice; the weighted Jacobian
is cited to Khoramshahi 2022) and its baseline is unfair. Two viable paths:

### Path A — The platform paper (primary)
The benchmark is the paper. The IK work becomes its data-preparation methods
section, where it is honest and sufficient. Requires Phases 1–3 above.
**Target:** NeurIPS Datasets & Benchmarks, *Journal of NeuroEngineering and
Rehabilitation*, or *IEEE TNSRE*. Not *Journal of Biomechanics*.

### Path B — The negative result (optional, short)
The most intellectually honest artefact here is the trunk-IK development log
(`git show 0c1da27:paper/trunk_ik_development_log.md`): *you cannot recover trunk angle from sparse
arm markers; here is the Jacobian reason; here is why three plausible fixes fail.*
That is a genuine, useful technical note. It needs a fair baseline, correct n, and
no overclaiming in the title.

### Required fixes for either path

- [ ] Re-derive every number from one pinned commit. Delete the stale tables.
- [ ] **Fix the cohort.** n = 9 patients. Mixed-effects models with subject as a
      random effect, or per-subject trial averaging. Expect effect sizes to
      shrink; the 1.2° trunk-lean gap (SDs 2.34 / 2.33) will likely lose
      significance. Report that honestly rather than hiding it.
- [ ] **Build a fair baseline.** Properly scaled standard IK, tuned in good
      faith. If the method still wins, the claim is real. If it wins by less,
      that is the true result.
- [ ] Report confidence intervals and exact p-values for all six clinical
      metrics. None are currently reported.
- [ ] Remove the circular pipeline-verification claim, or replace it with a
      genuinely independent reference (e.g. a second measurement modality).
- [ ] Retitle so it does not claim IK for a prescribed coordinate.
- [ ] Address the FMA 21–65 extrapolation gap (no participants between the
      stroke 16–20 and healthy 66 scores) prominently, not buried in a
      limitations list.
- [ ] Upload the processed dataset to **Zenodo** for a DOI. The current Data
      Availability statement ("available from the corresponding author upon
      reasonable request") reads as a soft negative to reviewers.

---

## Install

```bash
conda create -n myohemi python=3.11 && conda activate myohemi
pip install -e .
```

MyoSuite is a **dependency** (>= 3.1), not a fork. `src/myohemi/models/` vendors
MyoSuite 3.1's MyoArm files unchanged (a test enforces it) plus `myoarm_ik.xml`,
which puts the trunk on a movable base. Marker sites, per-subject scaling and the
relaxed elbow limit are applied at load time.

> The old `MyoSuite` conda env (Python 3.9 / myosuite 2.11.6) is kept frozen so
> the submitted manuscript's numbers stay reproducible. New work uses `myohemi`.

## Run

```bash
python -m myohemi.data.audit                     # stage 1 -> output/audit/
python -m myohemi.kinematics.landmark_angles     # stage 3 -> output/angles/
python -m myohemi.kinematics.ik                  # stage 4 -> output/ik4/  (~4 min)
python -m myohemi.analysis.validate_ik           # IK vs stage 3 -> output/ik4/validation.csv
python -m myohemi.viz.replay S5_12_1             # -> output/renders/S5_12_1.mp4
python -m myohemi.viz.replay S5_12_1 --live      # MuJoCo viewer on the desktop
```

`python -m myohemi.kinematics.ik --subjects S5 03` runs selected subjects.
`--no-trunk-from-plate --no-free-girdle` reproduces the single global fit with
MyoSuite's full shoulder rhythm, for comparison.

## Tests

```bash
python -m unittest discover tests     # or: pytest tests
```

About 10 s. Covers the model (identical to MyoSuite), the cohort, the lab frame,
the marker-name rules, the model-free angles and the IK on subject S5. Tests that
need `data/kinematic/` are skipped without it.

## Layout

```
src/myohemi/        installable package
  data/             audit.py (stage 1), preprocess.py (stage 2: names, ELB_M rebuild)
  kinematics/       functional.py (SCoRE/SARA), landmark_angles.py (stage 3), ik.py (stage 4)
  models/           MyoSuite 3.1 MyoArm (unchanged) + myoarm_ik.xml (trunk on a movable base)
  analysis/         elbow_limit_check.py, validate_ik.py
  viz/              replay.py (render IK motion on MyoArm)
  utils/            config loader
  impairment/       EMPTY — muscle-level deficit parameterisation
  envs/             EMPTY — the Gymnasium benchmark env
config/             settings.yaml, paths relative to repo root
tests/              unittest regression tests
notes/              decision.md — every pipeline decision and its evidence
paper/              rejected trunk-IK manuscript (LaTeX + figures)
data/               source mocap (gitignored) + phase_indices/ (tracked)
output/             generated results; small tables tracked, per-frame files not
```

## A note on the data

`data/kinematic/{healthy,stroke}` is 82 MB of source motion capture and is the
only irreplaceable asset here, together with `data/phase_indices/`: the
hand-clicked Pick / Drink / Place frames for each trial, which no code can
regenerate (they are tracked in git; the mocap is not). The same mocap files are
tracked in the archived fork repo, so a copy exists remotely, but **keep an
independent backup**: that is the single point of failure in this project.
