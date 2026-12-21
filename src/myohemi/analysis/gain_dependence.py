"""Why the stroke model's shoulder difference is not monotonic in the synergy gain (review R3 T2, P-8; no
model change, no solves).

Reads the specification curve's stroke configurations that differ from the core only in the synergy target
(Dewald & Beer's 0.77 / 0.85 / 0.94, gains 0.807 / 0.891 / 0.985; each patient's first trial, the same code)
and, per patient and gain: shoulder elevation (thoracohumeral, the measured quantity), the humerus's angle to
the world vertical (shoulder centre -> elbow centre, rebuilt on the patient's scaled model from the solved
angles), lateral lean, neck flexion and the synergy trigger (abduction effort of the voluntary command).

    python -m myohemi.analysis.gain_dependence     # -> output/paper/synergy_gain_dependence{,_subjects}.csv
"""
from __future__ import annotations

import os

import mujoco
import numpy as np
import pandas as pd

from myohemi.controller import drinking as D
from myohemi.controller.posture import Posture
from myohemi.models.seated import seated_model
from myohemi.utils.config import get_path

OUT = os.path.join(get_path("output_dir"), "paper")
KEY = {"trunk_forward_lean": "trunk_forward", "trunk_lateral_lean": "trunk_lateral",
       "trunk_axial_rotation": "trunk_axial", "flexion": "wrist_flexion", "deviation": "wrist_deviation"}


def arm_to_vertical(row) -> float:
    task = D.trial_tasks("stroke", row["trial"])
    m = seated_model(task["s_upper"], task["s_fore"], glass_mass=0.25, neck=True)
    P = Posture(m)
    x = np.array([np.radians(row.get("pred_" + KEY.get(n, n), 0.0) or 0.0) for n in P.names])
    P.set(x)
    mujoco.mj_kinematics(m, P.d)
    body = lambda n: P.d.xpos[mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_BODY, n)]
    v = body("ulna") - body("humerus")
    return float(np.degrees(np.arccos(-v[2] / np.linalg.norm(v))))


def main():
    R = pd.read_csv(os.path.join(OUT, "specification_curve_runs.csv"), dtype={"subject": str, "trial": str})
    R = R[(R.cfg_group == "stroke") & (R.cfg_axis == "elevation") & (R.cfg_weakness == "dewald")
          & (R.cfg_neck.astype(str) == "free") & (R.cfg_wrist == "held") & (R.cfg_drink == "sip")
          & (pd.to_numeric(R.cfg_target, errors="coerce").isin([0.77, 0.85, 0.94]))]   # healthy rows: "-"
    first = set(D.cohort_trials("stroke", first_only=True))
    R = R[R.trial.isin(first)].copy()
    R["arm_to_vertical"] = [arm_to_vertical(r) for _, r in R.iterrows()]
    cols = ["pred_shoulder_elv", "arm_to_vertical", "pred_trunk_lateral", "pred_neck_flexion",
            "pred_synergy_effort", "pred_wrist_up_mm", "cost"]
    S = R[["subject", "cfg_target", "cfg_gain", "ok"] + cols].sort_values(["subject", "cfg_target"])
    S.round(4).to_csv(os.path.join(OUT, "synergy_gain_dependence_subjects.csv"), index=False)
    G = S.groupby(["cfg_target", "cfg_gain"])[cols].mean().reset_index()
    for c in ("pred_shoulder_elv", "arm_to_vertical", "pred_trunk_lateral", "pred_neck_flexion", "pred_synergy_effort"):
        w = S.pivot(index="subject", columns="cfg_target", values=c)
        d = np.diff(w.to_numpy(), axis=1)
        G.loc[:, f"{c}_monotone_increasing_subjects"] = int((d > 0).all(axis=1).sum())
        G.loc[:, f"{c}_monotone_decreasing_subjects"] = int((d < 0).all(axis=1).sum())
    G["n_subjects"] = S.subject.nunique()
    G.round(4).to_csv(os.path.join(OUT, "synergy_gain_dependence.csv"), index=False)
    with pd.option_context("display.width", 200, "display.max_columns", 30):
        print(G.round(3).T)


if __name__ == "__main__":
    main()
