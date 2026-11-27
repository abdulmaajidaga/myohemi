"""
Neck parameters for the seated model, derived from two open datasets (decision.md 13).

    python -m myohemi.analysis.neck_parameters      # prints the constants, saves the figure

1. **Passive moment-angle and range of motion**: Liu, Quarrington, Robertson, Sandoz &
   Jones 2025 (Spine J, doi 10.1016/j.spinee.2025.08.331), figshare data: 80
   participants aged 20-79, one xlsx each (``paths.neck_stiffness``), sheets
   ``FlexionPassive1-3`` / ``ExtensionPassive1-3``: head-torso angle (deg) and applied
   moment. The figshare text says "Nm/degree"; the column headers say Nm and the
   values are moments (Nm). Protocol (Liu et al. 2024, Ann Biomed Eng, PMC11247060):
   side-lying, the head on a sled sliding on a horizontal acrylic plate (gravity
   normal to the motion, so the head's weight is not in the moment), pulled by the
   researcher at 8 +- 2 deg/s, agonist EMG kept below a passive threshold. The sled's
   friction (2.4 +- 0.6 N at a 0.35-0.5 m moment arm, ~1 Nm) is in the moment: every
   curve starts above zero (median 0.81 Nm flexion, 0.41 Nm extension). Dynamic
   friction is roughly constant, so each trial's moment is taken relative to its
   value at 0 deg. Per participant the trials are averaged on a 2 deg grid; the
   median over participants (only where at least half reach that angle) is fitted
   with the trunk's form M = (a/b)(exp(b theta) - 1) (stiffness a exp(b theta)).
2. **Effort-equivalence ratio** sum F r / sum F r^2 (controller.effort, as for the
   trunk from MyoTorso): from the Vasavada/Mortensen 96-muscle neck model released by
   Abbott et al. (Mendeley 10.17632/jm5dhwwmyd.2, ``KinModels.mat``, full 8-level
   model, neutral posture): per-muscle peak force F and moment arms about each
   level's pitch. One neck hinge stands for the whole C0-C7 rotation, shared between
   levels as in Zhou et al. 2020 (J Biomech, PMC6938025, Table 2: in vivo maximal
   flexion-extension ROM per level, dual fluoroscopy, 8 women); a muscle's moment arm
   about the hinge is then sum_k c_k r_k (virtual work). C7-T1 (``pitch8``) is left
   out: in this release its coordinate turns the head only 0.099 rad per rad (frame
   Jacobian), so its moment arms are not per unit of head rotation like the others'.
   The extensor ratio barely depends on the distribution (29.8 1/m uniform or Zhou).
"""
from __future__ import annotations

import glob
import os
import warnings

import numpy as np
import pandas as pd

from myohemi.utils.config import get_path

GRID = np.arange(0.0, 81.0, 2.0)                    # deg
# Zhou et al. 2020 Table 2, primary flexion-extension ROM (deg) at C0-C1 ... C6-C7
ZHOU_FE_ROM = (6.3, 13.7, 9.5, 14.9, 19.4, 17.1, 12.3)
_SHEET = {"flexion": "FlexionPassive", "extension": "ExtensionPassive"}


def passive_exp(theta_deg, a, b):
    return a / b * np.expm1(b * np.asarray(theta_deg, float))


def participant_curves(direction, min_age=40):
    """{participant: (age, curve on GRID relative to M(0), mean ROM deg)} for one direction."""
    out = {}
    for f in sorted(glob.glob(os.path.join(get_path("neck_stiffness"), "*", "*.xlsx"))):
        x = pd.read_excel(f, sheet_name=None)
        age = float(x["Sheet1"].iloc[0]["Age_years"])
        if age < min_age:
            continue
        curves, roms = [], []
        for k in (1, 2, 3):
            s = f"{_SHEET[direction]}{k}"
            if s not in x:                          # trials excluded by the authors are absent
                continue
            a, m = x[s].astype(float).values.T
            a = np.maximum.accumulate(a)
            curves.append(np.interp(GRID, a, m - m[0], right=np.nan))
            roms.append(a.max())
        if curves:
            with warnings.catch_warnings():         # all-NaN columns beyond this participant's ROM
                warnings.simplefilter("ignore", RuntimeWarning)
                mean = np.nanmean(curves, axis=0)
            out[os.path.basename(f)[:-5]] = (age, mean, float(np.mean(roms)))
    return out


def fit_passive(direction, min_age=40):
    """(a Nm/deg, b 1/deg), the median curve, and n participants."""
    from scipy.optimize import curve_fit
    C = np.array([c for _, c, _ in participant_curves(direction, min_age).values()])
    n = (~np.isnan(C)).sum(axis=0)
    med = np.nanmedian(C, axis=0)
    med[n < 0.5 * len(C)] = np.nan
    ok = ~np.isnan(med)
    (a, b), _ = curve_fit(passive_exp, GRID[ok], med[ok], p0=[0.02, 0.02])
    return (float(a), float(b)), med, len(C)


def passive_rom(direction, min_age=40):
    """Mean over participants of each one's mean passive ROM (deg)."""
    return float(np.mean([r for _, _, r in participant_curves(direction, min_age).values()]))


def _neck_model():
    import h5py
    f = h5py.File(get_path("neck_model"), "r")
    M = f["models"]
    txt = lambda r: "".join(chr(c) for c in f[r][()].ravel())
    names = [txt(r) for r in f[M["coord_names"][0, 0]][()].ravel()]
    R = f[M["R"][0, 0]][()]                          # (96 muscles, 24 coordinates), m
    F = f[M["Fa"][0, 0]][()].ravel()                 # N
    return R, F, names


def effort_ratios(levels=ZHOU_FE_ROM):
    """{"neck_extensor": sum F r / sum F r^2 (1/m), "neck_flexor": ...} about one neck hinge."""
    R, F, names = _neck_model()
    c = np.asarray(levels, float) / np.sum(levels)
    r = R[:, [names.index(f"pitch{k}") for k in range(1, 8)]] @ c   # + = extension
    out = {}
    for name, sign in (("neck_extensor", +1), ("neck_flexor", -1)):
        rr = sign * r
        S = rr > 0
        out[name] = float((F[S] * rr[S]).sum() / (F[S] * rr[S] ** 2).sum())
    return out


def main():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(1, 2, figsize=(11, 4.2))
    for i, d in enumerate(("flexion", "extension")):
        (a, b), med, n = fit_passive(d)
        print(f"{d}: a = {a:.4f} Nm/deg, b = {b:.4f} 1/deg (n = {n}, age >= 40); "
              f"passive ROM {passive_rom(d):.1f} deg")
        for _, c, _ in participant_curves(d).values():
            ax[i].plot(GRID, c, color="C0", alpha=0.12, lw=0.8)
        ax[i].plot(GRID, med, color="C0", lw=2, label=f"median, 40-79 y (n={n})")
        ok = ~np.isnan(med)
        ax[i].plot(GRID[ok], passive_exp(GRID[ok], a, b), "--", color="C3", label=f"fit a={a:.4f}, b={b:.4f}")
        ax[i].set(title=f"Passive neck {d}, M - M(0) (Liu et al. 2025)", xlabel="head-torso angle (deg)",
                  ylabel="moment (Nm)", ylim=(-0.5, 5))
        ax[i].legend(fontsize=8)
        ax[i].grid(alpha=0.3)
    plt.tight_layout()
    out = os.path.join(get_path("output_dir"), "renders", "neck_passive_liu2025.png")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    plt.savefig(out, dpi=130)
    print("effort ratios (1/m):", {k: round(v, 2) for k, v in effort_ratios().items()})
    print("  uniform levels:   ", {k: round(v, 2) for k, v in effort_ratios((1,) * 7).items()})


if __name__ == "__main__":
    main()
