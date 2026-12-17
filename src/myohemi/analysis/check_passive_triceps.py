"""
Diagnostic (no model change): passive generalised torques of MyoArm's muscles on the elbow and
the shoulder coordinates, with all activations 0.

    python -m myohemi.analysis.check_passive_triceps      # -> output/diagnostics/passive_*.csv
    python -m myohemi.analysis.check_passive_triceps sensitivity [trials]   # triceps passive x0.5, stroke sip

MuJoCo muscle (gaintype = biastype = muscle, the same 9 parameters in gainprm and biasprm:
range0, range1, F0, scale, lmin, lmax, vmax, fpmax, fvmax). With a rigid tendon, MuJoCo maps the
actuator (musculotendon) length onto a normalised fibre length
    L0 = (lengthrange1 - lengthrange0) / (range1 - range0),   L = range0 + (len - lengthrange0) / L0,
i.e. lengthrange spans exactly the operating range [range0, range1] of L. Passive force
(mju_muscleBias): 0 for L <= 1; with b = (1 + lmax) / 2, F = -F0 fpmax x^2 / 2, x = (L - 1)/(b - 1)
for 1 < L <= b; F = -F0 fpmax (1/2 + (L - b)/(b - 1)) beyond (linear). This script checks that
formula against mujoco.mju_muscleBias and against d.actuator_force at zero activation.

Generalised torque per muscle i on DOF j: actuator_moment[i, j] * actuator_force[i] (activation 0,
velocity 0: the force is the passive part only). Torques on the independent shoulder coordinates
include the shoulder-rhythm couplings: G^T tau (as controller.posture.Posture.statics).
Sign: + = toward increasing coordinate (elbow_flexion + = flexion, so negative = extending).
"""
from __future__ import annotations

import os

import mujoco
import numpy as np
import pandas as pd

from myohemi.controller.posture import Posture
from myohemi.models.seated import seated_model
from myohemi.utils.config import get_path

OUT = os.path.join(get_path("output_dir"), "diagnostics")
SHOULDER = ("elv_angle", "shoulder_elv", "shoulder_rot")
TRI = ("TRIlong", "TRIlat", "TRImed")
ELBOWS = np.arange(0, 141, 10)
ELEVS = (0, 45, 90)
PLANES = (0, 40, 90)
SUBJECTS = {"reference": (1.0, 1.0), "S3": (1.1690, 1.1760)}   # S3: the largest scale factors


def bias_formula(L, F0, lmax, fpmax):
    b = 0.5 * (1 + lmax)
    if L <= 1:
        return 0.0
    if L <= b:
        x = (L - 1) / (b - 1)
        return -F0 * fpmax * 0.5 * x * x
    return -F0 * fpmax * (0.5 + (L - b) / (b - 1))


class Probe:
    def __init__(self, m):
        self.m = m
        self.P = Posture(m, free_wrist=True)
        self.d = self.P.d
        self.mus = self.P.muscles
        self.names = [mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_ACTUATOR, i) for i in range(m.nu)]
        self.k = {n: self.P.names.index(n) for n in self.P.names}
        self.elbow_dof = m.jnt_dofadr[mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_JOINT, "elbow_flexion")]
        self.ulna = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_BODY, "ulna")
        self.humerus = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_BODY, "humerus")

    def x(self, **deg):
        x = np.zeros(len(self.P.names))
        for n, v in deg.items():
            if n in self.k:
                x[self.k[n]] = np.radians(v)
        return x

    def evaluate(self, x):
        """Per-muscle passive torque on the elbow DOF and G^T-projected on the shoulder coordinates."""
        m, d = self.m, self.d
        self.P.set(x)
        d.act[:] = 0.0
        d.ctrl[:] = 0.0
        mujoco.mj_forward(m, d)
        R = np.zeros((m.nu, m.nv))
        mujoco.mju_sparse2dense(R, d.actuator_moment, d.moment_rownnz, d.moment_rowadr, d.moment_colind)
        F = d.actuator_force.copy()
        tau = R * F[:, None]                                  # (nu, nv) per-muscle generalised force
        G = self.P.G(x)
        tau_ind = tau @ G                                     # (nu, n_ind)
        grav = G.T @ d.qfrc_bias
        prm = m.actuator_gainprm
        lr = m.actuator_lengthrange
        L0 = (lr[:, 1] - lr[:, 0]) / (prm[:, 1] - prm[:, 0])
        L = prm[:, 0] + (d.actuator_length - lr[:, 0]) / L0
        return dict(tau_elbow=tau[:, self.elbow_dof], tau_ind=tau_ind, F=F, L=L, L0=L0,
                    grav=grav, R_elbow=R[:, self.elbow_dof], length=d.actuator_length.copy())

    def forearm_z(self, x):
        self.P.set(x)
        mujoco.mj_kinematics(self.m, self.d)
        f = self.d.site_xpos[self.P.sites].mean(0) - self.d.xpos[self.ulna]
        return f / np.linalg.norm(f)

    def horizontal_rot(self, elv, plane, elbow):
        """shoulder_rot (deg) making the forearm (elbow -> styloid midpoint) closest to horizontal,
        pointing anteriorly; nan when no rotation in range brings it within 3 deg of horizontal."""
        lo, hi = np.degrees(self.P.lo[self.k["shoulder_rot"]]), np.degrees(self.P.hi[self.k["shoulder_rot"]])
        rots = np.arange(np.ceil(lo), np.floor(hi) + 0.1, 0.5)
        f = np.array([self.forearm_z(self.x(elv_angle=plane, shoulder_elv=elv, shoulder_rot=r,
                                            elbow_flexion=elbow)) for r in rots])
        ok = (np.abs(f[:, 2]) < np.sin(np.radians(3))) & (-f[:, 1] > 0)
        if not ok.any():
            return np.nan
        # among near-horizontal rotations, the most anterior forearm
        return float(rots[ok][np.argmax(-f[ok, 1])])


def check_bias_formula(m, d):
    worst = 0.0
    for i in np.where(m.actuator_dyntype == mujoco.mjtDyn.mjDYN_MUSCLE)[0]:
        prm = m.actuator_biasprm[i, :9]
        for L in np.linspace(0.5, 2.0, 31):
            L0 = (m.actuator_lengthrange[i, 1] - m.actuator_lengthrange[i, 0]) / (prm[1] - prm[0])
            ln = m.actuator_lengthrange[i, 0] + (L - prm[0]) * L0
            a = mujoco.mju_muscleBias(ln, m.actuator_lengthrange[i], m.actuator_acc0[i], prm)
            worst = max(worst, abs(a - bias_formula(L, prm[2], prm[5], prm[7])))
    return worst


def grid(subject, s_upper, s_fore):
    m = seated_model(s_upper, s_fore)
    pr = Probe(m)
    rows, contrib = [], []
    tri = [pr.names.index(n) for n in TRI]
    for plane in PLANES:
        for elv in ELEVS:
            for elbow in ELBOWS:
                for rot_kind in ("rot0", "forearm_horizontal"):
                    rot = 0.0 if rot_kind == "rot0" else pr.horizontal_rot(elv, plane, elbow)
                    if np.isnan(rot):
                        continue
                    e = pr.evaluate(pr.x(elv_angle=plane, shoulder_elv=elv, shoulder_rot=rot, elbow_flexion=elbow))
                    row = dict(subject=subject, s_upper=s_upper, s_fore=s_fore, elv_angle=plane, shoulder_elv=elv,
                               rot_kind=rot_kind, shoulder_rot=rot, elbow_flexion=elbow,
                               elbow_passive_Nm=e["tau_elbow"][pr.mus].sum(),
                               **{f"{c}_passive_Nm": e["tau_ind"][pr.mus, pr.k[c]].sum() for c in SHOULDER})
                    for n, i in zip(TRI, tri):
                        row[f"{n}_L"] = e["L"][i]
                        row[f"{n}_Fpas_frac"] = -e["F"][i] / m.actuator_gainprm[i, 2]
                        row[f"{n}_Fpas_N"] = -e["F"][i]
                        row[f"{n}_elbow_Nm"] = e["tau_elbow"][i]
                        row[f"{n}_elbow_arm_mm"] = 1000 * e["R_elbow"][i]
                        for c in SHOULDER:
                            row[f"{n}_{c}_Nm"] = e["tau_ind"][i, pr.k[c]]
                    rows.append(row)
                    order = np.argsort(-np.abs(e["tau_elbow"][pr.mus]))[:5]
                    for rank, j in enumerate(order):
                        i = pr.mus[j]
                        if abs(e["tau_elbow"][i]) < 1e-3:
                            break
                        contrib.append(dict(subject=subject, elv_angle=plane, shoulder_elv=elv, rot_kind=rot_kind,
                                            shoulder_rot=rot, elbow_flexion=elbow, rank=rank + 1,
                                            muscle=pr.names[i], elbow_Nm=e["tau_elbow"][i], L=e["L"][i],
                                            Fpas_N=-e["F"][i]))
    return pd.DataFrame(rows), pd.DataFrame(contrib)


def task_postures(trials=None):
    """Passive moments at the predicted and measured Pick / Drink postures of output/posture/full_model.csv."""
    T = pd.read_csv(os.path.join(get_path("output_dir"), "posture", "full_model.csv"), dtype={"subject": str})
    rep = pd.read_csv(os.path.join(get_path("output_dir"), "ik4", "ik_report.csv")).drop_duplicates("trial")
    scale = rep.set_index("trial")[["s_upper", "s_fore"]]
    rows = []
    cache = {}
    for _, r in T.iterrows():
        if trials is not None and r.trial not in trials:
            continue
        key = (r.trial, r.phase)
        su, sf = scale.loc[r.trial]
        if r.trial not in cache:
            cache[r.trial] = (seated_model(su, sf), seated_model(su, sf, glass_mass=0.25))
        m = cache[r.trial][1 if r.phase == "drink" else 0]
        pr = Probe(m)
        tri = [pr.names.index(n) for n in TRI]
        config = "healthy model" if r.weakness == "none" else "stroke model"
        for src in ("pred", "meas"):
            ang = dict(elv_angle=r[f"{src}_elv_angle"], shoulder_elv=r[f"{src}_shoulder_elv"],
                       shoulder_rot=r[f"{src}_shoulder_rot"], elbow_flexion=r[f"{src}_elbow_flexion"],
                       pro_sup=r[f"{src}_pro_sup"])
            if src == "pred":
                ang.update(flexion=r.pred_wrist_flexion, deviation=r.pred_wrist_deviation)
            e = pr.evaluate(pr.x(**ang))
            row = dict(group=r.group, config=config, trial=r.trial, phase=r.phase, posture=src,
                       **{k: v for k, v in ang.items()},
                       elbow_passive_Nm=e["tau_elbow"][pr.mus].sum(),
                       elbow_gravity_Nm=e["grav"][pr.k["elbow_flexion"]],
                       **{f"{c}_passive_Nm": e["tau_ind"][pr.mus, pr.k[c]].sum() for c in SHOULDER},
                       **{f"{c}_gravity_Nm": e["grav"][pr.k[c]] for c in SHOULDER})
            for n, i in zip(TRI, tri):
                row[f"{n}_L"] = e["L"][i]
                row[f"{n}_elbow_Nm"] = e["tau_elbow"][i]
                row[f"{n}_shoulder_rot_Nm"] = e["tau_ind"][i, pr.k["shoulder_rot"]]
                row[f"{n}_shoulder_elv_Nm"] = e["tau_ind"][i, pr.k["shoulder_elv"]]
            rows.append(row)
    return pd.DataFrame(rows)


def main():
    os.makedirs(OUT, exist_ok=True)
    m = seated_model()
    print("max |formula - mju_muscleBias| over all muscles, L 0.5-2.0:", check_bias_formula(m, mujoco.MjData(m)))
    pr = Probe(m)
    e = pr.evaluate(pr.x(elv_angle=40, shoulder_elv=90, elbow_flexion=90))
    i = pr.names.index("TRIlong")
    prm = m.actuator_biasprm[i]
    print("TRIlong at test pose: L %.4f, actuator_force %.2f N, formula %.2f N" % (
        e["L"][i], e["F"][i], bias_formula(e["L"][i], prm[2], prm[5], prm[7])))
    print("muscle parameters (range0, range1, F0, lmax, fpmax, lengthrange, L0):")
    for n in TRI + ("ANC", "BIClong", "BICshort", "BRA", "BRD"):
        i = pr.names.index(n)
        g = m.actuator_gainprm[i]
        print(f"  {n:8s} {g[0]:.3f} {g[1]:.3f} {g[2]:7.1f} {g[5]:.2f} {g[7]:.3f} "
              f"[{m.actuator_lengthrange[i, 0]:.4f}, {m.actuator_lengthrange[i, 1]:.4f}] L0 {1000 * e['L0'][i]:.1f} mm")
    frames, contribs = [], []
    for s, (su, sf) in SUBJECTS.items():
        g, c = grid(s, su, sf)
        frames.append(g)
        contribs.append(c)
    G = pd.concat(frames)
    C = pd.concat(contribs)
    G.round(4).to_csv(os.path.join(OUT, "passive_grid.csv"), index=False)
    C.round(4).to_csv(os.path.join(OUT, "passive_grid_top_contributors.csv"), index=False)
    T = task_postures()
    T.round(4).to_csv(os.path.join(OUT, "passive_task_postures.csv"), index=False)
    print(G.shape, C.shape, T.shape)




# ------------------------------------------------------------------ sensitivity (not a fix)
# Load-time override, in this diagnostic only: the triceps heads' passive force scaled by
# PASSIVE_FACTOR (biasprm[7] = fpmax; MuJoCo's passive force is linear in it, the active force does
# not use it). Stroke model, task-defined Drink (sip), core configuration as run_full.
PASSIVE_FACTOR = 0.5


def _scaled_passive_model(factor):
    import myohemi.controller.drinking as D
    base = D.seated_model

    def model(*a, **k):
        m = base(*a, **k)
        for n in TRI:
            i = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_ACTUATOR, n)
            m.actuator_biasprm[i, 7] *= factor
        return m
    return model


def _sens_job(args):
    trial, factor = args
    from threadpoolctl import threadpool_limits
    import myohemi.controller.drinking as D
    with threadpool_limits(1):
        if factor != 1.0:
            D.seated_model = _scaled_passive_model(factor)
        task = D.trial_tasks("stroke", trial)
        r = D.predict(task, "drink", D.W_FROZEN, 0.25, trunk_factor=D.TRUNK_FACTOR_FROZEN,
                      weakness=D.WEAKNESS_PROFILE, rim_height=D.RIM_HEIGHT_FROZEN, neck_deg=D.NECK_CORE,
                      **D.deficits("stroke"))
        p = r["pred"]
        return dict(trial=trial, triceps_passive_factor=factor, ok=r["ok"], cost=r["cost"], residual=r["residual"],
                    starts_ok=sum(s["ok"] for s in r["per_start"]),
                    **{k: p[k] for k in ("shoulder_elv", "elv_angle", "elbow_flexion", "shoulder_rot", "trunk_lateral",
                                         "trunk_forward", "neck_flexion", "wrist_up_mm", "wrist_forward_mm",
                                         "a_biceps", "a_triceps", "a_deltoid_clavicular", "synergy_effort")})


def sensitivity(trials, jobs=3, factor=PASSIVE_FACTOR):
    from concurrent.futures import ProcessPoolExecutor
    args = [(t, f) for t in trials for f in (1.0, factor)]
    with ProcessPoolExecutor(jobs) as ex:
        rows = list(ex.map(_sens_job, args))
    T = pd.DataFrame(rows)
    T.round(4).to_csv(os.path.join(OUT, "passive_triceps_sensitivity_drink.csv"), index=False)
    print(T.round(3).to_string())
    return T


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1 and sys.argv[1] == "sensitivity":   # ... sensitivity S11_12_1 S13_12_1 S4_12_1
        sensitivity(sys.argv[2:] or ["S11_12_1", "S13_12_1", "S4_12_1"])
    else:
        main()
