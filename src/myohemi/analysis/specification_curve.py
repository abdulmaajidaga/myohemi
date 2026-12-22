"""Specification curve over the structural choices of Table S1 (review R3 T1, decision.md 18; no model change).

Twelve of the thirteen structural choices of the model (Supplement S1) were made with the patient comparison
visible. This driver re-solves the Drink posture of both models over the choices that can still be switched
and reports, for every specification, the stroke model - healthy model difference of subject means (the
paper's statistic, bootstrap CI as paper_stats) for shoulder elevation, wrist height and lateral lean.

Factors (core level first; design fixed in decision.md 18 before the run):
    axis      synergy trigger axis: elevation / anterior (thorax)            stroke (and healthy synergy)
    target    Dewald & Beer 2001 secondary elbow flexion the stroke model reproduces: 0.85 (total) /
              0.41 (excess over the controls' 0.44) / 0.77, 0.94 (95% CI ends); gain recalibrated per
              weakness source and axis (synergy_gain_uncertainty.gain_for), rounded to 3 decimals as the core
    weakness  dewald / mccrea                                                stroke
    neck      free / held 0 deg / held +10 deg                               both
    wrist     held / locked                                                  both
    hsyn      healthy model's couplings: co-contraction only / plus a synergy reproducing Dewald's
              controls (0.44)                                                healthy
One-factor alternatives: Drink target = the measured wrist (rim None; wrist height then an input), and neck
+10 deg with rim 50 mm (the calibration of that time). Rim 35 mm otherwise.

    OMP_NUM_THREADS=1 python -m myohemi.analysis.specification_curve run [--jobs 13]   # resumable
    python -m myohemi.analysis.specification_curve analyse
"""
from __future__ import annotations

import argparse
import itertools
import json
import os
from concurrent.futures import ProcessPoolExecutor, as_completed

import numpy as np
import pandas as pd

from myohemi.analysis.paper_stats import N_BOOT, SEED, _boot_diff
from myohemi.controller import drinking as D
from myohemi.utils.config import get_path

TARGETS = (0.85, 0.41, 0.77, 0.94)
HEALTHY_TARGET = 0.44
AXES = ("elevation", "anterior")
WEAKNESS = ("dewald", "mccrea")
NECKS = ("free", 0.0, 10.0)
WRISTS = ("held", "locked")
HSYN = ("none", "synergy")
PRIMARY = ("shoulder_elv", "wrist_up_mm", "trunk_lateral")
MEASURES = ("shoulder_elv", "elv_angle", "shoulder_rot", "elbow_flexion", "pro_sup", "trunk_forward",
            "trunk_lateral", "trunk_axial", "trunk_displacement_mm", "wrist_medial_mm", "wrist_forward_mm",
            "wrist_up_mm", "neck_flexion")
CORE = dict(axis="elevation", target=0.85, weakness="dewald", neck="free", wrist="held", hsyn="none",
            drink="sip", rim=1000 * D.RIM_HEIGHT_FROZEN)
OUT = os.path.join(get_path("output_dir"), "paper")
RUNS_JSONL = os.path.join(OUT, "specification_curve_runs.jsonl")


def calibrated_gains():
    """{(weakness, axis, target): stroke gain} and {axis: healthy gain}, by the model's own Dewald test.
    The core entry (dewald, elevation, 0.85) must round to the core 0.891."""
    from myohemi.analysis.synergy_gain_uncertainty import gain_for
    core = D.DEFICITS["stroke"]["synergy"]["elbow_flexor"]
    g = {(w, a, t): round(gain_for(t, w, a)[0], 3) for w in WEAKNESS for a in AXES for t in TARGETS}
    if g[("dewald", "elevation", 0.85)] != core:
        raise RuntimeError(f"calibration gives {g[('dewald', 'elevation', 0.85)]}, core is {core}")
    h = {a: round(gain_for(HEALTHY_TARGET, "none", a)[0], 3) for a in AXES}
    return g, h


def label(c):
    return "|".join(f"{k}={c[k]}" for k in ("group", "axis", "target", "weakness", "neck", "wrist", "hsyn",
                                              "drink", "rim"))


def configs(gains, hgains):
    """Every model configuration of the grid: the full factorial, then the one-factor alternatives."""
    out = []
    for a, t, w, n, wr in itertools.product(AXES, TARGETS, WEAKNESS, NECKS, WRISTS):
        out.append(dict(group="stroke", axis=a, target=t, weakness=w, neck=n, wrist=wr, hsyn="-", drink="sip",
                        rim=CORE["rim"], gain=gains[(w, a, t)]))
    for n, wr, h in itertools.product(NECKS, WRISTS, ("none",) + AXES):
        out.append(dict(group="healthy", axis=h if h != "none" else "-", target="-", weakness="none", neck=n,
                        wrist=wr, hsyn="none" if h == "none" else "synergy", drink="sip", rim=CORE["rim"],
                        gain=hgains[h] if h != "none" else 0.0))
    for g in ("stroke", "healthy"):                    # one-factor alternatives (core otherwise)
        s = [c for c in out if c["group"] == g and is_core(c)][0]
        out.append(dict(s, drink="wrist", rim="-"))
        out.append(dict(s, neck=10.0, rim=50.0))
    return out


def is_core(c):
    keys = ("axis", "target", "weakness") if c["group"] == "stroke" else ("hsyn",)
    return all(c[k] == CORE[k] for k in keys + ("neck", "wrist", "drink", "rim"))


def n_changed(c):
    keys = ("axis", "target", "weakness") if c["group"] == "stroke" else ("hsyn",)
    return sum(c[k] != CORE[k] for k in keys + ("neck", "wrist", "drink", "rim"))


def job_args(c, trial):
    base = D.deficits(c["group"])
    extra = dict(cocontraction=base["cocontraction"], hold_wrist=c["wrist"] == "held")
    if c["group"] == "stroke" or c["hsyn"] == "synergy":
        extra.update(synergy={t: c["gain"] for t in D.DEFICITS["stroke"]["synergy"]}, synergy_axis=c["axis"])
    neck = None if c["neck"] == "free" else float(c["neck"])
    rim = None if c["drink"] == "wrist" else c["rim"] / 1000.0
    weakness = None if c["weakness"] == "none" else c["weakness"]
    return (c["group"], trial, D.W_FROZEN, 0.25, D.TRUNK_FACTOR_FROZEN, weakness, rim, ("drink",), neck, extra)


def _run_one(item):
    c, trial = item
    rows = D._job(job_args(c, trial))
    return [dict(config=label(c), **{f"cfg_{k}": v for k, v in c.items()}, **r) for r in rows]


def run(jobs):
    os.makedirs(OUT, exist_ok=True)
    gains, hgains = calibrated_gains()
    print("stroke gains:", gains, "\nhealthy gains:", hgains, flush=True)
    done = set()
    if os.path.exists(RUNS_JSONL):
        with open(RUNS_JSONL) as f:
            done = {(r["config"], r["trial"]) for r in map(json.loads, f)}
    # Order (decision.md 18): stage 0 = the core and one-factor configurations on all trials; stage 1 = the
    # other configurations on each subject's first trial (with stage 0, the reduced design of the review);
    # stage 2 = the other configurations on the remaining trials (completes the full factorial).
    # Corrected 2026-12-22 (decision.md 18, before any analysis): the sip target is task-defined, so a
    # subject's Drink prediction is the same in all of its trials (within-subject range 0 in full_model.csv
    # and in the 35 subject-configuration pairs run here on all trials). Each configuration is therefore
    # solved on each subject's first trial only, except the measured-wrist Drink (drink="wrist"), whose
    # target is the trial's. Subject means, and so every reported statistic, are unchanged.
    trials = lambda c: D.cohort_trials(c["group"], first_only=c["drink"] != "wrist")
    items = [(c, t) for c in configs(gains, hgains) for t in trials(c) if (label(c), t) not in done]
    items.sort(key=lambda it: n_changed(it[0]))
    print(f"{len(items)} solves to run ({len(done)} done)", flush=True)
    with ProcessPoolExecutor(max_workers=jobs, initializer=D._one_thread) as ex, open(RUNS_JSONL, "a") as f:
        futs = [ex.submit(_run_one, it) for it in items]
        for k, fu in enumerate(as_completed(futs)):
            for r in fu.result():
                f.write(json.dumps({key: (None if isinstance(v, float) and np.isnan(v) else
                                          v.item() if hasattr(v, "item") else v) for key, v in r.items()}) + "\n")
            f.flush()
            if k % 50 == 0:
                print(f"{k + 1}/{len(items)}", flush=True)


def _means(X, col):
    return X.groupby("subject")[col].mean().to_numpy()


def factor_effects(O):
    """Each factor's effect: specifications that differ only in that factor (the others fixed), non-core
    level minus core level. Only the factorial grid (core rim, task-defined sip): the one-off (h) also
    changes the rim, and with neck +10 deg it would duplicate the grid's neck +10 deg specification."""
    G = O[(O.drink == "sip") & (O.rim.astype(str) == str(CORE["rim"]))]
    keys = ["axis", "target", "weakness", "neck", "wrist", "hsyn"]
    eff = []
    for f in keys:
        others = [k for k in keys if k != f]
        base = G[G[f].astype(str) == str(CORE[f])].set_index(others)
        for lv in G[f].unique():
            if str(lv) == str(CORE[f]):
                continue
            alt = G[G[f].astype(str) == str(lv)].set_index(others)
            if not (base.index.is_unique and alt.index.is_unique):
                raise ValueError(f"factor {f}: specifications are not unique in the other factors")
            common = base.index.intersection(alt.index)
            if not len(common):
                continue
            e = dict(factor=f, level=lv, n_pairs=len(common))
            for k in PRIMARY:
                d = alt.loc[common, f"diff_{k}"].to_numpy() - base.loc[common, f"diff_{k}"].to_numpy()
                e[f"mean_change_{k}"], e[f"mean_abs_change_{k}"] = d.mean(), np.abs(d).mean()
                e[f"max_abs_change_{k}"] = np.abs(d).max()
            eff.append(e)
    return pd.DataFrame(eff)


def analyse():
    with open(RUNS_JSONL) as f:
        R = pd.DataFrame([json.loads(line) for line in f])
    R["subject"] = R.subject.astype(str)
    cfg_cols = [c for c in R if c.startswith("cfg_")]
    R = R.drop_duplicates(["config", "trial"], keep="last")
    R.sort_values(["config", "trial"]).round(5).to_csv(os.path.join(OUT, "specification_curve_runs.csv"), index=False)
    T = pd.read_csv(os.path.join(get_path("output_dir"), "posture", "full_model.csv"), dtype={"subject": str})
    T = T[T.phase == "drink"]
    Hm, Sm = T[T.group == "healthy"], T[(T.group == "stroke") & (T.weakness.fillna("none") != "none")]
    meas = {k: _means(Sm, "meas_" + k).mean() - _means(Hm, "meas_" + k).mean() for k in MEASURES if "meas_" + k in T}
    # check: the core configurations reproduce the full-model table. full_model_drivecap.csv is the core
    # model run with the current code (drive cap, 2026-12-17): it must match to the table's rounding;
    # full_model.csv (2026-12-01 code, used by the paper) differs from it by <= 0.005 (decision.md 15).
    for name in ("full_model_drivecap.csv", "full_model.csv"):
        Tr = pd.read_csv(os.path.join(get_path("output_dir"), "posture", name), dtype={"subject": str})
        Tr = Tr[Tr.phase == "drink"]
        for g in ("stroke", "healthy"):
            ref = Tr[(Tr.group == g) & ((Tr.weakness.fillna("none") != "none") | (g == "healthy"))]
            core = R[(R.cfg_group == g) & R.apply(lambda r: is_core({k[4:]: r[k] for k in cfg_cols}), axis=1)]
            m, r = core.set_index("trial").sort_index(), ref.set_index("trial").sort_index()
            r = r.loc[r.index.intersection(m.index)]
            cols = [c for c in r if c.startswith("pred_") and c in m]
            dmax = float(np.nanmax(np.abs(m.loc[r.index, cols].to_numpy(float).round(5) - r[cols].to_numpy(float))))
            print(f"core {g} vs {name}: {len(m)} trials, max |pred difference| = {dmax:.2e}")
    cfg = R.groupby("config").first()
    by = {k: v for k, v in R.groupby("config")}
    rows, skipped = [], []
    n_subj = {g: len(D.cohort_trials(g, first_only=True)) for g in ("stroke", "healthy")}

    def add(spec, s_cfg, h_cfg):
        # a specification is analysed only when both configurations are complete (every cohort subject);
        # incomplete ones (a run stopped by the compute budget) are counted, never partially averaged
        if (s_cfg not in by or h_cfg not in by or by[s_cfg].subject.nunique() < n_subj["stroke"]
                or by[h_cfg].subject.nunique() < n_subj["healthy"]):
            skipped.append(spec)
            return
        S, H = by[s_cfg], by[h_cfg]
        row = dict(spec, n_stroke=len(S), n_healthy=len(H), fail_stroke=int((~S.ok.astype(bool)).sum()),
                   fail_healthy=int((~H.ok.astype(bool)).sum()), stroke_gain=cfg.loc[s_cfg, "cfg_gain"],
                   healthy_gain=cfg.loc[h_cfg, "cfg_gain"])
        for k in MEASURES:
            s, h = _means(S, "pred_" + k), _means(H, "pred_" + k)
            row[f"diff_{k}"] = s.mean() - h.mean()
            if k in PRIMARY:
                lo, hi = _boot_diff(s, h, np.random.default_rng(SEED))
                row[f"diff_{k}_ci_lo"], row[f"diff_{k}_ci_hi"] = lo, hi
            row[f"meas_diff_{k}"] = meas.get(k, np.nan)
        rows.append(row)

    lab = lambda **c: label(dict(dict(group="stroke", axis="-", target="-", weakness="none", neck="free",
                                      wrist="held", hsyn="-", drink="sip", rim=CORE["rim"]), **c))
    for a, t, w, n, wr, h in itertools.product(AXES, TARGETS, WEAKNESS, NECKS, WRISTS, HSYN):
        s_cfg = lab(group="stroke", axis=a, target=t, weakness=w, neck=n, wrist=wr)
        h_cfg = lab(group="healthy", axis=a if h == "synergy" else "-", neck=n, wrist=wr, hsyn=h)
        add(dict(axis=a, target=t, weakness=w, neck=n, wrist=wr, hsyn=h, drink="sip", rim=CORE["rim"]), s_cfg, h_cfg)
    for alt in (dict(drink="wrist", rim="-"), dict(neck=10.0, rim=50.0)):
        c = dict(CORE, **alt)
        s_cfg = lab(group="stroke", axis="elevation", target=0.85, weakness="dewald", neck=c["neck"],
                    wrist="held", drink=c["drink"], rim=c["rim"])
        h_cfg = lab(group="healthy", neck=c["neck"], wrist="held", hsyn="none", drink=c["drink"], rim=c["rim"])
        add(c, s_cfg, h_cfg)
    O = pd.DataFrame(rows)
    print(f"{len(O)} specifications analysed, {len(skipped)} skipped as incomplete")
    pd.DataFrame(skipped).to_csv(os.path.join(OUT, "specification_curve_skipped.csv"), index=False)
    O["is_core"] = np.all([O[k].astype(str) == str(v) for k, v in CORE.items()], axis=0)
    O.round(5).to_csv(os.path.join(OUT, "specification_curve.csv"), index=False)
    F = O[O.drink == "sip"]
    E = factor_effects(O)
    E.round(5).to_csv(os.path.join(OUT, "specification_curve_factors.csv"), index=False)
    # readouts of the design (subset "all": every analysed sip specification, failed solves kept and flagged),
    # plus subsets added after the run was seen (2026-12-22; decision.md 18 result row), reported as such:
    # specifications in which every solve passed the constraint check, Dewald weakness, and Dewald weakness with
    # the elevation-axis trigger (the core's structure)
    subsets = {"all": F, "every_solve_ok": F[(F.fail_stroke == 0) & (F.fail_healthy == 0)],
               "dewald": F[F.weakness == "dewald"],
               "dewald_elevation": F[(F.weakness == "dewald") & (F.axis == "elevation")]}
    rows = []
    for sub, pred in subsets.items():
        for k in ("shoulder_elv", "wrist_up_mm"):
            rows.append(dict(subset=sub, measure=k, n=len(pred), negative=int((pred[f"diff_{k}"] < 0).sum()),
                             ci_excludes_0_negative=int((pred[f"diff_{k}_ci_hi"] < 0).sum()),
                             at_or_beyond_measured=int((pred[f"diff_{k}"] <= pred[f"meas_diff_{k}"]).sum()),
                             median=float(pred[f"diff_{k}"].median()), min=float(pred[f"diff_{k}"].min()),
                             max=float(pred[f"diff_{k}"].max())))
        k = "trunk_lateral"
        rows.append(dict(subset=sub, measure=k, n=len(pred), negative=int((pred[f"diff_{k}"] < 0).sum()),
                         ci_excludes_0_negative=int((pred[f"diff_{k}_ci_hi"] < 0).sum()),
                         median=float(pred[f"diff_{k}"].median()), min=float(pred[f"diff_{k}"].min()),
                         max=float(pred[f"diff_{k}"].max()),
                         ci_includes_0=int(((pred[f"diff_{k}_ci_lo"] <= 0) & (pred[f"diff_{k}_ci_hi"] >= 0)).sum())))
    S = pd.DataFrame(rows)
    S.round(5).to_csv(os.path.join(OUT, "specification_curve_summary.csv"), index=False)
    with pd.option_context("display.width", 220, "display.max_columns", 40):
        print(S.round(2).to_string(index=False))
        print(E.round(2).to_string(index=False))
    return O, E, S


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("what", choices=("run", "analyse"))
    ap.add_argument("--jobs", type=int, default=13)
    a = ap.parse_args(argv)
    run(a.jobs) if a.what == "run" else analyse()


if __name__ == "__main__":
    main()
