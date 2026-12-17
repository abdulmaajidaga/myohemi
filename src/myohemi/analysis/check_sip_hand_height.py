"""
Diagnostic (no model change): why the healthy model holds the hand too low at the sip.

The core model's healthy Drink (sip) puts the wrist 24.3 mm lower relative to the shoulder centre
than measured (subject means, 18 subjects, output/posture/full_model.csv), and the rim height,
its one calibrated parameter, moves this only from -14 to -24 mm over 20-80 mm (decision.md 13).

Both heights are the styloid midpoint minus the shoulder centre (``humerus`` body origin), in the
chair axes (drinking.trial_tasks / predict): measured = WRA/WRB markers minus the IK's humerus
(sternoclavicular joints free); predicted = the model's styloid sites (Radius/Ulna_marker_r, the
IK's targets for WRA/WRB) minus its humerus (MyoArm's shoulder rhythm). At the sip the hand is not
a target: the lowest rim point is held at the lips (site ``mouth`` on the head, models/seated.MOUTH),
so the predicted wrist height = mouth above the shoulder + hand below the mouth.

Exact decomposition, per trial, of bias = predicted - measured wrist height (mm), with the chest
frame as the common reference (R = chest orientation in the chair frame, m = mouth and s =
shoulder centre in the chest frame, h = wrist height below the mouth; m0 = the model's mouth with
the head upright):

    neck      e_z R_p (m_p - m0)            the model's head flexion lowering the lips
    trunk     e_z (R_p - R_m)(m0 - s_p)     the model's trunk tilt vs the IK's, on mouth-shoulder
    girdle    e_z R_m (s_m - s_IKrhythm)    IK free sternoclavicular joints vs MyoArm's rhythm
    shoulder  e_z R_m (s_IKrhythm - s_p)    rest of the shoulder-centre placement on the chest
    marker    -(marker - site)_z            skin markers vs the IK's sites (IK residual)
    rest      everything else: the hand below the lips (glass, grip, tilt) and every way the
              subject's lips sit on the chest other than the model's (head size, posture, neck)

The neck term is also checked causally: the first trial per subject solved again with the head
held upright (0 deg; core controller, rim 35 mm), 18 solves (``--solve``). A second, kinematic
decomposition (which coordinates differ) puts the measured IK angles into the seated model:
Shapley shares of the five arm angles, the trunk tilt, the IK-vs-model shoulder and the marker.

Size: the per-subject bias is correlated with the arm scales (ik_report.csv s_upper, s_fore) and
the IK shoulder centre's lab height at rest (same chair for everyone assumed: sitting-height proxy).

    python -m myohemi.analysis.check_sip_hand_height            # geometry only, no solves (~1 min)
    python -m myohemi.analysis.check_sip_hand_height --solve    # + 18 neck-upright solves (~5 min)
    -> output/diagnostics/sip_hand_height_terms.csv, sip_hand_height_kinematic.csv,
       sip_hand_height_subjects.csv, sip_hand_height_neck0.csv (--solve)
"""
from __future__ import annotations

import argparse
import itertools
import math
import os
from concurrent.futures import ProcessPoolExecutor

import mujoco
import numpy as np
import pandas as pd
from scipy.optimize import least_squares
from scipy.stats import pearsonr

import myohemi.kinematics.ik as ik
from myohemi.controller import drinking as dr
from myohemi.controller.posture import WRIST_SITES, Posture
from myohemi.models.seated import seated_model
from myohemi.utils.config import get_path

OUT = os.path.join(get_path("output_dir"), "diagnostics")
FULL = os.path.join(get_path("output_dir"), "posture", "full_model.csv")
ARM = dr.ARM
TRUNK = ("trunk_forward_lean", "trunk_lateral_lean", "trunk_axial_rotation")
EZ = np.array([0.0, 0.0, 1.0])


def _bid(m, n):
    return mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_BODY, n)


def _sid(m, n):
    return mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_SITE, n)


class Seated:
    """Seated model (neck) of one subject, set from named coordinates (deg); couplings enforced."""

    def __init__(self, s_upper, s_fore):
        self.m = seated_model(s_upper, s_fore, neck=True)
        self.P = Posture(self.m, free_wrist=True)
        self.names = list(self.P.names)
        self.chest, self.hum = _bid(self.m, "chest"), _bid(self.m, "humerus")
        self.wr = [_sid(self.m, s) for s in WRIST_SITES]
        self.mouth = _sid(self.m, "mouth")
        self.ang0 = self.trunk_angles({})

    def set(self, q):
        self.P.set(np.array([math.radians(q.get(n, 0.0)) for n in self.names]))
        mujoco.mj_kinematics(self.m, self.P.d)
        d = self.P.d
        return dict(R=d.xmat[self.chest].reshape(3, 3).copy(), C=d.xpos[self.chest].copy(),
                    S=d.xpos[self.hum].copy(), W=d.site_xpos[self.wr].mean(axis=0), M=d.site_xpos[self.mouth].copy())

    def trunk_angles(self, q):
        self.set(q)
        return np.array(list(dr.trunk_measures(self.m, self.P.d)[0].values()))

    def from_pred(self, row):
        """Predicted state from a full_model.csv row: arm, neck, wrist 0; trunk joints fitted to
        the reported chest angles (relative to the zero pose)."""
        q = {a: row["pred_" + a] for a in ARM}
        q["neck_flexion"] = row["pred_neck_flexion"]
        goal = np.array([row["pred_trunk_forward"], row["pred_trunk_lateral"], row["pred_trunk_axial"]]) + self.ang0
        f = lambda t: self.trunk_angles({**q, **dict(zip(TRUNK, t))}) - goal
        t = least_squares(f, goal - self.ang0, xtol=1e-12, ftol=1e-12).x
        q.update(dict(zip(TRUNK, t)))
        return q


class Measured:
    """IK of one trial at its Drink frames (drinking.trial_tasks' conventions, chair frame)."""

    def __init__(self, group, trial, s_upper, s_fore):
        A = pd.read_csv(os.path.join(get_path("output_dir"), "ik4", group, trial + ".csv"))
        labels = ik._phase()[trial + ".csv"]
        Mk = ik.load_subject([os.path.join(get_path(f"data_{group}"), trial + ".csv")])[trial]
        model = ik.build_model(s_upper, s_fore)
        self.free, self.rh = ik.Kin(model, free_girdle=True), ik.Kin(model, free_girdle=False)
        m = model
        root, self.chest, self.hum = _bid(m, "root"), _bid(m, "chest"), _bid(m, "humerus")
        self.wr = [_sid(m, s) for s in WRIST_SITES]
        rest = A.iloc[:labels[0]].mean()
        self._set(self.free, rest)
        d = self.free.d
        self.p0, self.R0 = d.xpos[root].copy(), d.xmat[root].reshape(3, 3).copy()
        self.rest_shoulder_lab_z = float(d.xpos[self.hum][2])
        self.rest = self.state(self.free, rest)
        f = labels[dr.PHASES["drink"]]
        sl = slice(max(f - dr.HALF, 0), f + dr.HALF + 1)
        self.row = A.iloc[sl].mean()
        self.marker = self.to_chair(0.5 * (Mk["WRA"][sl] + Mk["WRB"][sl]).mean(axis=0) / 1000.0)
        self.drink = self.state(self.free, self.row)
        self.drink_rhythm = self.state(self.rh, self.row)

    def to_chair(self, p):
        return self.R0.T @ (p - self.p0) + np.array([0.0, 0.0, 1.0])   # seated pelvis origin at z 1

    @staticmethod
    def _set(kin, row):
        kin.set(np.array([row[n] / 1000.0 if n.startswith("root_t") else math.radians(row[n]) for n in kin.names]))

    def state(self, kin, row):
        self._set(kin, row)
        d = kin.d
        return dict(R=self.R0.T @ d.xmat[self.chest].reshape(3, 3), C=self.to_chair(d.xpos[self.chest]),
                    S=self.to_chair(d.xpos[self.hum]), W=self.to_chair(d.site_xpos[self.wr].mean(axis=0)))

    def trunk_joints(self, seated):
        """Seated-model trunk joints giving the IK's Drink chest orientation in the chair frame."""
        R = self.drink["R"]
        up, ant = R[:, 1], R[:, 0]
        goal = np.degrees([np.arctan2(-up[1], up[2]), np.arctan2(-up[0], up[2]), np.arctan2(ant[0], -ant[1])])
        f = lambda t: seated.trunk_angles(dict(zip(TRUNK, t))) - goal
        return dict(zip(TRUNK, least_squares(f, goal - seated.ang0, xtol=1e-12, ftol=1e-12).x))


def in_chest(st, p):
    return st["R"].T @ (p - st["C"])


def trial_terms(args):
    row, (s_upper, s_fore) = args
    sm = Seated(s_upper, s_fore)
    me = Measured(row["group"], row["trial"], s_upper, s_fore)
    qp = sm.from_pred(row)
    p = sm.set(qp)
    p0 = sm.set({**qp, "neck_flexion": 0.0})               # head upright, all else as predicted
    up_p = 1000 * (p["W"] - p["S"])[2]
    up_m = 1000 * (me.marker - me.drink["S"])[2]
    Rp, Rm = p["R"], me.drink["R"]
    m_p, m0 = in_chest(p, p["M"]), in_chest(p0, p0["M"])
    s_p, s_m, s_rh = in_chest(p, p["S"]), in_chest(me.drink, me.drink["S"]), in_chest(me.drink_rhythm, me.drink_rhythm["S"])
    T = dict(neck=EZ @ Rp @ (m_p - m0), trunk=EZ @ (Rp - Rm) @ (m0 - s_p),
             girdle=EZ @ Rm @ (s_m - s_rh), shoulder=EZ @ Rm @ (s_rh - s_p),
             marker=-(me.marker - me.drink["W"])[2])
    T = {k: 1000 * v for k, v in T.items()}
    bias = up_p - up_m
    T["rest"] = bias - sum(T.values())
    h_p = 1000 * (p["W"] - p["M"])[2]                      # wrist above the lips (predicted)
    # implied head angle: the model's head angle putting the lips where this subject's measured wrist
    # would need them, with the model's wrist-above-lips and the subject's own trunk and shoulder
    need = up_m + 1000 * (me.drink["S"] - me.drink["C"])[2] - h_p   # lips above the chest origin, mm
    ths = np.arange(-60.0, 48.5, 0.5)
    lips = np.array([1000 * EZ @ Rm @ in_chest(sm.set({**qp, "neck_flexion": t}), sm.P.d.site_xpos[sm.mouth].copy())
                     for t in ths])
    implied = float(np.interp(need, lips[::-1], ths[::-1]))   # lips fall as the head flexes
    out = dict(group=row["group"], subject=row["subject"], trial=row["trial"], s_upper=s_upper, s_fore=s_fore,
               pred_up_mm=up_p, meas_up_mm=up_m, csv_pred_up_mm=row["pred_wrist_up_mm"],
               csv_meas_up_mm=row["meas_wrist_up_mm"], bias_mm=bias, **{f"term_{k}_mm": v for k, v in T.items()},
               pred_neck_deg=qp["neck_flexion"], pred_trunk_forward=row["pred_trunk_forward"],
               meas_trunk_forward=row["meas_trunk_forward"], wrist_above_lips_mm=h_p,
               lips_above_shoulder_pred_mm=1000 * (p["M"] - p["S"])[2],
               lips_above_shoulder_upright_mm=1000 * (p0["M"] - p0["S"])[2],
               implied_neck_deg=implied, rest_shoulder_lab_z_mm=1000 * me.rest_shoulder_lab_z,
               shoulder_rest_chair_z_ik_mm=1000 * me.rest["S"][2], shoulder_rest_chair_z_model_mm=1000 * sm.set({})["S"][2])
    # kinematic decomposition: measured IK angles in the seated model, Shapley over the arm angles
    qm_arm = {a: me.row[a] for a in ARM}
    qm_trunk = me.trunk_joints(sm)
    base = {**qp, "neck_flexion": qp["neck_flexion"]}

    def up_rel(arm, trunk):
        st = sm.set({**base, **arm, **trunk})
        return 1000 * (st["W"] - st["S"])[2]
    pt = {k: qp[k] for k in TRUNK}
    phi = {a: 0.0 for a in ARM}
    n = len(ARM)
    for a in ARM:
        others = [b for b in ARM if b != a]
        for k in range(n):
            for sub in itertools.combinations(others, k):
                wgt = math.factorial(k) * math.factorial(n - k - 1) / math.factorial(n)
                with_a = {b: (qp[b] if b in sub or b == a else qm_arm[b]) for b in ARM}
                wo_a = {b: (qp[b] if b in sub else qm_arm[b]) for b in ARM}
                phi[a] += wgt * (up_rel(with_a, qm_trunk) - up_rel(wo_a, qm_trunk))
    up_seated_meas = up_rel(qm_arm, qm_trunk)
    K = {f"kin_{a}_mm": v for a, v in phi.items()}
    K["kin_trunk_mm"] = up_p - up_rel({a: qp[a] for a in ARM}, qm_trunk)
    K["kin_ik_vs_model_shoulder_mm"] = up_seated_meas - 1000 * (me.drink["W"] - me.drink["S"])[2]
    K["kin_marker_mm"] = T["marker"]
    K["kin_residual_mm"] = bias - sum(K.values())
    out.update(K)
    out.update({f"pred_{a}": qp[a] for a in ARM}, **{f"meas_{a}": me.row[a] for a in ARM})
    return out


def _solve_neck0(args):
    trial, = args
    task = dr.trial_tasks("healthy", trial)
    res = dr.predict(task, "drink", dr.W_FROZEN, 0.25, trunk_factor=dr.TRUNK_FACTOR_FROZEN,
                     rim_height=dr.RIM_HEIGHT_FROZEN, neck_deg=0.0, **dr.deficits("healthy"))
    meas = task["phases"]["drink"]["measured"]
    return dict(trial=trial, subject=trial.split("_")[0], ok=res["ok"], cost=res["cost"],
                **{"pred_" + k: res["pred"][k] for k in ("wrist_up_mm", "wrist_forward_mm", "wrist_medial_mm",
                                                         "shoulder_elv", "elbow_flexion", "trunk_forward")},
                meas_wrist_up_mm=meas["wrist_up_mm"], meas_wrist_forward_mm=meas["wrist_forward_mm"])


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    ap.add_argument("--solve", action="store_true", help="also solve the first trials with the head upright")
    ap.add_argument("--jobs", type=int, default=os.cpu_count())
    a = ap.parse_args(argv)
    os.makedirs(OUT, exist_ok=True)
    F = pd.read_csv(FULL, dtype={"subject": str})
    H = F[(F.group == "healthy") & (F.phase == "drink")].reset_index(drop=True)
    rep = pd.read_csv(os.path.join(get_path("output_dir"), "ik4", "ik_report.csv")).set_index("trial")
    args = [(r, (rep.loc[r["trial"], "s_upper"], rep.loc[r["trial"], "s_fore"])) for _, r in H.iterrows()]
    with ProcessPoolExecutor(max_workers=a.jobs, initializer=dr._one_thread) as ex:
        R = pd.DataFrame(list(ex.map(trial_terms, args)))
    R["first_trial"] = ~R.subject.duplicated()
    chk = (R.pred_up_mm - R.csv_pred_up_mm).abs().max(), (R.meas_up_mm - R.csv_meas_up_mm).abs().max()
    print(f"reconstruction check (max |diff| mm): predicted {chk[0]:.3f}, measured {chk[1]:.3f}")
    kin = [c for c in R if c.startswith("kin_")] + [f"pred_{x}" for x in ARM] + [f"meas_{x}" for x in ARM]
    R.drop(columns=kin).round(3).to_csv(os.path.join(OUT, "sip_hand_height_terms.csv"), index=False)
    R[["subject", "trial", "first_trial", "bias_mm"] + kin].round(3).to_csv(
        os.path.join(OUT, "sip_hand_height_kinematic.csv"), index=False)

    terms = [c for c in R if c.startswith("term_")]
    S = R.groupby("subject")[["bias_mm", *terms, "pred_neck_deg", "implied_neck_deg", "meas_up_mm", "pred_up_mm",
                              "s_upper", "s_fore", "rest_shoulder_lab_z_mm", "wrist_above_lips_mm",
                              *[c for c in R if c.startswith("kin_")]]].mean()
    S.round(3).to_csv(os.path.join(OUT, "sip_hand_height_subjects.csv"))
    print(f"\nPer-subject means (n {len(S)}): term, mean, SD, min, max (mm)")
    for c in ["bias_mm", *terms]:
        print(f"  {c:22s} {S[c].mean():7.1f} {S[c].std():6.1f} {S[c].min():7.1f} {S[c].max():7.1f}")
    print(f"  predicted head flexion {S.pred_neck_deg.mean():.1f} deg (SD {S.pred_neck_deg.std():.1f}); "
          f"implied by the measured wrist {S.implied_neck_deg.mean():.1f} deg (median {S.implied_neck_deg.median():.1f}, "
          f"SD {S.implied_neck_deg.std():.1f}; {int(((R.implied_neck_deg <= -59.9) | (R.implied_neck_deg >= 48)).sum())}"
          f"/{len(R)} trials clamped at the scanned range -60..48 deg)")
    print(f"  lips above shoulder: predicted {R.lips_above_shoulder_pred_mm.mean():.1f}, head upright "
          f"{R.lips_above_shoulder_upright_mm.mean():.1f}; wrist above lips {R.wrist_above_lips_mm.mean():.1f} mm")
    print("\nKinematic decomposition (measured IK angles in the seated model), per-subject means (mm):")
    for c in [c for c in S if c.startswith("kin_")]:
        print(f"  {c:30s} {S[c].mean():7.1f} {S[c].std():6.1f}")
    print("\nSize: Pearson r (p) of the per-subject bias with")
    for c in ("s_upper", "s_fore", "rest_shoulder_lab_z_mm"):
        r, pv = pearsonr(S[c], S.bias_mm)
        print(f"  {c:24s} r {r:+.2f} (p {pv:.2f})")
    r, pv = pearsonr(S.meas_up_mm, S.bias_mm)
    print(f"  measured wrist height    r {r:+.2f} (p {pv:.3f})")

    if a.solve:
        first = R[R.first_trial].trial.tolist()
        with ProcessPoolExecutor(max_workers=a.jobs, initializer=dr._one_thread) as ex:
            N = pd.DataFrame(list(ex.map(_solve_neck0, [(t,) for t in first])))
        base = R[R.first_trial].set_index("trial")
        N["bias_neck0_mm"] = N.pred_wrist_up_mm - N.meas_wrist_up_mm
        N["bias_core_mm"] = N.trial.map(base.bias_mm)
        N["change_mm"] = N.bias_neck0_mm - N.bias_core_mm
        N["geometric_neck_term_mm"] = N.trial.map(base.term_neck_mm)
        N.round(3).to_csv(os.path.join(OUT, "sip_hand_height_neck0.csv"), index=False)
        print(f"\nHead held upright (first trials, {int(N.ok.sum())}/{len(N)} ok): bias {N.bias_core_mm.mean():.1f} -> "
              f"{N.bias_neck0_mm.mean():.1f} mm (change {N.change_mm.mean():+.1f}; geometric neck term "
              f"{N.geometric_neck_term_mm.mean():+.1f}); RMS {np.sqrt((N.bias_core_mm ** 2).mean()):.1f} -> "
              f"{np.sqrt((N.bias_neck0_mm ** 2).mean()):.1f}; forward bias "
              f"{(N.pred_wrist_forward_mm - N.meas_wrist_forward_mm).mean():+.1f} mm")


if __name__ == "__main__":
    main()
