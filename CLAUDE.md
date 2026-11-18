# CLAUDE.md

## Read README.md first
It holds the project description, current state, the known problems with the
rejected manuscript, and the platform/paper roadmaps. Do not duplicate it here.

## Environment
Use `/home/abdul/miniconda3/envs/myohemi/bin/python` (Python 3.11, myosuite 3.1.0,
mujoco 3.17). The `MyoSuite` env (3.9 / myosuite 2.11.6) is frozen for manuscript
reproducibility — do not install into it or upgrade it.

## Non-obvious things that will bite you

- **`_Sim` in `kinematics/ik_clean.py` must call `mujoco.mj_forward`.** MyoSuite's
  `SimScene` (removed in 3.x) did this implicitly. Without it `data.site_xpos` is
  all zeros and marker scaling silently collapses to a zero scale factor — the
  pipeline "runs" and produces garbage rather than failing.

- **Every output made before 2026-11-18 is stale.** `convert_csv2trc.py` averaged
  `SA_1, SA_3, SA_3` for shoulder Z (SA_2 missing), putting V_Shoulder 5–14 mm too
  high. All TRC/MOT files, result tables and manuscript figures from before the fix
  inherit it. `output/` was cleared on that date; regenerate from `data/` (there
  is no batch runner yet — see README "Run the IK on one trial").

- **The trunk prescription finds the raw CSV by path.** `_load_cs_tilt` derives
  the group from the TRC's grandparent folder (`<anything>/<group>/trc/<trial>.trc`)
  and reads `data/kinematic/<group>/<trial>.csv`. Any other layout or trial name
  prints `[CS plate] no CSV found` and the trunk silently stays at zero — the run
  still "succeeds" with a lower-quality result. Always check for that line.

- **`ik_clean.py` argv[5] is an ignored slot.** It used to set the trunk damping
  weight, but the trunk column is masked out of the Jacobian, so it never
  mattered. `TRUNK_DAMPING` must stay non-zero or the normal-equation matrix goes
  singular.

- **`data/phase_indices/*.json` are hand-labelled and irreplaceable.** Pick, Drink,
  Place frame per trial, clicked in the old `phase_selector.py`. They are the one
  tracked thing under `data/`. Only the 77 included trials have labels.

- **Cohort size: 9 stroke patients, 18 healthy subjects.** The 24/49 figures in
  the manuscript are trial counts. Never quote them as participants.

## Verifying a change to the IK
Rebuild the reference trial from source and check its hash (needs only `data/`):

```bash
mkdir -p /tmp/check/stroke/trc
python src/myohemi/data/convert_csv2trc.py \
  data/kinematic/stroke/S5_12_1.csv /tmp/check/stroke/trc/S5_12_1.trc
python -m myohemi.kinematics.ik_clean \
  src/myohemi/models/myo_sim/arm/myoarm_trunk.xml \
  /tmp/check/stroke/trc/S5_12_1.trc /tmp/check/S5_12_1.mot
sha256sum /tmp/check/S5_12_1.mot
```

Expect `[CS plate] S5_12_1: range [-0.9, 5.0]°`, `FINAL_MEAN_ERROR: 23.5328`, and
sha256 `482342e26b7d4807995a16adcac5a5511229995786c3d1d9cda4e099d8cbf325` (in the
`myohemi` env). Before the shoulder-Z fix it was 26.1790 — do not compare against that.
