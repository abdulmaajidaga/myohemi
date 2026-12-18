# Reproduction audit, commit 984be75 (run 2026-12-18/19)

**Verdict: the paper's numbers reproduce.** Regenerating everything from the raw CSVs and hand labels
changes no value in `paper/v2/numbers.md` at its printed precision and neither generated LaTeX table.
One test fails, one test errors without the mocap data, and two README commands overwrite tracked
reference files. Nothing was committed.

Conditions: git worktree with `data/` folders symlinked from the main repo, existing `myohemi` env
(myosuite 3.1.0, myo-sim 0.2.5, mujoco 3.17.0), 16 cores shared with other jobs, so times are upper
bounds. Not tested: `conda create` / `pip install -e .`, another machine, and the two GUI commands.

## Results

| Step | Time | Outcome |
|---|---|---|
| Tests, fresh checkout | 42 s | 152 run, OK, 5 skipped |
| Tests, `MYOHEMI_SLOW=1`, after the IK | 810 s (loaded) | 1 FAIL (finding 1); `test_predict_reproduces_full_model` passes |
| Tests with no mocap data | 165 s (loaded) | 1 ERROR, 27 skipped (finding 2) |
| audit / landmark_angles / ik / validate_ik | 3 / 9 / 224 / 1 s | regenerated tracked CSVs byte-identical |
| ik_left; ik_left --right-arm-check | 164 s; 1424 s | byte-identical; check reproduces the right-arm RMS exactly (0.0 mm) |
| paper_stats on the committed full model | 1.5 s | byte-identical |
| left_replication --stats-only | 3 s | max diff 7e-6 (it reads the CSV rounded to 5 decimals) |
| run_full | 5315 s (loaded) | 176 solves; max diff below |
| left_replication, 4 jobs | 5374 s | 84 solves, all solved; `left_replication.csv`, `_stats.csv`, `_healthy_check.csv` byte-identical; criterion SUPPORTED |
| paper_figs | 12 s | tables byte-identical; figures below |
| Paper, clean latexmk | 1.4-4.8 s | 27 pages, no errors, no undefined references or citations |

**full_model.csv, max |diff|:** wrist up 0.0052 mm, wrist medial 0.0047 mm, wrist forward 0.0035 mm,
trunk displacement 0.0019 mm; neck flexion 0.0032 deg, trunk axial 0.0021, elevation plane 0.0018,
shoulder elevation 0.0014, trunk lateral 0.0011; all other angles < 0.001 deg; activations <= 3e-5;
cost 1e-5. The worst cases listed are all stroke-model rows; at most 13 of 176 rows exceed 1e-3 in any
column. So the solver exceeds the 1e-3 nondeterminism threshold, but by an amount with no effect on
the paper.

**Downstream of the regenerated full model:** `paper_stats.csv` changes by at most 0.0155 (BCa upper
limit, Pick wrist forward, mm) and otherwise <= 0.0031; `left_replication_pooled_stats.csv` by <= 0.0026.
Supplementary Tables S2 and S3 (25 rows each) match the committed `paper_stats.csv`.

**Figures:** from committed outputs, 7 of 8 PNGs are byte-identical under osmesa and their PDFs differ
only in CreationDate. Fig 2 differs in 0.26% of pixels (> 0.1) under osmesa; its PNG is byte-identical
under glfw. With the regenerated full model, Fig 4 changes in 469 pixels by <= 4/255.

## Findings, by importance

1. **Slow test fails: `test_shoulder_weakness_produces_trunk_compensation`.** Forward lean is -6.8 deg
   weak vs 13.9 deg healthy; the test needs weak > healthy + 5. By replaying old commits in today's env it
   passes at d078654 and fails from 6173a50 (2026-11-20, passive trunk stiffness). The cause is a local
   optimum: the test uses one start (cost 7.764). Of six starts I tried, two reach a better optimum
   (cost 7.419) with lean 23.5 deg, i.e. +9.6 deg, which would pass. The mechanism holds; the test should
   use several starts. CLAUDE.md lists this check as part of verification, so it has gone unnoticed for a month.
2. **Tests do not pass without the mocap**, contrary to README ("skipped without it"):
   `test_label_tool.test_keys_set_and_save` raises IndexError on an empty trial list. It needs a skip.
   Separately, with mocap but no per-trial IK, the slow `test_predict_reproduces_full_model` raises
   FileNotFoundError instead of skipping.
3. **Two README commands overwrite tracked reference files.**
   - `ik --subjects S16 03` writes `ik_report.csv` with only those subjects (6 trials instead of 70) to
     `output/ik4/` by default. `paper_figs`, `validate_ik` and the left-arm acceptance limits read that file.
     I ran it with `--out` to a scratch folder.
   - `bench run .../gravity50.py --phases drink` writes to `output/bench/gravity50/`, replacing the
     50-row scorecard behind Fig 8 with 7 rows. From the code; not executed.
4. **Editable install hides worktree code.** `import myohemi` in a worktree loads, and would write to,
   the main checkout. Set `PYTHONPATH=<worktree>/src`. A normal single clone is unaffected.
5. **Stale committed files, values unaffected.**
   - `full_model.csv` (last committed 2026-12-01) lacks the `pred_synergy_effort` column the code now writes.
   - `paper_stats_full_model_drivecap.csv` and `_triceps_half.csv` have 22 columns; the code writes 28
     (BCa, permutation and Holm added). Shared columns are identical.
   - `numbers.md` was generated at f4c6bee: 75 rows cite 6933e81 for a file whose last commit is fd54204,
     and 12 rows cite `aae6f0c (modified)`, an uncommitted state.
   - `output/audit/acromion_arrangement.csv` and `anatomical_labels.csv` are mentioned in no code, note
     or paper file, so I could not regenerate them.
6. **The README does not say how to reproduce the paper.** `run_full`, `paper_stats`, `paper_figs` and
   `left_replication` are missing from its Run section. It still calls `envs/` EMPTY and the tests
   "about 10 s" (42 s here). BENCH_GUIDE section 7 says only gravity50 is committed; gravity100 and
   elbow_extension_assist are too, all three with healthy subjects.
7. **`pytest tests` (README alternative) fails in this env:** "No module named pytest". It is an optional
   dependency (`pip install -e .[dev]`), which README does not mention.
8. **Paper.**
   - Overfull boxes: 3.9 pt and 7.0 pt, both in Supplementary Table S1; two underfull boxes there; two
     "h changed to ht" float warnings.
   - Duplicate hyperref targets table.1 and table.2: links to Tables S1/S2 can land on Tables 1/2.
     Adding `\renewcommand{\theHtable}{S\arabic{table}}` after `\appendix` should fix it.
   - The S2 and S3 headings are on page 26, their tables on page 27.
   - Placeholders remain: repository URL, release DOI and Zenodo DOI (main.tex 35-36), and visible [CHECK]
     marks at intro.tex 33, 55, 58 and methods.tex 64. The availability section quotes no command.
9. **CLI details.** `bench --help` does not list `run-dynamic`. `validate_ik` and `bench.demo` ignore
   `--help` and run; `dynamic_checks --help` exits silently.

## Documented commands

Run successfully: audit, landmark_angles, ik (full, `--subjects`, `--no-trunk-from-plate --no-free-girdle`),
validate_ik, replay to MP4 (115 s), unittest, ik_left, ik_left --right-arm-check, phase_label_aid (both forms),
bench.demo (471 s; max diff 0.003 mm), paper_figs, paper_stats, left_replication.

- `bench run gravity50 --quick`: 449 s; matches the committed S11 row to 0.0032 mm. One more of 12 starts
  succeeded in the committed run (11 vs 10), with the same optimum.
- `bench run-dynamic gravity50 --quick`: 707 s; identical to the committed row apart from wall times.
- BENCH_GUIDE's three example controllers, run with `--quick` from a scratch folder: all pass, no warnings
  (342, 497, 176 s). The fixed-posture snippet works.
- `my_controllers/my_law.py` is a placeholder; the bench stops with a clear one-line error.

Arguments checked with the solver stubbed, not solved: `--groups ... --jobs 6`, `--trials all`,
`--synergy linear saturating`, `run-dynamic --groups ... --replan`.
Not run: `replay --live` and `label_tool` windows (`label_tool --help` works and a headless test covers its keys);
`dynamic_checks` in full.
