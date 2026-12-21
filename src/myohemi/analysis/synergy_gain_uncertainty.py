"""Synergy-gain uncertainty propagated to the stroke model's Drink posture (review M11c; no model change).

The core synergy gain 0.891 reproduces Dewald & Beer 2001 Fig. 4's paretic secondary elbow flexion 0.85
(95% CI 0.77-0.94, decision.md 15). The gains matching the CI ends come from the same procedure
(calibrate.secondary_elbow_flexion on the seated model with Dewald weakness and the core elbow
co-contraction, the same gain on the three targets, root by brentq); the check is that 0.85 gives
the core gain back. The test saturates at 0.954 (gain 1.000), above the interval. Result 2026-12-19:
gains 0.807 / 0.891 / 0.985. The stroke model (drinking.DEFICITS["stroke"] with only the synergy gain replaced)
is then run on every stroke cohort trial at Drink; the healthy model and the core stroke model
(gain 0.891) are taken from the full-model table (drinking.run_full output) unchanged. Reported:
stroke model - healthy model of subject means (as paper_stats) for every measure, at the three gains.

    OMP_NUM_THREADS=1 python -m myohemi.analysis.synergy_gain_uncertainty [--jobs 5]
"""
from __future__ import annotations

import argparse
import os
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd
from scipy.optimize import brentq

from myohemi.controller import calibrate as C
from myohemi.controller import drinking as D
from myohemi.utils.config import get_path

DEWALD_CI = (0.77, 0.94)          # Dewald & Beer 2001 Fig. 4, paretic secondary elbow flexion, 95% CI (0.853 +- 0.084; re-digitised 2026-12-18, the earlier 0.67-1.04 read the asterisk as the whisker)
MEASURES = ("shoulder_elv", "elv_angle", "shoulder_rot", "elbow_flexion", "pro_sup", "trunk_forward",
            "trunk_lateral", "trunk_axial", "trunk_displacement_mm", "wrist_medial_mm", "wrist_forward_mm",
            "wrist_up_mm", "neck_flexion")


def gain_for(target, profile=None, axis="elevation", override=None):
    """Synergy gain reproducing a paretic secondary elbow flexion `target` (calibrate_synergy's procedure,
    with the core model's weakness profile and co-contraction), and the fraction reached. The test has a
    ceiling: once the coupled drive is clipped at 1 the fraction stops rising (0.954 on the core model).
    A target above it returns the smallest gain that reaches the ceiling (the closest the model gets).
    profile: weakness profile ("dewald", "mccrea"; default the core D.WEAKNESS_PROFILE; "none" = the
    unweakened model, as for Dewald's controls); axis: the synergy's trigger axis (decision.md 18);
    override: {action: ratio} replacing the Dewald ratios (prediction interval, decision.md 18)."""
    from myohemi.impairment.strength import apply_strength, fit_strength
    from myohemi.models.seated import seated_model
    m = seated_model()
    profile = D.WEAKNESS_PROFILE if profile is None else profile
    if override is not None:
        apply_strength(m, fit_strength(m, profile="dewald", override=override)[0])
    elif profile != "none":
        apply_strength(m, fit_strength(m, profile=profile)[0])
    syn, cc = D.DEFICITS["stroke"]["synergy"], D.DEFICITS["stroke"]["cocontraction"]
    frac = lambda k: C.secondary_elbow_flexion(m, {t: k for t in syn}, cc, axis=axis)[0]
    ceiling = frac(3.0)
    if target < ceiling:
        k = brentq(lambda k: frac(k) - target, 0.0, 3.0, xtol=1e-6)
    else:                                       # smallest gain at the ceiling (bisection)
        lo, hi = 0.0, 3.0
        while hi - lo > 1e-6:
            mid = 0.5 * (lo + hi)
            lo, hi = (lo, mid) if frac(mid) >= ceiling - 1e-9 else (mid, hi)
        k = hi
    return k, frac(k)


def run_gains(gains, jobs=5):
    base = D.deficits("stroke")
    args = []
    for g in gains:
        extra = dict(base, synergy={t: g for t in base["synergy"]})
        args += [("stroke", t, D.W_FROZEN, 0.25, D.TRUNK_FACTOR_FROZEN, D.WEAKNESS_PROFILE, D.RIM_HEIGHT_FROZEN,
                  ("drink",), D.NECK_CORE, extra) for t in D.cohort_trials("stroke")]
    with ProcessPoolExecutor(max_workers=jobs, initializer=D._one_thread) as ex:
        rows = [r for rs in ex.map(D._job, args) for r in rs]
    return pd.DataFrame(rows)


def differences(H, S, label):
    hm, sm = H.groupby("subject").mean(numeric_only=True), S.groupby("subject").mean(numeric_only=True)
    return {"config": label, "n_ok": int(S.ok.sum()), "n": len(S),
            **{f"diff_{k}": sm["pred_" + k].mean() - hm["pred_" + k].mean() for k in MEASURES if "pred_" + k in S}}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--table", default=os.path.join(get_path("output_dir"), "posture", "full_model.csv"))
    ap.add_argument("--jobs", type=int, default=5)
    a = ap.parse_args(argv)
    core = D.DEFICITS["stroke"]["synergy"]["elbow_flexor"]
    k_check, _ = gain_for(C.DEWALD_SECONDARY["stroke"])
    print(f"gain for 0.85: {k_check:.4f} (core {core})")
    fit = {t: gain_for(t) for t in DEWALD_CI}
    gains = {t: g for t, (g, _) in fit.items()}
    reached = {t: f for t, (_, f) in fit.items()}
    reached[C.DEWALD_SECONDARY["stroke"]] = C.DEWALD_SECONDARY["stroke"]
    print("gains for the CI ends (gain, fraction reached):", {t: (round(g, 4), round(f, 4)) for t, (g, f) in fit.items()})

    T = pd.read_csv(a.table, dtype={"subject": str})
    T = T[T.phase == "drink"]
    H = T[T.group == "healthy"]
    S_core = T[(T.group == "stroke") & (T.weakness.fillna("none") != "none")]
    R = run_gains(list(gains.values()), a.jobs)
    R["subject"] = R.subject.astype(str)
    out = os.path.join(get_path("output_dir"), "paper")
    os.makedirs(out, exist_ok=True)
    R.round(5).to_csv(os.path.join(out, "synergy_gain_runs.csv"), index=False)
    rows = []
    for target, g in sorted({**gains, C.DEWALD_SECONDARY["stroke"]: core}.items()):
        S = S_core if g == core else R[np.isclose(R.syn_elbow_flexor, g)]
        rows.append(dict(dewald_secondary=target, fraction_reached=reached[target], gain=g, **differences(H, S, "core" if g == core else "ci_end")))
    O = pd.DataFrame(rows)
    O.round(5).to_csv(os.path.join(out, "synergy_gain_uncertainty.csv"), index=False)
    with pd.option_context("display.width", 200, "display.max_columns", 30):
        print(O.round(2).to_string(index=False))


if __name__ == "__main__":
    main()
