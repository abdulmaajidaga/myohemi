# Test-bench guide: scoring an exoskeleton controller on the simulated stroke arm

This guide is for people who have an assistance law for an arm exoskeleton and want to know
how it might change a stroke-like arm in a seated drinking task. It assumes Python and basic
biomechanics, and no knowledge of this codebase.

**Read [`MODEL_CARD.md`](MODEL_CARD.md) as well.** It is the authoritative statement of what the
patient model reproduces, where it fails and how far the bench is validated. If this guide and
the model card disagree, the model card is right, and [`notes/decision.md`](../notes/decision.md)
outranks both.

---

## 1. What the bench does

The bench is **quasi-static**: it computes static postures, not motion. You supply an assistance
law, which gives joint torques as a function of posture. For each trial and task posture, the
simulated patient (a seated MyoSuite MyoArm with a posture solver as its "brain") then chooses
its posture and muscle drive again with your assistance applied. It minimises the same
effort + force-reserve cost under static equilibrium. Every assisted solve is compared with the
**same model on the same trial without assistance** (the baseline). Two models are available:
**stroke** (Dewald & Beer 2001 weakness profile, linear flexor synergy, normal elbow
co-contraction) and **healthy** (co-contraction only). There are two task postures:

- **Pick**: the hand reaches the subject's **measured** wrist position at the labelled Pick frame,
  with the glass upright (no glass mass on the hand yet, no neck joint). The target already holds
  the patients' own strategy, so Pick tests little (model card §3).
- **Drink**: a **task-defined sip**. The lowest rim point of a tilted 0.25 kg glass must touch
  the lips, the neck is free and the wrist is held at neutral. The model chooses between lifting
  the glass, bowing the head and leaning. This is the real test.

The validation data are the MHH drinking trials (U-Limb dataset): 7 stroke patients and
18 healthy subjects, right arms. The bench prints their measured values next to the model's as a
reference. The model was never fitted to the patients.

## 2. Install and runtime

```bash
conda create -n myohemi python=3.11 && conda activate myohemi
pip install -e .
```

The bench reads the source motion capture under `data/kinematic/` (local only, see README
"Data") and the per-trial IK results `output/ik4/<group>/<trial>.csv`. **The per-trial IK results
are not in git** (only `output/ik4/ik_report.csv` is): after cloning, write them once with

```bash
python -m myohemi.kinematics.ik        # stage 4 -> output/ik4/stroke/, output/ik4/healthy/ (~4 min)
```

If an input is missing, the bench stops before any solve with one line naming the first missing
file. Before a long run, set `OMP_NUM_THREADS=1` (the workers also limit BLAS to one thread each).

**First run: `--quick`.** Before anything else, check that the bench works on your machine and
that your controller loads and runs:

```bash
OMP_NUM_THREADS=1 python -m myohemi.bench run src/myohemi/bench/controllers/gravity50.py --quick
OMP_NUM_THREADS=1 python -m myohemi.bench run my_controllers/my_law.py --quick
```

`--quick` solves one configuration: the first stroke patient in cohort order (S11), first trial,
Drink only, linear synergy, i.e. one baseline and one assisted solve (the two run in parallel). It
writes `output/bench/<NAME>_quick/`, and its `summary.md` starts with **"QUICK CHECK — not a
result; run without --quick for the scorecard"**: one trial says nothing about an effect, it only
shows that the controller loads, passes the input checks, solves and changes the solution. The
measured-reference columns show only that patient (healthy "–"). With a cold baseline cache,
`gravity50 --quick` took **4 min 27 s** of wall time on the development machine (baseline solve
266 s and assisted solve 104 s, in parallel; the numbers equal S11's row of the committed
`gravity50` run). With the baseline cached (a second controller) only the assisted solve runs. `--quick` refuses `--groups`, `--phases`, `--trials`
and `--synergy`; `--jobs` and `--out` (then `<out>_quick`) still apply.

**Runtime.** One solve is a multi-start optimisation: 6 starts at Pick, 12 at Drink. In the
committed `gravity50` run, one Drink solve took **1–4 minutes on one core** (63–240 s). Each
configuration (group × trial × phase × synergy mode) needs a baseline solve and an assisted solve:

| Run | Configurations | Solves (cold cache) |
|---|---|---|
| stroke, Drink, first trial per subject (default `--trials first`) | 7 | 14 |
| stroke, Pick + Drink, first trials (the default run) | 14 | 28 |
| stroke + healthy, Pick + Drink, first trials | 50 | 100 |
| stroke + healthy, Pick + Drink, `--trials all` (18 + 52 trials) | 140 | 280 |

Divide by `--jobs` (default 3) for the rough wall time. Start with first trials. Use
`--trials all` only once a law is worth the hours.

**Baseline cache.** Baselines are stored in `output/bench/_cache/<code version>/` and reused by
every later controller run. The code version is a content hash of the patient-model code: every
`.py` file under `src/myohemi` except `bench/controllers/`, `analysis/` and `viz/`, plus
`config/settings.yaml`. **Caches of other versions are deleted at the start of each run.** So:

- Writing or editing a controller (anywhere, including `src/myohemi/bench/controllers/`) keeps the
  cache. Commits that touch only docs, notes, outputs or analysis scripts keep it too.
- Changing the patient model (solver, deficits, model code) or the path config invalidates it,
  as it must: those baselines would no longer be the same patient.

## 3. Writing a controller

### File format

A controller is a plain Python file that defines:

| Name | Required | Meaning |
|---|---|---|
| `assist` | one of the two | A callable `assist(P, x) -> {joint name: torque}`, or `None` for no assistance. |
| `make_assist()` | one of the two | A factory that returns such a callable (or `None`). It takes precedence over `assist`. |
| `NAME` | optional | A string, used as the default output folder `output/bench/<NAME>/`. Defaults to the file name. |
| `DESCRIPTION` | optional | A string, printed at the top of `summary.md`. |

The runner loads the file with `bench.runner.load_controller(path)`: once in the main process
(for the checks below) and once per worker process. The file's directory is not put on
`sys.path`, so import only installed packages (`numpy`, `myohemi`, ...), not sibling files.
Module-level code runs once in every process.

**Checks.** Before any solve, the runner loads the file and calls the law once on a probe posture
of every requested phase (the first start of that phase's start grid, reference arm). Every call,
there and inside the solves, is checked: the law must return a `dict` of joint name → one finite
real number (Python or NumPy scalar), on allowed joints (below). A file that cannot be loaded,
lacks `assist`/`make_assist`, or whose law fails these checks or raises stops the run with one
line, `bench: controller error: <file>: <problem> [<phase>]`, before the pool starts or the cache
is touched. A law that passes the probe but fails at a posture the solver visits later fails
**that solve only**: the solve is recorded as failed with the same message (`error` column, and
"FAILED (controller error)" or "FAILED (assistance on a joint not present / not driven)" in the
warnings); the other solves go on.

### The law: `assist(P, x) -> {joint: N m}`

- **`x`**: the posture's independent coordinates in **radians**, in the order of `P.names`.
  Use `x[P.names.index("shoulder_elv")]`.
- **`P`**: the `controller.posture.Posture` being solved. Useful attributes:

| Attribute | What it gives |
|---|---|
| `P.names` | Tuple of the independent coordinates. Pick: `trunk_forward_lean, trunk_lateral_lean, trunk_axial_rotation, elv_angle, shoulder_elv, shoulder_rot, elbow_flexion, pro_sup, flexion, deviation`. Drink: the same plus `neck_flexion` (after `pro_sup`). |
| `P.m`, `P.d` | MuJoCo `MjModel` and `MjData`. When your law is called, `P.d` holds posture `x` after `mj_forward` with zero muscle activation, so `P.d.qpos`, `P.d.xpos`, `P.d.qfrc_bias` and so on are valid. |
| `P.d.qfrc_bias` | At zero velocity, the gravity generalised force on every DOF: the load the actuators must hold. |
| `P.G(x)` | `(nv, len(P.names))` map from the independent coordinates to all DOF velocities (it includes the shoulder-rhythm couplings). `P.G(x).T @ P.d.qfrc_bias` is the gravity moment about each independent coordinate. |
| `P.qadr`, `P.dadr` | qpos and dof addresses of the coordinates in `P.names`. |
| `P.lo`, `P.hi` | Coordinate bounds (rad). Held coordinates have `lo == hi`. |
| `P.contacts` | Empty in the core model (the glass is a point mass). Non-empty only with the grip extension. |

There is no phase argument. `"neck_flexion" in P.names` is True at Drink and False at Pick.

**Allowed joints** (checked by `Posture.assist_dof`):

- The independent coordinates in `P.names`, including held ones (the wrist at Drink: its
  equilibrium is kept, so a torque there changes the wrist muscles' load).
- The dependent shoulder-rhythm joints whose driver is independent: `sternoclavicular_r2`,
  `sternoclavicular_r3`, `unrotscap_r2`, `unrotscap_r3`, `acromioclavicular_r1/_r2/_r3` and
  `unrothum_r1/_r2/_r3` (driven by `shoulder_elv`), and `shoulder1_r2` (driven by `elv_angle`).
  Their torque `t` reaches the equilibrium as `t · dq_dep/dq_ind` on the driving coordinate.
  It is not an extra degree of freedom. (The `_r1`/`_r2`/`_r3` suffixes are MyoArm's rotation
  axes, not a side marker.)
- **Not allowed:** pinned joints (the fingers), because the lock would absorb the torque; unknown
  joints; and `neck_flexion` at Pick, where the model has no neck. All three are controller errors
  (see "Checks" above), never silently skipped. If you assist the neck, guard it with
  `if "neck_flexion" in P.names`.

**Sign and units.** Torques are in **N m**, in MuJoCo's generalised-force convention
(`qfrc_applied`): **positive acts to increase the joint angle**.

| Joint | Angle increases when | So a positive torque |
|---|---|---|
| `shoulder_elv` | the arm is raised (0 = arm hanging) | lifts the arm (anti-gravity support is positive) |
| `elbow_flexion` | the elbow flexes (0 = extended) | flexes; **negative assists extension** |
| `elv_angle` | the plane of elevation moves (MyoArm convention) | moves the plane the same way |
| `trunk_forward_lean`, `trunk_lateral_lean`, `trunk_axial_rotation` | MyoArm/seated-model joint axes | follows the joint axis |

The torque enters the equilibrium beside the muscles: `G^T (B a + tau0 + tau_assist − g) = 0`.
An assistance in the direction of the moment the muscles need therefore lowers their drive.
Check the sign of any joint you are unsure of on a fixed posture (see the quick check below)
before a long run.

**Rules.**

1. **Do not call `P.statics`, and do not change `P.d`** (no `mj_forward` at another posture, no
   writes to `qpos`). The law runs inside `Posture.statics`.
2. **Make it a smooth, deterministic function of posture.** The solver evaluates it at every
   posture it visits, including the finite differences of its gradient. Steps, dead-bands,
   random noise or hidden state (history, time, counters) break the optimiser or give results
   that depend on the order of evaluation. One law object serves all the solves in a worker.
3. **Keep it cheap.** It is called thousands of times per solve.
4. **It is an ideal torque source.** No device mass, misalignment, interaction forces, saturation
   or dynamics are modelled. If your device saturates, put the saturation in the law (smoothly).

### Example 1: constant torque

```python
# my_controllers/elbow_ext_1nm.py
NAME = "elbow_ext_1nm"
DESCRIPTION = "-1 N m on elbow_flexion (assisting extension) at every posture."

def assist(P, x):
    return {"elbow_flexion": -1.0}
```

The shipped class `bench.assist.ConstantTorque` does the same:
`make_assist = lambda: ConstantTorque({"elbow_flexion": -1.0})`
(see `src/myohemi/bench/controllers/elbow_extension_assist.py`).

### Example 2: a fraction of the gravity moment

```python
# my_controllers/gravity30.py
NAME = "gravity30"
DESCRIPTION = "30% of the gravity moment about shoulder elevation."

def assist(P, x):
    g = P.G(x).T @ P.d.qfrc_bias          # gravity moment on each coordinate (N m), P.d is at x
    return {"shoulder_elv": 0.3 * float(g[P.names.index("shoulder_elv")])}
```

This is what `bench.assist.GravitySupport(0.3, ("shoulder_elv",))` computes. Prefer the class:
it also refuses the grip extension (where the glass weight is not in `qfrc_bias`) and checks that
it is evaluated at the right state. The moment includes the arm, the hand, the glass (at Drink),
and the shoulder girdle moved by the rhythm. Passive muscle and tissue forces are not
compensated.

### Example 3: a posture-dependent law (illustrative)

A spring balancer with zero free length gives a torque proportional to the sine of the elevation
angle, which is the shape of the arm's gravity moment. The stiffness value below is made up and
is not a recommendation:

```python
# my_controllers/spring_elv.py
import numpy as np

NAME = "spring_elv"
DESCRIPTION = "Spring-balancer-like support: 4 N m * sin(shoulder elevation), illustrative."
K_NM = 4.0

def assist(P, x):
    q = x[P.names.index("shoulder_elv")]            # rad, 0 = arm hanging
    return {"shoulder_elv": K_NM * np.sin(q)}
```

Any smooth function of `x` (or of quantities read from `P.d`, such as a body position
`P.d.xpos[...]`) works the same way.

### Quick check on a fixed posture (seconds, no posture search)

```python
import numpy as np
from myohemi.models.seated import seated_model
from myohemi.controller.posture import Posture
from myohemi.bench.runner import load_controller

law = load_controller("my_controllers/spring_elv.py")[0]
m = seated_model(glass_mass=0.25)                    # reference arm, no neck (Pick-like)
x = np.radians([5, 2, 3, 60, 50, 10, 90, 20])        # P.names order, wrist pinned (free_wrist=False)
a0 = Posture(m).activations(x)[0]                    # muscle + trunk drive, no assistance
a1 = Posture(m, assist=law).activations(x)[0]
tau, tau_ind = Posture(m, assist=law).assist_force(x)   # (nv,) torque and its projection on P.names
```

This is how `tests/test_bench.py` checks the sign of the elbow-extension controller. It solves
the convex muscle problem at one fixed posture, with no deficits and no posture choice.

## 4. Running

```bash
# default: stroke model, Pick + Drink, first trial per subject, linear synergy, 3 workers
python -m myohemi.bench run my_controllers/gravity30.py

# Drink only (the informative phase), both groups, 6 workers
python -m myohemi.bench run my_controllers/gravity30.py --phases drink --groups stroke healthy --jobs 6

# every cohort trial, into a named output folder
python -m myohemi.bench run my_controllers/gravity30.py --trials all --out gravity30_all

# sensitivity only (see section 6): the saturating synergy form as well
python -m myohemi.bench run my_controllers/gravity30.py --synergy linear linear-excess   # recommended: results depend on the gain (MODEL_CARD)
python -m myohemi.bench run my_controllers/gravity30.py --synergy linear linear-uniform  # and on the weakness pattern

# smoke test (section 2): one stroke trial, Drink, 2 solves -> output/bench/gravity30_quick/
python -m myohemi.bench run my_controllers/gravity30.py --quick
```

| Option | Values | Default |
|---|---|---|
| `controller` | path to the controller file | — |
| `--groups` | `stroke`, `healthy` (one or both) | `stroke` |
| `--phases` | `pick`, `drink` | both |
| `--trials` | `first` (one trial per subject), `all` | `first` |
| `--synergy` | stroke-model variant(s): `linear` (core), `linear-excess` (gain 0.430, matched to the patient − control excess), `linear-uniform` (core synergy, every muscle weakened by Dewald's mean ratio 0.509 instead of the per-muscle profile: a contrast for the weakness pattern, not a patient model), `saturating` (stroke model only; healthy runs once with mode `none`) | `linear` |
| `--jobs` | worker processes | 3 |
| `--out` | output folder name under `output/bench/` | the controller's `NAME` |
| `--quick` | smoke test, not a result (section 2); excludes the four selection options above | off |

**Python API.** `myohemi.bench.runner.run(controller, groups=("stroke",), phases=("pick", "drink"),
trials="first", modes=("linear",), jobs=3, out=None, quick=False)` takes the controller **file
path** and returns `(S, md)`: the scorecard DataFrame and the summary text. It writes the same
files. Before any solve it raises `runner.ControllerError` (a broken controller) or
`runner.BenchError` (missing inputs), each with a one-line message. It uses a process pool, so
call it under `if __name__ == "__main__":` in a script. To try a callable
without a file, solve one configuration directly:

```python
from myohemi.bench import runner as R
from myohemi.bench.assist import GravitySupport
rec = R.solve("stroke", "S16_12_1", "drink", "linear", GravitySupport(0.3))   # one solve, a flat dict
```

`R.solve` never raises; errors come back in `rec["error"]`. A plain callable passed to it is
checked on every call like a controller file's law. The underlying call is
`controller.drinking.predict(task, phase, D.W_FROZEN, 0.25, assist=law, **R.model_kwargs(group, mode))`
with `task = D.trial_tasks(group, trial)`. Trial names come from `D.cohort_trials(group, first_only=True)`.

## 5. Reading the outputs

Everything goes to `output/bench/<NAME>/`.

### `summary.md`

1. **Banners**: "QUICK CHECK — not a result" with `--quick`; with `--synergy saturating`, that
   the mode is contradicted by the data and is for sensitivity only.
2. **Title and your `DESCRIPTION`.**
3. **"Read this first"**: the model's validated scope and known artefacts, and a link to the model
   card.
4. **Run line**: groups, phases, trials, synergy modes, code version, number of assisted solves
   and of failed solves (baseline or assisted).
5. **One table per group · phase · synergy mode.** It gives the number of subjects with both
   solves ok, the solves ok, the multiple-optima counts (baseline and assisted), and the
   **posture shift** line (below). Columns:
   - **no assistance / assisted**: the mean ± SD over **subject means** (trials averaged within a
     subject first). Failed solves are excluded.
   - **change**: assisted − no assistance, computed per trial and then averaged the same way.
     **This is the bench's result.**
   - **measured, patients / measured, healthy**: the MHH subjects' IK at the same phase for the
     same trial selection (`first` or `all`). These are always shown for both groups, whatever
     `--groups` says, and "–" means not measured (neck, activations, cost). With `--trials first`
     they differ slightly from the model card's all-trial values (for example patient shoulder
     elevation at Drink is 51.8° here and 52.5° there).
   - Rows: shoulder elevation, elbow flexion, trunk lateral (+ right) and forward lean (relative to
     the model's upright posture; measured values relative to rest), neck flexion (Drink only),
     wrist up and forward (mm, relative to the shoulder centre), cost, received drive of the
     clavicular deltoid, biceps and triceps (0–1), the synergy trigger `e` (abduction effort), and
     the peak assistance torque at the solution.
   **Posture shift line** (only with a law; solves with both baseline and assisted ok): per
   solve, the largest |assisted − baseline| change over the five arm coordinates
   (`elv_angle, shoulder_elv, shoulder_rot, elbow_flexion, pro_sup`, the coordinates of the
   multiple-optima test), as median and maximum (with its coordinate and trial), and how many
   solves moved more than 10°, the distance at which the solver calls two optima different
   branches. This is **not a branch test**: unlike the multiple-optima test, the two solves
   solve different problems, so no cost criterion applies, and a smooth effect can exceed 10°
   (`gravity100` at Drink shifts shoulder elevation by 18–24° in every trial, smoothly across
   subjects). A shift far above its neighbours, an `elv_angle` or `shoulder_rot` jump at Pick
   where the hand target is fixed, or a shift in a solve flagged with multiple optima is likely a
   change of branch. In the committed reference runs, Pick is dominated by such jumps: even the
   2 N m `elbow_extension_assist` moves an arm coordinate by up to 42° at Pick (stroke median 11°)
   but by at most 4° at Drink. Read Pick changes with care. The raw values are
   the `arm_shift_deg` / `arm_shift_coord` columns of `scorecard.csv`.
6. **Warnings**: failed solves (with the error or the residual / target error), unconverged
   synergy fixed points (saturating mode), **multiple optima**, solves below saturation
   (saturating mode), and **received drive > 1** (the worst value, then every affected solve).
   "None." means none were found.

The committed example, `output/bench/gravity50/summary.md` (stroke, Drink, first trials,
linear synergy, 7/7 ok, no warnings):

| measure | no assistance | assisted | change | measured, patients | measured, healthy |
|---|---|---|---|---|---|
| shoulder elevation (deg) | 65.5 ± 1.5 | 76.6 ± 1.3 | 11.1 ± 1.7 | 51.8 ± 13.6 | 69.5 ± 12.7 |
| elbow flexion (deg) | 133.3 ± 2.5 | 130.4 ± 3.2 | -2.9 ± 0.8 | 123.1 ± 5.0 | 125.5 ± 5.3 |
| trunk lateral (deg, + right) | -18.3 ± 5.9 | -8.6 ± 2.8 | 9.8 ± 4.5 | -0.7 ± 2.5 | -1.3 ± 1.9 |
| trunk forward (deg) | -6.2 ± 0.6 | -5.4 ± 0.3 | 0.8 ± 0.4 | -2.5 ± 6.1 | -1.8 ± 3.4 |
| neck flexion (deg) | 36.5 ± 2.9 | 26.7 ± 2.2 | -9.8 ± 1.0 | – | – |
| wrist up (mm) | 34.5 ± 14.3 | 74.6 ± 8.8 | 40.2 ± 8.9 | 23.3 ± 50.9 | 97.0 ± 40.4 |
| wrist forward (mm) | 195.3 ± 8.7 | 200.7 ± 6.1 | 5.3 ± 3.9 | 246.7 ± 31.4 | 211.2 ± 35.9 |
| cost | 8.208 ± 0.928 | 5.005 ± 0.614 | -3.203 ± 0.355 | – | – |
| a deltoid clavicular | 0.134 ± 0.017 | 0.148 ± 0.010 | 0.014 ± 0.012 | – | – |
| a biceps | 0.291 ± 0.027 | 0.251 ± 0.021 | -0.040 ± 0.010 | – | – |
| a triceps | 0.054 ± 0.012 | 0.043 ± 0.006 | -0.011 ± 0.014 | – | – |
| synergy effort e | 0.326 ± 0.030 | 0.278 ± 0.018 | -0.049 ± 0.021 | – | – |
| peak assist torque (N m) | 0.0 ± 0.0 | 3.4 ± 0.1 | 3.4 ± 0.1 | – | – |

How to read it. With half its gravity moment supported, the model raises the arm by 11°, lifts
the glass 40 mm instead of bowing the head (neck −10°), and its sideways lean falls from −18° to
−9°. Cost falls by 39%. The biceps and synergy drive fall, but the **deltoid drive rises**: the
model spent part of the support on moving (raising the arm) rather than on relaxing (model card
§6.5). Much of the lean change is the removal of the linear synergy's lean artefact, not a
validated benefit (section 6). The patients' measured columns show that the *baseline* is already
off (shoulder about 13° high, lean −18° vs ≈ 0°). That is why you compare the change, not the absolute
values.

Check which changes survive the other synergy gain (`--synergy linear linear-excess`; committed example:
`output/bench/gravity50_gain_check/summary.md`). For this controller the lower cost (−39% / −31%), the
higher arm (+11 / +9.5°) and the higher hand (+40 / +21 mm) do. The lean relief (+9.8 / +0.4°) and the
deltoid increase (+0.014 / −0.029) do not, so do not report those two as effects of the device.

The direction of the stroke model's own shoulder result depends on the weakness pattern: with uniform
weakness, or with Dewald's ratios drawn within their published uncertainty, the stroke − healthy shoulder
difference often reverses (paper, "Robustness analyses"; MODEL_CARD). Run `--synergy linear linear-uniform`
as well, and read a device effect whose sign differs between the two as dependent on the deficit model.

### `scorecard.csv`

One row per (group, trial, phase, mode). The column groups are:

| Columns | Meaning |
|---|---|
| `group, subject, trial, phase, mode` | Configuration. `mode` is `linear` / `saturating` for stroke and `none` for healthy. |
| `ok`, `base_ok` | The assisted / baseline solve met every constraint: target error < 0.5 mm, equilibrium residual < 10⁻³ N m, grip upright at Pick / sagittal at Drink within 1°, and the fixed point converged in saturating mode. **Rows where either is False are not results.** |
| `cost`, `base_cost`, `delta_cost` | Optimal cost (effort + force reserve, passive load charged). Unitless. Compare within a configuration only. |
| `residual`, `wrist_error_mm`, `message`, `error`, `seconds` | Equilibrium residual (N m), target error (wrist at Pick, rim at Drink), optimiser message, the exception text if the solve raised, and wall time. |
| `pred_*` | Predicted measures: joint angles (`pred_elv_angle`, `pred_shoulder_elv`, `pred_shoulder_rot`, `pred_elbow_flexion`, `pred_pro_sup`, `pred_wrist_flexion`, `pred_wrist_deviation`, deg), chest orientation (`pred_trunk_forward/lateral/axial`, deg) and displacement (`pred_trunk_displacement_mm`), wrist relative to the shoulder centre (`pred_wrist_medial/forward/up_mm`), `pred_neck_flexion`, received drive of the 10 EMG-recorded muscles (`pred_a_*`, mean over heads), and `pred_synergy_effort`. |
| `synergy_K, synergy_saturated, synergy_converged, synergy_iterations` | Saturating mode only (the constant synergy drive and its fixed point). NaN / True in linear mode. |
| `multiple_optima, n_alt_optima, alt_optimum_arm_deg, alt_optimum_cost_frac, n_starts_ok, n_starts` | Another converged start within 5% of the best cost at a posture more than 10° away in an arm coordinate (`elv_angle, shoulder_elv, shoulder_rot, elbow_flexion, pro_sup`). The best solution is kept, but a different branch was nearly as good. |
| `x_*` | The solution's coordinates in degrees (the solver's joint angles, `P.names`). |
| `arm_shift_deg`, `arm_shift_coord` | The largest \|assisted − baseline\| over the arm coordinates `x_*` (deg) and which coordinate (posture shift line, section 5). Raw, no threshold. |
| `max_drive, max_drive_muscle, n_drive_gt1` | The largest received muscle drive (the voluntary command passed through synergy and co-contraction), its muscle, and how many muscles exceed 1. The solver does not cap it. **Above 1 is not physical.** |
| `assist_<joint>_Nm`, `assist_peak_Nm` | Your law's torques evaluated at the assisted solution, and the largest absolute value. |
| `meas_*` | The measured IK values of that trial at that phase (arm angles, trunk relative to rest, wrist relative to the shoulder). There is no neck and no activation. |
| `base_*` | The same fields for the baseline solve. |
| `delta_*` | Assisted − baseline for every numeric field. Bookkeeping fields (`delta_seconds`, `delta_n_starts`, ...) carry no meaning. |

## 6. Interpreting results responsibly

A summary of model card §4 and §6. Read those sections before you report anything.

1. **Compare with the baseline, never with patient data.** The baseline itself is wrong in known
   ways. At Drink the stroke model's shoulder is about 13° too high, it leans about −18° sideways
   where the patients sit upright, and the healthy hand is 24 mm low. The bench tells you how a law
   changes *this model*. It does not tell you whether the assisted model looks like a patient.
2. **Posture effects are plausible but only partly validated.** They follow the model's effort
   trade-off. Arm support at Drink has no measured comparison at all (it is a prediction,
   model card §4).
3. **Muscle-activity changes are direction-only.** Static optimisation switches unneeded muscles
   fully off. Under gravity support the model drops by 90–100% where Prange et al. 2009 measured
   25–50%, and it gets the triceps wrong. Read the sign, not the size.
4. **Warnings invalidate rows.** A failed solve (`ok` False), a multiple-optima flag, or
   `max_drive` > 1 means the row is not a result. A big jump between neighbouring assistance
   levels (elevation above 100°, the neck at its 48.9° limit) usually means the solution changed
   branch, not that the law changed the behaviour. Check the posture shift line and
   `arm_shift_deg` (section 5) for such jumps.
5. **The linear synergy's lean escape at Drink.** Leaning away from the arm cuts the synergy
   trigger, so the stroke baseline leans sideways by about −18°. Anything that lowers the
   abduction effort removes part of that lean. Report lean and shoulder changes together, and do
   not sell a lean reduction as a validated benefit.
6. **Use the linear synergy (the default).** The saturating mode is contradicted by Ellis et al.
   2017, and with its defaults it is infeasible at the sip for all 7 patients. Use it only as a
   sensitivity check. A benefit that differs between the two modes depends on an unresolved
   modelling choice.
7. **Group level only.** Model subjects differ only in arm length, so subject-level differences
   mean nothing.
8. **Avoid scaled arms above about 90° elevation**: the biceps path can jump (decision.md §8).

**What the bench cannot tell you:**

- dynamics, timing, movement speed, smoothness, endurance or transitions between phases
  (quasi-static);
- comfort, acceptance or effort as perceived by the user;
- interaction forces at the cuffs, device mass, inertia, misalignment with the joint axes,
  actuator saturation or bandwidth (an ideal torque source is assumed);
- behaviour of an individual patient (all model subjects share one torso, body mass and cost);
- severities outside the anchor cohort (Dewald & Beer 2001, FMA-UE 17–56/66), left arms, hand
  function or grip, spasticity, or tasks other than this drinking task.

## 7. Shipped controllers

In `src/myohemi/bench/controllers/`:

| File | Law |
|---|---|
| `none.py` | `assist = None`. The assisted solve is the baseline, so every change is zero (a runner check, and a way to fill the baseline cache). |
| `gravity50.py` | `GravitySupport(0.5, ("shoulder_elv",))` |
| `gravity100.py` | `GravitySupport(1.0, ("shoulder_elv",))` |
| `elbow_extension_assist.py` | `ConstantTorque({"elbow_flexion": -2.0})`: 2 N m assisting extension |

Reference scores are written to `output/bench/<NAME>/` (`scorecard.csv`, `summary.md`). The
committed static runs cover both groups and phases, first trials, at the core (`linear`) gain;
`output/bench/gravity50_gain_check/` is stroke at Drink, at both gains.
Rerunning a reference law writes over its committed run unless you give `--out`.
Run the reference laws with the same options as your controller so that you compare like with like. The
related arm-support validation outputs (Ellis 2017, Prange 2009, Drink support prediction) are in
`output/bench/validation/`, and `python -m myohemi.bench.demo` writes
`output/bench/demo_gravity_support.csv` (one stroke trial at the sip, 0 / 50 / 100% support).

## 8. Extending the bench

Pointers only. Every such change alters the core model, so the cached baselines and every
committed reference score become stale.

- **Patient model.** The arm is `models/myoarm.py` (upstream MyoArm, loaded in code, per-subject
  scaling). The seated body, trunk and neck actuators and the glass are in `models/seated.py`
  (`seated_model`). The posture solver, statics and assistance hook are in
  `controller/posture.py` (`Posture`). The task set-up and core configuration are in
  `controller/drinking.py` (`DEFICITS`, `WEAKNESS_PROFILE`, `W_FROZEN`, `TRUNK_FACTOR_FROZEN`,
  `RIM_HEIGHT_FROZEN`, `NECK_CORE`, `predict`). The bench uses exactly the configuration of
  `bench/runner.model_kwargs`.
- **Adding a task posture.** Phases are keys of `drinking.PHASES`, which index the hand-labelled
  frames in `data/phase_indices/` (Pick, Drink, Place). `drinking.trial_tasks` builds each phase's
  target and measured reference, and `drinking.predict` decides per phase which constraints apply
  (glass mass, upright grip, sip). The runner's `--phases` choices come from `PHASES`.
- **Adding or changing a deficit.** Weakness is in `impairment/strength.py` (`fit_strength`,
  `apply_strength`), the synergy in `impairment/synergy.py`, co-contraction in
  `impairment/cocontraction.py`, and spasticity (not used by the static model) in
  `impairment/spasticity.py`. They are wired in through `drinking.DEFICITS`, or
  `drinking.EXTENSIONS` for switchable extensions that stay outside the core model.
- **New assistance laws** belong in your own controller files. Generic, reusable laws can go in
  `bench/assist.py` with a test in `tests/test_assist.py`.
- **Decision log rule.** Any change to the model, a task or the bench's defaults must be recorded
  in [`notes/decision.md`](../notes/decision.md) with its evidence (the bench is §15, the deficits
  §14). Parameters come from the literature, never from fitting to the MHH patients, who are the
  validation data. After a change, run `OMP_NUM_THREADS=1 python -m unittest discover tests`,
  and update the model card if its numbers change.

## 9. Dynamic bench (design B)

Design A (sections 1–8) answers *which posture and drive does the patient choose under the law?*
The dynamic bench adds time: the movement from Pick to the sip is simulated in MuJoCo with muscle
activation dynamics, so a law can depend on velocity and time, and its effect on effort,
tracking and device torque over the movement is measured. Spec: `notes/design_B.md`; decisions:
`notes/decision.md` §16; environments: `src/myohemi/envs/` (Gymnasium `DrinkExoEnv`,
`DrinkMuscleEnv`, see its README).

**What it simulates.** The patient is a fixed reference controller: computed muscle control
(CMC, Thelen et al. 2003) on A's inner problem (A's effort cost, deficits and drive cap), tracking
a **plan** = minimum jerk in joint space from A's Pick posture to A's sip posture in the healthy
cohort's mean Pick → Drink time (1.576 s), then a 1 s hold of the sip. Your controller supplies the
exoskeleton torque every 10 ms. **B does not predict a new movement strategy**: path and timing
come from A and the healthy data (for both groups), so B cannot tell you whether a device makes a
patient faster, slower or take another path.

```bash
# first: smoke test (first stroke patient, plan fixed; A's plan is solved once, ~5-8 min, then cached)
OMP_NUM_THREADS=1 python -m myohemi.bench run-dynamic my_controllers/my_law.py --quick
# both groups, first trial per subject; replanned postures for the stroke group as well
OMP_NUM_THREADS=1 python -m myohemi.bench run-dynamic my_controllers/my_law.py \
    --groups stroke healthy --replan stroke --jobs 4
```

| Option | Meaning |
|---|---|
| `--groups` | `stroke` (default) and/or `healthy`; first cohort trial per subject. |
| `--replan [GROUP ...]` | Also run with A's Pick and sip postures **re-solved under your law** (evaluated statically, as in design A): the patient adapts its posture to the device, timing unchanged. Without a group: every selected group. Each subject needs two of A's solves the first time (~5–8 min, cached in `output/envs/_plans/<code version>/`). |
| `--quick` | First stroke patient, plan fixed; output `<NAME>_dynamic_quick`, marked "QUICK CHECK — not a result". Refuses `--groups`/`--replan`. |
| `--jobs N` | Worker processes (one subject per job). |
| `--out NAME` | Output folder name (default `<NAME>_dynamic`). |

**Controller files.** The same file as for design A works unchanged (`assist(P, x)` or
`make_assist()`, `NAME`, `DESCRIPTION`; same loading and `CheckedLaw` checks, probe postures
checked before any episode). In the episode the law is evaluated at the **current simulated
posture** every control step, with velocities zero (as A evaluates it), and its torques are
applied on the exoskeleton joints `shoulder_elv`, `elv_angle`, `shoulder_rot` (±20 N m),
`elbow_flexion` (±10 N m), `pro_sup` (±2 N m); a torque on another joint is a controller error,
and torques beyond the limits are clipped (the summary warns, `exo_saturated_steps`). A controller
that needs velocity or time defines instead **`make_policy(env)`** returning `policy(obs) ->
action` (N m on `env.exo_joints`; observation: the 11 independent coordinates and their
velocities, wrist position and velocity, phase s ∈ [0, 1], glass tilt; `envs/README.md`). A file
with only `make_policy` has no static law, so `--replan` and the probe check do not apply.

**Outputs** (`output/bench/<NAME>_dynamic/`):

- `summary.md`: the "Read this first" block (B's scope and limits, the measured healthy-hold
  oscillation under gravity support, the B4 comparison with the MHH data and the measured stroke
  movement time), then one table per group · plan mode: zero torque / with device / change, mean ±
  SD over subjects, for success, lips–rim distance, tracking RMS, hold drift, effort (episode,
  movement, hold-mean effort rate), **A's cost rate in the hold** (effort + force reserve + passive
  trunk charge at the simulated state: the quantity A minimises at the sip), reserve slack, max received drive, synergy
  trigger, trunk excursion, device peak/RMS torque and positive/negative work. Warnings: failed or
  unstable episodes, sip not reached, hold drift ≥ 2°, reserve slack, clipped device torque.
- `scorecard.csv`: one row per subject and plan mode; `base_*` = zero torque, `delta_*` = with
  device − zero torque; `base_A_*`/`A_*` and `base_sip_*`/`sip_*`: A's costs and sip postures of
  the plan used.
- `timeseries.npz`: per `<group>/<trial>/<zero|fixed|replan>/<field>`: `t`, `x`, `x_plan` (rad, order
  `<group>/<trial>/names`), `tau_exo`, `effort`, `wrist`, `shoulder` (m, world), `trunk_deg`,
  `slack_norm`, `max_drive`, `synergy_e` (float32; muscle activations are not stored).

**Runtime.** About 5 s of wall time per 2.58 s episode on one core (the inner solve dominates); a
subject needs 2 episodes (3 with `--replan`): the 25 first trials with stroke replanning took about
3 min with 4 workers once the plans were cached. Uncached plans dominate a first run (A's two solves
per subject and law, 5–25 min each; 46 plans for the reference runs). `--quick gravity50` with the
plan cached: 9 s.

**Reading the results.** As in design A, compare with the zero-torque episode of the same model,
plan and subject, never with patient data. With the plan **fixed**, the change of A's cost rate in
the hold is the device's effect at A's no-device sip posture (muscles only); A's cost change at
Drink also includes the posture change, so for a law that helps it is at least as large (A's
assisted posture is a feasible choice): for gravity support B's fixed-plan change is about half of
A's. With **replan**, B holds A's assisted posture and reproduces A's assisted cost (ratio 0.99–1.01,
check B3). **Check the warnings first:** with the healthy movement time, two stroke model subjects
(S1, S3) cannot follow the plan at zero torque (forearm and wrist reserve slack, S3 misses the
sip); their changes are not effects of the device on a feasible movement (decision.md §16). The committed reference runs and the release
checks: `output/bench/{gravity50,gravity100,elbow_extension_assist}_dynamic/`,
`output/envs/b3_*.csv` (A ↔ B), `output/envs/b4_*.csv` (against the MHH data).
