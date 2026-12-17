"""
Diagnostic (no model change): why the stroke model cannot hold Ellis et al. 2017's posture above 12.5% load.

Ellis, Schut & Dewald 2017 (PMC5507628): 90 deg abduction, 40 deg horizontal adduction, elbow 110 deg,
loads 0-50% of maximal abduction; the patients held all of them. The model (bench_validation_ellis2017)
has no equilibrium from 25% (elbow 110), and in every infeasible solve the triceps is at maximal drive.

Part 1, maximal isometric elbow torque. As strength.capacity_matrix (the weakness fit's own definition):
every muscle with a flexion (extension) moment at activation 1, active force incl. force-length at the
posture, qpos set directly (no shoulder rhythm). Also through the co-contraction coupling (received drive
<= 1, synergy_saturation_ellis.lp_max with g = 0: what the dual-task LP calls MVT). Models: upstream
MyoArm (seated_model, reference subject, no weakness) and the core stroke arm (Dewald & Beer 2001
weakness, drinking.WEAKNESS_PROFILE). Postures: Dewald & Beer's (80 deg abduction, coronal, elbow 90),
McCrea's elbow test (arm forward horizontal, elbow 60), Danneskiold-Samsoe's (shoulder flexion 80, elbow
60), Ellis 2007 positions 2 and 4, Ellis 2017 at elbow 110 and 90 (forearm horizontal).
Published references (full texts in pdfs/, values typed from the tables):
* Dewald & Beer 2001, Muscle Nerve 24:273, doi:10.1002/1097-4598(200102)24:2<273::AID-MUS130>3.0.CO;2-Z,
  Table 2 (their posture; 4 women / 4 men, 36-74 y): non-paretic EF/EE 44.6/33.3 (W), 80.9/59.4 Nm (M);
  paretic 23.7/13.5 (W), 35.7/16.9 Nm (M).
* Danneskiold-Samsoe et al. 2009, Acta Physiol 197 Suppl 673:1, doi:10.1111/j.1748-1716.2009.02022.x,
  Appendix VI (isometric, shoulder flexion 80, elbow 60; healthy, 20-79 y): men 20-29 EF/EE 70.3/53.2,
  men 70-79 48.4/43.7; women 20-29 36.2/28.2, women 70-79 26.0/23.0 Nm.
* McCrea, Eng & Hodgson 2003, Muscle Nerve 28:46, doi:10.1002/mus.10397, Fig. 3 (Nm/kg, digitised):
  healthy non-dominant EF/EE 0.546/0.403, paretic 0.280/0.223.
* Ellis et al. 2007, Exp Brain Res (pdfs/2.pdf), stroke paretic MVT: EF 27.6-36.3, EE 14.6-23.9 Nm.

Part 2, the elbow balance at Ellis 2017 elbow 110, 25% load, held wrist, linear synergy, drive cap, as in
bench_validation_ellis2017.build. The inner problem is linear in the command at a fixed posture (linear
synergy: Mc depends on the posture only), so its feasibility is an LP: every kept equilibrium row exact,
0 <= u <= 1, received drive Mc u <= 1 on coupled rows, every row with a slack, the elbow's cheap and the
others' 1000x, so min cost puts the shortfall on the elbow where it can. The LP optimum and the posture
solver's own (infeasible) solution are decomposed on the elbow row: gravity, passive, voluntary /
co-contraction / synergy-driven torque of flexors and extensors, and the extensor torque available at drive 1
(with and without TRIlong, which also acts on the shoulder). The elbow and shoulder_rot rows' terms at drive
1 are tabulated (rows CSV). Then the largest feasible load L* (LP, bisection) for counterfactuals that each
change one term (analysis only, on a model copy): core; no synergy; synergy gain x0.5; extensor weakness
removed; MyoArm extensors scaled so the healthy model's EE/EF at Dewald's posture is Dewald's non-paretic
0.74, weakness refitted (stroke EE/EF then 0.51, Dewald's paretic 0.51); TRIlong passive force x0.5; and
rows "carried" (their slack free, as if a device held them: which equilibrium rows bind).

    OMP_NUM_THREADS=1 python -m myohemi.analysis.check_elbow_strength
    # -> output/diagnostics/elbow_strength_{model,reference,balance,rows,feasible_load}.csv
"""
from __future__ import annotations

import os

import mujoco
import numpy as np
import pandas as pd
from scipy.optimize import linprog

from myohemi.analysis import bench_validation_ellis2017 as V
from myohemi.analysis import synergy_saturation_ellis as SE
from myohemi.analysis.check_passive_triceps import OUT
from myohemi.controller import calibrate as C
from myohemi.controller import drinking as D
from myohemi.controller.effort import effort_weights
from myohemi.impairment.strength import _active_force, _muscles, apply_strength, fit_strength
from myohemi.impairment.weakness import actions
from myohemi.models.seated import TRUNK_JOINTS, seated_model

EXTENSORS = ("TRIlong", "TRIlat", "TRImed", "ANC")
DEWALD_NONPARETIC_RATIO = (33.30 + 59.43) / (44.55 + 80.93)          # 0.739, Table 2, sex-pooled
REFERENCE = [  # source, group, posture, flexion Nm, extension Nm (Nm/kg for McCrea)
    ("Dewald&Beer2001 Tab2", "non-paretic women (n4)", "abd80 elbow90", 44.55, 33.30),
    ("Dewald&Beer2001 Tab2", "non-paretic men (n4)", "abd80 elbow90", 80.93, 59.43),
    ("Dewald&Beer2001 Tab2", "paretic women (n4)", "abd80 elbow90", 23.65, 13.50),
    ("Dewald&Beer2001 Tab2", "paretic men (n4)", "abd80 elbow90", 35.73, 16.90),
    ("Danneskiold-Samsoe2009 AppVI", "healthy men 20-29 (n10)", "flex80 elbow60", 70.3, 53.2),
    ("Danneskiold-Samsoe2009 AppVI", "healthy men 40-49 (n11)", "flex80 elbow60", 66.4, 47.4),
    ("Danneskiold-Samsoe2009 AppVI", "healthy men 70-79 (n9)", "flex80 elbow60", 48.4, 43.7),
    ("Danneskiold-Samsoe2009 AppVI", "healthy women 20-29 (n18)", "flex80 elbow60", 36.2, 28.2),
    ("Danneskiold-Samsoe2009 AppVI", "healthy women 70-79 (n23)", "flex80 elbow60", 26.0, 23.0),
    ("McCrea2003 Fig3 (Nm/kg)", "healthy non-dominant", "forward90 elbow60", 0.546, 0.403),
    ("McCrea2003 Fig3 (Nm/kg)", "paretic", "forward90 elbow60", 0.280, 0.223),
    ("Ellis2007 Results", "paretic pos4", "abd20 elbow90", 32.6, 20.5),
]


def postures(m):
    r110, r90 = V.forearm_horizontal_rot(m, 110), V.forearm_horizontal_rot(m, 90)
    return {"dewald": dict(elv_angle=0, shoulder_elv=80, elbow_flexion=90),
            "mccrea_elbow": dict(elv_angle=90, shoulder_elv=90, elbow_flexion=60),
            "danneskiold": dict(elv_angle=90, shoulder_elv=80, elbow_flexion=60),
            "ellis2007_pos2": C.ELLIS_POSITIONS["pos2"], "ellis2007_pos4": C.ELLIS_POSITIONS["pos4"],
            "ellis2017_e110": dict(elv_angle=40, shoulder_elv=90, shoulder_rot=r110, elbow_flexion=110),
            "ellis2017_e90": dict(elv_angle=40, shoulder_elv=90, shoulder_rot=r90, elbow_flexion=90)}


def elbow_capacity(m, pose):
    """Per-muscle elbow torque at activation 1 (Nm, + flexion), as strength.capacity_matrix."""
    mus = _muscles(m)
    return (actions(m, [pose])["elbow_flexion"] * _active_force(m, pose))[mus]


def strength_table(models):
    rows = []
    for label, m in models.items():
        names = [mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_ACTUATOR, i) for i in _muscles(m)]
        tl = names.index("TRIlong")
        for pn, pose in postures(m).items():
            p = elbow_capacity(m, pose)
            fl, ex = p[p > 0].sum(), -p[p < 0].sum()
            Ph = SE.problem(m, pose)
            flc = SE.lp_max(Ph, Ph["elb"], 0.0, None, linear=True)
            exc = SE.lp_max(Ph, -Ph["elb"], 0.0, None, linear=True)
            rows.append(dict(model=label, posture=pn, **{f"pose_{k}": round(v, 2) for k, v in pose.items()},
                             flexion_Nm=fl, extension_Nm=ex, ratio=ex / fl,
                             extension_without_TRIlong_Nm=ex + min(p[tl], 0.0),
                             flexion_cc_Nm=flc, extension_cc_Nm=exc, ratio_cc=exc / flc,
                             **{f"{n}_Nm": p[names.index(n)] for n in EXTENSORS + ("BIClong", "BICshort", "BRA", "BRD")}))
    return pd.DataFrame(rows)


# ------------------------------------------------------------------ Part 2: the Ellis 2017 balance
def build(m, elbow, gains):
    """bench_validation_ellis2017.build (held wrist, linear synergy, drive cap) on a given model."""
    rot = V.forearm_horizontal_rot(m, elbow)
    pose = dict(elv_angle=40.0, shoulder_elv=90.0, shoulder_rot=rot, elbow_flexion=float(elbow), pro_sup=0.0)
    names = V.Posture(m, free_wrist=True).names
    fixed = {n: np.radians(pose.get(n, 0.0)) for n in names}
    P = V.FixedPosture(m, w=D.W_FROZEN, free_wrist=True, weights=effort_weights(m, "pcsa", D.TRUNK_FACTOR_FROZEN),
                       fixed=fixed, coupling=D.coupling_matrix_for(m, V.CC), synergy=gains or None,
                       drop=TRUNK_JOINTS, drive_cap=bool(gains))
    return P, np.array([fixed[n] for n in names]), pose


def set_load(P, load):
    def law(Pp, xx):
        g = Pp.G(xx).T @ Pp.d.qfrc_bias
        return {"shoulder_elv": float(g[Pp.names.index("shoulder_elv")]) - load}
    P.assist, P._assist_dofs = law, {}


OTHER_ROW_WEIGHT = 1e3       # slack on a non-elbow row costs 1000x the elbow's: shortfall is put on the elbow


def lp_shortfall(P, x, carried=()):
    """Smallest equilibrium shortfall of any command: kept rows A u + s = c, 0 <= u <= 1, coupled
    Mc rows <= 1, min |s_elbow| + OTHER_ROW_WEIGHT * sum |s_other|; rows in `carried` cost nothing
    (a device carries them; their slack is then arbitrary and not reported). Returns ({row: s}, u)."""
    A, c = P.statics(x)
    n, na, nm = len(c), A.shape[1], len(P.muscles)
    ie = list(P.keep).index(P.names.index("elbow_flexion"))
    off = P.Mc[:nm] - np.eye(nm, na)
    Mr = P.Mc[np.where(np.any(np.abs(off) > 0, axis=1))[0]]
    w = np.full(n, OTHER_ROW_WEIGHT)
    w[ie] = 1.0
    w[[k for k, i in enumerate(P.keep) if P.names[i] in carried]] = 0.0
    r = linprog(np.r_[np.zeros(na), w, w], A_ub=np.hstack([Mr, np.zeros((len(Mr), 2 * n))]),
                b_ub=np.ones(len(Mr)), A_eq=np.hstack([A, np.eye(n), -np.eye(n)]), b_eq=c,
                bounds=[(0, 1)] * na + [(0, None)] * (2 * n), method="highs")
    assert r.status == 0, r.message
    s = r.x[na:na + n] - r.x[na + n:]
    return {P.names[k]: float(v) for k, v in zip(P.keep, s) if P.names[k] not in carried}, r.x[:na]


def decompose(P, x, u, label):
    """Elbow row (Nm, + flexion) of the solution u, split by muscle class and drive source."""
    A, _ = P.statics(x)
    ie_full = P.names.index("elbow_flexion")
    ie = list(P.keep).index(ie_full)
    Au = A[ie] @ np.linalg.inv(P.Mc)                          # elbow torque per unit received drive
    na = len(P.act)
    src = {"voluntary": u, "cocontraction": (P.Mc0 - np.eye(na)) @ u, "synergy": (P.Mc - P.Mc0) @ u}
    names = [mujoco.mj_id2name(P.m, mujoco.mjtObj.mjOBJ_ACTUATOR, i) for i in P.act]
    flex = Au > 0
    out = dict(case=label)
    for k, v in src.items():
        out[f"flexor_{k}_Nm"] = float((Au * v)[flex].sum())
        out[f"extensor_{k}_Nm"] = float((Au * v)[~flex].sum())
    Pg = V.Posture(P.m, free_wrist=True)
    Pg.set(x)
    Pg.d.act[:] = 0.0
    mujoco.mj_forward(P.m, Pg.d)
    Gx = Pg.G(x)
    out["gravity_Nm"] = float((Gx.T @ Pg.d.qfrc_bias)[ie_full])
    out["passive_Nm"] = float((Gx.T @ Pg.d.qfrc_actuator)[ie_full])
    a = P.drive(u)
    out["active_total_Nm"] = float(Au @ a)
    out["residual_Nm"] = out["gravity_Nm"] - out["passive_Nm"] - out["active_total_Nm"]
    tri = [names.index(n) for n in EXTENSORS]
    out["extensor_max_Nm"] = float(-Au[~flex].sum())
    out["extensor_max_without_TRIlong_Nm"] = float(-sum(Au[names.index(n)] for n in EXTENSORS[1:]))
    out.update({f"drive_{names[i]}": float(a[i]) for i in tri})
    out.update({f"drive_{n}": float(a[names.index(n)]) for n in ("BIClong", "BICshort", "BRA", "BRD", "DELT2")})
    out["flexor_max_Nm"] = float(Au[flex & (np.arange(na) < len(P.muscles))].sum())
    out["effort"] = P.synergy_effort(u, x) if P.synergy is not None else np.nan
    return out


def mvt_abd(m, pose, g):
    Ph = SE.problem(m, pose)
    return SE.lp_max(Ph, Ph["abd"], g, None, linear=True)


def stroke_model(extensor_scale=1.0, unweaken_extensors=False):
    m = seated_model()
    ids = [mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_ACTUATOR, n) for n in EXTENSORS]
    m.actuator_gainprm[ids, 2] *= extensor_scale
    f = fit_strength(m, profile=D.WEAKNESS_PROFILE)[0]
    if unweaken_extensors:
        mus = list(_muscles(m))
        f[[mus.index(i) for i in ids]] = 1.0
    return apply_strength(m, f)


def feasible_load(m, gains, elbow, carried=(), tol=0.0025):
    """Largest L (fraction of the model's own MVT_abd) with every kept, not carried row met by the LP."""
    P, x, pose = build(m, elbow, gains)
    M = mvt_abd(m, pose, gains.get("elbow_flexor", 0.0) if gains else 0.0)

    def ok(L):
        set_load(P, L * M)
        s, _ = lp_shortfall(P, x, carried)
        return sum(abs(v) for v in s.values()) < 1e-6
    if not ok(0.0):
        return 0.0, M
    lo, hi = 0.0, 1.0
    if ok(hi):
        return 1.0, M
    while hi - lo > tol:
        mid = 0.5 * (lo + hi)
        lo, hi = (mid, hi) if ok(mid) else (lo, mid)
    return lo, M


def main():
    os.makedirs(OUT, exist_ok=True)
    healthy = seated_model()
    stroke = stroke_model()
    S = strength_table({"myoarm_healthy": healthy, "stroke_dewald": stroke})
    S.to_csv(os.path.join(OUT, "elbow_strength_model.csv"), index=False)
    pd.DataFrame(REFERENCE, columns=["source", "group", "posture", "flexion", "extension"]).assign(
        ratio=lambda t: t.extension / t.flexion).to_csv(os.path.join(OUT, "elbow_strength_reference.csv"), index=False)

    # Part 2: decomposition at elbow 110, 25% and 12.5% load
    rows = []
    P, x, pose = build(stroke, 110, V.SYN)
    M = mvt_abd(stroke, pose, V.SYN["elbow_flexor"])
    for L in (0.125, 0.25):
        set_load(P, L * M)
        s, u = lp_shortfall(P, x)
        rows.append(dict(decompose(P, x, u, "LP min shortfall"), L=L, load_Nm=L * M,
                         **{f"lp_slack_{k}_Nm": v for k, v in s.items()}))
        u2, cost, res, _ = P.activations(x)
        rows.append(dict(decompose(P, x, u2, "posture solver"), L=L, load_Nm=L * M, solver_residual_Nm=res,
                         cap_ok=P.cap_info.get("cap_ok", True)))
    B = pd.DataFrame(rows)
    B.to_csv(os.path.join(OUT, "elbow_strength_balance.csv"), index=False)

    # the two rows that bind at 25%: terms at drive 1 (Nm, + = increasing joint angle)
    set_load(P, 0.25 * M)
    A, c = P.statics(x)
    Pg = V.Posture(stroke, free_wrist=True)
    Pg.set(x)
    Pg.d.act[:] = 0.0
    mujoco.mj_forward(stroke, Pg.d)
    Gx = Pg.G(x)
    R = np.zeros((stroke.nu, stroke.nv))
    mujoco.mju_sparse2dense(R, Pg.d.actuator_moment, Pg.d.moment_rownnz, Pg.d.moment_rowadr, Pg.d.moment_colind)
    tl = mujoco.mj_name2id(stroke, mujoco.mjtObj.mjOBJ_ACTUATOR, "TRIlong")
    nm = len(P.muscles)
    RT = []
    for row in ("elbow_flexion", "shoulder_rot"):
        j, k = P.names.index(row), list(P.keep).index(P.names.index(row))
        Au = (A[k] @ np.linalg.inv(P.Mc))[:nm]
        RT.append(dict(row=row, L=0.25, gravity_Nm=float((Gx.T @ Pg.d.qfrc_bias)[j]),
                       passive_Nm=float((Gx.T @ Pg.d.qfrc_actuator)[j]),
                       passive_TRIlong_Nm=float(Pg.d.actuator_force[tl] * (R[tl] @ Gx[:, j])),
                       active_needed_Nm=float(c[k]), capacity_pos_Nm=float(Au[Au > 0].sum()),
                       capacity_neg_Nm=float(Au[Au < 0].sum())))
    pd.DataFrame(RT).to_csv(os.path.join(OUT, "elbow_strength_rows.csv"), index=False)

    # counterfactuals: largest feasible load (each changes one term; analysis only)
    hr = S.query("model == 'myoarm_healthy' and posture == 'dewald'").ratio.iloc[0]
    half = {k: 0.5 * v for k, v in V.SYN.items()}
    ext = stroke_model(DEWALD_NONPARETIC_RATIO / hr)
    trip = stroke_model()
    trip.actuator_biasprm[tl, 7] *= 0.5                       # MuJoCo fpmax: passive force only
    tag = f"extensors x{DEWALD_NONPARETIC_RATIO / hr:.2f} (MyoArm EE/EF 0.74), refit"
    cases = [("core", stroke, V.SYN, ()), ("no synergy", stroke, {}, ()), ("synergy gain x0.5", stroke, half, ()),
             ("extensor weakness removed", stroke_model(unweaken_extensors=True), V.SYN, ()),
             (tag, ext, V.SYN, ()), ("TRIlong passive x0.5", trip, V.SYN, ()),
             ("core, elbow row carried", stroke, V.SYN, ("elbow_flexion",)),
             ("core, shoulder_rot row carried", stroke, V.SYN, ("shoulder_rot",)),
             ("core, elbow + shoulder_rot carried", stroke, V.SYN, ("elbow_flexion", "shoulder_rot")),
             (tag + ", shoulder_rot carried", ext, V.SYN, ("shoulder_rot",)),
             ("no synergy, shoulder_rot carried", stroke, {}, ("shoulder_rot",))]
    F = []
    for name, m, g, carried in cases:
        p = elbow_capacity(m, postures(m)["dewald"])
        for elbow in (110, 90):
            L, Mv = feasible_load(m, g, elbow, carried)
            F.append(dict(case=name, elbow=elbow, L_max=L, mvt_abd_Nm=Mv,
                          dewald_EE_over_EF=-p[p < 0].sum() / p[p > 0].sum(),
                          dewald_secondary_flexion=C.secondary_elbow_flexion(m, g, V.CC)[0] if g else 0.0))
    F = pd.DataFrame(F)
    F.to_csv(os.path.join(OUT, "elbow_strength_feasible_load.csv"), index=False)
    pd.set_option("display.width", 250)
    pd.set_option("display.max_columns", 40)
    print(S[["model", "posture", "flexion_Nm", "extension_Nm", "ratio", "extension_without_TRIlong_Nm",
             "flexion_cc_Nm", "extension_cc_Nm", "ratio_cc"]].round(3).to_string(index=False))
    print(B.T.round(3).to_string())
    print(pd.DataFrame(RT).round(3).to_string(index=False))
    print(F.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
