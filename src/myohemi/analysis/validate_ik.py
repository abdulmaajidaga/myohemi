"""
Validate stage-4 IK against stage-3 model-free landmark angles, per trial.

    python -m myohemi.analysis.validate_ik      # -> output/ik4/validation.csv

Pairs compared (the two methods define angles differently, so a constant offset
is expected where noted; agreement is judged on correlation and on the RMS of
the difference after removing that trial's mean offset):
  elbow_flexion        vs elbow_flexion        same quantity
  shoulder_elv         vs humerus_elevation    MyoArm thoracohumeral vs gravity-referenced
  trunk_forward_lean   vs trunk_flexion        both relative to rest (IK re-zeroed at rest)
  trunk_lateral_lean   vs trunk_lateral        both relative to rest
  trunk_axial_rotation vs trunk_axial          both relative to rest
  pro_sup              vs forearm_pronation    different zeros (MyoArm 0 is not palm-forward)
"""
import json
import os

import numpy as np
import pandas as pd

from myohemi.utils.config import get_path

PAIRS = [("elbow_flexion", "elbow_flexion"), ("shoulder_elv", "humerus_elevation"),
         ("trunk_forward_lean", "trunk_flexion"), ("trunk_lateral_lean", "trunk_lateral"),
         ("trunk_axial_rotation", "trunk_axial"), ("pro_sup", "forearm_pronation")]
REZERO = {"trunk_forward_lean", "trunk_lateral_lean", "trunk_axial_rotation"}


def main():
    out = get_path("output_dir")
    ph = {}
    for g in ("healthy", "stroke"):
        with open(get_path(f"phase_indices_{g}")) as f:
            ph.update(json.load(f))
    R = pd.read_csv(os.path.join(out, "ik4", "ik_report.csv"))
    rows = []
    for r in R[R.status == "ok"].itertuples():
        a_path = os.path.join(out, "angles", r.group, r.trial + ".csv")
        if not os.path.exists(a_path):
            continue
        A = pd.read_csv(os.path.join(out, "ik4", r.group, r.trial + ".csv"))
        L = pd.read_csv(a_path)
        n, i0 = min(len(A), len(L)), ph[r.trial + ".csv"][0]
        for ik_c, lm_c in PAIRS:
            a, b = A[ik_c].values[:n].copy(), L[lm_c].values[:n]
            if ik_c in REZERO:
                a -= a[:i0].mean()
            d = a - b
            rows.append(dict(group=r.group, subject=r.subject, trial=r.trial, ik=ik_c, landmark=lm_c,
                             r=np.corrcoef(a, b)[0, 1], offset=d.mean(),
                             rms_diff_after_offset=np.sqrt(np.mean((d - d.mean()) ** 2)),
                             ik_range=np.ptp(a), landmark_range=np.ptp(b)))
    V = pd.DataFrame(rows)
    V.round(3).to_csv(os.path.join(out, "ik4", "validation.csv"), index=False)
    S = (V.groupby(["ik", "group", "subject"])[["r", "offset", "rms_diff_after_offset"]].median()
         .groupby(level=[0, 1]).median())
    print("median over subjects of per-subject medians:")
    print(S.round(2).to_string())
    return V


if __name__ == "__main__":
    main()
