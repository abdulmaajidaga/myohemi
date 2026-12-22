"""Baselines and skill scores (review R3 Tier 2 (1)-(2); decision.md 18; no model change).

(1) Uniform weakness (Kopke-style): every muscle's active peak force x the mean of Dewald & Beer's eight
    sex-pooled ratios (drinking.predict(weakness="uniform")), with the core stroke synergy and co-contraction,
    and the same weakness without the synergy (co-contraction only). Each patient's first trial, Drink
    (2 x 7 solves; the same subject means as all 18 trials, decision.md 18); stroke - healthy differences of subject means, with bootstrap CIs, next to the core.
(2) Skill scores (no solves): per Drink measure, over the 7 patients (subject means), the squared error of a
    model forecast against two trivial forecasts,
        R1  the healthy subjects' measured mean,
        R2  R1 + k_-i, k_-i the measured stroke - healthy difference of the other six patients (leave one out);
    forecasts
        raw          the model's predicted value for the patient,
        difference   R1 + (the model's prediction for the patient - the healthy model's mean),
    skill = 1 - SSE_forecast / SSE_reference (1 = perfect, 0 = no better than the reference, < 0 worse).
    The core stroke model is the designed forecast; the no-deficit model and the two uniform-weakness models
    are added rows (the same definition), so the core can be compared with them.

    OMP_NUM_THREADS=1 python -m myohemi.analysis.baselines_skill run [--jobs 4]   # resumable
    python -m myohemi.analysis.baselines_skill analyse
    python -m myohemi.analysis.baselines_skill dewald_check    # the uniform model on Dewald's test (no solves)
"""
from __future__ import annotations

import argparse
import json
import os
from concurrent.futures import ProcessPoolExecutor, as_completed

import numpy as np
import pandas as pd

from myohemi.analysis.paper_stats import SEED, _boot_diff
from myohemi.controller import drinking as D
from myohemi.utils.config import get_path

OUT = os.path.join(get_path("output_dir"), "paper")
RUNS = os.path.join(OUT, "baselines_runs.jsonl")
MEASURES = ("shoulder_elv", "elv_angle", "shoulder_rot", "elbow_flexion", "pro_sup", "trunk_forward",
            "trunk_lateral", "trunk_axial", "trunk_displacement_mm", "wrist_medial_mm", "wrist_forward_mm",
            "wrist_up_mm")
PRIMARY = ("shoulder_elv", "wrist_up_mm", "trunk_lateral")


def configs():
    return {"uniform_with_synergy": D.deficits("stroke"),
            "uniform_no_synergy": dict(cocontraction=D.DEFICITS["stroke"]["cocontraction"])}


def _run_one(it):
    name, trial, extra = it
    rows = D._job(("stroke", trial, D.W_FROZEN, 0.25, D.TRUNK_FACTOR_FROZEN, "uniform", D.RIM_HEIGHT_FROZEN,
                   ("drink",), D.NECK_CORE, extra, None))
    return [dict(r, baseline=name) for r in rows]


def run(jobs):
    done = set()
    if os.path.exists(RUNS):
        with open(RUNS) as f:
            done = {(r["baseline"], r["trial"]) for r in map(json.loads, f)}
    # first trials: a subject's Drink prediction is the same in all its trials (decision.md 18, 2026-12-22)
    todo = [(n, t, e) for n, e in configs().items() for t in D.cohort_trials("stroke", first_only=True)
            if (n, t) not in done]
    print(f"{len(todo)} solves to run ({len(done)} done)", flush=True)
    os.makedirs(OUT, exist_ok=True)
    with ProcessPoolExecutor(max_workers=jobs, initializer=D._one_thread) as ex, open(RUNS, "a") as f:
        for fu in as_completed([ex.submit(_run_one, it) for it in todo]):
            for r in fu.result():
                f.write(json.dumps({k: (None if isinstance(v, float) and np.isnan(v) else
                                        v.item() if hasattr(v, "item") else v) for k, v in r.items()}) + "\n")
            f.flush()


def _sm(X, c):
    return X.groupby("subject")[c].mean()


def skill(H, S, models):
    """Skill rows per measure and model. H: healthy model rows (pred_ and meas_), S: core stroke rows (meas_);
    models: {name: stroke rows of that model (pred_)}."""
    rows = []
    for k in MEASURES:
        pc, mc = "pred_" + k, "meas_" + k
        mh = _sm(H, mc).dropna()
        y = _sm(S, mc).dropna()
        r1 = np.full(len(y), mh.mean())
        k_loo = np.array([y.drop(i).mean() - mh.mean() for i in y.index])
        r2 = r1 + k_loo
        sse = lambda f: float(((y.to_numpy() - f) ** 2).sum())
        for name, X in models.items():
            p = _sm(X, pc).reindex(y.index).to_numpy()
            raw, diff = p, mh.mean() + (p - _sm(H, pc).mean())
            row = dict(measure=k, model=name, n_patients=len(y), sse_R1=sse(r1), sse_R2=sse(r2),
                       sse_raw=sse(raw), sse_difference=sse(diff))
            for f in ("raw", "difference"):
                for r in ("R1", "R2"):
                    row[f"skill_{f}_vs_{r}"] = 1 - row[f"sse_{f}"] / row[f"sse_{r}"]
            rows.append(row)
    return pd.DataFrame(rows)


def analyse():
    with open(RUNS) as f:
        R = pd.DataFrame([json.loads(line) for line in f])
    R["subject"] = R.subject.astype(str)
    R = R.drop_duplicates(["baseline", "trial"], keep="last").sort_values(["baseline", "trial"])
    R.round(5).to_csv(os.path.join(OUT, "baselines_runs.csv"), index=False)
    T = pd.read_csv(os.path.join(get_path("output_dir"), "posture", "full_model.csv"), dtype={"subject": str})
    T = T[T.phase == "drink"]
    H = T[T.group == "healthy"]
    S1 = T[(T.group == "stroke") & (T.weakness != "none")]
    S0 = T[(T.group == "stroke") & (T.weakness == "none")]
    models = {"core": S1, "no_deficit": S0, **{n: X for n, X in R.groupby("baseline")}}
    rows = []
    for name, X in models.items():
        row = dict(model=name, n=len(X), n_failed=int((~X.ok.astype(bool)).sum()))
        for k in MEASURES:
            s, h = _sm(X, "pred_" + k).to_numpy(), _sm(H, "pred_" + k).to_numpy()
            row[f"diff_{k}"] = s.mean() - h.mean()
            if k in PRIMARY:
                row[f"diff_{k}_ci_lo"], row[f"diff_{k}_ci_hi"] = _boot_diff(s, h, np.random.default_rng(SEED))
        rows.append(row)
    meas = dict(model="measured", n=len(S1))
    for k in MEASURES:
        s, h = _sm(S1, "meas_" + k).dropna().to_numpy(), _sm(H, "meas_" + k).dropna().to_numpy()
        meas[f"diff_{k}"] = s.mean() - h.mean()
    B = pd.DataFrame(rows + [meas])
    B.round(5).to_csv(os.path.join(OUT, "baselines_summary.csv"), index=False)
    K = skill(H, S1, models)
    K.round(5).to_csv(os.path.join(OUT, "skill_scores.csv"), index=False)
    with pd.option_context("display.width", 250, "display.max_columns", 30):
        print(B[["model", "n_failed"] + [f"diff_{k}" for k in PRIMARY]].round(2).to_string(index=False))
        print(K[K.model == "core"][["measure"] + [c for c in K if c.startswith("skill")]].round(2).to_string(index=False))
    return B, K


def dewald_check():
    """Dewald & Beer's secondary-elbow-flexion test (calibrate.secondary_elbow_flexion, the core calibration's
    test, reference seated model) with the core weakness and with uniform weakness: the score at the core gain
    and the gain that would reproduce the core target. Shows whether the uniform baseline's synergy is
    calibrated as the core's (no solves; written to baselines_dewald_test.csv)."""
    from scipy.optimize import brentq
    from myohemi.controller import calibrate as C
    from myohemi.impairment.strength import DEWALD_RATIOS, _muscles, apply_strength, fit_strength
    from myohemi.models.seated import seated_model
    syn, cc = D.DEFICITS["stroke"]["synergy"], D.DEFICITS["stroke"]["cocontraction"]
    g_core = float(np.unique(list(syn.values()))[0])
    target = C.DEWALD_SECONDARY["stroke"]
    rows = []
    for w in ("dewald", "uniform"):
        m = seated_model()
        if w == "dewald":
            apply_strength(m, fit_strength(m, profile="dewald")[0])
        else:
            apply_strength(m, np.full(len(_muscles(m)), float(np.mean(list(DEWALD_RATIOS.values())))))
        frac = lambda k: C.secondary_elbow_flexion(m, {t: k for t in syn}, cc)[0]
        rows.append(dict(weakness=w, target=target, core_gain=g_core, score_at_core_gain=frac(g_core),
                         gain_for_target=brentq(lambda k: frac(k) - target, 0.0, 3.0, xtol=1e-6)))
    O = pd.DataFrame(rows)
    O.round(5).to_csv(os.path.join(OUT, "baselines_dewald_test.csv"), index=False)
    print(O.round(3).to_string(index=False))
    return O


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("what", choices=("run", "analyse", "dewald_check"))
    ap.add_argument("--jobs", type=int, default=4)
    a = ap.parse_args(argv)
    {"run": lambda: run(a.jobs), "analyse": analyse, "dewald_check": dewald_check}[a.what]()


if __name__ == "__main__":
    main()
