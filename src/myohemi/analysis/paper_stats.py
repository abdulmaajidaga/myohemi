"""Subject-level statistics for the paper: stroke − healthy differences, measured and modelled.

Reads a full-model table (drinking.run_full output: one row per trial and phase with pred_* and meas_*
columns) and writes, per phase and measure:
  * measured stroke − healthy difference of subject means, Mann–Whitney U (two-sided, exact where scipy
    allows), 95% bootstrap CI (subjects resampled within group, 10 000 resamples, fixed seed);
  * the same for the no-deficit model (healthy model run on the stroke trials) and the full stroke model;
  * model − measured gap of the differences with its bootstrap CI (both resampled together per subject);
  * model-only measures (MODEL_ONLY, e.g. neck flexion at the sip): model differences only, measured empty.
Added for review M11 (2026-12-18; appended columns, the ones above are unchanged): exact two-sided
permutation p of the measured difference of means (all C(n_s + n_h, n_s) relabellings), BCa 95% CIs of
diff_meas and diff_model (scipy.stats.bootstrap, 10 000 resamples within group, own generator), and the
Holm-adjusted Mann-Whitney p over the measured measures of each phase.
Configurations in the table: group healthy (healthy model, healthy trials), group stroke with weakness
"none" (no-deficit model), group stroke with weakness != "none" (full stroke model).

Subject means: trials averaged within subject first (Pick targets differ per trial; Drink predictions are the
same for all of a subject's trials, the measured values are not).

    python -m myohemi.analysis.paper_stats [--table output/posture/full_model.csv] [--out NAME]
"""
from __future__ import annotations

import argparse
import os
from functools import lru_cache
from itertools import combinations
from math import comb

import numpy as np
import pandas as pd
from scipy.stats import bootstrap, mannwhitneyu

from myohemi.utils.config import get_path

MEASURES = ("shoulder_elv", "elv_angle", "shoulder_rot", "elbow_flexion", "pro_sup", "trunk_forward",
            "trunk_lateral", "trunk_axial", "trunk_displacement_mm", "wrist_medial_mm", "wrist_forward_mm",
            "wrist_up_mm")
# Model-only measures (not measured in MHH): only model differences, no p, no gap. The neck exists only at
# the sip (drinking.predict builds it for the task-defined Drink), so neck_flexion is Drink only.
MODEL_ONLY = {"neck_flexion": ("drink",)}
N_BOOT = 10_000
SEED = 20261217
EXACT_MAX = 2_000_000      # permutation test exact up to this many splits
MC_PERM = 200_000


def subject_means(T, cols):
    return T.groupby("subject")[list(cols)].mean()


def _boot_diff(a, b, rng, n=N_BOOT):
    ia = rng.integers(0, len(a), (n, len(a)))
    ib = rng.integers(0, len(b), (n, len(b)))
    d = a[ia].mean(1) - b[ib].mean(1)
    return np.percentile(d, [2.5, 97.5])


def _boot_gap(ms, mh, ps, ph, rng, n=N_BOOT):
    """CI of (model diff − measured diff); a subject's model and measured values resampled together."""
    i_s = rng.integers(0, len(ms), (n, len(ms)))
    i_h = rng.integers(0, len(mh), (n, len(mh)))
    g = (ps[i_s].mean(1) - ph[i_h].mean(1)) - (ms[i_s].mean(1) - mh[i_h].mean(1))
    return np.percentile(g, [2.5, 97.5])


@lru_cache(maxsize=None)
def _combos(n, k):
    return np.array(list(combinations(range(n), k)), dtype=np.int16)


def permutation_p(a, b):
    """Exact two-sided permutation p of mean(a) - mean(b): every split of the pooled values into groups of
    len(a) and len(b) (480 700 for 7 and 18). Above EXACT_MAX splits (e.g. the pooled left + right cohort,
    13 and 18: 2.1e8) a Monte-Carlo estimate from MC_PERM random relabellings with a fixed seed."""
    x = np.concatenate([a, b])
    na, n = len(a), len(a) + len(b)
    if comb(n, na) > EXACT_MAX:
        rng = np.random.default_rng(SEED + 3)
        idx = np.argsort(rng.random((MC_PERM, n)), axis=1)[:, :na]
        sa = x[idx].sum(1)
        d = sa / na - (x.sum() - sa) / (n - na)
        d0 = a.mean() - b.mean()
        return float((1 + np.sum(np.abs(d) >= abs(d0) - 1e-9 * max(1.0, abs(d0)))) / (MC_PERM + 1))
    sa = x[_combos(n, na)].sum(1)
    d = sa / na - (x.sum() - sa) / (n - na)
    d0 = a.mean() - b.mean()
    return float(np.mean(np.abs(d) >= abs(d0) - 1e-9 * max(1.0, abs(d0))))


def bca_diff(a, b, rng, n=N_BOOT):
    """BCa 95% CI of mean(a) - mean(b), each group resampled within itself (NaN where degenerate)."""
    stat = lambda x, y, axis=-1: np.mean(x, axis=axis) - np.mean(y, axis=axis)
    with np.errstate(all="ignore"):
        ci = bootstrap((a, b), stat, n_resamples=n, method="BCa", vectorized=True, random_state=rng).confidence_interval
    return float(ci.low), float(ci.high)


def holm(p):
    """Holm step-down adjusted p values (NaN kept as NaN)."""
    p = np.asarray(p, float)
    out = np.full_like(p, np.nan)
    ok = ~np.isnan(p)
    q = p[ok]
    o = np.argsort(q)
    adj = np.minimum(1.0, np.maximum.accumulate((len(q) - np.arange(len(q))) * q[o]))
    r = np.empty_like(q)
    r[o] = adj
    out[ok] = r
    return out


def table(T):
    rng = np.random.default_rng(SEED)
    H = T[(T.group == "healthy")]
    S0 = T[(T.group == "stroke") & (T.weakness.fillna("none") == "none")]
    S1 = T[(T.group == "stroke") & (T.weakness.fillna("none") != "none")]
    rows = []
    for ph in sorted(T.phase.unique()):
        h, s0, s1 = (X[X.phase == ph] for X in (H, S0, S1))
        for k in MEASURES:
            pc, mc = "pred_" + k, "meas_" + k
            if mc not in T or h[mc].isna().all():
                continue
            hm, s1m, s0m = subject_means(h, (pc, mc)), subject_means(s1, (pc, mc)), subject_means(s0, (pc,))
            mh, ms = hm[mc].dropna().to_numpy(), s1m[mc].dropna().to_numpy()
            ph_, p1, p0 = hm[pc].to_numpy(), s1m[pc].to_numpy(), s0m[pc].to_numpy()
            p = mannwhitneyu(ms, mh, alternative="two-sided").pvalue
            lo, hi = _boot_diff(ms, mh, rng)
            lo1, hi1 = _boot_diff(p1, ph_, rng)
            lo0, hi0 = _boot_diff(p0, ph_, rng)
            # gap: same subjects in model and measured (drop subjects without a measured value)
            kh, ks = hm.dropna(subset=[mc]), s1m.dropna(subset=[mc])
            glo, ghi = _boot_gap(ks[mc].to_numpy(), kh[mc].to_numpy(), ks[pc].to_numpy(), kh[pc].to_numpy(), rng)
            rows.append(dict(
                phase=ph, measure=k, n_healthy=len(mh), n_stroke=len(ms),
                healthy_meas=mh.mean(), stroke_meas=ms.mean(), diff_meas=ms.mean() - mh.mean(),
                diff_meas_ci_lo=lo, diff_meas_ci_hi=hi, p_mannwhitney=p,
                healthy_model=ph_.mean(), stroke_model=p1.mean(), diff_model=p1.mean() - ph_.mean(),
                diff_model_ci_lo=lo1, diff_model_ci_hi=hi1,
                stroke_nodeficit_model=p0.mean(), diff_nodeficit=p0.mean() - ph_.mean(),
                diff_nodeficit_ci_lo=lo0, diff_nodeficit_ci_hi=hi0,
                gap_model_minus_meas=(p1.mean() - ph_.mean()) - (ms.mean() - mh.mean()),
                gap_ci_lo=glo, gap_ci_hi=ghi))
    # model-only rows after the measured ones, with their own generator, so the rows above do not change
    rng2 = np.random.default_rng(SEED + 1)
    for k, phases in MODEL_ONLY.items():
        pc = "pred_" + k
        if pc not in T:
            continue
        for ph in phases:
            h, s0, s1 = (X[X.phase == ph] for X in (H, S0, S1))
            ph_, p1, p0 = (subject_means(X, (pc,))[pc].to_numpy() for X in (h, s1, s0))
            lo1, hi1 = _boot_diff(p1, ph_, rng2)
            lo0, hi0 = _boot_diff(p0, ph_, rng2)
            rows.append(dict(phase=ph, measure=k, n_healthy=len(ph_), n_stroke=len(p1),
                             healthy_model=ph_.mean(), stroke_model=p1.mean(), diff_model=p1.mean() - ph_.mean(),
                             diff_model_ci_lo=lo1, diff_model_ci_hi=hi1,
                             stroke_nodeficit_model=p0.mean(), diff_nodeficit=p0.mean() - ph_.mean(),
                             diff_nodeficit_ci_lo=lo0, diff_nodeficit_ci_hi=hi0))
    R = pd.DataFrame(rows)
    # review M11 additions: computed after, with their own generator, so the columns above do not change
    rng3 = np.random.default_rng(SEED + 2)
    add = []
    for _, r in R.iterrows():
        h, s1 = (X[X.phase == r.phase] for X in (H, S1))
        pc, mc = "pred_" + r.measure, "meas_" + r.measure
        e = dict(p_permutation=np.nan, diff_meas_bca_lo=np.nan, diff_meas_bca_hi=np.nan)
        if r.measure in MEASURES:
            hm, s1m = subject_means(h, (pc, mc)), subject_means(s1, (pc, mc))
            mh, ms = hm[mc].dropna().to_numpy(), s1m[mc].dropna().to_numpy()
            e["p_permutation"] = permutation_p(ms, mh)
            e["diff_meas_bca_lo"], e["diff_meas_bca_hi"] = bca_diff(ms, mh, rng3)
        else:
            hm, s1m = subject_means(h, (pc,)), subject_means(s1, (pc,))
        e["diff_model_bca_lo"], e["diff_model_bca_hi"] = bca_diff(s1m[pc].to_numpy(), hm[pc].to_numpy(), rng3)
        add.append(e)
    R = pd.concat([R, pd.DataFrame(add, index=R.index)], axis=1)
    R["p_mannwhitney_holm"] = np.nan
    for ph, idx in R.groupby("phase").groups.items():
        R.loc[idx, "p_mannwhitney_holm"] = holm(R.loc[idx, "p_mannwhitney"].to_numpy())
    return R


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--table", default=os.path.join(get_path("output_dir"), "posture", "full_model.csv"))
    ap.add_argument("--out", default="paper_stats.csv")
    a = ap.parse_args(argv)
    T = pd.read_csv(a.table, dtype={"subject": str})
    R = table(T)
    out = os.path.join(get_path("output_dir"), "paper")
    os.makedirs(out, exist_ok=True)
    R.round(5).to_csv(os.path.join(out, a.out), index=False)
    with pd.option_context("display.width", 200, "display.max_columns", 30):
        print(R[["phase", "measure", "diff_meas", "diff_meas_ci_lo", "diff_meas_ci_hi", "p_mannwhitney",
                 "diff_nodeficit", "diff_model", "diff_model_ci_lo", "diff_model_ci_hi"]].round(2).to_string(index=False))


if __name__ == "__main__":
    main()
