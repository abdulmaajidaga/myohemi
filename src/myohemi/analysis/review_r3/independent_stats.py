"""Independent re-implementation (review R3) of the stroke − healthy statistics in paper_stats.py.

Does not import myohemi. Reads output/posture/full_model.csv and recomputes, per phase and measure:
subject means, measured difference, Mann–Whitney p (scipy), exact permutation p (scipy.stats.permutation_test,
n_resamples=inf, i.e. an implementation independent of paper_stats.permutation_p), Holm (own code, checked
against statsmodels if present), percentile bootstrap CIs with a DIFFERENT seed (agreement within Monte-Carlo
error is expected, not identity), BCa via scipy with a different seed, and the gap.
Then compares with output/paper/paper_stats.csv.

    python -m myohemi.analysis.review_r3.independent_stats
"""
import sys
import numpy as np
import pandas as pd
from scipy import stats

import os
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), *[os.pardir] * 4))   # repository root
T = pd.read_csv(f"{ROOT}/output/posture/full_model.csv", dtype={"subject": str})
P = pd.read_csv(f"{ROOT}/output/paper/paper_stats.csv")
MEAS = ["shoulder_elv", "elv_angle", "shoulder_rot", "elbow_flexion", "pro_sup", "trunk_forward",
        "trunk_lateral", "trunk_axial", "trunk_displacement_mm", "wrist_medial_mm", "wrist_forward_mm",
        "wrist_up_mm"]
rng = np.random.default_rng(987654321)          # deliberately not the author's seed


def boot(a, b, n=10_000):
    d = np.array([rng.choice(a, len(a)).mean() - rng.choice(b, len(b)).mean() for _ in range(n)])
    return np.percentile(d, [2.5, 97.5])


def perm_abs(a, b):
    """Exact two-sided permutation p as paper_stats defines it: share of all C(25, 7) splits with
    |d| >= |d0| (added 2026-12-22; scipy's two-sided p below doubles the smaller one-sided p instead,
    which differs when the null distribution is skewed, by up to 0.06 here)."""
    import itertools
    z = np.r_[a, b]
    idx = np.array(list(itertools.combinations(range(len(z)), len(a))))
    ss = z[idx].sum(1)
    d = ss / len(a) - (z.sum() - ss) / len(b)
    d0 = a.mean() - b.mean()
    return float(np.mean(np.abs(d) >= abs(d0) - 1e-12 * max(1.0, abs(d0))))


def holm(p):
    p = np.asarray(p, float)
    o = np.argsort(p)
    m = len(p)
    adj = np.empty(m)
    run = 0.0
    for k, i in enumerate(o):
        run = max(run, (m - k) * p[i])
        adj[i] = min(1.0, run)
    return adj


rows = []
for ph in ("drink", "pick"):
    H = T[(T.group == "healthy") & (T.phase == ph)]
    S1 = T[(T.group == "stroke") & (T.weakness != "none") & (T.phase == ph)]
    S0 = T[(T.group == "stroke") & (T.weakness == "none") & (T.phase == ph)]
    assert H.subject.nunique() == 18 and S1.subject.nunique() == 7 and S0.subject.nunique() == 7
    for k in MEAS:
        mh = H.groupby("subject")["meas_" + k].mean().to_numpy()
        ms = S1.groupby("subject")["meas_" + k].mean().to_numpy()
        # measured values must be identical in the full and no-deficit stroke rows
        ms0 = S0.groupby("subject")["meas_" + k].mean().to_numpy()
        assert np.allclose(ms, ms0, equal_nan=True)
        ph_ = H.groupby("subject")["pred_" + k].mean().to_numpy()
        p1 = S1.groupby("subject")["pred_" + k].mean().to_numpy()
        p0 = S0.groupby("subject")["pred_" + k].mean().to_numpy()
        mw = stats.mannwhitneyu(ms, mh, alternative="two-sided")
        pt = stats.permutation_test((ms, mh), lambda x, y, axis: np.mean(x, axis=axis) - np.mean(y, axis=axis),
                                    permutation_type="independent", n_resamples=np.inf, vectorized=True,
                                    alternative="two-sided")
        lo, hi = boot(ms, mh)
        g = []
        for _ in range(10_000):
            i = rng.integers(0, 7, 7)
            j = rng.integers(0, 18, 18)
            g.append((p1[i].mean() - ph_[j].mean()) - (ms[i].mean() - mh[j].mean()))
        glo, ghi = np.percentile(g, [2.5, 97.5])
        bca = stats.bootstrap((ms, mh), lambda x, y, axis=-1: np.mean(x, axis=axis) - np.mean(y, axis=axis),
                              n_resamples=10_000, method="BCa", vectorized=True,
                              random_state=np.random.default_rng(1)).confidence_interval
        rows.append(dict(phase=ph, measure=k, healthy=mh.mean(), diff_meas=ms.mean() - mh.mean(), lo=lo, hi=hi,
                         p_mw=mw.pvalue, p_perm=perm_abs(ms, mh), p_perm_scipy_doubled=pt.pvalue, diff_model=p1.mean() - ph_.mean(),
                         diff_nodef=p0.mean() - ph_.mean(), gap=(p1.mean() - ph_.mean()) - (ms.mean() - mh.mean()),
                         glo=glo, ghi=ghi, bca_lo=bca.low, bca_hi=bca.high))
R = pd.DataFrame(rows)
R["p_holm"] = np.nan
for ph in ("drink", "pick"):
    i = R.phase == ph
    R.loc[i, "p_holm"] = holm(R.loc[i, "p_mw"].to_numpy())
try:
    from statsmodels.stats.multitest import multipletests
    for ph in ("drink", "pick"):
        i = R.phase == ph
        assert np.allclose(multipletests(R.loc[i, "p_mw"], method="holm")[1], R.loc[i, "p_holm"])
    print("Holm: own implementation == statsmodels")
except ImportError:
    print("statsmodels not installed; Holm checked by own code only")

M = R.merge(P, on=["phase", "measure"], suffixes=("", "_author"))
checks = {
    "diff_meas": ("diff_meas", 1e-6), "diff_model": ("diff_model", 1e-6), "diff_nodef": ("diff_nodeficit", 1e-5),
    "gap": ("gap_model_minus_meas", 1e-5), "p_mw": ("p_mannwhitney", 1e-5), "p_perm": ("p_permutation", 1e-5),
    "p_holm": ("p_mannwhitney_holm", 1e-5), "healthy": ("healthy_meas", 1e-5),
}
bad = 0
for mine, (theirs, tol) in checks.items():
    d = (M[mine] - M[theirs]).abs()
    print(f"{mine:12s} vs {theirs:22s} max |diff| = {d.max():.2e}")
    bad += int((d > tol).sum())
# Monte-Carlo-limited: bootstrap CIs with a different seed
for mine, theirs in (("lo", "diff_meas_ci_lo"), ("hi", "diff_meas_ci_hi"), ("glo", "gap_ci_lo"),
                     ("ghi", "gap_ci_hi"), ("bca_lo", "diff_meas_bca_lo"), ("bca_hi", "diff_meas_bca_hi")):
    d = (M[mine] - M[theirs]).abs()
    rel = d / (M["hi"] - M["lo"])
    print(f"{mine:7s} vs {theirs:18s} max |diff| = {d.max():.3f} (max {100 * rel.max():.1f}% of CI width)")
print("exact-match failures:", bad)
if "--out" in sys.argv:                          # the review wrote to its own scratchpad
    R.to_csv(sys.argv[sys.argv.index("--out") + 1], index=False)
sys.exit(1 if bad else 0)
