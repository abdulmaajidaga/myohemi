# myohemi

**A stroke-compliant musculoskeletal arm for MyoSuite, validated against patient motion.**

---

## What this project is

People testing exoskeletons, assistive control or rehabilitation robotics need an
arm that behaves like a stroke patient's. This project builds one on MyoSuite's
MyoArm: post-stroke deficits (weakness, flexor synergy, co-contraction,
spasticity) anchored in the stroke literature, then validated against the motion of
real hemiparetic patients from the MHH subset of the U-Limb dataset.

MyoSuite 3.1 ships healthy models plus four generic muscle conditions --
sarcopenia (every muscle's peak force times one factor), 3CC-r fatigue, motor noise
and reafferentation -- and an "excitation stage" extension point for custom
transforms of the muscle commands. It has nothing stroke-specific: no weakness that
differs by muscle, no spasticity, no abnormal flexor synergy, no co-contraction, and
no severity tied to the Fugl-Meyer score. That gap is the contribution, built on
MyoSuite's own extension points rather than beside them.

The motion-capture pipeline (raw markers → model-free joint angles → IK on MyoArm)
exists to turn the patient data into validation targets. The validated arm is
released as a quasi-static and a dynamic test bench for upper-limb exoskeleton
assistance laws (see Scope below).

### Data

The MHH subset of the U-Limb dataset (Averta et al., 2021): a standardised
sagittal drinking task (reach, lift to mouth, return), 200 Hz Vicon capture,
21 markers (chest plate, acromion triad, upper-arm and forearm clusters,
epicondyles, wrist bar), 3 s of rest before and after each task.

| Group | Trials used | Subjects | FMA-UE |
|---|---|---|---|
| Stroke | 18 | **7** | 16–20 **out of 20** (modified scale, see below) |
| Healthy | 52 | **18** | not assessed |

**The MHH "FMA-UE" is not the standard 66-point scale.** Per the dataset's
`Patients_details_MHH_extended.doc`: FMA-UE Part C (hand) plus three arm items
(shoulder anteversion, abduction, elbow flexion), 20 points in total; patients
scored 17.75 ± 2.05. A score of 16–20/20 means good function on those items. It
cannot be converted to the 66-point scale and does **not** mean "severe".
All patients are chronic (2–56 years since stroke). **S5 (stroke at age 4.7) and
S14 (perinatal stroke) are excluded** although their trials are in the top-level
folder: a developing brain reorganises unlike an adult's (`data/audit.COHORT_EXCLUDED`,
`notes/decision.md`). The cohort is the top-level trials minus those two.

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
| `kinematics/ik.py` | Stage 4. IK on MyoSuite's MyoArm, scaled and calibrated per subject. 70 trials (cohort), marker RMS 5.2 mm healthy / 4.4 mm stroke; agrees with stage 3 at r = 0.98–1.00 (trunk, elbow) and 0.98 healthy / 0.95 stroke (shoulder elevation), means of subject r (`output/ik4/validation.csv`; paper Table 1). |
| `viz/replay.py` | Renders the IK motion on MyoArm (MP4 or live MuJoCo viewer). |
| `paper/` | `paper/main.tex`: the trunk-IK manuscript **rejected from Journal of Biomechanics**; every number in it came from the old pipeline (below). The current manuscript is `paper/v2/`. |
| `impairment/weakness.py` | Phase 1, mechanism 1 of 4. Group-specific weakness as muscle loss (peak force) or reduced neural drive (activation ceiling, a MyoSuite excitation stage); muscle groups derived from each model's moment arms. Works on the upstream myo_sim MyoArm and MyoSuite 3.1's own arm env. |
| `impairment/cocontraction.py` | Phase 1, mechanism 2 of 4. Antagonist co-activation proportional to agonist drive, plus a tonic floor, as a MyoSuite excitation stage. |
| `data/emg.py`, `analysis/cocontraction_emg.py` | EMG reader, quality audit, all-task normalisation; co-contraction measured per subject. The paper's measure is the elbow co-contraction gain, the slope of triceps on biceps activity: median 0.25 in 14 healthy subjects vs 0.70 in the 7 patients (p = 0.002; `output/emg_audit/cocontraction_task12.csv`). The Falconer–Winter index (CCI 0.40 vs 0.74, p = 0.010) is the second, unused measure in the same table. |
| `impairment/synergy.py` | Phase 1, mechanism 3 of 4. Flexor synergy: shoulder-abduction effort (torque-weighted command) recruits elbow, forearm, wrist and finger flexors; external rotation included, off by default. Shares the coupling stage with co-contraction. |
| `impairment/spasticity.py` | Phase 1, mechanism 4 of 4. Spasticity: delayed TSRT stretch reflex (length + velocity threshold set as a joint angle) on the elbow flexors, as a MyoSuite env-aware stage; parameters still to set from literature. |
| `models/seated.py` | Controller step 2: seated MyoArm (pelvis fixed, trunk joints at L5 with direction-specific torque actuators from Danneskiold-Samsøe 2009 / Pan 2025, head mass to de Leva 1996, optional glass and left arm), same per-subject scaling as the IK. |
| `impairment/strength.py` | Per-muscle strength fitted to measured paretic strength per joint action; the stroke model uses Dewald & Beer 2001's patients (`profile="dewald"`). |
| `controller/posture.py` | Static posture solver: effort + force reserve (Faity 2024) under static equilibrium, coupling deficits in the statics, reserve slack; inner problem convex (dual Newton), posture by SLSQP. |
| `controller/drinking.py` | Pick (measured wrist target) and Drink (task-defined sip: lips on the glass rim) per trial; `DEFICITS` = the core model, `EXTENSIONS["grip"]` = contact grip + grip → wrist coupling (switchable); `run_full` → `output/posture/full_model.csv`. |
| `controller/calibrate.py`, `controller/grasp.py` | Calibrations (healthy grid, co-contraction and synergy gains, Ellis et al. 2007 dual task, grip → wrist gains, friction sensitivity); power grasp of the glass (extension). |
| `analysis/emg_pattern.py`, `analysis/drink_diagnostic.py` | Model vs MHH EMG (stroke / healthy per channel); why the model does not lower the arm at Drink. |
| `envs/` | Dynamic environment (Pick → Drink; Gymnasium): computed muscle control on the posture solver's inner problem; `python -m myohemi.bench run-dynamic <controller.py>`. See `src/myohemi/envs/README.md`. |

**Where the model stands against the data, what is open and what is parked:
[`notes/status.md`](notes/status.md).** **Every decision, with its evidence, is in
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

## Roadmap

**Scope.** A MyoSuite arm whose stroke deficits come from the literature, judged against the MHH
patients' drinking kinematics, and released as a quasi-static and a dynamic test bench for
upper-limb exoskeleton assistance laws. What the model reproduces and what it does not is in
[`docs/MODEL_CARD.md`](docs/MODEL_CARD.md) and in the paper's Results. Read a bench result by measure
(paper §4, "How to read a bench result"): the direction, not the size, of changes in shoulder elevation
and hand height, and only where it survives the uniform-weakness mode (`--synergy linear-uniform`: the
stroke model's own shoulder direction depends on the weakness pattern); the hand's forward position as wrong; the sideways lean, axial trunk rotation, plane of
elevation, elbow, forearm and medial hand position as model behaviour without support in the patients;
muscle-level changes as qualitative. Literature and the evidence behind each step: [`notes/literature_review.md`](notes/literature_review.md).
How stroke is modelled at the neuromusculoskeletal level, in plain terms:
[`notes/modelling_approach.md`](notes/modelling_approach.md).

**The question the paper answers:** do literature-based physiological deficits
(weakness, flexor synergy, co-contraction, spasticity), driven by the same
controller that reproduces healthy reaching, reproduce how chronic hemiparetic patients
actually move — reduced shoulder elevation, trunk compensation, elbow and forearm
patterns — and which deficit matters most?

### Done
- Data audit, preprocessing, marker naming, model-free reference angles (stage 1–3).
- IK on MyoArm, validated against the reference angles (stage 4).
- Weakness mechanisms (`impairment/weakness.py`), MyoSuite-compatible.
- Co-contraction mechanism (`impairment/cocontraction.py`); EMG audited, normalised, and elbow co-contraction measured in the patients.
- Flexor synergy and spasticity mechanisms; weakness fitted to Dewald & Beer 2001's patients.
- Static posture controller calibrated on the healthy subjects; core stroke model (weakness + synergy + co-contraction) run on all trials, with the EMG comparison (`notes/status.md`).

### Step 1 — Deficits, parameterised from the literature
All four as independent, switchable modifiers on MyoSuite's extension points.

| Deficit | Form | Anchor |
|---|---|---|
| Weakness | per-muscle strength fitted so the model's maximal isometric torques per joint action match measured paretic strength; muscle-loss and neural-drive forms kept separate | McCrea, Eng & Hodgson 2003; Beer et al. 1999 (task-dependent) |
| Flexor synergy | shoulder-abductor drive recruits elbow, wrist and finger flexors, growing with abduction effort | Dewald & Beer 2001; Sukal et al. 2007; Ellis et al. 2008 |
| Co-contraction | antagonist activation floor | Kopke et al. 2021 (reproduced the paretic deficit where weakness did not) |
| Spasticity | delayed stretch reflex, threshold = TSRT (joint angle, falls with stretch velocity) | Lance 1980; Levin & Feldman 1994; Calota et al. 2008; SpasticMyoElbow 2024 (reflex machinery) |

The literature cohorts behind these anchors (FMA-UE 17–56/66) are not directly comparable with ours (a 20-point partial FMA); which deficit dominates in our patients is a result to find, not an assumption.

### Step 2 — A controller that reproduces healthy drinking
Something must drive the arm through the task. Use one objective for healthy and
impaired (muscle effort, and the force-reserve cost of Faity et al. 2024, which
predicts trunk compensation under shoulder weakness). Validate it first on the 18
healthy subjects' kinematics (and EMG, if obtained). Use MyoSuite 3.1's
`biomechanics` tools rather than re-implementing them.

### Step 3 — Validation against the patients
Add the deficits; keep the controller fixed; test whether the simulated motion
moves to the stroke data. Per-deficit ablation (which mechanism explains which
feature). Report per subject; with 7 patients, leave-one-subject-out.
- **Kinematics** (have): shoulder elevation, trunk lean, elbow, pronation, timing.
- **EMG** (used): the MHH release includes 12 muscles at 2 kHz (deltoid, biceps,
  triceps, brachioradialis, pronator teres, wrist and finger flexors/extensors). It
  covers 14 of the healthy subjects and all 7 patients and is not synchronised with the
  kinematics, so it is used only as per-subject activation patterns (paper §2.1, §3.4).

**Limits to state up front:** one task; one chronic patient group, scored on a 20-point partial FMA (16–20) that does not map to the standard scale, plus healthy,
so other severities are not validated; the model was developed on
right arms, with one replication on 6 mirrored left-arm patients (decision.md §17); and the size of
its effects depends on the synergy gain (model card).

---

## Paper

**Do not resubmit the rejected manuscript.** The new paper is the stroke-compliant
arm above; the motion-capture pipeline (stages 1–4) is its methods for turning the
MHH data into validation targets. **Target:** *Journal of NeuroEngineering and
Rehabilitation*, *IEEE TNSRE*, or *PLoS Computational Biology*.

The draft is `paper/v2/` (JNER format; compile with `latexmk -pdf main.tex`). An independent verification
(`review_r3/`, 2026-12-21) reproduced the statistics exactly and corrected ten local errors; see
`review_r3/verification_report.md`. The fixes that followed are logged in `review_r3/fix_log.md`;
a second independent check of the compiled paper against `output/` (2026-12-22, about 230 numbers)
found no numeric mismatch and six misleading readings, which were corrected (fix log, Verification).
Still open, for the authors (`paper/v2/UPLOAD.md` §4):
- [ ] Check the authors, affiliations and declarations filled from v1 of the paper (2026-12-23).
- [ ] Code repository: https://github.com/abdulmaajidaga/myohemi (in the paper). Still to do: licence, release DOI, processed-data Zenodo DOI.
- [ ] The `[AUTHORS: ...]` notes: healthy subjects' ages and sexes, archiving the left-arm analysis plan,
      Prange et al. 2009 full text, the licence.
- [ ] Submission as a JNER Research article: corresponding author, STROBE checklist, cover letter; the
      journal recommends person-first language (`paper/v2/UPLOAD.md` §4).

The old manuscript's problems are listed above; its trunk-IK development log
(`git show 0c1da27:paper/trunk_ik_development_log.md`) could still become a short
technical note, but it is out of scope.

---

## Install

```bash
conda create -n myohemi python=3.11 && conda activate myohemi
pip install -e .
```

MyoSuite is a **dependency** (>= 3.1), not a fork, and nothing is vendored. The
arm is MyoSuite's upstream model package `myo_sim` (`myoarm_r`, pinned to 0.2.5),
loaded and edited in code by `src/myohemi/models/myoarm.py`: names unsuffixed, the
trunk put on a movable base for the IK. Marker sites, per-subject scaling and the
relaxed elbow limit are applied at load time. (MyoSuite also bundles an older copy
of the arm as a fallback; it is not used, see `notes/decision.md` §7.)

> The old `MyoSuite` conda env (Python 3.9 / myosuite 2.11.6) is kept frozen so
> the submitted manuscript's numbers stay reproducible. New work uses `myohemi`.

## Run

```bash
python -m myohemi.data.audit                     # stage 1 -> output/audit/
python -m myohemi.kinematics.landmark_angles     # stage 3 -> output/angles/
python -m myohemi.kinematics.ik                  # stage 4 -> output/ik4/  (~4 min)
python -m myohemi.analysis.validate_ik           # IK vs stage 3 -> output/ik4/validation.csv
python -m myohemi.viz.replay S16_12_1            # -> output/renders/S16_12_1.mp4
python -m myohemi.viz.replay S16_12_1 --live     # MuJoCo viewer on the desktop
```

`python -m myohemi.kinematics.ik --subjects S16 03` runs selected subjects
(their report goes to `ik_report_subset.csv`, so the full `ik_report.csv` is kept).
`--no-trunk-from-plate --no-free-girdle` reproduces the single global fit with
MyoSuite's full shoulder rhythm, for comparison.

## Reproducing the paper

After the stage 1-4 commands above (times on 16 cores):

```bash
python -m myohemi.kinematics.ik_left                        # left arms, mirrored, ~3 min
python -c "from myohemi.controller.drinking import run_full; run_full()"   # -> output/posture/full_model.csv, ~1.5 h
python -m myohemi.analysis.left_replication                 # left-arm replication, ~1.5 h (--stats-only: seconds)
python -m myohemi.analysis.paper_stats                      # -> output/paper/paper_stats.csv
python -m myohemi.analysis.stats_tables                     # rows of Tables 2, S2, S3 (\input by the paper)
python -m myohemi.analysis.synergy_gain_uncertainty         # synergy gain, measurement uncertainty
python -m myohemi.analysis.synergy_excess_matched           # synergy gain, excess-matched (and with --left)
python -m myohemi.viz.paper_figs                            # figures, tables, paper/v2/numbers.md
cd paper/v2 && latexmk -pdf main.tex && latexmk -pdf additional_file_1.tex
python paper/v2/tools/make_additional_file_2.py           # Additional file 2 (source data ZIP) -> paper/v2/upload/
python paper/v2/tools/make_decision_log_pdf.py            # decision log as PDF (repository readers; not uploaded)
python paper/v2/tools/make_sn_manuscript.py               # submission manuscript (Springer Nature template)
```

These overwrite the committed results. A rerun from the raw files on 2026-12-18 changed no number at the
paper's precision (`notes/audit_reproduction_2026-12-18.md`). The other results name their output file in
the paper text.

The robustness analyses of the paper (review R3, decision.md §18; all outside the core model, which they
reproduce exactly). Times measured on 2026-12-22 on 8 cores / 16 threads with other jobs running, given as
wall time × workers; a Drink solve takes about 7–14 min of one worker. The solve drivers write a run store
(`*_runs.jsonl`) and resume from it when restarted; `analyse` only reads it (seconds).

```bash
export OMP_NUM_THREADS=1
python -m myohemi.analysis.specification_curve run --jobs 10      # 1157 solves, ≈ 80 worker-hours
python -m myohemi.analysis.specification_curve analyse            # -> specification_curve*.csv
python -m myohemi.viz.spec_curve_fig                              # -> paper/v2/figures/fig9_specification_curve.pdf
python -m myohemi.analysis.prediction_interval run --jobs 5       # 24 draws × 7 patients, ≈ 25 worker-hours
python -m myohemi.analysis.prediction_interval analyse            # -> prediction_interval*.csv
python -m myohemi.analysis.review_r3.branch_check                 # 13 min × 3 workers
python -m myohemi.analysis.baselines_skill run --jobs 1           # uniform weakness, 2.4 h × 1 worker
python -m myohemi.analysis.baselines_skill analyse                # -> baselines_summary.csv, skill_scores.csv
python -m myohemi.analysis.baselines_skill dewald_check           # -> baselines_dewald_test.csv
python -m myohemi.analysis.lean_mechanism run --jobs 3            # 5 sensitivities, ≈ 14 worker-hours
python -m myohemi.analysis.lean_mechanism analyse                 # -> sensitivity_runs.csv, sensitivity_summary.csv
python -m myohemi.analysis.certify_optima --jobs 3                # 67 min × 3 workers
python -m myohemi.analysis.check_pick_elbow --fixed-trunk --healthy-first   # 12 min
python -m myohemi.analysis.dewald_free_test                       # 21 s
python -m myohemi.analysis.gain_dependence                        # 20 s (reads the specification curve)
python -m myohemi.analysis.primary_gap_stats                      # 3 s
python -m myohemi.analysis.stats_tables                           # also writes Table 4's rows
```

## Using the test bench

The bench scores an exoskeleton assistance law on the simulated stroke (and healthy) arm. It is
quasi-static: at Pick and at the Drink sip, the patient model chooses its posture and muscle drive
again under your torques, and the result is compared with the same model without assistance.

```bash
python -m myohemi.kinematics.ik            # once after cloning: per-trial IK results (not in git), ~4 min
python -m myohemi.bench run my_controllers/my_law.py --quick     # smoke test, 2 solves -> output/bench/<NAME>_quick/
python -m myohemi.bench run src/myohemi/bench/controllers/gravity50.py --phases drink --out gravity50_drink   # --out keeps the committed reference run
python -m myohemi.bench run my_controllers/my_law.py --groups stroke healthy --jobs 6
```

A controller is a Python file that defines `assist(P, x) -> {joint: N m}` (or `make_assist()`),
plus optional `NAME` and `DESCRIPTION`. A solve takes minutes, and baselines are cached per code
version. How to write a controller, run it and read `scorecard.csv` / `summary.md`:
[`docs/BENCH_GUIDE.md`](docs/BENCH_GUIDE.md). What the model does and does not reproduce, and how
to interpret results: [`docs/MODEL_CARD.md`](docs/MODEL_CARD.md).

## Tests

```bash
python -m unittest discover tests     # or, after pip install -e .[dev]: pytest tests
```

About 42 s with `OMP_NUM_THREADS=1` (without it BLAS oversubscribes); `MYOHEMI_SLOW=1` adds the
posture solver's trunk-compensation check, about 3 min in all (measured 2026-12-21). Covers the model (behaves exactly like upstream myo_sim), the cohort, the lab frame,
the marker-name rules, the model-free angles and the IK on subject S16. Tests that
need `data/kinematic/` are skipped without it.

## Layout

```
src/myohemi/        installable package
  data/             audit.py (stage 1), preprocess.py (stage 2: names, ELB_M rebuild)
  kinematics/       functional.py (SCoRE/SARA), landmark_angles.py (stage 3), ik.py (stage 4)
  models/           myoarm.py: myo_sim MyoArm (pinned), loaded in code + trunk base for the IK; per-subject scaling
                    seated.py: seated model for the controller
  controller/       posture.py (static posture solver), drinking.py (Pick/Drink per trial, run_full),
                    calibrate.py (healthy calibration, deficit gains), effort.py, grasp.py (extension)
  analysis/         validate_ik.py, paper_stats.py (paper tables), left_replication.py, synergy_*.py,
                    bench_validation_*.py (Ellis 2017, Prange 2009), check_*.py, dynamic_checks.py, ...
  viz/              replay.py (render IK motion on MyoArm)
  utils/            config loader
  impairment/       weakness.py, cocontraction.py (MyoSuite excitation stages)
  bench/            assist.py: exoskeleton assistance laws tau(q) for Posture(assist=...); demo.py
                    runner.py: `python -m myohemi.bench run <controller.py>` -> output/bench/<NAME>/
                    controllers/: none, gravity50, gravity100, elbow_extension_assist
  envs/             dynamic environment (Pick -> Drink, Gymnasium); see envs/README.md
config/             settings.yaml, paths relative to repo root
tests/              unittest regression tests
notes/              decision.md — every pipeline decision and its evidence
paper/              v2/: current manuscript; main.tex: rejected trunk-IK manuscript
data/               source mocap (gitignored) + phase_indices/ (tracked)
output/             generated results; small tables tracked, per-frame files not
```

## Getting the data

The raw data are not in this repository. They are the MHH (Hannover Medical School) part of the
U-Limb dataset (Averta et al., 2021, GigaScience 10(6)), on Harvard Dataverse:
[doi:10.7910/DVN/FU3QZ9](https://doi.org/10.7910/DVN/FU3QZ9).
[AUTHORS: confirm which Dataverse files hold the MHH kinematics and EMG CSVs used here, and whether they
need any conversion to the layout below.]

Expected layout (paths in `config/settings.yaml`):

```
data/kinematic/healthy/<subject>_<task>_<trial>.csv     e.g. 01_12_1.csv; 52 right-arm drinking trials (task 12)
data/kinematic/stroke/S<n>_<task>_<trial>.csv           e.g. S16_12_1.csv; 24 right-arm trials, 9 patients
data/emg/{healthy,stroke}/<subject>_<task>_<trial>.csv  2 kHz EMG, 12 muscles (data/emg.py)
data/Patients_details_MHH_extended.docx                 patient details (FMA, age, time since stroke)
data/phase_indices/*.json                               hand-labelled Pick/Drink/Place frames (tracked in git)
```

Set aside (not read by the core pipeline; kept in subfolders so the top level is the cohort):

- `data/kinematic/stroke/don't focus rn/`: the left-arm stroke trials (`dl = right, tl = left`,
  `dl = left, tl = left`; `dl`/`tl` = dominant/tested limb), used only, mirrored, by the left-arm
  replication (`kinematics/ik_left.py`), and the right-arm trials of left-dominant patients
  (`dl = left, tl = right`);
- `data/kinematic/healthy/tl = left/`: left-arm healthy trials;
- `corrupted …/` and `outlier/` folders: right-arm trials with damaged or implausible marker data
  (`notes/decision.md`).

S5 and S14 (childhood and perinatal strokes) are top-level but excluded from the cohort by
`data/audit.COHORT_EXCLUDED`; use `audit.in_cohort`. `analysis/neck_parameters.py` (the derivation of
the neck constants already in `models/seated.py`) also reads third-party neck data
(`data/neck stiffness/`, `data/neck_model/`; sources in its header); nothing else needs them.
Without `data/`, the tests that need it are skipped and the rest pass.

## A note on the data

`data/kinematic/{healthy,stroke}` is 82 MB of source motion capture and is the
only irreplaceable asset here, together with `data/phase_indices/`: the
hand-clicked Pick / Drink / Place frames for each trial, which no code can
regenerate (they are tracked in git; the mocap is not). Keep an independent backup
of `data/`.
