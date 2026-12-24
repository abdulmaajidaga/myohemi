"""Figures and tables for the paper draft (paper/v2), from committed outputs only.

Every value plotted or tabulated is read from a file under output/ (no number is retyped); model
constants shown in the schematic are imported from the code that uses them. Nothing is solved here
except Fig 2, which only renders stored postures (no optimisation).

    MUJOCO_GL=glfw OMP_NUM_THREADS=1 python -m myohemi.viz.paper_figs            # everything
    python -m myohemi.viz.paper_figs --only fig4                                    # one item
    python -m myohemi.viz.paper_figs --table output/posture/full_model_drivecap.csv # other full-model table

Figures are drawn at their printed width (\\linewidth of paper/v2/main.tex, 160 mm) with no text below 7 pt;
save() checks both, so include them with width=\\linewidth and nothing is rescaled.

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
WIDTH = 160 * MM          # \linewidth of main.tex: A4, 25 mm margins
MIN_PT = 7               # smallest text at the printed size
# Okabe-Ito (colour-blind safe; checked with the dataviz validator: CVD dE >= 11 between these three)
HEALTHY, STROKE, GREEN, GREY, INK = "#0072B2", "#D55E00", "#009E73", "#7a7a7a", "#222222"

plt.rcParams.update({
    "font.size": 8, "axes.titlesize": 8, "axes.labelsize": 8, "xtick.labelsize": 7.5, "ytick.labelsize": 7.5,
    "legend.fontsize": 7.5, "font.family": "DejaVu Sans", "axes.spines.top": False, "axes.spines.right": False,
    "axes.linewidth": 0.6, "xtick.major.width": 0.6, "ytick.major.width": 0.6, "lines.linewidth": 1.0,
    "pdf.fonttype": 42, "ps.fonttype": 42, "figure.dpi": 300, "savefig.dpi": 300, "legend.frameon": False,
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
    """Save at the exact figure size; refuse text below MIN_PT or anything cut off at the page edge."""
    from matplotlib.text import Text
    fig.canvas.draw()
    small = {(t.get_text(), t.get_fontsize()) for t in fig.findobj(Text)
             if t.get_visible() and t.get_text().strip() and t.get_fontsize() < MIN_PT}
    assert not small, f"{name}: text below {MIN_PT} pt: {small}"
    w, h = fig.get_size_inches()
    b = fig.get_tightbbox()
    assert abs(w - WIDTH) < 1e-6, f"{name}: not drawn at the printed width"
    assert min(b.x0, b.y0, w - b.x1, h - b.y1) > -0.005, f"{name}: content outside the {w:.2f} x {h:.2f} in page: {b}"
    os.makedirs(FIG_DIR, exist_ok=True)
    for ext in ("pdf", "png"):
        fig.savefig(os.path.join(FIG_DIR, f"{name}.{ext}"))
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
def fig0(table=DEFAULT_TABLE):
    """Participants and trials (STROBE item 13c). Counts from the stage-1 audit (output/audit/trials.csv) and the
    cohort exclusions (data/audit.COHORT_EXCLUDED); the reasons for the set-aside folders are the author's
    (decision.md §0: damaged or implausible marker data; 15_12_1 lacks ELB_M) and S17's is from the patient
    file (decision.md §10). Checked against the analysed cohorts of the full-model and left-arm tables."""
    from myohemi.data.audit import COHORT_EXCLUDED
    A = pd.read_csv(os.path.join(OUT, "audit", "trials.csv"), dtype={"subject": str})
    st, he = A[A.group == "stroke"], A[A.group == "healthy"]
    top = st[st.folder == "."]
    right = st[(st.folder == ".") | (st.tested_limb == "right") | st.folder.eq("outlier")]
    not_used = sorted(set(right.subject) - set(top.subject))              # whole participants set aside
    assert not_used == ["S17", "S19"], not_used
    elig = right[~right.subject.isin(not_used)]
    excl = elig[elig.subject.isin(COHORT_EXCLUDED)]
    aside = elig[(elig.folder != ".") & ~elig.subject.isin(COHORT_EXCLUDED)]
    ana = elig[(elig.folder == ".") & ~elig.subject.isin(COHORT_EXCLUDED)]
    n_dam = int(aside.folder.str.startswith("corrupted").sum())
    n_imp = int((aside.folder == "outlier").sum())
    hl = he[he.folder == "tl = left"]
    hr = he[he.folder != "tl = left"]
    hana = hr[hr.folder == "."]
    lt = st[st.tested_limb == "left"]
    lex = lt[lt.subject.isin(COHORT_EXCLUDED)]
    lana = lt[~lt.subject.isin(COHORT_EXCLUDED)]
    T = load_full(table)                                                  # the paper's analysed cohorts
    assert ana.subject.nunique() == T[(T.group == "stroke") & (T.weakness != "none")].subject.nunique()
    assert hana.subject.nunique() == T[T.group == "healthy"].subject.nunique()
    L = pd.read_csv(os.path.join(OUT, "posture", "left_replication.csv"), dtype={"subject": str})
    assert lana.subject.nunique() == L[L.group == "stroke"].subject.nunique()

    H = 96
    fig = plt.figure(figsize=(WIDTH, H * MM))
    ax = fig.add_axes((0, 0, 1, 1))
    ax.set_xlim(0, 160)
    ax.set_ylim(0, H)
    ax.axis("off")

    def box(x, y, w, h, body, fc="#ffffff"):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=1.2", fc=fc, ec=INK, lw=0.6))
        ax.text(x + w / 2, y + h / 2, body, ha="center", va="center", fontsize=7, linespacing=1.3)

    def side(x, y, body):
        lines = body.count("\n") + 1
        h = 3.1 * lines + 2.4
        ax.add_patch(FancyBboxPatch((x, y - h / 2), SW, h, boxstyle="round,pad=0,rounding_size=1.2", fc="#f2f2f2",
                                    ec=GREY, lw=0.6))
        ax.text(x + 1.4, y, body, ha="left", va="center", fontsize=7, linespacing=1.3, color=INK)

    def arrow(p, q):
        ax.add_patch(FancyArrowPatch(p, q, arrowstyle="-|>", mutation_scale=7, lw=0.7, color=INK, shrinkA=0, shrinkB=0))

    k = lambda D: D.subject.nunique()                       # noqa: E731
    MW, SW, GAP = 21.0, 29.0, 1.5             # main and side box widths, gap
    cols = (0.5, 54.0, 107.5)
    yA, yB, yC, hM = 78.0, 44.0, 2.0, 13.0    # main boxes: recorded, eligible, analysed
    titles = ("Right arm, stroke", "Right arm, healthy", "Left arm, stroke")
    mains = (
        (f"Recorded\n{k(right)} participants\n{len(right)} trials", f"Right arm\n{k(elig)} participants\n{len(elig)} trials",
         f"Analysed\n{k(ana)} participants\n{len(ana)} trials"),
        (f"Recorded\n{k(he)} participants\n{len(he)} trials", f"Right-handed\n{k(hr)} participants\n{len(hr)} trials",
         f"Analysed\n{k(hana)} participants\n{len(hana)} trials"),
        (f"Recorded\n{k(lt)} participants\n{len(lt)} trials", None,
         f"Analysed\n{k(lana)} participants\n{len(lana)} trials"),
    )
    sides = (
        (f"Not used: {len(not_used)}\n1 perinatal stroke,\nnon-dominant arm\n1 damaged marker\ndata in all trials",
         f"Excluded: {k(excl)}, {len(excl)} trials,\nstroke at birth or\nin childhood\nSet aside: {len(aside)} trials,\n"
         f"damaged ({n_dam}) or\nimplausible ({n_imp})\nmarker data"),
        (f"Left-handed: {k(hl)},\n{len(hl)} trials (left arm);\nchecked in the\nreplication only",
         f"Set aside: {len(hr) - len(hana)} trial, no\nmedial epicondyle\nmarker"),
        (None, f"Excluded: {k(lex)}, {len(lex)} trials,\nperinatal stroke"),
    )
    for c, x in enumerate(cols):
        ax.text(x, H - 1.0, titles[c], ha="left", va="top", fontsize=7.5, fontweight="bold")
        xm = x + MW / 2
        fills = ("#ffffff", "#ffffff", "#eef4fa" if c == 1 else "#fbeee6")
        for (y, body), fc in zip(((yA, mains[c][0]), (yB, mains[c][1]), (yC, mains[c][2])), fills):
            if body:
                box(x, y, MW, hM, body, fc=fc)
        ys = [yA] + ([yB] if mains[c][1] else []) + [yC]
        for a, b in zip(ys[:-1], ys[1:]):
            arrow((xm, a), (xm, b + hM))
        for s, (ytop, ybot) in enumerate(((yA, yB + hM), (yB, yC + hM))):
            body = sides[c][s]
            if not body:
                continue
            ymid = (ytop + ybot) / 2 if not (c == 2 and s == 1) else (yA + yC + hM) / 2
            ax.plot([xm, x + MW + GAP], [ymid, ymid], color=INK, lw=0.7)
            side(x + MW + GAP, ymid, body)
    ax.text(cols[2] + MW + GAP, yC + hM / 2, "mirrored; compared\nwith the right-arm\nhealthy group", ha="left",
            va="center", fontsize=7, linespacing=1.3, color="#555555", style="italic")
    save(fig, "fig0_participant_flow")


def fig1(table=DEFAULT_TABLE):
    import myohemi.controller.drinking as D
    T = load_full(table)
    nh = T[T.group == "healthy"].subject.nunique()
    ns = T[(T.group == "stroke") & (T.weakness != "none")].subject.nunique()
    syn = D.DEFICITS["stroke"]["synergy"]["elbow_flexor"]
    cc = D.DEFICITS["stroke"]["cocontraction"][("elbow_flexor", "elbow_extensor")]
    L = pd.read_csv(os.path.join(OUT, "posture", "left_replication.csv"), dtype={"subject": str})
    nl = L[L.group == "stroke"].subject.nunique()
    H = 114
    fig = plt.figure(figsize=(WIDTH, H * MM))
    ax = fig.add_axes((0, 0, 1, 1))                  # data units are mm on the page
    ax.set_xlim(0, 160)
    ax.set_ylim(0, H)
    ax.axis("off")
    W, X = 36.0, (0.8, 41.6, 82.4, 123.2)
    Y1, H1, Y2, H2, Y3, H3 = 86, 23.5, 46.5, 25.5, 0.8, 35.5   # rows: measured, model, evaluation and bench

    def box(x, y, w, h, title, body, fc="#ffffff", size=7.5):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=1.5", fc=fc, ec=INK, lw=0.6))
        ax.text(x + w / 2, y + h - 1.6, title, ha="center", va="top", fontsize=size, fontweight="bold")
        ax.text(x + w / 2, y + h - 6.2, body, ha="center", va="top", fontsize=7, linespacing=1.3)

    def arrow(p, q):
        ax.add_patch(FancyArrowPatch(p, q, arrowstyle="-|>", mutation_scale=7, lw=0.7, color=INK,
                                     shrinkA=0, shrinkB=0))

    def dashed(xs, ys):
        """Dashed path ending downwards in a solid arrow head."""
        ax.plot(xs, [*ys[:-1], ys[-1] + 2], color=INK, lw=0.7, ls=(0, (3, 2)))
        arrow((xs[-1], ys[-1] + 2.2), (xs[-1], ys[-1]))

    def note(x, y, t, **k):
        ax.text(x, y, t, fontsize=7, color="#555555", **k)

    note(X[0], Y1 + H1 + 1, "Measured", va="bottom", style="italic")
    note(X[0], Y2 + H2 + 1, "Model", va="bottom", style="italic")
    box(X[0], Y1, W, H1, "MHH drinking task", f"markers, surface EMG\n(10 channels), right arm\n{nh} healthy, {ns} chronic\n"
        "stroke; Pick and Drink\nframes hand-labelled")
    box(X[1], Y1, W, H1, "Markers", "Z-up lab frame\nnames assigned by\nposition (acromion,\nforearm clusters)")
    box(X[2], Y1, W, H1, "Inverse kinematics", "MyoArm (myo_sim 0.2.5)\n+ trunk from the\nchest plate; sterno-\n"
        "clavicular joints free")
    box(X[3], Y1, W, H1, "Measured posture", "joint angles, trunk lean,\nwrist position at Pick\nand Drink\n(subject means)",
        fc="#eef4fa")
    box(X[0], Y2, W, H2, "Musculoskeletal model", "MyoArm + trunk + neck,\nsimilarity-scaled per\nsubject; 0.25 kg glass\n"
        "on the hand; wrist held\nat neutral (Drink)", size=7)
    box(X[1], Y2, W, H2, "Controller", "static posture optimi-\nsation: effort + force\nreserve; calibrated on\n"
        "healthy subjects (w, trunk\nfactor, rim height)")
    box(X[2], Y2, W, H2, "Deficits (literature)", f"weakness (Dewald &\nBeer 2001); flexor\nsynergy, gain {syn:g};\n"
        f"elbow co-contraction {cc:g}\n(both models)", fc="#fbeee6")
    box(X[3], Y2, W, H2, "Predicted posture", "Pick: measured wrist\ntarget; Drink: task-\ndefined sip (lips on rim;\n"
        "head and wrist height\npredicted)", fc="#fbeee6")
    for i in range(3):
        arrow((X[i] + W, Y1 + H1 / 2), (X[i + 1], Y1 + H1 / 2))
        arrow((X[i] + W, Y2 + H2 / 2), (X[i + 1], Y2 + H2 / 2))
    ym, xs, xm = Y2 + H2 + 7, X[2] + W / 2, X[0] + W / 2     # segment scaling: IK -> musculoskeletal model
    dashed([xs, xs, xm, xm], [Y1, ym, ym, Y2 + H2])
    note((xs + xm) / 2, ym + 0.8, "segment scaling", va="bottom", ha="center")
    dashed([X[3] + W / 2] * 2, [Y1, Y2 + H2])
    note(X[3] + W / 2 + 1.2, ym, "Pick target", va="center")
    we = X[2] + W - X[0]
    box(X[0], Y3, we, H3, "Evaluation (no parameter fitted to the stroke group)", "", fc="#f2f2f2")
    wi = (we - 6) / 2
    for x, t, b in ((X[0] + 2, "Main: right arms", f"{ns} with stroke vs {nh} healthy; also ablation\nby deficit, muscle activity vs "
                     "MHH EMG,\narm-support studies (Ellis 2017,\nPrange 2009)"),
                    (X[0] + 4 + wi, "Replication: left arms, mirrored", f"{nl} more with stroke vs the same\n{nh} healthy; frozen "
                     "model, analysis\nplan fixed in advance")):
        box(x, Y3 + 8.5, wi, H3 - 15, t, b, size=7)
    note(X[0] + we / 2, Y3 + 4.2, "stroke − healthy differences, measured vs model (Mann–Whitney, bootstrap CI)",
         va="center", ha="center")
    box(X[3], Y3, W, H3, "Test bench", "assistance law τ(x) added,\nstroke model re-solves\n\nstatic: Pick and Drink,\n"
        "scorecard per controller\n\ndynamic: Pick → Drink\nmovement and hold", fc="#e8f5f0")
    arrow((X[3] + 5, Y2), (X[2] + W - 5, Y3 + H3))
    arrow((X[3] + W / 2, Y2), (X[3] + W / 2, Y3 + H3))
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
    g.segid = sc.ngeom                           # mjv_initGeom leaves it uninitialised: random crashes otherwise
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
    imgs = {}
    for g in ("healthy", "stroke"):
        m, P, x = _sip_pose(picks[g])
        for view, az in (("front", 90), ("side", 180)):         # front and right side
            imgs[g, view] = _render(m, P, x, rim, az, width=1350, height=1500)
    # one crop window per view (same for both models, so the postures stay comparable), same scale everywhere
    win = {}
    for view in ("front", "side"):
        used = np.any([(imgs[g, view] < 250).any(axis=2) for g in ("healthy", "stroke")], axis=0)
        c = np.flatnonzero(used.any(axis=0))
        win[view] = max(c[0] - 10, 0), min(c[-1] + 10, used.shape[1])
    rows = np.flatnonzero(np.any([(i < 250).any(axis=(1, 2)) for i in imgs.values()], axis=0))
    r0, r1 = max(rows[0] - 10, 0), rows[-1] + 1
    order = [(g, v) for g in ("healthy", "stroke") for v in ("front", "side")]
    wpx = [win[v][1] - win[v][0] for _, v in order]
    gap, left, top, bottom = 2.0, 0.5, 10.0, 12.0                # mm
    scale = (160 - 2 * left - 3 * gap) / sum(wpx)                # mm per pixel
    hi = (r1 - r0) * scale
    Ht = hi + top + bottom
    fig = plt.figure(figsize=(WIDTH, Ht * MM))
    xp, span = left, {}
    for (g, v), w in zip(order, wpx):
        ax = fig.add_axes((xp / 160, bottom / Ht, w * scale / 160, hi / Ht))
        ax.imshow(imgs[g, v][r0:r1, win[v][0]:win[v][1]], aspect="auto", interpolation="none")
        ax.axis("off")
        fig.text((xp + w * scale / 2) / 160, (bottom + hi + 0.8) / Ht, v, ha="center", va="bottom", fontsize=7.5)
        span.setdefault(g, [xp, 0])[1] = xp + w * scale
        xp += w * scale + gap
    for g in ("healthy", "stroke"):
        row, mid = picks[g], sum(span[g]) / 320
        who = f"healthy model (healthy subject {row.subject})" if g == "healthy" else f"stroke model (participant {row.subject})"
        fig.text(mid, 1 - 0.8 / Ht, who, ha="center", va="top", fontsize=8, fontweight="bold",
                 color=HEALTHY if g == "healthy" else STROKE)
        fig.text(mid, (bottom - 1.5) / Ht,
                 f"shoulder elevation {row.base_pred_shoulder_elv:.0f}°, elbow flexion {row.base_pred_elbow_flexion:.0f}°\n"
                 f"trunk lateral lean {row.base_pred_trunk_lateral:.0f}°, neck flexion {row.base_pred_neck_flexion:.0f}°"
                 .replace("-", "−"), ha="center", va="top", fontsize=7.5, color=INK, linespacing=1.3)
        NUM.add("Fig 2 (renders)", f"{g} representative subject, sip shoulder elevation (deg)", row.base_pred_shoulder_elv,
                path, f"phase drink, group {g}, subject {row.subject}, baseline (no assistance)")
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
    fig = plt.figure(figsize=(WIDTH, 186 * MM), layout="constrained")
    fig.get_layout_engine().set(h_pad=0.06)
    subs = fig.subfigures(2, 1, hspace=0.02)
    axs = np.vstack([sf.subplots(2, 4) for sf in subs])
    for sf, t in zip(subs, ("Pick", "Drink")):
        sf.suptitle(t, fontsize=8.5, fontweight="bold")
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
            ax.set_title(f"{'pron.-supination' if key == 'pro_sup' else LABEL[key]}\nRMS {rms:.1f}, bias {bias:+.1f}".replace("-", "−")
                         .replace("pron.−", "pron.-"), fontsize=7)
            ax.set_xlabel(f"measured ({u})", fontsize=7.5)
            ax.set_ylabel(f"model ({u})", fontsize=7.5)
            ax.locator_params(nbins=4, steps=[1, 2, 5, 10])
            NUM.add("Fig 3 (healthy fit)", f"{ph} {LABEL[key]}: RMS model − measured, subject means ({u})", rms, table,
                    f"group healthy, phase {ph}, n {len(x)} subjects")
            NUM.add("Fig 3 (healthy fit)", f"{ph} {LABEL[key]}: bias model − measured ({u})", bias, table,
                    f"group healthy, phase {ph}")
    save(fig, "fig3_healthy_fit")


# ---------------------------------------------------------------- Fig 4 / Table 2: stroke − healthy
FIG4_MEASURES = ("shoulder_elv", "elbow_flexion", "trunk_lateral", "trunk_forward", "neck_flexion",
                 "wrist_up_mm", "wrist_forward_mm")
SERIES = (("meas", "measured", dict(marker="o", color=INK, mfc=INK)),
          ("nodeficit", "model, no deficit", dict(marker="s", color="#555555", mfc="white")),
          ("model", "model, full (stroke)", dict(marker="D", color=STROKE, mfc="white")))


def _cols(R, s):
    return {"meas": ("diff_meas", "diff_meas_ci_lo", "diff_meas_ci_hi"),
            "nodeficit": ("diff_nodeficit", "diff_nodeficit_ci_lo", "diff_nodeficit_ci_hi"),
            "model": ("diff_model", "diff_model_ci_lo", "diff_model_ci_hi")}[s]


BREAK = {"trunk_lateral": "trunk\nlateral lean", "trunk_forward": "trunk\nforward lean", "neck_flexion": "neck flexion",
         "shoulder_elv": "shoulder\nelevation", "elbow_flexion": "elbow\nflexion", "wrist_up_mm": "wrist\nheight",
         "wrist_forward_mm": "wrist\nforward"}


def _forest(ax, R, measures, show_legend=False, nrows=None):
    """nrows: rows the axis is sized for, so that panels side by side share their row height."""
    yt, yl = [], []
    for i, k in enumerate(measures):
        r = R[R.measure == k]
        y0 = -i
        yt.append(y0)
        model_only = r.diff_meas.isna().all() if len(r) else True
        yl.append(BREAK.get(k, LABEL[k]) + ("\n(not measured)" if model_only and len(r) else ""))
        if i % 2 == 0:                                     # shaded rows tie labels, markers and p together
            ax.axhspan(y0 - 0.5, y0 + 0.5, xmin=-0.01, xmax=1.27, color="#f1f1f1", lw=0, zorder=-1, clip_on=False)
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
            ax.text(1.02, y0, f"p = {r.p_mannwhitney:.3f}", transform=ax.get_yaxis_transform(), fontsize=7,
                    va="center", ha="left", color=INK)
    ax.axvline(0, color=GREY, lw=0.6, zorder=0)
    ax.set_yticks(yt)
    ax.set_yticklabels(yl)
    ax.set_ylim(-(nrows or len(measures)) + 0.5, 0.5)
    ax.tick_params(axis="y", length=0)
    ax.spines["left"].set_visible(False)


def fig4(table=DEFAULT_TABLE):
    sp = stats_path(table)
    R = pd.read_csv(sp)
    ang = [k for k in FIG4_MEASURES if unit(k) == "deg"]
    pos = [k for k in FIG4_MEASURES if unit(k) == "mm"]
    fig = plt.figure(figsize=(WIDTH, 108 * MM))
    gs = fig.add_gridspec(2, 2, height_ratios=[len(ang), len(pos)], width_ratios=[1.15, 1], hspace=0.38,
                          wspace=0.66, left=0.145, right=0.895, top=0.905, bottom=0.145)
    for c, ph in enumerate(("drink", "pick")):
        Rp = R[R.phase == ph]
        a1, a2 = fig.add_subplot(gs[0, c]), fig.add_subplot(gs[1, c])
        _forest(a1, Rp, [k for k in ang if not (ph == "pick" and k == "neck_flexion")], show_legend=(c == 0),
                nrows=len(ang))
        _forest(a2, Rp, pos)
        a1.set_xlabel("stroke − healthy (deg)")
        a2.set_xlabel("stroke − healthy (mm)")
        n = Rp.iloc[0]
        a1.set_title(f"{'Drink (sip): main test' if ph == 'drink' else 'Pick (wrist target given)'}\n"
                     f"n = {int(n.n_stroke)} stroke, {int(n.n_healthy)} healthy subjects", fontsize=8)
        fig.text(0.005 if c == 0 else 0.515, 0.99, "ab"[c], fontweight="bold", fontsize=9, va="top")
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
    fig.legend(h, l, loc="upper center", ncol=3, bbox_to_anchor=(0.5, 0.062), handletextpad=0.3, columnspacing=1.5)
    save(fig, "fig4_stroke_minus_healthy")


def table2(table=DEFAULT_TABLE):
    sp = stats_path(table)
    R = pd.read_csv(sp)

    def ci(r, c, lo, hi, d=1):
        return "--" if pd.isna(r[c]) else f"{r[c]:.{d}f} [{r[lo]:.{d}f}, {r[hi]:.{d}f}]"
    L = [r"\begin{table*}[t]", r"\centering", r"\small",
         r"\caption{Stroke $-$ healthy differences of subject means, measured and modelled. Brackets: 95\% bootstrap "
         r"CI (10\,000 resamples, subjects resampled within group). $p$: two-sided Mann--Whitney $U$ on the measured "
         r"subject means. No deficit: the healthy model run on the stroke group's trials; full: the stroke model "
         r"(weakness and flexor synergy; elbow co-contraction is shared by both models). Drink shoulder elevation "
         r"is the measure on which the model is judged; all $p$ values are descriptive and uncorrected. Model intervals "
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
FIG5_CONFIGS = (("healthy", "free", "no deficit"), ("weak_only", "free", "weakness"),
                ("syn_only", "free", "synergy"), ("stroke", "free", "full model"),
                ("stroke", "0.0", "full, lean 0"))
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
    fig, axs = plt.subplots(2, 3, figsize=(WIDTH, 112 * MM), sharex=True)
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
                ax.text(i, ax.get_ylim()[1], f"{(~G.ok).sum()} failed", ha="center", fontsize=7)
            NUM.add("Fig 5 (ablation, Drink)", f"{name}: {LABEL.get(key, key)} mean "
                    f"({'' if key == 'cost' else unit(key)})", ok[key].mean(), p1 if mdl in ("healthy", "stroke") else p2,
                    f"model {mdl}, lean_set {ls}, n {len(ok)}/{len(G)} ok")
        if key in Rd.index and not pd.isna(Rd.loc[key, "stroke_meas"]):
            r = Rd.loc[key]
            ax.axhline(r.stroke_meas, color=STROKE, lw=0.8, ls="--", zorder=1)
            ax.axhline(r.healthy_meas, color=HEALTHY, lw=0.8, ls="--", zorder=1)
        ax.set_xticks(xs)
        ax.set_xticklabels([c[2] for c in FIG5_CONFIGS], rotation=40, ha="right", rotation_mode="anchor")
        ax.set_ylabel("cost (a.u.)" if key == "cost" else unit(key))
        ax.set_title(LABEL.get(key, "cost at the solution") + (" (not measured)" if key == "neck_flexion" else ""))
    from matplotlib.lines import Line2D
    hl = [Line2D([], [], color=STROKE, ls="--", lw=0.8, label="stroke group, measured (mean of subject means)"),
          Line2D([], [], color=HEALTHY, ls="--", lw=0.8, label="healthy subjects, measured"),
          Line2D([], [], marker="o", ls="none", mfc="none", mec=STROKE, ms=3.5, label="stroke-model variant, one participant"),
          Line2D([], [], marker="o", ls="none", mfc="none", mec=HEALTHY, ms=3.5, label="healthy model, same participant"),
          Line2D([], [], color=INK, lw=1.6, label="mean")]
    fig.legend(handles=hl, loc="lower center", ncol=2, bbox_to_anchor=(0.5, 0.0))
    fig.tight_layout(rect=(0, 0.125, 1, 1), h_pad=1.0)
    save(fig, "fig5_ablation_drink")


# ---------------------------------------------------------------- Fig 6: EMG pattern
EMG_LABEL = {"deltoid_clav": "deltoid (clav.)", "biceps": "biceps", "triceps": "triceps",
             "flex_dig_sup": "flex. dig. sup.", "ext_digitorum": "ext. digitorum", "brachioradialis": "brachioradialis",
             "flex_carpi_uln": "flex. carpi uln.", "ext_carpi_uln": "ext. carpi uln.", "pronator_teres": "pronator teres",
             "flex_carpi_rad": "flex. carpi rad."}


def fig6():
    p = os.path.join(OUT, "emg_audit", "emg_pattern_model_vs_emg.csv")
    E = pd.read_csv(p)
    fig, ax = plt.subplots(figsize=(WIDTH, 80 * MM), layout="constrained")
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
        ax.text(i + 0.12, top * 0.22, "healthy\nmodel 0", fontsize=7, ha="center", va="top", color=STROKE)
    for i, r in E.iterrows():
        if r.emg_p < 0.05:
            ax.text(i, 1.0, "*", transform=ax.get_xaxis_transform(), ha="center", va="bottom", fontsize=10)
    ax.set_yscale("log")
    ax.set_ylim(0.3, top)
    ax.yaxis.set_major_formatter(lambda v, _: f"{v:g}")      # plain labels: exponents would print below MIN_PT
    ax.set_xticks(x)
    ax.set_xticklabels([EMG_LABEL.get(c, c) for c in E.channel], rotation=35, ha="right", rotation_mode="anchor")
    ax.set_ylabel("stroke / healthy activity (ratio, log)")
    ax.set_xlim(-0.6, len(E) - 0.4)
    from matplotlib.lines import Line2D
    h, l = ax.get_legend_handles_labels()
    h.append(Line2D([], [], ls="none", marker="$*$", color=INK, ms=6))
    l.append("EMG stroke vs healthy, Mann–Whitney p < 0.05")
    ax.legend(h, l, loc="lower left", bbox_to_anchor=(0.0, 1.05), handletextpad=0.2, ncol=3, columnspacing=1.2)
    rho, pr = spearmanr(E.emg_ratio[fin], E.model_ratio[fin])
    ax.text(0.98, 0.04, f"rank ρ = {rho:.2f} (p = {pr:.2f}, {fin.sum()} channels)", transform=ax.transAxes,
            ha="right", fontsize=7.5)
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
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(WIDTH, 78 * MM), layout="constrained")
    fig.get_layout_engine().set(wspace=0.06)
    # (a) Ellis 2017: biceps vs abduction load, ratio to the unloaded value (core: linear synergy, wrist held,
    # robot assisting shoulder elevation only)
    C = E[(E.form == "linear") & (E.wrist == "held") & (E.support == "elv_only")]
    el = C[C.elbow == 110].sort_values("L")
    L = 100 * el.L.to_numpy()
    a1.plot(L, el.ellis_biceps / el.ellis_biceps.iloc[0], "-o", color=INK, ms=4, label="Ellis 2017, participants (median)")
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
    a1.set_xlabel("abduction load (% of maximal torque)")
    a1.set_ylabel("biceps activity (ratio to 0% load)")
    a1.set_ylim(0, max(ymax, (el.ellis_biceps / el.ellis_biceps.iloc[0]).max()) * 1.95)
    a1.set_xticks(L)
    a1.set_xticklabels([f"{v:g}" for v in L])
    a1.legend(h, l, loc="upper left", handletextpad=0.3)
    a1.set_title("Fixed posture, stroke model vs Ellis 2017")
    panel_letter(a1, "a", x=-0.12)
    # (b) Prange 2009-style supported reach (Pick, trunk held), stroke model: activity relative to no support
    S = P[(P.group == "stroke") & (P.ok)]
    S0 = S[S.fraction == 0.0]
    mus = (("a_deltoid_clavicular", "deltoid (clav.)", STROKE, "o"), ("a_biceps", "biceps", HEALTHY, "s"),
           ("a_triceps", "triceps", GREEN, "^"), ("a_brachioradialis", "brachioradialis", INK, "D"))
    a2.axhspan(50, 75, color="#dddddd", zorder=0, lw=0)
    a2.text(0.55, 62.5, "Prange 2009: 25–50%\nlower in 5 of 6 muscles\n(fraction not reported)",
            fontsize=7, va="center", linespacing=1.05)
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
    a2.set_xlabel("gravity support of shoulder elevation (fraction)")
    a2.set_ylabel("activity (% of unsupported)")
    a2.set_ylim(-5, 195)
    a2.legend(loc="upper left", handletextpad=0.3, ncol=2, columnspacing=0.8)
    a2.set_title(f"Supported reach (Pick), stroke model, n = {n}")
    panel_letter(a2, "b", x=-0.12)
    save(fig, "fig7_arm_support_validation")


# ---------------------------------------------------------------- Fig 8: bench example
BENCH = (("gravity50", "gravity\n50%"), ("gravity100", "gravity\n100%"), ("elbow_extension_assist", "elbow ext.\ntorque"))
FIG8_MEASURES = (("rel_cost", "cost (% change)"), ("delta_pred_shoulder_elv", "shoulder elevation (deg)"),
                 ("delta_pred_elbow_flexion", "elbow flexion (deg)"), ("delta_pred_trunk_lateral", "trunk lateral lean (deg)"),
                 ("delta_pred_neck_flexion", "neck flexion (deg)"), ("delta_pred_wrist_up_mm", "wrist height (mm)"))


def fig8():
    fig, axs = plt.subplots(2, 3, figsize=(WIDTH, 100 * MM))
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
        ax.set_xticklabels([b[1] for b in BENCH])
        ax.set_ylabel("change (" + ylab.split(" (")[1].replace("% change)", "%)"))
        ax.set_title(ylab.split(" (")[0])
    from matplotlib.patches import Patch
    fig.legend(handles=[Patch(fc="none", ec=HEALTHY, label=f"healthy model, healthy subjects (n = {ngroup['healthy']})"),
                        Patch(fc="none", ec=STROKE, hatch="////", label=f"stroke model, stroke group (n = {ngroup['stroke']})")],
               loc="lower center", ncol=2, bbox_to_anchor=(0.5, 0.0))
    fig.tight_layout(rect=(0, 0.06, 1, 1), h_pad=0.8)
    print("fig8 solve status:", "; ".join(notes))
    save(fig, "fig8_bench_controllers")


# ---------------------------------------------------------------- driver
ITEMS = ("fig0", "fig1", "fig2", "table1", "fig3", "fig4", "table2", "fig5", "fig6", "fig7", "fig8")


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
    fn = {"fig0": lambda: fig0(table), "fig1": lambda: fig1(table), "fig2": fig2, "table1": table1, "fig3": lambda: fig3(table),
          "fig4": lambda: fig4(table), "table2": lambda: table2(table), "fig5": lambda: fig5(table),
          "fig6": fig6, "fig7": fig7, "fig8": fig8}
    for i in items:
        fn[i]()
    if not a.only:                                   # numbers.md only from a complete run
        NUM.write(table)


if __name__ == "__main__":
    main()
