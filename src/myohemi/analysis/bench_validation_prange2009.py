"""Bench validation V2: Prange et al. 2009-style supported table reach (trunk strapped).

VALIDATION ONLY: no model parameter is changed or fitted here.

Prange et al. 2009 (notes/literature_arm_support.md 4a): Freebal gravity compensation (fraction not printed),
trunk strapped, table reach. Measured: EMG down 25-50 % in 5 of 6 muscles (triceps unchanged during reach);
at target the elbow 5 deg more extended (132 -> 137 deg included angle), shoulder elevation +6 deg at the
START of reach (53 -> 59 deg).

Model: core stroke model (Dewald weakness, synergy 0.891, co-contraction 0.250) at the Pick phase
(drinking.predict, the measured wrist target, glass upright), patients' first trials, trunk held at rest
(trunk_forward_lean = trunk_lateral_lean = trunk_axial_rotation = 0 via predict(fix=...)). GravitySupport
fractions 0 / 0.5 / 1.0 on ("shoulder_elv",) and on ("shoulder_elv", "elv_angle"). Healthy model
(DEFICITS["healthy"], no weakness) on the healthy first trials at 0 and 1.0 (both joint sets).
Posture mobility: with the wrist target, the upright glass and the trunk held, the range of elbow_flexion and
shoulder_elv over the constraint manifold is computed (SLSQP min / max from the unassisted solution).

    OMP_NUM_THREADS=1 python -m myohemi.analysis.bench_validation_prange2009
"""
from __future__ import annotations

import os
import time
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd
from scipy.optimize import minimize

import myohemi.controller.drinking as D
from myohemi.bench.assist import GravitySupport
from myohemi.utils.config import get_path

TRUNK_FIX = {"trunk_forward_lean": 0.0, "trunk_lateral_lean": 0.0, "trunk_axial_rotation": 0.0}
OUT = os.path.join(get_path("output_dir"), "bench", "validation")
_last = {}


class Capture(D.Posture):
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        _last["P"] = self


D.Posture = Capture


def manifold_range(P, x0, target):
    """Min / max of elbow_flexion and shoulder_elv (deg) over {wrist = target, grip line vertical} with the
    posture's bounds (trunk held)."""
    cons = [{"type": "eq", "fun": lambda x: P.wrist(x) - target, "jac": lambda x: P.wrist_jac(x)},
            {"type": "eq", "fun": lambda x: P.grip_axis(x)[:2], "jac": lambda x: P.grip_axis_jac(x)[:2]},
            {"type": "ineq", "fun": lambda x: P.grip_axis(x)[2:], "jac": lambda x: P.grip_axis_jac(x)[2:]}]
    out = {}
    for name in ("elbow_flexion", "shoulder_elv"):
        k = P.names.index(name)
        for sgn, lab in ((1, "min"), (-1, "max")):
            e = np.zeros(len(x0))
            e[k] = sgn
            r = minimize(lambda x: float(e @ x), x0, jac=lambda x: e, method="SLSQP", constraints=cons,
                         bounds=list(zip(P.lo, P.hi)), options={"maxiter": 300, "ftol": 1e-10})
            feas = (1000 * np.linalg.norm(P.wrist(r.x) - target) < 0.5
                    and np.degrees(np.arcsin(min(1.0, np.linalg.norm(P.grip_axis(r.x)[:2])))) < 1.0)
            out[f"{name}_{lab}"] = float(np.degrees(r.x[k])) if feas else np.nan
    return out


def one(args):
    group, trial, fraction, joints = args
    t0 = time.time()
    task = D.trial_tasks(group, trial)
    law = GravitySupport(fraction, joints) if fraction else None
    stroke = group == "stroke"
    r = D.predict(task, "pick", D.W_FROZEN, 0.25, trunk_factor=D.TRUNK_FACTOR_FROZEN,
                  weakness=D.WEAKNESS_PROFILE if stroke else None, fix=TRUNK_FIX, assist=law,
                  **D.deficits("stroke" if stroke else "healthy"))
    P = _last["P"]
    x = r["x"]
    u, cost, res, _ = P.activations(x)
    nm = len(P.muscles)
    e = np.nan
    if P.synergy is not None:
        P.set(x)
        import mujoco
        mujoco.mj_forward(P.m, P.d)
        e = float(P.synergy.weights(P.d)[P.act[:nm]] @ u[:nm] / P.synergy.W)
    tau, tind = P.assist_force(x)
    row = dict(group=group, trial=trial, fraction=fraction, joints="+".join(joints), ok=r["ok"], cost=r["cost"],
               residual=r["residual"], wrist_error_mm=r["wrist_error_mm"], synergy_effort=e,
               assist_shoulder_elv_Nm=float(tind[P.names.index("shoulder_elv")]),
               assist_elv_angle_Nm=float(tind[P.names.index("elv_angle")]),
               **{k: r["pred"][k] for k in ("shoulder_elv", "elv_angle", "shoulder_rot", "elbow_flexion", "pro_sup",
                                             "trunk_forward", "trunk_lateral", "trunk_axial")},
               **{k: v for k, v in r["pred"].items() if k.startswith("a_")},
               meas_shoulder_elv=task["phases"]["pick"]["measured"]["shoulder_elv"],
               meas_elbow_flexion=task["phases"]["pick"]["measured"]["elbow_flexion"])
    if fraction == 0:
        row.update(manifold_range(P, x, task["phases"]["pick"]["target"]))
    row["seconds"] = time.time() - t0
    return row


if __name__ == "__main__":
    t0 = time.time()
    st = D.cohort_trials("stroke", first_only=True)
    he = D.cohort_trials("healthy", first_only=True)
    J1, J2 = ("shoulder_elv",), ("shoulder_elv", "elv_angle")
    args = ([("stroke", t, 0.0, J1) for t in st] + [("stroke", t, f, j) for t in st for f in (0.5, 1.0) for j in (J1, J2)]
            + [("healthy", t, 0.0, J1) for t in he] + [("healthy", t, 1.0, j) for t in he for j in (J1, J2)])
    with ProcessPoolExecutor(max_workers=12, initializer=D._one_thread) as ex:
        T = pd.DataFrame(list(ex.map(one, args)))
    os.makedirs(OUT, exist_ok=True)
    T.to_csv(os.path.join(OUT, "prange2009_pick_support.csv"), index=False)
    pd.set_option("display.width", 250)
    pd.set_option("display.max_columns", 60)
    print(f"{len(T)} solves, {int(T.ok.sum())} ok, {time.time() - t0:.0f} s")
    print(T.groupby(["group", "joints", "fraction"]).mean(numeric_only=True).round(3).T.to_string())
