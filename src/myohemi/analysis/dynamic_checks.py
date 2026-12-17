"""
Release checks B3 and B4 of design B (notes/design_B.md), from the dynamic bench's reference runs.

    python -m myohemi.analysis.dynamic_checks b3     # -> output/envs/b3_consistency.csv, b3_summary.csv
    python -m myohemi.analysis.dynamic_checks b4     # -> output/envs/b4_trajectories.csv, b4_durations.csv,
                                                     #    b4_summary.csv

B3 (A <-> B consistency): for each reference controller, B's change of A's cost rate in the sip
hold (Posture.cost_of(u) + passive_load_cost(x) at the simulated state, i.e. effort + force-reserve
term + passive trunk charge; with device - zero torque; output/bench/<c>_dynamic/scorecard.csv,
column delta_costA_hold_mean) against A's cost change at Drink (output/bench/<c>/scorecard.csv,
delta_cost), per subject; plan fixed (A's no-device postures: the device's effect at the same
posture, muscles only) and replanned (A's postures re-solved under the law). Also: the replanned
sip posture vs A's assisted posture (x_* columns of A's scorecard).

B4 (judged against data, no refitting): the zero-torque episode of every subject (first cohort
trial; time series of the gravity50 dynamic run, whose zero-torque episodes are the controller-free
baseline) against the same trial's IK between the hand-labelled Pick and Drink frames
(data/phase_indices, data.audit.FS = 200 Hz), both time-normalised to 101 points: shoulder
elevation, elbow flexion, trunk (chest angles relative to rest / to upright, as A's measures) and
the wrist relative to the shoulder centre (chair axes, mm: + medial, + forward, + up). Per subject
and variable: RMS difference, Pearson r, the error at the start and at the end, and rms_minjerk =
the measured trajectory against a minimum-jerk profile between the **measured** endpoints (the
min-jerk assumption alone, A's endpoints removed). The plan is min-jerk between A's postures with
the healthy movement time, so B4 mainly tests A's endpoints and the min-jerk shape.
Also the measured Pick -> Drink durations, stroke vs healthy (the env imposes the healthy mean on both).
EMG onset order: not done (the MHH EMG are separate, unsynchronised takes without phase labels;
data/emg.py), so the Pick -> Drink window cannot be located in the EMG.
"""
from __future__ import annotations

import os
import sys
from collections import defaultdict

import numpy as np
import pandas as pd

from myohemi.utils.config import get_path

CONTROLLERS = ("gravity50", "gravity100", "elbow_extension_assist")
POINTS = 101
JOINT_VARS = ("shoulder_elv", "elbow_flexion")
TRUNK_VARS = ("trunk_forward", "trunk_lateral", "trunk_axial")
WRIST_VARS = ("wrist_medial_mm", "wrist_forward_mm", "wrist_up_mm")


def _out(*p):
    d = os.path.join(get_path("output_dir"), "envs")
    os.makedirs(d, exist_ok=True)
    return os.path.join(d, *p)


# ------------------------------------------------------------------ B3
def b3(controllers=CONTROLLERS):
    rows = []
    for c in controllers:
        fa = os.path.join(get_path("output_dir"), "bench", c, "scorecard.csv")
        fb = os.path.join(get_path("output_dir"), "bench", c + "_dynamic", "scorecard.csv")
        if not (os.path.exists(fa) and os.path.exists(fb)):
            print(f"b3: {c}: missing {fa if not os.path.exists(fa) else fb}", file=sys.stderr)
            continue
        A = pd.read_csv(fa)
        A = A[(A.phase == "drink") & A["mode"].isin(["linear", "none"])].set_index("trial")
        B = pd.read_csv(fb)
        for _, r in B.iterrows():
            a = A.loc[r.trial] if r.trial in A.index else None
            row = dict(controller=c, group=r.group, subject=r.subject, trial=r.trial, plan=r.plan,
                       ok=bool(r.ok) and bool(r.base_ok), error=r.get("error", ""))
            if a is None or not row["ok"]:
                rows.append(row)
                continue
            dA, dB = float(a.delta_cost), float(r.delta_costA_hold_mean)
            row.update(A_delta_cost=dA, B_delta_costA_hold=dB, B_delta_effort_hold=float(r.delta_effort_hold_mean), same_sign=bool(np.sign(dA) == np.sign(dB)),
                       ratio_abs=abs(dB) / abs(dA) if dA != 0 else np.nan,
                       A_base_cost=float(a.base_cost), A_cost=float(a.cost),
                       B_base_costA_hold=float(r.base_costA_hold_mean), B_costA_hold=float(r.costA_hold_mean),
                       B_base_effort_hold=float(r.base_effort_hold_mean), B_effort_hold=float(r.effort_hold_mean),
                       B_delta_effort_move=float(r.delta_effort_integral_move),
                       B_delta_effort_episode=float(r.delta_effort_integral),
                       B_slack_max_Nm=max(float(r.slack_max_Nm), float(r.base_slack_max_Nm)),
                       B_hold_drift_max_deg=float(r.hold_drift_max_deg), B_success=bool(r.success),
                       B_exo_saturated_steps=int(r.exo_saturated_steps),
                       base_plan_vs_A_cost=float(r.base_A_drink_cost) - float(a.base_cost))
            if r.plan == "replan":
                names = [k[4:] for k in r.index if k.startswith("sip_") and not k.startswith("sip_arm")]
                diffs = [abs(float(r["sip_" + n]) - float(a["x_" + n])) for n in names if "x_" + n in a.index]
                row.update(replan_vs_A_assisted_max_deg=max(diffs) if diffs else np.nan,
                           replan_A_delta_cost=float(r.A_drink_cost) - float(r.base_A_drink_cost),
                           replan_sip_arm_shift_deg=float(r.sip_arm_shift_deg))
            rows.append(row)
    T = pd.DataFrame(rows)
    T.to_csv(_out("b3_consistency.csv"), index=False, float_format="%.6g")
    S = []
    for (c, g, p), G in T.groupby(["controller", "group", "plan"], sort=False):
        ok = G[G.ok & G.A_delta_cost.notna()] if "A_delta_cost" in G else G.iloc[:0]
        dis = ok[~ok.same_sign.astype(bool)] if len(ok) else ok
        S.append(dict(controller=c, group=g, plan=p, n=len(G), n_ok=len(ok),
                      frac_same_sign=float(ok.same_sign.mean()) if len(ok) else np.nan,
                      median_ratio=float(ok.ratio_abs.median()) if len(ok) else np.nan,
                      ratio_min=float(ok.ratio_abs.min()) if len(ok) else np.nan,
                      ratio_max=float(ok.ratio_abs.max()) if len(ok) else np.nan,
                      median_A_delta=float(ok.A_delta_cost.median()) if len(ok) else np.nan,
                      median_B_delta=float(ok.B_delta_costA_hold.median()) if len(ok) else np.nan,
                      max_replan_vs_A_deg=float(ok.replan_vs_A_assisted_max_deg.max())
                      if "replan_vs_A_assisted_max_deg" in ok and p == "replan" and len(ok) else np.nan,
                      disagree=" ".join(dis.trial) if len(dis) else "",
                      failed=" ".join(G[~G.ok].trial)))
    S = pd.DataFrame(S)
    S.to_csv(_out("b3_summary.csv"), index=False, float_format="%.4g")
    print(S.to_string())
    return T, S


# ------------------------------------------------------------------ B4
def durations():
    """Per-subject mean Pick -> Drink time (s) over all cohort trials of each group."""
    import myohemi.kinematics.ik as ik
    from myohemi.controller.drinking import PHASES, cohort_trials
    from myohemi.data.audit import FS
    labels = ik._phase()
    rows = []
    for g in ("healthy", "stroke"):
        per = defaultdict(list)
        for t in cohort_trials(g):
            f = labels[t + ".csv"]
            per[t.split("_")[0]].append((f[PHASES["drink"]] - f[PHASES["pick"]]) / FS)
        rows += [dict(group=g, subject=s, n_trials=len(v), T_mean_s=float(np.mean(v))) for s, v in per.items()]
    return pd.DataFrame(rows)


def measured_trajectory(group, trial, points=POINTS):
    """The trial's IK between Pick and Drink, time-normalised: {variable: (points,)}, and the frames."""
    import mujoco
    import myohemi.kinematics.ik as ik
    from myohemi.controller.drinking import PHASES, _ik_state, _wrist_measures
    rep = pd.read_csv(os.path.join(get_path("output_dir"), "ik4", "ik_report.csv"))
    r = rep[rep.trial == trial].iloc[0]
    A = pd.read_csv(os.path.join(get_path("output_dir"), "ik4", group, trial + ".csv"))
    labels = ik._phase()[trial + ".csv"]
    M = ik.load_subject([os.path.join(get_path(f"data_{group}"), trial + ".csv")])[trial]
    kin = ik.Kin(ik.build_model(r.s_upper, r.s_fore), free_girdle=True)
    bid = lambda n: mujoco.mj_name2id(kin.m, mujoco.mjtObj.mjOBJ_BODY, n)
    root, chest, hum = bid("root"), bid("chest"), bid("humerus")
    _ik_state(kin, A.iloc[:labels[0]].mean())
    p0, R0 = kin.d.xpos[root].copy(), kin.d.xmat[root].reshape(3, 3).copy()
    to_chair = lambda p: R0.T @ (p - p0)

    def chest_angles():
        Rc = R0.T @ kin.d.xmat[chest].reshape(3, 3)
        up, ant = Rc[:, 1], Rc[:, 0]
        return np.array([np.degrees(np.arctan2(-up[1], up[2])), np.degrees(np.arctan2(-up[0], up[2])),
                         np.degrees(np.arctan2(ant[0], -ant[1]))])
    rest = chest_angles()
    f0, f1 = labels[PHASES["pick"]], labels[PHASES["drink"]]
    out = defaultdict(list)
    for f in range(f0, f1 + 1):
        row = A.iloc[f]
        _ik_state(kin, row)
        ang = chest_angles() - rest
        wrist = 0.5 * (M["WRA"][f] + M["WRB"][f]) / 1000.0
        w = _wrist_measures(1000 * (to_chair(wrist) - to_chair(kin.d.xpos[hum])))
        for k in JOINT_VARS:
            out[k].append(row[k])
        for k, v in zip(TRUNK_VARS, ang):
            out[k].append(v)
        for k in WRIST_VARS:
            out[k].append(w[k])
    tau = np.linspace(0, 1, f1 - f0 + 1)
    grid = np.linspace(0, 1, points)
    return {k: np.interp(grid, tau, np.asarray(v, float)) for k, v in out.items()}, (f0, f1)


def model_trajectory(TS, group, trial, points=POINTS):
    """The zero-torque episode's movement (0 <= t <= T), time-normalised, same variables."""
    from myohemi.controller.drinking import _wrist_measures
    key = f"{group}/{trial}"
    names = list(TS[key + "/names"])
    T = float(TS[key + "/T"])
    t = TS[key + "/zero/t"].astype(float)
    x = np.degrees(TS[key + "/zero/x"].astype(float))
    trunk = TS[key + "/zero/trunk_deg"].astype(float)
    rel = 1000 * (TS[key + "/zero/wrist"].astype(float) - TS[key + "/zero/shoulder"].astype(float))
    w = _wrist_measures(rel.T)
    series = {**{k: x[:, names.index(k)] for k in JOINT_VARS}, **{k: trunk[:, i] for i, k in enumerate(TRUNK_VARS)},
              **{k: np.asarray(w[k]) for k in WRIST_VARS}}
    grid = np.linspace(0, 1, points)
    return {k: np.interp(grid, t / T, v) for k, v in series.items()}


def _minjerk(y):
    s = np.linspace(0, 1, len(y))
    p = 10 * s ** 3 - 15 * s ** 4 + 6 * s ** 5
    return y[0] + (y[-1] - y[0]) * p


def b4(run="gravity50_dynamic"):
    from scipy.stats import mannwhitneyu
    f = os.path.join(get_path("output_dir"), "bench", run, "timeseries.npz")
    TS = dict(np.load(f))
    trials = sorted({tuple(k.split("/")[:2]) for k in TS if k.endswith("/zero/t")})
    rows = []
    for g, t in trials:
        mod = model_trajectory(TS, g, t)
        meas, (f0, f1) = measured_trajectory(g, t)
        for k in mod:
            a, b = mod[k], meas[k]
            r = float(np.corrcoef(a, b)[0, 1]) if np.std(a) > 1e-9 and np.std(b) > 1e-9 else np.nan
            rows.append(dict(group=g, subject=t.split("_")[0], trial=t, variable=k, pick_frame=f0, drink_frame=f1,
                             rms=float(np.sqrt(np.mean((a - b) ** 2))), r=r, start_err=float(a[0] - b[0]),
                             end_err=float(a[-1] - b[-1]), meas_range=float(b.max() - b.min()),
                             model_range=float(a.max() - a.min()),
                             rms_minjerk=float(np.sqrt(np.mean((b - _minjerk(b)) ** 2)))))
    T = pd.DataFrame(rows)
    T.to_csv(_out("b4_trajectories.csv"), index=False, float_format="%.5g")
    D = durations()
    D.to_csv(_out("b4_durations.csv"), index=False, float_format="%.5g")
    h, s = D[D.group == "healthy"].T_mean_s, D[D.group == "stroke"].T_mean_s
    p = float(mannwhitneyu(s, h).pvalue)
    agg = T.groupby(["group", "variable"]).agg(rms_median=("rms", "median"), r_median=("r", "median"),
                                               r_min=("r", "min"), start_err_median=("start_err", "median"),
                                               end_err_median=("end_err", "median"),
                                               rms_minjerk_median=("rms_minjerk", "median"), n=("rms", "size"))
    agg.to_csv(_out("b4_by_variable.csv"), float_format="%.4g")
    print(agg.to_string())

    def v(g, k, c):
        return agg.loc[(g, k), c] if (g, k) in agg.index else np.nan
    line = (f"healthy model vs healthy IK (median over {int(v('healthy', 'shoulder_elv', 'n'))} subjects): shoulder "
            f"elevation RMS {v('healthy', 'shoulder_elv', 'rms_median'):.1f}° (r {v('healthy', 'shoulder_elv', 'r_median'):.2f}; "
            f"min-jerk shape alone, measured endpoints, {v('healthy', 'shoulder_elv', 'rms_minjerk_median'):.1f}°), elbow "
            f"{v('healthy', 'elbow_flexion', 'rms_median'):.1f}° (r {v('healthy', 'elbow_flexion', 'r_median'):.2f}): A's Pick "
            f"elbow {-v('healthy', 'elbow_flexion', 'start_err_median'):.0f}° straighter than measured (known, decision.md "
            f"§11c) and the measured elbow flexes early (min-jerk shape alone {v('healthy', 'elbow_flexion', 'rms_minjerk_median'):.0f}°); "
            f"wrist up {v('healthy', 'wrist_up_mm', 'rms_median'):.0f} mm. Stroke model vs patients "
            f"({int(v('stroke', 'shoulder_elv', 'n'))}): shoulder {v('stroke', 'shoulder_elv', 'rms_median'):.1f}° "
            f"(r {v('stroke', 'shoulder_elv', 'r_median'):.2f}; sip end {v('stroke', 'shoulder_elv', 'end_err_median'):+.0f}°), elbow "
            f"{v('stroke', 'elbow_flexion', 'rms_median'):.1f}° (r {v('stroke', 'elbow_flexion', 'r_median'):.2f}; Pick "
            f"{v('stroke', 'elbow_flexion', 'start_err_median'):+.0f}°), trunk lateral at the sip "
            f"{v('stroke', 'trunk_lateral', 'end_err_median'):+.0f}° (A's lean artefact).")
    S = pd.DataFrame([dict(key="healthy_T_mean_s", value=h.mean()), dict(key="healthy_T_sd_s", value=h.std(ddof=1)),
                      dict(key="healthy_T_n", value=len(h)), dict(key="stroke_T_mean_s", value=s.mean()),
                      dict(key="stroke_T_sd_s", value=s.std(ddof=1)), dict(key="stroke_T_n", value=len(s)),
                      dict(key="stroke_over_healthy", value=s.mean() / h.mean()),
                      dict(key="healthy_T_median_s", value=h.median()), dict(key="stroke_T_median_s", value=s.median()),
                      dict(key="healthy_T_min_s", value=h.min()), dict(key="healthy_T_max_s", value=h.max()),
                      dict(key="stroke_T_min_s", value=s.min()), dict(key="stroke_T_max_s", value=s.max()),
                      dict(key="mannwhitney_p", value=p), dict(key="line", value=line)])
    S.to_csv(_out("b4_summary.csv"), index=False)
    print(S.to_string())
    return T, D, S


if __name__ == "__main__":
    what = sys.argv[1:] or ["b3", "b4"]
    if "b3" in what:
        b3()
    if "b4" in what:
        b4()
