"""
Muscle-activity pattern: model vs MHH EMG, stroke vs healthy (decision.md 14).

    python -m myohemi.analysis.emg_pattern      # -> output/emg_audit/emg_pattern_model_vs_emg.csv
    python -m myohemi.analysis.emg_pattern --phase drink   # -> emg_pattern_model_vs_emg_drink.csv

Measured: task 12 (drinking), each subject's envelope per channel normalised to that
subject's peak over all 30 tasks (``data.emg``), averaged over the middle 30-70 % of the
recording (the EMG is not synchronised with the kinematics and has no phase labels), then
over the subject's trials. Model: the activation the muscles receive (u + C u; mean over
the heads mapped to each channel, ``controller.drinking.EMG_MUSCLES``), averaged over Pick
and Drink, then over the subject's trials (``output/posture/full_model.csv``: healthy model
on healthy trials, full stroke model on stroke trials). Cohort: the kinematic cohort
(``data.audit.in_cohort``); abductor pollicis brevis and abductor digiti minimi have no
model counterpart.

Both are fractions of a maximum, but of different maxima (model: the muscle's maximal
activation; EMG: the subject's largest envelope in the protocol), so the comparison is
on the pattern: which channels rise in stroke, and by how much relative to healthy.

--phase drink | pick (review R3 L12/P-24, decision.md 18): the model side from that phase's solves only
(default: the mean of Pick and Drink, as above); the measured side is unchanged.
"""
from __future__ import annotations

import os

import numpy as np
import pandas as pd
from scipy.stats import mannwhitneyu, spearmanr

from myohemi.utils.config import get_path

# controller.drinking.EMG_MUSCLES key -> data.emg.MUSCLES name
MODEL_TO_EMG = {"deltoid_clavicular": "deltoid_clav", "biceps": "biceps", "triceps": "triceps",
                "flexor_digitorum_superficialis": "flex_dig_sup", "extensor_digitorum": "ext_digitorum",
                "brachioradialis": "brachioradialis", "flexor_carpi_ulnaris": "flex_carpi_uln",
                "extensor_carpi_ulnaris": "ext_carpi_uln", "pronator_teres": "pronator_teres",
                "flexor_carpi_radialis": "flex_carpi_rad"}
WINDOW = (0.30, 0.70)


def measured(task=12):
    """Subject-level mean activation per channel, middle window (rows: group, subject)."""
    from myohemi.analysis.cocontraction_emg import cohort_subjects
    from myohemi.data.emg import MUSCLES, trial_patterns
    P, idx = trial_patterns(task, normalise="all_tasks")
    subj = idx.kin_trial.str.split("_").str[0]
    keep = subj.isin(cohort_subjects()).values
    P, idx, subj = P[keep], idx[keep].reset_index(drop=True), subj[keep].reset_index(drop=True)
    n = P.shape[2]
    w = slice(int(WINDOW[0] * (n - 1)), int(WINDOW[1] * (n - 1)) + 1)
    with np.errstate(all="ignore"):
        M = np.nanmean(P[:, :, w], axis=2)
    T = pd.DataFrame(M, columns=MUSCLES)
    T.insert(0, "subject", subj)
    T.insert(0, "group", idx.group)
    return T.groupby(["group", "subject"]).mean().reset_index()


def modelled(path=None, phase=None):
    path = path or os.path.join(get_path("output_dir"), "posture", "full_model.csv")
    T = pd.read_csv(path, dtype={"subject": str})
    T = T[T.ok & ((T.group == "healthy") | (T.weakness != "none"))]          # full model per group
    if phase is not None:                                                    # one phase's solves only
        T = T[T.phase == phase]
    cols = {f"pred_a_{k}": v for k, v in MODEL_TO_EMG.items() if f"pred_a_{k}" in T}
    S = T.groupby(["group", "subject"])[list(cols)].mean().rename(columns=cols)
    return S.reset_index()


def compare(task=12, phase=None):
    E, M = measured(task), modelled(phase=phase)
    rows = []
    for ch in MODEL_TO_EMG.values():
        r = dict(channel=ch)
        for name, D in (("emg", E), ("model", M)):
            h = D.loc[D.group == "healthy", ch].dropna()
            s = D.loc[D.group == "stroke", ch].dropna()
            r.update({f"{name}_healthy": h.mean(), f"{name}_stroke": s.mean(),
                      f"{name}_ratio": s.mean() / h.mean() if h.mean() > 0 else np.nan,
                      f"{name}_p": mannwhitneyu(s, h).pvalue if len(s) and len(h) else np.nan,
                      f"{name}_n": f"{len(h)}/{len(s)}"})
        rows.append(r)
    C = pd.DataFrame(rows)
    ok = C.emg_ratio.notna() & C.model_ratio.notna() & (C.model_ratio > 0)
    rho = spearmanr(C.emg_ratio[ok], C.model_ratio[ok])
    return C, rho


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(description="Muscle-activity pattern: model vs MHH EMG")
    ap.add_argument("--phase", choices=("drink", "pick"), help="model side from one phase (default: Pick+Drink mean)")
    a = ap.parse_args(argv)
    C, rho = compare(phase=a.phase)
    pd.set_option("display.width", 250)
    print(C.round(3).to_string(index=False))
    print(f"\nrank correlation of the stroke/healthy ratios across channels: rho {rho.statistic:.2f}, p {rho.pvalue:.3f}")
    out = os.path.join(get_path("output_dir"), "emg_audit",
                       "emg_pattern_model_vs_emg" + (f"_{a.phase}" if a.phase else "") + ".csv")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    C.round(4).to_csv(out, index=False)


if __name__ == "__main__":
    main()
