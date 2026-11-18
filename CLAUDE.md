# CLAUDE.md

## Pipeline decisions
`notes/decision.md` records every choice from the raw CSVs to the IK (lab frame,
marker naming, ELB_M, shoulder centre, model, solver) with its evidence. Read it
before changing any stage, and add to it when a decision changes.

## Read README.md first
It holds the project description, current state, the known problems with the
rejected manuscript, and the platform/paper roadmaps. Do not duplicate it here.

## Environment
Use `/home/abdul/miniconda3/envs/myohemi/bin/python` (Python 3.11, myosuite 3.1.0,
mujoco 3.17). The `MyoSuite` env (3.9 / myosuite 2.11.6) is frozen for manuscript
reproducibility — do not install into it or upgrade it.

## Non-obvious things that will bite you

- **The lab frame is Z-up** (Vicon default): X = subject's right -> left, -Y =
  anterior. `ik_clean.py` and `cs_plate.py` predate this finding and assume Y up;
  they are being replaced stage by stage (`data/audit.py` -> `data/preprocess.py`
  -> ...). Do not build anything new on them.

- **`_Sim` in `kinematics/ik_clean.py` must call `mujoco.mj_forward`.** MyoSuite's
  `SimScene` (removed in 3.x) did this implicitly. Without it `data.site_xpos` is
  all zeros and marker scaling silently collapses to a zero scale factor — the
  pipeline "runs" and produces garbage rather than failing.

- **Every output made before 2026-11-18 is stale.** `convert_csv2trc.py` averaged
  `SA_1, SA_3, SA_3` for shoulder Z (SA_2 missing), putting V_Shoulder 5–14 mm too
  high. All TRC/MOT files, result tables and manuscript figures from before the fix
  inherit it. `output/` was cleared on that date; regenerate it from `data/` with
  `python -m myohemi.kinematics.batch` (all trials -> `output/ik/`, ~7 min).

- **The trunk prescription needs the raw CSV.** `run_ik(..., csv_path=)` takes it
  directly (the batch runner does this). Without it — always, on the CLI — the CSV
  is inferred from the TRC's `<group>/trc/<trial>.trc` layout. Either way, a missing
  CSV prints `[CS plate] no CSV found` and the trunk silently stays at zero while
  the run still "succeeds". `run_ik` returns `cs_trunk`; check it.

- **`ik_clean.py` argv[5] is an ignored slot.** It used to set the trunk damping
  weight, but the trunk column is masked out of the Jacobian, so it never
  mattered. `TRUNK_DAMPING` must stay non-zero or the normal-equation matrix goes
  singular.

- **Wrist and fingers are unobservable — keep them pinned.** The MHH marker set
  has nothing on the hand (`H_1–6` are an upper-arm cluster, `RU_1–4` forearm,
  `WRA`/`WRB` a distal-forearm wrist bar). `WRIST_HAND_JOINTS` in `ik_clean.py`
  pins the 22 wrist/finger DOFs at 0, and `V_Vector` (data point = `WRB`) sits on
  the radius, not the hand. Unpinning them lets the solver bend the wrist to its
  limits to hide marker error, and the fingers take random multistart values.

- **Alignment keeps lab vertical vertical (`alignment="upright"`).** The original
  `"arm"` alignment rotated each trial so the frame-0 upper arm hung straight down.
  The task starts with the hand on the table, so that tilted gravity by ~65° (up to
  88°), reported shoulder angles relative to the start pose, and parked every trial
  at the `shoulder_elv = 0` singularity where the solver then got stuck. The
  wrist's largest excursion from rest is towards the MOUTH (posterior); anterior is
  its reverse — getting that sign wrong puts the arm 60–80° behind the body.

- **Joint ranges must match MyoSuite 3.1's MyoArm.** `myoarm_body.xml` may differ
  from `myosuite/envs/myo/assets/arm/assets/myoarm_body.xml` only by added marker
  sites. Widened ranges were found and reverted on 2026-11-18.

- **`data/phase_indices/*.json` are hand-labelled and irreplaceable.** Pick, Drink,
  Place frame per trial, clicked in the old `phase_selector.py`. They are the one
  tracked thing under `data/`. Only the 77 included trials have labels.

- **Cohort size: 9 stroke patients, 18 healthy subjects.** The 24/49 figures in
  the manuscript are trial counts. Never quote them as participants.

## Verifying a change to the IK
`python -m unittest discover tests` does this (~30 s), and checks per-marker
residuals and the pinned joints too. Then rerun the batch and compare
`output/ik/ik_report.csv` across all trials, not just the reference. By hand:

```bash
mkdir -p /tmp/check/stroke/trc
python src/myohemi/data/convert_csv2trc.py \
  data/kinematic/stroke/S5_12_1.csv /tmp/check/stroke/trc/S5_12_1.trc
python -m myohemi.kinematics.ik_clean \
  src/myohemi/models/myo_sim/arm/myoarm_trunk.xml \
  /tmp/check/stroke/trc/S5_12_1.trc /tmp/check/S5_12_1.mot
sha256sum /tmp/check/S5_12_1.mot
```

Expect `[CS plate] S5_12_1: range [-0.9, 5.0]°`, `FINAL_MEAN_ERROR: 23.5802`, and
sha256 `1da4b2133a33bed4045eefe9336162fd1ce879424486a31047c4c2435c7c6773`
(`REF_*` in `tests/test_pipeline.py` — update both together, in the `myohemi` env).

The original (manuscript) method must stay reproducible for the fair-baseline
comparison: `run_ik(..., scaling="arm", recover=False, anchor_shoulder=False,
alignment="arm")` / `batch --original` gives 37.7313 mm, sha256 `9e538e17...`
(`ORIGINAL_SHA256`). Earlier reference values, so you do not compare against a
stale one: 26.1790 (before the shoulder-Z fix), 23.5328 (before stock joint ranges
and the wrist pin; that value was low because the wrist absorbed marker error).
