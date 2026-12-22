"""Branch check for the prediction interval (decision.md 18, design 2026-12-22 04:10; no model change).

(a) PI draws 0 and 4 re-solved on S11's first trial with the sip starts plus a start at the core stroke
    model's optimum; (b) the core stroke model re-solved with the sip starts plus a start at draw 0's
    high-arm optimum. A lower-cost feasible solution from the added start means a multi-start miss.

    OMP_NUM_THREADS=1 python -m myohemi.analysis.review_r3.branch_check   # -> output/paper/branch_check.csv
"""
from __future__ import annotations

import json
import os
from concurrent.futures import ProcessPoolExecutor

import pandas as pd

from myohemi.controller import drinking as D
from myohemi.utils.config import get_path

OUT = os.path.join(get_path("output_dir"), "paper")
TRIAL = "S11_12_1"
ARM = ("elv_angle", "shoulder_elv", "shoulder_rot", "elbow_flexion", "pro_sup", "neck_flexion")


def _start(row):
    s = {k: float(row["pred_" + k]) for k in ARM}
    s["trunk_lateral_lean"] = float(row["pred_trunk_lateral"])     # chest tilt as the joint's start value
    return s


def _draw_weakness(draw):
    Dr = pd.read_csv(os.path.join(OUT, "prediction_interval_draws.csv")).set_index("draw")
    r = Dr.loc[draw]
    return {k[len("ratio_"):]: float(r[k]) for k in Dr.columns if k.startswith("ratio_")}, float(r["gain"])


def _solve(item):
    label, weakness, gain, extra_start = item
    base = D.deficits("stroke")
    extra = dict(base, synergy={t: gain for t in base["synergy"]},
                 starts=list(D.SIP_START_GRID) + [extra_start])
    rows = D._job(("stroke", TRIAL, D.W_FROZEN, 0.25, D.TRUNK_FACTOR_FROZEN, weakness, D.RIM_HEIGHT_FROZEN,
                   ("drink",), D.NECK_CORE, extra, None))
    return [dict(case=label, added_start=json.dumps({k: round(v, 2) for k, v in extra_start.items()}), **r)
            for r in rows]


def main():
    T = pd.read_csv(os.path.join(get_path("output_dir"), "posture", "full_model.csv"), dtype={"subject": str})
    core = T[(T.trial == TRIAL) & (T.phase == "drink") & (T.weakness != "none")].iloc[0]
    PI = pd.read_csv(os.path.join(OUT, "prediction_interval_runs.csv"), dtype={"subject": str})
    pi = {d: PI[(PI.draw == d) & (PI.trial == TRIAL)].iloc[0] for d in (0, 4)}
    items = []
    for d in (0, 4):
        wk, g = _draw_weakness(d)
        items.append((f"draw {d} + core-optimum start", wk, g, _start(core)))
    items.append(("core + draw-0 optimum start", D.WEAKNESS_PROFILE,
                  D.DEFICITS["stroke"]["synergy"]["elbow_flexor"], _start(pi[0])))
    with ProcessPoolExecutor(max_workers=3, initializer=D._one_thread) as ex:
        rows = [r for rs in ex.map(_solve, items) for r in rs]
    O = pd.DataFrame(rows)
    ref = {"draw 0 + core-optimum start": pi[0], "draw 4 + core-optimum start": pi[4],
           "core + draw-0 optimum start": core}
    O["reported_cost"] = [float(ref[c]["cost"]) for c in O.case]
    O["reported_shoulder_elv"] = [float(ref[c]["pred_shoulder_elv"]) for c in O.case]
    O["multistart_miss"] = O.ok.astype(bool) & (O.cost < O.reported_cost - 1e-6)
    O.round(5).to_csv(os.path.join(OUT, "branch_check.csv"), index=False)
    print(O[["case", "ok", "cost", "reported_cost", "pred_shoulder_elv", "reported_shoulder_elv",
             "pred_neck_flexion", "multistart_miss"]].round(3).to_string(index=False))


if __name__ == "__main__":
    main()
