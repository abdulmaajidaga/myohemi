"""
Test-bench runner: scores an assistance controller on the core patient model.

    python -m myohemi.bench run src/myohemi/bench/controllers/gravity50.py \\
        [--groups stroke healthy] [--phases pick drink] [--trials first|all] \\
        [--synergy linear linear-excess linear-uniform saturating] [--jobs N] [--out NAME]
    python -m myohemi.bench run <controller.py> --quick     # 2 solves, a smoke test, not a result

A controller is a Python file defining ``assist`` -- a law ``assist(P, x) -> {joint: N m}``
(bench.assist conventions) or None for no assistance -- or a factory ``make_assist()`` returning
one; optionally NAME and DESCRIPTION (strings). The law is checked once on a probe posture per
phase before any solve (check_controller) and wrapped in CheckedLaw for every call, so a broken
controller gives a one-line ControllerError naming the file, and a law that fails at some posture
fails that solve only (recorded, with the message), not the run.

For each (group, trial, phase, synergy mode) the core model is solved twice, without assistance
(baseline) and with it, exactly as drinking.run_full configures it: healthy = DEFICITS["healthy"]
(co-contraction 0.25), no weakness; stroke = WEAKNESS_PROFILE + DEFICITS["stroke"] (synergy
0.891, co-contraction 0.25); frozen controller (W_FROZEN, TRUNK_FACTOR_FROZEN), glass 0.25 kg;
Drink = the sip with rim RIM_HEIGHT_FROZEN and the neck free (NECK_CORE), Pick = the measured
wrist target. Synergy modes apply to the stroke model only (the healthy model has no synergy; it
is solved once, mode "none"). "linear-uniform" = the core synergy with every muscle's active strength
scaled by the mean of Dewald & Beer's ratios (0.509) instead of the per-muscle profile: the uniform-weakness
baseline of the paper (review R3, decision.md 18), a contrast for the weakness pattern, not a patient model.
"saturating" = Posture(synergy_mode="saturating") with its default
parameters (bench sensitivity mode, decision.md 14; contradicted by Ellis et al. 2017, decision.md
15: never the default, and summary.md says so at the top when it is selected).

Every solve records the muscles' received drive at the solution (max_drive, max_drive_muscle,
n_drive_gt1). With the linear synergy drinking.predict turns on Posture(drive_cap=True), which keeps it
at or below 1 (decision.md 15); the saturating mode has no cap, so values above 1 can occur there. They are
listed in the summary's warnings, never clipped.

Baselines are cached on disk under output/bench/_cache/<code version>/, the code version being
a content hash of the patient-model code (code_version); caches of other versions
are deleted. With None as the law the assisted solve is the baseline (not re-solved).

Outputs, output/bench/<NAME>/: scorecard.csv (one row per (group, trial, phase, mode): the
assisted solve's measures, the baseline's (base_*), their differences (delta_*), the measured
values (meas_*) and the assistance torques at the assisted solution (assist_<joint>_Nm));
summary.md (subject-mean changes, measured references, warnings).
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import os
import pickle
import shutil
import sys
import time
import traceback
from collections.abc import Mapping
from concurrent.futures import ProcessPoolExecutor

import mujoco
import numpy as np
import pandas as pd

from myohemi.controller import drinking as D
from myohemi.utils.config import get_path, get_project_root

GROUPS = ("stroke", "healthy")
MODES = ("linear", "linear-excess", "linear-uniform", "saturating")
# linear-excess: the linear synergy with the gain that reproduces Dewald & Beer 2001's patient - control
# excess (0.85 - 0.44 = 0.41) instead of the patients' total (analysis/synergy_excess_matched, decision.md 15)
# linear-uniform: the core synergy with uniform weakness (every muscle x Dewald's mean ratio; drinking.predict
# weakness="uniform"); the direction of the stroke - healthy shoulder difference reverses with it (decision.md 18)
EXCESS_GAIN = 0.430
ARM = D.ARM
# Multiple optima: another start converged (ok) within this fraction of the best cost at a
# posture differing by more than this in some arm coordinate.
OPTIMA_COST_FRAC, OPTIMA_ARM_DEG = 0.05, 10.0
SUMMARY_MEASURES = (("shoulder_elv", "shoulder elevation (deg)"), ("elbow_flexion", "elbow flexion (deg)"),
                    ("trunk_lateral", "trunk lateral (deg, + right)"), ("trunk_forward", "trunk forward (deg)"),
                    ("neck_flexion", "neck flexion (deg)"), ("wrist_up_mm", "wrist up (mm)"),
                    ("wrist_forward_mm", "wrist forward (mm)"), ("cost", "cost"),
                    ("a_deltoid_clavicular", "a deltoid clavicular"), ("a_biceps", "a biceps"),
                    ("a_triceps", "a triceps"), ("synergy_effort", "synergy effort e"),
                    ("assist_peak_Nm", "peak assist torque (N m)"))
MODEL_CARD = "docs/MODEL_CARD.md"
SATURATING_NOTE = "saturating synergy mode: contradicted by Ellis et al. 2017 (decision.md §15); sensitivity only"
QUICK_NOTE = "QUICK CHECK — not a result; run without --quick for the scorecard"


# ------------------------------------------------------------------ controller
class BenchError(Exception):
    """A bench run cannot start (one-line message): missing inputs, or a broken controller."""


class ControllerError(BenchError):
    """A user controller is broken: missing entry point, bad return value, unknown joint, non-finite
    torque, or an exception inside the law. The message is one line and names the controller file.
    Not a ValueError/RuntimeError subclass, so no solver-internal handler can swallow it."""


def load_controller(path):
    """(law or None, NAME, DESCRIPTION) from a controller file. Raises ControllerError."""
    path = os.path.abspath(path)
    if not os.path.isfile(path):
        raise ControllerError(f"{path}: no such controller file")
    spec = importlib.util.spec_from_file_location("bench_controller_" + hashlib.sha1(path.encode()).hexdigest()[:8],
                                                  path)
    mod = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(mod)
    except Exception as e:
        raise ControllerError(f"{path}: loading the file raised {_one_line(e)}") from e
    if hasattr(mod, "make_assist"):
        try:
            law = mod.make_assist()
        except Exception as e:
            raise ControllerError(f"{path}: make_assist() raised {_one_line(e)}") from e
    elif hasattr(mod, "assist"):
        law = mod.assist
    else:
        raise ControllerError(f"{path}: defines neither assist nor make_assist() (see docs/BENCH_GUIDE.md §3)")
    if law is not None and not callable(law):
        raise ControllerError(f"{path}: assist must be a callable assist(P, x) -> {{joint: N m}} or None, "
                              f"got {type(law).__name__}")
    name = getattr(mod, "NAME", os.path.splitext(os.path.basename(path))[0])
    return law, str(name), str(getattr(mod, "DESCRIPTION", ""))


def _one_line(e):
    msg = " ".join(str(e.args[0] if isinstance(e, KeyError) and e.args else e).split())
    return f"{type(e).__name__}: {msg}" if msg else type(e).__name__


class CheckedLaw:
    """Wraps a user law: every call is checked (a Mapping of joint name -> one finite real number,
    every joint accepted by Posture.assist_dof), and any failure, including an exception raised by
    the law itself, becomes a one-line ControllerError naming `source`. The returned torques are
    the law's own, unchanged."""

    def __init__(self, law, source):
        self.law, self.source = law, str(source)

    def _fail(self, P, problem):
        phase = "Drink (neck present)" if "neck_flexion" in P.names else "Pick (no neck)"
        return ControllerError(f"{self.source}: {problem} [{phase}]")

    def __call__(self, P, x):
        try:
            out = self.law(P, x)
        except ControllerError:
            raise
        except Exception as e:
            raise self._fail(P, f"assist(P, x) raised {_one_line(e)}") from e
        if not isinstance(out, Mapping):
            raise self._fail(P, f"assist(P, x) must return a dict {{joint name: N m}}, got {type(out).__name__}")
        for k, v in out.items():
            if not isinstance(k, str):
                raise self._fail(P, f"joint names must be strings, got {k!r}")
            try:
                P.assist_dof(k)
            except (KeyError, ValueError) as e:
                hint = (" (guard it with `if \"neck_flexion\" in P.names`)" if k == "neck_flexion"
                        else f"; allowed: {', '.join(P.names)} and the shoulder-rhythm joints (BENCH_GUIDE §3)")
                raise self._fail(P, _one_line(e).split(": ", 1)[1] + hint) from e
            a = np.asarray(v)
            if a.ndim != 0 or a.dtype.kind not in "iuf":
                raise self._fail(P, f"torque on {k!r} must be one real number (N m), got {type(v).__name__} "
                                    f"{repr(v)[:40]}")
            if not np.isfinite(a):
                raise self._fail(P, f"torque on {k!r} is not finite ({float(a)})")
        return out

    def __repr__(self):
        return f"CheckedLaw({self.law!r})"


def probe_posture(phase):
    """(Posture, x) with the coordinates and allowed assistance joints of the bench's `phase`
    posture (as drinking.predict sets it up: Drink = neck model, glass 0.25 kg on the hand, wrist
    held at neutral; Pick = no neck, no glass, wrist free) on the reference arm without deficits,
    at the first start of the phase's start grid (a posture every solve visits). Deficits and
    subject scaling do not change P.names or the allowed joints."""
    from myohemi.controller.posture import Posture
    from myohemi.models.seated import seated_model
    drink = phase == "drink"
    m = seated_model(glass_mass=0.25 if drink else 0.0, neck=drink)
    fixed = {}
    if drink:
        fixed.update({j: 0.0 for j in D.WRIST_JOINTS})
        if D.NECK_CORE is not None:
            fixed["neck_flexion"] = np.radians(D.NECK_CORE)
    P = Posture(m, free_wrist=True, fixed=fixed or None)
    start = (D.SIP_START_GRID if drink else D.START_GRID)[0]
    x = np.clip(np.array([np.radians(start.get(n, 0.0)) for n in P.names]), P.lo, P.hi)
    return P, x


def check_inputs(pairs):
    """Raise BenchError (one line) unless every (group, trial) has its motion-capture CSV and its
    per-trial IK result (output/ik4/<group>/<trial>.csv, not versioned: written by
    `python -m myohemi.kinematics.ik`), and the selection is not empty."""
    if not pairs:
        raise BenchError(f"no cohort trials found (motion capture expected under {get_path('data_stroke')} and "
                         f"{get_path('data_healthy')}; see README \"Data\")")
    missing = []
    for g, t in sorted(set(pairs)):
        for f in (os.path.join(get_path(f"data_{g}"), t + ".csv"),
                  os.path.join(get_path("output_dir"), "ik4", g, t + ".csv")):
            if not os.path.exists(f):
                missing.append(f)
    if missing:
        ik = [f for f in missing if os.sep + "ik4" + os.sep in f]
        hint = ("run `python -m myohemi.kinematics.ik` first (~4 min; per-trial IK results are not versioned)"
                if ik else "the motion capture is local only, see README \"Data\"")
        raise BenchError(f"{len(missing)} input file(s) missing, e.g. {missing[0]}: {hint}")


def check_controller(law, source, phases):
    """Call the (Checked) law once on the probe posture of every phase, as inside Posture.statics.
    Raises ControllerError before any solve if the controller is broken there."""
    if law is None:
        return
    law = law if isinstance(law, CheckedLaw) else CheckedLaw(law, source)
    for ph in phases:
        P, x = probe_posture(ph)
        _assist_at(P, law, x)


_LAW = {}


def _law(path):
    if path not in _LAW:                    # loaded once per worker process
        law = load_controller(path)[0]
        _LAW[path] = None if law is None else CheckedLaw(law, path)
    return _LAW[path]


# ------------------------------------------------------------------ versioning
# Files that cannot change a solve: the bench's own controllers (user laws are loaded per run, not
# part of the patient model), analysis scripts, plotting, and the dynamic environments of design B
# (envs/: they call the solver, never change it; decision.md §16), and the dynamic bench's CLI
# (bench/dynamic.py, bench/__main__.py: they only dispatch and score). Everything else under src/myohemi and
# the path config can, so it is hashed.
_NOT_MODEL = ("bench/controllers/", "analysis/", "viz/", "envs/", "bench/dynamic.py", "bench/__main__.py")


def code_version():
    """Content hash of the code and config that determine a solve: every .py file under src/myohemi
    except _NOT_MODEL, plus config/settings.yaml. Independent of git: commits that touch only docs,
    notes, outputs, analysis scripts or controller files keep the cache (decision.md §15)."""
    root = get_project_root()
    pkg = os.path.join(root, "src", "myohemi")
    h = hashlib.sha1()
    files = []
    for d, _, fs in os.walk(pkg):
        for f in fs:
            if f.endswith(".py"):
                rel = os.path.relpath(os.path.join(d, f), pkg).replace(os.sep, "/")
                if not rel.startswith(_NOT_MODEL):
                    files.append(rel)
    for rel in sorted(files):
        h.update(rel.encode())
        with open(os.path.join(pkg, rel), "rb") as fh:
            h.update(fh.read())
    cfg = os.path.join(root, "config", "settings.yaml")
    if os.path.exists(cfg):
        with open(cfg, "rb") as fh:
            h.update(fh.read())
    return "src-" + h.hexdigest()[:16]


def cache_dir(version):
    return os.path.join(get_path("output_dir"), "bench", "_cache", version)


def prune_cache(version):
    """Delete the caches of other code versions."""
    base = os.path.join(get_path("output_dir"), "bench", "_cache")
    if os.path.isdir(base):
        for d in os.listdir(base):
            if d != version:
                shutil.rmtree(os.path.join(base, d), ignore_errors=True)


def _cache_file(version, group, trial, phase, mode):
    return None if version is None else os.path.join(cache_dir(version), f"{group}_{trial}_{phase}_{mode}.pkl")


# ------------------------------------------------------------------ one solve
def model_kwargs(group, mode):
    """drinking.predict keyword arguments of the core model (as run_full) for a group and mode."""
    kw = dict(trunk_factor=D.TRUNK_FACTOR_FROZEN, rim_height=D.RIM_HEIGHT_FROZEN, neck_deg=D.NECK_CORE)
    if group == "healthy":
        kw.update(weakness=None, **D.deficits("healthy"))
    elif group == "stroke":
        kw.update(weakness=D.WEAKNESS_PROFILE, **D.deficits("stroke"))
        if mode == "linear-excess":
            kw["synergy"] = {t: EXCESS_GAIN for t in kw["synergy"]}
        if mode == "linear-uniform":
            kw["weakness"] = "uniform"
        kw["synergy_mode"] = "linear" if mode in ("linear-excess", "linear-uniform") else mode
    else:
        raise ValueError(f"unknown group {group!r}")
    return kw


def multiple_optima(per_start, best_x, best_cost, names):
    """(flag, n alternatives, max arm-angle difference deg, their cost gap fraction) among the
    converged starts: within OPTIMA_COST_FRAC of the best cost, > OPTIMA_ARM_DEG apart in an arm
    coordinate."""
    idx = [names.index(a) for a in ARM if a in names]
    n, dmax, gap = 0, 0.0, np.nan
    for s in per_start:
        if not s["ok"]:
            continue
        frac = abs(s["cost"] - best_cost) / max(abs(best_cost), 1e-12)
        diff = float(np.max(np.abs(np.degrees(s["x"][idx] - best_x[idx]))))
        if frac <= OPTIMA_COST_FRAC and diff > OPTIMA_ARM_DEG:
            n += 1
            if diff > dmax:
                dmax, gap = diff, frac
    return n > 0, n, dmax, gap


def _assist_at(P, law, x):
    """The law's torques {joint: N m} at posture x, evaluated as inside Posture.statics."""
    P.set(x)
    P.d.act[:] = 0.0
    P.d.ctrl[:] = 0.0
    mujoco.mj_forward(P.m, P.d)
    return {k: float(v) for k, v in law(P, x).items()}


def solve(group, trial, phase, mode, law):
    """One solve of the core model; a flat record (never raises: errors are recorded). A law that is
    not a CheckedLaw is wrapped in one, so a failure inside it is a one-line ControllerError."""
    rec = dict(group=group, subject=trial.split("_")[0], trial=trial, phase=phase, mode=mode)
    if law is not None and not isinstance(law, CheckedLaw):
        law = CheckedLaw(law, repr(law))
    t0 = time.time()
    try:
        task = D.trial_tasks(group, trial)
        r = D.predict(task, phase, D.W_FROZEN, 0.25, assist=law, **model_kwargs(group, mode))
    except Exception as e:                       # recorded as a failed solve, with the reason
        rec.update(ok=False, error=_one_line(e), traceback=traceback.format_exc(limit=3),
                   seconds=time.time() - t0)
        return rec
    rec.update(ok=bool(r["ok"]), cost=r["cost"], residual=r["residual"], wrist_error_mm=r["wrist_error_mm"],
               message=r["message"], error="", seconds=time.time() - t0)
    rec.update({"pred_" + k: v for k, v in r["pred"].items()})
    sat = r["synergy"] or {}
    rec.update(synergy_K=sat.get("K", np.nan), synergy_saturated=sat.get("saturated", np.nan),
               synergy_converged=sat.get("converged", True), synergy_iterations=sat.get("iterations", np.nan))
    flag, n, dmax, gap = multiple_optima(r["per_start"], r["x"], r["cost"], list(r["names"]))
    rec.update(multiple_optima=flag, n_alt_optima=n, alt_optimum_arm_deg=dmax, alt_optimum_cost_frac=gap,
               n_starts_ok=int(sum(s["ok"] for s in r["per_start"])), n_starts=len(r["per_start"]))
    rec.update({"x_" + k: float(np.degrees(v)) for k, v in zip(r["names"], r["x"])})
    # received drive of every muscle (coupling chain; saturating mode: incl. its constant drive at
    # the solution's fixed point). Capped at 1 with the linear synergy (drive_cap), not in the saturating
    # mode: recorded, never clipped.
    P = r["posture"]
    drive = P.drive(r["u"], r["x"])[:len(P.muscles)]
    k = int(np.argmax(drive))
    rec.update(max_drive=float(drive[k]), max_drive_muscle=mujoco.mj_id2name(P.m, mujoco.mjtObj.mjOBJ_ACTUATOR,
                                                                              int(P.muscles[k])),
               n_drive_gt1=int(np.sum(drive > 1.0)))
    if law is not None:
        try:
            tau = _assist_at(r["posture"], law, r["x"])
        except ControllerError as e:             # the law fails at the solution: a failed solve
            rec.update(ok=False, error=_one_line(e))
            tau = {}
        rec.update({f"assist_{k}_Nm": v for k, v in tau.items()})
        rec["assist_peak_Nm"] = max((abs(v) for v in tau.values()), default=0.0)
    else:
        rec["assist_peak_Nm"] = 0.0
    rec.update({"meas_" + k: v for k, v in task["phases"][phase]["measured"].items()})
    return rec


def _job(args):
    kind, controller, group, trial, phase, mode, cache = args
    if kind == "measured":
        task = D.trial_tasks(group, trial)
        return dict(group=group, subject=trial.split("_")[0], trial=trial, phase=phase,
                    **{"meas_" + k: v for k, v in task["phases"][phase]["measured"].items()})
    law = None if kind == "baseline" else _law(controller)
    rec = solve(group, trial, phase, mode, law)
    if kind == "baseline" and cache and not rec.get("error"):
        os.makedirs(os.path.dirname(cache), exist_ok=True)
        tmp = f"{cache}.{os.getpid()}.tmp"
        with open(tmp, "wb") as f:
            pickle.dump(rec, f)
        os.replace(tmp, cache)
    return rec


def arm_shift(row):
    """{arm_shift_deg, arm_shift_coord}: the largest |assisted − baseline| over the arm coordinates
    (ARM, the coordinates of the multiple-optima test) and which one; NaN when a solve has no
    posture. Raw: no threshold is applied here (see summary_md)."""
    d = {a: row.get("delta_x_" + a) for a in ARM}
    d = {a: abs(v) for a, v in d.items() if v is not None and v == v}
    if not d:
        return dict(arm_shift_deg=np.nan, arm_shift_coord="")
    a = max(d, key=d.get)
    return dict(arm_shift_deg=float(d[a]), arm_shift_coord=a)


# ------------------------------------------------------------------ summary
def _is_false(v):
    """True for a boolean-like False (bool, numpy bool, 0); False for None / NaN / True."""
    if v is None or (isinstance(v, float) and np.isnan(v)):
        return False
    return not bool(v)


def _count(T, col):
    return int(sum(bool(v) and v == v for v in T[col])) if col in T else 0


def subject_means(T, col):
    return T.groupby("subject")[col].mean()


def _fmt(s, digits=1):
    s = s.dropna()
    if len(s) == 0:
        return "–"
    if len(s) == 1:
        return f"{s.iloc[0]:.{digits}f}"
    return f"{s.mean():.{digits}f} ± {s.std(ddof=1):.{digits}f}"


def _digits(key):
    return 3 if key.startswith("a_") or key in ("synergy_effort", "cost") else 1


# bookkeeping fields: a baseline-to-assisted difference means nothing
NO_DELTA = {"seconds", "n_starts", "n_starts_ok", "synergy_saturated", "synergy_iterations", "synergy_K",
            "n_alt_optima", "alt_optimum_arm_deg", "alt_optimum_cost_frac", "n_drive_gt1", "residual",
            "wrist_error_mm"}

HEADER = """# Test-bench scorecard: {name}

{description}

**Read this first.** The patient model is a quasi-static posture solver (MyoSuite MyoArm, effort +
force-reserve cost) calibrated on 18 healthy subjects and compared with 7 stroke patients (MHH
drinking task, right arms; FMA-UE subscore 16–20 of 20, i.e. mild hand impairment, not the 66-point
scale). Model card: [{card}]({card_rel}).

Validated scope and known limitations (status of the core model, notes/status.md):
- Static postures at two phases only (Pick: hand at the glass, following the measured wrist target, so
  Pick tests little; Drink: task-defined sip). No dynamics, no timing, no movement between phases.
- Drink, stroke model vs patients: the shoulder stays ~13° too high (65.5° vs 52.5°) and the stroke
  model's trunk leans about −18° sideways (patients ≈ 0°), an escape from the linear synergy (known
  artefact). Lean, hand and deltoid results depend on the synergy gain: also run `--synergy linear-excess`
  and report only changes that agree. Even the direction of the stroke model's lower shoulder depends on
  the weakness pattern (it reverses with uniform weakness and in many draws within Dewald & Beer's
  published uncertainty; paper, robustness analyses): also run `--synergy linear-uniform`.
  Healthy model: hand ~24 mm low at the sip. Muscle pattern vs EMG: rank ρ 0.43; forearm activity overshoots.
- Trunk outputs are NOT validated (lean, axial rotation, chest displacement). At the sip the stroke
  model leans −18.3° sideways (patients −1.1°) and the healthy model already leans and twists (−6.0° and
  −10.6° vs −1.2° and −3.2° measured); most of the stroke lean depends on MyoArm's passive triceps force
  and on the synergy gain (model card). Read a trunk change under a device as a change in this model
  behaviour, not as a prediction of a patient's trunk compensation.
- Synergy: linear (core). Under Ellis et al. 2017's abduction loads its biceps drive rises with load
  where the model can hold the posture (only 0–12.5% load at the protocol's elbow 110°), more steeply
  than measured, and the model cannot hold the higher loads; the saturating mode is contradicted by Ellis 2017 and infeasible
  at the sip with its defaults (§15).
- Muscle-activity changes are direction-only: static optimisation turns unneeded muscles fully off,
  so support effects on activation are overstated (Prange 2009: −25 to −50%; model −90 to −100%).
- The sip has multiple optima (flagged below); a change of branch is not a smooth effect of the device.
- The assistance is an ideal joint torque source: no device mass, misalignment, interaction forces,
  saturation or dynamics.

Run: groups {groups}; phases {phases}; trials {trials}; synergy modes {modes}; code version `{version}`;
{n_solves} assisted solves, {n_fail} failed (baseline or assisted). Changes = assisted − no assistance,
mean ± SD over subject means (failed solves excluded); measured = the MHH subjects' IK at the same
phase (subject means), "–" where not measured.
"""


def summary_md(S, M, name, description, args, version):
    groups, phases, modes = args["groups"], args["phases"], args["modes"]
    fail = S[~(S.ok.astype(bool) & S.base_ok.astype(bool))]
    out_rel = os.path.relpath(os.path.join(get_project_root(), MODEL_CARD),
                              os.path.join(get_path("output_dir"), "bench", args["out"]))
    lines = [HEADER.format(name=name, description=description or "(no description)", card=MODEL_CARD,
                           card_rel=out_rel, groups=", ".join(groups), phases=", ".join(phases), trials=args["trials"],
                           modes=", ".join(modes), version=version,
                           n_solves=len(S), n_fail=len(fail))]
    if "saturating" in modes:
        lines.insert(0, f"> **{SATURATING_NOTE}**\n")
    if args.get("quick"):
        lines.insert(0, f"> **{QUICK_NOTE}** (one stroke trial, Drink, linear synergy: it shows that the "
                        f"controller loads, runs and changes the solution; n = 1 is no evidence of an effect)\n")
    for (group, phase, mode), T in S.groupby(["group", "phase", "mode"], sort=False):
        good = T[T.ok.astype(bool) & T.base_ok.astype(bool)]
        lines.append(f"## {group} · {phase} · synergy {mode}\n")
        lines.append(f"n subjects {good.subject.nunique()} (of {T.subject.nunique()}); solves ok {len(good)}/{len(T)}; "
                     f"multiple optima: baseline {_count(T, 'base_multiple_optima')}, "
                     f"assisted {_count(T, 'multiple_optima')}\n")
        if args.get("has_law", True) and len(good) and "arm_shift_deg" in good:
            sh = good.dropna(subset=["arm_shift_deg"])
            if len(sh):
                w = sh.loc[sh.arm_shift_deg.idxmax()]
                n_far = int((sh.arm_shift_deg > OPTIMA_ARM_DEG).sum())
                lines.append(f"posture shift, assisted vs no assistance (largest |change| over the arm coordinates): "
                             f"median {sh.arm_shift_deg.median():.1f}°, max {w.arm_shift_deg:.1f}° "
                             f"({w.arm_shift_coord}, {w.trial}); {n_far}/{len(sh)} solves moved more than "
                             f"{OPTIMA_ARM_DEG:g}° (the multiple-optima distance). Not a branch test: a smooth "
                             f"effect can exceed it; check large shifts against the multiple-optima flags and "
                             f"the scorecard (arm_shift_deg).\n")
        lines.append("| measure | no assistance | assisted | change | measured, patients | measured, healthy |")
        lines.append("|---|---|---|---|---|---|")
        for key, label in SUMMARY_MEASURES:
            if key == "neck_flexion" and phase != "drink":
                continue
            col = key if key in ("cost", "assist_peak_Nm") else "pred_" + key
            dg = _digits(key)
            if col not in good:
                continue
            cell = lambda c: _fmt(subject_means(good, c), dg) if c in good else "–"
            ref = {}
            for g in ("stroke", "healthy"):
                Mg = M[(M.group == g) & (M.phase == phase)] if len(M) else M
                ref[g] = _fmt(subject_means(Mg, "meas_" + key), dg) if "meas_" + key in Mg else "–"
            lines.append(f"| {label} | {cell('base_' + col)} | {cell(col)} | {cell('delta_' + col)} "
                         f"| {ref['stroke']} | {ref['healthy']} |")
        lines.append("")
    lines.append("## Warnings\n")
    warn = []
    solves = (("baseline", "base_"), ("assisted", "")) if args.get("has_law", True) else (("baseline", "base_"),)
    for _, r in S.iterrows():
        tag = f"{r.group} {r.trial} {r.phase} {r['mode']}"
        for which, p in solves:
            ok, err = r.get(p + "ok"), r.get(p + "error")
            if isinstance(err, str) and err:
                kind = ("assistance on a joint not present / not driven"
                        if ("assistance on" in err or "not independent coordinates" in err)
                        else "controller error" if err.startswith("ControllerError") else "error")
                warn.append(f"- FAILED ({kind}) {which}: {tag}: {err}")
            elif not bool(ok):
                warn.append(f"- FAILED {which}: {tag}: residual {r.get(p + 'residual', np.nan):.2g} N m, "
                            f"wrist/rim error {r.get(p + 'wrist_error_mm', np.nan):.2g} mm, {r.get(p + 'message', '')}")
            if _is_false(r.get(p + "synergy_converged")):
                warn.append(f"- UNCONVERGED synergy fixed point, {which}: {tag} (K {r.get(p + 'synergy_K'):.4f}, "
                            f"{r.get(p + 'synergy_iterations')} inner solves)")
            v = r.get(p + "multiple_optima")
            if v is not None and v == v and bool(v):
                warn.append(f"- MULTIPLE OPTIMA, {which}: {tag}: {int(r[p + 'n_alt_optima'])} other start(s) within "
                            f"{100 * r[p + 'alt_optimum_cost_frac']:.1f}% of the best cost, arm differing by up to "
                            f"{r[p + 'alt_optimum_arm_deg']:.0f}°")
            if r.get("mode") == "saturating" and _is_false(r.get(p + "synergy_saturated")):
                warn.append(f"- below saturation (e < e_s), {which}: {tag}: outer gradient approximate")
    over = []                                    # received drive above 1 (possible without the drive cap)
    for _, r in S.iterrows():
        for which, p in solves:
            v = r.get(p + "max_drive")
            if v is not None and v == v and v > 1.0:
                over.append((float(v), f"{which}: {r.group} {r.trial} {r.phase} {r['mode']}",
                             r.get(p + "max_drive_muscle"), r.get(p + "n_drive_gt1")))
    if over:
        worst = max(over)
        warn.append(f"- RECEIVED DRIVE > 1 in {len(over)} solve(s) (the solver does not cap the coupled drive; "
                    f"values above 1 are physiologically impossible): worst {worst[0]:.3f} ({worst[2]}, {worst[1]})")
        warn += [f"  - {t}: max drive {v:.3f} ({mu}; {int(n)} muscle(s) > 1)" for v, t, mu, n in sorted(over, reverse=True)]
    lines += warn or ["None."]
    return "\n".join(lines) + "\n"


# ------------------------------------------------------------------ run
def quick_selection():
    """The --quick configuration: the first stroke patient of the cohort (cohort order), first
    trial, Drink, linear synergy."""
    return dict(groups=("stroke",), phases=("drink",), trials="first", modes=("linear",),
                trial_list={"stroke": D.cohort_trials("stroke", first_only=True)[:1]})


def run(controller, groups=("stroke",), phases=("pick", "drink"), trials="first", modes=("linear",), jobs=3, out=None,
        quick=False):
    """Score a controller file. quick=True: the quick_selection() configuration (2 solves), output
    <NAME>_quick, a smoke test (summary.md says so), not a result; groups/phases/trials/modes are
    then ignored. Raises ControllerError (one line, naming the file) before any solve if the
    controller cannot be loaded or fails on the probe posture of a requested phase, and BenchError
    if an input file (motion capture, per-trial IK) is missing."""
    law, name, description = load_controller(controller)
    controller = os.path.abspath(controller)
    trial_list = {}
    if quick:
        q = quick_selection()
        groups, phases, trials, modes, trial_list = q["groups"], q["phases"], q["trials"], q["modes"], q["trial_list"]
        out = (out or name) + "_quick"
    check_controller(law, controller, phases)
    out = out or name
    cohort = lambda g: trial_list.get(g) if g in trial_list else D.cohort_trials(g, first_only=(trials == "first"))
    check_inputs([(g, t) for g in (groups if quick else GROUPS) for t in cohort(g)])
    version = code_version()
    if version is not None:
        prune_cache(version)
    combos = []
    for g in groups:
        for t in cohort(g):
            for ph in phases:
                for md in (modes if g == "stroke" else ("none",)):
                    combos.append((g, t, ph, md))
    base, todo = {}, []
    for c in combos:
        f = _cache_file(version, *c)
        if f and os.path.exists(f):
            with open(f, "rb") as fh:
                base[c] = pickle.load(fh)
        else:
            todo.append(("baseline", None, *c, f))
    if law is not None:
        todo += [("assisted", controller, *c, None) for c in combos]
    meas = [("measured", None, g, t, ph, None, None) for g in (groups if quick else GROUPS)
            for t in cohort(g) for ph in phases]
    print(f"{len(combos)} configurations: {len(combos) - sum(k == 'baseline' for k, *_ in todo)} baselines cached, "
          f"{len(todo)} solves to run ({jobs} workers)", flush=True)
    t0 = time.time()
    with ProcessPoolExecutor(max_workers=jobs, initializer=D._one_thread) as ex:
        futs = [(a, ex.submit(_job, a)) for a in todo + meas]
        assisted, M = {}, []
        for a, f in futs:
            rec = f.result()
            if a[0] == "measured":
                M.append(rec)
                continue
            key = tuple(a[2:6])
            (base if a[0] == "baseline" else assisted)[key] = rec
            print(f"  {a[0]:9s} {' '.join(key)}: ok {rec['ok']} {rec.get('error', '')} "
                  f"({rec.get('seconds', 0):.0f} s, {time.time() - t0:.0f} s elapsed)", flush=True)
    rows = []
    for c in combos:
        b = base[c]
        a = b if law is None else assisted[c]
        row = {k: a.get(k) for k in ("group", "subject", "trial", "phase", "mode")}
        num = {}
        for k, v in a.items():
            if k in row or k == "traceback":
                continue
            row[k] = v
        for k, v in b.items():
            if k in ("group", "subject", "trial", "phase", "mode", "traceback") or k.startswith("meas_"):
                continue
            row["base_" + k] = v
            if k in a and k != "ok" and isinstance(v, (int, float, np.floating, np.integer)) and not isinstance(v, bool):
                av = a[k]
                if (isinstance(av, (int, float, np.floating, np.integer)) and not isinstance(av, bool)
                        and k not in NO_DELTA):
                    num["delta_" + k] = float(av) - float(v)
        row.update(num)
        row.update(arm_shift(row))
        rows.append(row)
    S = pd.DataFrame(rows)
    for c in ("ok", "base_ok"):
        S[c] = S[c].astype(bool)
    M = pd.DataFrame(M)
    d = os.path.join(get_path("output_dir"), "bench", out)
    os.makedirs(d, exist_ok=True)
    first = ["group", "subject", "trial", "phase", "mode", "ok", "base_ok", "cost", "base_cost", "delta_cost"]
    S = S[first + [c for c in S.columns if c not in first]]
    S.to_csv(os.path.join(d, "scorecard.csv"), index=False, float_format="%.6g")
    args = dict(groups=groups, phases=phases, trials=trials, modes=modes, out=out, has_law=law is not None,
                quick=quick)
    md = summary_md(S, M, name, description, args, version)
    with open(os.path.join(d, "summary.md"), "w") as f:
        f.write(md)
    print(f"{len(S)} configurations, {time.time() - t0:.0f} s -> {d}")
    return S, md


def resolve_selection(a):
    """The run selection from parsed CLI arguments, with the defaults filled in (stroke, all
    phases, first trials, linear synergy)."""
    return dict(groups=a.groups or ["stroke"], phases=a.phases or list(D.PHASES), trials=a.trials or "first",
                synergy=a.synergy or ["linear"])


def main(argv=None):
    ap = build_parser()
    a = ap.parse_args(argv)
    if a.cmd == "run":
        fixed = [f"--{k}" for k in ("groups", "phases", "trials", "synergy") if getattr(a, k) is not None]
        if a.quick and fixed:
            ap.error(f"--quick fixes the selection; drop {' '.join(fixed)}")
        sel = resolve_selection(a)
        try:
            _, md = run(a.controller, tuple(sel["groups"]), tuple(sel["phases"]), sel["trials"], tuple(sel["synergy"]),
                        a.jobs, a.out, quick=a.quick)
        except ControllerError as e:
            sys.exit(f"bench: controller error: {e}")
        except BenchError as e:
            sys.exit(f"bench: {e}")
        print(md)


def build_parser():
    ap = argparse.ArgumentParser(prog="python -m myohemi.bench", description="Quasi-static exoskeleton test bench")
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run", help="score a controller file on the core patient model")
    r.add_argument("controller", help="Python file defining assist (or make_assist()), optional NAME, DESCRIPTION")
    # defaults None so that --quick can refuse an explicit selection; main fills the real defaults
    r.add_argument("--groups", nargs="+", choices=GROUPS, help="default: stroke")
    r.add_argument("--phases", nargs="+", choices=tuple(D.PHASES), help="default: all")
    r.add_argument("--trials", choices=("first", "all"), help="first trial per subject (default), or all")
    r.add_argument("--synergy", nargs="+", choices=MODES,
                   help="synergy form(s) of the stroke model; default linear (the core). linear-excess: gain "
                        "0.430, matched to the patient - control excess; the model's effect and its trunk lean "
                        "depend strongly on this choice, so run both. linear-uniform: the core synergy with "
                        "uniform weakness (every muscle x 0.509, Dewald's mean), a contrast for the weakness "
                        "pattern, which decides the direction of the shoulder result. saturating: "
                        "contradicted by Ellis et al. 2017 (decision.md 15), sensitivity only")
    r.add_argument("--jobs", type=int, default=3)
    r.add_argument("--out", help="output name (default: the controller's NAME; with --quick, <NAME>_quick)")
    r.add_argument("--quick", action="store_true",
                   help="smoke test, not a result: first stroke patient, first trial, Drink, linear synergy "
                        "(2 solves, a few minutes); output <NAME>_quick")
    return ap


if __name__ == "__main__":
    main()
