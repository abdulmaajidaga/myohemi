"""
Dynamic test bench (design B, notes/design_B.md): scores a controller in the dynamic drinking episode.

    python -m myohemi.bench run-dynamic src/myohemi/bench/controllers/gravity50.py \\
        [--groups stroke healthy] [--replan [GROUP ...]] [--jobs N] [--out NAME]
    python -m myohemi.bench run-dynamic <controller.py> --quick   # first stroke patient, a smoke test

The controller file is design A's (bench.runner.load_controller): ``assist(P, x) -> {joint: N m}`` or
``make_assist()``, optional NAME, DESCRIPTION. It is wrapped in bench.runner.CheckedLaw (one-line
ControllerError naming the file) and checked on A's probe postures before any episode. In the episode
the law is evaluated at the **current simulated posture** every control step (10 ms), statically
(velocities zeroed, as A evaluates it): ``law_policy``. A controller that needs velocity or time can
instead define ``make_policy(env) -> policy(obs) -> action`` (DrinkExoEnv action: N m on
env.exo_joints, observation layout in envs/README.md); it then has no static law, so --replan and
the A-style probe check do not apply to it.

For each (group, first cohort trial of each subject) the episode (A's Pick -> sip in the healthy
movement time, 1 s hold) is run with zero exoskeleton torque (baseline) and with the controller,
the plan fixed at A's no-device postures; with --replan also with A's postures re-solved under the
law (envs.plan.plan_for_trial(assist=...): the patient adapts its plan to the device statically).
Changes = with device - zero torque, per subject. Outputs under output/bench/<NAME>_dynamic/:
scorecard.csv (one row per subject and plan mode), summary.md, timeseries.npz.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import os
import sys
import time
import warnings
from concurrent.futures import ProcessPoolExecutor

import mujoco
import numpy as np
import pandas as pd

from myohemi.bench.runner import (GROUPS, BenchError, CheckedLaw, ControllerError, _one_line, check_controller,
                                  check_inputs, load_controller)
from myohemi.utils.config import get_path


# ------------------------------------------------------------------ controller
class KeyedLaw(CheckedLaw):
    """CheckedLaw with a stable repr: the plan cache key (envs.plan._plan_file hashes repr(assist)).
    The law's own repr when it is stable (bench.assist laws), else the controller file's content hash
    (a repr with a memory address would miss the cache in every process)."""

    def __init__(self, law, source):
        super().__init__(law, source)
        r = repr(law)
        if " at 0x" in r or r.startswith("<"):
            with open(source, "rb") as fh:
                r = "file-sha1:" + hashlib.sha1(fh.read()).hexdigest()
        self._key = f"CheckedLaw({r})"

    def __repr__(self):
        return self._key


def load_dynamic_controller(path):
    """(law or None, make_policy or None, NAME, DESCRIPTION). law is a KeyedLaw. make_policy: the
    file's optional ``make_policy(env)`` (dynamic controller). Raises ControllerError."""
    path = os.path.abspath(path)
    mp = None
    if os.path.isfile(path):
        spec = importlib.util.spec_from_file_location("bench_dyn_" + hashlib.sha1(path.encode()).hexdigest()[:8], path)
        mod = importlib.util.module_from_spec(spec)
        try:
            spec.loader.exec_module(mod)
        except Exception as e:
            raise ControllerError(f"{path}: loading the file raised {_one_line(e)}") from e
        mp = getattr(mod, "make_policy", None)
        if mp is not None and not callable(mp):
            raise ControllerError(f"{path}: make_policy must be a callable make_policy(env) -> policy(obs)")
        if mp is not None and not (hasattr(mod, "make_assist") or hasattr(mod, "assist")):
            name = str(getattr(mod, "NAME", os.path.splitext(os.path.basename(path))[0]))
            return None, mp, name, str(getattr(mod, "DESCRIPTION", ""))
    law, name, description = load_controller(path)
    return (None if law is None else KeyedLaw(law, path)), mp, name, description


def law_policy(env, law):
    """A static law as a DrinkExoEnv policy: law(P, x) at the observed posture x (obs[:env.n]),
    velocities zero (as A evaluates it), on the env's Posture (its model is the simulation model).
    Torques on joints outside env.exo_joints raise ControllerError (the env must be built with them).
    policy.raw holds the unclipped torques of the last call (saturation is measured from it)."""
    P = env.P
    idx = {j: i for i, j in enumerate(env.exo_joints)}

    def policy(obs):
        x = np.asarray(obs[:env.n], float)
        P.set(x)
        P.d.qvel[:] = 0.0
        P.d.act[:] = 0.0
        P.d.ctrl[:] = 0.0
        mujoco.mj_forward(P.m, P.d)
        a = np.zeros(len(env.exo_joints))
        for j, v in law(P, x).items():
            if j not in idx:
                raise ControllerError(f"{getattr(law, 'source', law)}: torque on {j!r}, not an exoskeleton joint "
                                      f"of the dynamic bench ({', '.join(env.exo_joints)})")
            a[idx[j]] += float(v)
        policy.raw = a
        return a
    policy.raw = None
    return policy


# ------------------------------------------------------------------ one episode
TS_FIELDS = ("t", "x", "x_plan", "tau_exo", "effort", "wrist")      # per step; + slack_norm, max_drive, sync
QUICK_NOTE = "QUICK CHECK — not a result; run without --quick for the scorecard"
ARM_COORDS = ("elv_angle", "shoulder_elv", "shoulder_rot", "elbow_flexion")


def run_episode(env, policy=None):
    """One DrinkExoEnv episode with policy(obs) -> action (None: zero torque). (summary, time series).
    Adds to env.episode_summary(): effort_hold_mean (mean effort rate sum c u^2 over the hold, the
    effort alone), effort_end (last step), costA_hold_mean / costA_end (A's full cost at the state:
    Posture.cost_of(u) + passive_load_cost(x), the quantity A minimises at the sip), and
    exo_saturated_steps (steps where a law_policy torque exceeded the env's limit and was clipped)."""
    from myohemi.controller.drinking import trunk_measures
    hum = mujoco.mj_name2id(env.m, mujoco.mjtObj.mjOBJ_BODY, "humerus")
    env.P.set(np.zeros(env.n))
    mujoco.mj_kinematics(env.m, env.P.d)
    ang0 = trunk_measures(env.m, env.P.d)[0]
    shoulder, trunk = [], []
    obs, _ = env.reset()
    done, sat = False, 0
    while not done:
        a = np.zeros(env.action_space.shape) if policy is None else policy(obs)
        d = env._kin(env.d.qpos)                 # the state the step logs: shoulder centre, chest angles
        shoulder.append(d.xpos[hum].copy())
        ang = trunk_measures(env.m, d)[0]
        trunk.append([ang[k] - ang0[k] for k in ("trunk_forward", "trunk_lateral", "trunk_axial")])
        raw = getattr(policy, "raw", None)
        if raw is not None and np.any(np.abs(raw) > env.action_space.high + 1e-12):
            sat += 1
        obs, _, term, trunc, _ = env.step(a)
        done = term or trunc
    s = env.episode_summary()
    L = env.log
    t = np.asarray(L["t"])
    eff = np.asarray(L["effort"])
    hold = t >= env.T
    # A's full outer cost at each step: sum c (u^2 + w u / (1 - u)) + the passive trunk-load charge
    # (Posture.cost_of + passive_load_cost; A's "cost" column), for the A <-> B comparison (B3)
    with np.errstate(divide="ignore", invalid="ignore"):
        costA = np.array([env.P.cost_of(u) + env.P.passive_load_cost(x) for u, x in zip(L["u"], L["x"])])
    s.update(effort_hold_mean=float(eff[hold].mean()) if hold.any() else np.nan, effort_end=float(eff[-1]),
             costA_hold_mean=float(costA[hold].mean()) if hold.any() else np.nan, costA_end=float(costA[-1]),
             exo_saturated_steps=int(sat))
    ts = {k: np.asarray(L[k], np.float32) for k in TS_FIELDS}
    ts["slack_norm"] = np.linalg.norm(np.asarray(L["slack"]), axis=1).astype(np.float32)
    ts["max_drive"] = np.asarray(L["drive"]).max(axis=1).astype(np.float32)
    ts["synergy_e"] = np.asarray(L["synergy_e"], np.float32)
    ts["shoulder"] = np.asarray(shoulder, np.float32)       # humerus origin (shoulder centre), world m
    ts["trunk_deg"] = np.asarray(trunk, np.float32)         # chest forward/lateral/axial vs upright (A's measures)
    return s, ts


_CTRL = {}


def _controller(path):
    if path not in _CTRL:                       # loaded once per worker process
        _CTRL[path] = load_dynamic_controller(path)
    return _CTRL[path]


def _policy(env, law, make_policy):
    if law is not None:
        return law_policy(env, law)
    if make_policy is not None:
        return make_policy(env)
    return None


def _num(v):
    return isinstance(v, (int, float, np.floating, np.integer)) and not isinstance(v, (bool, np.bool_))


def _plan_cols(env, prefix):
    """A's endpoint postures and costs of the env's plan (deg), for the scorecard."""
    out = {}
    if env.plan_info is None:
        return out
    for ph in ("pick", "drink"):
        out[f"{prefix}A_{ph}_cost"] = env.plan_info[ph]["cost"]
        out[f"{prefix}A_{ph}_ok"] = env.plan_info[ph]["ok"]
    out.update({f"{prefix}sip_{n}": float(np.degrees(v)) for n, v in zip(env.names, env.plan.x1)})
    return out


def subject_job(args):
    """Episodes of one subject: zero torque, the controller with the plan fixed, and (replan) the
    controller with A's postures re-solved under the law. A list of scorecard rows and a dict of time
    series. Never raises: a failure is recorded in the row's error column."""
    controller, group, trial, replan, env_kw = args
    warnings.filterwarnings("ignore", message="Attaching a spec")
    from myohemi.envs.drink_env import DrinkExoEnv
    head = dict(group=group, subject=(trial or "custom").split("_")[0], trial=trial)
    law, mp, _, _ = _controller(controller)
    TS = {}
    try:
        env = DrinkExoEnv(group, trial, **env_kw)
        head["trial"] = env.trial
        s0, ts0 = run_episode(env)
    except Exception as e:
        return [dict(head, plan="fixed", ok=False, base_ok=False, error=f"baseline: {_one_line(e)}")], TS
    TS.update({f"{group}/{env.trial}/zero/{k}": v for k, v in ts0.items()})
    TS[f"{group}/{env.trial}/names"] = np.array(env.names)
    TS[f"{group}/{env.trial}/T"] = np.float32(env.T)
    base = {"base_" + k: v for k, v in s0.items() if k not in ("group", "trial")}
    base.update(_plan_cols(env, "base_"))
    rows = []
    for mode in ("fixed",) + (("replan",) if replan else ()):
        row = dict(head, plan=mode, base_ok=bool(not s0["unstable"]), **base)
        t0 = time.time()
        try:
            if mode == "replan":
                if law is None:
                    raise BenchError("--replan needs a static law assist(P, x) (the controller has none)")
                env_m = DrinkExoEnv(group, env.trial, plan_assist=law, **env_kw)
            else:
                env_m = env
            if law is None and mp is None:
                s1, ts1 = s0, ts0                # no device: the baseline is the device episode
            else:
                s1, ts1 = run_episode(env_m, _policy(env_m, law, mp))
        except Exception as e:
            row.update(ok=False, error=_one_line(e), seconds=time.time() - t0)
            rows.append(row)
            continue
        TS.update({f"{group}/{env.trial}/{mode}/{k}": v for k, v in ts1.items()})
        row.update(ok=bool(not s1["unstable"]), error="")
        row.update({k: v for k, v in s1.items() if k not in ("group", "trial")})
        if mode == "replan":
            row.update(_plan_cols(env_m, ""))
            sh = [abs(row[f"sip_{n}"] - row[f"base_sip_{n}"]) for n in ARM_COORDS if f"sip_{n}" in row]
            row["sip_arm_shift_deg"] = max(sh) if sh else np.nan
        for k, v in s1.items():
            if _num(v) and _num(s0.get(k)) and k not in ("steps", "T_s", "wall_s"):
                row["delta_" + k] = float(v) - float(s0[k])
        rows.append(row)
    return rows, TS


# ------------------------------------------------------------------ summary
MEASURES = (("success", "success (fraction)", 2), ("lips_rim_mm", "lips–rim distance at the end (mm)", 2),
            ("tracking_rms_deg", "tracking RMS, movement (deg)", 2),
            ("hold_drift_max_deg", "max drift in the hold (deg)", 2),
            ("effort_integral", "effort ∫Σc u² dt, episode", 3), ("effort_integral_move", "effort, movement", 3),
            ("effort_hold_mean", "effort rate Σc u², hold mean", 3),
            ("costA_hold_mean", "A's cost rate (effort + reserve + passive charge), hold mean", 3),
            ("slack_integral", "reserve slack ∫‖s‖² dt", 3), ("max_drive", "max received drive", 3),
            ("synergy_e_max", "synergy trigger e, max", 3), ("trunk_excursion_deg", "trunk excursion (deg)", 1),
            ("exo_peak_Nm", "exoskeleton peak torque (N m)", 2), ("exo_rms_Nm", "exoskeleton RMS torque (N m)", 2),
            ("exo_work_pos_J", "device work, positive (J)", 3), ("exo_work_neg_J", "device work, negative (J)", 3))

HEADER = """# Dynamic test-bench scorecard (design B): {name}

{description}

**Read this first.** Design B simulates the movement from Pick to the sip (MuJoCo, muscle activation
dynamics) with a fixed reference patient: computed muscle control on design A's inner problem (A's
effort cost, deficits and drive cap; tracking settling time 0.1 s, not fitted). The patient model is
A's quasi-static posture solver (MyoSuite MyoArm) calibrated on 18 healthy subjects and compared with 7
stroke patients (MHH drinking task, right arms; FMA-UE subscore 16–20 of 20, i.e. mild hand impairment,
not the 66-point scale). Model card: [{card}]({card_rel}); spec: notes/design_B.md.

What B can and cannot claim (notes/design_B.md):
- It can show how a time/velocity-dependent device changes the muscle effort and the feasibility of a
  **planned** movement in a model with A's deficits.
- It cannot predict how a patient changes timing or path in response to a device: the path is
  minimum jerk between A's Pick and sip postures and the duration is the **healthy** mean Pick→Drink
  time (1.576 s) for both groups; the patients' measured mean is {stroke_T} (not imposed, not predicted).
  No learning, fatigue, spasticity (off) or device–human interface dynamics; the device is an ideal
  torque source (clipped at the env's per-joint limits).
- Judged against the MHH data (check B4, output/envs/b4_*.csv): {b4_line}
- Measured feasibility limit (decision.md §16, check B3): in the healthy movement time, 2 of the 7
  stroke model subjects (S1, S3; zero torque) cannot produce the forearm and wrist torques in mid-
  movement (reserve slack up to ~150 N m, pronation/supination and wrist errors up to 55°/42°); S3
  does not reach the sip. Their effort numbers are not comparable with the others' (see Warnings).
- All of design A's limitations carry over (postures from A: stroke shoulder ~13° too high at the sip,
  trunk −18° sideways; muscle-activity changes direction-only). Trunk outputs are not validated.
- Measured artefact (decision.md §16): with gravity support the healthy hold oscillates (shoulder
  commands at ~8 Hz, SD 0.06; the asymmetric activation dynamics rectify it into a +0.036 activation
  bias; hold drift up to 1.84°, below the 2° criterion). Effort changes in the healthy hold under
  gravity support therefore carry this bias.
- Plan modes: **fixed** = A's no-device postures (the device's effect at the same movement: muscle
  only); **replan** = A's postures re-solved under the law, evaluated statically (the patient adapts
  its posture as in A; timing unchanged).

Run: groups {groups}; plan modes {modes}; first cohort trial per subject; {n_ep} device episodes,
{n_fail} failed; code version `{version}`. Changes = with device − zero torque (same plan, same subject),
mean ± SD over subjects (failed episodes excluded). Effort = A's weights, Σ c_i u_i² (voluntary command).
"""


def _fmt(s, digits):
    s = pd.to_numeric(s, errors="coerce").dropna()
    if len(s) == 0:
        return "–"
    if len(s) == 1:
        return f"{s.iloc[0]:.{digits}f}"
    return f"{s.mean():.{digits}f} ± {s.std(ddof=1):.{digits}f}"


def summary_md(S, name, description, args, version, b4_line="see the B4 tables.", stroke_T="1.917 s"):
    from myohemi.bench.runner import MODEL_CARD
    from myohemi.utils.config import get_project_root
    card_rel = os.path.relpath(os.path.join(get_project_root(), MODEL_CARD),
                               os.path.join(get_path("output_dir"), "bench", args["out"]))
    ok = S.ok.fillna(False).astype(bool) & S.base_ok.fillna(False).astype(bool)
    lines = [HEADER.format(name=name, description=description or "(no description)", card=MODEL_CARD,
                           card_rel=card_rel, groups=", ".join(args["groups"]), modes=", ".join(args["modes"]),
                           n_ep=len(S), n_fail=int((~ok).sum()), version=version, b4_line=b4_line,
                           stroke_T=stroke_T)]
    if args.get("quick"):
        lines.insert(0, f"> **{QUICK_NOTE}** (one stroke trial, plan fixed: it shows that the controller loads, "
                        f"runs and changes the episode; n = 1 is no evidence of an effect)\n")
    for (group, mode), T in S.groupby(["group", "plan"], sort=False):
        good = T[ok.loc[T.index]]
        lines.append(f"## {group} · plan {mode}\n")
        lines.append(f"n subjects {good.subject.nunique()} (of {T.subject.nunique()}); episodes ok {len(good)}/{len(T)}; "
                     f"success: zero torque {int(good.get('base_success', pd.Series(dtype=bool)).astype(bool).sum())}, "
                     f"with device {int(good.get('success', pd.Series(dtype=bool)).astype(bool).sum())}\n")
        if mode == "replan" and "sip_arm_shift_deg" in good and len(good):
            lines.append(f"A's sip posture under the law vs without (largest |change| over the arm coordinates): "
                         f"median {good.sip_arm_shift_deg.median():.1f}°, max {good.sip_arm_shift_deg.max():.1f}°; "
                         f"A's sip cost change {_fmt(good.A_drink_cost - good.base_A_drink_cost, 3)}.\n")
        lines.append("| measure | zero torque | with device | change |")
        lines.append("|---|---|---|---|")
        for key, label, dg in MEASURES:
            if key not in good and "base_" + key not in good:
                continue
            cell = lambda c: _fmt(good[c].astype(float), dg) if c in good else "–"
            lines.append(f"| {label} | {cell('base_' + key)} | {cell(key)} | {cell('delta_' + key)} |")
        lines.append("")
    lines.append("## Warnings\n")
    warn = []
    for _, r in S.iterrows():
        tag = f"{r.group} {r.trial} plan {r.plan}"
        if isinstance(r.get("error"), str) and r.get("error"):
            warn.append(f"- FAILED: {tag}: {r.error}")
            continue
        for which, p in (("zero torque", "base_"), ("with device", "")):
            if bool(r.get(p + "unstable", False)):
                warn.append(f"- UNSTABLE (non-finite state), {which}: {tag}")
            if r.get(p + "success") is not None and not bool(r.get(p + "success")):
                warn.append(f"- SIP NOT REACHED, {which}: {tag}: lips–rim {r.get(p + 'lips_rim_mm', np.nan):.1f} mm, "
                            f"tilt error {r.get(p + 'tilt_error_deg', np.nan):.1f}°")
            v = r.get(p + "hold_drift_max_deg", np.nan)
            if v == v and v >= 2.0:
                warn.append(f"- HOLD DRIFT ≥ 2° (check B2's criterion), {which}: {tag}: {v:.2f}° ({r.get(p + 'hold_drift_coord')})")
            v = r.get(p + "slack_max_Nm", np.nan)
            if v == v and v > 1e-3:
                warn.append(f"- RESERVE SLACK (force the muscles could not produce), {which}: {tag}: max {v:.3g} N m")
        v = r.get("exo_saturated_steps", 0)
        if v == v and v and v > 0:
            warn.append(f"- DEVICE TORQUE CLIPPED at the env limits in {int(v)} steps: {tag}")
    lines += warn or ["None."]
    return "\n".join(lines) + "\n"


# ------------------------------------------------------------------ run
def quick_trial():
    from myohemi.controller.drinking import cohort_trials
    return cohort_trials("stroke", first_only=True)[0]


def run_dynamic(controller, groups=("stroke",), replan=(), jobs=3, out=None, quick=False, trials=None,
                env_kwargs=None, write=True):
    """Score a controller file in the dynamic episode (module docstring). replan: the groups (or True:
    all selected groups) also run with A's postures re-solved under the law. trials: {group: [trial ids]}
    (default: the first cohort trial per subject; quick: the first stroke patient, plan fixed).
    env_kwargs: extra DrinkExoEnv arguments (tests: endpoints/T/hold to bypass A's plan). jobs <= 1:
    serial in this process. Returns (scorecard DataFrame, summary markdown, time series dict)."""
    from myohemi.controller.drinking import _one_thread, cohort_trials
    from myohemi.bench.runner import code_version
    law, mp, name, description = load_dynamic_controller(controller)
    controller = os.path.abspath(controller)
    if law is not None:
        check_controller(law, controller, ("pick", "drink"))
    replan = tuple(groups) if replan is True else tuple(replan or ())
    if replan and law is None:
        raise BenchError("--replan needs a static law assist(P, x) or make_assist() (A re-solves the postures under it)")
    env_kwargs = dict(env_kwargs or {})
    if quick:
        groups, replan, trials = ("stroke",), (), {"stroke": [quick_trial()]}
        out = (out or name) + "_dynamic_quick"
    out = out or name + "_dynamic"
    trials = trials or {g: cohort_trials(g, first_only=True) for g in groups}
    if "endpoints" not in env_kwargs:
        check_inputs([(g, t) for g in groups for t in trials[g]])
    todo = [(controller, g, t, g in replan, env_kwargs) for g in groups for t in trials[g]]
    print(f"{len(todo)} subjects, plan fixed{' + replan (' + ', '.join(replan) + ')' if replan else ''} "
          f"({jobs} workers)", flush=True)
    t0 = time.time()
    results = []
    if jobs <= 1:
        for a in todo:
            results.append(subject_job(a))
            print(f"  {a[1]} {a[2]}: {time.time() - t0:.0f} s", flush=True)
    else:
        with ProcessPoolExecutor(max_workers=jobs, initializer=_one_thread) as ex:
            for a, r in zip(todo, ex.map(subject_job, todo)):
                results.append(r)
                print(f"  {a[1]} {a[2]}: {time.time() - t0:.0f} s", flush=True)
    rows, TS = [], {}
    for rs, ts in results:
        rows += rs
        TS.update(ts)
    S = pd.DataFrame(rows)
    first = ["group", "subject", "trial", "plan", "ok", "base_ok", "error", "success", "base_success",
             "costA_hold_mean", "base_costA_hold_mean", "delta_costA_hold_mean", "effort_hold_mean",
             "base_effort_hold_mean", "delta_effort_hold_mean"]
    S = S[[c for c in first if c in S] + [c for c in S.columns if c not in first]]
    args = dict(groups=groups, modes=("fixed", f"replan ({', '.join(replan)})") if replan else ("fixed",), out=out,
                quick=quick)
    d = os.path.join(get_path("output_dir"), "bench", out)
    if write:                                    # the results first: a summary failure must not lose them
        os.makedirs(d, exist_ok=True)
        S.to_csv(os.path.join(d, "scorecard.csv"), index=False, float_format="%.6g")
        np.savez_compressed(os.path.join(d, "timeseries.npz"), **TS)
    md = summary_md(S, name, description, args, code_version(), **_b4_notes())
    if write:
        with open(os.path.join(d, "summary.md"), "w") as f:
            f.write(md)
        print(f"{len(S)} rows, {time.time() - t0:.0f} s -> {d}")
    return S, md, TS


def _b4_notes():
    """B4 results for the summary header, read from output/envs/b4_summary.csv when it exists."""
    f = os.path.join(get_path("output_dir"), "envs", "b4_summary.csv")
    out = {}
    if not os.path.exists(f):
        return out
    B = pd.read_csv(f)
    def g(k):
        v = B.loc[B.key == k, "value"]
        return v.iloc[0] if len(v) else None
    if g("stroke_T_mean_s") is not None:
        f = lambda k: float(g(k))
        try:
            f("stroke_T_median_s"), f("mannwhitney_p")
        except (TypeError, ValueError):
            return {}
        out["stroke_T"] = (f"{f('stroke_T_mean_s'):.2f} ± {f('stroke_T_sd_s'):.2f} s (median {f('stroke_T_median_s'):.2f}, "
                           f"range {f('stroke_T_min_s'):.2f}–{f('stroke_T_max_s'):.2f}; {int(f('stroke_T_n'))} subjects) vs "
                           f"healthy {f('healthy_T_mean_s'):.2f} ± {f('healthy_T_sd_s'):.2f} s (median "
                           f"{f('healthy_T_median_s'):.2f}), Mann–Whitney p = {f('mannwhitney_p'):.2f}")
    if g("line") is not None:
        out["b4_line"] = str(g("line"))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m myohemi.bench run-dynamic",
                                 description="Dynamic exoskeleton test bench (design B): score a controller in the "
                                             "simulated Pick -> sip movement")
    ap.add_argument("controller", help="Python file defining assist (or make_assist()), optional make_policy(env), "
                                       "NAME, DESCRIPTION (docs/BENCH_GUIDE.md)")
    ap.add_argument("--groups", nargs="+", choices=GROUPS, help="default: stroke")
    ap.add_argument("--quick", action="store_true",
                    help="smoke test, not a result: the first stroke patient, plan fixed (2 episodes; A's plan is "
                         "solved once, ~5 min, if not cached); output <NAME>_dynamic_quick")
    ap.add_argument("--replan", nargs="*", choices=GROUPS, metavar="GROUP",
                    help="also re-solve A's Pick and sip postures under the law (the patient adapts its plan), for "
                         "the given groups (none given: every selected group); ~5-8 min per subject uncached")
    ap.add_argument("--jobs", type=int, default=3)
    ap.add_argument("--out", help="output name (default <NAME>_dynamic; with --quick, <NAME>_dynamic_quick)")
    a = ap.parse_args(argv)
    if a.quick and (a.groups or a.replan is not None):
        ap.error("--quick fixes the selection; drop --groups/--replan")
    try:
        groups = tuple(a.groups or ["stroke"])
        replan = () if a.replan is None else tuple(a.replan or groups)
        _, md, _ = run_dynamic(a.controller, groups, replan, a.jobs, a.out, a.quick)
    except ControllerError as e:
        sys.exit(f"bench: controller error: {e}")
    except BenchError as e:
        sys.exit(f"bench: {e}")
    print(md)


if __name__ == "__main__":
    main()
