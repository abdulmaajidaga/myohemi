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

- **`output/originals/` is the broken baseline, not the method.** Its MOT files
  have `elbow_flexion` std = 0.000 (frozen elbow). The weighted method's output is
  `output/neutral_start/`. Comparing against the wrong one makes a working build
  look like a regression.

- **`TR_DAMPING` (argv[5]) is dead code.** The trunk is pinned before the arm
  solve, so its damping weight never enters the optimisation. Kept only as a
  positional placeholder.

- **Config keys are mostly dead.** Only `mujoco_arm_model`, `data_healthy`,
  `data_stroke`, `output_originals_trc`, `output_originals_mot` and `output_dir`
  are read by code. Phase indices are hardcoded in `scripts/`, not read from config.

- **Cohort size: 9 stroke patients, 18 healthy subjects.** The 24/49 figures in
  the manuscript are trial counts. Never quote them as participants.

## Verifying a change to the IK
Re-run the reference trial and diff against `output/neutral_start/`:

```bash
python -m myohemi.kinematics.ik_clean \
  src/myohemi/models/myo_sim/arm/myoarm_trunk.xml \
  output/originals/stroke/trc/S5_12_1.trc /tmp/check.mot
```

Expect `[CS plate] S5_12_1: range [-0.9, 5.0]°` and `FINAL_MEAN_ERROR: 26.1790`.
A correct build is bit-identical to the reference across all 40 joint columns.
