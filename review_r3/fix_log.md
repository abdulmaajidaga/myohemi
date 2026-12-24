# Fix log: review R3 (branch `fix-r3`)

Work started 2026-12-21 from `ad9b93a` (the review's edits, committed on `review-r3`). Every analysis design was
committed to `notes/decision.md` §18 before it ran. Status per item: **done**, **partly done**, **author item**,
**not done** (with the reason). Numbers: before → after, with the source table.

*Completed 2026-12-22 after all runs ended (last job 08:48).*

## Long jobs

Machine: 8 physical cores / 16 threads. All jobs run with `OMP_NUM_THREADS=1`; logs in the session scratchpad.

| Job | Command | Workers | Start | End | Output |
|---|---|---|---|---|---|
| Specification curve, all trials (stopped) | `python -m myohemi.analysis.specification_curve run` | 13 | 2026-12-22 00:01 | stopped 00:33 (trial invariance found, decision.md §18 correction) | `output/paper/specification_curve_runs.jsonl` (104 solves kept) |
| Specification curve, first trials | same, after the first-trial correction (decision.md §18) | 7 | 2026-12-22 00:43 | stopped 02:55 (268 rows) to add workers | same |
| Specification curve, continued | same (resumes from the run store) | 10 | 2026-12-22 02:55 | 08:48 (194 specifications, 1157 solves in all runs) | `output/paper/specification_curve*.csv` |
| Certification | `python -m myohemi.analysis.certify_optima --jobs 3` | 3 | 2026-12-22 00:43 | 01:50 | `output/paper/certify_optima.csv` |
| Prediction interval | `python -m myohemi.analysis.prediction_interval run --jobs 2` | 2 | 2026-12-22 00:43 | stopped 03:08 (27 rows) to add a worker | `output/paper/prediction_interval*.csv` |
| Prediction interval, continued | same, `--jobs 3` | 3 | 2026-12-22 03:08 | stopped 05:04 (58 solves stored) to add workers | same |
| Prediction interval, continued | same, `--jobs 5` | 5 | 2026-12-22 05:04 | 07:50 (168 solves; 22 complete draws, 2 with one failed solve) | same, plus `prediction_interval_per_draw.csv` |
| Bench mode check (`linear-uniform` vs the baselines solve, S11) | scratch script calling `bench.runner.solve` | 1 | 2026-12-22 07:11 | 07:41 (bit-identical) | D18 row "Bench mode" |
| Fixed-trunk Pick test, healthy first trials | `python -m myohemi.analysis.check_pick_elbow --fixed-trunk --healthy-first` | — | 2026-12-22 00:00 | 00:12 | `output/diagnostics/pick_fixed_trunk_healthy.csv` (36 solves) |
| Uniform-weakness baselines | `python -m myohemi.analysis.baselines_skill run --jobs 1` | 1 | 2026-12-22 00:43 | 03:07 | `output/paper/baselines_summary.csv`, `skill_scores.csv` |
| Sensitivities (TRIlong arm, s², passive as active) | `python -m myohemi.analysis.lean_mechanism run --only trilong_rot_arm force_s2 passive_as_active --jobs 2` | 2 | 2026-12-22 00:48 | 04:59 | `output/paper/sensitivity_runs.jsonl` → `sensitivity_runs.csv`, `sensitivity_summary.csv` |
| Sensitivities (zero-slope reserve, effort on drive) | `... --only zero_slope_reserve effort_on_drive --jobs 3` | 3 | 2026-12-22 01:05 | 02:54 | same |
| Branch check of the prediction interval's high-arm sips | `python -m myohemi.analysis.review_r3.branch_check` (design 375fe2d, before the run) | 3 (fixed in the script) | 2026-12-22 04:02 | 04:15 | `output/paper/branch_check.csv` (no multi-start miss; D18 result row, f992bbe) |

Checkpoint 2026-12-22 04:00: specification curve 1.7 solves/min with 10 workers, 780 left (≈ 11:45);
prediction interval 127 left on 3 workers (≈ 11:50); sensitivities ≈ 06:15, their workers then go to the
specification curve. The whole plan fits the one-day budget, so nothing was cut.

Checkpoint 2026-12-22 04:17: the prediction interval runs slower than estimated at 04:00 (15 Drink solves in 68 min on
3 workers, 13.6 min each; 126 left ≈ 9.7 h). Rebalancing: when the sensitivities end, the interval restarts
with 5 workers; when it ends, the specification curve restarts with its workers added. Both runs resume from
their run stores (a stop loses only the solves in flight).

Checkpoint 2026-12-22 07:51: the prediction interval ended at 07:50. The specification curve was **not** restarted with the freed workers, against the 04:17 plan: about 185 solves were left, its 10 workers run faster without the interval's load, and adding 5 would have saved about 10 min while discarding the 10 solves in progress. The free cores went to analysis and tests.

Measured cost under this load: a core Drink solve 5–13 min; effort on the received drive ≈ 54 min in the
smoke test, 50 solves (with the 25 zero-slope solves) in 1 h 49 min on 3 workers; zero-slope reserve ≈ 18 min
(one stroke trial, smoke test).

## Items

Commits are on `fix-r3`; "D18" = `notes/decision.md` §18 row; AF = Additional file. Numbers were recomputed
from the named output table, not copied from the review.

### Tier 1

| Item | Status | What was done | Files | Numbers (before → after; source) |
|---|---|---|---|---|
| T1 specification curve (M1) | done | Design D18 "Design T1" (660adec, before any run). Driver over axis × target (0.85/0.41/0.77/0.94) × weakness × neck × wrist × healthy couplings, plus measured-wrist Drink and neck +10°/rim 50 mm; the core configurations reproduce `full_model_drivecap.csv` exactly (max difference 0) and `full_model.csv` to 5.2e-3. Correction before analysis (D18, 3407d84): Drink predictions are trial-invariant, so each configuration runs on first trials (the review's fallback, here exact). Incomplete specifications are skipped and listed, never partly averaged. Git-history facts for the Discussion: see T1 note below. | `analysis/specification_curve.py`, `viz/spec_curve_fig.py` | Results "Structural choices", Figure 6 (`fig9_specification_curve.pdf`), AF1 Tables S4–S5, Discussion "How robust the main result is", D18 "Result T1". 193 sip specifications: shoulder below 0 in 125 (CI below 0 in 75), median −3.5° (−67.7 to +30.7); hand below 0 in 163; lean negative in 165. Dewald weakness + elevation axis: 45 of 49, never beyond −9.8°. Alone from the core: anterior axis +14.3°, McCrea +15.4°. All 26 specifications reaching −18.8° have McCrea weakness; 125 of its 336 stroke solves failed (none with Dewald, none healthy). Subsets (every solve ok, Dewald, Dewald + elevation) added after the results were seen, labelled so (`specification_curve_summary.csv`). |
| T2 both calibrations (M2) | done | (1) Dewald-like free test on the healthy model (D18 "Result T2"): 0.000 (all muscles free), −0.082 (other shoulder moments 0), 0.00–0.19 over the 18 scaled models; never the controls' 0.44, so no healthy-basis recalibration is possible, and both gains are reported side by side. (2) Non-monotone dependence diagnosed (P-8). (3) Table 3 (P-4) added, rows generated. Abstract (P-1; 334 words with headings) and Conclusions (P-2) rewritten last, with the excess-matched numbers next to the core ones and the robustness results (the shoulder's direction depends on the weakness pattern and the synergy's trigger). | `analysis/dewald_free_test.py`, `analysis/gain_dependence.py`, `analysis/stats_tables.py`, `tables/table3_calibration.tex` | Table 3 values from `synergy_gain_uncertainty.csv`, `synergy_excess_matched{,_left}.csv`, `left_replication{,_pooled}_stats.csv` |
| T3 lean mechanism, optimiser (M4, M5) | done | (1) Trunk moment split at the sip, both models (Results "How the trunk is held"). (2) Cost sensitivities: zero-slope reserve and passive moments priced as active (D18 result rows part 1 and 2). (3) TRIlong rotation moment arm × 0.268 (MoBL-ARMS/MyoArm median at the predicted sip postures). Results "What drives the lean" and Table 4. (4) Certification: 25 first-trial Drink optima, 200 feasible perturbations each, none lower; smoothed reserve moves no coordinate > 0.90° (Methods, P-13). (5) Envelope-gradient test with the posture-dependent synergy: `tests/test_r3_options.py`. (6) P-9 written; "solved exactly" no longer in the text; trunk outputs flagged as not validated in the scorecard text and the model card (b6322b8). Discussion "The shoulder stays high and the trunk leans" rewritten with these results (a2a918d). The review's mechanism (a) is supported only in part: the zero-slope reserve leaves the lean, passive pricing removes about 5° of it; the long head's rotation moment arm removes it all. | `analysis/certify_optima.py`, `analysis/lean_mechanism.py` | Healthy forward/lateral 0.79/2.16 N m all passive (18/18 actuators off); stroke lateral 25.0 N m, 16.8 passive (`certify_optima.csv`). Lean −12.3° → zero-slope −11.2, passive priced −7.1, TRIlong −0.2 (healthy shoulder bias +1.6 → −16.0°, hand −24 → −83 mm) (`sensitivity_summary.csv`) |
| T4 narrow claims (P-3, P-5, P-7, P-10, P-24; M3, M7, M9) | done | Pick elbow: fixed-trunk test on all 18 healthy first trials (17 solved; elbow error −3.5° mean vs −27.6° free trunk); Results and D15 corrected. Ellis: `full_arm` infeasible, locked wrist and no-synergy control reported; drive cap binds there and never at the sip (`drink_max_drive.csv`: 0.71/0.35). EMG at Drink alone reported beside the average (D18). Labelling sensitivity: committed script; 1.7° → 1.5° left-arm maximum, primary −18.83 → −18.97° (right), −11.14 → −11.31° (left). Dynamic: presented as an implementation check; subject 23's fixed-plan runs excluded by the 1 N m criterion (medians 0.5895 → 0.5890, 0.5016 → 0.5008); threshold dependence reported. M3: measure-specific guidance replaces "directions, not magnitudes"; hand-height decomposition. M7: dominance (7/7 dominant right, 5/6 non-dominant left); conclusion limited to direction and systematic errors. | `analysis/check_pick_elbow.py`, `label_sensitivity.py`, `emg_pattern.py --phase drink`, `hand_height_decomposition.py`, `check_drink_drive.py` | sources in the D18 rows named |
| T5 package (P-6, P-23) | done, with author items | Demographics from the dataset documentation and Averta 2021 (healthy group summary only; `[AUTHORS]` for individual ages). Reference style: guidelines unreadable (login), `[AUTHORS]` note with the tested switch. AF1 builds alone; AF2 built from `notes/decision.md` (pdflatex, not pandoc, which is not installed; section numbers kept; internal remarks and non-author names removed by a listed set of edits); AF3 builder with FILES.csv, column definitions, superseded folders. Repository: lock file, `gymnasium<1.3`, README Data section, CLAUDE.md numbers, status.md, drafts 1/2/4/5. P-23: Tables 2, S2, S3 generated and `\input`, drift test. AF3 index: text-number map by section (dad3464), checked by the builder (a misspelt path fails the build), new outputs added (f045b9e); superseded `rim_neck_free/` labelled (f8db1e0). | `paper/v2/tools/make_additional_file_{2,3}.py`, `stats_tables.py`, `tests/test_stats_tables.py` | — |

**T1 note, what was not available when the model was shaped** (git history): `full_model.csv` was last changed
2026-12-01 (698c9a8). The arm-support validation was first committed 2026-12-16 19:59 (aae6f0c), 40 min after
"linear stays core" (0bf2cd8, 19:19); Ellis 2017 was later used to flag the saturating form as contradicted
(29e6415) and prompted the drive cap (f65db82, no change in the drinking results). The left-arm plan e4e333d
(2026-12-17 23:37) precedes the left-arm IK (411a760, 23:54) and analysis (984be75, 2026-12-18).

### Tier 2

| Item | Status | What was done | Files | Numbers |
|---|---|---|---|---|
| Prediction interval (M6) | done | Draws of the synergy gain (0.807–0.985) and the weakness factors (D18 "Design Tier 2"; result row "Result Tier 2 (3)"): shoulder negative in 10 of 22 complete draws, PI [−8.8, 59.3]° (all draws [−8.7, 59.0]), excluding the measured −18.8°; high-arm branch in 5 draws, all with internal-rotation ratio ≤ 0.42; hand lower in 21/22, PI [−67.7, 77.9] mm; lean negative in all, PI [−21.7, −1.8]°. Results "Uncertainty of the deficit parameters", Table 4. Primary gap with percentile, BCa, Welch and permutation (P-14, done). | `analysis/prediction_interval.py`, `primary_gap_stats.py` | gap 11.4, percentile [0.8, 21.8], Welch [−1.3, 24.1] p 0.073, permutation p 0.051 (`primary_gap_stats.csv`) |
| Baselines and skill scores (M11) | done | Uniform weakness as in Kopke et al. (every muscle × 0.509), with and without the synergy; skill against "patients = healthy mean" (R1) and "healthy mean + leave-one-out measured difference" (R2). D18 result row (c641f13); uniform model on Dewald's test committed (1df0e9d). Methods (iii), Results "Baselines", Table 4. | `analysis/baselines_skill.py` | uniform: shoulder −0.3° / +18.9° with synergy (core −7.4); skill (difference forecast) shoulder 0.46 vs R1, −0.30 vs R2; hand 0.64 / 0.05 (`baselines_summary.csv`, `skill_scores.csv`, `baselines_dewald_test.csv`) |
| Effort on drive, s² (M5) | done | Switches `effort_on="drive"`, `force_scaling="s2"` (defaults bit-identical); D18 result rows part 1 and part 2 (a93aa4d). Results "What drives the lean", replication paragraph, Table 4. | `analysis/lean_mechanism.py` | effort on drive: lean −12.3 → −15.6°, shoulder −5.6°; s²: right −7.3° / −44 mm / −11.7°; left no-deficit −3.6 → −4.1° (survives), left stroke −9.1 → −12.9° (`sensitivity_summary.csv`) |
| Positioning (M10) | done | Kopke 2021, Sketch 2017 (planar), MyoAssist 0.1/1.0, metadata confirmed. | `intro.tex`, `discussion.tex`, bib | — |

### Tier 3 (text; each number re-checked)

| Item | Status | Change (source) |
|---|---|---|
| P-8 | done | "ranged from −6.3 to −7.4°" → "−7.2 and −6.3° (core −7.4°: not monotonic)", plus the diagnosis (frame effect; `synergy_gain_uncertainty.csv`, `synergy_gain_dependence*.csv`) |
| P-12 | done | co-contraction gain defined (slope through the origin; recording vs two postures), grid 0.15/0.25/0.35, healthy model 0.23 (first trials) vs 0.25 measured |
| P-14 | done | BCa, Welch [−1.3, 24.1] (p 0.073), permutation p 0.051, seed range of the lower bound 0.4–1.4° (`primary_gap_stats.csv`) |
| P-15 | done | Table S1 row: S5/S14 exclusion 2026-11-19, 8 h after an EMG comparison that included them |
| P-16 | done | Ellis 2007 0.63 = 20.5/32.6 N m in the one arm position with both torques |
| P-17 | done | head-bias residual +9.5 mm (SD 48.5) added (`sip_hand_height_terms.csv`) |
| P-18 | done | "within one standard deviation" → "within about 3 mm of the cadaver means", biceps and brachioradialis named (`elbow_moment_arms.csv`) |
| P-19 | done | glenohumeral centre: SCoRE (Ehrig et al. 2006, Crossref-checked) |
| P-20 | done | Prange: "3.5 months" and "triceps did not change" removed; `[AUTHORS]` to confirm from the full text |
| P-21 | done | Yoshida 3.7–4.3 → 3.8–4.3 N m (full text: 3.79 and 4.31 N m) |
| P-22 | done | healthy 0.00 by construction, with the free test |

### Review findings (verification report and scientific review)

| Item | Status |
|---|---|
| E1–E4, E6, E8–E11, L4, L5, L8 | applied by the review (ad9b93a); present in the current text (checked 2026-12-22). E4's wording is replaced by the final abstract (P-1). |
| E5 / P-5 | done (T4) |
| L1 / P-9 | done: TRIlong rotation moment 8.0/9.2 N m at the predicted sip vs 2.3 at the measured posture, rotation bias +21.2° (`passive_task_postures.csv`, `full_model.csv`) |
| L2 / P-10, M8 | done (T4) |
| L3, R5, M9 / P-3, P-11 | done (T4, D18 "Dynamic paragraph") |
| L6 / P-12, L7 / P-17, L9, L10 / P-20 | done (Tier 3); L9: the Discussion says "in one subject" |
| L11 / P-7 | done (T4) |
| L12 / P-24 | done (T4) |
| R1 / P-14, R3 | done; Holm p = 0.104 still stated |
| R2, M3 | done (T4 M3) |
| R4 / P-22 | done |
| R6, M7 | done (T4) |
| R7 / P-6 | done; healthy individual ages: author item |
| R8 / P-15 | done |
| S1 / P-18, S2, S3 / P-19, S5, S7 | done (S2 "subject-weighted means", S5 the S4 wrist limit named in Results) |
| S4 | no change needed; "solved to tolerance" used (P-13) |
| S6 | left as 4.6 (trial mean), as the review allows |
| M1 | T1 |
| M2 | T2 |
| M4, M5 | T3 and Tier 2 |
| M6 | Tier 2 |
| M10, M11 | Tier 2 |

### Errors found in this round (not in the review)

Found by re-deriving Methods and Discussion numbers from the outputs while the long jobs ran
(2026-12-22 02:05–02:15):

| Where | Before → after | Source |
|---|---|---|
| Methods (co-contraction), Discussion (Limitations), Table S1, model card | stroke model's co-contraction gain "median 0.26" → **median 0.19**; "ratio" → "gain" | `full_model.csv`, stroke model's rows only (`calibrate.cocontraction_gains` mixed in the no-deficit model's rows; fixed, 1c9c7a2); D18 row |
| Discussion (Ellis) | McCrea healthy extension/flexion ratio "about 0.73" → **about 0.74** (0.738) | `diagnostics/elbow_strength_reference.csv` |
| AF3 index | `posture/calib/rim_neck_free/` was cited for the rim calibration; it is the 2026-11-27 grid replaced on 2026-12-01 (leave-one-out 16 vs the paper's 15 of 18) → labelled superseded | git history of `rim_loo.csv` |

Found later in the round (2026-12-22, while writing up the robustness analyses):

| Where | Before → after | Source |
|---|---|---|
| `docs/MODEL_CARD.md` | healthy co-contraction gain "0.248" → **0.233** (calibration grid; 0.218 in `full_model.csv`); stroke "simulated gain median 0.255" → **0.19** (stale values from earlier model versions) | `calibrate.cocontraction_gains` on `cocontraction_grid.csv` and `full_model.csv` |
| Model card, bench runner comments | "received drive not capped by the solver" → capped at 1 with the linear synergy since 2026-12-17 (not in the saturating mode) | `drinking.predict(drive_cap=None)`, D15 |
| `analysis/specification_curve.analyse` | factor effects paired the neck +10°/rim 50 mm one-off with the grid (index duplicate, crash); restricted to the grid, regression test (f7a1f27); readouts unchanged | `tests/test_r3_options.py` |
| Methods, Table S4 caption | failed solves described as "missed the equilibrium tolerance"; one of the two failed interval solves had residual 1.8e-5 N m (glass orientation or drive cap failed) → "failed the solver's constraint check (target, glass orientation, equilibrium tolerance, drive cap)" | `prediction_interval_runs.csv` |
| `notes/decision.md` §18 | two-column header with three-cell rows (GitHub hid the third cell); two older four-cell rows → header "Decision \| Reason / evidence \| Where", rows merged (layout only) | AF2 builder notes |
| Prediction-interval rule | the complete-draw rule (f5ca634) was set during the run, after draws 0 and 4 had been seen and before any failed solve; disclosed in Methods and D18, with an all-draws interval next to it | git history |
| Results "Structural choices", Discussion §4.1, Conclusions, intro, D18 | "Two choices decided the shoulder's sign" / "rests on" → "depends on the weakness source and the trigger together": each changed alone from the core reverses it, but with McCrea weakness the sign is mixed (62 of 96 specifications negative; 14 of 30 where every solve passed); counts added | `specification_curve.csv`; D18 correction row |
| Results "Baselines" | "skill for shoulder elevation and wrist height only" held for the raw forecast, not for the headlined one (shoulder rotation 0.25, chest forward displacement 0.11, plane of elevation 0.04 also positive); trunk forward lean (−0.05) and forearm rotation (−0.41) added to the "did worse" list | `skill_scores.csv` |
| Results "Uncertainty" | internal-rotation ratio ≤ 0.42 is not sufficient for the high branch: draw 10 (0.41) stayed low (+4.9°), now stated | `prediction_interval_per_draw.csv` |
| Results "Structural choices" | "raised the shoulder by 14.3 and 15.4°" (read as a change from the core) → "made the difference positive (+14.3 and +15.4°)" | `specification_curve.csv` |
| Methods, Table S4 caption | gains recalibrated per axis are identical for both axes (stated); Table S4's core intervals differ from Table 4's in the last digit (one RNG stream vs reseeded per measure, same seed; stated) | `specification_curve.csv`, `paper_stats.py` |
| Discussion §4.1 | "Twelve of the thirteen structural choices" (the review's count) → "Twelve of the fourteen development choices" of Table S1 (2 after measured differences only) | AF1 Table S1 |

Checked and correct: rim leave-one-out 15/18 and RMS 34.7–38.7 mm; w and trunk factor 17/18; synergy
normaliser 31.9 N m (anterior 30.4); Pick→Drink time 1.576 s (mean of subject means); seed range of the
gap's lower bound 0.40–1.36°; head-bias terms (−24.3, neck −35.1, other +1.4, residual +9.5 SD 48.5 mm);
neck-held first trials −15.9 → +12.2 mm, shoulder +3.5 → +7.4°; elbow strengths (0.41, 83/34 N m; stroke
0.29; Dewald 0.73–0.75; Danneskiold 0.71–0.90; Ellis 2007 0.63); moment arms vs Murray; holdable load 17 /
29 / 32 %; TRIlong rotation 10.3 vs 2.7 N m at Ellis's posture; Ellis feasibility thresholds.

### Corrections to the review

- **Permutation p (verification report).** The review's `independent_stats.py` used scipy's two-sided
  `permutation_test`, which doubles the smaller one-sided p, and reported "same p" with 84 exact-match
  failures. The paper's definition (share of all C(25,7) = 480,700 splits with |d| ≥ |d0|) reproduces every
  value (0 failures; `analysis/review_r3/independent_stats.py`). The two definitions differ by up to 0.061
  (e.g. Drink chest displacement 0.216 vs 0.155), and agree at the 0.05 level for all 24 measured rows. No
  paper number changes.
- **Lean mechanism (a), cost structure (T3).** The review attributed the lean to the reserve's linear price of
  active trunk torque from zero activation, with passive moments free at the margin. Only partly supported:
  a reserve with zero slope at zero activation leaves the lean almost unchanged (−11.2° vs −12.3°), and
  pricing passive trunk and neck moments like the actuators reduces it by about 40% (−7.1°). Mechanism (b),
  the long head of triceps' shoulder-rotation moment arm, is confirmed: scaled to MoBL-ARMS's it removes the
  lean (−0.2°), at the cost of the healthy fit (shoulder bias +1.6 → −16.0°, hand −24 → −83 mm)
  (`sensitivity_summary.csv`; D18 result rows part 1 and 2). The text reports both.

## Verification (2026-12-22, after the last run)

- Compile: `main.tex` and `additional_file_1.tex`, 0 errors, 0 warnings, 0 bad boxes, 0 undefined references.
- AF2 (274 entries, no missing glyphs, 0 overfull boxes) and AF3 (204 files, 23 superseded) built.
- `paper_stats` rerun: `paper_stats.csv` unchanged. `stats_tables`: Tables 2–4, S2–S5 regenerated; drift test passes.
- Unit tests: 171 run, 3 skipped, OK (46 s, idle machine).
- Number trace (`paper/v2/tools/trace_numbers.py`): abstract, Conclusions, Table 1 (hand-typed) and the new
  Results/Discussion paragraphs, 64 of 64 recomputed from the outputs.
- Independent verification (one general-purpose subagent, given only the compiled PDFs and `output/`, told to
  recompute rather than copy and to report MATCH / MISMATCH / CANNOT CHECK): about 230 printed numbers of the
  abstract, Results (Baselines, Uncertainty, Structural choices, lean, left-arm s²), Tables 4, S4, S5, Discussion
  §4, Conclusions and Methods "Robustness analyses" recomputed from the lowest-level tables (per-solve and
  per-draw runs, `full_model.csv`, `left_replication.csv`); its own bootstrap reproduced the prediction interval
  (−8.8 to 59.3–59.6°). **No numeric mismatch.** Cannot check from `output/`: 0.509 and Dewald and Beer's
  0.59 (code constants, `DEWALD_RATIOS`; mean 0.50875), 0.268 (in `output/diagnostics/passive_curve_opensim_compare.csv`,
  median 0.2680 of 88 predicted sip postures, recomputed here), process claims (1000 bootstraps per draw, rule
  timing; in the code and git history). Misleading or ambiguous readings: six, all corrected in the text
  (table above, D18 correction row); none changed a number. Its seventh note, that the specification curve's
  core is equal to `paper_stats` at printed precision but not bit for bit (≤ 4e-4°, drive-cap code), was
  already recorded in Result T1; the paper claims no exact equality there.
- After the corrections (f1aa582): trace 71 of 71 (seven checks added for the new statements); unit tests
  171 run, 3 skipped, OK (46 s); `main.tex` (43 pages) and `additional_file_1.tex` (6 pages) 0 errors,
  0 warnings, 0 bad boxes, 0 undefined references; AF2 275 entries, no missing glyphs, 0 overfull boxes;
  AF3 204 files (23 superseded) at f1aa582. Two stale text dumps of an old AF2 removed from `upload/`.

## Journal format (2026-12-23, from JNER's Research article guidelines, read by the user while logged in)

Article type: Research. Changes, none to a number or a claim (trace 71 of 71):
- References numbered in citation order, Vancouver (`vancouver.bst`, natbib `numbers`); every `\citet` written
  out as "Name~[n]" (`vancouver.bst` gives natbib no author names). The U-Limb dataset cited as a reference
  (DataCite metadata, version 4.0) and given in the Availability statement in the journal's template form;
  the myo-sim entry restyled as a web document. BibTeX: 0 warnings.
- Double spacing (`setspace`; floats stay single), line numbers kept, no date line, title without a forced break.
- Availability of data and materials: the journal's template sentence and its software block (project name,
  home page, operating system, language, requirements; licence left to the authors).
- Methods, new last subsection: use of a large language model, as the journal requires, with an
  `[AUTHORS: ...]` note for the authors to confirm its extent and their review.
- Caption titles cut to at most 15 words (Table 4, Figure 7, Table S2).
Not changed, for the authors: person-first language (recommended, about 200 uses of "patient"), the STROBE
checklist, the cover letter, the corresponding author (`paper/v2/UPLOAD.md` §4).

Author items filled (2026-12-23, user instruction: use v1 of the paper and its documents): authors,
affiliations, corresponding author and e-mails (`paper/title_page.txt`, `paper/main.tex`); ethics ("no
additional ethical approval was required", v1); competing interests (v1, in JNER's wording); funding and
acknowledgements (v1); Authors' contributions adapted from the v1 cover letter's joint statement; the paper
title in Additional file 2's header. Large-language-model statement reworded by the user (no "propose",
no "draft"; "assist in verifying the text against the published research"), with v1's review-and-responsibility
sentence. Repository URL/DOI, Zenodo DOI and licence stay open (v1 had none).

Springer Nature template (2026-12-24; package supplied by the user, December 2024 version): the submission
manuscript is generated as one file (`tools/make_sn_manuscript.py` -> `upload/manuscript/`), class options
referee, lineno, sn-vancouver-num; same sources, same 56 references, figures, sections and equation as
`main.tex`; references to Additional file 1 written out; every table as `table*` (the class's threeparttable
breaks a boxed tabular; tested). Compile: 0 warnings, 0 undefined references, 0 BibTeX warnings, apart from
the class's own per-page underfull-vbox message (its sample shows it too). 67 pages.

Decision log no longer uploaded (2026-12-24, user decision; the code repository is public): the paper cites
it as "decision log, §n", `notes/decision.md` in the code repository (new reference `myohemirepo`, URL to be
filled in). The source-data ZIP becomes Additional file 2 (`tools/make_additional_file_2.py`, formerly
`make_additional_file_3.py`); the decision-log PDF builder is `tools/make_decision_log_pdf.py`, writing to
`paper/v2/decision_log/` (not for upload). Bare "Additional file 2" mentions that meant the log were
reworded by hand (Methods opening, LLM statement, Availability, AF1 Table S1 note); line-split mentions
found by a multi-line search. Both PDFs: no "Additional file 3", no "Additional file 2, §"; trace 71 of 71;
tests OK.


Repository made ready for publication (2026-12-24, user decisions): repository
https://github.com/abdulmaajidaga/myohemi (in the paper, reference `myohemirepo`). Licence Apache-2.0:
`LICENSE` is the unmodified Apache 2.0 text (identical to the copies shipped by MyoSuite 3.1.0 and
myo_sim 0.2.5); `pyproject.toml` declares `license = "Apache-2.0"` (setuptools >= 77; a test wheel carries
`License-Expression: Apache-2.0` and the file); the Software block reads "Licence: Apache License 2.0; any
restrictions to use by non-academics: none". No copyright line was added (holder not stated by the authors).
The v1 manuscript files in `paper/` are no longer tracked (kept on disk, ignored); they stay in git history.
README: the internal sections on the earlier manuscript, the target-journal list and the authors' open-item
list were removed (the open items are in `UPLOAD.md` §4); the Paper section now says the two checks were run
by separate AI agents, as their reports record.

Author answers (2026-12-24): healthy subjects' ages and sexes are not in the dataset (the [AUTHORS] note is
removed; the text already gives the group figures and says why). Authors' contributions per the
corresponding author: AMA conception and design, phase labelling, directing the analysis, interpretation;
SM supervision and critical revision. No Zenodo deposit: the Software block names git tag `v1.0` (to be
created on the submitted commit); the processed kinematic targets are stated as regenerated by the code from
the U-Limb recordings, with the hand-labelled phases in the repository. Left-arm plan: now public with the
repository (commit `e4e333d`, an ancestor of the published `main`), not registered, git dates not certified.
The LLM statement is unchanged (the user's wording of 2026-12-23).

Prange et al. 2009 (NNR 23:478) checked against the full text supplied by the author (2026-12-24; the PDF is
kept out of git): Table 1, 8 analysed of 10 recruited, time post-stroke median 3.5 months (range 1-42),
Fugl-Meyer median 43.5 (33-60)/66; "mild hemiparesis" (abstract), "mildly to moderately affected"
(Discussion); Freebal, "adjustable to the arm weight of the participant", no fraction stated; trunk strapped,
table-top reach and retrieval; during reach every muscle except triceps lower (P <= .001), triceps very low
throughout. These match notes/literature_arm_support.md §4a. Results: the [AUTHORS] note replaced by these
facts ("mild hemiparesis" became "mildly to moderately impaired (Fugl-Meyer 33-60 of 66)"; "at least half
subacute" from the median); Methods: support level and task stated; Discussion: cohort difference added.
No number of ours changed; trace 71 of 71.

Submission package finished (2026-12-24, user instruction "finish it all"):
- Person-first language (JNER: avoid "patient"): all 218 uses in the text and tables replaced by ordered,
  context-specific rules, then every changed sentence reviewed by hand (literature cohorts named by their
  authors, e.g. "Ellis et al.'s participants"; the simulated person called the model). Figure labels in
  Figs 1, 2, 5, 7 and 8 changed in `viz/paper_figs.py` and regenerated (`--only`); their text differs from
  the committed figures only in those labels. Table 2's generator caption matches; its committed `\input`
  wrapper kept (the inline rows paper_figs would write are identical). Abstract 348 words with headings.
  Table S1 allowed a float page (it now fills one). Cited titles unchanged.
- STROBE (cross-sectional) items checked against the text; three gaps closed in Methods: the design term
  ("secondary, cross-sectional analysis", also in the abstract), how the sample size was set, and how
  marker gaps were handled. The participant flow was incomplete: two further right-arm participants
  (S17, perinatal stroke tested on the non-dominant arm; S19, all trials set aside as corrupted) and three
  set-aside stroke trials (S12 x2 corrupted, S1 x1 outlier) were not reported. Now stated in Methods,
  Data, with the reasons for the set-asides given as unrecorded (they predate the 2026-11-18 audit), and
  recorded in decision.md §0. README's description of those folders ("damaged or implausible marker data")
  was not supported by any record and was corrected.
- Cover letter (`cover_letter.tex`) and STROBE checklist (`tools/make_letter_and_checklist.py`, official
  item wording, page of each item found by anchor in the built manuscript) -> `upload/`.
- README data note: Harvard Dataverse was unavailable (redirect to its status page), so the release's
  file names could not be checked; the note says so and gives the layout the code expects.
Checks: main and Additional file 1 0 warnings; submission manuscript 68 pages, 0 issues; trace 71 of 71;
tests OK (skipped=3).

Set-aside trials, reason supplied by the author (2026-12-24): the stroke trials in `corrupted …/` and
`outlier/` were set aside by the author for damaged or implausible marker data. Methods, Data now give that
reason instead of "not recorded"; decision.md §0 row and README updated; STROBE item 13b points to it.

Participant flow diagram (2026-12-24, STROBE item 13c): new Figure 1 (`fig0_participant_flow`, drawn by
`viz/paper_figs.fig0`), placed in Methods, Data. Counts are read from `output/audit/trials.csv` and
`data/audit.COHORT_EXCLUDED` and asserted against the analysed cohorts of `posture/full_model.csv` and
`posture/left_replication.csv` (right arm 11 -> 9 -> 7 participants, 33 -> 27 -> 18 trials; healthy 20 -> 18 -> 18,
59 -> 53 -> 52; left arm 8 -> 6, 24 -> 18). Later figures renumbered +1; hard-coded references updated
(Additional file 1 "Figure 7", Additional file 2 index map, UPLOAD.md, checklist 13a/13c). Additional file 2
index made person-first. Checks: main 59 pages and Additional file 1 0 warnings; submission manuscript 10
figures, 69 pages, 0 issues; trace 71 of 71; tests OK (skipped=3).
