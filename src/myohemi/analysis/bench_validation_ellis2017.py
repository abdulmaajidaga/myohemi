"""Bench validation V1: Ellis, Schut & Dewald 2017 fixed-posture test (flexion synergy vs abduction load).

VALIDATION ONLY: no model parameter is changed or fitted here.

Protocol (Ellis et al. 2017; first taken from notes/literature_arm_support.md 4i, then checked against the
full text, PMC5507628, on 2026-12-17: elbow 110 deg flexion confirmed, medians traced; "trunk strapped" is not
stated in the paper, decision.md 15): ACT3D, shoulder 90 deg abduction, 40 deg horizontal
adduction, elbow "110 deg flexion", trunk strapped; loads L = 0, 12.5, 25, 37.5, 50 % of the subject's maximal
abduction torque (0 %: arm lifted, weight carried by the robot). Biceps EMG at lift (median, normalised):
0.07, 0.09, 0.15, 0.16, 0.19.

Model mapping (all stated before running; every alternative is run and reported, none is chosen on results):
* Posture: elv_angle 40, shoulder_elv 90 (MyoArm: elv_angle 0 = frontal plane, as calibrate.ELLIS_POSITIONS
  pos2 maps "40 deg horizontal adduction"). Elbow: the source text says "110 deg elbow flexion"; MyoArm's
  elbow_flexion is 0 when straight. Two readings run: elbow_flexion = 110 (flexion angle; confirmed as
  the protocol by the full text, whose reach target is a further 90 deg of extension) and 70 (included angle
  110; kept as a sensitivity). shoulder_rot: the ACT3D moves the arm in a
  horizontal plane, so the forearm is horizontal: shoulder_rot solved so the elbow-wrist vector has zero
  vertical component (the root with the forearm pointing forward/medially). pro_sup 0 (not stated by the
  source as available here), wrist flexion/deviation 0, trunk 0.
* Trunk strapped: the trunk equilibrium rows are removed (the strap carries them).
* Wrist: "held" (core model convention: angle fixed, its equilibrium kept by the muscles) and "locked" (the
  device/orthosis carries the wrist; its rows removed). Both reported.
* Load (abduction torque the muscles supply = L x MVT_abd): assistance on shoulder_elv
  tau_a = (G^T g)_elv - L * MVT_abd, so the muscles' total (active + passive) generalised force on the
  shoulder_elv coordinate equals L * MVT_abd. MVT_abd from the dual-task LP helpers
  (analysis.synergy_saturation_ellis.problem / lp_max: abduction about the synergy's elevation axis, pose set
  directly without the shoulder rhythm, active force only), with the same synergy form as the run.
  The LP maximum about the elevation axis is mapped 1:1 to the shoulder_elv coordinate; the discrepancy is
  reported (angle between the axes; LP maximum of the coordinate torque at the rhythm-consistent state).
  Support variants: "elv_only" (as the task brief: only shoulder_elv assisted; gravity on the other arm
  coordinates is held by muscles) and "full_arm" (the robot also carries the arm's gravity on every other
  held arm coordinate, i.e. GravitySupport 1 there, the protocol's "weight carried by the robot").
* Synergy forms: linear core (PostureSynergy, gain 0.891), saturating g * min(e/e_s, 1), g 0.60, e_s 0.10
  (constant drive K on PostureSynergy's targets through the co-contraction chain, fixed-point on e), none.

    OMP_NUM_THREADS=1 python -m myohemi.analysis.bench_validation_ellis2017
"""
from __future__ import annotations

import os
import time

import mujoco
import numpy as np
import pandas as pd
from scipy.optimize import brentq

from myohemi.analysis import synergy_saturation_ellis as SE
from myohemi.controller import drinking as D
from myohemi.controller.effort import effort_weights
from myohemi.controller.posture import Posture
from myohemi.impairment.strength import apply_strength, fit_strength
from myohemi.impairment.synergy import PostureSynergy, target_muscles
from myohemi.models.seated import TRUNK_JOINTS, seated_model
from myohemi.utils.config import get_path

LOADS = (0.0, 0.125, 0.25, 0.375, 0.5)
ELLIS_BICEPS = (0.07, 0.09, 0.15, 0.16, 0.19)
ELLIS_BRD = (0.08, 0.06, 0.10, 0.10, 0.10)
SYN = D.DEFICITS["stroke"]["synergy"]
CC = D.DEFICITS["stroke"]["cocontraction"]
G_SAT, ES_SAT = 0.60, 0.10
GROUPS = tuple(SYN)
ARM = ("elv_angle", "shoulder_elv", "shoulder_rot", "elbow_flexion", "pro_sup")
OUT = os.path.join(get_path("output_dir"), "bench", "validation")
# Received drive <= 1 (Posture(drive_cap), decision.md 15), as in the core model since 2026-12-17; the
# saturating form's constant drive is outside the cap's formulation, so it stays uncapped (reported).
# Set MYOHEMI_ELLIS_NOCAP=1 to reproduce the uncapped run of 2026-12-16.
DRIVE_CAP = os.environ.get("MYOHEMI_ELLIS_NOCAP") != "1"


class FixedPosture(Posture):
    """Posture with (i) equilibrium rows of `drop` coordinates removed (carried by a strap/device) and
    (ii) an optional constant involuntary drive K on the synergy targets (saturating form), passed through
    the coupling chain (Mc), its torque moved to the right-hand side (as analysis.synergy_saturation_bound)."""

    def __init__(self, *a, drop=(), **k):
        super().__init__(*a, **k)
        self.keep = np.array([i for i, n in enumerate(self.names) if n not in drop])
        tg = target_muscles(self.m)
        pos = {int(a): i for i, a in enumerate(self.act)}
        self.tvec = np.zeros(len(self.act))
        for t in GROUPS:                          # as PostureSynergy: a muscle in two groups gets 2x
            for i in tg[t]:
                self.tvec[pos[int(i)]] += 1.0
        self.K = 0.0

    def statics(self, x):
        A, c = super().statics(x)
        if self.K:
            c = c - A @ (self.K * self.tvec)
        return A[self.keep], c[self.keep]

    def drive(self, u, x=None):
        if x is not None:
            self.statics(x)
        return self.Mc @ (u + self.K * self.tvec)


def forearm_horizontal_rot(m, elbow):
    """shoulder_rot (deg) putting the forearm (elbow->wrist) horizontal at elv 40 / elevation 90."""
    P = Posture(m, free_wrist=True)
    S = PostureSynergy(m, {})

    def z(rot):
        x = np.zeros(len(P.names))
        for k, v in dict(elv_angle=40, shoulder_elv=90, shoulder_rot=rot, elbow_flexion=elbow).items():
            x[P.names.index(k)] = np.radians(v)
        P.set(x)
        mujoco.mj_kinematics(m, P.d)
        f = P.d.site_xpos[P.sites].mean(0) - P.d.xpos[S.ulna]
        return f[2] / np.linalg.norm(f)
    return float(brentq(z, 20.0, 80.0))           # one root in this range (forearm pointing forward/medial)


def build(elbow, wrist, form):
    m = seated_model()
    apply_strength(m, fit_strength(m, profile=D.WEAKNESS_PROFILE)[0])
    rot = forearm_horizontal_rot(m, elbow)
    pose = dict(elv_angle=40.0, shoulder_elv=90.0, shoulder_rot=rot, elbow_flexion=float(elbow), pro_sup=0.0)
    names = Posture(m, free_wrist=True).names
    fixed = {n: np.radians(pose.get(n, 0.0)) for n in names}
    drop = TRUNK_JOINTS + (("flexion", "deviation") if wrist == "locked" else ())
    P = FixedPosture(m, w=D.W_FROZEN, free_wrist=True, weights=effort_weights(m, "pcsa", D.TRUNK_FACTOR_FROZEN),
                     fixed=fixed, coupling=D.coupling_matrix_for(m, CC), synergy=SYN if form == "linear" else None,
                     drop=drop, drive_cap=DRIVE_CAP and form != "saturating")
    x = np.array([fixed[n] for n in names])
    return m, P, x, pose


def mvt(m, pose, form, P, x):
    """MVT_abd (Nm): (a) helper convention (synergy_saturation_ellis.problem at `pose`, no rhythm, elevation
    axis); (b) LP maximum of the shoulder_elv coordinate torque at the Posture state (rhythm applied);
    (c) LP maximum of the 3D moment about the elevation axis at the Posture state."""
    g, es, lin = {"linear": (SE.G_LINEAR, None, True), "saturating": (G_SAT, ES_SAT, False),
                  "none": (0.0, None, True)}[form]
    Ph = SE.problem(m, pose)
    a = SE.lp_max(Ph, Ph["abd"], g, es, linear=lin)
    # (b), (c) at the rhythm-consistent state: same LP, objective rows from this state
    mus = SE._muscles(m)
    Pg = Posture(m, free_wrist=True)               # no coupling: B per unit drive
    B, _ = Pg.statics(x)
    act_pos = {int(i): k for k, i in enumerate(Pg.act)}
    coord = B[Pg.names.index("shoulder_elv"), [act_pos[int(i)] for i in mus]]
    S = PostureSynergy(m, {k: 1.0 for k in SYN})
    d = Pg.d
    Pg.set(x)
    d.act[:] = 0.0
    mujoco.mj_forward(m, d)
    R = np.zeros((m.nu, m.nv))
    mujoco.mju_sparse2dense(R, d.actuator_moment, d.moment_rownnz, d.moment_rowadr, d.moment_colind)
    Ax = np.stack([d.xaxis[j] for j in S.gh], axis=1)
    F = -(d.actuator_force.copy())
    d.act[:] = 1.0
    mujoco.mj_forward(m, d)
    Fa = -d.actuator_force.copy() - F            # active force at full activation, this state
    ax = S.abduction_axis(d)
    abd3 = (((-R[:, [m.jnt_dofadr[j] for j in S.gh]] @ np.linalg.pinv(Ax)) @ ax) * Fa)[mus]
    jse = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_JOINT, "shoulder_elv")
    angle = float(np.degrees(np.arccos(min(1.0, abs(ax @ d.xaxis[jse])))))
    Pst = dict(Ph, abd=coord)
    b = SE.lp_max(Pst, coord, g, es, linear=lin)
    Pst3 = dict(Ph, abd=abd3)
    c = SE.lp_max(Pst3, abd3, g, es, linear=lin)
    return dict(mvt_helper=a, mvt_coord_state=b, mvt_axis_state=c, axis_angle_deg=angle)


def solve(P, x, form, tol=1e-6, maxit=200):
    """Inner activation problem at x; saturating form by fixed-point on K. Returns (u, cost, res, K, it, conv)."""
    S = PostureSynergy(P.m, {})
    nm = len(P.muscles)
    effort = lambda u: float(S.weights(P.d)[P.act[:nm]] @ u[:nm] / S.W)
    if form != "saturating":
        u, cost, res, _ = P.activations(x)
        return u, cost, res, 0.0, 0, True
    P.K, hist = 0.0, []
    for it in range(1, maxit + 1):
        u, cost, res, _ = P.activations(x)       # leaves P.d at x
        Kn = G_SAT * min(effort(u) / ES_SAT, 1.0)
        hist.append(Kn)
        if abs(Kn - P.K) < tol:
            P.K = Kn
            u, cost, res, _ = P.activations(x)
            return u, cost, res, Kn, it, True
        P.K = Kn
    return u, cost, res, P.K, maxit, False


def run():
    rows, meta = [], []
    t0 = time.time()
    for elbow in (110, 70):
        for wrist in ("held", "locked"):
            for form in ("linear", "saturating", "none"):
                m, P, x, pose = build(elbow, wrist, form)
                M = mvt(m, pose, form, P, x)
                # gravity and passive load at x (independent coordinates, unassisted)
                Pg = Posture(m, free_wrist=True)
                Pg.set(x)
                Pg.d.act[:] = 0.0
                mujoco.mj_forward(m, Pg.d)
                Gx = Pg.G(x)
                grav = Gx.T @ Pg.d.qfrc_bias
                tau0 = Gx.T @ Pg.d.qfrc_actuator
                ie = P.names.index("shoulder_elv")
                meta.append(dict(elbow=elbow, wrist=wrist, form=form, shoulder_rot=pose["shoulder_rot"], **M,
                                 gravity_elv_Nm=grav[ie], passive_elv_Nm=tau0[ie],
                                 **{f"gravity_{n}_Nm": grav[P.names.index(n)] for n in ARM if n != "shoulder_elv"}))
                for support in ("elv_only", "full_arm"):
                    for L, eb, er in zip(LOADS, ELLIS_BICEPS, ELLIS_BRD):
                        load = L * M["mvt_helper"]
                        others = [P.names[k] for k in P.keep if P.names[k] != "shoulder_elv"]

                        def law(Pp, xx, load=load, support=support, others=tuple(others)):
                            g = Pp.G(xx).T @ Pp.d.qfrc_bias
                            out = {"shoulder_elv": float(g[Pp.names.index("shoulder_elv")]) - load}
                            if support == "full_arm":
                                out.update({n: float(g[Pp.names.index(n)]) for n in others})
                            return out
                        P.assist = law
                        P._assist_dofs = {}
                        u, cost, res, K, it, conv = solve(P, x, form)
                        a = P.drive(u, x)
                        nm = len(P.muscles)
                        an = dict(zip([mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_ACTUATOR, i) for i in P.act], a))
                        S = PostureSynergy(m, {})
                        P.set(x)
                        mujoco.mj_forward(m, P.d)
                        e = float(S.weights(P.d)[P.act[:nm]] @ u[:nm] / S.W)
                        rows.append(dict(elbow=elbow, wrist=wrist, form=form, drive_cap=bool(P.drive_cap), support=support, L=L, load_Nm=load,
                                         effort=e, K=K, iterations=it, converged=conv, cost=cost, residual=res,
                                         biceps=np.mean([an["BIClong"], an["BICshort"]]), brachioradialis=an["BRD"],
                                         triceps=np.mean([an[n] for n in ("TRIlong", "TRIlat", "TRImed")]),
                                         delt_ant=an["DELT1"], delt_mid=an["DELT2"],
                                         max_drive=float(a[:nm].max()), n_drive_gt1=int(np.sum(a[:nm] > 1)),
                                         ellis_biceps=eb, ellis_brd=er))
                print(f"elbow {elbow} wrist {wrist} {form}: {time.time() - t0:.0f} s", flush=True)
    T, Mt = pd.DataFrame(rows), pd.DataFrame(meta)
    key = ["elbow", "wrist", "form", "support"]
    ref = T[T.L == 0.5].set_index(key)
    for col in ("biceps", "brachioradialis"):
        T[col + "_rel50"] = [r[col] / ref.loc[tuple(r[k] for k in key), col] for _, r in T.iterrows()]
    T["ellis_biceps_rel50"] = T.ellis_biceps / ELLIS_BICEPS[-1]
    T["ellis_brd_rel50"] = T.ellis_brd / ELLIS_BRD[-1]
    os.makedirs(OUT, exist_ok=True)
    T.to_csv(os.path.join(OUT, "ellis2017_fixed_posture.csv"), index=False)
    Mt.to_csv(os.path.join(OUT, "ellis2017_mvt_axes.csv"), index=False)
    return T, Mt


if __name__ == "__main__":
    t0 = time.time()
    T, Mt = run()
    pd.set_option("display.width", 250)
    pd.set_option("display.max_columns", 40)
    print(Mt.round(3).to_string())
    print(T.round(4).to_string())
    print(f"{time.time() - t0:.0f} s")
