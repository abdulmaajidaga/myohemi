"""Review R3's verification scripts (review_r3/scripts/, kept there unchanged), copied into the package (P-23).

    python -m myohemi.analysis.review_r3.independent_stats         # stats re-implemented without myohemi; diff vs paper_stats.csv
    python -m myohemi.analysis.review_r3.check_inner_math S1_12_1 01_12_1    # Eq. 1: dual = primal, envelope gradient, uniqueness
    python -m myohemi.analysis.review_r3.check_inner_math2 01_12_1 S1_12_2   # follow-up: hard-constraint primal, 1-D kink scans
    python -m myohemi.analysis.review_r3.check_kink_trunk          # the kinks: trunk/neck actuator pairs both off

The other two review scripts are in the package under their own names: label_sensitivity.py
(analysis/label_sensitivity.py, with the group differences added) and make_stats_tables.py
(analysis/stats_tables.py, which writes the rows the tables now \\input instead of diffing typed rows).
These copies differ from the originals only in paths and usage lines, except independent_stats.py (2026-12-22):
its permutation p is now the exact |d| >= |d0| share over all C(25, 7) splits, as paper_stats defines it
(scipy's two-sided p, which doubles the smaller one-sided p, is kept as p_perm_scipy_doubled and differs by up
to 0.06), and the tolerance for values rounded to 5 decimals in
paper_stats.csv is 1e-5. These two account for the original's "84 exact-match failures". The output CSV is
written only with --out.
"""
