"""
Calibrate the controller on the healthy subjects (decision.md 11d).

    python -m myohemi.controller.calibrate           # reads output/posture/calib/*.csv

Two parameters, w (force-reserve weight) and the trunk factor (relative cost of
trunk effort), are chosen on a grid by leave-one-subject-out: for each healthy
subject, the grid point with the lowest error over the other subjects is applied
to the held-out subject. The error of a solve is the mean over the validation
measures (``drinking.VALIDATION_MEASURES``) and both phases of the squared
difference predicted - measured, each divided by that measure's across-subject
standard deviation in that phase (so degrees and millimetres count alike). Solves
that did not meet all constraints count as missing; a grid point missing any of a
subject's phases is not eligible for that subject.
"""
from __future__ import annotations

import glob
import os
import re

import numpy as np
import pandas as pd

from myohemi.controller.drinking import VALIDATION_MEASURES
from myohemi.utils.config import get_path

CALIB_DIR = os.path.join(get_path("output_dir"), "posture", "calib")


def load_grid(pattern="healthy_first_w*_tf*.csv"):
    frames = []
    for f in sorted(glob.glob(os.path.join(CALIB_DIR, pattern))):
        T = pd.read_csv(f, dtype={"subject": str})
        frames.append(T)
    return pd.concat(frames, ignore_index=True)


def subject_errors(G):
    """Normalised squared error per (w, trunk_factor, subject); NaN where a solve failed."""
    G = G.copy()
    sd = {(ph, k): G[G.phase == ph].groupby("subject")[f"meas_{k}"].first().std()
          for ph in G.phase.unique() for k in VALIDATION_MEASURES}
    for k in VALIDATION_MEASURES:
        G[f"e_{k}"] = [((p - m) / sd[(ph, k)]) ** 2 for p, m, ph in zip(G[f"pred_{k}"], G[f"meas_{k}"], G.phase)]
    G["err"] = G[[f"e_{k}" for k in VALIDATION_MEASURES]].mean(axis=1).where(G.ok)
    E = G.groupby(["w", "trunk_factor", "subject"]).err.agg(lambda v: v.mean() if v.notna().all() else np.nan)
    return E.unstack("subject")                       # rows: grid points, columns: subjects


def leave_one_out(E):
    """Held-out error per subject with the grid point chosen on the others."""
    rows = []
    for s in E.columns:
        others = E.drop(columns=s)
        score = others.mean(axis=1, skipna=False)      # a point must work for every other subject
        best = score.idxmin()
        rows.append(dict(subject=s, w=best[0], trunk_factor=best[1], train_error=score.min(),
                         heldout_error=E.loc[best, s]))
    return pd.DataFrame(rows)


def main():
    G = load_grid()
    E = subject_errors(G)
    print("mean error per grid point (over subjects; NaN = some solve failed):")
    print(E.mean(axis=1, skipna=False).unstack("trunk_factor").round(3))
    L = leave_one_out(E)
    print("\nleave-one-subject-out choices:")
    print(L.groupby(["w", "trunk_factor"]).size().rename("times chosen"))
    print(f"held-out error: mean {L.heldout_error.mean():.3f}, median {L.heldout_error.median():.3f}")
    out = os.path.join(CALIB_DIR, "loo.csv")
    L.round(4).to_csv(out, index=False)
    return E, L


if __name__ == "__main__":
    main()


# ---------------------------------------------------------------- rim height (decision.md 13)
RIM_GRID_MM = (20, 35, 50, 65, 80)          # glass 100 mm high: rim 20-80 mm above the MCP line
RIM_MEASURES = ("wrist_medial_mm", "wrist_forward_mm", "wrist_up_mm")


def run_rim_grid(grid=RIM_GRID_MM, jobs=None):
    """Healthy, first trial per subject, Drink only, task-defined (sip) at each rim height, with
    the healthy core model (drinking.DEFICITS["healthy"], neck drinking.NECK_CORE: free);
    one process pool over all (height, trial) jobs. Writes one csv per height. Earlier grids:
    calib/rim_neck_free/ (2026-11-27, no co-contraction), calib/rim_neck_m31/ (head -31.3 deg)."""
    from concurrent.futures import ProcessPoolExecutor
    from myohemi.controller.drinking import (DEFICITS, NECK_CORE, TRUNK_FACTOR_FROZEN, W_FROZEN, _job, _one_thread,
                                             cohort_trials)
    trials = cohort_trials("healthy", first_only=True)
    args = [("healthy", t, W_FROZEN, 0.25, TRUNK_FACTOR_FROZEN, None, h / 1000.0, ("drink",), NECK_CORE,
             DEFICITS["healthy"]) for h in grid for t in trials]
    with ProcessPoolExecutor(max_workers=jobs or os.cpu_count(), initializer=_one_thread) as ex:
        rows = [r for rs in ex.map(_job, args) for r in rs]
    T = pd.DataFrame(rows)
    os.makedirs(CALIB_DIR, exist_ok=True)
    for h, g in T.groupby("rim_height_mm"):
        g.round(4).to_csv(os.path.join(CALIB_DIR, f"rim_healthy_first_rim{h:g}.csv"), index=False)
    return T


def rim_errors(G):
    """Mean squared wrist error (mm^2, over medial/forward/up, relative to the shoulder) per
    (rim height, subject); NaN where the solve failed."""
    G = G.copy()
    G["err"] = sum((G[f"pred_{k}"] - G[f"meas_{k}"]) ** 2 for k in RIM_MEASURES) / len(RIM_MEASURES)
    G["err"] = G.err.where(G.ok)
    return G.groupby(["rim_height_mm", "subject"]).err.mean().unstack("subject")


def calibrate_rim():
    G = load_grid("rim_healthy_first_rim*.csv")
    E = rim_errors(G)
    print("RMS wrist error (mm) per rim height:\n", np.sqrt(E.mean(axis=1, skipna=False)).round(1))
    rows = []
    for s in E.columns:
        score = E.drop(columns=s).mean(axis=1, skipna=False)
        best = score.idxmin()
        rows.append(dict(subject=s, rim_height_mm=best, heldout_rms_mm=np.sqrt(E.loc[best, s])))
    L = pd.DataFrame(rows)
    print(L.groupby("rim_height_mm").size().rename("times chosen"))
    L.round(2).to_csv(os.path.join(CALIB_DIR, "rim_loo.csv"), index=False)
    return E, L


# ---------------------------------------------------------------- head angle (decision.md 13)
NECK_GRID_DEG = (20.0, 10.0, 0.0, -10.0, -20.0, -31.3)   # + bowed, - tipped back; -31.3 = Nakatake
RIM_NOMINAL_MM = 50                                      # grip at mid-glass (glass 100 mm)


def run_neck_grid(grid=NECK_GRID_DEG, rim_mm=RIM_NOMINAL_MM, jobs=None):
    """Healthy, first trial per subject, sip with the head held at each angle (one for everyone)."""
    from concurrent.futures import ProcessPoolExecutor
    from myohemi.controller.drinking import TRUNK_FACTOR_FROZEN, W_FROZEN, _job, _one_thread, cohort_trials
    trials = cohort_trials("healthy", first_only=True)
    args = [("healthy", t, W_FROZEN, 0.25, TRUNK_FACTOR_FROZEN, None, rim_mm / 1000.0, ("drink",), n)
            for n in grid for t in trials]
    with ProcessPoolExecutor(max_workers=jobs or os.cpu_count(), initializer=_one_thread) as ex:
        rows = [r for rs in ex.map(_job, args) for r in rs]
    T = pd.DataFrame(rows)
    os.makedirs(CALIB_DIR, exist_ok=True)
    T.round(4).to_csv(os.path.join(CALIB_DIR, f"neck_healthy_first_rim{rim_mm}.csv"), index=False)
    return T


def calibrate_neck(rim_mm=RIM_NOMINAL_MM):
    G = pd.read_csv(os.path.join(CALIB_DIR, f"neck_healthy_first_rim{rim_mm}.csv"), dtype={"subject": str})
    G["err"] = (sum((G[f"pred_{k}"] - G[f"meas_{k}"]) ** 2 for k in RIM_MEASURES) / len(RIM_MEASURES)).where(G.ok)
    E = G.groupby(["neck_deg", "subject"]).err.mean().unstack("subject")
    print("RMS wrist error (mm) per head angle:\n", np.sqrt(E.mean(axis=1, skipna=False)).round(1))
    rows = []
    for s in E.columns:
        score = E.drop(columns=s).mean(axis=1, skipna=False)
        best = score.idxmin()
        rows.append(dict(subject=s, neck_deg=best, heldout_rms_mm=np.sqrt(E.loc[best, s])))
    L = pd.DataFrame(rows)
    print(L.groupby("neck_deg").size().rename("times chosen"))
    L.round(2).to_csv(os.path.join(CALIB_DIR, f"neck_loo_rim{rim_mm}.csv"), index=False)
    return E, L


# ---------------------------------------------------------------- co-contraction (decision.md 14)
ELBOW_PAIR = ("elbow_flexor", "elbow_extensor")
EMG_ELBOW_GAIN = {"healthy": 0.25, "stroke": 0.70}      # cocontraction_emg, task 12: median over subjects (of trial means)


def run_cocontraction_grid(healthy_k=(0.15, 0.25, 0.35), stroke_k=(0.5, 0.7, 0.9), jobs=None,
                           out_name="cocontraction_grid.csv"):
    """Elbow flexor -> extensor coupling: healthy first trials (no deficit) and all stroke trials
    (McCrea weakness), Pick and Drink (frozen sip), one pool. Writes calib/<out_name>. An empty
    k tuple skips that group."""
    from concurrent.futures import ProcessPoolExecutor
    from myohemi.controller.drinking import (NECK_SIP_DEG, RIM_HEIGHT_FROZEN, TRUNK_FACTOR_FROZEN, W_FROZEN, _job,
                                             _one_thread, cohort_trials)
    args = []
    for group, ks, first, wk in (("healthy", healthy_k, True, None), ("stroke", stroke_k, False, "mccrea")):
        for k in ks:
            for t in cohort_trials(group, first_only=first):
                args.append((group, t, W_FROZEN, 0.25, TRUNK_FACTOR_FROZEN, wk, RIM_HEIGHT_FROZEN, ("pick", "drink"),
                             NECK_SIP_DEG, {"cocontraction": {ELBOW_PAIR: k}}))
    with ProcessPoolExecutor(max_workers=jobs or os.cpu_count(), initializer=_one_thread) as ex:
        rows = [r for rs in ex.map(_job, args) for r in rs]
    T = pd.DataFrame(rows)
    T.round(5).to_csv(os.path.join(CALIB_DIR, out_name), index=False)
    return T


def cocontraction_gains(T=None):
    """Simulated elbow gain per subject (slope through the origin of triceps on biceps activation
    over the phases, as the EMG analysis over time samples), averaged over subjects."""
    if T is None:
        T = pd.read_csv(os.path.join(CALIB_DIR, "cocontraction_grid.csv"), dtype={"subject": str})
    k = "k_elbow_flexor_elbow_extensor"
    # by weakness too: full_model.csv holds the stroke model and the no-deficit model on the same patients
    # (grouping by group alone mixed them; decision.md 18, 2026-12-22)
    T = T.assign(weakness=T.weakness.fillna("none")) if "weakness" in T else T.assign(weakness="-")
    S = (T[T.ok].groupby(["group", "weakness", k, "subject"])
         .apply(lambda g: float(g.pred_a_triceps @ g.pred_a_biceps / (g.pred_a_biceps @ g.pred_a_biceps)) if (g.pred_a_biceps > 0).any() else np.nan)
         .rename("gain").reset_index())
    out = S.groupby(["group", "weakness", k]).gain.agg(["mean", "median", "std", "count"])
    print(out.round(3))
    return S, out


# ---------------------------------------------------------------- flexor synergy (decision.md 14)
# Dewald & Beer 2001 Fig. 4 (read from the figure, approximate): elbow flexion torque generated
# during maximal shoulder abduction (shoulder ~80 deg abducted, elbow 90 deg), as a fraction of
# maximal elbow-flexion torque: healthy 0.44, paretic 0.85 (notes/literature_values.csv).
DEWALD_POSE = {"elv_angle": 0, "shoulder_elv": 80, "elbow_flexion": 90}
DEWALD_SECONDARY = {"healthy": 0.44, "stroke": 0.85}


def secondary_elbow_flexion(m, synergy=None, cocontraction=None, pose=DEWALD_POSE, axis="elevation"):
    """Dewald & Beer's test on the model: maximal shoulder abduction (every muscle with an
    abduction moment fully commanded, the others not), the coupled drive clipped at 1 as in the
    excitation stages, chained synergy -> co-contraction, the synergy with posture-dependent
    weights (as in the posture solver); returns the elbow flexion torque then / the subject's own
    maximal elbow-flexion torque (with the same coupling), and the torques (Nm). axis: the synergy's
    trigger axis (PostureSynergy; "anterior" for the review R3 specification curve, decision.md 18)."""
    import mujoco
    from myohemi.controller.drinking import coupling_matrix_for
    from myohemi.impairment.strength import _active_force, _muscles
    from myohemi.impairment.synergy import PostureSynergy
    from myohemi.impairment.weakness import actions
    mus = _muscles(m)
    A, F = actions(m, [pose]), _active_force(m, pose)
    abd, elb = A["abd"][mus] * F[mus], A["elbow_flexion"][mus] * F[mus]
    abd[np.abs(abd) < 1e-6 * np.abs(abd).max()] = 0.0      # least-squares round-off (as synergy.abduction_weights)
    u = (abd > 0).astype(float)
    Ccc = coupling_matrix_for(m, cocontraction)
    Ccc = np.zeros((m.nu, m.nu)) if Ccc is None else Ccc
    C = np.zeros((m.nu, m.nu))
    if synergy:
        d = mujoco.MjData(m)
        d.qpos[:] = m.qpos0
        for j in range(m.njnt):
            n = mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_JOINT, j)
            if n in pose:
                d.qpos[m.jnt_qposadr[j]] = np.radians(pose[n])
        mujoco.mj_forward(m, d)
        C = PostureSynergy(m, synergy, axis=axis).matrix(d)
    def chain(u, Csyn):
        a = np.clip(u + Csyn[np.ix_(mus, mus)] @ u, 0.0, 1.0)     # synergy stage (order 60)
        return np.clip(a + Ccc[np.ix_(mus, mus)] @ a, 0.0, 1.0)   # then co-contraction (order 70)
    a = chain(u, C)
    tau_abd, tau_elb = float(abd @ a), float(elb @ a)
    # the subject's own maximal elbow flexion (Dewald's normaliser): every elbow flexor fully
    # commanded, through the same coupling (no abduction effort, so no synergy drive)
    tau_elb_max = float(elb @ chain((elb > 0).astype(float), np.zeros_like(C)))
    return tau_elb / tau_elb_max, dict(abduction=tau_abd, elbow=tau_elb, elbow_max=tau_elb_max)


def secondary_elbow_flexion_free(m, cocontraction=None, pose=DEWALD_POSE, hold_other=False):
    """Dewald & Beer's test with every muscle free (review R3 T2, decision.md 18): the voluntary command
    u in [0, 1] that maximises the shoulder abduction moment, solved as a linear programme, the received
    drive (I + C_cc) u <= 1, no synergy. hold_other: also hold the shoulder's flexion-extension and
    rotation moments at 0 ("pure" abduction). Ties among the maximisers are broken by the least total
    command (second LP). Returns the elbow flexion torque / maximal elbow flexion (as
    secondary_elbow_flexion) and the torques (Nm) and the commanded muscles."""
    import mujoco
    from scipy.optimize import linprog
    from myohemi.controller.drinking import coupling_matrix_for
    from myohemi.impairment.strength import _active_force, _muscles
    from myohemi.impairment.weakness import actions
    mus = _muscles(m)
    A, F = actions(m, [pose]), _active_force(m, pose)
    act = {k: A[k][mus] * F[mus] for k in ("abd", "flex", "introt", "elbow_flexion")}
    Ccc = coupling_matrix_for(m, cocontraction)
    M = np.eye(len(mus)) + (np.zeros((len(mus), len(mus))) if Ccc is None else Ccc[np.ix_(mus, mus)])
    abd, elb = act["abd"] @ M, act["elbow_flexion"] @ M          # per unit command
    eq = (np.vstack([act["flex"] @ M, act["introt"] @ M]), np.zeros(2)) if hold_other else (None, None)
    bounds = [(0.0, 1.0)] * len(mus)
    r1 = linprog(-abd, A_ub=M, b_ub=np.ones(len(mus)), A_eq=eq[0], b_eq=eq[1], bounds=bounds, method="highs")
    if not r1.success:
        raise RuntimeError(r1.message)
    best = -r1.fun
    r2 = linprog(np.ones(len(mus)), A_ub=np.vstack([M, -abd]), b_ub=np.r_[np.ones(len(mus)), -best * (1 - 1e-9)],
                 A_eq=eq[0], b_eq=eq[1], bounds=bounds, method="highs")
    u = r2.x if r2.success else r1.x
    a = M @ u
    names = [mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_ACTUATOR, int(i)) for i in mus]
    chain = lambda v: np.clip(v + (M - np.eye(len(mus))) @ np.clip(v, 0, 1), 0.0, 1.0)
    tau_elb_max = float(act["elbow_flexion"] @ chain((act["elbow_flexion"] > 0).astype(float)))
    return float(act["elbow_flexion"] @ a) / tau_elb_max, dict(
        abduction=float(act["abd"] @ a), elbow=float(act["elbow_flexion"] @ a), elbow_max=tau_elb_max,
        flexion=float(act["flex"] @ a), rotation=float(act["introt"] @ a),
        commanded={n: round(float(v), 4) for n, v in zip(names, u) if v > 1e-6})


def calibrate_synergy(targets=("elbow_flexor", "forearm_supinator", "wrist_flexor"), k_cc=None, profile="mccrea"):
    """Synergy gain k (same for the on-by-default targets) reproducing Dewald's healthy and paretic
    secondary elbow flexion, on the reference model (healthy) and with McCrea weakness (stroke)."""
    from scipy.optimize import brentq
    from myohemi.impairment.strength import apply_strength, fit_strength
    from myohemi.models.seated import seated_model
    k_cc = k_cc or {"healthy": 0.27, "stroke": 1.04}
    out = {}
    for group in ("healthy", "stroke"):
        m = seated_model()
        if group == "stroke":
            apply_strength(m, fit_strength(m, profile=profile)[0])
        cc = {ELBOW_PAIR: k_cc[group]}
        f = lambda k: secondary_elbow_flexion(m, {t: k for t in targets}, cc)[0] - DEWALD_SECONDARY[group]
        ks = np.linspace(0, 3, 61)
        fr = [f(k) + DEWALD_SECONDARY[group] for k in ks]
        print(group, "fraction vs k:", [(round(k, 2), round(v, 3)) for k, v in zip(ks[::6], fr[::6])])
        if f(3.0) < 0:
            print(group, "target", DEWALD_SECONDARY[group], "not reachable: max", round(max(fr), 3))
            out[group] = dict(k=np.nan, fraction_max=max(fr))
            continue
        k = brentq(f, 0.0, 3.0)
        frac, tau = secondary_elbow_flexion(m, {t: k for t in targets}, cc)
        out[group] = dict(k=k, fraction=frac, **tau, fraction_without=secondary_elbow_flexion(m, None, cc)[0])
        print(group, {a: round(b, 3) for a, b in out[group].items()})
    return out


def run_cocontraction_grid_with_synergy(healthy_k=(0.8, 1.6, 2.4), stroke_k=(0.5, 0.8, 1.1), jobs=None,
                                        out_name="cocontraction_grid_synergy.csv"):
    """As run_cocontraction_grid, with each group's calibrated synergy on (drinking.DEFICITS)."""
    from concurrent.futures import ProcessPoolExecutor
    from myohemi.controller.drinking import (DEFICITS, NECK_SIP_DEG, RIM_HEIGHT_FROZEN, TRUNK_FACTOR_FROZEN, W_FROZEN,
                                             _job, _one_thread, cohort_trials)
    args = []
    for group, ks, first, wk in (("healthy", healthy_k, True, None), ("stroke", stroke_k, False, "mccrea")):
        for k in ks:
            for t in cohort_trials(group, first_only=first):
                args.append((group, t, W_FROZEN, 0.25, TRUNK_FACTOR_FROZEN, wk, RIM_HEIGHT_FROZEN, ("pick", "drink"),
                             NECK_SIP_DEG, {"cocontraction": {ELBOW_PAIR: k}, "synergy": DEFICITS[group].get("synergy")}))
    with ProcessPoolExecutor(max_workers=jobs or os.cpu_count(), initializer=_one_thread) as ex:
        rows = [r for rs in ex.map(_job, args) for r in rs]
    T = pd.DataFrame(rows)
    T.round(5).to_csv(os.path.join(CALIB_DIR, out_name), index=False)
    return T


# ---------------------------------------------------------------- Ellis et al. 2007 dual task (decision.md 14)
# Hold a fraction of maximal shoulder abduction (+-15%, the protocol's target window) and maximise
# elbow flexion or extension, each normalised by the same arm's single-task maximum. Positions:
# 2 = 75 deg abduction, 40 deg horizontal adduction, elbow 90; 4 = 20 deg abduction, coronal, elbow 90.
ELLIS_POSITIONS = {"pos2": {"elv_angle": 40, "shoulder_elv": 75, "elbow_flexion": 90},
                   "pos4": {"elv_angle": 0, "shoulder_elv": 20, "elbow_flexion": 90}}
# Measured (Ellis et al. 2007 text): best elbow torque / single-task MVT; stroke n = 8, controls
# "regardless of abduction level" flexion 0.71-0.84, extension 0.64-0.76. None = not reported.
ELLIS_DUAL = {("stroke", "pos2", "extension"): (0.32, None, -0.07),
              ("stroke", "pos4", "extension"): (0.14, None, -0.08),
              ("stroke", "pos2", "flexion"): (0.50, 0.67, 0.76),
              ("stroke", "pos4", "flexion"): (0.59, 0.77, 0.75)}


def _dual_task_problem(m, pose, deficits):
    """Abduction (about the synergy's elevation axis) and elbow-flexion torque per unit command,
    and the drive matrix (I + C_cc)(I + C_syn), over the muscles at `pose` (qpos set directly)."""
    import mujoco
    from myohemi.controller.drinking import coupling_matrix_for
    from myohemi.impairment.strength import _active_force, _muscles
    from myohemi.impairment.synergy import PostureSynergy
    from myohemi.impairment.weakness import actions
    mus = _muscles(m)
    F = _active_force(m, pose)
    elb = actions(m, [pose])["elbow_flexion"] * F
    d = mujoco.MjData(m)
    d.qpos[:] = m.qpos0
    for j in range(m.njnt):
        n = mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_JOINT, j)
        if n in pose:
            d.qpos[m.jnt_qposadr[j]] = np.radians(pose[n])
    mujoco.mj_forward(m, d)
    syn = deficits.get("synergy")
    S = PostureSynergy(m, syn or {"elbow_flexor": 0.0})
    R = np.zeros((m.nu, m.nv))
    mujoco.mju_sparse2dense(R, d.actuator_moment, d.moment_rownnz, d.moment_rowadr, d.moment_colind)
    A = np.stack([d.xaxis[j] for j in S.gh], axis=1)
    abd = ((-R[:, [m.jnt_dofadr[j] for j in S.gh]] @ np.linalg.pinv(A)) @ S.abduction_axis(d)) * F
    n = len(mus)
    Csyn = S.matrix(d)[np.ix_(mus, mus)] if syn else np.zeros((n, n))
    Ccc = coupling_matrix_for(m, deficits.get("cocontraction"))
    Ccc = np.zeros((n, n)) if Ccc is None else Ccc[np.ix_(mus, mus)]
    M = (np.eye(n) + Ccc) @ (np.eye(n) + Csyn)
    return abd[mus] @ M, elb[mus] @ M, M


def _max_torque(c, M, band=None):
    """max c.u over commands 0 <= u <= 1 with received drive M u <= 1 (and lo <= g.u <= hi)."""
    from scipy.optimize import linprog
    A, b = [M], [np.ones(len(c))]
    if band is not None:
        g, lo, hi = band
        A += [g[None], -g[None]]
        b += [[hi], [-lo]]
    r = linprog(-c, A_ub=np.vstack(A), b_ub=np.concatenate(b), bounds=[(0, 1)] * len(c), method="highs")
    return -r.fun if r.status == 0 else np.nan


def ellis_dual_task(m, deficits, levels=(0.25, 0.5, 0.75), tol=0.15):
    """Ellis et al. 2007's dual task on model m with coupling `deficits` (drinking.DEFICITS form)."""
    rows = []
    for pos, pose in ELLIS_POSITIONS.items():
        ga, ge, M = _dual_task_problem(m, pose, deficits)
        mvt = dict(abd=_max_torque(ga, M), flexion=_max_torque(ge, M), extension=_max_torque(-ge, M))
        for p in levels:
            band = (ga, (1 - tol) * p * mvt["abd"], (1 + tol) * p * mvt["abd"])
            rows.append(dict(position=pos, level=p, flexion=_max_torque(ge, M, band) / mvt["flexion"],
                             extension=_max_torque(-ge, M, band) / mvt["extension"],
                             mvt_abd_nm=mvt["abd"], mvt_flexion_nm=mvt["flexion"], mvt_extension_nm=mvt["extension"]))
    return pd.DataFrame(rows)


def run_ellis_dual_task(out_name="ellis_dual_task.csv"):
    """Both groups' models, with and without their synergy. Writes calib/ellis_dual_task.csv."""
    from myohemi.controller.drinking import DEFICITS, WEAKNESS_PROFILE
    from myohemi.impairment.strength import apply_strength, fit_strength
    from myohemi.models.seated import seated_model
    mh, ms = seated_model(), seated_model()
    apply_strength(ms, fit_strength(ms, profile=WEAKNESS_PROFILE)[0])
    out = []
    for group, m in (("healthy", mh), ("stroke", ms)):
        full = DEFICITS[group]
        for label, deficits in (("full", full), ("no synergy", {"cocontraction": full["cocontraction"]})):
            T = ellis_dual_task(m, deficits)
            out.append(T.assign(group=group, model=label))
    T = pd.concat(out, ignore_index=True)
    os.makedirs(CALIB_DIR, exist_ok=True)
    T.round(4).to_csv(os.path.join(CALIB_DIR, out_name), index=False)
    return T


# ---------------------------------------------------------------- grip -> wrist co-contraction (decision.md 14)
# MHH EMG, task 12, healthy subject medians (no stroke difference): ECU per FDS, FCR and FCU per ECU.
EMG_GRIP_WRIST = {("flexor_digitorum_superficialis", "extensor_carpi_ulnaris"): 2.10,
                  ("extensor_carpi_ulnaris", "flexor_carpi_radialis"): 0.54,
                  ("extensor_carpi_ulnaris", "flexor_carpi_ulnaris"): 0.33}
GRIP_FRICTION = 1.0     # provisional (decision.md 14)


def run_grip_wrist_grid(k_ext=(1.5, 2.5), k_flex=((0.4, 0.25), (0.7, 0.45)), jobs=None,
                        out_name="grip_wrist_grid.csv"):
    """Healthy first trials, Pick and Drink, grip on, healthy coupling (drinking.DEFICITS) plus the
    grip -> wrist coupling at each (k_ext, (k_FCR, k_FCU)). Writes calib/<out_name>."""
    from concurrent.futures import ProcessPoolExecutor
    from myohemi.controller.drinking import (DEFICITS, NECK_SIP_DEG, RIM_HEIGHT_FROZEN, TRUNK_FACTOR_FROZEN, W_FROZEN,
                                             _job, _one_thread, cohort_trials)
    args = []
    for ke in k_ext:
        for kr, ku in k_flex:
            extra = dict(DEFICITS["healthy"], grip={"friction": GRIP_FRICTION},
                         grip_wrist={"wrist_extensor": ke, "FCR": kr, "FCU": ku})
            for t in cohort_trials("healthy", first_only=True):
                args.append(("healthy", t, W_FROZEN, 0.25, TRUNK_FACTOR_FROZEN, None, RIM_HEIGHT_FROZEN, ("pick", "drink"),
                             NECK_SIP_DEG, extra))
    with ProcessPoolExecutor(max_workers=jobs or os.cpu_count(), initializer=_one_thread) as ex:
        rows = [r for rs in ex.map(_job, args) for r in rs]
    T = pd.DataFrame(rows)
    os.makedirs(CALIB_DIR, exist_ok=True)
    T.round(5).to_csv(os.path.join(CALIB_DIR, out_name), index=False)
    return T


def channel_gains(T, pairs, by=()):
    """Per subject: slope through the origin of channel b on channel a (received drive) over the
    phases, as the EMG gain; returns subject medians per pair (and per `by` columns)."""
    out = []
    for (a, b) in pairs:
        S = (T[T.ok].groupby(list(by) + ["subject"])
             .apply(lambda g: float(g[f"pred_a_{b}"] @ g[f"pred_a_{a}"] / (g[f"pred_a_{a}"] @ g[f"pred_a_{a}"]))
                    if (g[f"pred_a_{a}"] > 0).any() else np.nan)
             .rename("gain").reset_index())
        out.append(S.assign(pair=f"{b} per {a}"))
    S = pd.concat(out, ignore_index=True)
    return S, S.groupby(list(by) + ["pair"]).gain.median()


# ---------------------------------------------------------------- friction coefficient sensitivity (decision.md 14)
def run_friction_sensitivity(mus=(0.5, 0.75, 1.25), jobs=None, out_name="friction_sensitivity.csv"):
    """First trial per subject, Pick and Drink: healthy model on healthy trials, stroke model
    (weakness + stroke coupling) on stroke trials, each at friction coefficients `mus`
    (drinking.DEFICITS otherwise; mu 1.0 is the full run). Writes calib/<out_name>."""
    from concurrent.futures import ProcessPoolExecutor
    from myohemi.controller.drinking import (NECK_SIP_DEG, RIM_HEIGHT_FROZEN, TRUNK_FACTOR_FROZEN, W_FROZEN,
                                             WEAKNESS_PROFILE, _job, _one_thread, cohort_trials, deficits)
    args = []
    for mu in mus:
        for group, wk in (("healthy", None), ("stroke", WEAKNESS_PROFILE)):
            extra = dict(deficits(group, ("grip",)), grip={"friction": mu})
            for t in cohort_trials(group, first_only=True):
                args.append((group, t, W_FROZEN, 0.25, TRUNK_FACTOR_FROZEN, wk, RIM_HEIGHT_FROZEN, ("pick", "drink"),
                             NECK_SIP_DEG, extra))
    with ProcessPoolExecutor(max_workers=jobs or os.cpu_count(), initializer=_one_thread) as ex:
        rows = [r for rs in ex.map(_job, args) for r in rs]
    T = pd.DataFrame(rows)
    os.makedirs(CALIB_DIR, exist_ok=True)
    T.round(5).to_csv(os.path.join(CALIB_DIR, out_name), index=False)
    return T
