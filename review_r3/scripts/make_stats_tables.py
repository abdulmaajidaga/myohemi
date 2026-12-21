"""Generate the LaTeX rows of Table 2, Supplementary Tables S2 and S3 from output/paper/paper_stats.csv
(review R3), and compare them with the hand-typed rows in paper/v2 (tables/table2_differences.tex and
supplement_S1_history.tex). With --write DIR it also writes table2_rows.tex, tableS2_rows.tex, tableS3_rows.tex.

Rounding follows the typed tables: angles and mm to 1 decimal, p to 3 decimals.

    python -I review_r3/scripts/make_stats_tables.py [--write DIR]
"""
import re
import sys
import pandas as pd

ROOT = "/home/abdul/Documents/myo-hemiparesis"
P = pd.read_csv(f"{ROOT}/output/paper/paper_stats.csv")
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


def f1(x):
    s = f"{x:.1f}"
    if s == "-0.0":
        s = "0.0"           # how a typed table would show a rounded zero; flagged separately below
    return s.replace("-", "$-$")


def ci(lo, hi):
    return f"[{f1(lo)}, {f1(hi)}]"


def p3(x):
    return f"{x:.3f}"


def row(r):
    return r if isinstance(r, pd.Series) else None


def get(ph, k):
    return P[(P.phase == ph) & (P.measure == k)].iloc[0]


def t2_row(ph, k):
    r = get(ph, k)
    if k == "neck_flexion":
        return ["--", "--", "--", f"{f1(r.diff_nodeficit)} {ci(r.diff_nodeficit_ci_lo, r.diff_nodeficit_ci_hi)}",
                f"{f1(r.diff_model)} {ci(r.diff_model_ci_lo, r.diff_model_ci_hi)}", "--"]
    return [f1(r.healthy_meas), f"{f1(r.diff_meas)} {ci(r.diff_meas_ci_lo, r.diff_meas_ci_hi)}", p3(r.p_mannwhitney),
            f"{f1(r.diff_nodeficit)} {ci(r.diff_nodeficit_ci_lo, r.diff_nodeficit_ci_hi)}",
            f"{f1(r.diff_model)} {ci(r.diff_model_ci_lo, r.diff_model_ci_hi)}",
            f"{f1(r.gap_model_minus_meas)} {ci(r.gap_ci_lo, r.gap_ci_hi)}"]


def s2_row(ph, k):
    r = get(ph, k)
    if k == "neck_flexion":
        return ["--", "--", f1(r.diff_nodeficit), f"{f1(r.diff_model)} {ci(r.diff_model_ci_lo, r.diff_model_ci_hi)}",
                "--"]
    return [f"{f1(r.diff_meas)} {ci(r.diff_meas_ci_lo, r.diff_meas_ci_hi)}", p3(r.p_mannwhitney),
            f1(r.diff_nodeficit), f"{f1(r.diff_model)} {ci(r.diff_model_ci_lo, r.diff_model_ci_hi)}",
            f"{f1(r.gap_model_minus_meas)} {ci(r.gap_ci_lo, r.gap_ci_hi)}"]


def s3_row(ph, k):
    r = get(ph, k)
    if k == "neck_flexion":
        return ["--", "--", "--", "--", "--", ci(r.diff_model_ci_lo, r.diff_model_ci_hi),
                ci(r.diff_model_bca_lo, r.diff_model_bca_hi)]
    return [ci(r.diff_meas_ci_lo, r.diff_meas_ci_hi), ci(r.diff_meas_bca_lo, r.diff_meas_bca_hi),
            p3(r.p_mannwhitney), p3(r.p_permutation), p3(r.p_mannwhitney_holm),
            ci(r.diff_model_ci_lo, r.diff_model_ci_hi), ci(r.diff_model_bca_lo, r.diff_model_bca_hi)]


def typed_rows(path, label):
    """Rows of the tabular following \\label{label}: list of (phase, measure_text, cells)."""
    txt = open(path).read()
    body = txt[txt.index("\\label{" + label + "}"):]
    body = body[body.index("\\midrule"):body.index("\\bottomrule")]
    out, phase = [], None
    for line in body.splitlines():
        line = line.strip()
        if not line.endswith("\\\\"):
            continue
        cells = [c.strip() for c in line[:-2].split("&")]
        if cells[0]:
            phase = cells[0].lower()
        out.append((phase, cells[1], cells[2:]))
    return out


def norm(s):
    return re.sub(r"\s+", " ", s.replace("pronation-supination", "pronation--supination")
                  .replace("trunk displacement (mm)", "chest forward displacement (mm)")).strip()


def compare(path, label, gen, order):
    rows = typed_rows(path, label)
    inv = {v: k for k, v in NAMES.items()}
    n_bad = 0
    for ph, name, cells in rows:
        k = inv[norm(name)]
        want = gen(ph, k)
        if [norm(c) for c in cells] != [norm(c) for c in want]:
            n_bad += 1
            print(f"  MISMATCH {label} {ph} {k}:\n    typed: {cells}\n    csv:   {want}")
    seen = [(ph, inv[norm(n)]) for ph, n, _ in rows]
    expect = [(ph, k) for ph in ("drink", "pick") for k in order(ph)]
    if seen != expect:
        print(f"  ROW ORDER/SET differs in {label}: typed {seen} vs expected {expect}")
        n_bad += 1
    print(f"{label}: {len(rows)} rows checked, {n_bad} mismatches")
    return n_bad


bad = 0
bad += compare(f"{ROOT}/paper/v2/tables/table2_differences.tex", "tab:diff", t2_row, lambda ph: T2_ORDER[ph])
bad += compare(f"{ROOT}/paper/v2/supplement_S1_history.tex", "tab:s2", s2_row,
               lambda ph: S2_ORDER + (["neck_flexion"] if ph == "drink" else []))
bad += compare(f"{ROOT}/paper/v2/supplement_S1_history.tex", "tab:s3", s3_row,
               lambda ph: S2_ORDER + (["neck_flexion"] if ph == "drink" else []))

# values whose rounding would print as -0.0 (sign lost in the typed table)
for _, r in P.iterrows():
    for c in ("diff_meas", "diff_model", "diff_nodeficit", "gap_model_minus_meas", "diff_meas_ci_lo", "diff_meas_ci_hi",
              "diff_model_ci_lo", "diff_model_ci_hi", "gap_ci_lo", "gap_ci_hi"):
        v = r[c]
        if pd.notna(v) and f"{v:.1f}" == "-0.0":
            print(f"  note: {r.phase} {r.measure} {c} = {v:.3f} prints as 0.0")

if "--write" in sys.argv:
    d = sys.argv[sys.argv.index("--write") + 1]
    for name, gen, order in (("table2_rows.tex", t2_row, lambda ph: T2_ORDER[ph]),
                             ("tableS2_rows.tex", s2_row, lambda ph: S2_ORDER + (["neck_flexion"] if ph == "drink" else [])),
                             ("tableS3_rows.tex", s3_row, lambda ph: S2_ORDER + (["neck_flexion"] if ph == "drink" else []))):
        with open(f"{d}/{name}", "w") as fh:
            for ph in ("drink", "pick"):
                for i, k in enumerate(order(ph)):
                    lead = ph.capitalize() if i == 0 else ""
                    fh.write(" & ".join([lead, NAMES[k]] + gen(ph, k)) + " \\\\\n")
                if ph == "drink":
                    fh.write("\\midrule\n")
sys.exit(1 if bad else 0)
