"""Statistics of the model - measured gap of the primary measure (review R3 Tier 2 (6); decision.md 18).

The gap is (stroke model - healthy model) - (stroke measured - healthy measured) of subject means, at Drink.
Equivalently the difference between the groups' mean residuals r = model - measured. Reported for Drink
shoulder elevation (the primary measure) and, for comparison, wrist height:
  * the percentile bootstrap CI of paper_stats (copied from paper_stats.csv, not recomputed);
  * the Welch t interval and p of mean(r_stroke) - mean(r_healthy);
  * the exact two-sided permutation p of the same difference (all C(25, 7) relabellings);
  * the measured difference's Holm-adjusted Mann-Whitney p (copied from paper_stats.csv).

    python -m myohemi.analysis.primary_gap_stats
"""
from __future__ import annotations

import os

import numpy as np
import pandas as pd
from scipy.stats import ttest_ind

from myohemi.analysis.paper_stats import permutation_p, subject_means
from myohemi.utils.config import get_path

MEASURES = ("shoulder_elv", "wrist_up_mm")


def main():
    T = pd.read_csv(os.path.join(get_path("output_dir"), "posture", "full_model.csv"), dtype={"subject": str})
    T = T[T.phase == "drink"]
    P = pd.read_csv(os.path.join(get_path("output_dir"), "paper", "paper_stats.csv"))
    P = P[P.phase == "drink"].set_index("measure")
    H = T[T.group == "healthy"]
    S = T[(T.group == "stroke") & (T.weakness != "none")]
    rows = []
    for k in MEASURES:
        pc, mc = "pred_" + k, "meas_" + k
        hm, sm = subject_means(H, (pc, mc)).dropna(), subject_means(S, (pc, mc)).dropna()
        rh, rs = (hm[pc] - hm[mc]).to_numpy(), (sm[pc] - sm[mc]).to_numpy()
        t = ttest_ind(rs, rh, equal_var=False)
        ci = t.confidence_interval(0.95)
        rows.append(dict(measure=k, n_stroke=len(rs), n_healthy=len(rh), gap=rs.mean() - rh.mean(),
                         gap_percentile_ci_lo=P.loc[k, "gap_ci_lo"], gap_percentile_ci_hi=P.loc[k, "gap_ci_hi"],
                         welch_ci_lo=float(ci.low), welch_ci_hi=float(ci.high), welch_df=float(t.df),
                         welch_p=float(t.pvalue), permutation_p=permutation_p(rs, rh),
                         residual_sd_stroke=rs.std(ddof=1), residual_sd_healthy=rh.std(ddof=1),
                         diff_meas_p_mannwhitney_holm=P.loc[k, "p_mannwhitney_holm"]))
    O = pd.DataFrame(rows)
    out = os.path.join(get_path("output_dir"), "paper", "primary_gap_stats.csv")
    O.round(5).to_csv(out, index=False)
    with pd.option_context("display.width", 250, "display.max_columns", 30):
        print(O.round(3).to_string(index=False))
    return O


if __name__ == "__main__":
    main()
