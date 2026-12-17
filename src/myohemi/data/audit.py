"""
Stage 1 — data audit. Describes what is in data/kinematic/ before any processing.

    python -m myohemi.data.audit            # -> output/audit/

Covers every raw trial, including the set-aside subfolders. Nothing here
filters, fills or transforms the data; it only measures it.

Writes:
  trials.csv   one row per trial: group, folder, subject, frames, duration,
               marker set, dominant/tested-limb labels from the folder name
  gaps.csv     one row per trial x marker: % frames missing, gap count,
               longest gap, missing at start/end
  plate.csv    chest-plate (CS_1-4) geometry at rest, per included trial
  noise.csv    residual analysis: RMS(raw - low-passed) per cutoff
  summary.md   the headline numbers
"""
import argparse
import glob
import os
import re

import numpy as np
import pandas as pd
from scipy.signal import butter, filtfilt

from myohemi.utils.config import get_path

FS = 200.0

# Lab frame (Vicon Nexus default, verified 2026-11-18): Z is UP, X runs from the
# subject's right to left, Y points posterior. Evidence over 76 trials: the
# chest plate's CS_1->CS_2 edge (vertical in the protocol's Figure 3) is 0.91
# along Z, CS_1->CS_4 is 0.99 along X, and the table-to-mouth hand movement is
# 0.80 along Z. (Everything before this was written assuming Y up.)
UP = np.array([0.0, 0.0, 1.0])
ANTERIOR = np.array([0.0, -1.0, 0.0])   # hand rests on the table at lower Y than the shoulder
LEFT = np.array([1.0, 0.0, 0.0])        # subject's right -> left
CORE_MARKERS = ["WRA", "WRB", "ELB_L", "ELB_M", "SA_1", "SA_2", "SA_3",
                "CS_1", "CS_2", "CS_3", "CS_4",
                "H_1", "H_2", "H_3", "H_4", "H_5", "H_6",
                "RU_1", "RU_2", "RU_3", "RU_4"]
CUTOFFS_HZ = [1, 2, 4, 6, 8, 10, 15, 20, 30]


def read_raw(path):
    """Raw MHH CSV -> {marker: (n, 3) array in mm}. No filling, no filtering."""
    with open(path) as f:
        names = f.readline().rstrip("\n").split(",")
    cur, filled = None, []
    for n in names:
        cur = n.strip() or cur
        filled.append(cur)
    data = pd.read_csv(path, header=None, skiprows=2).apply(pd.to_numeric, errors="coerce").values
    return {filled[i]: data[:, i:i + 3].astype(float) for i in range(0, len(filled) - 2, 3)}


# Subjects left out of the cohort although their trials are in the top-level
# folders (decision 2026-11-19, notes/decision.md). Ages from the dataset's
# Patients_details_MHH_extended.docx (age at stroke = age - time since stroke).
COHORT_EXCLUDED = {
    "S5": "stroke at age 4.7 (childhood stroke): a developing brain reorganises unlike an adult's",
    "S14": "perinatal stroke (time since stroke = age, 56 y): a developing brain reorganises unlike an adult's",
    # Left-arm (set-aside) patients, same rule (decision.md §17); listed so the
    # mirrored replication cohort applies it. Not top-level, so in_cohort() is unchanged.
    "S6": "perinatal stroke (time since stroke 41.8 y = age 41.8 y): a developing brain reorganises unlike an adult's",
    "S18": "perinatal stroke (time since stroke 25.9 y = age 25.9 y): a developing brain reorganises unlike an adult's",
}


def subject_of(path):
    return os.path.basename(path).split("_")[0]


def in_cohort(folder, path):
    """Top-level trials (right arms, not set aside) of subjects not in COHORT_EXCLUDED."""
    return folder == "" and subject_of(path) not in COHORT_EXCLUDED


def list_trials():
    """Every raw CSV under data/kinematic/{healthy,stroke}, except derived processed/."""
    out = []
    for g in ("healthy", "stroke"):
        root = os.path.dirname(get_path(f"data_{g}") + "/")
        for p in sorted(glob.glob(os.path.join(root, "**", "*.csv"), recursive=True)):
            rel = os.path.relpath(p, root)
            folder = os.path.dirname(rel)
            if folder.split(os.sep)[0] == "processed":
                continue
            out.append((g, folder, p))
    return out


def limb_labels(folder):
    """'dl = right, tl = left' style folder names -> (dominant, tested) or (None, None)."""
    dl = re.search(r"dl\s*=\s*(left|right)", folder)
    tl = re.search(r"tl\s*=\s*(left|right)", folder)
    return (dl.group(1) if dl else None), (tl.group(1) if tl else None)


def gap_runs(missing):
    runs, n = [], 0
    for v in missing:
        if v:
            n += 1
        elif n:
            runs.append(n)
            n = 0
    if n:
        runs.append(n)
    return runs


def anterior_axis(M):
    """Horizontal anterior unit vector: reverse of the wrist's largest horizontal
    excursion from rest (that excursion is the cup coming to the mouth)."""
    w = np.nanmean([M["WRA"], M["WRB"]], axis=0)
    exc = np.linalg.norm((w - w[0])[:, :2], axis=1)
    a = w[0] - w[int(np.nanargmax(exc))]
    a[2] = 0.0
    return a / np.linalg.norm(a)


def audit(out_dir):
    os.makedirs(out_dir, exist_ok=True)
    trials, gaps, plate, noise = [], [], [], []
    for group, folder, path in list_trials():
        trial = os.path.splitext(os.path.basename(path))[0]
        M = read_raw(path)
        n = len(next(iter(M.values())))
        dl, tl = limb_labels(folder)
        trials.append(dict(group=group, folder=folder or ".", included=(folder == ""),
                           subject=trial.split("_")[0], trial=trial, frames=n,
                           duration_s=round(n / FS, 2), dominant_limb=dl, tested_limb=tl,
                           n_markers=len(M), extra_markers=" ".join(sorted(set(M) - set(CORE_MARKERS)))))
        for m in CORE_MARKERS:
            if m not in M:
                gaps.append(dict(group=group, trial=trial, included=(folder == ""), marker=m,
                                 missing_pct=100.0, n_gaps=1, longest_gap_s=n / FS,
                                 missing_at_start=True, missing_at_end=True))
                continue
            miss = np.isnan(M[m]).any(axis=1)
            runs = gap_runs(miss)
            gaps.append(dict(group=group, trial=trial, included=(folder == ""), marker=m,
                             missing_pct=round(100 * miss.mean(), 2), n_gaps=len(runs),
                             longest_gap_s=round(max(runs) / FS if runs else 0.0, 3),
                             missing_at_start=bool(miss[0]), missing_at_end=bool(miss[-1])))
        if folder != "" or any(np.isnan(M[m]).all() for m in ("CS_1", "CS_2", "CS_3", "CS_4")):
            continue
        # Chest plate at rest (first 0.25 s), in an anatomical-ish lab frame.
        cs = np.stack([M[f"CS_{i}"] for i in (1, 2, 3, 4)], axis=1)[:50].mean(axis=0)
        sa = np.mean([M[f"SA_{i}"] for i in (1, 2, 3)], axis=0)[:50].mean(axis=0)
        ant, up, lat = ANTERIOR, UP, LEFT
        hand_in_front = bool((np.nanmean([M["WRA"], M["WRB"]], axis=0)[:50].mean(axis=0) - sa) @ ant > 0)
        c = cs.mean(axis=0)
        _, S, Vt = np.linalg.svd(cs - c)
        nrm, off = Vt[-1], c - sa
        plate.append(dict(group=group, trial=trial,
                          normal_up=round(abs(nrm @ up), 3), normal_anterior=round(abs(nrm @ ant), 3),
                          normal_lateral=round(abs(nrm @ lat), 3),
                          below_acromion_mm=round(-off @ up, 1), anterior_of_acromion_mm=round(off @ ant, 1),
                          left_of_acromion_mm=round(off @ lat, 1), hand_in_front_at_rest=hand_in_front,
                          out_of_plane_rms_mm=round(S[2] / 2, 2)))
        for m in ("WRA", "ELB_L", "SA_1", "CS_1", "H_1", "RU_1"):
            x = M[m]
            if np.isnan(x).any():
                continue
            row = dict(group=group, trial=trial, marker=m)
            for fc in CUTOFFS_HZ:
                row[f"rms_mm_{fc}Hz"] = float(np.sqrt(np.mean((x - filtfilt(*butter(4, fc / (FS / 2)), x, axis=0)) ** 2)))
            noise.append(row)

    T, G, Pl, N = map(pd.DataFrame, (trials, gaps, plate, noise))
    T.to_csv(os.path.join(out_dir, "trials.csv"), index=False)
    G.to_csv(os.path.join(out_dir, "gaps.csv"), index=False)
    Pl.to_csv(os.path.join(out_dir, "plate.csv"), index=False)
    N.round(4).to_csv(os.path.join(out_dir, "noise.csv"), index=False)
    md = summarise(T, G, Pl, N)
    with open(os.path.join(out_dir, "summary.md"), "w") as f:
        f.write(md)
    return md


def summarise(T, G, Pl, N):
    L = ["# Data audit", "",
         "Lab frame: **Z up**, X subject right -> left, Y posterior (Vicon default; "
         "see UP in audit.py for the evidence).", ""]
    L.append("## Cohort")
    L.append("")
    L.append("| group | folder | trials | subjects |")
    L.append("|---|---|---|---|")
    for (g, fo), d in T.groupby(["group", "folder"]):
        L.append(f"| {g} | `{fo}` | {len(d)} | {d.subject.nunique()} ({', '.join(sorted(d.subject.unique()))}) |")
    for g in ("healthy", "stroke"):
        inc = set(T[(T.group == g) & T.included].subject)
        allsub = set(T[T.group == g].subject)
        L.append(f"\n{g}: {len(inc)} subjects in the top-level (included) trials, "
                 f"{len(allsub)} across all folders; only in set-aside folders: "
                 f"{', '.join(sorted(allsub - inc)) or 'none'}.")
    L.append(f"\nDuration (included): {T[T.included].duration_s.min():.1f}-{T[T.included].duration_s.max():.1f} s. "
             f"Extra markers: " + (", ".join(f"{r.trial} ({r.extra_markers})" for r in T.itertuples() if r.extra_markers) or "none") + ".")
    L += ["", "## Missing data (included trials)", ""]
    gi = G[G.included]
    bad = gi[gi.missing_pct > 0]
    L.append(f"Markers with any gap: {', '.join(sorted(bad.marker.unique())) or 'none'}. "
             f"All other markers are complete in every included trial.")
    for m, d in gi.groupby("marker"):
        if (d.missing_pct > 0).any():
            L.append(f"\n- `{m}`: gaps in {(d.missing_pct > 0).sum()}/{len(d)} trials; "
                     f"{d.missing_pct.mean():.1f}% of frames on average (max {d.missing_pct.max():.1f}%); "
                     f"longest gap {d.longest_gap_s.max():.2f} s; missing in the first frame in "
                     f"{d.missing_at_start.sum()} trials; entirely missing in {(d.missing_pct >= 100).sum()}.")
    L += ["", "## Chest plate (CS_1-4) at rest, included trials", ""]
    L.append(f"Hand in front of the acromion at rest (checks anterior = -Y): "
             f"{int(Pl.hand_in_front_at_rest.sum())}/{len(Pl)} trials.")
    for c in ["normal_up", "normal_anterior", "normal_lateral", "below_acromion_mm",
              "anterior_of_acromion_mm", "left_of_acromion_mm", "out_of_plane_rms_mm"]:
        L.append(f"- {c}: mean {Pl[c].mean():.2f} (range {Pl[c].min():.2f} to {Pl[c].max():.2f})")
    L += ["", "## Noise (residual analysis, 4th-order Butterworth, zero-lag)", "",
          "RMS(raw - filtered), mm, mean over markers and trials:", "",
          "| cutoff | " + " | ".join(f"{c} Hz" for c in CUTOFFS_HZ) + " |",
          "|---|" + "---|" * len(CUTOFFS_HZ),
          "| RMS mm | " + " | ".join(f"{N[f'rms_mm_{c}Hz'].mean():.3f}" for c in CUTOFFS_HZ) + " |", ""]
    return "\n".join(L) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description="Stage 1 data audit")
    ap.add_argument("--out", default=os.path.join(get_path("output_dir"), "audit"))
    print(audit(ap.parse_args(argv).out))


if __name__ == "__main__":
    main()
