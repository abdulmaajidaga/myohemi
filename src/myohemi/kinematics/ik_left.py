"""
Stage 4 (and the stage-3 check) on the mirrored left-arm trials (decision.md §17).

    python -m myohemi.kinematics.ik_left                 # -> output/ik4_left/  (~2 min)
    python -m myohemi.kinematics.ik_left --subjects S7 10
    python -m myohemi.kinematics.ik_left --right-arm-check   # provisional-rest test on the right arms

A thin wrapper: every trial is loaded with `data.mirror.load_mirrored` (lab X
negated, chest-plate names swapped), then goes through exactly the right-arm
code -- `assign_acromion_by_position`, `assign_forearm_by_position`,
`subject_gh`, `ik.calibrate`, `ik.rest_pose`, `ik.track` with the same
defaults (trunk from the plate, sternoclavicular joints free), and
`landmark_angles.trial_angles` for the model-free comparison. Nothing in the
IK is changed; trials failing the acceptance are listed, not repaired.

Rest frames. The IK uses the rest frames (those before the hand-labelled Pick)
only to calibrate the marker sites; tracking does not use them. The left-arm
trials have no labels yet (§17: they are labelled by hand, never by
algorithm). Until they are, the rest window is PROVISIONAL_REST_FRAMES, a
constant: the earliest Pick label of the 77 right-arm trials (123 frames,
0.6 s), so it lies before Pick in every labelled trial. Its effect is measured
on the right arms (--right-arm-check; result in notes/decision.md §17). Once
`data/phase_indices/left_phase_indices.json` exists with every frame filled,
rerunning this command uses the labels instead (column `rest_source`).
Nothing computed with the provisional window is an analysis result.

Acceptance (rule fixed before the first left-arm run): the trial is solved
(status ok), its marker RMS is within the right-arm cohort's per-trial range
for its group (max over output/ik4/ik_report.csv: healthy 7.47, stroke 6.77 mm),
and the elbow is never at the 150 deg limit. Outside that the trial is flagged
`accept = False` with the reason; it is kept in the report, not repaired. The
verdict is `acceptance = provisional` until the trial's rest window comes from
its label: the provisional window itself raises the right arms' marker RMS by
0.7 mm on average (max 2.4 mm), so it biases towards rejection.
"""
import argparse
import json
import os
from collections import defaultdict

import numpy as np
import pandas as pd

from myohemi.data.audit import COHORT_EXCLUDED, in_cohort, list_trials, read_raw, subject_of
from myohemi.data.mirror import left_arm_trials, load_mirrored, trial_name
from myohemi.data.preprocess import (assign_acromion_by_position, assign_forearm_by_position,
                                     rebuild_marker)
from myohemi.kinematics import ik
from myohemi.kinematics.landmark_angles import subject_gh, trial_angles
from myohemi.utils.config import get_path, get_project_root

PROVISIONAL_REST_FRAMES = 123        # earliest right-arm Pick label (05_12_5)
LEFT_LABELS = os.path.join(get_project_root(), "data", "phase_indices", "left_phase_indices.json")
OUT = os.path.join(get_path("output_dir"), "ik4_left")


def left_labels():
    """{trial.csv: [pick, drink, place]} for left trials whose three frames are all filled."""
    if not os.path.exists(LEFT_LABELS):
        return {}
    with open(LEFT_LABELS) as f:
        raw = json.load(f)
    return {k: v for k, v in raw.items()
            if not k.startswith("_") and isinstance(v, list) and len(v) == 3
            and all(isinstance(x, int) for x in v)}


def right_acceptance():
    """Per-trial marker-RMS ceiling = the worst trial of the right-arm cohort (output/ik4)."""
    R = pd.read_csv(os.path.join(get_path("output_dir"), "ik4", "ik_report.csv"))
    R = R[R.status == "ok"]
    return {g: float(R[R.group == g].rms_all_mm.max()) for g in ("healthy", "stroke")}


def _prepare(M):
    assign_acromion_by_position(M)
    assign_forearm_by_position(M)
    return M


def run_subjects(by_subject, out_dir, rest_of, with_angles=True, report_extra=None):
    """IK (+ stage-3 angles) for {(group, subject): {trial: markers}} -> report DataFrame.

    rest_of(trial, n_frames) -> (rest_mask, rest_source). Mirrors ik.run's loop.
    """
    rows = []
    for (g, s), trials in sorted(by_subject.items()):
        rests, sources = [], {}
        for t, M in trials.items():
            rest, src = rest_of(t, len(M["WRA"]))
            rests.append(rest)
            sources[t] = src
        try:
            ghs, _ = subject_gh(list(trials.values()))
            _, kin, info = ik.calibrate(trials, ghs, rests)
        except ValueError as e:
            rows.append(dict(group=g, subject=s, status=f"skipped: {e}"))
            continue
        for (t, M), gh, rest in zip(trials.items(), ghs, rests):
            x0 = ik.rest_pose(kin, M, rest)
            A, res = ik.track(kin, M, rest, x0)
            d = os.path.join(out_dir, g)
            os.makedirs(d, exist_ok=True)
            A.round(4).to_csv(os.path.join(d, t + ".csv"), index_label="frame")
            row = dict(group=g, subject=s, trial=t, status="ok", frames=len(A),
                       rest_frames=int(rest.sum()), rest_source=sources[t],
                       s_upper=round(info["s_upper"], 4), s_fore=round(info["s_fore"], 4),
                       calib_anat_rms_mm=round(info["calib_anat_rms_mm"], 1),
                       rms_all_mm=round(float(np.sqrt(np.nanmean(res ** 2))), 2),
                       elbow_at_limit_pct=round(float((A.elbow_flexion > ik.ELBOW_MAX_DEG - 0.05).mean() * 100), 1))
            for i, mk in enumerate(ik.TRACKED):
                row[f"{mk}_mm"] = round(float(np.nanmedian(res[:, i])), 2)
            if with_angles:
                row["angles"] = _angles(M, gh, rest, os.path.join(out_dir, "angles", g, t + ".csv"))
            if report_extra:
                row.update(report_extra(g, s, t))
            rows.append(row)
            print(f"{t:9s} rms {row['rms_all_mm']:6.2f} mm  (s_upper {info['s_upper']:.3f}, "
                  f"s_fore {info['s_fore']:.3f}, rest {sources[t]})", flush=True)
    return pd.DataFrame(rows)


def _angles(M, gh, rest, path):
    """Stage-3 model-free angles, as landmark_angles.run (ELB_M rebuilt in every frame)."""
    M = dict(M)
    try:
        _, _, info = rebuild_marker(M)
    except ValueError as e:
        return f"skipped: {e}"
    M["ELB_M"] = info["pred"]
    A = trial_angles(M, gh, rest)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    A.round(4).to_csv(path, index=False)
    return "ok"


PAIRS_REZERO = {"trunk_forward_lean", "trunk_lateral_lean", "trunk_axial_rotation"}


def compare_with_stage3(report, out_dir, subset=False):
    """validate_ik's comparison (same pairs, same statistics) on this output -> validation.csv."""
    from myohemi.analysis.validate_ik import PAIRS
    rows = []
    for r in report[(report.status == "ok") & (report.angles == "ok")].itertuples():
        A = pd.read_csv(os.path.join(out_dir, r.group, r.trial + ".csv"))
        L = pd.read_csv(os.path.join(out_dir, "angles", r.group, r.trial + ".csv"))
        n, i0 = min(len(A), len(L)), int(r.rest_frames)
        for ik_c, lm_c in PAIRS:
            a, b = A[ik_c].values[:n].copy(), L[lm_c].values[:n]
            if ik_c in PAIRS_REZERO:
                a -= a[:i0].mean()
            dd = a - b
            rows.append(dict(group=r.group, subject=r.subject, trial=r.trial, ik=ik_c, landmark=lm_c,
                             r=np.corrcoef(a, b)[0, 1], offset=dd.mean(),
                             rms_diff_after_offset=np.sqrt(np.mean((dd - dd.mean()) ** 2)),
                             ik_range=np.ptp(a), landmark_range=np.ptp(b)))
    V = pd.DataFrame(rows)
    V.round(3).to_csv(os.path.join(out_dir, "validation_subset.csv" if subset else "validation.csv"), index=False)
    return V


def run_left(out_dir=OUT, subjects=None):
    labels = left_labels()

    def rest_of(t, n):
        rest = np.zeros(n, bool)
        if t + ".csv" in labels:
            rest[:labels[t + ".csv"][0]] = True
            return rest, "label"
        rest[:PROVISIONAL_REST_FRAMES] = True
        return rest, "provisional"

    by = defaultdict(dict)
    folder_of = {}
    for g, folder, p in left_arm_trials():
        s = subject_of(p)
        if subjects and s not in subjects:
            continue
        by[(g, s)][trial_name(p)] = _prepare(load_mirrored(p))
        folder_of[trial_name(p)] = folder
    extra = lambda g, s, t: dict(folder=folder_of[t], tested_limb="left",
                                 cohort_excluded=COHORT_EXCLUDED.get(s, ""))
    R = run_subjects(by, out_dir, rest_of, report_extra=extra)
    lim = right_acceptance()
    acc, why = [], []
    for r in R.itertuples():
        reasons = []
        if r.status != "ok":
            reasons.append(r.status)
        else:
            if r.rms_all_mm > lim[r.group]:
                reasons.append(f"marker RMS {r.rms_all_mm} > right-arm max {lim[r.group]:.2f} mm")
            if r.elbow_at_limit_pct > 0:
                reasons.append(f"elbow at 150 deg limit {r.elbow_at_limit_pct}% of frames")
        acc.append(not reasons)
        why.append("; ".join(reasons))
    R["accept"], R["reject_reason"] = acc, why
    # With the provisional rest window the right arms' marker RMS rises by 0.7 mm on
    # average (up to 2.4 mm; --right-arm-check), so a provisional verdict is not final.
    R["acceptance"] = np.where(R.get("rest_source", pd.Series(index=R.index, dtype=object)) == "label",
                               "final", "provisional (rest window not labelled)")
    os.makedirs(out_dir, exist_ok=True)
    R.to_csv(os.path.join(out_dir, "ik_report_subset.csv" if subjects else "ik_report.csv"), index=False)
    V = compare_with_stage3(R, out_dir, subset=bool(subjects))
    return R, V


def right_arm_check(out_dir):
    """Right-arm cohort IK twice, with the labelled rest and with the provisional window.

    Writes <out_dir>/{label,provisional}/ and provisional_vs_label*.csv. The labelled
    run must reproduce output/ik4/ik_report.csv (checked and reported).
    """
    ph = ik._phase()
    by = defaultdict(dict)
    for g, folder, p in list_trials():
        if in_cohort(folder, p):
            by[(g, subject_of(p))][trial_name(p)] = _prepare(read_raw(p))

    def labelled(t, n):
        rest = np.zeros(n, bool)
        rest[:ph[t + ".csv"][0]] = True
        return rest, "label"

    def provisional(t, n):
        rest = np.zeros(n, bool)
        rest[:PROVISIONAL_REST_FRAMES] = True
        return rest, "provisional"

    runs = {k: run_subjects(by, os.path.join(out_dir, k), f, with_angles=False)
            for k, f in (("label", labelled), ("provisional", provisional))}
    ref = pd.read_csv(os.path.join(get_path("output_dir"), "ik4", "ik_report.csv"))
    J = (runs["label"].merge(runs["provisional"], on=["group", "subject", "trial"], suffixes=("_label", "_prov"))
         .merge(ref[["group", "subject", "trial", "rms_all_mm"]].rename(columns={"rms_all_mm": "rms_all_mm_committed"}),
                on=["group", "subject", "trial"]))
    J["d_rms_mm"] = J.rms_all_mm_prov - J.rms_all_mm_label
    J["d_committed_mm"] = J.rms_all_mm_label - J.rms_all_mm_committed
    J[["group", "subject", "trial", "rms_all_mm_committed", "rms_all_mm_label", "rms_all_mm_prov", "d_rms_mm",
       "d_committed_mm", "s_upper_label", "s_upper_prov", "s_fore_label", "s_fore_prov"]].to_csv(
        os.path.join(out_dir, "provisional_vs_label.csv"), index=False)
    drows = []
    for r in J.itertuples():
        a = pd.read_csv(os.path.join(out_dir, "provisional", r.group, r.trial + ".csv"))
        b = pd.read_csv(os.path.join(out_dir, "label", r.group, r.trial + ".csv"))
        for c in ("shoulder_elv", "elv_angle", "shoulder_rot", "elbow_flexion", "pro_sup",
                  "trunk_forward_lean", "trunk_lateral_lean", "trunk_axial_rotation"):
            dd = (a[c] - b[c]).values
            drows.append(dict(trial=r.trial, group=r.group, subject=r.subject, coord=c,
                              max_abs_diff_deg=float(np.abs(dd).max()),
                              range_of_diff_deg=float(np.ptp(dd))))
    D = pd.DataFrame(drows)
    D.round(3).to_csv(os.path.join(out_dir, "provisional_vs_label_angles.csv"), index=False)
    return J, D


def summary(R, V):
    ok = R[R.status == "ok"]
    cohort = ok[ok.cohort_excluded == ""]
    print("\nper trial:")
    print(R[["group", "trial", "status", "rms_all_mm", "calib_anat_rms_mm", "elbow_at_limit_pct",
             "angles", "accept", "reject_reason"]].to_string(index=False))
    for name, T in (("all 30", ok), ("replication cohort (S6, S18 excluded)", cohort)):
        sm = T.groupby(["group", "subject"]).rms_all_mm.mean().groupby("group")
        print(f"\nmarker RMS, subject means ({name}):")
        print(sm.agg(["mean", "min", "max", "count"]).round(2).to_string())
    if len(V):
        S = (V.groupby(["ik", "group", "subject"])[["r", "offset", "rms_diff_after_offset"]].median()
             .groupby(level=[0, 1]).median())
        print("\nIK vs stage 3, median over subjects of per-subject medians:")
        print(S.round(2).to_string())


def main(argv=None):
    ap = argparse.ArgumentParser(description="Stage 4 IK on the mirrored left-arm trials")
    ap.add_argument("--out", default=OUT)
    ap.add_argument("--subjects", nargs="+", default=None)
    ap.add_argument("--right-arm-check", action="store_true",
                    help="run the right-arm cohort with the provisional rest window -> <out>/right_arm_check/")
    a = ap.parse_args(argv)
    if a.right_arm_check:
        J, D = right_arm_check(os.path.join(a.out, "right_arm_check"))
        print("labelled run vs committed output/ik4 (mm):", J.d_committed_mm.abs().max())
        print("provisional - labelled marker RMS (mm):")
        print(J.d_rms_mm.describe().round(3).to_string())
        print("per-trial max |provisional - labelled| (deg) and range of the difference (deg):")
        print(D.groupby("coord")[["max_abs_diff_deg", "range_of_diff_deg"]].describe().round(2).to_string())
        return
    R, V = run_left(a.out, set(a.subjects) if a.subjects else None)
    summary(R, V)


if __name__ == "__main__":
    main()
