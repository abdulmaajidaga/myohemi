"""
Calibrate the controller on the healthy subjects (decision.md 11d).

    python -m myohemi.controller.calibrate           # reads output/posture/calib/*.csv

Two parameters, w (force-reserve weight) and the trunk factor (relative cost of
trunk effort), are chosen on a grid by leave-one-subject-out: for each healthy
subject, the grid point with the lowest error over the other subjects is applied
to the held-out subject. The error of a solve is the mean over the validation
measures (``drinking.VALIDATION_MEASURES``) and both phases of the squared
difference predicted - measured, each divided by that measure's across-subject
standard deviation in that phase (so degrees and millimetres count alike). Solves
that did not meet all constraints count as missing; a grid point missing any of a
subject's phases is not eligible for that subject.
"""
from __future__ import annotations

import glob
import os
import re

import numpy as np
import pandas as pd

from myohemi.controller.drinking import VALIDATION_MEASURES
from myohemi.utils.config import get_path

CALIB_DIR = os.path.join(get_path("output_dir"), "posture", "calib")


def load_grid(pattern="healthy_first_w*_tf*.csv"):
    frames = []
    for f in sorted(glob.glob(os.path.join(CALIB_DIR, pattern))):
        T = pd.read_csv(f, dtype={"subject": str})
        frames.append(T)
    return pd.concat(frames, ignore_index=True)


def subject_errors(G):
    """Normalised squared error per (w, trunk_factor, subject); NaN where a solve failed."""
    G = G.copy()
    sd = {(ph, k): G[G.phase == ph].groupby("subject")[f"meas_{k}"].first().std()
          for ph in G.phase.unique() for k in VALIDATION_MEASURES}
    for k in VALIDATION_MEASURES:
        G[f"e_{k}"] = [((p - m) / sd[(ph, k)]) ** 2 for p, m, ph in zip(G[f"pred_{k}"], G[f"meas_{k}"], G.phase)]
    G["err"] = G[[f"e_{k}" for k in VALIDATION_MEASURES]].mean(axis=1).where(G.ok)
    E = G.groupby(["w", "trunk_factor", "subject"]).err.agg(lambda v: v.mean() if v.notna().all() else np.nan)
    return E.unstack("subject")                       # rows: grid points, columns: subjects


def leave_one_out(E):
    """Held-out error per subject with the grid point chosen on the others."""
    rows = []
    for s in E.columns:
        others = E.drop(columns=s)
        score = others.mean(axis=1, skipna=False)      # a point must work for every other subject
        best = score.idxmin()
        rows.append(dict(subject=s, w=best[0], trunk_factor=best[1], train_error=score.min(),
                         heldout_error=E.loc[best, s]))
    return pd.DataFrame(rows)


def main():
    G = load_grid()
    E = subject_errors(G)
    print("mean error per grid point (over subjects; NaN = some solve failed):")
    print(E.mean(axis=1, skipna=False).unstack("trunk_factor").round(3))
    L = leave_one_out(E)
    print("\nleave-one-subject-out choices:")
    print(L.groupby(["w", "trunk_factor"]).size().rename("times chosen"))
    print(f"held-out error: mean {L.heldout_error.mean():.3f}, median {L.heldout_error.median():.3f}")
    out = os.path.join(CALIB_DIR, "loo.csv")
    L.round(4).to_csv(out, index=False)
    return E, L


if __name__ == "__main__":
    main()


# ---------------------------------------------------------------- rim height (decision.md 13)
RIM_GRID_MM = (20, 35, 50, 65, 80)          # glass 100 mm high: rim 20-80 mm above the MCP line
RIM_MEASURES = ("wrist_medial_mm", "wrist_forward_mm", "wrist_up_mm")


def run_rim_grid(grid=RIM_GRID_MM, jobs=None):
    """Healthy, first trial per subject, Drink only, task-defined (sip) at each rim height;
    one process pool over all (height, trial) jobs. Writes one csv per height."""
    from concurrent.futures import ProcessPoolExecutor
    from myohemi.controller.drinking import TRUNK_FACTOR_FROZEN, W_FROZEN, _job, _one_thread, cohort_trials
    trials = cohort_trials("healthy", first_only=True)
    args = [("healthy", t, W_FROZEN, 0.25, TRUNK_FACTOR_FROZEN, None, h / 1000.0, ("drink",)) for h in grid for t in trials]
    with ProcessPoolExecutor(max_workers=jobs or os.cpu_count(), initializer=_one_thread) as ex:
        rows = [r for rs in ex.map(_job, args) for r in rs]
    T = pd.DataFrame(rows)
    os.makedirs(CALIB_DIR, exist_ok=True)
    for h, g in T.groupby("rim_height_mm"):
        g.round(4).to_csv(os.path.join(CALIB_DIR, f"rim_healthy_first_rim{h:g}.csv"), index=False)
    return T


def rim_errors(G):
    """Mean squared wrist error (mm^2, over medial/forward/up, relative to the shoulder) per
    (rim height, subject); NaN where the solve failed."""
    G = G.copy()
    G["err"] = sum((G[f"pred_{k}"] - G[f"meas_{k}"]) ** 2 for k in RIM_MEASURES) / len(RIM_MEASURES)
    G["err"] = G.err.where(G.ok)
    return G.groupby(["rim_height_mm", "subject"]).err.mean().unstack("subject")


def calibrate_rim():
    G = load_grid("rim_healthy_first_rim*.csv")
    E = rim_errors(G)
    print("RMS wrist error (mm) per rim height:\n", np.sqrt(E.mean(axis=1, skipna=False)).round(1))
    rows = []
    for s in E.columns:
        score = E.drop(columns=s).mean(axis=1, skipna=False)
        best = score.idxmin()
        rows.append(dict(subject=s, rim_height_mm=best, heldout_rms_mm=np.sqrt(E.loc[best, s])))
    L = pd.DataFrame(rows)
    print(L.groupby("rim_height_mm").size().rename("times chosen"))
    L.round(2).to_csv(os.path.join(CALIB_DIR, "rim_loo.csv"), index=False)
    return E, L


# ---------------------------------------------------------------- head angle (decision.md 13)
NECK_GRID_DEG = (20.0, 10.0, 0.0, -10.0, -20.0, -31.3)   # + bowed, - tipped back; -31.3 = Nakatake
RIM_NOMINAL_MM = 50                                      # grip at mid-glass (glass 100 mm)


def run_neck_grid(grid=NECK_GRID_DEG, rim_mm=RIM_NOMINAL_MM, jobs=None):
    """Healthy, first trial per subject, sip with the head held at each angle (one for everyone)."""
    from concurrent.futures import ProcessPoolExecutor
    from myohemi.controller.drinking import TRUNK_FACTOR_FROZEN, W_FROZEN, _job, _one_thread, cohort_trials
    trials = cohort_trials("healthy", first_only=True)
    args = [("healthy", t, W_FROZEN, 0.25, TRUNK_FACTOR_FROZEN, None, rim_mm / 1000.0, ("drink",), n)
            for n in grid for t in trials]
    with ProcessPoolExecutor(max_workers=jobs or os.cpu_count(), initializer=_one_thread) as ex:
        rows = [r for rs in ex.map(_job, args) for r in rs]
    T = pd.DataFrame(rows)
    os.makedirs(CALIB_DIR, exist_ok=True)
    T.round(4).to_csv(os.path.join(CALIB_DIR, f"neck_healthy_first_rim{rim_mm}.csv"), index=False)
    return T


def calibrate_neck(rim_mm=RIM_NOMINAL_MM):
    G = pd.read_csv(os.path.join(CALIB_DIR, f"neck_healthy_first_rim{rim_mm}.csv"), dtype={"subject": str})
    G["err"] = (sum((G[f"pred_{k}"] - G[f"meas_{k}"]) ** 2 for k in RIM_MEASURES) / len(RIM_MEASURES)).where(G.ok)
    E = G.groupby(["neck_deg", "subject"]).err.mean().unstack("subject")
    print("RMS wrist error (mm) per head angle:\n", np.sqrt(E.mean(axis=1, skipna=False)).round(1))
    rows = []
    for s in E.columns:
        score = E.drop(columns=s).mean(axis=1, skipna=False)
        best = score.idxmin()
        rows.append(dict(subject=s, neck_deg=best, heldout_rms_mm=np.sqrt(E.loc[best, s])))
    L = pd.DataFrame(rows)
    print(L.groupby("neck_deg").size().rename("times chosen"))
    L.round(2).to_csv(os.path.join(CALIB_DIR, f"neck_loo_rim{rim_mm}.csv"), index=False)
    return E, L
