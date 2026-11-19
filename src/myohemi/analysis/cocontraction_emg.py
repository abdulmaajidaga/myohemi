"""
Co-contraction measured in the MHH EMG: per subject, per antagonist pair.

    python -m myohemi.analysis.cocontraction_emg      # -> output/emg_audit/cocontraction_task12.csv

Envelopes normalised to each subject's all-task peak (``data.emg.trial_patterns``),
over the whole recording (the EMG has no phase labels). Two measures per trial,
averaged per subject (the statistical unit; trials are not independent):

* ``cci``: co-contraction index 2 * sum(min(a, b)) / sum(a + b) (Falconer & Winter
  1985 form; 0 = never active together, 1 = identical activity). Needs no choice of
  which muscle is the agonist. Quiet samples carry little weight.
* ``gain``: least-squares slope through the origin of antagonist on agonist
  envelope, i.e. antagonist activity per unit agonist activity: the data analogue
  of ``impairment.cocontraction``'s coupling gain k (if EMG amplitude, as a
  fraction of peak, is read as excitation).

Groups compared with a two-sided Mann-Whitney U test at the subject level.
Only the subjects of the kinematic cohort (``data.audit.in_cohort``) are used.
"""
import os

import numpy as np
import pandas as pd
from scipy.stats import mannwhitneyu

from myohemi.data.emg import MUSCLES, trial_patterns
from myohemi.utils.config import get_path

# (agonist, antagonist) among the recorded muscles: opposite actions on one joint.
PAIRS = [
    ("biceps", "triceps"),                       # elbow flexion / extension
    ("brachioradialis", "triceps"),              # elbow flexion / extension
    ("flex_carpi_rad", "ext_carpi_uln"),         # wrist flexion+radial / extension+ulnar
    ("flex_carpi_uln", "ext_carpi_uln"),         # wrist flexion / extension (both ulnar deviators)
    ("flex_dig_sup", "ext_digitorum"),           # finger flexion / extension
]


def cohort_subjects():
    """Subjects of the kinematic cohort (``data.audit.in_cohort``)."""
    from myohemi.data.audit import list_trials, in_cohort, subject_of
    return {subject_of(p) for _, folder, p in list_trials() if in_cohort(folder, p)}


def measure(task=12):
    P, idx = trial_patterns(task, normalise="all_tasks")
    keep = idx.kin_trial.str.split("_").str[0].isin(cohort_subjects()).values
    P, idx = P[keep], idx[keep].reset_index(drop=True)
    c = {m: i for i, m in enumerate(MUSCLES)}
    rows = []
    for i, r in idx.iterrows():
        for ag, an in PAIRS:
            a, b = P[i, c[ag]], P[i, c[an]]
            if np.isnan(a).any() or np.isnan(b).any():
                continue
            rows.append(dict(group=r.group, subject=r.subject, emg_trial=r.emg_trial,
                             pair=f"{ag}/{an}",
                             cci=2 * np.minimum(a, b).sum() / (a + b).sum(),
                             gain=float(a @ b / (a @ a))))
    T = pd.DataFrame(rows)
    S = T.groupby(["group", "subject", "pair"], as_index=False)[["cci", "gain"]].mean()
    summ = []
    for pair, G in S.groupby("pair", sort=False):
        h, s = G[G.group == "healthy"], G[G.group == "stroke"]
        out = dict(pair=pair, n_healthy=len(h), n_stroke=len(s))
        for k in ("cci", "gain"):
            out[f"{k}_healthy_median"] = h[k].median()
            out[f"{k}_stroke_median"] = s[k].median()
            out[f"{k}_p"] = mannwhitneyu(s[k], h[k]).pvalue
        summ.append(out)
    return S, pd.DataFrame(summ)


def main():
    S, summ = measure()
    out = os.path.join(get_path("output_dir"), "emg_audit")
    S.round(4).to_csv(os.path.join(out, "cocontraction_task12_subjects.csv"), index=False)
    summ.round(4).to_csv(os.path.join(out, "cocontraction_task12.csv"), index=False)
    print(summ.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
