# Fix log: review R3 (branch `fix-r3`)

Work started 2026-12-21 from `ad9b93a` (the review's edits, committed on `review-r3`). Every analysis design was
committed to `notes/decision.md` §18 before it ran. Status per item: **done**, **partly done**, **author item**,
**not done** (with the reason). Numbers: before → after, with the source table.

*This log is being written as the work proceeds; sections marked PENDING are filled in at the end.*

## Long jobs

Machine: 8 physical cores / 16 threads. All jobs run with `OMP_NUM_THREADS=1`; logs in the session scratchpad.

| Job | Command | Workers | Start | End | Output |
|---|---|---|---|---|---|
| Specification curve, all trials (stopped) | `python -m myohemi.analysis.specification_curve run` | 13 | 2026-12-22 00:01 | stopped 00:33 (trial invariance found, decision.md §18 correction) | `output/paper/specification_curve_runs.jsonl` (104 solves kept) |
| Specification curve, first trials | same, after the first-trial correction (decision.md §18) | 7 | 2026-12-22 00:43 | PENDING | same |
| Certification | `python -m myohemi.analysis.certify_optima --jobs 3` | 3 | 2026-12-22 00:43 | 01:50 | `output/paper/certify_optima.csv` |
| Prediction interval | `python -m myohemi.analysis.prediction_interval run --jobs 2` | 2 | 2026-12-22 00:43 | PENDING | `output/paper/prediction_interval*.csv` |
| Fixed-trunk Pick test, healthy first trials | `python -m myohemi.analysis.check_pick_elbow --fixed-trunk --healthy-first` | — | 2026-12-22 00:00 | 00:12 | `output/diagnostics/pick_fixed_trunk_healthy.csv` (36 solves) |
| Uniform-weakness baselines | `python -m myohemi.analysis.baselines_skill run --jobs 1` | 1 | 2026-12-22 00:43 | PENDING | `output/paper/baselines_summary.csv`, `skill_scores.csv` |
| Sensitivities (TRIlong arm, s², passive as active) | `python -m myohemi.analysis.lean_mechanism run --only trilong_rot_arm force_s2 passive_as_active --jobs 2` | 2 | 2026-12-22 00:48 | PENDING | `output/paper/sensitivity_runs.jsonl` |
| Sensitivities (zero-slope reserve, effort on drive) | `... --only zero_slope_reserve effort_on_drive --jobs 3` | 3 | 2026-12-22 01:05 | PENDING | same |

Measured cost under this load: a core Drink solve 5–13 min; effort on the received drive ≈ 54 min; zero-slope
reserve ≈ 18 min (one stroke trial, smoke test).

## Items

PENDING: one entry per E/L/R/S, M, P and T item.
