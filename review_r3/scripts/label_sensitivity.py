"""Independent check of results.tex 'moving Drink to the frame of peak wrist height changed shoulder
elevation by a median of 0.0 deg in every group (at most 1.7 deg in the left arms)'.
No committed script or output table produces this number; this re-derives it.

Drink measured value = mean over +-HALF frames of the IK shoulder_elv at the Drink label (as
drinking.trial_tasks). Alternative = the same mean centred on the frame of maximal lab-Z of the
WRA/WRB midpoint between the Pick and Place labels. Reads data/ (read-only) and output/ik4*/.
"""
import json, os, sys
import numpy as np, pandas as pd
from myohemi.kinematics import ik
from myohemi.controller import drinking as dr
from myohemi.data import audit
from myohemi.utils.config import get_path
from myohemi.analysis.left_replication import left_markers, cohort as left_cohort
from myohemi.kinematics.ik_left import LEFT_LABELS

H = dr.HALF
rows = []
def one(group, arm, trial, A, M, lab):
    P, D, Pl = lab
    z = 0.5 * (M["WRA"][:, 2] + M["WRB"][:, 2])
    seg = z[P:Pl + 1]
    pk = P + int(np.nanargmax(seg))
    m = lambda f: A.shoulder_elv.iloc[max(f - H, 0): f + H + 1].mean()
    rows.append(dict(arm=arm, group=group, trial=trial, drink=D, peak=pk, offset=pk - D,
                     elv_label=m(D), elv_peak=m(pk), diff=m(pk) - m(D)))

rep = pd.read_csv(os.path.join(get_path("output_dir"), "ik4", "ik_report.csv"))
labels = ik._phase()
for _, r in rep.iterrows():
    if audit.subject_of(r.trial) in audit.COHORT_EXCLUDED or r.status != "ok":
        continue
    A = pd.read_csv(os.path.join(get_path("output_dir"), "ik4", r.group, r.trial + ".csv"))
    M = ik.load_subject([os.path.join(get_path(f"data_{r.group}"), r.trial + ".csv")])[r.trial]
    one(r.group, "right", r.trial, A, M, labels[r.trial + ".csv"])

use, _ = left_cohort()
with open(LEFT_LABELS) as f:
    llab = json.load(f)
for _, r in use.iterrows():
    A = pd.read_csv(os.path.join(get_path("output_dir"), "ik4_left", r.group, r.trial + ".csv"))
    one(r.group, "left", r.trial, A, left_markers(r.trial), llab[r.trial + ".csv"])

T = pd.DataFrame(rows)
out = sys.argv[1] if len(sys.argv) > 1 else "label_sensitivity.csv"
T.round(4).to_csv(out, index=False)
for (a, g), x in T.groupby(["arm", "group"]):
    print(f"{a:5s} {g:7s} n={len(x):2d} median diff {x['diff'].median():+.2f}  max |diff| "
          f"{x['diff'].abs().max():.2f} ({x.loc[x['diff'].abs().idxmax(), 'trial']})  "
          f"median offset {x.offset.median():+.1f} frames")
