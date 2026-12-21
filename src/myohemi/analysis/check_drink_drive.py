"""Largest received drive (Mc u, any muscle) at the core Drink optima (review R3 P-10, decision.md 18; no model
change). Each core Drink posture of full_model.csv is rebuilt (trunk joints fitted to the reported chest
angles, check_sip_hand_height.Seated.from_pred) and used as the single start of the core solve, which
returns the optimum's command u; reported: the posture change from the table and the largest received drive.

    OMP_NUM_THREADS=1 python -m myohemi.analysis.check_drink_drive [--jobs 2]   # -> output/diagnostics/drink_max_drive.csv
"""
from __future__ import annotations

import argparse
import os
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

from myohemi.analysis.check_sip_hand_height import Seated
from myohemi.controller import drinking as D
from myohemi.utils.config import get_path


def _job(row):
    row = pd.Series(row)
    g = row["group"]
    task = D.trial_tasks(g, row["trial"])
    q = Seated(task["s_upper"], task["s_fore"]).from_pred(row)
    wk = D.WEAKNESS_PROFILE if g == "stroke" else None
    r = D.predict(task, "drink", D.W_FROZEN, 0.25, trunk_factor=D.TRUNK_FACTOR_FROZEN, weakness=wk,
                  rim_height=D.RIM_HEIGHT_FROZEN, neck_deg=D.NECK_CORE, starts=[q], **D.deficits(g))
    P = r["posture"]
    nm = len(P.muscles)
    drive = P.drive(r["u"], r["x"])[:nm]
    return dict(group=g, trial=row["trial"], ok=r["ok"], max_drive=float(drive.max()),
                n_drive_gt_075=int(np.sum(drive > 0.75)),
                d_shoulder_elv=r["pred"]["shoulder_elv"] - row["pred_shoulder_elv"],
                d_wrist_up_mm=r["pred"]["wrist_up_mm"] - row["pred_wrist_up_mm"])


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--jobs", type=int, default=2)
    a = ap.parse_args(argv)
    T = pd.read_csv(os.path.join(get_path("output_dir"), "posture", "full_model.csv"), dtype={"subject": str})
    T = T[(T.phase == "drink") & ((T.group == "healthy") | (T.weakness != "none"))]
    with ProcessPoolExecutor(a.jobs, initializer=D._one_thread) as ex:
        O = pd.DataFrame(list(ex.map(_job, T.to_dict("records"))))
    O.round(5).to_csv(os.path.join(get_path("output_dir"), "diagnostics", "drink_max_drive.csv"), index=False)
    print(O.groupby("group")[["max_drive", "d_shoulder_elv", "d_wrist_up_mm"]].agg(["max", "min"]).round(4))


if __name__ == "__main__":
    main()
