"""Saturating flexor synergy on Ellis et al. 2007's dual task (design study; no model change).

Synergy drive on the targets = g * f(e), f(e) = min(e / e_s, 1) (concave, saturating, f(0) = 0), with
e the abduction effort exactly as PostureSynergy defines it (w . u / W, elevation axis, W at Dewald's
posture). f is piecewise linear with two pieces, so each dual-task optimum is the better of two LPs:
  piece A: s = e / e_s, s <= 1;   piece B: s = 1, e >= e_s.
Variables (u, s); received drive (I + C_cc)(u + g s t), t = target indicator (PostureSynergy's groups);
constraints as calibrate._max_torque: 0 <= u <= 1, received drive <= 1, abduction band.
g(e_s) is set on Dewald & Beer's 0.85 (calibrate.secondary_elbow_flexion's test, same clipping).
e_s is fitted by least squares to Ellis's stroke extension at 25% and 75%, positions 2 and 4.
Check: f(e) = e (no cap) with g = 0.891 reproduces calibrate.ellis_dual_task (stroke, full).

    OMP_NUM_THREADS=1 python -m myohemi.analysis.synergy_saturation_ellis
"""
import os

import mujoco
import numpy as np
import pandas as pd
from scipy.optimize import brentq, linprog, minimize_scalar

from myohemi.controller import calibrate as C
from myohemi.controller.drinking import DEFICITS, WEAKNESS_PROFILE, coupling_matrix_for
from myohemi.impairment.strength import _active_force, _muscles, apply_strength, fit_strength
from myohemi.impairment.synergy import PostureSynergy
from myohemi.impairment.weakness import actions
from myohemi.models.seated import seated_model

SYN = DEFICITS["stroke"]["synergy"]
CC = DEFICITS["stroke"]["cocontraction"]
G_LINEAR = SYN["elbow_flexor"]


def _pose_data(m, pose):
    d = mujoco.MjData(m)
    d.qpos[:] = m.qpos0
    for j in range(m.njnt):
        n = mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_JOINT, j)
        if n in pose:
            d.qpos[m.jnt_qposadr[j]] = np.radians(pose[n])
    mujoco.mj_forward(m, d)
    return d


def problem(m, pose):
    """Over the muscles at `pose`: abduction and elbow torque per unit received drive, Mcc = I + C_cc,
    effort row (w / W) and target vector t (gain per unit, PostureSynergy's group sums)."""
    mus = _muscles(m)
    F = _active_force(m, pose)
    elb = (actions(m, [pose])["elbow_flexion"] * F)[mus]
    d = _pose_data(m, pose)
    S = PostureSynergy(m, {k: 1.0 for k in SYN})              # unit gains: C = t (w / W)^T
    R = np.zeros((m.nu, m.nv))
    mujoco.mju_sparse2dense(R, d.actuator_moment, d.moment_rownnz, d.moment_rowadr, d.moment_colind)
    A = np.stack([d.xaxis[j] for j in S.gh], axis=1)
    abd = (((-R[:, [m.jnt_dofadr[j] for j in S.gh]] @ np.linalg.pinv(A)) @ S.abduction_axis(d)) * F)[mus]
    row = (S.weights(d) / S.W)[mus]
    Cu = S.matrix(d)[np.ix_(mus, mus)]
    t = np.zeros(len(mus))
    for k in SYN:
        t[np.isin(mus, S.targets[k])] += 1.0
    assert np.allclose(Cu, np.outer(t, row)), "target vector does not reproduce PostureSynergy.matrix"
    n = len(mus)
    Ccc = coupling_matrix_for(m, CC)[np.ix_(mus, mus)]
    return dict(abd=abd, elb=elb, Mcc=np.eye(n) + Ccc, row=row, t=t)


def lp_max(P, obj, g, e_s, band=None, linear=False):
    """max obj . (received drive) over u, s. e_s=None & linear: f(e) = e. Returns value (nan if infeasible)."""
    n = len(P["row"])
    Mcc, t = P["Mcc"], P["t"]
    D = np.hstack([Mcc, (g * Mcc @ t)[:, None]])              # received drive = D @ [u, s]
    c = -(obj @ D)
    A_ub, b_ub = [D], [np.ones(n)]
    if band is not None:
        ga, lo, hi = band
        A_ub += [(ga @ D)[None], -(ga @ D)[None]]
        b_ub += [[hi], [-lo]]
    pieces = []
    if linear:                                                # s = e
        pieces.append(([np.r_[P["row"], -1.0]], [0.0], [], [], (0, None)))
    else:
        # A: e - e_s s = 0, s in [0, 1];  B: s = 1, e >= e_s
        pieces.append(([np.r_[P["row"], -e_s]], [0.0], [], [], (0, 1)))
        pieces.append(([np.r_[np.zeros(n), 1.0]], [1.0], [np.r_[-P["row"], 0.0]], [-e_s], (0, 1)))
    best = np.nan
    for Aeq, beq, Aex, bex, sb in pieces:
        Au = np.vstack(A_ub + ([np.array(Aex)] if Aex else []))
        bu = np.concatenate(b_ub + ([np.array(bex)] if bex else []))
        r = linprog(c, A_ub=Au, b_ub=bu, A_eq=np.array(Aeq), b_eq=np.array(beq),
                    bounds=[(0, 1)] * n + [sb], method="highs")
        if r.status == 0:
            best = -r.fun if np.isnan(best) else max(best, -r.fun)
    return best


def dual_task(Ps, g, e_s, linear=False, levels=(0.25, 0.5, 0.75), tol=0.15):
    rows = []
    for pos, P in Ps.items():
        mvt = {k: lp_max(P, o, g, e_s, linear=linear) for k, o in
               (("abd", P["abd"]), ("flexion", P["elb"]), ("extension", -P["elb"]))}
        for p in levels:
            band = (P["abd"], (1 - tol) * p * mvt["abd"], (1 + tol) * p * mvt["abd"])
            rows.append(dict(position=pos, level=p,
                             flexion=lp_max(P, P["elb"], g, e_s, band, linear) / mvt["flexion"],
                             extension=lp_max(P, -P["elb"], g, e_s, band, linear) / mvt["extension"],
                             mvt_abd_nm=mvt["abd"], mvt_flexion_nm=mvt["flexion"], mvt_extension_nm=mvt["extension"]))
    return pd.DataFrame(rows)


def dewald_secondary(m, drive):
    """calibrate.secondary_elbow_flexion with a given synergy drive on the targets (the drive the
    saturating synergy delivers at the test's effort), same clipping and normaliser."""
    mus = _muscles(m)
    pose = C.DEWALD_POSE
    A, F = actions(m, [pose]), _active_force(m, pose)
    abd, elb = A["abd"][mus] * F[mus], A["elbow_flexion"][mus] * F[mus]
    abd[np.abs(abd) < 1e-6 * np.abs(abd).max()] = 0.0
    u = (abd > 0).astype(float)
    Ccc = coupling_matrix_for(m, CC)[np.ix_(mus, mus)]
    S = PostureSynergy(m, {k: 1.0 for k in SYN})
    t = np.zeros(len(mus))
    for k in SYN:
        t[np.isin(mus, S.targets[k])] += 1.0
    chain = lambda u, s: np.clip(np.clip(u + s * t, 0, 1) + Ccc @ np.clip(u + s * t, 0, 1), 0, 1)
    return float(elb @ chain(u, drive)) / float(elb @ chain((elb > 0).astype(float), 0.0))


def dewald_effort(m):
    """Abduction effort (PostureSynergy definition) of Dewald's test command."""
    mus = _muscles(m)
    pose = C.DEWALD_POSE
    A, F = actions(m, [pose]), _active_force(m, pose)
    abd = A["abd"][mus] * F[mus]
    abd[np.abs(abd) < 1e-6 * np.abs(abd).max()] = 0.0
    S = PostureSynergy(m, {k: 1.0 for k in SYN})
    d = _pose_data(m, pose)
    return float((S.weights(d) / S.W)[mus] @ (abd > 0).astype(float))


if __name__ == "__main__":
    out_dir = os.path.join(C.CALIB_DIR)
    m = seated_model()
    apply_strength(m, fit_strength(m, profile=WEAKNESS_PROFILE)[0])
    e_D = dewald_effort(m)
    # check: the linear synergy, through C.secondary_elbow_flexion and through this file's version
    sec_lin = C.secondary_elbow_flexion(m, SYN, CC)[0]
    print(f"Dewald test effort e_D = {e_D:.4f}; secondary flexion, linear 0.891: calibrate {sec_lin:.4f}, "
          f"here {dewald_secondary(m, G_LINEAR * e_D):.4f}")
    drive_D = brentq(lambda s: dewald_secondary(m, s) - C.DEWALD_SECONDARY["stroke"], 0.0, 2.0)
    print(f"drive giving 0.85 on Dewald's test: {drive_D:.4f}")
    gain = lambda e_s: drive_D / min(e_D / e_s, 1.0)          # g f(e_D) = drive_D

    Ps = {pos: problem(m, pose) for pos, pose in C.ELLIS_POSITIONS.items()}
    lin = dual_task(Ps, G_LINEAR, None, linear=True)
    ref = pd.read_csv(os.path.join(C.CALIB_DIR, "ellis_dual_task.csv")).query("group == 'stroke' and model == 'full'")
    print("linear check (here vs ellis_dual_task.csv):")
    print(pd.concat([lin[["position", "level", "flexion", "extension", "mvt_abd_nm"]].reset_index(drop=True),
                     ref[["flexion", "extension", "mvt_abd_nm"]].add_prefix("ref_").reset_index(drop=True)], axis=1).round(4).to_string())

    meas = {(p, l): C.ELLIS_DUAL[("stroke", p, "extension")][i] for p in Ps for i, l in ((0, 0.25), (2, 0.75))}

    def sse(e_s):
        T = dual_task(Ps, gain(e_s), e_s, levels=(0.25, 0.75))
        r = [T.query("position == @p and level == @l").extension.iloc[0] - v for (p, l), v in meas.items()]
        return float(np.sum(np.square(r))), T

    grid = np.r_[np.linspace(0.01, 0.1, 10), np.linspace(0.12, 0.5, 20), np.linspace(0.55, 1.5, 20)]
    surf = []
    for e in grid:
        s, T = sse(e)
        rec = dict(e_s=e, gain=gain(e), sse=s)
        for _, r in T.iterrows():
            rec[f"ext_{r.position}_{int(100 * r.level)}"] = r.extension
            rec[f"flex_{r.position}_{int(100 * r.level)}"] = r.flexion
        surf.append(rec)
    S = pd.DataFrame(surf)
    S.round(5).to_csv(os.path.join(out_dir, "synergy_saturation_ellis_surface.csv"), index=False)
    pd.set_option("display.width", 250)
    print(S.round(3).to_string())
    i = int(S.sse.idxmin())
    lo, hi = grid[max(i - 1, 0)], grid[min(i + 1, len(grid) - 1)]
    r = minimize_scalar(lambda e: sse(e)[0], bounds=(lo, hi), method="bounded", options={"xatol": 1e-5})
    e_best = float(r.x)
    T = dual_task(Ps, gain(e_best), e_best)
    T["meas_extension"] = [meas.get((p, l), np.nan) for p, l in zip(T.position, T.level)]
    T["meas_flexion"] = [C.ELLIS_DUAL[("stroke", p, "flexion")][[0.25, 0.5, 0.75].index(l)] for p, l in zip(T.position, T.level)]
    T["ext_residual"] = T.extension - T.meas_extension
    T = T.assign(e_s=e_best, gain=gain(e_best), sse=r.fun)
    T.round(5).to_csv(os.path.join(out_dir, "synergy_saturation_ellis_fit.csv"), index=False)
    print(f"best e_s = {e_best:.4f}, gain {gain(e_best):.4f}, SSE {r.fun:.5f}")
    print(T.round(3).to_string())
