"""
Design C2 (notes/design_C.md): the shortest movement time at which B's patient can follow its plan.

    python -m myohemi.analysis.c2_feasible_duration [--jobs 3] [--subjects S1 S3 ...]
        -> output/envs/c2_feasible_duration.csv (one row per subject), c2_episodes.csv (every run)

A diagnostic in design B; B's defaults are not changed. For the first cohort trial of each subject
(7 stroke, 18 healthy), zero device torque, B's DrinkExoEnv (CMC patient, A's Pick -> sip plan from
B's plan cache: the plan does not depend on T) is run with movement time T from the grid
1.0-6.0 s in 0.25 s steps (+ the 1 s hold). Feasible (criterion fixed in design_C.md before the
run): max |reserve slack| < 1 N m and max received drive <= 1 over the whole episode (movement +
hold), and no numerical instability. T_min = the shortest feasible grid T. Numerical tolerance on
the drive: 1e-4 (DRIVE_TOL, below); `--drive-tol 1e-6` gives the strict variant (sensitivity).

Search: B's healthy time 1.576 s first (B's own result), then bisection on the grid assuming
feasibility is monotone in T; monotonicity is then checked at extra points per subject (the grid
point above T_min, T_min + 1 s, and the grid point two below T_min when it was not run). A
contradiction is reported (column monotone = False) and the subject's whole grid is then run,
T_min being the shortest T from which every longer grid T is feasible.

Limiters at T just below T_min (the infeasible grid point T_min - 0.25 s): the coordinate of the
largest reserve slack, every coordinate with slack >= 1 N m, every muscle at full received drive (>= 0.999),
and the time and path phase s (0 = Pick, 1 = sip) of the first violation. No parameter is fitted.

Two checks of the plan's path itself (independent of T): `static_path` solves A's inner problem
at rest (qd = qdd = 0) at 101 postures along the min-jerk path (the T -> infinity limit of the
CMC equation): if the slack criterion fails there, no T can pass. `length_jumps`: every muscle's
path length at 401 postures along the path; a step much larger than the smooth ones marks a
wrapping discontinuity of the model geometry (where the path switches sides of a wrap surface).
"""
from __future__ import annotations

import argparse
import os
import warnings
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

from myohemi.utils.config import get_path

GRID = tuple(np.round(np.arange(1.0, 6.0 + 1e-9, 0.25), 2))
SLACK_MAX_NM = 1.0            # design_C.md: max reserve slack < 1 N m
DRIVE_MAX = 1.0               # design_C.md: max received drive <= 1
# Numerical tolerance of "drive <= 1". A drive held at the cap (= 1) meets the criterion, but the
# capped inner solve (Posture._inner_capped, L-BFGS-B) lands up to ~4e-6 above 1 (measured, S3 at
# T = 3.25/3.5 s), above its nominal CAP_TOL 1e-6; the drive excesses the criterion is meant to catch
# are 0.03-0.26 (B: S1 1.26, S3 1.16). 1e-4 lies between the two; --drive-tol changes it.
DRIVE_TOL = 1e-4
SATURATED = 0.999             # reporting only: a muscle at (or within 0.1% of) full received drive


def _out(*p):
    d = os.path.join(get_path("output_dir"), "envs")
    os.makedirs(d, exist_ok=True)
    return os.path.join(d, *p)


def episode(group, trial, T, stop_on_violation=False, drive_tol=None):
    """Zero-torque episode of B with movement time T: criterion, limiters, B's summary.
    stop_on_violation: end the episode at the first control step that breaks the criterion (the
    verdict is then known; used for the search probes, whose infeasible runs are slow because
    the inner solver works hard on unattainable steps). The limiters are then those of the
    first violation, not of the whole episode (column full = False)."""
    warnings.filterwarnings("ignore", message="Attaching a spec")
    from myohemi.envs.drink_env import DrinkExoEnv
    tol = DRIVE_TOL if drive_tol is None else float(drive_tol)
    env = DrinkExoEnv(group, trial, T=float(T))
    env.reset()
    done, stopped = False, False
    while not done:
        _, _, term, trunc, info = env.step(np.zeros(env.action_space.shape))
        done = term or trunc
        if stop_on_violation and (np.abs(info["slack"]).max() >= SLACK_MAX_NM
                                  or info["drive"].max() > DRIVE_MAX + tol):
            stopped = not done
            done = True
    s = env.episode_summary()
    L = {k: np.asarray(env.log[k]) for k in ("t", "slack", "drive")}
    slack, drive, t = np.abs(L["slack"]), L["drive"], L["t"]
    smax_c = slack.max(axis=0)
    dmax_m = drive.max(axis=0)
    mus = [env.m.actuator(int(a)).name for a in env.P.muscles]
    bad = (slack >= SLACK_MAX_NM).any(axis=1) | (drive > DRIVE_MAX + tol).any(axis=1)
    feasible = bool(not s["unstable"] and not bad.any())
    order_c = np.argsort(-smax_c)
    order_m = np.argsort(-dmax_m)
    return dict(group=group, subject=trial.split("_")[0], trial=trial, T_s=float(T), feasible=feasible,
                full=not stopped, t_end_s=float(t[-1]),
                unstable=bool(s["unstable"]), slack_max_Nm=float(smax_c.max()),
                slack_max_coord=env.names[int(order_c[0])],
                slack_coords=" ".join(f"{env.names[i]}:{smax_c[i]:.1f}" for i in order_c if smax_c[i] >= SLACK_MAX_NM),
                drive_max=float(dmax_m.max()), drive_max_muscle=mus[int(order_m[0])],
                drive_muscles=" ".join(f"{mus[i]}:{dmax_m[i]:.4f}" for i in order_m if dmax_m[i] >= SATURATED),
                n_saturated=int((dmax_m >= SATURATED).sum()),
                top_drive_muscles=" ".join(f"{mus[i]}:{dmax_m[i]:.2f}" for i in order_m[:3]),
                t_first_violation_s=float(t[bad][0]) if bad.any() else np.nan,
                s_first_violation=_phase(t[bad][0] / T) if bad.any() else np.nan,
                drive_excess=float(dmax_m.max() - 1.0),
                first_violation=_first(bad, slack, drive, env.names, mus, tol),
                success=bool(s["success"]) if not stopped else np.nan,
                lips_rim_mm=s["lips_rim_mm"] if not stopped else np.nan,
                tracking_rms_deg=s["tracking_rms_deg"], tracking_max_deg=s["tracking_max_deg"],
                effort_integral_move=s["effort_integral_move"] if not stopped else np.nan, wall_s=s["wall_s"])


def _first(bad, slack, drive, names, mus, tol):
    """What breaks the criterion at the first violating step: coordinates with slack >= 1 N m and
    muscles with drive > 1 + tol, plus the muscles at full drive (>= SATURATED) there."""
    if not bad.any():
        return ""
    k = int(np.argmax(bad))
    c = [f"{names[i]}:{slack[k, i]:.2f}Nm" for i in np.argsort(-slack[k]) if slack[k, i] >= SLACK_MAX_NM]
    d = [f"{mus[i]}:{drive[k, i]:.3f}" for i in np.argsort(-drive[k]) if drive[k, i] > DRIVE_MAX + tol]
    sat = [mus[i] for i in np.argsort(-drive[k]) if drive[k, i] >= SATURATED]
    return " ".join(c + d) + (" | at full drive: " + " ".join(sat) if sat else "")


def _phase(tau):
    """Min-jerk path phase s(tau) = 10 tau^3 - 15 tau^4 + 6 tau^5 (1 in the hold)."""
    tau = min(max(float(tau), 0.0), 1.0)
    return 10 * tau ** 3 - 15 * tau ** 4 + 6 * tau ** 5


def static_path(group, trial, n=101):
    """A's inner problem at rest at n postures along the plan's path: rows (s, slack max, coordinate,
    drive max, muscle, n saturated)."""
    warnings.filterwarnings("ignore", message="Attaching a spec")
    from myohemi.envs.drink_env import DrinkExoEnv
    env = DrinkExoEnv(group, trial, T=1.0)
    P, ctl = env.P, env.ctl
    mus = [env.m.actuator(int(a)).name for a in P.muscles]
    rows, lam = [], None
    for s in np.linspace(0.0, 1.0, n):
        P.set(env.plan.x0 + (env.plan.x1 - env.plan.x0) * s)
        A, c = ctl.equation(P.d.qpos.copy(), np.zeros(env.m.nv), np.zeros(env.n))
        u, _, _, lam = P._inner(A, c, lam)
        sl, dr = np.abs(c - A @ u), (P.Mc @ u)[:env.nm]
        rows.append(dict(s=float(s), slack_Nm=float(sl.max()), slack_coord=env.names[int(np.argmax(sl))],
                         drive=float(dr.max()), drive_muscle=mus[int(np.argmax(dr))],
                         n_saturated=int((dr >= SATURATED).sum())))
    return rows


def length_jumps(group, trial, n=401):
    """Largest step of each muscle's path length between neighbouring postures along the path (mm):
    (muscle, step mm, s, median step mm of that muscle) of the largest step over all muscles."""
    warnings.filterwarnings("ignore", message="Attaching a spec")
    import mujoco
    from myohemi.envs.drink_env import DrinkExoEnv
    env = DrinkExoEnv(group, trial, T=1.0)
    P, m = env.P, env.m
    L = []
    for s in np.linspace(0.0, 1.0, n):
        P.set(env.plan.x0 + (env.plan.x1 - env.plan.x0) * s)
        mujoco.mj_forward(m, P.d)
        L.append(P.d.actuator_length[P.muscles].copy())
    dL = np.abs(np.diff(np.asarray(L), axis=0)) * 1000
    i, j = np.unravel_index(np.argmax(dL), dL.shape)
    return dict(jump_muscle=m.actuator(int(P.muscles[j])).name, jump_mm=float(dL[i, j]),
                jump_s=float((i + 0.5) / (n - 1)), jump_median_step_mm=float(np.median(dL[:, j])),
                n_muscles_step_gt_10x_median=int(np.sum(dL.max(axis=0) > 10 * np.maximum(np.median(dL, axis=0), 1e-6))))


def search(group, trial, drive_tol=None):
    """Bisection on GRID (B's time first), monotonicity checks; list of episode rows."""
    from myohemi.envs.drink_env import healthy_duration
    runs = {}

    def run(T, full=False):
        T = round(float(T), 4)
        if T not in runs or (full and not runs[T]["full"]):
            runs[T] = episode(group, trial, T, stop_on_violation=not full, drive_tol=drive_tol)
            r = runs[T]
            print(f"{trial} T={T:.3f} feasible={r['feasible']} slack={r['slack_max_Nm']:.3g} "
                  f"({r['slack_max_coord']}) drive={r['drive_max']:.3f} ({r['drive_max_muscle']}) "
                  f"t_end={r['t_end_s']:.2f} {r['wall_s']:.0f}s", flush=True)
        return runs[T]["feasible"]

    tB = healthy_duration()
    g = list(GRID)
    # bracket (lo infeasible or -1, hi feasible), assuming feasibility monotone in T
    if run(tB):
        lo, hi = -1, min(i for i, T in enumerate(g) if T >= tB)     # every grid T >= tB assumed feasible
    else:
        lo = max(i for i, T in enumerate(g) if T <= tB)
        hi = len(g) - 1 if run(g[-1]) else None
    if hi is not None:
        while hi - lo > 1:
            mid = (lo + hi) // 2
            if run(g[mid]):
                hi = mid
            else:
                lo = mid
    # monotonicity checks (T_min itself is always run)
    monotone = True
    if hi is not None:
        checks = [hi, hi + 1, min(hi + 4, len(g) - 1)] + ([hi - 2] if hi - 2 >= 0 else [])
        for i in checks:
            if 0 <= i < len(g):
                f = run(g[i])
                if (i >= hi and not f) or (i < hi and f):
                    monotone = False
    if not monotone:                          # run the whole grid
        for T in g:
            run(T)
        feas = [runs[round(T, 4)]["feasible"] for T in g]
        hi = next((i for i in range(len(g)) if all(feas[i:])), None)
    T_min = g[hi] if hi is not None else np.nan
    if hi is not None and hi > 0:
        run(g[hi - 1], full=True)              # the limiters just below T_min, whole episode
    rows = []
    for T in sorted(runs):
        rows.append(dict(runs[T], is_B_time=abs(T - tB) < 1e-3, T_min_s=T_min, monotone=monotone))
    return rows


def _job(args):
    os.environ.setdefault("OMP_NUM_THREADS", "1")
    group, trial, drive_tol = args
    rows = search(group, trial, drive_tol)
    sp = pd.DataFrame(static_path(group, trial))
    bad = sp[sp.slack_Nm >= SLACK_MAX_NM]
    path = dict(static_slack_max_Nm=float(sp.slack_Nm.max()),
                static_slack_coord=sp.slack_coord[sp.slack_Nm.idxmax()],
                static_infeasible_s=(f"{bad.s.min():.2f}-{bad.s.max():.2f}" if len(bad) else ""),
                static_drive_max=float(sp.drive.max()), static_saturated_max=int(sp.n_saturated.max()),
                **length_jumps(group, trial))
    path["T_reach_static_window_s"] = np.nan
    if len(bad):                              # no T can pass: the shortest T that fails only there
        path["T_reach_static_window_s"] = reach_window(group, trial, float(bad.s.min()), rows, drive_tol)
    sp.insert(0, "trial", trial)
    sp.insert(0, "group", group)
    return [dict(r, **path) for r in rows], sp


def reach_window(group, trial, s_entry, rows, drive_tol=None):
    """For a path that is infeasible at rest from phase s_entry on: the shortest grid T whose first
    violation is not before the window (s >= s_entry - 0.01, the static scan's resolution), by
    bisection (monotone assumed), reusing the search's runs. NaN if even 6 s fails earlier."""
    done = {round(r["T_s"], 4): r for r in rows}

    def ok(T):
        r = done.get(round(T, 4)) or episode(group, trial, T, stop_on_violation=True, drive_tol=drive_tol)
        done[round(T, 4)] = r
        print(f"{trial} window probe T={T:.2f} s_first={r['s_first_violation']:.3f} (entry {s_entry:.2f})", flush=True)
        return r["feasible"] or r["s_first_violation"] >= s_entry - 0.01
    g = list(GRID)
    if not ok(g[-1]):
        return np.nan
    lo, hi = -1, len(g) - 1
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if ok(g[mid]):
            hi = mid
        else:
            lo = mid
    return g[hi]


def summarise(E):
    """Per-subject table from the episode rows."""
    D = pd.read_csv(_out("b4_durations.csv"), dtype={"subject": str})
    meas = dict(zip(D.subject, D.T_mean_s))
    import myohemi.kinematics.ik as ik
    from myohemi.controller.drinking import PHASES
    from myohemi.data.audit import FS
    labels = ik._phase()
    rows = []
    for (g, subj, trial), G in E.groupby(["group", "subject", "trial"], sort=False):
        T_min = float(G.T_min_s.iloc[0])
        f = labels[trial + ".csv"]
        grid = G[~G.is_B_time]
        below = grid[np.isclose(grid.T_s, T_min - 0.25)] if not np.isnan(T_min) else grid[np.isclose(grid.T_s, GRID[-1])]
        tb = G[G.is_B_time].iloc[0]
        row = dict(group=g, subject=subj, trial=trial, T_min_s=T_min,
                   T_min_censored="<=1.0" if T_min == GRID[0] else (">6.0" if np.isnan(T_min) else ""),
                   T_measured_mean_s=meas.get(subj, np.nan),
                   T_measured_trial_s=(f[PHASES["drink"]] - f[PHASES["pick"]]) / FS,
                   below_measured=bool(T_min <= meas.get(subj, np.nan)) if not np.isnan(T_min) else False,
                   feasible_at_B_time=bool(tb.feasible), B_first_violation=tb.first_violation,
                   B_t_first_violation_s=tb.t_first_violation_s,
                   monotone=bool(G.monotone.iloc[0]), n_runs=len(G),
                   runs=" ".join(f"{T:g}{'+' if ok else '-'}" for T, ok in zip(G.T_s, G.feasible)))
        if len(below):
            b = below.iloc[0]
            row.update(below_T_s=b.T_s, below_slack_max_Nm=b.slack_max_Nm, below_slack_coord=b.slack_max_coord,
                       below_slack_coords=b.slack_coords, below_drive_max=b.drive_max,
                       below_drive_muscles=b.drive_muscles, below_top_drive=b.top_drive_muscles,
                       below_first_violation=b.first_violation, below_t_first_violation_s=b.t_first_violation_s, below_s_first_violation=b.s_first_violation,
                       below_full=b.full, below_success=b.success)
        f0 = G.iloc[0]
        row.update({k: f0[k] for k in ("static_slack_max_Nm", "static_slack_coord", "static_infeasible_s",
                                       "static_drive_max", "static_saturated_max", "jump_muscle", "jump_mm",
                                       "jump_s", "jump_median_step_mm", "n_muscles_step_gt_10x_median",
                                       "T_reach_static_window_s") if k in f0.index})
        at = G[np.isclose(G.T_s, T_min)]
        if len(at):
            a = at.iloc[0]
            row.update(at_slack_max_Nm=a.slack_max_Nm, at_drive_max=a.drive_max, at_top_drive=a.top_drive_muscles)
        rows.append(row)
    return pd.DataFrame(rows)


def group_stats(S):
    """Per group: censoring, T_min vs measured. T_min <= 1.0 s is left-censored (the grid's lowest T
    passes), > 6.0 s right-censored; correlations only over uncensored subjects (NaN under 3)."""
    from scipy.stats import pearsonr, spearmanr
    out = []
    for g, G in S.groupby("group", sort=False):
        unc = G[G.T_min_censored.fillna("") == ""]
        r = pearsonr(unc.T_min_s, unc.T_measured_mean_s) if len(unc) >= 3 else (np.nan, np.nan)
        rho = spearmanr(unc.T_min_s, unc.T_measured_mean_s) if len(unc) >= 3 else (np.nan, np.nan)
        out.append(dict(group=g, n=len(G), n_le_1s=int((G.T_min_censored == "<=1.0").sum()),
                        n_gt_6s=int((G.T_min_censored == ">6.0").sum()), n_uncensored=len(unc),
                        uncensored=" ".join(f"{a}:{b:g}" for a, b in zip(unc.subject, unc.T_min_s)),
                        n_Tmin_le_measured=int(G.below_measured.sum()),
                        n_measured_below_1s=int((G.T_measured_mean_s < GRID[0]).sum()),
                        T_meas_median=float(G.T_measured_mean_s.median()),
                        pearson_r_uncensored=float(r[0]), spearman_rho_uncensored=float(rho[0])))
    return pd.DataFrame(out)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--jobs", type=int, default=3)
    ap.add_argument("--subjects", nargs="*")
    ap.add_argument("--groups", nargs="*", default=["stroke", "healthy"])
    ap.add_argument("--summary-only", action="store_true", help="rebuild the tables from c2_episodes.csv")
    ap.add_argument("--drive-tol", type=float, default=DRIVE_TOL)
    ap.add_argument("--suffix", default="", help="output file suffix (sensitivity runs)")
    a = ap.parse_args(argv)
    if a.summary_only:
        E = pd.read_csv(_out(f"c2_episodes{a.suffix}.csv"), dtype={"subject": str})
    else:
        from myohemi.controller.drinking import cohort_trials
        jobs = [(g, t, a.drive_tol) for g in a.groups for t in cohort_trials(g, first_only=True)
                if not a.subjects or t.split("_")[0] in a.subjects]
        with ProcessPoolExecutor(max_workers=a.jobs) as ex:
            res = list(ex.map(_job, jobs))
        E = pd.DataFrame([r for rs, _ in res for r in rs])
        E.to_csv(_out(f"c2_episodes{a.suffix}.csv"), index=False, float_format="%.6g")
        pd.concat([sp for _, sp in res]).to_csv(_out(f"c2_static_path{a.suffix}.csv"), index=False,
                                                float_format="%.6g")
    S = summarise(E)
    S.to_csv(_out(f"c2_feasible_duration{a.suffix}.csv"), index=False, float_format="%.4g")
    Gs = group_stats(S)
    Gs.to_csv(_out(f"c2_group_summary{a.suffix}.csv"), index=False, float_format="%.4g")
    pd.set_option("display.width", 250)
    print(S[["group", "subject", "T_min_s", "T_measured_mean_s", "T_measured_trial_s", "feasible_at_B_time",
             "below_slack_coord", "below_drive_muscles", "monotone", "runs"]].to_string())
    print(Gs.to_string())


if __name__ == "__main__":
    main()
