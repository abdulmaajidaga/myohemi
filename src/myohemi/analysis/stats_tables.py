"""Rows of Tables 2 and 3 and Supplementary Tables S2 and S3, generated from the committed outputs.

The tables in paper/v2 \\input these row files, so their numbers cannot drift from the statistics
(review R3, P-23). The generator is the review's script (review_r3/scripts/make_stats_tables.py, kept
as it was) with the comparison against hand-typed rows replaced by writing the rows. Rounding as in the
typed tables: degrees and mm to 1 decimal, p to 3 decimals; a value that rounds to -0.0 is printed 0.0
and listed on stdout.

Table 3 (calibration x cohort, review R3 P-4) reads output/paper/synergy_gain_uncertainty.csv,
synergy_excess_matched{,_left}.csv and output/posture/left_replication{,_pooled}_stats.csv as well.

    python -m myohemi.analysis.stats_tables     # -> paper/v2/tables/generated/{table2,table3,table4,tableS2,tableS3,tableS4,tableS5}_rows.tex

tests/test_stats_tables.py checks that the committed row files equal what this writes.
"""
from __future__ import annotations

import os
import sys

import pandas as pd

from myohemi.utils.config import get_project_root

ROOT = get_project_root()
STATS = os.path.join(ROOT, "output", "paper", "paper_stats.csv")
OUT_DIR = os.path.join(ROOT, "paper", "v2", "tables", "generated")

NAMES = {"shoulder_elv": "shoulder elevation (deg)", "elv_angle": "plane of elevation (deg)",
         "shoulder_rot": "shoulder rotation (deg)", "elbow_flexion": "elbow flexion (deg)",
         "pro_sup": "pronation--supination (deg)", "trunk_forward": "trunk forward lean (deg)",
         "trunk_lateral": "trunk lateral lean (deg)", "trunk_axial": "trunk axial rotation (deg)",
         "trunk_displacement_mm": "chest forward displacement (mm)", "wrist_medial_mm": "wrist medial (mm)",
         "wrist_forward_mm": "wrist forward (mm)", "wrist_up_mm": "wrist height (mm)",
         "neck_flexion": "neck flexion (deg)"}
S2_ORDER = ["shoulder_elv", "elv_angle", "shoulder_rot", "elbow_flexion", "pro_sup", "trunk_forward",
            "trunk_lateral", "trunk_axial", "trunk_displacement_mm", "wrist_medial_mm", "wrist_forward_mm",
            "wrist_up_mm"]
T2_ORDER = {"drink": ["shoulder_elv", "elbow_flexion", "trunk_lateral", "trunk_forward", "neck_flexion",
                      "wrist_up_mm", "wrist_forward_mm"],
            "pick": ["shoulder_elv", "elbow_flexion", "trunk_lateral", "trunk_forward", "wrist_up_mm",
                     "wrist_forward_mm"]}


def s_order(ph):
    return S2_ORDER + (["neck_flexion"] if ph == "drink" else [])


def f1(x):
    s = f"{x:.1f}"
    if s == "-0.0":
        s = "0.0"
    return s.replace("-", "$-$")


def ci(lo, hi):
    return f"[{f1(lo)}, {f1(hi)}]"


def p3(x):
    return f"{x:.3f}"


def t2_row(r):
    if r.measure == "neck_flexion":
        return ["--", "--", "--", f"{f1(r.diff_nodeficit)} {ci(r.diff_nodeficit_ci_lo, r.diff_nodeficit_ci_hi)}",
                f"{f1(r.diff_model)} {ci(r.diff_model_ci_lo, r.diff_model_ci_hi)}", "--"]
    return [f1(r.healthy_meas), f"{f1(r.diff_meas)} {ci(r.diff_meas_ci_lo, r.diff_meas_ci_hi)}", p3(r.p_mannwhitney),
            f"{f1(r.diff_nodeficit)} {ci(r.diff_nodeficit_ci_lo, r.diff_nodeficit_ci_hi)}",
            f"{f1(r.diff_model)} {ci(r.diff_model_ci_lo, r.diff_model_ci_hi)}",
            f"{f1(r.gap_model_minus_meas)} {ci(r.gap_ci_lo, r.gap_ci_hi)}"]


def s2_row(r):
    if r.measure == "neck_flexion":
        return ["--", "--", f1(r.diff_nodeficit), f"{f1(r.diff_model)} {ci(r.diff_model_ci_lo, r.diff_model_ci_hi)}",
                "--"]
    return [f"{f1(r.diff_meas)} {ci(r.diff_meas_ci_lo, r.diff_meas_ci_hi)}", p3(r.p_mannwhitney),
            f1(r.diff_nodeficit), f"{f1(r.diff_model)} {ci(r.diff_model_ci_lo, r.diff_model_ci_hi)}",
            f"{f1(r.gap_model_minus_meas)} {ci(r.gap_ci_lo, r.gap_ci_hi)}"]


def s3_row(r):
    if r.measure == "neck_flexion":
        return ["--", "--", "--", "--", "--", ci(r.diff_model_ci_lo, r.diff_model_ci_hi),
                ci(r.diff_model_bca_lo, r.diff_model_bca_hi)]
    return [ci(r.diff_meas_ci_lo, r.diff_meas_ci_hi), ci(r.diff_meas_bca_lo, r.diff_meas_bca_hi),
            p3(r.p_mannwhitney), p3(r.p_permutation), p3(r.p_mannwhitney_holm),
            ci(r.diff_model_ci_lo, r.diff_model_ci_hi), ci(r.diff_model_bca_lo, r.diff_model_bca_hi)]


TABLES = (("table2_rows.tex", t2_row, lambda ph: T2_ORDER[ph]),
          ("tableS2_rows.tex", s2_row, s_order),
          ("tableS3_rows.tex", s3_row, s_order))


T3_MEASURES = ("shoulder_elv", "wrist_up_mm", "trunk_lateral")


def table3(stats: pd.DataFrame) -> str:
    """Stroke - healthy differences at the sip by synergy calibration and cohort (point [CI] where a CI exists)."""
    out = os.path.join(ROOT, "output")
    gain = pd.read_csv(os.path.join(out, "paper", "synergy_gain_uncertainty.csv"))
    exc = {arm: pd.read_csv(os.path.join(out, "paper", f"synergy_excess_matched{sfx}.csv"))
           for arm, sfx in (("right", ""), ("left", "_left"))}
    left = pd.read_csv(os.path.join(out, "posture", "left_replication_stats.csv"))
    pooled = pd.read_csv(os.path.join(out, "posture", "left_replication_pooled_stats.csv"))

    def from_stats(T, col):                   # col: meas / model / nodeficit
        r = {k: T[(T.phase == "drink") & (T.measure == k)].iloc[0] for k in T3_MEASURES}
        c = {"meas": "diff_meas", "model": "diff_model", "nodeficit": "diff_nodeficit"}[col]
        return [f"{f1(r[k][c])} {ci(r[k][c + '_ci_lo'], r[k][c + '_ci_hi'])}" for k in T3_MEASURES]

    def point(row):
        return [f1(row[f"diff_{k}"]) for k in T3_MEASURES]

    g = {round(r.gain, 3): r for _, r in gain.iterrows()}
    e = {arm: X[X.config == "excess_matched"].iloc[0] for arm, X in exc.items()}
    for arm, X in exc.items():                # the excess files' core rows must be the core model
        core = X[X.config == "core"].iloc[0]
        ref = (stats if arm == "right" else left)
        for k in T3_MEASURES:
            v = ref[(ref.phase == "drink") & (ref.measure == k)].diff_model.iloc[0]
            assert abs(core[f"diff_{k}"] - v) < 1e-3, (arm, k, core[f"diff_{k}"], v)
    rows = [("Right arms (7)", "measured", from_stats(stats, "meas")),
            ("", "no deficit", from_stats(stats, "nodeficit")),
            ("", f"gain {g[0.807].gain:.3f}", point(g[0.807])),
            ("", "gain 0.891 (core)", from_stats(stats, "model")),
            ("", f"gain {g[0.985].gain:.3f}", point(g[0.985])),
            ("", f"gain {e['right'].gain:.3f} (excess)", point(e["right"])),
            None,
            ("Left arms (6)", "measured", from_stats(left, "meas")),
            ("", "no deficit", from_stats(left, "nodeficit")),
            ("", "gain 0.891 (core)", from_stats(left, "model")),
            ("", f"gain {e['left'].gain:.3f} (excess)", point(e["left"])),
            None,
            ("Pooled (13)", "measured", from_stats(pooled, "meas")),
            ("", "gain 0.891 (core)", from_stats(pooled, "model"))]
    lines = ["% generated by python -m myohemi.analysis.stats_tables; do not edit"]
    for r in rows:
        lines.append("\\midrule" if r is None else " & ".join([r[0], r[1]] + r[2]) + " \\\\")
    return "\n".join(lines) + "\n"


def table4(stats: pd.DataFrame) -> str:
    """Robustness of the right-arm stroke - healthy differences at the sip (review R3 T3, Tier 2): baselines,
    modelling sensitivities and the prediction interval, from output/paper/{baselines_summary,
    sensitivity_summary,prediction_interval}.csv. A missing row (an analysis not complete) is an error."""
    out = os.path.join(ROOT, "output", "paper")
    sens = pd.read_csv(os.path.join(out, "sensitivity_summary.csv")).set_index("sensitivity")
    base = pd.read_csv(os.path.join(out, "baselines_summary.csv")).set_index("model")
    pi = pd.read_csv(os.path.join(out, "prediction_interval.csv")).set_index("measure")
    get = lambda k: stats[(stats.phase == "drink") & (stats.measure == k)].iloc[0]
    core = sens.loc["core (full_model.csv)"]
    for k in T3_MEASURES:                     # the summaries' core rows must be the paper's core model
        for X in (core, base.loc["core"]):
            assert abs(X[f"diff_{k}"] - get(k).diff_model) < 1e-3, (k, X[f"diff_{k}"], get(k).diff_model)
    dash = "--"

    def pc(row):
        return [f"{f1(row[f'diff_{k}'])} {ci(row[f'diff_{k}_ci_lo'], row[f'diff_{k}_ci_hi'])}" for k in T3_MEASURES]

    def hb(row):
        return [f1(row["healthy_bias_shoulder_elv"]), f1(row["healthy_bias_wrist_up_mm"])]

    def st(col):
        return [f"{f1(get(k)[col])} {ci(get(k)[col + '_ci_lo'], get(k)[col + '_ci_hi'])}" for k in T3_MEASURES]

    n_draws = int(pi.loc["shoulder_elv", "draws"])
    rows = [("Measured", st("diff_meas"), [dash, dash]),
            ("Core model", st("diff_model"), hb(core)),
            ("No deficit", st("diff_nodeficit"), [dash, dash]),
            None,
            ("Uniform weakness", pc(base.loc["uniform_no_synergy"]), [dash, dash]),
            ("Uniform weakness + synergy", pc(base.loc["uniform_with_synergy"]), [dash, dash]),
            None,
            ("Zero-slope reserve", pc(sens.loc["zero_slope_reserve"]), hb(sens.loc["zero_slope_reserve"])),
            ("Passive priced as active", pc(sens.loc["passive_as_active"]), hb(sens.loc["passive_as_active"])),
            ("Effort on received drive", pc(sens.loc["effort_on_drive"]), hb(sens.loc["effort_on_drive"])),
            ("Peak force $\\propto s^2$", pc(sens.loc["force_s2"]), hb(sens.loc["force_s2"])),
            None,
            ("Triceps passive force $\\times$ 0.5", pc(sens.loc["triceps_passive_half (full_model_triceps_half.csv)"]),
             hb(sens.loc["triceps_passive_half (full_model_triceps_half.csv)"])),
            ("Long head rotation arm $\\times$ 0.268", pc(sens.loc["trilong_rot_arm"]),
             hb(sens.loc["trilong_rot_arm"])),
            None,
            (f"Parameter draws ({n_draws})",
             [f"{f1(pi.loc[k, 'draw_mean'])} {ci(pi.loc[k, 'pi_lo'], pi.loc[k, 'pi_hi'])}" for k in T3_MEASURES],
             [dash, dash])]
    lines = ["% generated by python -m myohemi.analysis.stats_tables; do not edit"]
    for r in rows:
        lines.append("\\midrule" if r is None else " & ".join([r[0]] + r[1] + r[2]) + " \\\\")
    return "\n".join(lines) + "\n"


# Specification curve (review R3 T1): one-factor alternatives to the core (Table S4) and factor effects over
# the factorial grid (Table S5), from output/paper/specification_curve{,_factors,_summary}.csv.
SPEC_CORE = dict(axis="elevation", target="0.85", weakness="dewald", neck="free", wrist="held", hsyn="none",
                 drink="sip")
SPEC_ROWS = (("Core model", {}),
             ("Synergy trigger: thorax-anterior axis", dict(axis="anterior")),
             ("Synergy target 0.41 (excess over controls)", dict(target="0.41")),
             ("Synergy target 0.77 (CI end)", dict(target="0.77")),
             ("Synergy target 0.94 (CI end)", dict(target="0.94")),
             ("Weakness: McCrea et al.\\ 2003", dict(weakness="mccrea")),
             ("Neck held at 0$^\\circ$", dict(neck="0.0")),
             ("Neck held at $+$10$^\\circ$", dict(neck="10.0", rim="35.0")),
             ("Neck held at $+$10$^\\circ$, rim 50 mm", dict(neck="10.0", rim="50.0")),
             ("Wrist locked", dict(wrist="locked")),
             ("Healthy model with synergy", dict(hsyn="synergy")),
             ("Drink target: measured wrist", dict(drink="wrist")))
SPEC_FACTORS = {("axis", "anterior"): "Synergy trigger: thorax-anterior axis",
                ("target", "0.41"): "Synergy target 0.41", ("target", "0.77"): "Synergy target 0.77",
                ("target", "0.94"): "Synergy target 0.94", ("weakness", "mccrea"): "Weakness: McCrea",
                ("neck", "0.0"): "Neck held at 0$^\\circ$", ("neck", "10.0"): "Neck held at $+$10$^\\circ$",
                ("wrist", "locked"): "Wrist locked", ("hsyn", "synergy"): "Healthy model with synergy"}


def _spec_one(O, change):
    """The single specification that equals the core except for `change` (an error if not exactly one)."""
    want = dict(dict(SPEC_CORE, rim="35.0"), **change)
    if want["drink"] == "wrist":
        want["rim"] = "-"
    m = pd.Series(True, index=O.index)
    for k, v in want.items():
        m &= O[k].astype(str) == v
    assert m.sum() == 1, (change, int(m.sum()))
    return O[m].iloc[0]


def tableS4() -> str:
    O = pd.read_csv(os.path.join(ROOT, "output", "paper", "specification_curve.csv"))
    lines = ["% generated by python -m myohemi.analysis.stats_tables from output/paper/specification_curve.csv;"
             " do not edit"]
    for label, change in SPEC_ROWS:
        r = _spec_one(O, change)
        cells = []
        for k in T3_MEASURES:
            if k == "wrist_up_mm" and change.get("drink") == "wrist":
                cells.append("(input)")
            else:
                cells.append(f"{f1(r[f'diff_{k}'])} {ci(r[f'diff_{k}_ci_lo'], r[f'diff_{k}_ci_hi'])}")
        lines.append(" & ".join([label] + cells + [f"{int(r.fail_stroke)} / {int(r.n_stroke)}"]) + " \\\\")
        if not change:
            lines.append("\\midrule")
    return "\n".join(lines) + "\n"


def tableS5() -> str:
    out = os.path.join(ROOT, "output", "paper")
    E = pd.read_csv(os.path.join(out, "specification_curve_factors.csv"))
    S = pd.read_csv(os.path.join(out, "specification_curve_summary.csv")).set_index(["subset", "measure"])
    lines = ["% generated by python -m myohemi.analysis.stats_tables from output/paper/specification_curve"
             "_{factors,summary}.csv; do not edit"]
    for _, e in E.iterrows():
        label = SPEC_FACTORS[(e.factor, str(e.level))]
        cells = [f"{f1(e[f'mean_change_{k}'])} ({f1(e[f'mean_abs_change_{k}'])})" for k in T3_MEASURES]
        lines.append(" & ".join([label] + cells + [str(int(e.n_pairs))]) + " \\\\")
    lines.append("\\midrule")
    a = S.loc["all"]
    lines.append(" & ".join(["Median [range], all specifications"] +
                            [f"{f1(a.loc[k, 'median'])} [{f1(a.loc[k, 'min'])}, {f1(a.loc[k, 'max'])}]"
                             for k in T3_MEASURES] + [str(int(a.loc["shoulder_elv", "n"]))]) + " \\\\")
    for sub, label in (("all", "Below 0 (CI below 0), all specifications"),
                       ("every_solve_ok", "\\quad every solve passed$^a$"),
                       ("dewald_elevation", "\\quad Dewald weakness, elevation axis$^a$")):
        X = S.loc[sub]
        lines.append(" & ".join([label] + [f"{int(X.loc[k, 'negative'])} ({int(X.loc[k, 'ci_excludes_0_negative'])})"
                                           for k in T3_MEASURES] + [str(int(X.loc["shoulder_elv", "n"]))]) + " \\\\")
    return "\n".join(lines) + "\n"


def render(stats: pd.DataFrame) -> dict[str, str]:
    """File name -> LaTeX rows (Drink block, \\midrule, Pick block)."""
    get = lambda ph, k: stats[(stats.phase == ph) & (stats.measure == k)].iloc[0]
    out = {}
    for name, gen, order in TABLES:
        lines = [f"% generated by python -m myohemi.analysis.stats_tables from output/paper/paper_stats.csv;"
                 f" do not edit"]
        for ph in ("drink", "pick"):
            for i, k in enumerate(order(ph)):
                lead = ph.capitalize() if i == 0 else ""
                lines.append(" & ".join([lead, NAMES[k]] + gen(get(ph, k))) + " \\\\")
            if ph == "drink":
                lines.append("\\midrule")
        out[name] = "\n".join(lines) + "\n"
    out["table3_rows.tex"] = table3(stats)
    out["table4_rows.tex"] = table4(stats)
    out["tableS4_rows.tex"] = tableS4()
    out["tableS5_rows.tex"] = tableS5()
    return out


def negative_zeros(stats: pd.DataFrame) -> list[str]:
    cols = ("diff_meas", "diff_model", "diff_nodeficit", "gap_model_minus_meas", "diff_meas_ci_lo",
            "diff_meas_ci_hi", "diff_model_ci_lo", "diff_model_ci_hi", "gap_ci_lo", "gap_ci_hi")
    return [f"{r.phase} {r.measure} {c} = {r[c]:.3f} prints as 0.0" for _, r in stats.iterrows() for c in cols
            if pd.notna(r[c]) and f"{r[c]:.1f}" == "-0.0"]


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    out_dir = argv[argv.index("--out") + 1] if "--out" in argv else OUT_DIR
    stats = pd.read_csv(STATS)
    os.makedirs(out_dir, exist_ok=True)
    for name, txt in render(stats).items():
        with open(os.path.join(out_dir, name), "w") as fh:
            fh.write(txt)
        print(f"wrote {os.path.join(out_dir, name)}")
    for note in negative_zeros(stats):
        print("note:", note)


if __name__ == "__main__":
    main()
