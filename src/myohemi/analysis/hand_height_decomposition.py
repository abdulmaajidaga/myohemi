"""Decomposition of the stroke model's predicted hand-height difference (review R3 M3, decision.md 18; no
model change, no solves).

For each stroke cohort trial, the no-deficit model's sip (healthy couplings on the patient's body) and the
stroke model's sip are rebuilt from output/posture/full_model.csv on the patient's scaled seated model (arm
angles and neck as reported; trunk joints fitted to the reported chest angles,
check_sip_hand_height.Seated.from_pred). The change in wrist height (styloid midpoint - shoulder centre, as
pred_wrist_up_mm) is split exactly into Shapley terms over five coordinate groups: trunk, head (neck),
shoulder (plane, elevation, rotation), elbow, forearm. Subject means. The paper's stroke - healthy model
difference is this deficit effect plus the no-deficit difference (body size and task).

Also: the measured and modelled relation between Drink shoulder elevation and wrist height (subject means).

    python -m myohemi.analysis.hand_height_decomposition   # -> output/paper/hand_height_decomposition*.csv
"""
from __future__ import annotations

import itertools
import math
import os

import numpy as np
import pandas as pd
from scipy.stats import linregress, pearsonr

from myohemi.analysis.check_sip_hand_height import Seated
from myohemi.utils.config import get_path

GROUPS = {"trunk": ("trunk_forward_lean", "trunk_lateral_lean", "trunk_axial_rotation"), "head": ("neck_flexion",),
          "shoulder": ("elv_angle", "shoulder_elv", "shoulder_rot"), "elbow": ("elbow_flexion",),
          "forearm": ("pro_sup",)}


def shapley(f, q0, q1):
    names = list(GROUPS)
    n = len(names)
    val = {}

    def v(sub):
        key = frozenset(sub)
        if key not in val:
            q = dict(q0)
            for g in sub:
                q.update({c: q1[c] for c in GROUPS[g]})
            val[key] = f(q)
        return val[key]
    phi = {}
    for g in names:
        others = [h for h in names if h != g]
        phi[g] = sum(math.factorial(k) * math.factorial(n - k - 1) / math.factorial(n) * (v(set(s) | {g}) - v(s))
                     for k in range(n) for s in itertools.combinations(others, k))
    return phi, v(()), v(set(names))


def main():
    out_dir = get_path("output_dir")
    T = pd.read_csv(os.path.join(out_dir, "posture", "full_model.csv"), dtype={"subject": str})
    T = T[T.phase == "drink"]
    rep = pd.read_csv(os.path.join(out_dir, "ik4", "ik_report.csv")).set_index("trial")
    rows = []
    S = T[T.group == "stroke"]
    for trial, x in S.groupby("trial"):
        nd = x[x.weakness == "none"].iloc[0]
        st = x[x.weakness != "none"].iloc[0]
        sm = Seated(float(rep.loc[trial, "s_upper"]), float(rep.loc[trial, "s_fore"]))
        q0, q1 = sm.from_pred(nd), sm.from_pred(st)

        def up(q):
            s = sm.set(q)
            return 1000 * (s["W"] - s["S"])[2]
        phi, f0, f1 = shapley(up, q0, q1)
        rows.append(dict(trial=trial, subject=st.subject, up_nodeficit_rebuilt=f0, up_stroke_rebuilt=f1,
                         up_nodeficit_csv=nd.pred_wrist_up_mm, up_stroke_csv=st.pred_wrist_up_mm,
                         deficit_effect_mm=f1 - f0, **{f"term_{g}_mm": v for g, v in phi.items()},
                         d_neck_deg=st.pred_neck_flexion - nd.pred_neck_flexion,
                         d_shoulder_elv_deg=st.pred_shoulder_elv - nd.pred_shoulder_elv,
                         d_elbow_deg=st.pred_elbow_flexion - nd.pred_elbow_flexion,
                         d_trunk_lateral_deg=st.pred_trunk_lateral - nd.pred_trunk_lateral))
    O = pd.DataFrame(rows)
    O["rebuild_error_mm"] = np.maximum(np.abs(O.up_nodeficit_rebuilt - O.up_nodeficit_csv),
                                       np.abs(O.up_stroke_rebuilt - O.up_stroke_csv))
    os.makedirs(os.path.join(out_dir, "paper"), exist_ok=True)
    O.round(4).to_csv(os.path.join(out_dir, "paper", "hand_height_decomposition.csv"), index=False)
    sub = O.groupby("subject").mean(numeric_only=True)
    H = T[T.group == "healthy"].groupby("subject").mean(numeric_only=True)
    Sst = S[S.weakness != "none"].groupby("subject").mean(numeric_only=True)
    Snd = S[S.weakness == "none"].groupby("subject").mean(numeric_only=True)
    summ = [dict(item="stroke model - healthy model (paper)", mm=Sst.pred_wrist_up_mm.mean() - H.pred_wrist_up_mm.mean()),
            dict(item="no-deficit model on patients - healthy model (body, task)",
                 mm=Snd.pred_wrist_up_mm.mean() - H.pred_wrist_up_mm.mean()),
            dict(item="deficit effect (stroke - no-deficit model on the patients)", mm=sub.deficit_effect_mm.mean())]
    summ += [dict(item=f"  of which {g}", mm=sub[f"term_{g}_mm"].mean()) for g in GROUPS]
    summ.append(dict(item="largest rebuild error (mm, any trial)", mm=O.rebuild_error_mm.max()))
    # shoulder-hand relation, subject means
    for name, src, cols in (("measured", "meas", None), ("model", "pred", None)):
        both = pd.concat([H.assign(g="healthy"), Sst.assign(g="stroke")])
        a, b = both[f"{src}_shoulder_elv"], both[f"{src}_wrist_up_mm"]
        lr = linregress(a, b)
        summ.append(dict(item=f"{name}: r(shoulder elevation, wrist height), 25 subjects", mm=pearsonr(a, b)[0],
                         slope_mm_per_deg=lr.slope))
        for g, X in both.groupby("g"):
            lr = linregress(X[f"{src}_shoulder_elv"], X[f"{src}_wrist_up_mm"])
            summ.append(dict(item=f"{name}: r within {g}", mm=lr.rvalue, slope_mm_per_deg=lr.slope))
    U = pd.DataFrame(summ)
    U.round(4).to_csv(os.path.join(out_dir, "paper", "hand_height_decomposition_summary.csv"), index=False)
    with pd.option_context("display.width", 200, "display.max_colwidth", 80):
        print(U.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
