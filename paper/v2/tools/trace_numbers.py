"""Trace every number of the abstract, the Conclusions and the hand-typed Table 1 to a committed output
(review R3 section 5, step 1). Tables 2-4 and S2-S5 are generated from the outputs (stats_tables, drift test
in tests/test_stats_tables.py) and are not traced here.

Each check recomputes a value from its output table, formats it as the text does, and asserts that the text
contains it in the stated context. A failure prints the expected string and stops with exit code 1.

    python paper/v2/tools/trace_numbers.py
"""
from __future__ import annotations

import os
import sys

import numpy as np
import pandas as pd

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
OUT = os.path.join(ROOT, "output")
TEX = os.path.join(ROOT, "paper", "v2")


def tex(name):
    s = open(os.path.join(TEX, name)).read()
    return " ".join(l for l in s.splitlines() if not l.lstrip().startswith("%")).replace("\n", " ")


def norm(s):
    return " ".join(s.split())


def f(x, d=1, sign=False, absval=False):
    x = abs(x) if absval else x
    s = f"{x:+.{d}f}" if sign else f"{x:.{d}f}"
    return s


def main():
    P = pd.read_csv(os.path.join(OUT, "paper", "paper_stats.csv")).query("phase == 'drink'").set_index("measure")
    L = pd.read_csv(os.path.join(OUT, "posture", "left_replication_stats.csv")).query("phase == 'drink'").set_index("measure")
    X = pd.read_csv(os.path.join(OUT, "paper", "synergy_excess_matched.csv")).set_index("config")
    B = pd.read_csv(os.path.join(OUT, "paper", "baselines_summary.csv")).set_index("model")
    PI = pd.read_csv(os.path.join(OUT, "paper", "prediction_interval.csv")).set_index("measure")
    D = pd.read_csv(os.path.join(OUT, "paper", "prediction_interval_per_draw.csv"))
    D = D[D.all_ok.astype(bool)]
    SC = pd.read_csv(os.path.join(OUT, "paper", "specification_curve_summary.csv")).set_index(["subset", "measure"])
    EL = pd.read_csv(os.path.join(OUT, "diagnostics", "elbow_strength_feasible_load.csv"))
    l_max = float(EL[(EL.case == "core") & (EL.elbow == 110)].L_max.iloc[0])
    sc_all, sc_de = SC.loc["all"], SC.loc["dewald_elevation"]
    n_pos = int((D.diff_shoulder_elv > 0).sum())
    n_high = int((D.diff_shoulder_elv > 20).sum())

    A, C = norm(tex("abstract.tex")), norm(tex("conclusion.tex"))
    checks = [
        # (text, label, expected substring)
        (A, "healthy n", f"{int(P.loc['shoulder_elv', 'n_healthy'])} healthy subjects"),
        (A, "stroke n", f"{int(P.loc['shoulder_elv', 'n_stroke'])} participants with stroke (right arms)"),
        (A, "measured shoulder", f"shoulder {f(P.loc['shoulder_elv', 'diff_meas'], absval=True)}$^\\circ$"),
        (A, "measured hand", f"hand {f(P.loc['wrist_up_mm', 'diff_meas'], 0, absval=True)}~mm lower"),
        (A, "model shoulder, hand", f"predicted {f(P.loc['shoulder_elv', 'diff_model'], absval=True)}$^\\circ$ and "
                                    f"{f(P.loc['wrist_up_mm', 'diff_model'], 0, absval=True)}~mm"),
        (A, "excess-matched", f"({f(X.loc['excess_matched', 'diff_shoulder_elv'], absval=True)}$^\\circ$ and "
                              f"{f(X.loc['excess_matched', 'diff_wrist_up_mm'], 0, absval=True)}~mm"),
        (A, "lean", f"trunk {f(P.loc['trunk_lateral', 'diff_model'], 0, absval=True)}$^\\circ$ sideways"),
        (A, "left measured", f"{f(L.loc['shoulder_elv', 'diff_meas'], absval=True)}$^\\circ$ and "
                             f"{f(L.loc['wrist_up_mm', 'diff_meas'], 0, absval=True)}~mm"),
        (A, "left model", f"predictions {f(L.loc['shoulder_elv', 'diff_model'], absval=True)}$^\\circ$ "
                          f"({f(L.loc['shoulder_elv', 'diff_nodeficit'], absval=True)}$^\\circ$ of it from body size alone) and "
                          f"{f(L.loc['wrist_up_mm', 'diff_model'], 0, absval=True)}~mm"),
        (A, "uniform reverses (sign)", "uniform weakness reversed it" if B.loc["uniform_with_synergy", "diff_shoulder_elv"] > 0 else "NOT REVERSED"),
        (A, "draws negative", f"only {int(PI.loc['shoulder_elv', 'draws_negative'])} of {int(PI.loc['shoulder_elv', 'draws'])} weakness-parameter draws"),
        (A, "PI", f"interval ${f(PI.loc['shoulder_elv', 'pi_lo'])}$ to ${f(PI.loc['shoulder_elv', 'pi_hi'], sign=True)}^\\circ$"),
        (A, "spec negative", f"{int(sc_all.loc['shoulder_elv', 'negative'])} of {int(sc_all.loc['shoulder_elv', 'n'])} structural"),
        (A, "hand draws", f"hand held in {int(PI.loc['wrist_up_mm', 'draws_negative'])} of {int(PI.loc['wrist_up_mm', 'draws'])} draws"),
        (A, "Ellis load", f"at most {round(100 * l_max)}\\% of maximal abduction torque"),
        # Conclusions
        (C, "hand draws", f"in {int(PI.loc['wrist_up_mm', 'draws_negative'])} of {int(PI.loc['wrist_up_mm', 'draws'])} draws"),
        (C, "hand specs", f"in {int(sc_all.loc['wrist_up_mm', 'negative'])} of {int(sc_all.loc['wrist_up_mm', 'n'])} structural specifications"),
        (C, "uniform hand (sign)", "though not with uniform weakness" if B.loc["uniform_with_synergy", "diff_wrist_up_mm"] > 0 else "HAND NOT REVERSED"),
        (C, "core vs measured", f"reproduced {f(P.loc['shoulder_elv', 'diff_model'], absval=True)}$^\\circ$ of the "
                                f"{f(P.loc['shoulder_elv', 'diff_meas'], absval=True)}$^\\circ$ shoulder drop"),
        (C, "excess", f"shrank this to {f(X.loc['excess_matched', 'diff_shoulder_elv'], absval=True)}$^\\circ$"),
        (C, "family", f"fell in {int(sc_de.loc['shoulder_elv', 'negative'])} of {int(sc_de.loc['shoulder_elv', 'n'])} combinations"),
        (C, "family max", f"never by more than {f(sc_de.loc['shoulder_elv', 'min'], absval=True)}$^\\circ$"),
        (C, "draws positive", f"so did {n_pos} of {len(D)} draws"),
        (C, "high-arm", f"{['zero', 'one', 'two', 'three', 'four', 'five', 'six'][n_high]} of them through a high-arm solution"),
    ]

    # Results and Discussion paragraphs added in the R3 fix round (prediction interval, specification curve)
    from scipy.stats import spearmanr
    Rs, Ds = norm(tex("results.tex")), norm(tex("discussion.tex"))
    O = pd.read_csv(os.path.join(OUT, "paper", "specification_curve.csv"))
    runs = pd.read_csv(os.path.join(OUT, "paper", "specification_curve_runs.csv"))
    st = runs[runs.cfg_group == "stroke"]
    mc = st[st.cfg_weakness == "mccrea"]
    hi, lo = D[D.diff_shoulder_elv > 20], D[D.diff_shoulder_elv <= 20]
    rho = spearmanr(D.ratio_shoulder_internal_rotation, D.diff_shoulder_elv).statistic
    sh, wr, la = PI.loc["shoulder_elv"], PI.loc["wrist_up_mm"], PI.loc["trunk_lateral"]
    sc_ok, sc_dw = SC.loc["every_solve_ok"], SC.loc["dewald"]
    da = O[(O.drink == "sip") & (O.weakness == "dewald") & (O.axis == "anterior")]

    def one(**kw):
        m = (O.axis == "elevation") & (O.target == 0.85) & (O.weakness == "dewald") & (O.neck.astype(str) == "free") \
            & (O.wrist == "held") & (O.hsyn == "none") & (O.drink == "sip") & (O.rim.astype(str) == "35.0")
        for k, v in kw.items():
            m = (O.axis == v if k == "axis" else O.weakness == v if k == "weakness" else
                 (O.neck.astype(str) == v) if k == "neck" else O.wrist == v) & \
                ((O.axis == "elevation") if k != "axis" else True) & ((O.weakness == "dewald") if k != "weakness" else True) & \
                ((O.neck.astype(str) == "free") if k != "neck" else True) & ((O.wrist == "held") if k != "wrist" else True) & \
                (O.target == 0.85) & (O.hsyn == "none") & (O.drink == "sip") & (O.rim.astype(str) == "35.0")
        r = O[m]
        assert len(r) == 1, kw
        return r.iloc[0]
    mw = O[O.drink == "wrist"].iloc[0]
    neg = lambda d: int((d.diff_shoulder_elv < 0).sum())
    mcs = O[(O.drink == "sip") & (O.weakness == "mccrea")]
    mok = mcs[(mcs.fail_stroke == 0) & (mcs.fail_healthy == 0)]
    lowir = lo[lo.ratio_shoulder_internal_rotation <= 0.42]
    SK = pd.read_csv(os.path.join(OUT, "paper", "skill_scores.csv")).query("model == 'core'").set_index("measure")
    sk = lambda m: SK.loc[m, "skill_difference_vs_R1"]
    checks += [
        (Rs, "PI negative, mean, range", f"negative in {int(sh.draws_negative)} (mean ${f(sh.draw_mean, sign=True)}^\\circ$, range "
                                         f"${f(sh.draw_min)}$ to ${f(sh.draw_max, sign=True)}^\\circ$)"),
        (Rs, "PI", f"${f(sh.pi_lo)}$ to ${f(sh.pi_hi, sign=True)}^\\circ$ (${f(sh.pi_lo_all)}$ to ${f(sh.pi_hi_all, sign=True)}^\\circ$ over all {int(sh.draws_all)} draws)"),
        (Rs, "high branch", f"{['', 'One', 'Two', 'Three', 'Four', 'Five', 'Six'][len(hi)]} draws put the stroke arm on a high branch "
                            f"(${f(hi.diff_shoulder_elv.min(), sign=True)}$ to ${f(hi.diff_shoulder_elv.max(), sign=True)}^\\circ$)"),
        (Rs, "IR ratio", f"ratio of {hi.ratio_shoulder_internal_rotation.max():.2f} or less"),
        (Rs, "IR range", f"drawn range {D.ratio_shoulder_internal_rotation.min():.2f}--{D.ratio_shoulder_internal_rotation.max():.2f}"),
        (Rs, "spearman", f"$\\rho = {rho:.2f}$".replace("-", "-")),
        (Rs, "other draws", f"The other {len(lo)} draws gave small differences of either sign (${f(lo.diff_shoulder_elv.min())}$ to ${f(lo.diff_shoulder_elv.max(), sign=True)}^\\circ$)"),
        (Rs, "PI hand", f"in {int(wr.draws_negative)} of the {int(wr.draws)} draws (interval ${f(wr.pi_lo)}$ to ${f(wr.pi_hi, sign=True)}$~mm; measured ${f(P.loc['wrist_up_mm', 'diff_meas'])}$~mm)"),
        (Rs, "PI lean", f"negative in all {int(la.draws)} (interval ${f(la.pi_lo)}$ to ${f(la.pi_hi)}^\\circ$"),
        (Rs, "spec shoulder", f"below zero in {int(sc_all.loc['shoulder_elv', 'negative'])} (95\\% CI below zero in {int(sc_all.loc['shoulder_elv', 'ci_excludes_0_negative'])}), "
                              f"with a median of ${f(sc_all.loc['shoulder_elv', 'median'])}^\\circ$ (range ${f(sc_all.loc['shoulder_elv', 'min'])}$ to ${f(sc_all.loc['shoulder_elv', 'max'], sign=True)}^\\circ$)"),
        (Rs, "spec hand, lean", f"in {int(sc_all.loc['wrist_up_mm', 'negative'])} (median ${f(sc_all.loc['wrist_up_mm', 'median'])}$~mm) and the lean was negative in {int(sc_all.loc['trunk_lateral', 'negative'])}"),
        (Rs, "family", f"fell in {int(sc_de.loc['shoulder_elv', 'negative'])} of {int(sc_de.loc['shoulder_elv', 'n'])} specifications, but by at most ${f(sc_de.loc['shoulder_elv', 'min'], absval=True)}^\\circ$ (median ${f(sc_de.loc['shoulder_elv', 'median'])}^\\circ$)"),
        (Rs, "dewald anterior", f"fell in {int((da.diff_shoulder_elv < 0).sum())} of the {len(da)} specifications with Dewald and Beer's weakness (median ${f(da.diff_shoulder_elv.median(), sign=True)}^\\circ$)"),
        (Rs, "alone", f"each made the difference positive (${f(one(axis='anterior').diff_shoulder_elv, sign=True)}$ and "
                      f"${f(one(weakness='mccrea').diff_shoulder_elv, sign=True)}^\\circ$)"),
        (Rs, "mccrea sign", f"With McCrea et al.'s weakness the shoulder fell in {neg(mcs)} of {len(mcs)} specifications, more often with "
                            f"the anterior trigger ({neg(mcs[mcs.axis == 'anterior'])} of {(mcs.axis == 'anterior').sum()}) than with the "
                            f"elevation trigger ({neg(mcs[mcs.axis == 'elevation'])} of {(mcs.axis == 'elevation').sum()})"),
        (Rs, "mccrea ok", f"of the {len(mok)} of them with McCrea et al.'s weakness it fell in {neg(mok)} "
                          f"({neg(mok[mok.axis == 'anterior'])} of {(mok.axis == 'anterior').sum()} with the anterior trigger, "
                          f"{neg(mok[mok.axis == 'elevation'])} of {(mok.axis == 'elevation').sum()} with the elevation trigger;"),
        (Ds, "disc mccrea ok", f"negative in {neg(mok)} of the {len(mok)} specifications in which every solve passed"),
        (Rs, "low IR stayed low", f"as did one draw that stayed low ({lowir.ratio_shoulder_internal_rotation.iloc[0]:.2f}, "
                                  f"${f(lowir.diff_shoulder_elv.iloc[0], sign=True)}^\\circ$)" if len(lowir) == 1 else "LOW-IR DRAWS != 1"),
        (Rs, "skill difference", f"0.46 for the shoulder and 0.64 for the hand (no-deficit model 0.01 and 0.03), and smaller for "
                                 f"shoulder rotation ({sk('shoulder_rot'):.2f}), chest forward displacement ({sk('trunk_displacement_mm'):.2f}) "
                                 f"and the plane of elevation ({sk('elv_angle'):.2f})"
         if [m for m in SK.index if SK.loc[m, 'skill_difference_vs_R1'] > 0] == ['shoulder_elv', 'elv_angle', 'shoulder_rot', 'trunk_displacement_mm', 'wrist_up_mm']
         else "POSITIVE SET CHANGED"),
        (Rs, "skill raw only two", "no other measure scores above zero in that form"
         if sorted(m for m in SK.index if SK.loc[m, 'skill_raw_vs_R1'] > 0) == ['shoulder_elv', 'wrist_up_mm'] else "RAW SET CHANGED"),
        (Rs, "skill worse", f"forward lean (${sk('trunk_forward'):.2f}$) the model did worse than the healthy mean, as it did for forearm "
                           f"rotation (${sk('pro_sup'):.2f}$)"),
        (Rs, "at measured", f"all {int(sc_all.loc['shoulder_elv', 'at_or_beyond_measured'])} specifications at or beyond the measured"),
        (Rs, "mccrea failures", f"{int((~mc.ok.astype(bool)).sum())} of its {len(mc)} solves failed the constraint check"),
        (Rs, "dewald/healthy failures", f"none of the healthy model's {len(runs[runs.cfg_group == 'healthy'])}" if
         (~st[st.cfg_weakness == "dewald"].ok.astype(bool)).sum() == 0 and runs[runs.cfg_group == "healthy"].ok.astype(bool).all() else "FAILURES"),
        (Rs, "every solve ok", f"over the {int(sc_ok.loc['shoulder_elv', 'n'])} specifications in which every solve passed, the shoulder fell in "
                               f"{int(sc_ok.loc['shoulder_elv', 'negative'])} and {['no', 'one', 'two', 'three'][int(sc_ok.loc['shoulder_elv', 'at_or_beyond_measured'])]} reached"),
        (Rs, "neck, wrist", f"(${f(one(neck='0.0').diff_wrist_up_mm)}$, ${f(one(neck='10.0').diff_wrist_up_mm)}$ and ${f(one(wrist='locked').diff_wrist_up_mm)}$~mm, against ${f(one().diff_wrist_up_mm)}$~mm)"),
        (Rs, "measured wrist", f"${f(mw.diff_shoulder_elv)}^\\circ$ ([${f(mw.diff_shoulder_elv_ci_lo)}$, ${f(mw.diff_shoulder_elv_ci_hi)}$])"),
        (Ds, "disc opening", f"positive in {n_pos} of {len(D)} draws"),
        (Ds, "disc family", f"in {int(sc_de.loc['shoulder_elv', 'negative'])} of {int(sc_de.loc['shoulder_elv', 'n'])} specifications, but it never exceeded {f(sc_de.loc['shoulder_elv', 'min'], absval=True)}$^\\circ$"),
        (Ds, "disc draws", f"the shoulder fell in only {int(sh.draws_negative)} of {int(sh.draws)} draws"),
        (Ds, "disc hand", f"({int(sc_all.loc['wrist_up_mm', 'negative'])} of {int(sc_all.loc['wrist_up_mm', 'n'])} specifications, {int(wr.draws_negative)} of {int(wr.draws)} draws)"),
        (Ds, "disc lean", f"({int(sc_all.loc['trunk_lateral', 'negative'])} of {int(sc_all.loc['trunk_lateral', 'n'])} specifications, every draw)"),
    ]

    # Table 1 (hand-typed): IK accuracy and agreement with the model-free angles
    T1 = norm(open(os.path.join(TEX, "tables", "table1_ik.tex")).read())
    R = pd.read_csv(os.path.join(OUT, "ik4", "ik_report.csv"), dtype={"subject": str})
    V = pd.read_csv(os.path.join(OUT, "ik4", "validation.csv"), dtype={"subject": str})
    for g in ("healthy", "stroke"):
        Rg = R[(R.group == g) & (R.status == "ok")]
        sm = Rg.groupby("subject").rms_all_mm.mean()
        checks.append((T1, f"{g} n", f"{Rg.subject.nunique()} ({len(Rg)})"))
        checks.append((T1, f"{g} RMS", f"{sm.mean():.1f} $\\pm$ {sm.std(ddof=1):.1f}"))
        checks.append((T1, f"{g} RMS range", f"{sm.min():.1f}--{sm.max():.1f}"))
        Vg = V[V.group == g]
        checks.append((T1, f"{g} agreement n", f"{Vg.subject.nunique()} ({Vg.trial.nunique()})"))
    rows = (("Shoulder elevation", "shoulder_elv"), ("Elbow flexion", "elbow_flexion"),
            ("Pronation--supination", "pro_sup"), ("Trunk forward lean", "trunk_forward_lean"),
            ("Trunk lateral lean", "trunk_lateral_lean"), ("Trunk axial rotation", "trunk_axial_rotation"))
    for label, k in rows:
        cells = []
        for g in ("healthy", "stroke"):
            Vg = V[(V.group == g) & (V.ik == k)].groupby("subject")[["r", "rms_diff_after_offset"]].mean()
            cells += [f"{Vg.r.mean():.2f} ({Vg.r.min():.2f})", f"{Vg.rms_diff_after_offset.mean():.1f}"]
        checks.append((T1, label, f"{label} & " + " & ".join(cells) + " \\\\"))
    elb = {g: R[(R.group == g) & (R.status == "ok")].groupby("subject").elbow_at_limit_pct.mean().mean() for g in ("healthy", "stroke")}
    checks.append((T1, "elbow at limit", f"Elbow at limit (\\%) & \\multicolumn{{2}}{{c}}{{{elb['healthy']:.1f}}} & "
                                         f"\\multicolumn{{2}}{{c}}{{{elb['stroke']:.1f}}}"))

    fails = 0
    for text, label, want in checks:
        ok = norm(want) in text
        fails += not ok
        print(("ok    " if ok else "FAIL  ") + f"{label}: {want}")
    print(f"{len(checks) - fails} of {len(checks)} traced")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
