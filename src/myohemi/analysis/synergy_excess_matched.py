"""Sensitivity: synergy gain matched to Dewald & Beer's stroke - control EXCESS (review round 2, M7; no model change).

The core gain 0.891 reproduces the paretic secondary elbow flexion (0.85) of Dewald & Beer 2001 Fig. 4.
Their controls score 0.44 on the same test, but the healthy model has no synergy and scores 0.00
(decision.md 14), so the model's stroke - healthy coupling (0.85) is about twice the measured excess
(0.85 - 0.44 = 0.41). This run sets the stroke gain so that the stroke model's secondary elbow flexion is
0.41 (same calibration procedure as `synergy_gain_uncertainty.gain_for`), runs the stroke model on every
stroke cohort trial at Drink, and reports stroke - healthy model differences of subject means next to the
core model's and the measured ones. Defaults are unchanged.

    OMP_NUM_THREADS=1 python -m myohemi.analysis.synergy_excess_matched [--jobs 5]
    OMP_NUM_THREADS=1 python -m myohemi.analysis.synergy_excess_matched --left   # the left-arm patients (D 17)
"""
from __future__ import annotations

import argparse
import os

import pandas as pd

from myohemi.analysis.synergy_gain_uncertainty import MEASURES, differences, gain_for, run_gains
from myohemi.controller import calibrate as C
from myohemi.controller import drinking as D
from myohemi.utils.config import get_path

DEWALD_CONTROL = 0.44   # Dewald & Beer 2001 Fig. 4, controls (decision.md 14, row "Synergy test")


def run_left(k, jobs):
    """The stroke model at synergy gain k on the accepted left-arm cohort trials, Drink only."""
    import json
    from concurrent.futures import ProcessPoolExecutor

    from myohemi.analysis import left_replication as LR
    with open(LR.LEFT_LABELS) as f:
        source = dict(ik_dir=LR.IK_DIR, labels=json.load(f), markers=LR.left_markers)
    use, _ = LR.cohort()
    base = D.deficits("stroke")
    extra = dict(base, synergy={t: k for t in base["synergy"]})
    args = [("stroke", t, D.W_FROZEN, 0.25, D.TRUNK_FACTOR_FROZEN, D.WEAKNESS_PROFILE, D.RIM_HEIGHT_FROZEN,
             ("drink",), D.NECK_CORE, extra, source) for t in use[use.group == "stroke"].trial]
    with ProcessPoolExecutor(max_workers=jobs, initializer=D._one_thread) as ex:
        return pd.DataFrame([r for rs in ex.map(D._job, args) for r in rs])


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--table", default=os.path.join(get_path("output_dir"), "posture", "full_model.csv"))
    ap.add_argument("--jobs", type=int, default=5)
    ap.add_argument("--left", action="store_true", help="left-arm replication patients instead of the right-arm cohort")
    a = ap.parse_args(argv)
    target = C.DEWALD_SECONDARY["stroke"] - DEWALD_CONTROL
    k, reached = gain_for(target)
    print(f"excess target {target:.3f}: gain {k:.4f} (fraction reached {reached:.4f}); core gain "
          f"{D.DEFICITS['stroke']['synergy']['elbow_flexor']}")
    T = pd.read_csv(a.table, dtype={"subject": str})
    T = T[T.phase == "drink"]
    H = T[T.group == "healthy"]
    if a.left:
        L = pd.read_csv(os.path.join(get_path("output_dir"), "posture", "left_replication.csv"), dtype={"subject": str})
        T = L[L.phase == "drink"]
    S_core = T[(T.group == "stroke") & (T.weakness.fillna("none") != "none")]
    R = run_left(k, a.jobs) if a.left else run_gains([k], a.jobs)
    R["subject"] = R.subject.astype(str)
    out = os.path.join(get_path("output_dir"), "paper")
    tag = "_left" if a.left else ""
    R.round(5).to_csv(os.path.join(out, f"synergy_excess_matched_runs{tag}.csv"), index=False)
    meas = {"config": "measured", **{f"diff_{m}": S_core.groupby("subject")["meas_" + m].mean().mean()
                                     - H.groupby("subject")["meas_" + m].mean().mean()
                                     for m in MEASURES if "meas_" + m in S_core}}
    O = pd.DataFrame([dict(gain=D.DEFICITS["stroke"]["synergy"]["elbow_flexor"], **differences(H, S_core, "core")),
                      dict(gain=k, **differences(H, R, "excess_matched")), meas])
    O.round(5).to_csv(os.path.join(out, f"synergy_excess_matched{tag}.csv"), index=False)
    with pd.option_context("display.width", 220, "display.max_columns", 30):
        print(O.round(2).to_string(index=False))


if __name__ == "__main__":
    main()
