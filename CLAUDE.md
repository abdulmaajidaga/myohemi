# CLAUDE.md

## Pipeline decisions
`notes/decision.md` records every choice from the raw CSVs to the IK (lab frame,
marker naming, ELB_M, shoulder centre, model, solver) with its evidence. Read it
before changing any stage, and add to it when a decision changes.

## Read README.md first
It holds the project description, current state, the problems with the rejected
manuscript, and the platform/paper roadmaps. Do not duplicate it here.

## Environment
Use `/home/abdul/miniconda3/envs/myohemi/bin/python` (Python 3.11, myosuite 3.1.0,
mujoco 3.17). The `MyoSuite` env (3.9 / myosuite 2.11.6) is frozen for manuscript
reproducibility — do not install into it or upgrade it. Rendering works with
`MUJOCO_GL=glfw` (desktop) or `osmesa`; EGL does not.

## Non-obvious things that will bite you

- **The lab frame is Z-up** (Vicon default): X = subject's right -> left,
  -Y = anterior. The old pipeline assumed Y up; anything copied from git history
  before 2026-11-18 inherits that error.

- **Right arms only.** The used trials are the top-level CSVs; all 30 left-arm
  trials are in set-aside folders and need mirroring before use.

- **Marker names are assigned by position, never trusted as released.**
  `preprocess.assign_acromion_by_position` (SA_2/SA_3 swapped in 5 trials) and
  `assign_forearm_by_position` (RU names mirrored in every right-arm trial).
  Anything reading raw markers for anatomy must call both first.

- **ELB_M is not used by the IK** (gaps in 65/76 trials). It is rebuilt by rigid
  body only for the model-free stage-3 angles, and used rebuilt in every frame:
  mixing measured and rebuilt frames puts steps into the forearm angle.

- **Trunk angles are relative to rest** (frames before the Pick label). Absolute
  trunk posture is not measurable: there are no thorax landmarks, and the chest
  plate sits 2–42° off vertical depending on the subject.

- **The arm is MyoSuite's upstream `myo_sim` MyoArm (`myoarm_r`, pinned 0.2.5),
  loaded in code by `models/myoarm.py`; nothing is vendored.** Do not use the arm
  bundled inside MyoSuite (`envs/myo/assets/arm`): it is the legacy fallback, and 16
  muscles' paths differ (notes/decision.md §7). Load-time edits only: `_r` stripped
  from body/joint names, the IK trunk base added; marker sites, per-subject scaling
  and the 150° elbow limit in `kinematics/ik.build_model`; scaling is a similarity
  (sites, wrap surfaces, collision shapes and meshes all scale) and muscle length
  ranges are rescaled with it (OpenSim rule); peak forces, masses and inertias are
  NOT scaled (no body mass in the data). The chest plate sits on
  the `chest` body (the legacy model's `thorax`). A test checks the arm behaves
  exactly like upstream.

- **The IK frees the two sternoclavicular joints** from MyoArm's shoulder rhythm
  and takes the trunk from the chest plate alone. With the full rhythm and a
  single global fit, shoulder-girdle motion became fake trunk lean. The old
  behaviour: `--no-trunk-from-plate --no-free-girdle`.

- **Wrist and fingers are pinned at 0.** No marker is on the hand; freed, the
  solver bends the wrist to its limits to hide marker error.

- **`data/phase_indices/*.json` are hand-labelled and irreplaceable.** Pick,
  Drink, Place frame per trial. They are the one tracked thing under `data/`.

- **The MHH "FMA-UE" 16–20 is out of 20, not 66** (FMA Part C hand + 3 arm
  items; `data/Patients_details_MHH_extended.docx`). Never call the patients
  "severe" or compare the score with 66-point cohorts.

- **Cohort size: 7 stroke patients, 18 healthy subjects.** S5 and S14 (strokes
  in childhood / at birth) are excluded by `data/audit.COHORT_EXCLUDED` although
  their trials are top-level; use `audit.in_cohort`, never `folder == ""`. The
  dataset holds 9 right-arm patients in the top folder; the 24/49 figures in
  the manuscript are trial counts. Never quote them as participants.

## Verifying a change
`OMP_NUM_THREADS=1 python -m unittest discover tests` (~46 s on an idle machine,
measured 2026-12-22 with 171 tests; 173 s with `MYOHEMI_SLOW=1` (2026-12-21), which adds the posture
solver's trunk-compensation check; without the thread limit BLAS oversubscribes). For anything touching the IK, rerun
`python -m myohemi.kinematics.ik` (~4 min) and `python -m myohemi.analysis.validate_ik`,
and compare `output/ik4/ik_report.csv` and `validation.csv` with the committed
versions across all trials, not just one. Current reference: marker RMS 5.2 mm
healthy / 4.4 mm stroke (subject means, 70 trials); agreement with stage 3, mean r of
subject means, 0.98–1.00 trunk and elbow, shoulder elevation 0.98 healthy / 0.95 stroke
(paper Table 1).
