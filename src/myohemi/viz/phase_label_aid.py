"""
Labelling aid for the left-arm trials: one PNG per trial for a human to read
the Pick / Drink / Place frames from (decision.md §17; docs/LEFT_ARM_LABELLING.md).

    python -m myohemi.viz.phase_label_aid                 # -> output/ik4_left/label_aid/*.png + the JSON template
    python -m myohemi.viz.phase_label_aid --reference     # labelled right-arm trials, labels drawn, for comparison
                                                          #    -> output/ik4_left/label_aid/reference/

Panels against frame number (200 Hz), sharing one frame axis with a tick every
50 frames and a grid every 10: wrist speed, wrist height and elbow flexion
(IK, output/ik4_left). No glass panel: the `Cylinder_1/2` glass markers are
empty (all NaN) or absent in every left-arm trial.

This module only draws measured signals. It marks no candidate frame and
detects nothing: the labels are a human decision (§17 forbids algorithmic
labels for the analysis). The template it writes has every frame null.
"""
import argparse
import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.ticker import MultipleLocator  # noqa: E402

from myohemi.data.audit import COHORT_EXCLUDED, in_cohort, list_trials, read_raw, subject_of  # noqa: E402
from myohemi.data.mirror import left_arm_trials, load_mirrored, trial_name  # noqa: E402
from myohemi.utils.config import get_path, get_project_root  # noqa: E402

FS = 200.0
INK, INK2, SERIES = "#191919", "#666666", "#257de0"       # dataviz reference palette, light mode
TEMPLATE = os.path.join(get_project_root(), "data", "phase_indices", "left_phase_indices.TEMPLATE.json")
OUT = os.path.join(get_path("output_dir"), "ik4_left", "label_aid")
REFERENCE_TRIALS = ["03_12_2", "08_12_2", "16_12_1", "S1_12_3", "S11_12_3", "S16_12_1"]


def signals(M, ik_csv=None):
    """Per-frame measured signals: wrist speed (mm/s), wrist height (mm), elbow (deg)."""
    w = 0.5 * (M["WRA"] + M["WRB"])
    speed = np.linalg.norm(np.gradient(w, axis=0), axis=1) * FS
    elbow = None
    if ik_csv and os.path.exists(ik_csv):
        elbow = pd.read_csv(ik_csv).elbow_flexion.values
    return dict(speed=speed, wrist_z=w[:, 2], elbow=elbow)


def plot_trial(name, S, path, title_extra="", labels=None):
    n = len(S["speed"])
    panels = [("wrist speed (mm/s)", S["speed"], "WRA/WRB midpoint"),
              ("wrist height (mm)", S["wrist_z"], "lab Z (up)"),
              ("elbow flexion (deg)", S["elbow"], "IK, 0 = straight")]
    fig, axes = plt.subplots(len(panels), 1, sharex=True, figsize=(max(14, n / 90), 8), dpi=110)
    for ax, (ylab, y, note) in zip(axes, panels):
        if y is None:
            ax.text(0.5, 0.5, "IK output not found",
                    transform=ax.transAxes, ha="center", va="center", color=INK2)
            ax.set_yticks([])
        else:
            ax.plot(np.arange(len(y)), y, color=SERIES, lw=1.5)
        ax.set_ylabel(ylab, color=INK)
        ax.text(1.0, 1.02, note, transform=ax.transAxes, ha="right", va="bottom", fontsize=8, color=INK2)
        ax.xaxis.set_major_locator(MultipleLocator(50))
        ax.xaxis.set_minor_locator(MultipleLocator(10))
        ax.grid(which="major", axis="x", color="#cccccc", lw=0.8)
        ax.grid(which="minor", axis="x", color="#eeeeee", lw=0.5)
        ax.grid(which="major", axis="y", color="#eeeeee", lw=0.5)
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
        ax.tick_params(colors=INK2, labelsize=8)
        ax.tick_params(axis="x", labelbottom=True, rotation=90)
        if labels:
            for lab, f in zip(("Pick", "Drink", "Place"), labels):
                ax.axvline(f, color=INK2, ls="--", lw=1)
                if ax is axes[0]:
                    ax.text(f, 1.0, f" {lab} {f}", transform=ax.get_xaxis_transform(),
                            va="bottom", fontsize=9, color=INK)
    axes[-1].set_xlim(0, n - 1)
    axes[-1].set_xlabel("frame (200 Hz; frame index = row in the CSV after the 2 header lines, from 0)", color=INK)
    fig.suptitle(f"{name}  ({n} frames, {n / FS:.1f} s){title_extra}", color=INK, x=0.01, ha="left")
    fig.tight_layout()
    os.makedirs(os.path.dirname(path), exist_ok=True)
    fig.savefig(path)
    plt.close(fig)


def write_template(path=TEMPLATE):
    """Template {trial.csv: [null, null, null]} for the 30 left trials (the template only; the filled copy is left_phase_indices.json)."""
    trials = {}
    for g, folder, p in left_arm_trials():
        trials[os.path.basename(p)] = [None, None, None]
    doc = {"_README": "Pick, Drink, Place frame per trial (0-based frame index, 200 Hz), filled by hand "
                      "following docs/LEFT_ARM_LABELLING.md. Copy to left_phase_indices.json before filling; "
                      "keep this template all-null.",
           "_excluded_from_cohort": {s: COHORT_EXCLUDED[s] for s in ("S6", "S18")},
           **trials}
    with open(path, "w") as f:
        json.dump(doc, f, indent=4)
        f.write("\n")
    return path


def run_left(ik_dir, out_dir=OUT):
    for g, folder, p in left_arm_trials():
        t = trial_name(p)
        S = signals(load_mirrored(p), os.path.join(ik_dir, g, t + ".csv"))
        ex = " - excluded from cohort (perinatal stroke)" if subject_of(p) in COHORT_EXCLUDED else ""
        plot_trial(t, S, os.path.join(out_dir, t + ".png"), f"  {g}, left arm (mirrored){ex}")
    print("template:", write_template())


def run_reference(ik_dir, out_dir=os.path.join(OUT, "reference")):
    ph = {}
    for g in ("healthy", "stroke"):
        with open(get_path(f"phase_indices_{g}")) as f:
            ph.update(json.load(f))
    for g, folder, p in list_trials():
        t = trial_name(p)
        if t in REFERENCE_TRIALS and in_cohort(folder, p):
            S = signals(read_raw(p), os.path.join(ik_dir, g, t + ".csv"))
            plot_trial(t, S, os.path.join(out_dir, t + ".png"), f"  {g}, right arm, existing labels",
                       labels=ph[t + ".csv"])


def main(argv=None):
    ap = argparse.ArgumentParser(description="Labelling aid for the left-arm trials")
    ap.add_argument("--reference", action="store_true", help="labelled right-arm trials instead")
    ap.add_argument("--ik-dir", default=None,
                    help="IK per-frame output (default output/ik4_left; output/ik4 with --reference)")
    a = ap.parse_args(argv)
    out = get_path("output_dir")
    if a.reference:
        run_reference(a.ik_dir or os.path.join(out, "ik4"))
    else:
        run_left(a.ik_dir or os.path.join(out, "ik4_left"))


if __name__ == "__main__":
    main()
