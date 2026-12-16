"""
Demo of the test bench: the core stroke model (drinking.run_full's stroke configuration) at the
Drink sip of the first stroke trial, with GravitySupport on shoulder_elv at several fractions.

    python -m myohemi.bench.demo            # -> output/bench/demo_gravity_support.csv
"""
from __future__ import annotations

import os
from concurrent.futures import ProcessPoolExecutor

import pandas as pd

from myohemi.bench.assist import GravitySupport
from myohemi.controller import drinking as D
from myohemi.controller.posture import Posture
from myohemi.utils.config import get_path

FRACTIONS = (0.0, 0.5, 1.0)


def _one(args):
    trial, fraction = args
    task = D.trial_tasks("stroke", trial)
    law = GravitySupport(fraction, ("shoulder_elv",))
    r = D.predict(task, "drink", D.W_FROZEN, 0.25, trunk_factor=D.TRUNK_FACTOR_FROZEN, weakness=D.WEAKNESS_PROFILE,
                  rim_height=D.RIM_HEIGHT_FROZEN, neck_deg=D.NECK_CORE, assist=law, **D.deficits("stroke"))
    # assistance torque at the solution (the sip posture: wrist held at neutral, neck free)
    tau, _ = Posture(r["model"], free_wrist=True, assist=law).assist_force(r["x"])
    P = Posture(r["model"], free_wrist=True)
    p = r["pred"]
    return dict(trial=trial, fraction=fraction, ok=r["ok"], cost=r["cost"], residual=r["residual"],
                assist_shoulder_elv_Nm=float(tau[P.dadr[P.names.index("shoulder_elv")]]),
                **{k: p[k] for k in ("shoulder_elv", "elbow_flexion", "elv_angle", "trunk_lateral", "trunk_forward",
                                     "neck_flexion", "wrist_up_mm", "a_deltoid_clavicular")})


def run(fractions=FRACTIONS, jobs=2):
    trial = D.cohort_trials("stroke", first_only=True)[0]
    with ProcessPoolExecutor(max_workers=jobs, initializer=D._one_thread) as ex:
        rows = list(ex.map(_one, [(trial, f) for f in fractions]))
    T = pd.DataFrame(rows)
    out = os.path.join(get_path("output_dir"), "bench")
    os.makedirs(out, exist_ok=True)
    T.round(5).to_csv(os.path.join(out, "demo_gravity_support.csv"), index=False)
    return T


if __name__ == "__main__":
    with pd.option_context("display.width", 200, "display.max_columns", 20):
        print(run())
