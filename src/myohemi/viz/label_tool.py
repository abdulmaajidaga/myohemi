"""
Interactive Pick / Drink / Place labeller for the left-arm trials (decision.md §17;
docs/LEFT_ARM_LABELLING.md). A human chooses every frame; this tool detects nothing.

    MUJOCO_GL= python -m myohemi.viz.label_tool              # first unlabelled trial
    python -m myohemi.viz.label_tool --trial S7_12_1         # start at a trial
    python -m myohemi.viz.label_tool --reference 03_12_2     # view a labelled right-arm trial (read-only)

Window: wrist speed, wrist height and elbow flexion against frame (left), and the
markers at the cursor frame as a 3D stick figure (right), so you can see the hand
at the glass or at the mouth.

Keys (click in the window first so it has focus):
    click on a panel      move the cursor to that frame
    left / right          cursor -1 / +1 frame        shift+left/right  -10 / +10
    1 / 2 / 3             set Pick / Drink / Place at the cursor (saved at once)
    0                     clear this trial's three labels
    n / b                 next / previous trial
    u                     next unlabelled trial
    toolbar magnifier     zoom; 'h' (home) to reset

Labels go to data/phase_indices/left_phase_indices.json (created from the template
the first time); the template itself is never written. Order Pick < Drink < Place
is checked and a violation is shown in red, never corrected.
"""
import argparse
import json
import os
import shutil

import matplotlib
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.ticker import MultipleLocator  # noqa: E402

from myohemi.data.audit import COHORT_EXCLUDED, list_trials, read_raw, subject_of  # noqa: E402
from myohemi.data.mirror import left_arm_trials, load_mirrored, trial_name  # noqa: E402
from myohemi.utils.config import get_path, get_project_root  # noqa: E402
from myohemi.viz.phase_label_aid import TEMPLATE, signals  # noqa: E402

LABELS = os.path.join(get_project_root(), "data", "phase_indices", "left_phase_indices.json")
NAMES = ("Pick", "Drink", "Place")
COLORS = ("#d1495b", "#2a9d8f", "#e9a03b")
INK, INK2, SERIES = "#191919", "#666666", "#257de0"
# stick figure: chains of marker groups (centroid of each group)
CHAINS = [(("SA_1", "SA_2", "SA_3"), ("ELB_L",), ("WRA", "WRB"))]
CLOUDS = {"head": ("H_1", "H_2", "H_3", "H_4", "H_5", "H_6"), "chest": ("CS_1", "CS_2", "CS_3", "CS_4"),
          "forearm": ("RU_1", "RU_2", "RU_3", "RU_4"), "acromion": ("SA_1", "SA_2", "SA_3")}


def load_labels(path=None):
    path = path or LABELS     # read at call time (tests repoint the module global)
    if not os.path.exists(path):
        shutil.copyfile(TEMPLATE, path)
    with open(path) as f:
        return json.load(f)


def save_labels(doc, path=None):
    path = path or LABELS
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(doc, f, indent=4)
        f.write("\n")
    os.replace(tmp, path)


def centroid(M, names, i):
    pts = [M[n][i] for n in names if n in M and np.all(np.isfinite(M[n][i]))]
    return np.mean(pts, axis=0) if pts else np.full(3, np.nan)


class Labeller:
    def __init__(self, trials, doc, readonly=False):
        self.trials, self.doc, self.readonly = trials, doc, readonly   # trials: [(name, group, M, S, title)]
        self.k, self.cur = 0, 0
        self.fig = plt.figure(figsize=(17, 9))
        gs = self.fig.add_gridspec(3, 2, width_ratios=(2.3, 1), hspace=0.12, wspace=0.08,
                                   left=0.05, right=0.98, top=0.9, bottom=0.08)
        self.axs = [self.fig.add_subplot(gs[0, 0])]
        self.axs += [self.fig.add_subplot(gs[r, 0], sharex=self.axs[0]) for r in (1, 2)]
        self.ax3 = self.fig.add_subplot(gs[:, 1], projection="3d")
        self.fig.canvas.mpl_connect("button_press_event", self.on_click)
        self.fig.canvas.mpl_connect("key_press_event", self.on_key)
        for key in ("keymap.back", "keymap.forward", "keymap.save"):     # free arrows / 's'
            plt.rcParams[key] = []
        self.draw_trial()

    # ---------- state ----------
    @property
    def t(self):
        return self.trials[self.k]

    def labels(self):
        if self.readonly:
            return self.t[5]
        return self.doc.get(self.t[0] + ".csv") or [None, None, None]

    def set_label(self, j, val):
        if self.readonly:
            return
        lab = list(self.labels())
        lab[j] = val
        self.doc[self.t[0] + ".csv"] = lab
        save_labels(self.doc)

    # ---------- drawing ----------
    def draw_trial(self):
        name, g, M, S, title = self.t[:5]
        n = len(S["speed"])
        self.cur = min(self.cur, n - 1)
        panels = [("wrist speed (mm/s)", S["speed"]), ("wrist height (mm)", S["wrist_z"]),
                  ("elbow flexion (deg)", S["elbow"])]
        self.vlines, self.cursors = [], []
        for ax, (ylab, y) in zip(self.axs, panels):
            ax.clear()
            if y is None:
                ax.text(0.5, 0.5, "IK output not found (run python -m myohemi.kinematics.ik_left)",
                        transform=ax.transAxes, ha="center", color=INK2)
            else:
                ax.plot(np.arange(len(y)), y, color=SERIES, lw=1.3)
            ax.set_ylabel(ylab, color=INK, fontsize=9)
            ax.xaxis.set_major_locator(MultipleLocator(50))
            ax.xaxis.set_minor_locator(MultipleLocator(10))
            ax.grid(which="major", axis="x", color="#cccccc", lw=0.8)
            ax.grid(which="minor", axis="x", color="#eeeeee", lw=0.5)
            ax.tick_params(labelsize=8, colors=INK2)
            self.cursors.append(ax.axvline(self.cur, color=INK, lw=1))
            self.vlines.append([ax.axvline(0, color=c, ls="--", lw=1.6, visible=False) for c in COLORS])
        self.axs[0].legend([Line2D([], [], color=c, ls="--", lw=1.6) for c in COLORS], [f"{nm} (key {j + 1})" for j, nm in enumerate(NAMES)],
                           loc="upper right", fontsize=8, frameon=False)
        for ax in self.axs[:-1]:
            ax.tick_params(labelbottom=False)
        self.axs[-1].set_xlabel("frame (200 Hz, 0 = first data row)", fontsize=9)
        self.axs[0].set_xlim(0, n - 1)
        self.title = title
        # fixed 3D limits for the trial
        allp = np.concatenate([M[m] for m in M if not m.startswith("Cylinder")], axis=0)
        allp = allp[np.all(np.isfinite(allp), axis=1)]
        c, r = 0.5 * (allp.min(0) + allp.max(0)), 0.5 * (allp.max(0) - allp.min(0)).max()
        self.lims = [(c[i] - r, c[i] + r) for i in range(3)]
        self.update()

    def update(self):
        name, g, M, S, _ = self.t[:5]
        lab = self.labels()
        for row in self.vlines:
            for j, ln in enumerate(row):
                if lab[j] is not None:
                    ln.set_xdata([lab[j], lab[j]])
                    ln.set_visible(True)
                else:
                    ln.set_visible(False)
        for cl in self.cursors:
            cl.set_xdata([self.cur, self.cur])
        vals = [v for v in lab if v is not None]
        bad = len(vals) > 1 and any(a >= b for a, b in zip(vals, vals[1:])) or \
            (all(v is not None for v in lab) and not lab[0] < lab[1] < lab[2])
        done = sum(1 for tr in self.trials if self.readonly or
                   all(v is not None for v in (self.doc.get(tr[0] + ".csv") or [None])))
        txt = "   ".join(f"{nm} {v if v is not None else '—'}" for nm, v in zip(NAMES, lab))
        self.fig.suptitle(f"[{self.k + 1}/{len(self.trials)}]  {name}  {self.title}\n"
                          f"{txt}   |   cursor {self.cur} ({self.cur / 200:.2f} s)   |   "
                          f"{done}/{len(self.trials)} trials complete"
                          + ("   |   ORDER: need Pick < Drink < Place" if bad else ""),
                          x=0.01, ha="left", fontsize=11, color="#c0392b" if bad else INK)
        self.draw3d()
        self.fig.canvas.draw_idle()

    def draw3d(self):
        name, g, M, S, _ = self.t[:5]
        i, ax = self.cur, self.ax3
        ax.clear()
        for key, names in CLOUDS.items():
            P = np.array([M[n][i] for n in names if n in M])
            P = P[np.all(np.isfinite(P), axis=1)] if len(P) else P
            if len(P):
                ax.scatter(P[:, 0], P[:, 1], P[:, 2], s=14, color=INK2)
        for chain in CHAINS:
            P = np.array([centroid(M, grp, i) for grp in chain])
            ax.plot(P[:, 0], P[:, 1], P[:, 2], color=SERIES, lw=3, marker="o")
        w = centroid(M, ("WRA", "WRB"), i)
        if np.all(np.isfinite(w)):
            ax.plot([w[0], w[0]], [w[1], w[1]], [self.lims[2][0], w[2]], color="#bbbbbb", lw=0.8, ls=":")
        ax.set_xlim(*self.lims[0]); ax.set_ylim(*self.lims[1]); ax.set_zlim(*self.lims[2])
        ax.set_box_aspect((1, 1, 1))
        ax.set_xlabel("X (to left)", fontsize=8); ax.set_ylabel("Y (-Y anterior)", fontsize=8)
        ax.set_zlabel("Z (up)", fontsize=8)
        ax.tick_params(labelsize=6)
        ax.set_title(f"markers at frame {i} (mirrored to a right arm)\n"
                     "blue: acromion–elbow–wrist; grey: head, chest, forearm", fontsize=9)

    # ---------- events ----------
    def on_click(self, ev):
        if ev.inaxes in self.axs and ev.xdata is not None and self.fig.canvas.toolbar.mode == "":
            self.cur = int(round(np.clip(ev.xdata, 0, len(self.t[3]["speed"]) - 1)))
            self.update()

    def goto(self, k):
        self.k = k % len(self.trials)
        self.cur = 0
        self.draw_trial()

    def on_key(self, ev):
        n = len(self.t[3]["speed"])
        step = {"left": -1, "right": 1, "shift+left": -10, "shift+right": 10}
        if ev.key in step:
            self.cur = int(np.clip(self.cur + step[ev.key], 0, n - 1))
            self.update()
        elif ev.key in ("1", "2", "3"):
            self.set_label(int(ev.key) - 1, self.cur)
            self.update()
        elif ev.key == "0":
            for j in range(3):
                self.set_label(j, None)
            self.update()
        elif ev.key == "n":
            self.goto(self.k + 1)
        elif ev.key == "b":
            self.goto(self.k - 1)
        elif ev.key == "u":
            for d in range(1, len(self.trials) + 1):
                kk = (self.k + d) % len(self.trials)
                lab = self.doc.get(self.trials[kk][0] + ".csv") or [None]
                if any(v is None for v in lab):
                    self.goto(kk)
                    return


def left_trials(ik_dir, include_excluded=True):
    out = []
    for g, folder, p in left_arm_trials():
        excl = subject_of(p) in COHORT_EXCLUDED
        if excl and not include_excluded:
            continue
        name = trial_name(p)
        M = load_mirrored(p)
        S = signals(M, os.path.join(ik_dir, g, name + ".csv"))
        title = f"{g}, left arm (mirrored)" + ("  — excluded from cohort, labelling optional" if excl else "")
        out.append((name, g, M, S, title, None))
    return out


def reference_trial(name, ik_dir):
    ph = {}
    for g in ("healthy", "stroke"):
        with open(get_path(f"phase_indices_{g}")) as f:
            ph.update(json.load(f))
    for g, folder, p in list_trials():
        if trial_name(p) == name and folder == "":
            M = read_raw(p)
            S = signals(M, os.path.join(ik_dir, g, name + ".csv"))
            return [(name, g, M, S, f"{g}, right arm, EXISTING labels (read-only)", ph[name + ".csv"])]
    raise SystemExit(f"no top-level right-arm trial {name}")


def main(argv=None):
    ap = argparse.ArgumentParser(description="Interactive Pick/Drink/Place labeller (left arms)")
    ap.add_argument("--trial", help="start at this trial, e.g. S7_12_1")
    ap.add_argument("--cohort-only", action="store_true", help="skip S6 and S18 (outside the cohort)")
    ap.add_argument("--reference", metavar="TRIAL", help="view a labelled right-arm trial, read-only")
    ap.add_argument("--ik-dir", default=None)
    a = ap.parse_args(argv)
    plt.switch_backend("TkAgg")      # after imports: phase_label_aid selects Agg at import
    out = get_path("output_dir")
    if a.reference:
        trials = reference_trial(a.reference, a.ik_dir or os.path.join(out, "ik4"))
        Labeller(trials, {}, readonly=True)
    else:
        doc = load_labels()
        trials = left_trials(a.ik_dir or os.path.join(out, "ik4_left"), not a.cohort_only)
        L = Labeller(trials, doc)
        names = [t[0] for t in trials]
        if a.trial:
            L.goto(names.index(a.trial))
        else:
            first = next((i for i, t in enumerate(trials)
                          if any(v is None for v in (doc.get(t[0] + ".csv") or [None]))), 0)
            L.goto(first)
        print(f"labels file: {LABELS}")
    print(__doc__.split("Keys")[1])
    plt.show()


if __name__ == "__main__":
    main()
