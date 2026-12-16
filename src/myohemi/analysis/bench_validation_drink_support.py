"""Bench V3: Drink sip under shoulder gravity support -- a PREDICTION (no data to validate against).

No model parameter is changed or fitted here.

Core stroke model (Dewald weakness, synergy 0.891, co-contraction 0.250), Drink sip (rim RIM_HEIGHT_FROZEN,
neck free, trunk free), patients' first trials, GravitySupport on shoulder_elv at 0 / 0.25 / 0.5 / 0.75 / 1.0.
Synergy effort at the solution: PostureSynergy's e = w(x) . u / W from the solution's voluntary command.
Decomposition of the activation changes: activations re-solved (a) at the unassisted posture x0 WITH the
assistance of fraction f (support at fixed posture) and (b) at the assisted posture x_f WITHOUT assistance
(posture change alone); total change = x_f with assistance minus x0 without.

    OMP_NUM_THREADS=1 python -m myohemi.analysis.bench_validation_drink_support
"""
from __future__ import annotations

import os
import time
from concurrent.futures import ProcessPoolExecutor

import mujoco
import numpy as np
import pandas as pd

import myohemi.controller.drinking as D
from myohemi.bench.assist import GravitySupport
from myohemi.utils.config import get_path

FRACTIONS = (0.0, 0.25, 0.5, 0.75, 1.0)
OUT = os.path.join(get_path("output_dir"), "bench", "validation")
KEYS = ("shoulder_elv", "elv_angle", "elbow_flexion", "trunk_lateral", "trunk_forward", "neck_flexion",
        "wrist_up_mm", "wrist_forward_mm", "wrist_medial_mm")
_last = {}


class Capture(D.Posture):
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        _last["P"] = self


D.Posture = Capture


def at(P, x, law):
    """Optimal activations at fixed posture x with assistance `law` (None = none): EMG-muscle drive, cost,
    residual, synergy effort."""
    P.assist, P._assist_dofs = law, {}
    u, cost, res, _ = P.activations(x)
    nm = len(P.muscles)
    P.set(x)
    mujoco.mj_forward(P.m, P.d)
    e = float(P.synergy.weights(P.d)[P.act[:nm]] @ u[:nm] / P.synergy.W)
    return dict(cost_inner=cost + P.passive_load_cost(x), residual=res, synergy_effort=e,
                **D.muscle_activations(P.m, P, u, x))


def one(args):
    trial, fraction = args
    t0 = time.time()
    task = D.trial_tasks("stroke", trial)
    law = GravitySupport(fraction, ("shoulder_elv",))
    r = D.predict(task, "drink", D.W_FROZEN, 0.25, trunk_factor=D.TRUNK_FACTOR_FROZEN, weakness=D.WEAKNESS_PROFILE,
                  rim_height=D.RIM_HEIGHT_FROZEN, neck_deg=D.NECK_CORE, assist=law, **D.deficits("stroke"))
    P = _last["P"]
    x = r["x"]
    s = at(P, x, law)
    _, tind = P.assist_force(x)
    return dict(trial=trial, fraction=fraction, ok=r["ok"], cost=r["cost"], residual=r["residual"],
                assist_shoulder_elv_Nm=float(tind[P.names.index("shoulder_elv")]), x=list(x),
                synergy_effort=s["synergy_effort"], **{k: r["pred"][k] for k in KEYS},
                **{k: v for k, v in r["pred"].items() if k.startswith("a_")},
                overhead=bool(r["pred"]["shoulder_elv"] > 110), seconds=time.time() - t0)


def decompose(args):
    """For one trial: x0 = unassisted solution, xf = solution at fraction f."""
    trial, x0, xfs = args
    task = D.trial_tasks("stroke", trial)
    D.predict(task, "drink", D.W_FROZEN, 0.25, trunk_factor=D.TRUNK_FACTOR_FROZEN, weakness=D.WEAKNESS_PROFILE,
              rim_height=D.RIM_HEIGHT_FROZEN, neck_deg=D.NECK_CORE, starts=[D.SIP_START_GRID[0]],
              **D.deficits("stroke"))            # only to build the identical Posture (one start; result unused)
    P = _last["P"]
    rows = []
    for f, xf in xfs.items():
        law = GravitySupport(f, ("shoulder_elv",))
        for case, x, lw in (("x0_noassist", x0, None), ("x0_assist", x0, law), ("xf_noassist", xf, None),
                            ("xf_assist", xf, law)):
            rows.append(dict(trial=trial, fraction=f, case=case, **at(P, np.asarray(x), lw)))
    return rows


if __name__ == "__main__":
    t0 = time.time()
    trials = D.cohort_trials("stroke", first_only=True)
    with ProcessPoolExecutor(max_workers=12, initializer=D._one_thread) as ex:
        T = pd.DataFrame(list(ex.map(one, [(t, f) for t in trials for f in FRACTIONS])))
    t1 = time.time()
    os.makedirs(OUT, exist_ok=True)
    T.drop(columns="x").to_csv(os.path.join(OUT, "drink_support_prediction.csv"), index=False)
    jobs = []
    for t in trials:
        x0 = T[(T.trial == t) & (T.fraction == 0)].x.iloc[0]
        jobs.append((t, x0, {f: T[(T.trial == t) & (T.fraction == f)].x.iloc[0] for f in FRACTIONS if f > 0}))
    with ProcessPoolExecutor(max_workers=7, initializer=D._one_thread) as ex:
        Dc = pd.DataFrame([r for rs in ex.map(decompose, jobs) for r in rs])
    Dc.to_csv(os.path.join(OUT, "drink_support_decomposition.csv"), index=False)
    pd.set_option("display.width", 250)
    pd.set_option("display.max_columns", 60)
    print(f"{len(T)} solves, {int(T.ok.sum())} ok, solves {t1 - t0:.0f} s, total {time.time() - t0:.0f} s")
    print(T.drop(columns="x").round(3).to_string())
    print(T.drop(columns=["x", "trial"]).groupby("fraction").mean(numeric_only=True).round(3).T.to_string())
    print(Dc.drop(columns="trial").groupby(["fraction", "case"]).mean(numeric_only=True).round(4).to_string())
