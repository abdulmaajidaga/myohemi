"""Specification-curve figure (review R3 T1): the stroke model - healthy model difference at the sip for every
analysed specification, sorted by the shoulder difference, with the measured difference and an indicator
panel of the choices that differ from the core model.

    python -m myohemi.viz.spec_curve_fig     # reads output/paper/specification_curve.csv
                                             # -> paper/v2/figures/fig9_specification_curve.{pdf,png}
"""
from __future__ import annotations

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from myohemi.analysis.specification_curve import CORE
from myohemi.viz.paper_figs import GREY, INK, MM, OUT, STROKE, WIDTH, save

PANELS = (("shoulder_elv", "shoulder elevation\n(deg)"), ("wrist_up_mm", "wrist height\n(mm)"),
          ("trunk_lateral", "lateral lean\n(deg)"))
# indicator rows: (column, non-core level, label)
ROWS = (("axis", "anterior", "synergy axis: anterior"),
        ("target", 0.41, "synergy target: excess 0.41"), ("target", 0.77, "synergy target: 0.77 (CI)"),
        ("target", 0.94, "synergy target: 0.94 (CI)"), ("weakness", "mccrea", "weakness: McCrea"),
        ("neck", 0.0, "neck held 0°"), ("neck", 10.0, "neck held +10°"), ("wrist", "locked", "wrist locked"),
        ("hsyn", "synergy", "healthy model: synergy"), ("drink", "wrist", "Drink: measured wrist"),
        ("rim", 50.0, "rim 50 mm"))


def _eq(series, v):
    s = series.astype(str)
    return s == str(v)


def main():
    O = pd.read_csv(os.path.join(OUT, "paper", "specification_curve.csv"))
    O = O.sort_values("diff_shoulder_elv").reset_index(drop=True)
    x = np.arange(len(O))
    core = O.is_core.astype(bool).to_numpy()
    failed = ((O.fail_stroke > 0) | (O.fail_healthy > 0)).to_numpy()     # kept in the mean, drawn hollow
    heights = [1.0, 1.0, 1.0, 1.35]
    fig, axes = plt.subplots(4, 1, figsize=(WIDTH, 150 * MM), sharex=True,
                             gridspec_kw=dict(height_ratios=heights, hspace=0.12))
    for ax, (k, ylab) in zip(axes, PANELS):
        y, lo, hi = O[f"diff_{k}"], O[f"diff_{k}_ci_lo"], O[f"diff_{k}_ci_hi"]
        # with the measured wrist as the Drink target, wrist height is an input, not a prediction: not drawn
        pred = ~((k == "wrist_up_mm") & _eq(O.drink, "wrist")).to_numpy()
        ax.vlines(x[pred], lo[pred], hi[pred], color=GREY, lw=0.5, zorder=1)
        ax.scatter(x[~core & pred & ~failed], y[~core & pred & ~failed], s=6, color=INK, lw=0, zorder=2)
        ax.scatter(x[~core & pred & failed], y[~core & pred & failed], s=7, facecolors="white", edgecolors=INK,
                   lw=0.5, zorder=2)
        ax.scatter(x[core], y[core], s=22, marker="D", color=STROKE, lw=0, zorder=3)
        m = O[f"meas_diff_{k}"].iloc[0]
        ax.axhline(m, color=INK, lw=0.8, ls="--", zorder=0)
        ax.axhline(0, color=GREY, lw=0.5, zorder=0)
        ax.text(1.0, m, f" measured {m:+.1f}".replace("-", "−"), transform=ax.get_yaxis_transform(),
                va="center", ha="left", fontsize=7, color=INK)
        ax.set_ylabel(ylab)
    ax = axes[-1]
    for r, (col, lv, label) in enumerate(ROWS):
        on = _eq(O[col], lv).to_numpy()
        ax.scatter(x[on], np.full(on.sum(), r), s=5, marker="s", color=INK, lw=0)
        ax.scatter(x[on & core], np.full((on & core).sum(), r), s=5, marker="s", color=STROKE, lw=0)
    ax.set_yticks(range(len(ROWS)), [r[2] for r in ROWS])
    ax.set_ylim(len(ROWS) - 0.5, -0.5)
    ax.tick_params(axis="y", length=0)
    ax.spines["left"].set_visible(False)
    ax.set_xlabel(f"specification ({len(O)}; sorted by the shoulder difference; core model: diamond; "
                  f"hollow: a failed solve)")
    ax.set_xlim(-1, len(O))
    axes[0].set_title("Stroke model − healthy model at the sip (subject means; bars: 95% bootstrap CI)",
                      loc="left")
    fig.subplots_adjust(left=0.24, right=0.86, top=0.95, bottom=0.08)
    save(fig, "fig9_specification_curve")
    assert core.sum() == 1, "exactly one core specification expected"
    print("core rank in shoulder order:", int(np.flatnonzero(core)[0]) + 1, "of", len(O),
          "| core", CORE)


if __name__ == "__main__":
    main()
