# myohemi

A hemiparetic musculoskeletal simulation benchmark for post-stroke upper-limb control.

Stroke survivors compensate for reduced arm range of motion by leaning the trunk.
This project recovers that compensation from sparse clinical motion capture, and is
being built toward an environment where external controllers can be tested against a
hemiparetic arm at a chosen impairment severity.

## Status

| Component | State |
|---|---|
| `kinematics/` | Working. Two-step weighted IK: SVD trunk prescription + 2-tier damped-least-squares arm solve. |
| `models/` | `myoarm_trunk.xml` — MyoSuite's MyoArm with a sagittal `trunk_forward_lean` DOF added (40 DoF, 63 muscles). |
| `impairment/` | **Empty — the core contribution still to build.** See its README. |
| `envs/` | **Empty.** Gymnasium env with FMA as the difficulty knob. |
| `paper/` | Manuscript, rejected from J Biomech; being reworked. |

## Install

```bash
conda create -n myohemi python=3.11 && conda activate myohemi
pip install -e ".[analysis]"
```

MyoSuite is a **dependency** (>=3.1), not a fork. Nothing here vendors its source.

## Run the IK on one trial

```bash
python -m myohemi.kinematics.ik_clean \
    src/myohemi/models/myo_sim/arm/myoarm_trunk.xml \
    <input.trc> <output.mot>
```

Positional args 4-7 are `max_iters`, `TR_DAMPING` (inert — the trunk is prescribed,
not solved), `SC_DAMPING` (default 0.20), and `nosvd` to disable trunk prescription.

## Known issues carried over

- **Cohort counts in the manuscript are trials, not participants.** The paper says 24
  stroke / 49 healthy; the data has **9 unique stroke patients** and 18 healthy
  subjects. Every group statistic needs mixed-effects re-analysis with subject as a
  random effect. See `notes/limitations.md`.
- `data/` is a symlink to local motion capture, is gitignored, and **has no backup**.

## Layout

```
src/myohemi/      installable package (models, kinematics, data, utils, impairment, envs)
scripts/          experiment drivers, figure generation, validation
config/           settings.yaml — all paths relative to repo root
paper/            manuscript + figures + the trunk-IK development log
notes/            Obsidian research vault
data/ output/     gitignored
```
