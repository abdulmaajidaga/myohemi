"""Figures and tables for the paper draft (paper/v2), from committed outputs only.

Every value plotted or tabulated is read from a file under output/ (no number is retyped); model
constants shown in the schematic are imported from the code that uses them. Nothing is solved here
except Fig 2, which only renders stored postures (no optimisation).

    MUJOCO_GL=osmesa OMP_NUM_THREADS=1 python -m myohemi.viz.paper_figs            # everything
    python -m myohemi.viz.paper_figs --only fig4                                    # one item
    python -m myohemi.viz.paper_figs --table output/posture/full_model_drivecap.csv # other full-model table

Writes paper/v2/figures/<name>.{pdf,png} (PNG 300 dpi), paper/v2/tables/<name>.tex (booktabs) and
paper/v2/numbers.md (every quotable number with its file, filter and the source file's commit).

The full-model table (default output/posture/full_model.csv) feeds Fig 3, Fig 4 and Table 2; Fig 4 /
Table 2 read the subject-level statistics from output/paper/<stats>, which
`python -m myohemi.analysis.paper_stats --table <same table> --out <stats>` writes. --table switches both:
the stats file is paper_stats.csv for the default table and paper_stats_<table stem>.csv otherwise.
"""
from __future__ import annotations

import argparse
import os
import re
import subprocess

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch  # noqa: E402
from scipy.stats import spearmanr  # noqa: E402

from myohemi.utils.config import get_path, get_project_root  # noqa: E402

ROOT = get_project_root()
OUT = get_path("output_dir")
FIG_DIR = os.path.join(ROOT, "paper", "v2", "figures")
TAB_DIR = os.path.join(ROOT, "paper", "v2", "tables")
NUMBERS = os.path.join(ROOT, "paper", "v2", "numbers.md")
DEFAULT_TABLE = os.path.join(OUT, "posture", "full_model.csv")

MM = 1 / 25.4
SINGLE, DOUBLE = 85 * MM, 175 * MM
# Okabe-Ito (colour-blind safe; checked with the dataviz validator: CVD dE >= 11 between these three)
HEALTHY, STROKE, GREEN, GREY, INK = "#0072B2", "#D55E00", "#009E73", "#7a7a7a", "#222222"

plt.rcParams.update({
    "font.size": 8, "axes.titlesize": 8, "axes.labelsize": 8, "xtick.labelsize": 7, "ytick.labelsize": 7,
    "legend.fontsize": 7, "font.family": "DejaVu Sans", "axes.spines.top": False, "axes.spines.right": False,
    "axes.linewidth": 0.6, "xtick.major.width": 0.6, "ytick.major.width": 0.6, "lines.linewidth": 1.0,
    "pdf.fonttype": 42, "ps.fonttype": 42, "savefig.dpi": 300, "legend.frameon": False,
})

LABEL = {
    "shoulder_elv": "shoulder elevation", "elv_angle": "plane of elevation", "shoulder_rot": "shoulder rotation",
    "elbow_flexion": "elbow flexion", "pro_sup": "pronation-supination", "trunk_forward": "trunk forward lean",
    "trunk_lateral": "trunk lateral lean", "trunk_axial": "trunk axial rotation", "neck_flexion": "neck flexion",
    "wrist_up_mm": "wrist height", "wrist_forward_mm": "wrist forward", "wrist_medial_mm": "wrist medial",
    "trunk_displacement_mm": "trunk displacement",
}


def unit(k):
    return "mm" if k.endswith("_mm") else "deg"


def lab(k):
    return f"{LABEL.get(k, k)} ({unit(k)})"


def rel(p):
    return os.path.relpath(p, ROOT)


def commit_of(path):
    r = subprocess.run(["git", "log", "-1", "--format=%h", "--", rel(path)], cwd=ROOT, capture_output=True, text=True)
    h = r.stdout.strip()
    dirty = subprocess.run(["git", "status", "--porcelain", "--", rel(path)], cwd=ROOT, capture_output=True, text=True).stdout
    return (h or "uncommitted") + (" (modified)" if dirty.strip() and h else "")


def save(fig, name):
    os.makedirs(FIG_DIR, exist_ok=True)
    for ext in ("pdf", "png"):
        fig.savefig(os.path.join(FIG_DIR, f"{name}.{ext}"), bbox_inches="tight", pad_inches=0.02)
    plt.close(fig)
    print("wrote", rel(os.path.join(FIG_DIR, name + ".png")))


def panel_letter(ax, s, x=-0.02, y=1.02):
    ax.text(x, y, s, transform=ax.transAxes, fontweight="bold", fontsize=9, ha="right", va="bottom")


def stats_path(table):
    stem = os.path.splitext(os.path.basename(table))[0]
    name = "paper_stats.csv" if os.path.abspath(table) == os.path.abspath(DEFAULT_TABLE) else f"paper_stats_{stem}.csv"
    return os.path.join(OUT, "paper", name)


def load_full(table):
    T = pd.read_csv(table, dtype={"subject": str})
    T["weakness"] = T.weakness.fillna("none")
    return T


def subject_means(T, cols):
    return T.groupby("subject")[list(cols)].mean()


# ---------------------------------------------------------------- numbers.md collector
class Numbers:
    def __init__(self):
        self.rows = []

    def add(self, section, what, value, path, filt, fmt="{:.2f}"):
        v = value if isinstance(value, str) else fmt.format(value)
        self.rows.append((section, what, v, rel(path), filt, commit_of(path)))

    def write(self, table):
        head = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
        L = ["# Numbers for the results section", "",
             "Generated by `python -m myohemi.viz.paper_figs` (do not edit by hand). Every value is read from the",
             "file named in its row; *commit* is the last commit of that file (`git log -1 --format=%h -- <file>`).",
             f"Full-model table: `{rel(table)}`. Working tree HEAD when generated: `{head}`.", "",
             "Differences are stroke − healthy of subject means (trials averaged within subject); CIs are 95%",
             "bootstrap (10 000 resamples, subjects resampled within group); p is two-sided Mann–Whitney U.", ""]
        sec = None
        for s, what, v, f, filt, c in self.rows:
            if s != sec:
                L += ["", f"## {s}", "", "| quantity | value | file | filter | commit |", "|---|---|---|---|---|"]
                sec = s
            L.append(f"| {what} | {v} | `{f}` | {filt} | `{c}` |")
        with open(NUMBERS, "w") as fh:
            fh.write("\n".join(L) + "\n")
        print("wrote", rel(NUMBERS))


NUM = Numbers()


# ---------------------------------------------------------------- Fig 1: pipeline schematic
def fig1(table=DEFAULT_TABLE):
    import myohemi.controller.drinking as D
    T = load_full(table)
    nh = T[T.group == "healthy"].subject.nunique()
    ns = T[(T.group == "stroke") & (T.weakness != "none")].subject.nunique()
    syn = D.DEFICITS["stroke"]["synergy"]["elbow_flexor"]
    cc = D.DEFICITS["stroke"]["cocontraction"][("elbow_flexor", "elbow_extensor")]
    fig, ax = plt.subplots(figsize=(DOUBLE, 80 * MM))
    ax.set_xlim(0, 175)
    ax.set_ylim(0, 80)
    ax.axis("off")
    W, X = 41.5, (1, 45, 89, 133)

    def box(x, y, w, h, title, body, fc="#ffffff"):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.3,rounding_size=1.5", fc=fc, ec=INK, lw=0.6))
        ax.text(x + w / 2, y + h - 2.0, title, ha="center", va="top", fontsize=6.8, fontweight="bold")
        ax.text(x + w / 2, y + h - 6.4, body, ha="center", va="top", fontsize=5.6, linespacing=1.3)

    def arrow(p, q, **k):
        ax.add_patch(FancyArrowPatch(p, q, arrowstyle="-|>", mutation_scale=7, lw=0.7, color=INK,
                                     shrinkA=0.5, shrinkB=0.5, **k))

    ax.text(X[0], 79, "Measured", fontsize=6.5, color=GREY, va="top", style="italic")
    box(X[0], 55, W, 20, "MHH drinking task", f"marker trajectories, right arm\n{nh} healthy, {ns} chronic stroke\n"
        "Pick, Drink frames hand-labelled\nsurface EMG, 10 channels")
    box(X[1], 55, W, 20, "Markers", "Z-up lab frame\nnames assigned by position\n(acromion, forearm clusters)")
    box(X[2], 55, W, 20, "Inverse kinematics", "MyoArm (myo_sim 0.2.5)\n+ trunk from the chest plate\n"
        "sternoclavicular joints free")
    box(X[3], 55, W, 20, "Measured posture", "joint angles, trunk lean,\nwrist position, Pick and Drink\n"
        "(subject means)", fc="#eef4fa")
    ax.text(X[0], 50, "Model", fontsize=6.5, color=GREY, va="top", style="italic")
    box(X[0], 25, W, 22, "Musculoskeletal model", "MyoArm + trunk + neck\nsimilarity-scaled per subject\n"
        "glass 0.25 kg on the hand\nwrist held at neutral")
    box(X[1], 25, W, 22, "Controller", "static posture optimisation:\neffort + force reserve;\n"
        "calibrated on healthy subjects\n(w, trunk factor, rim height)")
    box(X[2], 25, W, 22, "Deficits (literature)", f"weakness (Dewald & Beer 2001)\nflexor synergy, gain {syn:g}\n"
        f"elbow co-contraction {cc:g}\n(all groups; others stroke only)", fc="#fbeee6")
    box(X[3], 25, W, 22, "Predicted posture", "Pick: measured wrist target\nDrink: task-defined sip\n"
        "(lips on the rim; head and\nwrist height predicted)", fc="#fbeee6")
    for i in range(3):
        arrow((X[i] + W + 0.4, 65), (X[i + 1] - 0.4, 65))
        arrow((X[i] + W + 0.4, 36), (X[i + 1] - 0.4, 36))
    arrow((X[2] + W / 2, 55), (X[2] + W / 2, 47.4), linestyle=(0, (2, 1.5)))
    ax.text(X[2] + W / 2 + 1.5, 51.2, "segment scaling", fontsize=5.5, color=GREY, va="center")
    arrow((X[3] + W / 2, 55), (X[3] + W / 2, 47.4), linestyle=(0, (2, 1.5)))
    ax.text(X[3] + W / 2 + 1.5, 51.2, "Pick target", fontsize=5.5, color=GREY, va="center")
    box(X[0], 2, X[2] + W - X[0], 17, "Evaluation (no parameter fitted to the patients)",
        "stroke − healthy differences, measured vs model (Mann–Whitney, bootstrap CI)\nablation by deficit; muscle activity vs MHH EMG\n"
        "arm-support studies (Ellis 2017, Prange 2009)", fc="#f2f2f2")
    box(X[3], 2, W, 17, "Test bench", "assistance law τ(q) added;\npatient model re-solves;\nscorecard per controller",
        fc="#e8f5f0")
    arrow((X[3] + 8, 25), (X[2] + W - 6, 19.4))
    arrow((X[3] + W / 2 + 6, 25), (X[3] + W / 2 + 6, 19.4))
    save(fig, "fig1_pipeline")


# ---------------------------------------------------------------- Fig 2: renders at the sip
def _sip_pose(row):
    """Seated model in the stored baseline posture of one bench scorecard row (no solve)."""
    import mujoco

    from myohemi.controller.posture import Posture
    from myohemi.models.seated import seated_model
    rep = pd.read_csv(os.path.join(OUT, "ik4", "ik_report.csv"))
    r = rep[rep.trial == row.trial].iloc[0]
    m = seated_model(r.s_upper, r.s_fore, glass_mass=0.25, neck=True)
    P = Posture(m, free_wrist=True)
    x = np.radians([row["base_x_" + n] for n in P.names])
    P.set(x)
    mujoco.mj_forward(m, P.d)
    return m, P, x


def _render(m, P, x, rim_m, az, width=900, height=1000):
    import mujoco

    from myohemi.controller.posture import GLASS_HEIGHT, GLASS_RADIUS
    A, u = P.glass_axis(x)
    mujoco.mj_forward(m, P.d)
    mouth = P.d.site_xpos[P.mouth].copy()
    m.vis.global_.offwidth, m.vis.global_.offheight = width, height
    for i in range(m.ngeom):                     # rendering only: hide the room (world geoms) ...
        if m.geom_bodyid[i] == 0:
            m.geom_rgba[i, 3] = 0.0
    for name in ("textscene", "textlogo"):       # ... and blank the skybox and logo textures
        t = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_TEXTURE, name)
        if t >= 0:
            a, n = m.tex_adr[t], m.tex_width[t] * m.tex_height[t] * m.tex_nchannel[t]
            m.tex_data[a:a + n] = 255
    rend = mujoco.Renderer(m, height, width)
    zx = np.cross(u, [1.0, 0, 0]) if abs(u[0]) < 0.9 else np.cross(u, [0, 1.0, 0])
    zx /= np.linalg.norm(zx)
    R = np.c_[zx, np.cross(u, zx), u]
    cam = mujoco.MjvCamera()
    sh = P.d.xpos[mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_BODY, "humerus")]
    cam.lookat[:] = 0.5 * (mouth + sh) + [0, 0, -0.08]
    cam.distance, cam.azimuth, cam.elevation = 1.05, az, -8
    opt = mujoco.MjvOption()
    for i in range(len(opt.sitegroup)):
        opt.sitegroup[i] = 0                     # hide marker / muscle sites
    rend.update_scene(P.d, cam, scene_option=opt)
    sc = rend.scene
    g = sc.geoms[sc.ngeom]
    mujoco.mjv_initGeom(g, mujoco.mjtGeom.mjGEOM_CYLINDER, np.array([GLASS_RADIUS, GLASS_HEIGHT / 2, 0]),
                        A + u * (rim_m - GLASS_HEIGHT / 2), R.ravel(), np.array([0.35, 0.6, 0.95, 0.5], np.float32))
    g.objtype, g.objid = int(mujoco.mjtObj.mjOBJ_GEOM), 0     # counted as an object in the segmentation pass
    sc.ngeom += 1
    img = rend.render().copy()
    rend.enable_segmentation_rendering()          # background (no object) -> white
    seg = rend.render()
    img[seg[..., 0] < 0] = 255
    rend.close()
    return img


def fig2(scorecard=None):
    """Healthy model (healthy subject) vs stroke model (patient) at the sip, stored baseline postures of the
    bench reference run (core model, no assistance); representative = subject whose shoulder elevation at the
    sip is closest to the group median."""
    import myohemi.controller.drinking as D
    path = scorecard or os.path.join(OUT, "bench", "gravity50", "scorecard.csv")
    S = pd.read_csv(path, dtype={"subject": str})
    S = S[(S.phase == "drink") & S.base_ok]
    picks = {}
    for g in ("healthy", "stroke"):
        G = S[S.group == g]
        med = G.base_pred_shoulder_elv.median()
        picks[g] = G.iloc[(G.base_pred_shoulder_elv - med).abs().argsort().iloc[0]]
    rim = D.RIM_HEIGHT_FROZEN
    fig, axs = plt.subplots(2, 2, figsize=(SINGLE * 1.25, SINGLE * 1.25 * 1.15))
    for j, g in enumerate(("healthy", "stroke")):
        row = picks[g]
        m, P, x = _sip_pose(row)
        for i, az in enumerate((90, 180)):          # front and right side
            ax = axs[i, j]
            img = _render(m, P, x, rim, az)
            ax.imshow(img[60:-60, 80:-80])
            ax.set_xticks([])
            ax.set_yticks([])
            for s in ax.spines.values():
                s.set_visible(False)
        col = HEALTHY if g == "healthy" else STROKE
        axs[0, j].set_title(f"{'healthy model' if g == 'healthy' else 'stroke model'} ({row.subject})", color=col)
        axs[1, j].text(0.02, 0.02,
                       f"shoulder elev. {row.base_pred_shoulder_elv:.0f} deg\nelbow {row.base_pred_elbow_flexion:.0f} deg\n"
                       f"trunk lateral {row.base_pred_trunk_lateral:.0f} deg\nneck {row.base_pred_neck_flexion:.0f} deg",
                       transform=axs[1, j].transAxes, fontsize=6.5, va="bottom", color=INK,
                       bbox=dict(fc="white", ec="none", alpha=0.75, pad=1))
        NUM.add("Fig 2 (renders)", f"{g} representative subject, sip shoulder elevation (deg)", row.base_pred_shoulder_elv,
                path, f"phase drink, group {g}, subject {row.subject}, baseline (no assistance)")
    axs[0, 0].set_ylabel("front")
    axs[1, 0].set_ylabel("side")
    fig.subplots_adjust(wspace=0.02, hspace=0.04)
    save(fig, "fig2_sip_renders")
    return picks


# ---------------------------------------------------------------- Table 1: IK accuracy
def table1():
    rp = os.path.join(OUT, "ik4", "ik_report.csv")
    vp = os.path.join(OUT, "ik4", "validation.csv")
    R = pd.read_csv(rp, dtype={"subject": str})
    V = pd.read_csv(vp, dtype={"subject": str})
    R = R[R.status == "ok"]
    pairs = [("shoulder_elv", "humerus_elevation", "Shoulder elevation"), ("elbow_flexion", "elbow_flexion", "Elbow flexion"),
             ("pro_sup", "forearm_pronation", "Pronation--supination"),
             ("trunk_forward_lean", "trunk_flexion", "Trunk forward lean"),
             ("trunk_lateral_lean", "trunk_lateral", "Trunk lateral lean"),
             ("trunk_axial_rotation", "trunk_axial", "Trunk axial rotation")]
    cols = {}
    for g in ("healthy", "stroke"):
        r = R[R.group == g]
        sm = r.groupby("subject").rms_all_mm.mean()
        el = r.groupby("subject").elbow_at_limit_pct.mean()
        v = V[V.group == g]
        c = dict(n=f"{sm.size} ({len(r)})", rms=f"{sm.mean():.1f} $\\pm$ {sm.std():.1f}",
                 rng=f"{sm.min():.1f}--{sm.max():.1f}", lim=f"{el.mean():.1f}",
                 nv=f"{v.subject.nunique()} ({v.trial.nunique()})")
        NUM.add("Table 1 (IK)", f"marker RMS, {g}, mean of subject means (mm)", sm.mean(), rp,
                f"status ok, group {g}, rms_all_mm averaged per subject; n subjects {sm.size}, trials {len(r)}", "{:.1f}")
        NUM.add("Table 1 (IK)", f"marker RMS, {g}, SD across subjects (mm)", sm.std(), rp, f"group {g}", "{:.1f}")
        for ik, lm, name in pairs:
            q = v[(v.ik == ik) & (v.landmark == lm)].groupby("subject")[["r", "rms_diff_after_offset"]].mean()
            c[ik] = f"{q.r.mean():.2f} ({q.r.min():.2f}) & {q.rms_diff_after_offset.mean():.1f}"
            NUM.add("Table 1 (IK)", f"IK vs model-free {name.replace('--', '–')}, {g}: mean r of subject means", q.r.mean(), vp,
                    f"ik {ik}, landmark {lm}, group {g}")
            NUM.add("Table 1 (IK)", f"IK vs model-free {name.replace('--', '–')}, {g}: RMS difference after offset (deg)",
                    q.rms_diff_after_offset.mean(), vp, f"ik {ik}, landmark {lm}, group {g}", "{:.1f}")
        cols[g] = c
    L = [r"\begin{table}[t]", r"\centering", r"\small",
         r"\caption{Inverse-kinematics accuracy. Marker RMS: residual distance between measured and model markers, "
         r"averaged over the frames of a trial, then over each subject's trials; mean $\pm$ SD and range across "
         r"subjects. Agreement with the model-free (stage-3) angles computed directly from the markers: Pearson $r$ "
         r"over the trial (mean of subject means, minimum subject in brackets) and RMS difference after removing "
         r"the constant offset (deg). Elbow at limit: share of frames with the elbow at its 150\textdegree{} limit (\%).}",
         r"\label{tab:ik}", r"\begin{tabular}{lcccc}", r"\toprule",
         r" & \multicolumn{2}{c}{Healthy} & \multicolumn{2}{c}{Stroke} \\",
         r"\cmidrule(lr){2-3}\cmidrule(lr){4-5}",
         f"Subjects (trials), IK & \\multicolumn{{2}}{{c}}{{{cols['healthy']['n']}}} & \\multicolumn{{2}}{{c}}{{{cols['stroke']['n']}}} \\\\",
         f"Marker RMS (mm) & \\multicolumn{{2}}{{c}}{{{cols['healthy']['rms']}}} & \\multicolumn{{2}}{{c}}{{{cols['stroke']['rms']}}} \\\\",
         f"\\quad range (mm) & \\multicolumn{{2}}{{c}}{{{cols['healthy']['rng']}}} & \\multicolumn{{2}}{{c}}{{{cols['stroke']['rng']}}} \\\\",
         f"Elbow at limit (\\%) & \\multicolumn{{2}}{{c}}{{{cols['healthy']['lim']}}} & \\multicolumn{{2}}{{c}}{{{cols['stroke']['lim']}}} \\\\",
         r"\midrule",
         f"Agreement, subjects (trials) & \\multicolumn{{2}}{{c}}{{{cols['healthy']['nv']}}} & \\multicolumn{{2}}{{c}}{{{cols['stroke']['nv']}}} \\\\",
         r" & $r$ (min) & RMS (deg) & $r$ (min) & RMS (deg) \\", r"\midrule"]
    for ik, lm, name in pairs:
        L.append(f"{name} & {cols['healthy'][ik]} & {cols['stroke'][ik]} \\\\")
    L += [r"\bottomrule", r"\end{tabular}", r"\end{table}"]
    os.makedirs(TAB_DIR, exist_ok=True)
    with open(os.path.join(TAB_DIR, "table1_ik.tex"), "w") as fh:
        fh.write("\n".join(L) + "\n")
    print("wrote", rel(os.path.join(TAB_DIR, "table1_ik.tex")))


# ---------------------------------------------------------------- Fig 3: healthy model vs healthy subjects
FIG3_MEASURES = ("shoulder_elv", "elv_angle", "shoulder_rot", "elbow_flexion", "pro_sup", "trunk_forward",
                 "trunk_lateral", "wrist_up_mm")


def fig3(table=DEFAULT_TABLE):
    T = load_full(table)
    H = T[T.group == "healthy"]
    fig, axs = plt.subplots(4, 4, figsize=(DOUBLE, DOUBLE * 0.98))
    for pi, ph in enumerate(("pick", "drink")):
        h = H[H.phase == ph]
        for k, key in enumerate(FIG3_MEASURES):
            ax = axs[2 * pi + k // 4, k % 4]
            sm = subject_means(h, ("pred_" + key, "meas_" + key)).dropna()
            x, y = sm["meas_" + key].to_numpy(), sm["pred_" + key].to_numpy()
            lo, hi = min(x.min(), y.min()), max(x.max(), y.max())
            pad = 0.08 * (hi - lo) + (1 if unit(key) == "deg" else 5)
            lo, hi = lo - pad, hi + pad
            ax.plot([lo, hi], [lo, hi], color=GREY, lw=0.6, ls="--", zorder=0)
            ax.scatter(x, y, s=14, facecolors="none", edgecolors=HEALTHY, linewidths=0.8, zorder=2)
            ax.set_xlim(lo, hi)
            ax.set_ylim(lo, hi)
            ax.set_aspect("equal", adjustable="box")
            rms = np.sqrt(np.mean((y - x) ** 2))
            bias = np.mean(y - x)
            u = unit(key)
            ax.set_title(f"{ph.capitalize()}: {LABEL[key]}\nRMS {rms:.1f} {u}, bias {bias:+.1f} {u}", fontsize=7)
            ax.set_xlabel(f"measured ({u})", fontsize=7)
            ax.set_ylabel(f"model ({u})", fontsize=7)
            ax.locator_params(nbins=4)
            NUM.add("Fig 3 (healthy fit)", f"{ph} {LABEL[key]}: RMS model − measured, subject means ({u})", rms, table,
                    f"group healthy, phase {ph}, n {len(x)} subjects")
            NUM.add("Fig 3 (healthy fit)", f"{ph} {LABEL[key]}: bias model − measured ({u})", bias, table,
                    f"group healthy, phase {ph}")
    fig.tight_layout(h_pad=0.6, w_pad=0.8)
    save(fig, "fig3_healthy_fit")


# ---------------------------------------------------------------- Fig 4 / Table 2: stroke − healthy
FIG4_MEASURES = ("shoulder_elv", "elbow_flexion", "trunk_lateral", "trunk_forward", "neck_flexion",
                 "wrist_up_mm", "wrist_forward_mm")
SERIES = (("meas", "measured", dict(marker="o", color=INK, mfc=INK)),
          ("nodeficit", "model, no deficit", dict(marker="s", color=GREY, mfc="white")),
          ("model", "model, full (stroke)", dict(marker="D", color=STROKE, mfc="white")))


def _cols(R, s):
    return {"meas": ("diff_meas", "diff_meas_ci_lo", "diff_meas_ci_hi"),
            "nodeficit": ("diff_nodeficit", "diff_nodeficit_ci_lo", "diff_nodeficit_ci_hi"),
            "model": ("diff_model", "diff_model_ci_lo", "diff_model_ci_hi")}[s]


def _forest(ax, R, measures, show_legend=False):
    yt, yl = [], []
    for i, k in enumerate(measures):
        r = R[R.measure == k]
        y0 = -i
        yt.append(y0)
        model_only = r.diff_meas.isna().all() if len(r) else True
        yl.append(LABEL[k] + ("\n(model only, not measured)" if model_only and len(r) else ""))
        if not len(r):
            continue
        r = r.iloc[0]
        for j, (s, name, st) in enumerate(SERIES):
            c, lo, hi = _cols(R, s)
            if pd.isna(r[c]):
                continue
            y = y0 + (1 - j) * 0.25
            ax.errorbar(r[c], y, xerr=[[r[c] - r[lo]], [r[hi] - r[c]]], fmt=st["marker"], color=st["color"],
                        mfc=st["mfc"], mec=st["color"], ms=4.2, elinewidth=0.9, capsize=1.6, mew=0.9,
                        label=name if (show_legend and i == 0) else None)
        if not model_only and r.p_mannwhitney < 0.05:
            ax.text(1.0, y0 + 0.25, f"p={r.p_mannwhitney:.3f}", transform=ax.get_yaxis_transform(), fontsize=6,
                    va="center", ha="left", color=INK)
    ax.axvline(0, color=GREY, lw=0.6, zorder=0)
    ax.set_yticks(yt)
    ax.set_yticklabels(yl)
    ax.set_ylim(-len(measures) + 0.45, 0.55)
    ax.tick_params(axis="y", length=0)
    ax.spines["left"].set_visible(False)


def fig4(table=DEFAULT_TABLE):
    sp = stats_path(table)
    R = pd.read_csv(sp)
    ang = [k for k in FIG4_MEASURES if unit(k) == "deg"]
    pos = [k for k in FIG4_MEASURES if unit(k) == "mm"]
    fig = plt.figure(figsize=(DOUBLE, 95 * MM))
    gs = fig.add_gridspec(2, 2, height_ratios=[len(ang), len(pos) + 0.3], width_ratios=[1.25, 1], hspace=0.55,
                          wspace=0.75)
    for c, ph in enumerate(("drink", "pick")):
        Rp = R[R.phase == ph]
        a1, a2 = fig.add_subplot(gs[0, c]), fig.add_subplot(gs[1, c])
        _forest(a1, Rp, [k for k in ang if not (ph == "pick" and k == "neck_flexion")], show_legend=(c == 0))
        _forest(a2, Rp, pos)
        a1.set_xlabel("stroke − healthy (deg)")
        a2.set_xlabel("stroke − healthy (mm)")
        n = Rp.iloc[0]
        a1.set_title(f"{'Drink (sip): main test' if ph == 'drink' else 'Pick (wrist target given)'}\n"
                     f"n = {int(n.n_stroke)} stroke, {int(n.n_healthy)} healthy subjects", fontsize=8)
        fig.text(0.01 if c == 0 else 0.56, 0.98, "ab"[c], fontweight="bold", fontsize=9, va="top")
        for _, r in Rp.iterrows():
            if r.measure not in FIG4_MEASURES:
                continue
            for s, name, _st in SERIES:
                cc, lo, hi = _cols(R, s)
                if pd.isna(r[cc]):
                    continue
                NUM.add("Fig 4 / Table 2 (stroke − healthy)", f"{ph} {LABEL[r.measure]}: {name} ({unit(r.measure)})",
                        f"{r[cc]:.1f} [{r[lo]:.1f}, {r[hi]:.1f}]", sp, f"phase {ph}, measure {r.measure}, {cc} [CI]")
            if not pd.isna(r.p_mannwhitney):
                NUM.add("Fig 4 / Table 2 (stroke − healthy)", f"{ph} {LABEL[r.measure]}: Mann–Whitney p (measured)",
                        r.p_mannwhitney, sp, f"phase {ph}, measure {r.measure}", "{:.3f}")
                NUM.add("Fig 4 / Table 2 (stroke − healthy)", f"{ph} {LABEL[r.measure]}: gap model − measured "
                        f"({unit(r.measure)})", f"{r.gap_model_minus_meas:.1f} [{r.gap_ci_lo:.1f}, {r.gap_ci_hi:.1f}]",
                        sp, f"phase {ph}, measure {r.measure}")
            NUM.add("Fig 4 / Table 2 (stroke − healthy)", f"{ph} {LABEL[r.measure]}: group means healthy / stroke, "
                    f"measured; model ({unit(r.measure)})",
                    (f"{r.healthy_meas:.1f} / {r.stroke_meas:.1f}; " if not pd.isna(r.healthy_meas) else "– ; ")
                    + f"{r.healthy_model:.1f} / {r.stroke_model:.1f}", sp, f"phase {ph}, measure {r.measure}")
    h, l = fig.axes[0].get_legend_handles_labels()
    fig.legend(h, l, loc="upper center", ncol=3, bbox_to_anchor=(0.5, 0.0), handletextpad=0.3, columnspacing=1.5)
    save(fig, "fig4_stroke_minus_healthy")


def table2(table=DEFAULT_TABLE):
    sp = stats_path(table)
    R = pd.read_csv(sp)

    def ci(r, c, lo, hi, d=1):
        return "--" if pd.isna(r[c]) else f"{r[c]:.{d}f} [{r[lo]:.{d}f}, {r[hi]:.{d}f}]"
    L = [r"\begin{table*}[t]", r"\centering", r"\small",
         r"\caption{Stroke $-$ healthy differences of subject means, measured and modelled. Brackets: 95\% bootstrap "
         r"CI (10\,000 resamples, subjects resampled within group). $p$: two-sided Mann--Whitney $U$ on the measured "
         r"subject means. No deficit: the healthy model run on the patients' trials; full: the stroke model "
         r"(weakness and flexor synergy; elbow co-contraction is shared by both models). Only Drink shoulder "
         r"elevation is a confirmatory test; other $p$ values are exploratory and uncorrected. Model intervals "
         r"reflect subject sampling only. All twelve measures per phase: Supplementary Table~\ref{tab:s2}. "
         r"Gap: full-model difference minus measured difference. "
         f"Neck flexion is not measured. Source: \\texttt{{{rel(sp).replace('_', chr(92) + '_')}}}.}}",
         r"\label{tab:diff}", r"\resizebox{\linewidth}{!}{%", r"\begin{tabular}{llrrrrrr}", r"\toprule",
         r"Phase & Measure & Healthy & Measured diff. & $p$ & No deficit & Full model & Gap \\", r"\midrule"]
    for ph in ("drink", "pick"):
        first = True
        for k in FIG4_MEASURES:
            r = R[(R.phase == ph) & (R.measure == k)]
            if not len(r):
                continue
            r = r.iloc[0]
            u = unit(k)
            p = "--" if pd.isna(r.p_mannwhitney) else f"{r.p_mannwhitney:.3f}"
            hm = "--" if pd.isna(r.healthy_meas) else f"{r.healthy_meas:.1f}"
            gap = "--" if pd.isna(r.get("gap_model_minus_meas")) else ci(r, "gap_model_minus_meas", "gap_ci_lo", "gap_ci_hi")
            L.append(f"{ph.capitalize() if first else ''} & {LABEL[k]} ({u}) & {hm} & "
                     f"{ci(r, 'diff_meas', 'diff_meas_ci_lo', 'diff_meas_ci_hi')} & {p} & "
                     f"{ci(r, 'diff_nodeficit', 'diff_nodeficit_ci_lo', 'diff_nodeficit_ci_hi')} & "
                     f"{ci(r, 'diff_model', 'diff_model_ci_lo', 'diff_model_ci_hi')} & {gap} \\\\")
            L[-1] = re.sub(r"(?<![\w$])-(?=\d)", "$-$", L[-1])     # typographic minus in numbers
            first = False
        if ph == "drink":
            L.append(r"\midrule")
    n = R.iloc[0]
    L += [r"\bottomrule", r"\end{tabular}}",
          f"\\\\[2pt]{{\\footnotesize $n$ = {int(n.n_stroke)} stroke, {int(n.n_healthy)} healthy subjects. "
          r"Healthy: measured healthy group mean.}", r"\end{table*}"]
    os.makedirs(TAB_DIR, exist_ok=True)
    with open(os.path.join(TAB_DIR, "table2_differences.tex"), "w") as fh:
        fh.write("\n".join(L) + "\n")
    print("wrote", rel(os.path.join(TAB_DIR, "table2_differences.tex")))


# ---------------------------------------------------------------- Fig 5: ablation by deficit (Drink)
FIG5_CONFIGS = (("healthy", "free", "no\ndeficit"), ("weak_only", "free", "weak-\nness"),
                ("syn_only", "free", "syn-\nergy"), ("stroke", "free", "full\nmodel"),
                ("stroke", "0.0", "full,\nlean 0"))
FIG5_MEASURES = ("shoulder_elv", "elbow_flexion", "trunk_lateral", "neck_flexion", "wrist_up_mm", "cost")


def fig5(table=DEFAULT_TABLE):
    p1 = os.path.join(OUT, "posture", "diagnostics", "lean_parts.csv")
    p2 = os.path.join(OUT, "posture", "diagnostics", "lean_parts_split.csv")
    A = pd.concat([pd.read_csv(p1), pd.read_csv(p2)], ignore_index=True)
    A["lean_set"] = A.lean_set.astype(str)
    A["subject"] = A.trial.str.split("_").str[0]
    sp = stats_path(table)
    R = pd.read_csv(sp)
    Rd = R[R.phase == "drink"].set_index("measure")
    fig, axs = plt.subplots(2, 3, figsize=(DOUBLE, 92 * MM))
    xs = np.arange(len(FIG5_CONFIGS))
    rng = np.random.default_rng(0)                         # horizontal jitter of the dots only
    for ax, key in zip(axs.ravel(), FIG5_MEASURES):
        for i, (mdl, ls, name) in enumerate(FIG5_CONFIGS):
            G = A[(A.model == mdl) & (A.lean_set == ls)]
            ok = G[G.ok]
            col = HEALTHY if mdl == "healthy" else STROKE
            ax.scatter(i + rng.uniform(-0.12, 0.12, len(ok)), ok[key], s=9, facecolors="none", edgecolors=col,
                       linewidths=0.7, zorder=2)
            ax.plot([i - 0.25, i + 0.25], [ok[key].mean()] * 2, color=col, lw=1.6, zorder=3)
            if (~G.ok).any():
                ax.text(i, ax.get_ylim()[1], f"{(~G.ok).sum()} failed", ha="center", fontsize=6)
            NUM.add("Fig 5 (ablation, Drink)", f"{name.replace('-' + chr(10), '').replace(chr(10), ' ')}: {LABEL.get(key, key)} mean "
                    f"({'' if key == 'cost' else unit(key)})", ok[key].mean(), p1 if mdl in ("healthy", "stroke") else p2,
                    f"model {mdl}, lean_set {ls}, n {len(ok)}/{len(G)} ok")
        if key in Rd.index and not pd.isna(Rd.loc[key, "stroke_meas"]):
            r = Rd.loc[key]
            ax.axhline(r.stroke_meas, color=STROKE, lw=0.8, ls="--", zorder=1)
            ax.axhline(r.healthy_meas, color=HEALTHY, lw=0.8, ls="--", zorder=1)
        ax.set_xticks(xs)
        ax.set_xticklabels([c[2] for c in FIG5_CONFIGS], fontsize=6.5)
        ax.set_ylabel("cost (a.u.)" if key == "cost" else unit(key))
        ax.set_title(LABEL.get(key, "cost at the solution"), fontsize=7.5)
    from matplotlib.lines import Line2D
    hl = [Line2D([], [], color=STROKE, ls="--", lw=0.8, label="patients, measured (mean of subject means)"),
          Line2D([], [], color=HEALTHY, ls="--", lw=0.8, label="healthy subjects, measured"),
          Line2D([], [], marker="o", ls="none", mfc="none", mec=STROKE, ms=3.5, label="stroke-model variant, one patient"),
          Line2D([], [], marker="o", ls="none", mfc="none", mec=HEALTHY, ms=3.5, label="healthy model, same patient"),
          Line2D([], [], color=INK, lw=1.6, label="mean")]
    fig.legend(handles=hl, loc="lower center", ncol=3, bbox_to_anchor=(0.5, -0.06))
    fig.tight_layout(rect=(0, 0.04, 1, 1), h_pad=0.8)
    save(fig, "fig5_ablation_drink")


# ---------------------------------------------------------------- Fig 6: EMG pattern
EMG_LABEL = {"deltoid_clav": "deltoid (clav.)", "biceps": "biceps", "triceps": "triceps",
             "flex_dig_sup": "flex. dig. sup.", "ext_digitorum": "ext. digitorum", "brachioradialis": "brachioradialis",
             "flex_carpi_uln": "flex. carpi uln.", "ext_carpi_uln": "ext. carpi uln.", "pronator_teres": "pronator teres",
             "flex_carpi_rad": "flex. carpi rad."}


def fig6():
    p = os.path.join(OUT, "emg_audit", "emg_pattern_model_vs_emg.csv")
    E = pd.read_csv(p)
    fig, ax = plt.subplots(figsize=(SINGLE, 62 * MM))
    x = np.arange(len(E))
    ax.axhline(1, color=GREY, lw=0.6, zorder=0)
    ax.scatter(x - 0.12, E.emg_ratio, s=20, color=INK, zorder=3, label="MHH EMG (measured)")
    fin = E.model_ratio.notna() & np.isfinite(E.model_ratio)
    ax.scatter(x[fin] + 0.12, E.model_ratio[fin], s=20, marker="D", facecolors="white", edgecolors=STROKE,
               linewidths=0.9, zorder=3, label="model")
    top = 10 ** np.ceil(np.log10(E.model_ratio[fin].max() * 1.5))
    for i in x[~fin]:
        ax.annotate("", xy=(i + 0.12, top * 0.95), xytext=(i + 0.12, top * 0.3),
                    arrowprops=dict(arrowstyle="-|>", color=STROKE, lw=0.8))
        ax.text(i + 0.12, top * 0.22, "healthy\nmodel 0", fontsize=5.5, ha="center", va="top", color=STROKE)
    for i, r in E.iterrows():
        if r.emg_p < 0.05:
            ax.text(i - 0.12, r.emg_ratio * 0.62, "*", ha="center", va="top", fontsize=8)
    ax.set_yscale("log")
    ax.set_ylim(0.3, top)
    ax.set_xticks(x)
    ax.set_xticklabels([EMG_LABEL.get(c, c) for c in E.channel], rotation=50, ha="right", fontsize=6.5)
    ax.set_ylabel("stroke / healthy activity (ratio, log)")
    ax.set_xlim(-0.6, len(E) - 0.4)
    from matplotlib.lines import Line2D
    h, l = ax.get_legend_handles_labels()
    h.append(Line2D([], [], ls="none", marker="$*$", color=INK, ms=6))
    l.append("EMG stroke vs healthy, Mann–Whitney p < 0.05")
    ax.legend(h, l, loc="lower left", bbox_to_anchor=(0.0, 1.01), handletextpad=0.2, ncol=2, fontsize=6.5)
    rho, pr = spearmanr(E.emg_ratio[fin], E.model_ratio[fin])
    ax.text(0.98, 0.04, f"rank ρ = {rho:.2f} (p = {pr:.2f}, {fin.sum()} channels)", transform=ax.transAxes,
            ha="right", fontsize=6.5)
    NUM.add("Fig 6 (EMG)", "Spearman rho, EMG ratio vs model ratio (channels with finite model ratio)", rho, p,
            f"{fin.sum()} channels")
    NUM.add("Fig 6 (EMG)", "Spearman p", pr, p, f"{fin.sum()} channels")
    for _, r in E.iterrows():
        NUM.add("Fig 6 (EMG)", f"{r.channel}: stroke/healthy EMG; model", f"{r.emg_ratio:.2f} (p {r.emg_p:.3f}); "
                + ("undefined (healthy model 0)" if pd.isna(r.model_ratio) else f"{r.model_ratio:.2f}"), p,
                f"channel {r.channel}; n EMG {r.emg_n}, model {r.model_n}")
    save(fig, "fig6_emg_ratio")


# ---------------------------------------------------------------- Fig 7: arm-support validation
RES_OK = 1e-3      # equilibrium residual (N m) below which a solve is feasible: Posture.solve's own ok criterion


def fig7():
    pe = os.path.join(OUT, "bench", "validation", "ellis2017_fixed_posture.csv")
    pp = os.path.join(OUT, "bench", "validation", "prange2009_pick_support.csv")
    E = pd.read_csv(pe)
    P = pd.read_csv(pp)
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(DOUBLE, 68 * MM), gridspec_kw=dict(wspace=0.42))
    # (a) Ellis 2017: biceps vs abduction load, ratio to the unloaded value (core: linear synergy, wrist held,
    # robot assisting shoulder elevation only)
    C = E[(E.form == "linear") & (E.wrist == "held") & (E.support == "elv_only")]
    el = C[C.elbow == 110].sort_values("L")
    L = 100 * el.L.to_numpy()
    a1.plot(L, el.ellis_biceps / el.ellis_biceps.iloc[0], "-o", color=INK, ms=4, label="Ellis 2017, patients (median)")
    styles = {110: dict(color=STROKE, marker="D"), 70: dict(color=GREEN, marker="s")}
    ymax = 0
    any_over = False
    for elbow, st in styles.items():
        G = C[C.elbow == elbow].sort_values("L")
        b0 = G.biceps.iloc[0]
        assert G.residual.iloc[0] < RES_OK and G.max_drive.iloc[0] <= 1, "unloaded reference must be valid"
        feas = G.residual < RES_OK
        valid = feas & (G.max_drive <= 1)
        over = feas & (G.max_drive > 1)
        y = G.biceps / b0
        a1.plot(100 * G.L[feas], y[feas], color=st["color"], lw=1.0)
        a1.plot(100 * G.L[valid], y[valid], ls="none", marker=st["marker"], color=st["color"], ms=4.5,
                label=f"model, elbow {elbow}°")
        if over.any():
            any_over = True
            a1.plot(100 * G.L[over], y[over], ls="none", marker=st["marker"], mfc="white", mec=st["color"], ms=4.5)
        for Li in 100 * G.L[~feas]:
            a1.plot(Li, 0.35 if elbow == 110 else 0.15, ls="none", marker="x", color=st["color"], ms=5, mew=1.1)
        ymax = max(ymax, y[feas].max())
        for _, r in G.iterrows():
            state = "no equilibrium" if r.residual >= RES_OK else ("drive > 1" if r.max_drive > 1 else "valid")
            NUM.add("Fig 7a (Ellis 2017)", f"elbow {elbow}, load {100 * r.L:g}%: biceps (ratio to 0%), state",
                    f"{r.biceps / b0:.2f}; {state} (residual {r.residual:.2g} N m, max drive {r.max_drive:.2f})", pe,
                    f"form linear, wrist held, support elv_only, elbow {elbow}, L {r.L}")
    for Li, e in zip(L, el.ellis_biceps / el.ellis_biceps.iloc[0]):
        NUM.add("Fig 7a (Ellis 2017)", f"Ellis median biceps at {Li:g}% load (ratio to 0%)", e, pe, "ellis_biceps column")
    from matplotlib.lines import Line2D
    h, l = a1.get_legend_handles_labels()
    if any_over:
        h.append(Line2D([], [], ls="none", marker="D", mfc="white", mec=GREY, ms=4.5))
        l.append("equilibrium, but received drive > 1")
    h.append(Line2D([], [], ls="none", marker="x", color=GREY, ms=5, mew=1.1))
    l.append("no static equilibrium (infeasible)")
    a1.set_xlabel("abduction load (% of maximal abduction torque)")
    a1.set_ylabel("biceps activity (ratio to 0% load)")
    a1.set_ylim(0, max(ymax, (el.ellis_biceps / el.ellis_biceps.iloc[0]).max()) * 1.95)
    a1.set_xticks(L)
    a1.set_xticklabels([f"{v:g}" for v in L])
    a1.legend(h, l, loc="upper left", handletextpad=0.3, fontsize=6.3)
    a1.set_title("Fixed posture, stroke model vs Ellis 2017", fontsize=7.5)
    panel_letter(a1, "a", x=-0.12)
    # (b) Prange 2009-style supported reach (Pick, trunk held), stroke model: activity relative to no support
    S = P[(P.group == "stroke") & (P.ok)]
    S0 = S[S.fraction == 0.0]
    mus = (("a_deltoid_clavicular", "deltoid (clav.)", STROKE, "o"), ("a_biceps", "biceps", HEALTHY, "s"),
           ("a_triceps", "triceps", GREEN, "^"), ("a_brachioradialis", "brachioradialis", INK, "D"))
    a2.axhspan(50, 75, color="#dddddd", zorder=0, lw=0)
    a2.text(0.55, 62.5, "Prange 2009: 25–50% lower\nin 5 of 6 muscles (support\nfraction not reported)",
            fontsize=6, va="center")
    fr = (0.0, 0.5, 1.0)
    for c, name, col, mk in mus:
        base = S0[c].mean()
        y = [100 * S[(S.fraction == f) & ((S.joints == "shoulder_elv") | (f == 0.0))][c].mean() / base for f in fr]
        a2.plot(fr, y, marker=mk, color=col, mfc="white" if mk != "o" else col, ms=4, label=name)
        for f, v in zip(fr, y):
            NUM.add("Fig 7b (Prange 2009)", f"stroke model {name}, support {f:g}: % of unsupported", v, pp,
                    "group stroke, ok, joints shoulder_elv, subject-pooled mean / mean at 0", "{:.0f}")
    n = S0.trial.nunique()
    a2.set_xticks(fr)
    a2.set_xticklabels(["0", "0.5", "1.0"])
    a2.set_xlabel("gravity support on shoulder elevation (fraction)")
    a2.set_ylabel("activity (% of unsupported)")
    a2.set_ylim(-5, 195)
    a2.legend(loc="upper left", handletextpad=0.3, ncol=2, columnspacing=0.8)
    a2.set_title(f"Supported reach (Pick), stroke model, n = {n}", fontsize=7.5)
    panel_letter(a2, "b", x=-0.12)
    save(fig, "fig7_arm_support_validation")


# ---------------------------------------------------------------- Fig 8: bench example
BENCH = (("gravity50", "gravity\n50%"), ("gravity100", "gravity\n100%"), ("elbow_extension_assist", "elbow ext.\ntorque"))
FIG8_MEASURES = (("rel_cost", "cost (% change)"), ("delta_pred_shoulder_elv", "shoulder elevation (deg)"),
                 ("delta_pred_elbow_flexion", "elbow flexion (deg)"), ("delta_pred_trunk_lateral", "trunk lateral lean (deg)"),
                 ("delta_pred_neck_flexion", "neck flexion (deg)"), ("delta_pred_wrist_up_mm", "wrist height (mm)"))


def fig8():
    fig, axs = plt.subplots(2, 3, figsize=(DOUBLE, 92 * MM))
    xs = np.arange(len(BENCH))
    notes, ngroup = [], {}
    for ax, (col, ylab) in zip(axs.ravel(), FIG8_MEASURES):
        for ci, (d, name) in enumerate(BENCH):
            p = os.path.join(OUT, "bench", d, "scorecard.csv")
            S = pd.read_csv(p, dtype={"subject": str})
            S = S[S.phase == "drink"].copy()
            S["rel_cost"] = 100 * S.delta_cost / S.base_cost
            for gi, (g, gc) in enumerate((("healthy", HEALTHY), ("stroke", STROKE))):
                G = S[(S.group == g) & S.ok & S.base_ok]
                bad = S[(S.group == g) & ~(S.ok & S.base_ok)]
                flag = G.multiple_optima.astype(bool) | G.base_multiple_optima.astype(bool) | (G.n_drive_gt1 > 0)
                sm = G.groupby("subject")[col].mean()
                ngroup[g] = len(sm)
                xo = ci + (gi - 0.5) * 0.34
                ax.bar(xo, sm.mean(), width=0.3, color="none", edgecolor=gc, lw=0.9,
                       hatch=None if g == "healthy" else "////")
                ax.errorbar(xo, sm.mean(), yerr=sm.std(), color=gc, lw=0.8, capsize=1.5)
                ax.scatter(xo + np.linspace(-0.08, 0.08, len(sm)), sm, s=3, color=gc, zorder=3, lw=0)
                if col == "rel_cost":
                    notes.append(f"{d}/{g}: {len(G)} ok, {len(bad)} failed, {int(flag.sum())} flagged")
                ylab_short = ylab.split(" (")[0]
                NUM.add("Fig 8 (bench, Drink)", f"{name.replace(chr(10), ' ')}, {g}: change in {ylab_short} (mean ± SD of subject means)",
                        f"{sm.mean():.1f} ± {sm.std():.1f}", p, f"phase drink, group {g}, ok & base_ok, n {len(sm)}")
        ax.axhline(0, color=GREY, lw=0.6)
        ax.set_xticks(xs)
        ax.set_xticklabels([b[1] for b in BENCH], fontsize=6.5)
        ax.set_ylabel("change (" + ylab.split(" (")[1].replace("% change)", "%)"))
        ax.set_title(ylab.split(" (")[0], fontsize=7.5)
    from matplotlib.patches import Patch
    fig.legend(handles=[Patch(fc="none", ec=HEALTHY, label=f"healthy model, healthy subjects (n = {ngroup['healthy']})"),
                        Patch(fc="none", ec=STROKE, hatch="////", label=f"stroke model, patients (n = {ngroup['stroke']})")],
               loc="lower center", ncol=2, bbox_to_anchor=(0.5, -0.03))
    fig.tight_layout(rect=(0, 0.04, 1, 1), h_pad=0.8)
    print("fig8 solve status:", "; ".join(notes))
    save(fig, "fig8_bench_controllers")


# ---------------------------------------------------------------- driver
ITEMS = ("fig1", "fig2", "table1", "fig3", "fig4", "table2", "fig5", "fig6", "fig7", "fig8")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--only", nargs="*", choices=ITEMS, help="make only these items")
    ap.add_argument("--table", default=DEFAULT_TABLE, help="full-model table (drinking.run_full output)")
    a = ap.parse_args(argv)
    table = os.path.abspath(a.table)
    items = a.only or ITEMS
    if any(i in items for i in ("fig4", "table2", "fig5")) and not os.path.exists(stats_path(table)):
        raise SystemExit(f"missing {rel(stats_path(table))}: run python -m myohemi.analysis.paper_stats "
                         f"--table {rel(table)} --out {os.path.basename(stats_path(table))}")
    fn = {"fig1": lambda: fig1(table), "fig2": fig2, "table1": table1, "fig3": lambda: fig3(table),
          "fig4": lambda: fig4(table), "table2": lambda: table2(table), "fig5": lambda: fig5(table),
          "fig6": fig6, "fig7": fig7, "fig8": fig8}
    for i in items:
        fn[i]()
    if not a.only:                                   # numbers.md only from a complete run
        NUM.write(table)


if __name__ == "__main__":
    main()
