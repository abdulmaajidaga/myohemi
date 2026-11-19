"""
Drinking-task targets from the data, and posture predictions compared with the IK
(controller step 4, decision.md 11).

    python -m myohemi.controller.drinking --group healthy --w 1.0   # -> output/posture/

For each trial and labelled phase (Pick: hand at the glass on the table; Drink:
glass at the mouth):

* **Chair frame**: the IK pelvis (root) pose averaged over the rest frames (before
  Pick). The pelvis sits on the chair, so the chair frame is fixed for the trial.
* **Target**: the measured wrist (midpoint of WRA and WRB, the styloid markers)
  at the phase frame, averaged over +-5 frames (+-25 ms), expressed in the chair
  frame and placed into the seated model (whose pelvis is fixed at its root).
  Nothing else from the trial enters the prediction.
* **Reference**: the IK at the same frames (+-5): shoulder and elbow angles, and
  the trunk measured on the chest exactly as for the prediction (``trunk_measures``),
  relative to rest; the IK puts the trunk upright at rest, as the seated model is.

Task constraints (decision.md 11b; to be confirmed): at Pick the glass is upright
(grip line vertical); at Drink only sideways tilt is forbidden (the glass tilts
toward the face by an amount the cost decides). Glass mass: 0 at Pick (still on
the table), ``glass_drink`` kg at Drink (an assumption, tested by sensitivity).
"""
from __future__ import annotations

import argparse
import glob
import os
from concurrent.futures import ProcessPoolExecutor

import mujoco
import numpy as np
import pandas as pd

import myohemi.kinematics.ik as ik
from myohemi.controller.effort import effort_weights
from myohemi.controller.posture import Posture
from myohemi.data.audit import in_cohort, list_trials
from myohemi.models.seated import seated_model
from myohemi.utils.config import get_path

PHASES = {"pick": 0, "drink": 1}           # index into the phase labels (Pick, Drink, Place)
HALF = 5                                   # +-5 frames (+-25 ms at 200 Hz)
ARM = ("elv_angle", "shoulder_elv", "shoulder_rot", "elbow_flexion", "pro_sup")
GENERIC_START = {"elv_angle": 45.0, "shoulder_elv": 30.0, "elbow_flexion": 60.0}   # deg; not from the data


def trunk_measures(m, d):
    """Chest orientation and position in the world (= chair) frame of a model state:
    forward tilt (+ forward), lateral tilt (+ to the right), axial heading (+ to the
    left), all deg, and chest origin position (m). Chest frame: x anterior, y up."""
    c = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_BODY, "chest")
    R = d.xmat[c].reshape(3, 3)
    up, ant = R[:, 1], R[:, 0]
    return dict(trunk_forward=np.degrees(np.arctan2(-up[1], up[2])),
                trunk_lateral=np.degrees(np.arctan2(-up[0], up[2])),
                trunk_axial=np.degrees(np.arctan2(ant[0], -ant[1]))), d.xpos[c].copy()


def _ik_state(kin, row):
    x = np.array([row[n] / 1000.0 if n.startswith("root_t") else np.radians(row[n]) for n in kin.names])
    kin.set(x)
    mujoco.mj_forward(kin.m, kin.d)


def trial_tasks(group, trial):
    """Targets (seated-model world, m) and IK reference measures for each phase of one trial."""
    rep = pd.read_csv(os.path.join(get_path("output_dir"), "ik4", "ik_report.csv"))
    r = rep[rep.trial == trial].iloc[0]
    A = pd.read_csv(os.path.join(get_path("output_dir"), "ik4", group, trial + ".csv"))
    labels = ik._phase()[trial + ".csv"]
    M = ik.load_subject([os.path.join(get_path(f"data_{group}"), trial + ".csv")])[trial]
    kin = ik.Kin(ik.build_model(r.s_upper, r.s_fore), free_girdle=True)
    root = mujoco.mj_name2id(kin.m, mujoco.mjtObj.mjOBJ_BODY, "root")

    rest = A.iloc[:labels[0]]                                  # frames before Pick
    _ik_state(kin, rest.mean())
    p0, R0 = kin.d.xpos[root].copy(), kin.d.xmat[root].reshape(3, 3).copy()   # chair frame (lab)
    to_chair = lambda p: R0.T @ (p - p0)

    def chest_in_chair(row):
        _ik_state(kin, row)
        c = mujoco.mj_name2id(kin.m, mujoco.mjtObj.mjOBJ_BODY, "chest")
        Rc = R0.T @ kin.d.xmat[c].reshape(3, 3)
        up, ant = Rc[:, 1], Rc[:, 0]
        return (np.array([np.degrees(np.arctan2(-up[1], up[2])), np.degrees(np.arctan2(-up[0], up[2])),
                          np.degrees(np.arctan2(ant[0], -ant[1]))]), to_chair(kin.d.xpos[c]))
    rest_angles, rest_pos = chest_in_chair(rest.mean())

    seated_root = np.array([0.0, 0.0, 1.0])                    # seated model: pelvis fixed here, unrotated
    out = {}
    for phase, k in PHASES.items():
        f = labels[k]
        sl = slice(max(f - HALF, 0), f + HALF + 1)
        wrist_lab = 0.5 * (M["WRA"][sl] + M["WRB"][sl]).mean(axis=0) / 1000.0
        row = A.iloc[sl].mean()
        ang, pos = chest_in_chair(row)
        out[phase] = dict(
            target=seated_root + to_chair(wrist_lab), frame=f,
            measured={**{a: row[a] for a in ARM},
                      "trunk_forward": ang[0] - rest_angles[0], "trunk_lateral": ang[1] - rest_angles[1],
                      "trunk_axial": ang[2] - rest_angles[2],
                      "trunk_displacement_mm": 1000 * -(pos - rest_pos)[1]})   # anterior = -Y
    return dict(s_upper=r.s_upper, s_fore=r.s_fore, phases=out)


def predict(task, phase, w, glass_drink, trunk_strength=None, effort="pcsa"):
    """Solve the seated model for one phase; return predicted measures."""
    glass = glass_drink if phase == "drink" else 0.0
    m = seated_model(task["s_upper"], task["s_fore"], glass_mass=glass, trunk_strength=trunk_strength)
    P = Posture(m, w=w, free_wrist=True, weights=effort_weights(m, effort))
    x0 = np.array([np.radians(GENERIC_START.get(n, 0.0)) for n in P.names])
    ph = task["phases"][phase]
    r = P.solve(ph["target"], x0, upright=(phase == "pick"), sagittal=(phase == "drink"))
    P.set(r["x"])
    mujoco.mj_forward(m, P.d)
    ang, pos = trunk_measures(m, P.d)
    P.set(np.zeros(len(P.names)))
    mujoco.mj_forward(m, P.d)
    ang0, pos0 = trunk_measures(m, P.d)
    q = dict(zip(P.names, np.degrees(r["x"])))
    pred = {**{a: q[a] for a in ARM}, "wrist_flexion": q["flexion"], "wrist_deviation": q["deviation"],
            **{k: ang[k] - ang0[k] for k in ang}, "trunk_displacement_mm": 1000 * -(pos - pos0)[1]}
    return dict(pred=pred, ok=r["ok"], cost=r["cost"], wrist_error_mm=r["wrist_error_mm"],
                residual=r["equilibrium_residual"], message=str(r["message"]))


def _job(args):
    group, trial, w, glass = args
    task = trial_tasks(group, trial)
    rows = []
    for phase in PHASES:
        res = predict(task, phase, w, glass)
        meas = task["phases"][phase]["measured"]
        row = dict(group=group, subject=trial.split("_")[0], trial=trial, phase=phase, w=w, glass_drink=glass,
                   ok=res["ok"], cost=res["cost"], wrist_error_mm=res["wrist_error_mm"], residual=res["residual"])
        for k, v in res["pred"].items():
            row["pred_" + k] = v
        for k, v in meas.items():
            row["meas_" + k] = v
        rows.append(row)
    return rows


_LIMITS = None


def _one_thread():
    """Worker initialiser: one BLAS/OpenMP thread per process. Without it each worker
    used ~16 threads, and 14 workers on 16 cores ran at load ~130 (20x slower)."""
    global _LIMITS
    from threadpoolctl import threadpool_limits
    _LIMITS = threadpool_limits(1)


def run(group="healthy", w=1.0, glass=0.25, jobs=None, subjects=None):
    trials = sorted(os.path.basename(p)[:-4] for g, folder, p in list_trials()
                    if g == group and in_cohort(folder, p))
    if subjects:
        trials = [t for t in trials if t.split("_")[0] in subjects]
    with ProcessPoolExecutor(max_workers=jobs or os.cpu_count(), initializer=_one_thread) as ex:
        rows = [r for rs in ex.map(_job, [(group, t, w, glass) for t in trials]) for r in rs]
    T = pd.DataFrame(rows)
    out = os.path.join(get_path("output_dir"), "posture")
    os.makedirs(out, exist_ok=True)
    T.round(4).to_csv(os.path.join(out, f"{group}_w{w:g}_glass{glass:g}.csv"), index=False)
    return T


def main(argv=None):
    ap = argparse.ArgumentParser(description="Predict drinking postures and compare with the IK")
    ap.add_argument("--group", default="healthy")
    ap.add_argument("--w", type=float, default=1.0)
    ap.add_argument("--glass", type=float, default=0.25)
    ap.add_argument("--subjects", nargs="*")
    ap.add_argument("--jobs", type=int)
    a = ap.parse_args(argv)
    T = run(a.group, a.w, a.glass, a.jobs, a.subjects)
    print(T.groupby("phase")[["ok", "wrist_error_mm"]].agg(["mean", "max"]))


if __name__ == "__main__":
    main()
