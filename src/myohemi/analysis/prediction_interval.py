"""Prediction interval of the stroke model's Drink differences (review R3 Tier 2 (3); decision.md 18; no model change).

The paper's stroke deficits take two sets of numbers from Dewald & Beer 2001 (Muscle Nerve 24:273): the
eight paretic / non-paretic strength ratios (Table 2, sex-pooled means) and the paretic secondary elbow
flexion the synergy gain is matched to (Fig. 4, 0.85, 95% CI 0.77-0.94). Both are estimates from 8 patients.
This driver propagates their sampling uncertainty, as fixed in the design before the run:

* N_DRAWS = 24 Monte-Carlo draws, seed SEED. Per draw and action, each sex's paretic and non-paretic mean
  torque is drawn from Normal(mean, SD / sqrt(4)) (Table 2, n = 4 per sex); the ratio is the sex-pooled
  paretic mean over the sex-pooled non-paretic mean, as in strength.DEWALD_RATIOS; actions independent.
  The synergy target is drawn from Normal(0.853, (0.94 - 0.77) / (2 * 1.96)).
* The synergy gain of each draw is recalibrated with the drawn weakness (synergy_gain_uncertainty.gain_for,
  the core procedure; a target above the test's ceiling returns the ceiling's gain).
* The stroke model (core deficits, the weakness and gain replaced) is re-solved at Drink on each patient's
  first trial (24 x 7 = 168 solves; the design's 18 trials give the same subject means, because the
  task-defined sip makes a subject's Drink prediction the same in every trial; decision.md 18, 2026-12-22).
  The healthy model is not affected and is taken from full_model.csv.
* Interval: 2.5 / 97.5 percentiles of the pooled differences over draws x N_BOOT subject bootstraps (both
  groups resampled within group), next to the core's subject-only bootstrap CI (paper_stats).

    OMP_NUM_THREADS=1 python -m myohemi.analysis.prediction_interval run [--jobs 8]   # resumable
    python -m myohemi.analysis.prediction_interval analyse
"""
from __future__ import annotations

import argparse
import json
import os
from concurrent.futures import ProcessPoolExecutor, as_completed

import numpy as np
import pandas as pd

from myohemi.analysis.paper_stats import SEED as STATS_SEED, _boot_diff
from myohemi.controller import drinking as D
from myohemi.utils.config import get_path

OUT = os.path.join(get_path("output_dir"), "paper")
RUNS = os.path.join(OUT, "prediction_interval_runs.jsonl")
DRAWS = os.path.join(OUT, "prediction_interval_draws.csv")
SEED = 20261221
N_DRAWS = 24
N_BOOT = 1000
MEASURES = ("shoulder_elv", "elv_angle", "shoulder_rot", "elbow_flexion", "pro_sup", "trunk_forward",
            "trunk_lateral", "trunk_axial", "trunk_displacement_mm", "wrist_medial_mm", "wrist_forward_mm",
            "wrist_up_mm", "neck_flexion")
PRIMARY = ("shoulder_elv", "wrist_up_mm", "trunk_lateral")

# Dewald & Beer 2001, Table 2 (pdfs/4.pdf p. 276): maximal voluntary torques (N m), hemiparetic group,
# mean and SD per sex (n = 4 each), paretic and non-paretic arm. Order EF EE SF SE AB AD ER IR.
ACTIONS = ("elbow_flexion", "elbow_extension", "shoulder_flexion", "shoulder_extension", "shoulder_abduction",
           "shoulder_adduction", "shoulder_external_rotation", "shoulder_internal_rotation")
TABLE2 = {
    ("women", "paretic"): ((23.65, 13.50, 26.63, 10.48, 17.15, 13.45, 9.18, 12.45),
                           (0.96, 6.61, 5.36, 0.69, 6.06, 6.07, 1.53, 2.86)),
    ("women", "nonparetic"): ((44.55, 33.30, 36.60, 26.88, 31.43, 38.38, 26.68, 21.73),
                              (11.72, 8.44, 6.39, 6.66, 7.99, 8.36, 4.19, 3.91)),
    ("men", "paretic"): ((35.73, 16.90, 41.20, 16.28, 26.60, 27.18, 15.18, 19.08),
                         (15.22, 13.70, 17.68, 3.32, 12.17, 17.62, 11.03, 12.09)),
    ("men", "nonparetic"): ((80.93, 59.43, 53.53, 29.88, 37.85, 53.90, 35.55, 32.00),
                            (20.40, 8.42, 9.95, 2.46, 8.33, 12.34, 3.78, 9.92)),
}
N_PER_SEX = 4
TARGET = (0.853, (0.94 - 0.77) / (2 * 1.96))      # Fig. 4: paretic secondary elbow flexion, mean and SE


def table2_ratios(tab=TABLE2):
    """Sex-pooled paretic / non-paretic mean ratio per action (the definition of strength.DEWALD_RATIOS)."""
    par = (np.array(tab[("women", "paretic")][0]) + np.array(tab[("men", "paretic")][0])) / 2
    non = (np.array(tab[("women", "nonparetic")][0]) + np.array(tab[("men", "nonparetic")][0])) / 2
    return dict(zip(ACTIONS, par / non))


def draw_parameters(n=N_DRAWS, seed=SEED):
    """The n parameter draws: ratios per action and the synergy target (one fixed generator, fixed order)."""
    rng = np.random.default_rng(seed)
    out = []
    for d in range(n):
        tab = {k: (tuple(rng.normal(np.array(m), np.array(s) / np.sqrt(N_PER_SEX))), s) for k, (m, s) in TABLE2.items()}
        target = float(rng.normal(*TARGET))
        out.append(dict(draw=d, target=target, **{f"ratio_{a}": float(r) for a, r in table2_ratios(tab).items()}))
    return pd.DataFrame(out)


def _gain(row):
    from myohemi.analysis.synergy_gain_uncertainty import gain_for
    ratios = {a: row[f"ratio_{a}"] for a in ACTIONS}
    k, frac = gain_for(row["target"], override=ratios)
    return row["draw"], float(k), float(frac)


def parameters(jobs):
    """Draws with their recalibrated gains (cached in DRAWS: the draws are deterministic, the gains costly)."""
    if os.path.exists(DRAWS):
        return pd.read_csv(DRAWS)
    P = draw_parameters()
    with ProcessPoolExecutor(max_workers=jobs, initializer=D._one_thread) as ex:
        g = {d: (k, f) for d, k, f in ex.map(_gain, [r for _, r in P.iterrows()])}
    P["gain"] = [g[d][0] for d in P.draw]
    P["fraction_reached"] = [g[d][1] for d in P.draw]
    os.makedirs(OUT, exist_ok=True)
    P.to_csv(DRAWS, index=False)
    return P


def _run_one(it):
    draw, trial, ratios, gain = it
    base = D.deficits("stroke")
    extra = dict(base, synergy={t: gain for t in base["synergy"]})
    rows = D._job(("stroke", trial, D.W_FROZEN, 0.25, D.TRUNK_FACTOR_FROZEN, ratios, D.RIM_HEIGHT_FROZEN, ("drink",),
                   D.NECK_CORE, extra, None))
    return [dict(r, draw=draw, gain=gain) for r in rows]


def run(jobs):
    P = parameters(jobs)
    print(P[["draw", "target", "gain", "fraction_reached"]].round(3).to_string(index=False), flush=True)
    done = set()
    if os.path.exists(RUNS):
        with open(RUNS) as f:
            done = {(r["draw"], r["trial"]) for r in map(json.loads, f)}
    todo = [(int(r.draw), t, {a: float(r[f"ratio_{a}"]) for a in ACTIONS}, float(r.gain))
            for _, r in P.iterrows() for t in D.cohort_trials("stroke", first_only=True) if (int(r.draw), t) not in done]
    print(f"{len(todo)} solves to run ({len(done)} done)", flush=True)
    with ProcessPoolExecutor(max_workers=jobs, initializer=D._one_thread) as ex, open(RUNS, "a") as f:
        futs = [ex.submit(_run_one, it) for it in todo]
        for k, fu in enumerate(as_completed(futs)):
            for r in fu.result():
                f.write(json.dumps({key: (None if isinstance(v, float) and np.isnan(v) else
                                          v.item() if hasattr(v, "item") else v) for key, v in r.items()
                                    if key != "weakness"}) + "\n")
            f.flush()
            if k % 20 == 0:
                print(f"{k + 1}/{len(todo)}", flush=True)


def analyse():
    with open(RUNS) as f:
        R = pd.DataFrame([json.loads(line) for line in f])
    R["subject"] = R.subject.astype(str)
    R = R.drop_duplicates(["draw", "trial"], keep="last").sort_values(["draw", "trial"])
    R.round(5).to_csv(os.path.join(OUT, "prediction_interval_runs.csv"), index=False)
    T = pd.read_csv(os.path.join(get_path("output_dir"), "posture", "full_model.csv"), dtype={"subject": str})
    T = T[T.phase == "drink"]
    H, S0 = T[T.group == "healthy"], T[(T.group == "stroke") & (T.weakness != "none")]
    rng = np.random.default_rng(SEED + 1)
    # a draw enters only when every patient was solved and every solve is ok: an unfinished draw (compute
    # budget) or one with a failed solve is counted and reported, never averaged over fewer patients
    n_subj = S0.subject.nunique()
    by_draw = R.groupby("draw").agg(n=("subject", "nunique"), ok=("ok", lambda v: bool(np.all(v.astype(bool)))))
    complete = by_draw[(by_draw.n == n_subj) & by_draw.ok].index
    n_unfinished = int((by_draw.n < n_subj).sum())
    n_failed_draws = int(((by_draw.n == n_subj) & ~by_draw.ok).sum())
    print(f"draws: {len(complete)} complete, {n_unfinished} unfinished, {n_failed_draws} with a failed solve")
    # sensitivity to that rule (added 2026-12-22 after a draw with one solve over the equilibrium tolerance was
    # seen): every finished draw, failed solves kept and flagged
    finished = by_draw[by_draw.n == n_subj].index
    rng_all = np.random.default_rng(SEED + 2)
    rows, per_draw_rows = [], {d: dict(draw=d, all_ok=bool(by_draw.loc[d, "ok"])) for d in finished}
    for k in MEASURES:
        pc = "pred_" + k
        h = H.groupby("subject")[pc].mean().to_numpy()
        s0 = S0.groupby("subject")[pc].mean().to_numpy()
        lo0, hi0 = _boot_diff(s0, h, np.random.default_rng(STATS_SEED))
        pooled, per_draw = [], []
        for d, X in R[R.draw.isin(complete)].groupby("draw"):
            s = X.groupby("subject")[pc].mean().to_numpy()
            ia = rng.integers(0, len(s), (N_BOOT, len(s)))
            ib = rng.integers(0, len(h), (N_BOOT, len(h)))
            pooled.append(s[ia].mean(1) - h[ib].mean(1))
            per_draw.append(s.mean() - h.mean())
        pooled, per_draw = np.concatenate(pooled), np.array(per_draw)
        pooled_all, per_draw_all = [], []
        for d, X in R[R.draw.isin(finished)].groupby("draw"):
            s = X.groupby("subject")[pc].mean().to_numpy()
            ia = rng_all.integers(0, len(s), (N_BOOT, len(s)))
            ib = rng_all.integers(0, len(h), (N_BOOT, len(h)))
            pooled_all.append(s[ia].mean(1) - h[ib].mean(1))
            per_draw_all.append(s.mean() - h.mean())
            per_draw_rows[d][f"diff_{k}"] = s.mean() - h.mean()
        pooled_all, per_draw_all = np.concatenate(pooled_all), np.array(per_draw_all)
        rows.append(dict(measure=k, diff_core=s0.mean() - h.mean(), subject_ci_lo=lo0, subject_ci_hi=hi0,
                         draws=len(per_draw), draw_mean=per_draw.mean(), draw_sd=per_draw.std(ddof=1),
                         draw_min=per_draw.min(), draw_max=per_draw.max(),
                         draws_negative=int((per_draw < 0).sum()),
                         parameter_only_lo=np.percentile(per_draw, 2.5), parameter_only_hi=np.percentile(per_draw, 97.5),
                         pi_lo=np.percentile(pooled, 2.5), pi_hi=np.percentile(pooled, 97.5),
                         draws_all=len(per_draw_all), draw_mean_all=per_draw_all.mean(),
                         draws_negative_all=int((per_draw_all < 0).sum()),
                         pi_lo_all=np.percentile(pooled_all, 2.5), pi_hi_all=np.percentile(pooled_all, 97.5)))
    P = pd.DataFrame(list(per_draw_rows.values()))
    if os.path.exists(DRAWS):
        P = P.merge(pd.read_csv(DRAWS), on="draw", how="left")
    P["n_failed"] = [int((~R[R.draw == d].ok.astype(bool)).sum()) for d in P.draw]
    P.round(5).to_csv(os.path.join(OUT, "prediction_interval_per_draw.csv"), index=False)
    O = pd.DataFrame(rows)
    O["n_solves"], O["n_failed"] = len(R), int((~R.ok.astype(bool)).sum())
    O["draws_unfinished"], O["draws_with_failed_solve"] = n_unfinished, n_failed_draws
    O.round(5).to_csv(os.path.join(OUT, "prediction_interval.csv"), index=False)
    with pd.option_context("display.width", 250, "display.max_columns", 30):
        print(O.round(2).to_string(index=False))
    return O


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("what", choices=("run", "analyse", "draws"))
    ap.add_argument("--jobs", type=int, default=8)
    a = ap.parse_args(argv)
    if a.what == "draws":
        print(parameters(a.jobs).round(4).to_string(index=False))
    else:
        run(a.jobs) if a.what == "run" else analyse()


if __name__ == "__main__":
    main()
