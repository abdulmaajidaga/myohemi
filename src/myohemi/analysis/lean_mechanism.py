"""Modelling sensitivities of the review R3 (T3 (2)-(3), Tier 2 (4)-(5); decision.md 18; no model change).

Each sensitivity changes one modelling element in both models (healthy model on the healthy trials, stroke
model on the stroke trials; Drink; all cohort trials) and is compared with the core (full_model.csv):

    zero_slope_reserve   activation cost u^2 + w u^2/(1-u) (zero slope at u = 0) instead of u^2 + w u/(1-u)
    passive_as_active    passive trunk/neck moments priced c f(|tau|/tau_max), like the actuator acting that way
    trilong_rot_arm      TRIlong's shoulder-rotation moment arm x RHO_TRILONG (MoBL-ARMS / MyoArm, below)
    effort_on_drive      effort charged on the received activation a = Mc u instead of the command u
    force_s2             peak forces x s^2 (segment scale); also the left-arm cohort's no-deficit and stroke models

RHO_TRILONG: median |MoBL-ARMS / MyoArm| TRIlong rotation moment arm at the models' own predicted Drink
postures (output/diagnostics/passive_curve_opensim_compare.csv, sets task_drink_pred_*); a model-to-model
value, not fitted to any subject.

    OMP_NUM_THREADS=1 python -m myohemi.analysis.lean_mechanism run [--jobs 16] [--only NAME ...]   # resumable
    python -m myohemi.analysis.lean_mechanism analyse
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
RUNS = os.path.join(OUT, "sensitivity_runs.jsonl")
PRIMARY = ("shoulder_elv", "wrist_up_mm", "trunk_lateral")
MEASURES = ("shoulder_elv", "elv_angle", "shoulder_rot", "elbow_flexion", "pro_sup", "trunk_forward",
            "trunk_lateral", "trunk_axial", "trunk_displacement_mm", "wrist_medial_mm", "wrist_forward_mm",
            "wrist_up_mm", "neck_flexion")
ERRORS = ("shoulder_elv", "shoulder_rot", "elbow_flexion", "trunk_lateral", "wrist_up_mm")


def rho_trilong():
    T = pd.read_csv(os.path.join(get_path("output_dir"), "diagnostics", "passive_curve_opensim_compare.csv"))
    T = T[T.set.isin(("task_drink_pred_healthy", "task_drink_pred_stroke"))]
    return round(float((T.TRIlong_rot_arm_osim_mm / T.TRIlong_rot_arm_mujoco_mm).abs().median()), 3)


def sensitivities():
    return {"zero_slope_reserve": dict(reserve="zero_slope"),
            "passive_as_active": dict(passive_cost="active"),
            "trilong_rot_arm": dict(moment_arm_scale={("TRIlong", "shoulder_rot"): rho_trilong()}),
            "effort_on_drive": dict(effort_on="drive"),
            "force_s2": dict(force_scaling="s2")}


def _left_source():
    from myohemi.analysis import left_replication as LR
    with open(LR.LEFT_LABELS) as f:
        return dict(ik_dir=LR.IK_DIR, labels=json.load(f), markers=LR.left_markers)


def items(names):
    S = sensitivities()
    out = []
    for name in names:
        kw = S[name]
        for g in ("healthy", "stroke"):
            wk = D.WEAKNESS_PROFILE if g == "stroke" else None
            # first trial per subject: the Drink prediction is the same in all of a subject's trials
            # (task-defined target; decision.md 18, 2026-12-22)
            out += [(name, "right", g, "core", t, wk, dict(D.deficits(g), **kw)) for t in D.cohort_trials(g, first_only=True)]
        if name == "force_s2":                         # left-arm cohort (decision.md 17), both models
            from myohemi.analysis import left_replication as LR
            use, _ = LR.cohort()
            for model, wk, g in (("nodeficit", None, "healthy"), ("core", D.WEAKNESS_PROFILE, "stroke")):
                out += [(name, "left", "stroke", model, t, wk, dict(D.deficits(g), **kw))
                        for t in use[use.group == "stroke"].sort_values("trial").groupby("subject").trial.first()]
    return out


def _run_one(it):
    name, arm, group, model, trial, wk, extra = it
    source = _left_source() if arm == "left" else None
    rows = D._job((group, trial, D.W_FROZEN, 0.25, D.TRUNK_FACTOR_FROZEN, wk, D.RIM_HEIGHT_FROZEN, ("drink",),
                   D.NECK_CORE, extra, source))
    return [dict(sensitivity=name, arm=arm, model=model, **r) for r in rows]


def _key(r):
    return (r["sensitivity"], r["arm"], r["model"], r["group"], r["trial"])


def run(jobs, only=None):
    os.makedirs(OUT, exist_ok=True)
    print("rho TRIlong:", rho_trilong(), flush=True)
    done = set()
    if os.path.exists(RUNS):
        with open(RUNS) as f:
            done = {_key(json.loads(line)) for line in f}
    todo = [it for it in items(only or list(sensitivities()))
            if (it[0], it[1], it[3], it[2], it[4]) not in done]
    print(f"{len(todo)} solves to run ({len(done)} done)", flush=True)
    with ProcessPoolExecutor(max_workers=jobs, initializer=D._one_thread) as ex, open(RUNS, "a") as f:
        futs = [ex.submit(_run_one, it) for it in todo]
        for k, fu in enumerate(as_completed(futs)):
            for r in fu.result():
                f.write(json.dumps({key: (None if isinstance(v, float) and np.isnan(v) else
                                          v.item() if hasattr(v, "item") else v) for key, v in r.items()
                                    if key not in ("weakness",)} | {"weakness": str(r.get("weakness"))}) + "\n")
            f.flush()
            if k % 20 == 0:
                print(f"{k + 1}/{len(todo)}", flush=True)


def _sm(X, c):
    return X.groupby("subject")[c].mean()


def summarise(name, H, S, extra=None, HM=None):
    """HM: rows carrying the healthy subjects' measured values (all trials; default H)."""
    HM = H if HM is None else HM
    row = dict(sensitivity=name, n_healthy=len(H), n_stroke=len(S), fail_healthy=int((~H.ok.astype(bool)).sum()),
               fail_stroke=int((~S.ok.astype(bool)).sum()), **(extra or {}))
    for k in MEASURES:
        s, h = _sm(S, "pred_" + k).to_numpy(), _sm(H, "pred_" + k).to_numpy()
        row[f"diff_{k}"] = s.mean() - h.mean()
        if k in PRIMARY:
            row[f"diff_{k}_ci_lo"], row[f"diff_{k}_ci_hi"] = _boot_diff(s, h, np.random.default_rng(SEED))
    for k in ERRORS:                                   # healthy model's error on the healthy subjects
        e = (_sm(H, "pred_" + k) - _sm(HM, "meas_" + k))
        row[f"healthy_bias_{k}"], row[f"healthy_rms_{k}"] = e.mean(), float(np.sqrt((e ** 2).mean()))
    return row


def analyse():
    with open(RUNS) as f:
        R = pd.DataFrame([json.loads(line) for line in f])
    R["subject"] = R.subject.astype(str)
    R = R.drop_duplicates(["sensitivity", "arm", "model", "group", "trial"], keep="last")
    R.sort_values(["sensitivity", "arm", "model", "group", "trial"]).round(5).to_csv(
        os.path.join(OUT, "sensitivity_runs.csv"), index=False)
    T = pd.read_csv(os.path.join(get_path("output_dir"), "posture", "full_model.csv"), dtype={"subject": str})
    T = T[T.phase == "drink"]
    H0, S0 = T[T.group == "healthy"], T[(T.group == "stroke") & (T.weakness != "none")]
    rows = [summarise("core (full_model.csv)", H0, S0, dict(arm="right"))]
    # the existing full-cohort sensitivity (decision.md 15), summarised the same way for the robustness table
    Tt = pd.read_csv(os.path.join(get_path("output_dir"), "posture", "full_model_triceps_half.csv"),
                     dtype={"subject": str})
    Tt = Tt[Tt.phase == "drink"]
    rows.append(summarise("triceps_passive_half (full_model_triceps_half.csv)", Tt[Tt.group == "healthy"],
                          Tt[(Tt.group == "stroke") & (Tt.weakness != "none")], dict(arm="right"), HM=H0))
    # a sensitivity is summarised only when every cohort subject of both groups is solved (a run stopped by
    # the compute budget is reported as incomplete, never partly averaged)
    n_subj = {g: len(D.cohort_trials(g, first_only=True)) for g in ("healthy", "stroke")}
    for name, X in R[R.arm == "right"].groupby("sensitivity"):
        n = {g: X[X.group == g].subject.nunique() for g in n_subj}
        if any(n[g] < n_subj[g] for g in n_subj):
            print(f"{name}: incomplete ({n['healthy']}/{n_subj['healthy']} healthy, "
                  f"{n['stroke']}/{n_subj['stroke']} stroke), not summarised")
            continue
        rows.append(summarise(name, X[X.group == "healthy"], X[X.group == "stroke"], dict(arm="right"), HM=H0))
    L0 = pd.read_csv(os.path.join(get_path("output_dir"), "posture", "left_replication.csv"), dtype={"subject": str})
    L0 = L0[(L0.phase == "drink") & (L0.group == "stroke")]
    rows.append(summarise("core, left patients no-deficit model", H0, L0[L0.weakness == "none"], dict(arm="left")))
    rows.append(summarise("core, left patients stroke model", H0, L0[L0.weakness != "none"], dict(arm="left")))
    Hs2 = R[(R.sensitivity == "force_s2") & (R.arm == "right") & (R.group == "healthy")]
    n_left = len(L0[L0.weakness != "none"].subject.unique())
    for model in ("nodeficit", "core"):
        X = R[(R.sensitivity == "force_s2") & (R.arm == "left") & (R.model == model)]
        if X.subject.nunique() == n_left and Hs2.subject.nunique() == n_subj["healthy"]:
            rows.append(summarise(f"force_s2, left patients {model} model", Hs2, X, dict(arm="left"), HM=H0))
    O = pd.DataFrame(rows)
    O.round(5).to_csv(os.path.join(OUT, "sensitivity_summary.csv"), index=False)
    cols = ["sensitivity", "arm", "fail_healthy", "fail_stroke"] + [f"diff_{k}" for k in PRIMARY] + \
           ["healthy_bias_shoulder_rot", "healthy_rms_shoulder_rot", "healthy_bias_shoulder_elv"]
    with pd.option_context("display.width", 250, "display.max_columns", 30):
        print(O[cols].round(2).to_string(index=False))
    return O


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("what", choices=("run", "analyse"))
    ap.add_argument("--jobs", type=int, default=16)
    ap.add_argument("--only", nargs="*")
    a = ap.parse_args(argv)
    run(a.jobs, a.only) if a.what == "run" else analyse()


if __name__ == "__main__":
    main()
