"""Sensitivity of the measured Drink shoulder elevation to the hand-set Drink label (review R3 L11/P-7;
no model change).

The Drink frame of every trial was set by hand (data/phase_indices). Alternative: the frame of maximal wrist
height (lab Z of the WRA/WRB midpoint) between the Pick and Place labels. The measured value is, as in
drinking.trial_tasks, the mean IK shoulder elevation over +-HALF frames around the frame. Reported per trial
(label vs peak) and the stroke - healthy difference of subject means at the label and at the peak: right arms
(7 patients vs 18 healthy) and left arms (6 patients vs the same 18 right-arm healthy subjects, as the
replication, decision.md 17). This is the definition of the round-2 audit (notes/review_paper_v2_round2.md,
M5: largest difference 1.5 deg, healthy 02_12_3); the script is the review R3 one
(review_r3/scripts/label_sensitivity.py) with the group differences added. Reads data/ read-only.

    python -m myohemi.analysis.label_sensitivity   # -> output/paper/label_sensitivity{,_summary}.csv
"""
from __future__ import annotations

import json
import os

import numpy as np
import pandas as pd

from myohemi.analysis.left_replication import cohort as left_cohort
from myohemi.analysis.left_replication import left_markers
from myohemi.controller import drinking as dr
from myohemi.data import audit
from myohemi.kinematics import ik
from myohemi.kinematics.ik_left import LEFT_LABELS
from myohemi.utils.config import get_path

H = dr.HALF


def one(group, arm, trial, A, M, lab):
    P, Dk, Pl = lab
    z = 0.5 * (M["WRA"][:, 2] + M["WRB"][:, 2])
    pk = P + int(np.nanargmax(z[P:Pl + 1]))
    m = lambda f: A.shoulder_elv.iloc[max(f - H, 0): f + H + 1].mean()
    return dict(arm=arm, group=group, trial=trial, subject=audit.subject_of(trial), drink=Dk, peak=pk,
                offset=pk - Dk, elv_label=m(Dk), elv_peak=m(pk), diff=m(pk) - m(Dk))


def main():
    out_dir = get_path("output_dir")
    rows = []
    rep = pd.read_csv(os.path.join(out_dir, "ik4", "ik_report.csv"))
    labels = ik._phase()
    for _, r in rep.iterrows():
        if audit.subject_of(r.trial) in audit.COHORT_EXCLUDED or r.status != "ok":
            continue
        A = pd.read_csv(os.path.join(out_dir, "ik4", r.group, r.trial + ".csv"))
        M = ik.load_subject([os.path.join(get_path(f"data_{r.group}"), r.trial + ".csv")])[r.trial]
        rows.append(one(r.group, "right", r.trial, A, M, labels[r.trial + ".csv"]))
    use, _ = left_cohort()
    with open(LEFT_LABELS) as f:
        llab = json.load(f)
    for _, r in use.iterrows():
        A = pd.read_csv(os.path.join(out_dir, "ik4_left", r.group, r.trial + ".csv"))
        rows.append(one(r.group, "left", r.trial, A, left_markers(r.trial), llab[r.trial + ".csv"]))
    T = pd.DataFrame(rows)
    os.makedirs(os.path.join(out_dir, "paper"), exist_ok=True)
    T.round(4).to_csv(os.path.join(out_dir, "paper", "label_sensitivity.csv"), index=False)
    summ = []
    for (a, g), x in T.groupby(["arm", "group"]):
        i = x["diff"].abs().idxmax()
        summ.append(dict(row=f"{a} {g}", n_trials=len(x), median_diff=x["diff"].median(),
                         max_abs_diff=x["diff"].abs().max(), max_trial=x.loc[i, "trial"],
                         max_trial_offset_frames=int(x.loc[i, "offset"]), median_offset_frames=x.offset.median()))
    sm = lambda x, c: x.groupby("subject")[c].mean()
    hr = T[(T.arm == "right") & (T.group == "healthy")]
    for arm in ("right", "left"):
        s = T[(T.arm == arm) & (T.group == "stroke")]
        summ.append(dict(row=f"stroke {arm} - healthy right, difference of subject means",
                         n_trials=len(s), at_label=sm(s, "elv_label").mean() - sm(hr, "elv_label").mean(),
                         at_peak=sm(s, "elv_peak").mean() - sm(hr, "elv_peak").mean()))
    S = pd.DataFrame(summ)
    S.round(4).to_csv(os.path.join(out_dir, "paper", "label_sensitivity_summary.csv"), index=False)
    with pd.option_context("display.width", 200, "display.max_columns", 20):
        print(S.round(2).to_string(index=False))


if __name__ == "__main__":
    main()
