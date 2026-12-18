"""Left-arm replication (pre-registered, decision.md 17): the frozen core model on the mirrored left arms.

    python -m myohemi.analysis.left_replication          # -> output/posture/left_replication*.csv

Nothing is fitted or changed: the same `drinking.run_full` configurations (healthy model, no-deficit model,
full stroke model), parameters and statistics (`paper_stats.table`) as the right-arm paper, only the data
source differs (output/ik4_left, the mirrored markers, data/phase_indices/left_phase_indices.json).

Cohort (§17): left-arm trials of subjects not in COHORT_EXCLUDED (S6, S18 out) whose IK passed the
acceptance fixed before the run (`ik4_left/ik_report.csv` accept, final verdict); failures are listed,
not repaired.

Tables (all subject means, statistics as `paper_stats`):
  * replication: left-arm stroke patients vs the same 18 healthy right-arm subjects (primary, §17 (4));
  * pooled: 7 right-arm + left-arm patients vs the 18 healthy (secondary);
  * left_healthy: the 2 left-arm healthy subjects, model vs measured (a check of the mirroring only).
Success criterion (§17 (5), stated before the run): the full model's Drink shoulder-elevation and
wrist-height differences have the measured sign in the replication table. Magnitudes are reported, not tested.
"""
from __future__ import annotations

import json
import os
from concurrent.futures import ProcessPoolExecutor

import pandas as pd

from myohemi.analysis import paper_stats
from myohemi.controller import drinking as dr
from myohemi.data.mirror import left_arm_trials, load_mirrored, trial_name
from myohemi.kinematics.ik_left import LEFT_LABELS, _prepare
from myohemi.utils.config import get_path

IK_DIR = os.path.join(get_path("output_dir"), "ik4_left")
OUT = os.path.join(get_path("output_dir"), "posture")
_PATHS = {trial_name(p): p for g, f, p in left_arm_trials()}


def left_markers(trial):
    """Mirrored, position-assigned markers of a left-arm trial (module level: picklable for the workers)."""
    return _prepare(load_mirrored(_PATHS[trial]))


def cohort():
    rep = pd.read_csv(os.path.join(IK_DIR, "ik_report.csv"))
    if (rep.rest_source != "label").any():
        raise SystemExit("ik4_left still uses the provisional rest window: rerun python -m myohemi.kinematics.ik_left")
    rep["cohort_excluded"] = rep.cohort_excluded.fillna("")
    use = rep[(rep.cohort_excluded == "") & rep.accept.astype(bool)]
    dropped = rep[(rep.cohort_excluded == "") & ~rep.accept.astype(bool)][["trial", "rms_all_mm", "reject_reason"]]
    return use, dropped


def run(jobs=None):
    use, dropped = cohort()
    with open(LEFT_LABELS) as f:
        labels = json.load(f)
    source = dict(ik_dir=IK_DIR, labels=labels, markers=left_markers)
    configs = [("healthy", None, dr.deficits("healthy")), ("stroke", None, dr.deficits("healthy")),
               ("stroke", dr.WEAKNESS_PROFILE, dr.deficits("stroke"))]
    args = [(g, t, dr.W_FROZEN, 0.25, dr.TRUNK_FACTOR_FROZEN, wk, dr.RIM_HEIGHT_FROZEN, ("pick", "drink"),
             dr.NECK_CORE, extra, source)
            for g, wk, extra in configs for t in use[use.group == g].trial]
    with ProcessPoolExecutor(max_workers=jobs or os.cpu_count(), initializer=dr._one_thread) as ex:
        rows = [r for rs in ex.map(dr._job, args) for r in rs]
    T = pd.DataFrame(rows)
    T["arm"] = "left"
    T.round(5).to_csv(os.path.join(OUT, "left_replication.csv"), index=False)
    return T, dropped


def stats(L):
    R = pd.read_csv(os.path.join(OUT, "full_model.csv"))
    R["arm"] = "right"
    healthy_r = R[R.group == "healthy"]
    Ls = L[L.group == "stroke"]
    rep = paper_stats.table(pd.concat([healthy_r, Ls]))
    pooled = paper_stats.table(pd.concat([R, Ls]))
    Lh = L[L.group == "healthy"].copy()
    lh = Lh.groupby(["subject", "phase"])[[c for c in Lh if c.startswith(("pred_", "meas_"))]].mean()
    for name, df in (("left_replication_stats.csv", rep), ("left_replication_pooled_stats.csv", pooled),
                     ("left_replication_healthy_check.csv", lh)):
        df.to_csv(os.path.join(OUT, name), index=name.endswith("check.csv"))
    return rep, pooled, lh


def verdict(rep):
    d = rep[(rep.phase == "drink") & rep.measure.isin(["shoulder_elv", "wrist_up_mm"])].set_index("measure")
    lines, ok = [], True
    for k in ("shoulder_elv", "wrist_up_mm"):
        same = (d.at[k, "diff_meas"] > 0) == (d.at[k, "diff_model"] > 0)
        ok &= bool(same)
        lines.append(f"  {k:12s} measured {d.at[k, 'diff_meas']:+8.2f}   model {d.at[k, 'diff_model']:+8.2f}   "
                     f"same sign: {same}")
    return ok, lines


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--jobs", type=int)
    ap.add_argument("--stats-only", action="store_true", help="reuse output/posture/left_replication.csv")
    a = ap.parse_args(argv)
    if a.stats_only:
        L, (_, dropped) = pd.read_csv(os.path.join(OUT, "left_replication.csv")), cohort()
    else:
        L, dropped = run(a.jobs)
    print("IK acceptance failures (excluded, not repaired):\n", dropped.to_string(index=False) if len(dropped) else "  none")
    print("not solved:", L[~L.ok.astype(bool)][["group", "trial", "phase", "weakness"]].to_string(index=False)
          if (~L.ok.astype(bool)).any() else "none")
    rep, pooled, lh = stats(L)
    cols = ["phase", "measure", "n_healthy", "n_stroke", "diff_meas", "p_mannwhitney", "diff_model_none", "diff_model"]
    cols = [c for c in cols if c in rep]
    with pd.option_context("display.width", 200, "display.max_columns", 20):
        print("\nREPLICATION (left-arm patients vs 18 healthy right-arm):\n", rep[cols].round(3).to_string(index=False))
        print("\nPOOLED:\n", pooled[cols].round(3).to_string(index=False))
    ok, lines = verdict(rep)
    print("\nPre-registered criterion (Drink, model sign = measured sign):")
    print("\n".join(lines))
    print("SUPPORTED" if ok else "NOT SUPPORTED")


if __name__ == "__main__":
    main()
