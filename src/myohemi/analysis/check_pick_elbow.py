"""
Diagnostic (no model change): why the predicted Pick elbow is straighter than measured.

    python -m myohemi.analysis.check_pick_elbow [--jobs 3]   # -> output/diagnostics/pick_elbow_geometry.csv
    python -m myohemi.analysis.check_pick_elbow --fixed-trunk  # -> pick_fixed_trunk_solves.csv (6 solves)
    python -m myohemi.analysis.check_pick_elbow --fixed-trunk --healthy-first  # -> pick_fixed_trunk_healthy.csv (36)

Uses output/posture/full_model.csv (predictions) and the IK; no posture solves.

Per trial and phase:
* target: controller.drinking.trial_tasks (measured WRA/WRB midpoint, chair frame) -- the model's
  wrist is the mean of the styloid sites Radius_marker_r / Ulna_marker_r (posture.WRIST_SITES),
  the sites the IK scales the forearm to (ELB_L -> WRA/WRB midpoint).
* shoulder centre = humerus body origin. Measured: the IK's (free sternoclavicular joints) in the
  chair frame; model: target - predicted wrist-relative-to-shoulder (pred_wrist_* columns, the wrist
  meets the target within 0.5 mm). Both are expressed in the chair frame (x = right->left,
  y = posterior, z = up; the seated model's pelvis origin = chair origin).
* rest: the IK's shoulder at rest (frames before Pick) vs the seated model's at x = 0 (trunk upright,
  arm hanging, MyoArm's shoulder rhythm at elevation 0), same scale factors.
* implied elbow: on the subject's scaled model, the shoulder-centre -> styloid-midpoint distance as a
  function of elbow_flexion (at the row's pro_sup), inverted at the model's and the measured distance.
* model shoulder decomposition: seated model with the predicted arm angles, trunk joints set to the
  predicted chest angles (checked against the shoulder implied by the CSV) or to 0.
"""
from __future__ import annotations

import argparse
import os
from concurrent.futures import ProcessPoolExecutor

import mujoco
import numpy as np
import pandas as pd

import myohemi.kinematics.ik as ik
from myohemi.controller.drinking import ARM, HALF, PHASES, _ik_state, trial_tasks
from myohemi.controller.posture import Posture
from myohemi.models.seated import seated_model
from myohemi.utils.config import get_path

OUT = os.path.join(get_path("output_dir"), "diagnostics")
SEATED_ROOT = np.array([0.0, 0.0, 1.0])


def rel_from(r, src):
    """wrist - shoulder (m, chair axes) from the CSV's wrist measures (medial = +x, forward = -y)."""
    return np.array([r[f"{src}_wrist_medial_mm"], -r[f"{src}_wrist_forward_mm"], r[f"{src}_wrist_up_mm"]]) / 1000.0


class Geometry:
    def __init__(self, su, sf):
        self.m = seated_model(su, sf)
        self.P = Posture(self.m, free_wrist=True)
        self.hum = mujoco.mj_name2id(self.m, mujoco.mjtObj.mjOBJ_BODY, "humerus")
        self.chest = mujoco.mj_name2id(self.m, mujoco.mjtObj.mjOBJ_BODY, "chest")
        self.ulna = mujoco.mj_name2id(self.m, mujoco.mjtObj.mjOBJ_BODY, "ulna")
        self.elbows = np.arange(0.0, 150.01, 0.25)
        self._cache = {}

    def x(self, **deg):
        x = np.zeros(len(self.P.names))
        for n, v in deg.items():
            x[self.P.names.index(n)] = np.radians(v)
        return x

    def state(self, x):
        self.P.set(x)
        mujoco.mj_kinematics(self.m, self.P.d)
        d = self.P.d
        return dict(shoulder=d.xpos[self.hum].copy(), chest=d.xpos[self.chest].copy(), elbow=d.xpos[self.ulna].copy(),
                    wrist=d.site_xpos[self.P.sites].mean(0).copy())

    def distance_curve(self, pro_sup):
        key = round(float(pro_sup), 1)
        if key not in self._cache:
            dist = []
            for e in self.elbows:
                s = self.state(self.x(elbow_flexion=e, pro_sup=key))
                dist.append(np.linalg.norm(s["wrist"] - s["shoulder"]))
            self._cache[key] = np.array(dist)
        return self._cache[key]

    def implied_elbow(self, dist, pro_sup):
        """Elbow flexion (deg) giving shoulder -> wrist distance dist (m); nan outside the range."""
        c = self.distance_curve(pro_sup)          # decreasing with flexion
        if dist > c.max() or dist < c.min():
            return np.nan
        return float(np.interp(dist, c[::-1], self.elbows[::-1]))


def ik_geometry(group, trial, su, sf):
    """IK shoulder / chest (chair frame, m) at rest and at each phase, and the free SC angles."""
    A = pd.read_csv(os.path.join(get_path("output_dir"), "ik4", group, trial + ".csv"))
    labels = ik._phase()[trial + ".csv"]
    kin = ik.Kin(ik.build_model(su, sf), free_girdle=True)
    bid = lambda n: mujoco.mj_name2id(kin.m, mujoco.mjtObj.mjOBJ_BODY, n)
    rest = A.iloc[:labels[0]].mean()
    _ik_state(kin, rest)
    p0, R0 = kin.d.xpos[bid("root")].copy(), kin.d.xmat[bid("root")].reshape(3, 3).copy()
    to_chair = lambda p: R0.T @ (p - p0)
    out = {"rest": dict(shoulder=to_chair(kin.d.xpos[bid("humerus")]), chest=to_chair(kin.d.xpos[bid("chest")]),
                        sc2=rest.get("sternoclavicular_r2", np.nan), sc3=rest.get("sternoclavicular_r3", np.nan))}
    for phase, k in PHASES.items():
        f = labels[k]
        row = A.iloc[max(f - HALF, 0):f + HALF + 1].mean()
        _ik_state(kin, row)
        out[phase] = dict(shoulder=to_chair(kin.d.xpos[bid("humerus")]), chest=to_chair(kin.d.xpos[bid("chest")]),
                          elbow=to_chair(kin.d.xpos[bid("ulna")]),
                          sc2=row.get("sternoclavicular_r2", np.nan), sc3=row.get("sternoclavicular_r3", np.nan))
    return out


def seated_sc(g, x):
    """The seated model's sternoclavicular angles (deg, from the rhythm) at x."""
    g.P.set(x)
    q = {}
    for n in ("sternoclavicular_r2", "sternoclavicular_r3"):
        j = mujoco.mj_name2id(g.m, mujoco.mjtObj.mjOBJ_JOINT, n)
        q[n] = np.degrees(g.P.d.qpos[g.m.jnt_qposadr[j]])
    return q


def trial_rows(args):
    group, trial, rows = args
    from threadpoolctl import threadpool_limits
    with threadpool_limits(1):
        task = trial_tasks(group, trial)
        su, sf = task["s_upper"], task["s_fore"]
        g = Geometry(su, sf)
        geo = ik_geometry(group, trial, su, sf)
        s0 = g.state(np.zeros(len(g.P.names)))
        sc0 = seated_sc(g, np.zeros(len(g.P.names)))
        out = []
        for r in rows:
            ph = r["phase"]
            target = task["phases"][ph]["target"] - SEATED_ROOT              # chair frame
            sh_meas = target - rel_from(r, "meas")
            sh_ik = geo[ph]["shoulder"]
            sh_pred = target - rel_from(r, "pred")
            xa = {a: r[f"pred_{a}"] for a in ARM}
            xa.update(flexion=r["pred_wrist_flexion"], deviation=r["pred_wrist_deviation"])
            trunk = dict(trunk_forward_lean=r["pred_trunk_forward"], trunk_lateral_lean=r["pred_trunk_lateral"],
                         trunk_axial_rotation=r["pred_trunk_axial"])
            s_full = g.state(g.x(**xa, **trunk))
            s_upright = g.state(g.x(**xa))
            sc = seated_sc(g, g.x(**xa))
            d_pred = np.linalg.norm(rel_from(r, "pred"))
            d_meas = np.linalg.norm(rel_from(r, "meas"))
            # upper arm and forearm lengths of this scaled model (joint centres), at the default pose
            L1 = np.linalg.norm(s0["elbow"] - s0["shoulder"])
            L2 = np.linalg.norm(s0["wrist"] - s0["elbow"])
            cos_meas = (L1 ** 2 + L2 ** 2 - d_meas ** 2) / (2 * L1 * L2)
            cos_pred = (L1 ** 2 + L2 ** 2 - d_pred ** 2) / (2 * L1 * L2)
            mm = lambda v: 1000 * np.asarray(v)
            row = dict(group=group, config=r["config"], trial=trial, subject=trial.split("_")[0], phase=ph,
                       s_upper=su, s_fore=sf, ok=r["ok"], cost=r["cost"],
                       L_upper_mm=mm(L1), L_fore_mm=mm(L2),
                       d_meas_mm=mm(d_meas), d_pred_mm=mm(d_pred),
                       elbow_meas=r["meas_elbow_flexion"], elbow_pred=r["pred_elbow_flexion"],
                       elbow_implied_meas=g.implied_elbow(d_meas, r["meas_pro_sup"]),
                       elbow_implied_pred=g.implied_elbow(d_pred, r["pred_pro_sup"]),
                       elbow_cosine_meas=180 - np.degrees(np.arccos(np.clip(cos_meas, -1, 1))),
                       elbow_cosine_pred=180 - np.degrees(np.arccos(np.clip(cos_pred, -1, 1))),
                       ik_vs_csv_shoulder_mm=mm(np.linalg.norm(sh_ik - sh_meas)),
                       trunk_check_mm=mm(np.linalg.norm(s_full["shoulder"] - SEATED_ROOT - sh_pred)),
                       pred_trunk_forward=r["pred_trunk_forward"], pred_trunk_lateral=r["pred_trunk_lateral"],
                       pred_trunk_axial=r["pred_trunk_axial"], meas_trunk_forward=r["meas_trunk_forward"],
                       pred_shoulder_elv=r["pred_shoulder_elv"], meas_shoulder_elv=r["meas_shoulder_elv"],
                       pred_elv_angle=r["pred_elv_angle"], meas_elv_angle=r["meas_elv_angle"],
                       pred_wrist_flexion=r["pred_wrist_flexion"], pred_wrist_deviation=r["pred_wrist_deviation"],
                       ik_sc2_rest=geo["rest"]["sc2"], ik_sc3_rest=geo["rest"]["sc3"],
                       ik_sc2=geo[ph]["sc2"], ik_sc3=geo[ph]["sc3"],
                       model_sc2_rest=sc0["sternoclavicular_r2"], model_sc3_rest=sc0["sternoclavicular_r3"],
                       model_sc2=sc["sternoclavicular_r2"], model_sc3=sc["sternoclavicular_r3"])
            for lab, v in (("target", target), ("sh_meas", sh_meas), ("sh_pred", sh_pred),
                           ("sh_ik_rest", geo["rest"]["shoulder"]), ("sh_model_rest", s0["shoulder"] - SEATED_ROOT),
                           ("sh_model_upright", s_upright["shoulder"] - SEATED_ROOT),
                           ("chest_ik_rest", geo["rest"]["chest"]), ("chest_model_rest", s0["chest"] - SEATED_ROOT)):
                for ax, c in zip("xyz", mm(v)):
                    row[f"{lab}_{ax}_mm"] = c
            out.append(row)
        return out


FIXED_TRUNK_TRIALS = [("healthy", "01_12_1", None, "healthy"), ("stroke", "S13_12_1", "dewald", "stroke"),
                      ("stroke", "S16_12_1", "dewald", "stroke")]


def _fixed_trunk_job(a):
    """Pick solved with the trunk held upright (0) or at the measured chest angles (few solves)."""
    from threadpoolctl import threadpool_limits
    import myohemi.controller.drinking as D
    group, trial, wk, defg, variant = a
    with threadpool_limits(1):
        task = D.trial_tasks(group, trial)
        meas = task["phases"]["pick"]["measured"]
        fix = {"trunk_forward_lean": 0.0, "trunk_lateral_lean": 0.0, "trunk_axial_rotation": 0.0}
        if variant == "measured":
            fix = {"trunk_forward_lean": meas["trunk_forward"], "trunk_lateral_lean": meas["trunk_lateral"],
                   "trunk_axial_rotation": meas["trunk_axial"]}
        r = D.predict(task, "pick", D.W_FROZEN, 0.25, trunk_factor=D.TRUNK_FACTOR_FROZEN, weakness=wk,
                      fix=fix, **D.deficits(defg))
        p = r["pred"]
        return dict(trial=trial, variant=variant, ok=r["ok"], cost=r["cost"],
                    **{k: p[k] for k in ("shoulder_elv", "elv_angle", "elbow_flexion", "wrist_forward_mm",
                                         "trunk_forward", "trunk_lateral", "trunk_axial", "wrist_flexion",
                                         "wrist_deviation")},
                    meas_elbow=meas["elbow_flexion"], starts_ok=sum(s["ok"] for s in r["per_start"]),
                    start_costs=[round(s["cost"], 3) if s["ok"] else None for s in r["per_start"]])


def fixed_trunk(jobs=3, healthy_first=False):
    """healthy_first: every healthy cohort subject's first trial, healthy model (review R3 E5/T4,
    decision.md 18) -> pick_fixed_trunk_healthy.csv; default: the three trials of decision.md 15."""
    trials = FIXED_TRUNK_TRIALS
    name = "pick_fixed_trunk_solves.csv"
    if healthy_first:
        import myohemi.controller.drinking as D
        trials = [("healthy", t, None, "healthy") for t in D.cohort_trials("healthy", first_only=True)]
        name = "pick_fixed_trunk_healthy.csv"
    args = [(g, t, wk, dg, v) for g, t, wk, dg in trials for v in ("upright", "measured")]
    with ProcessPoolExecutor(jobs) as ex:
        T = pd.DataFrame(list(ex.map(_fixed_trunk_job, args)))
    T.to_csv(os.path.join(OUT, name), index=False)
    print(T.round(2).to_string())


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--jobs", type=int, default=3)
    ap.add_argument("--fixed-trunk", action="store_true", help="6 Pick solves with the trunk held (slow)")
    ap.add_argument("--healthy-first", action="store_true", help="with --fixed-trunk: all healthy first trials")
    a = ap.parse_args(argv)
    if a.fixed_trunk:
        return fixed_trunk(a.jobs, a.healthy_first)
    T = pd.read_csv(os.path.join(get_path("output_dir"), "posture", "full_model.csv"), dtype={"subject": str})
    T["config"] = np.where(T.weakness == "none", "healthy model", "stroke model")
    args = [(grp, t, sub.to_dict("records")) for (grp, t), sub in T.groupby(["group", "trial"])]
    with ProcessPoolExecutor(max_workers=a.jobs) as ex:
        rows = [r for rs in ex.map(trial_rows, args) for r in rs]
    os.makedirs(OUT, exist_ok=True)
    D = pd.DataFrame(rows)
    D.round(3).to_csv(os.path.join(OUT, "pick_elbow_geometry.csv"), index=False)
    print(D.shape)


if __name__ == "__main__":
    main()
