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
and a fatigue model, but searching all 1,136 files at `v3.1.0` returns **zero**
hits for `stroke`, `hemi`, `impair`, `weak` or `sarcopenia`. That gap is the
contribution.

### Data

The MHH subset of the U-Limb dataset (Averta et al., 2021): a standardised
sagittal drinking task (reach, lift to mouth, return), 200 Hz passive optical
capture, sparse 5-site marker set.

| Group | Trials | Unique subjects | FMA-UE |
|---|---|---|---|
| Stroke | 24 | **9** | 16–20 (severe) |
| Healthy | 53 | **18** | 66 |

**Read that table carefully** — see *Known problems* below.

Those counts are only the top-level CSVs the pipeline reads. `data/kinematic/stroke/`
also holds 33 set-aside trials (`outlier/`, `corrupted (dl=right , tl=right)/`,
`don't focus rn/<dl/tl>/`) covering **10 further stroke patients** (S2, S6–S9,
S17–S21), and `healthy/tl = left/` holds 6 more trials. `dl`/`tl` appear to mean
dominant / tested limb; if most were set aside because the model is a right arm,
mirroring them could roughly double the stroke cohort. Unconfirmed.

---

## Current state

| Component | State |
|---|---|
| `src/myohemi/kinematics/` | **Working.** Two-step weighted IK, rebuilt 2026-11-18 (see *IK method changes* below). Subject-mean error 24.4 mm stroke / 19.9 mm healthy over 76 trials, better than the original on 74. Every earlier result is stale. |
| `src/myohemi/models/` | **Working.** `myoarm_trunk.xml` — MyoSuite 3.1's MyoArm (identical muscles and joint ranges) plus IK marker sites and two trunk DOFs on an L4/L5 hinge (40 DoF, 63 muscles, vs 38 for stock MyoArm). |
| `paper/` | Manuscript. **Rejected from Journal of Biomechanics.** Its numbers predate the shoulder-Z fix. |
| `src/myohemi/impairment/` | **Empty. The core contribution still to build.** |
| `src/myohemi/envs/` | **Empty.** |

### Known problems (do not skip this)

1. **The manuscript's cohort counts are trials, not participants.** It claims
   "73 participants: 24 individuals with chronic unilateral stroke and 49 healthy
   controls". The data contains **9 unique stroke patients** and 18 healthy
   subjects. Every group statistic treats repeated trials from one patient as
   independent observations — that is pseudoreplication, and it is the most
   likely reason the paper was rejected.

2. **The headline baseline is a straw man.** "Standard IK" is configured with no
   damping and a free trunk, yielding >300 mm error. Nobody runs IK that way;
   properly scaled OpenSim IK on sparse markers gives 15–30 mm. Worse, the
   reported *final* error of 44.97 mm is itself above what the field accepts.

3. **Step 1 is not inverse kinematics.** The trunk angle is *prescribed* from the
   SVD plate normal, not inferred. The development log (removed from the tree;
   `git show 0c1da27:paper/trunk_ik_development_log.md`) states this correctly
   across 11 phases; the manuscript's title does not.

4. **One validation is circular.** §Pipeline Verification correlates the
   SVD-derived orientation against the raw chest-marker coordinates (r = 0.977) —
   that is the plate validated against itself. The dev log caught this exact
   tautology once and rejected it.

5. **Numbers disagree between files.** `FULL_CONTEXT.md` (in git history) describes 3-tier
   damping and a 11.45° vs 6.32° trunk gap; the manuscript describes 2-tier
   damping and 4.25° vs 3.13°. The dev log concludes trunk damping is dead code
   (the trunk is pinned before the arm solve). Re-derive every number from one
   pinned commit before writing anything.

6. **Every pre-2026-11-18 number carries a shoulder-position bug.** The CSV→TRC
   step averaged `SA_1, SA_3, SA_3` for shoulder Z, placing it 5–14 mm too high.
   On the reference trial the fix moved IK error from 26.18 to 23.53 mm and the
   shoulder plane-of-elevation / rotation angles by up to ~29°.

7. **Every reported wrist angle is an artefact, and the low IK error was partly
   bought with them.** The marker set has nothing on the hand, but the model
   attached the WRB-derived `V_Vector` to a hand bone and had widened the elbow
   (−11° to 149°) and wrist ranges. The solver bent the wrist to 26–69° flexion /
   14–34° deviation for the whole trial to absorb marker error; fingers took random
   multistart values. With stock ranges, the wrist pinned and `V_Vector` on the
   forearm, the reference error is 37.7 mm instead of 23.5 mm. The remaining error
   was mostly the elbow marker; see *IK method changes* for how it was fixed.

8. **Seven trials get no trunk angle at all.** For healthy subjects 06 and 14 and
   stroke S1_12_2, S1_12_3 and S4_12_2, the chest-plate normal swings ~170–179°
   within the trial, so `cs_plate` rejects it and the trunk stays at 0. For the
   stroke trials that erases exactly the compensation the method exists to measure.

9. **The original IK reported shoulder angles in a tilted world.** It rotated each
   trial so the frame-0 upper arm hung straight down, but the task starts with the
   hand on the table (upper arm ~60° forward-flexed). Gravity was tilted ~65° on
   average, resting shoulder elevation came out ~0°, and every shoulder angle in
   the manuscript is relative to the start pose rather than the trunk.

10. **The whole IK pipeline assumed the wrong vertical axis.** The lab frame is
    Vicon's default: **Z up**, X from the subject's right to left, −Y anterior.
    `ik_clean.py`, `cs_plate.py` and the upright alignment below all assumed Y
    up. Evidence (76 trials): the chest plate's CS_1→CS_2 edge, vertical in the
    protocol's Figure 3, lies 0.91 along Z; CS_1→CS_4 lies 0.99 along X; the
    table-to-mouth hand movement is 0.80 along Z; the hand rests in front (−Y) of
    the acromion in 76/76 trials. With Z up, the plate stands on the sternum
    leaning back ~22°, as anatomy predicts. This is the real cause of known
    problem 8 (the trunk formula measured tilt about the plate's own normal) and
    of the "65° tilt" in known problem 9. **Every trunk angle and every
    orientation-dependent result so far is invalid**, including the "current"
    IK numbers below; they remain only as a record until the rebuilt pipeline
    (data audit → preprocessing → ISB angles → IK) replaces them.

### IK method changes (2026-11-18)

Measured over the 76 processable trials, per-marker residual averaged per subject:

| | Shoulder | Elbow | Wrist | V_Vector | **Mean** | Worst trial |
|---|---|---|---|---|---|---|
| Original, stroke | 11.8 | 45.4 | 17.5 | 19.8 | **56.8** | 102.5 |
| Current, stroke | 4.2 | 12.1 | 12.0 | 14.4 | **24.4** | 43.7 |
| Original, healthy | 6.5 | 29.7 | 10.6 | 17.0 | **38.6** | 78.5 |
| Current, healthy | 3.4 | 9.1 | 9.8 | 12.8 | **19.9** | 32.7 |

1. **Per-segment scaling** (`scaling="segment"`). One whole-arm factor made the
   upper arm 24 mm (healthy) / 38 mm (stroke) too long, because subjects'
   upper-arm/forearm ratio (1.35 / 1.52) differs from the model's (1.13); that misfit
   correlated r = 0.94 with the elbow residual. Lengths are whole-trial medians —
   the first 10 frames (used before) carry filter-edge and gap-fill artefacts.
2. **Lost-tracking recovery** (`recover=True`). Warm-started frames that jump in
   error are re-solved from fresh starts.
3. **Trunk-moved shoulder anchor** (`anchor_shoulder=True`). The prescribed trunk
   lean moves the model shoulder; targets now move with it (shoulder residual vs
   trunk-lean range had r = 0.61).
4. **Upright alignment** (`alignment="upright"`). See known problem 9. Resting
   pose now reads as ~90° elevation plane (sagittal), ~64° shoulder elevation.

`batch --original` / `run_ik(..., scaling="arm", recover=False,
anchor_shoulder=False, alignment="arm")` still reproduces the original exactly.

**Open: the elbow limit.** With honest geometry, hand-to-mouth needs more than
MyoSuite's 130° elbow-flexion cap: it binds in 60 of 76 trials (~12–17% of frames).
Normal anatomical flexion reaches ~145–150°.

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
A Gymnasium env in `src/myohemi/envs/`: drinking task, `myoarm_trunk.xml`,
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

MyoSuite is a **dependency** (>= 3.1), not a fork. Nothing here vendors its source;
`src/myohemi/models/` vendors only the MyoArm model files, plus marker sites and
the trunk DOFs.

> The old `MyoSuite` conda env (Python 3.9 / myosuite 2.11.6) is kept frozen so
> the submitted manuscript's numbers stay reproducible. New work uses `myohemi`.

## Run the IK

All included trials (about 7 minutes on 16 cores):

```bash
python -m myohemi.kinematics.batch              # -> output/ik/
python -m myohemi.kinematics.batch --trials S5_12_1 03_12_2 --out output/ik_try
```

This writes `<group>/trc/`, `<group>/mot/`, one solver log per trial under `logs/`,
and `ik_report.csv` (overall and per-marker residuals). `--original` runs the
original method for comparison. The printed summary averages
per **subject** first, so subjects with more trials do not dominate. `15_12_1` is
skipped: its medial-epicondyle marker has no data.

One trial from Python: `run_ik(model_xml, trc, mot, csv_path=raw_csv)` in
`myohemi.kinematics.ik_clean`. From the shell:

```bash
mkdir -p /tmp/run/stroke/trc
python src/myohemi/data/convert_csv2trc.py \
    data/kinematic/stroke/S5_12_1.csv /tmp/run/stroke/trc/S5_12_1.trc
python -m myohemi.kinematics.ik_clean \
    src/myohemi/models/myo_sim/arm/myoarm_trunk.xml \
    /tmp/run/stroke/trc/S5_12_1.trc /tmp/run/S5_12_1.mot
```

On the shell path, keep the `<group>/trc/<trial>.trc` layout: the trunk
prescription uses it to find the raw CSV, and without it the trunk silently stays
at zero. Optional positional args 4–7: `max_iters` (`0` = config default), an
ignored slot, `sc_damping` (default 0.20), and `nosvd`.

## Tests

```bash
python -m unittest discover tests     # or: pytest tests
```

About 30 s. The end-to-end test rebuilds the reference trial from raw CSV and checks
its MOT is bit-identical. It is skipped when `data/kinematic/` is absent.

## Layout

```
src/myohemi/        installable package
  models/           myoarm_trunk.xml (the model) + myoarm.xml (stock, for comparison)
  kinematics/       ik_clean.py (two-step IK), cs_plate.py (trunk angle), trc_data_scaler.py,
                    batch.py (all trials, parallel)
  data/             convert_csv2trc.py — raw CSV -> TRC
  utils/            config loader, TRC parser
  impairment/       EMPTY — muscle-level deficit parameterisation
  envs/             EMPTY — the Gymnasium benchmark env
  analysis/         EMPTY — clinical metrics
config/             settings.yaml, paths relative to repo root
tests/              unittest regression tests
paper/              rejected trunk-IK manuscript (LaTeX + figures)
data/               source mocap (gitignored) + phase_indices/ (tracked)
output/             generated results, gitignored (empty until you run the IK)
```

## A note on the data

`data/kinematic/{healthy,stroke}` is 82 MB of source motion capture and is the
only irreplaceable asset here, together with `data/phase_indices/` — the
hand-clicked Pick / Drink / Place frames for each of the 77 trials, which no code
can regenerate (they are tracked in git; the mocap is not). It is gitignored. The same files are also tracked
in the archived fork repo, so a copy exists remotely — but **keep an independent
backup**, because that is the single point of failure in this project.

The old fork also held 9.4 GB under `data/kinematic/cutoff/` (351,565 files of
SMOTE/DTW/linear augmentation). That is *generated* data, reproducible from the
82 MB of source via the `generate_augmented_*.py` scripts preserved in the fork's
history. It was deliberately not carried over.
