# Numbers audit, paper v2 (2026-12-18)

Scope: every quantitative claim in `paper/v2/{abstract,intro,methods,results,discussion,conclusion,supplement_S1_history}.tex`,
`tables/table1_ik.tex`, `tables/table2_differences.tex`, figure captions, and `paper/v2/numbers.md`.
Each value was read from its source file and, where cheap, recomputed with
`/home/abdul/miniconda3/envs/myohemi/bin/python` (`OMP_NUM_THREADS=1`): subject means and Mann–Whitney/Holm from
`output/posture/full_model.csv`; IK statistics from `output/ik4/*.csv`; Spearman from the EMG table; bench
changes from the scorecards; Ellis/Prange ratios from `output/bench/validation/*.csv`; patient demographics from
`data/Patients_details_MHH_extended.docx` (XML). No simulation was rerun. No repo file other than this one was changed.

Tables 2, S2 and S3 were checked cell by cell with a script that formats every `paper_stats.csv` value the way the
tables print it (1 decimal, $-$ signs, p to 3 decimals) and diffs it with the .tex: **all cells of Table 2, S2 and
S3 match** (the only difference is the neck row's "--", which is NaN in the CSV, as intended).
`paper_stats.csv` itself was re-derived for the measured columns: subject means, differences, Mann–Whitney p and
Holm p (12 measures per phase) reproduce exactly; 480 700 = C(25, 7).

Verdicts: OK = value and rounding agree with the source; MISMATCH = the source says something else;
ROUNDING = the value is the source's, rounded differently or ambiguously; UNSOURCED = no file gives it.

## 1. Non-OK items

| location | quoted value | source | verified value | verdict |
|---|---|---|---|---|
| results.tex:125 | triceps ×0.5: "cost of both models halved (healthy 2.3 to 1.1, **stroke 5.2 to 2.5**)" | `output/posture/full_model.csv`, `full_model_triceps_half.csv`, Drink, `cost` | stroke model (weakness dewald): **8.2 → 3.9** (subject means 8.208 → 3.905; trial means 8.18 → 3.88). 5.20 → 2.48 is the mean over *all* stroke-group rows, i.e. the stroke model and the no-deficit model (2.22 → 1.07) averaged together. Healthy 2.29 → 1.09 OK. "Halved" still holds (×0.48). Same error in notes/decision.md:331. | MISMATCH |
| results.tex:64 | trunk axial rotation of the stroke model "7.5$^\circ$ ([4.1, 10.2])" | `output/paper/paper_stats.csv` drink/trunk_axial `diff_model` | 7.449 → **7.4** [4.1, 10.2]; Supplementary Table S2 prints 7.4. Also 7.5 in notes/decision.md:331. | ROUNDING (inconsistent with S2) |
| methods.tex:147–148 | "The patients' EMG ratio is higher (0.70), but **the stroke model already exceeds it** with the normal coupling, so no stroke excess was added." | `output/emg_audit/cocontraction_task12.csv` (EMG 0.2523 / 0.7009); recomputed from `full_model.csv` `pred_a_triceps/pred_a_biceps`; notes/decision.md:292 | Current core stroke model: median triceps/biceps ratio over patients **0.29** (slope through origin 0.19); healthy 0.25 (calibration OK). decision.md:292 (latest run with k = 0.250): "elbow gain healthy median 0.248, **stroke 0.255** (EMG 0.70)". The "exceeds" claim comes from the superseded McCrea-weakness run (decision.md:267, stroke 0.771). The stroke model is far *below* 0.70. | MISMATCH |
| results.tex:74–75 | synergy-gain sensitivity: "the model's subject-sampling intervals above are **narrower than this range**" | `output/paper/synergy_gain_uncertainty.csv`; `paper_stats.csv` | Shoulder: gain range −5.48 to −7.43 (width 1.9°) vs CI [−9.2, −5.7] (width 3.5°): the CI is *wider*. True for wrist height (range 23.3 mm vs CI 19.3 mm) and lateral lean (9.6° vs 8.0°). False for the primary measure. | MISMATCH |
| results.tex:112–113 | "MyoArm's **long head of triceps** produces a passive elbow-extension moment of 4.6–5.2 N m at the sip" | `output/diagnostics/passive_task_postures.csv` (Drink, pred); notes/decision.md §15 ("passive elbow −4.6 (stroke model) to −5.2 Nm (healthy model), ≈ −3 Nm from TRIlong") | 4.58 / 5.18 N m (group means, stroke / healthy) is the **total** passive elbow moment; TRIlong contributes 2.54 / 3.02 N m (TRImed 1.2–1.3, TRIlat 0.7–0.8). The numbers are right, the attribution to the long head alone is not. | MISMATCH (attribution) |
| results.tex:82–84 | Pick: "two patients on a branch with the plane of elevation near 120°, **the other five with the wrist … at its flexion and deviation limits**" | `full_model.csv`, stroke model, Pick, `pred_wrist_flexion/deviation`, `pred_elv_angle` | S1 119.6°, S3 108.4° mean plane (S3_12_2 is 86°) OK. Of the other five: S11 is at **neither** limit (flexion −26 to −31°, deviation −3 to +6°, elbow 42–58°: a third pattern); S12 at both (−45°, +25°); S13, S16, S4 at the flexion limit only (deviation 20.9–23.6°, limit 25°). decision.md:323 has the same over-generalisation. | MISMATCH |
| discussion.tex:74–75 | MyoArm ext/flex 0.41 "against **0.71–0.90** in healthy adults~\citep{dewald2001,mccrea2003}" | notes/decision.md §15 (line 334); docs/MODEL_CARD.md:168 | 0.71–0.90 is Danneskiold-Samsøe 2009 (across sex and age); Dewald & Beer non-paretic 0.73–0.75, McCrea healthy 0.74. The range is right but its source is not among the two cited papers (the model card cites all three). | MISMATCH (citation) |
| discussion.tex:82–83 | TRIlong "rotation moment arm **three to six times** that of MoBL-ARMS" | notes/decision.md §15 (passive curve vs OpenSim row) | Source gives 21–35 mm (MyoArm) vs 5–8 mm (MoBL-ARMS), i.e. 2.6–7×, and states "couples to humeral rotation **4–5×** more … ≈4× its parent's". "Three to six" appears nowhere. | UNSOURCED (approximate) |
| results.tex:188–189 | "S1's path crosses a discontinuity … (path length jumping **70–90 mm** between neighbouring postures)" | `output/envs/c2_feasible_duration.csv` `jump_mm`; notes/decision.md §16 | S1: 79.8 mm (decision §16: "70–80 mm"). 89.6 mm is S3's, 76.4 mm healthy 23's. For S1 the range should read 70–80 mm (or "about 80 mm"). | MISMATCH (minor) |
| results.tex:180–181 | "held posture within **0.011$^\circ$** of the static one" (sentence about the five stroke models that follow the plan) | `output/envs/b3_summary.csv` `max_replan_vs_A_deg`; `b3_consistency.csv` | 0.0106° is the elbow-torque replan of S3, one of the two excluded models; over the five models the maximum is 0.0027°. The bound is true but not for the stated set. | MISMATCH (minor) |
| methods.tex:17 | patients "aged **36.7**–67.2 years" | docx: S1 36.65 y; notes/decision.md §10: "S1 (36.6 y …)" | 36.65 rounds to 36.6 or 36.7 depending on convention; decision.md says 36.6. Pick one and use it in both. | ROUNDING |
| table1_ik.tex:165 | stroke shoulder elevation r min "(0.83)" | `output/ik4/validation.csv` (r stored to 3 decimals) | subject mean 0.835 (exactly on the half; float rounds to 0.83). Not wrong, but the underlying value is unknown beyond 3 decimals. | ROUNDING (borderline) |
| results.tex:202–204 (Fig. 2 caption) | "healthy subject 23 … the subject whose predicted shoulder elevation at the sip is closest to the group median" | `output/bench/gravity50/scorecard.csv` `base_pred_shoulder_elv` | Median of 18 = 72.408°; subjects 23 (72.660) and 06 (72.156) are **tied** at 0.252° from it. 23 is a valid choice but not unique. Stroke S11 exact (65.0635 = median). | ROUNDING (tie; note) |
| results.tex:116–117 | Kodek: "model 4.3–5.3 N m vs about 3.5–4.1 N m at elbow **90–110$^\circ$**" | notes/decision.md §15 (Kodek row) | Model range is at elbow 90–110°; Kodek's 3.5–4.1 N m is at elbow 90–105°. | MISMATCH (minor) |
| numbers.md:92–166 | commit column `6933e81` for `output/paper/paper_stats.csv` | `git log -1 -- output/paper/paper_stats.csv` | Last commit is `fd54204` (added permutation/BCa/Holm columns; existing columns byte-identical, checked). Values in numbers.md are still correct; the hash and "HEAD f4c6bee" are stale. | MISMATCH (metadata only) |
| supplement_S1_history.tex:19–26 | dates of the structural choices (2026-11-20 … 2026-12-17) | notes/decision.md §11d–15 | Sections carry dates (11d/12: 2026-11-20; 13: 11-27; 14: from 11-27; neck free 2026-12-01; drive cap §15 2026-12-17) consistent with the table, but the individual rows of §14 are not dated, so 11-28 and 11-30 could not be verified row by row. | UNSOURCED (partly) |

Not found as an explicit number anywhere but derivable, all OK on recomputation: "less than half" (7.43/18.83 = 0.39),
"40% higher cost" (11.48/8.21 = 1.40), "deficits added about −5.5°" (−9.07 + 3.61), "70–86%" (100 − 30, 100 − 14).

## 2. Items verified OK

### Abstract
| location | quoted value | source | verified value | verdict |
|---|---|---|---|---|
| abstract.tex:8–9 | 18 healthy, 7 stroke | `output/ik4/ik_report.csv` | 18 / 7 subjects | OK |
| abstract.tex:19 | shoulder 7.4° (95% CI 5.7–9.2; measured 18.8°) | paper_stats drink/shoulder_elv | −7.428 [−9.201, −5.668]; −18.832 | OK |
| abstract.tex:19–20 | hand 47 mm (measured 77 mm) | paper_stats drink/wrist_up_mm | −46.632; −77.341 | OK |
| abstract.tex:21 | trunk 12° away from the arm | paper_stats drink/trunk_lateral | −12.340 (− = to the left, away from the right arm; decision §14) | OK |
| abstract.tex:23 | replication shoulder −9.1 vs −11.1° | `output/posture/left_replication_stats.csv` | −9.069 vs −11.145 | OK |
| abstract.tex:23 | hand −37 vs −63 mm | left_replication_stats | −36.623 vs −62.907 | OK |
| abstract.tex:26 | cannot hold loads above 12.5% | `output/bench/validation/ellis2017_fixed_posture.csv` (linear, held, elv_only, elbow 110) | valid at 12.5% (residual 3.8e-4), no equilibrium from 25% (residual 1.15 N m) | OK |
| abstract.tex:28 | cost −39% (50%) and −65% (100%) | `output/bench/gravity50|100/scorecard.csv` | −39.05, −65.06 | OK |

### Introduction
| location | quoted value | source | verified value | verdict |
|---|---|---|---|---|
| intro.tex:26 | controllers evaluated in five to nine participants | paper/v2/related_work.md:43–45 | n = 5, 9 (5+4), 9 | OK (literature) |
| intro.tex:64–68 | 66-point FMA-UE; 20-point partial FMA | docx; decision §10 | as stated | OK |
| intro.tex:96–98 | 18 healthy, 7 patients | ik_report | 18 / 7 | OK |
| intro.tex:99–100 | less than half of the shoulder difference | paper_stats | 7.43 / 18.83 = 0.39 | OK |

### Methods
| location | quoted value | source | verified value | verdict |
|---|---|---|---|---|
| methods.tex:9 | 30 activities, task 12 | decision §10 (task list) | as stated | OK |
| methods.tex:13–14 | 16–20 of 20, mean 18.7 | docx (S1 16, S3 19, S4 19, S11 18, S12 20, S13 19, S16 20) | 131/7 = 18.71 | OK |
| methods.tex:14 | strokes at birth and at age 4.7 | docx: S14 56.13 y / 2927 wk; S5 24.89 y − 1052.71 wk | S14 perinatal; S5 4.71 y | OK |
| methods.tex:16 | 4 men, 3 women | docx | S1, S3, S11, S13 m; S4, S12, S16 f | OK |
| methods.tex:17 | 67.2 years (upper) | docx S11 67.24 | 67.2 | OK |
| methods.tex:17 | 2.3–8.5 years after stroke | docx: S13 119.57 wk, S12 445.43 wk | 2.29, 8.54 y | OK |
| methods.tex:17–18 | 18 trials; 52 trials | ik_report | 18; 52 | OK |
| methods.tex:20–21 | 12 EMG muscles; 14 healthy, 7 patients | decision §10 (EMG rows); emg table `emg_n` 14/7 | as stated | OK |
| methods.tex:23 | middle 30–70% | decision §10 / Open | as stated | OK |
| methods.tex:24 | ten channels with a counterpart | `emg_pattern_model_vs_emg.csv` | 10 rows | OK |
| methods.tex:31 | myo_sim 0.2.5 | CLAUDE.md; decision §7 | pinned 0.2.5 | OK |
| methods.tex:60 | 63 muscles | decision §7 | 63 | OK |
| methods.tex:61–62 | trunk flexion 137, extension 313 N m, men 40–59 | decision §11c | 137 / 313 | OK |
| methods.tex:68 | glass 0.25 kg | `controller/drinking.py` (glass 0.25); full_model `glass_drink` | 0.25 | OK |
| methods.tex:92 | ρ = 10^5 | `controller/posture.py:79` RHO = 1e5 | 1e5 | OK |
| methods.tex:93 | accepted if ‖s‖ < 10^-3 N m | posture.py:793 `res < 1e-3` | 1e-3 | OK |
| methods.tex:98 | gradient tolerance 10^-10 | posture.py:595/648 gtol 1e-10 | 1e-10 | OK |
| methods.tex:99–100 | constraints 0.5 mm, 1°; SLSQP ftol 10^-10, 300 iterations | posture.py:748, 780 | tol_mm 0.5, tol_deg 1.0, maxiter 300, ftol 1e-10 | OK |
| methods.tex:101–103 | Pick 6 starts (elev 30, elbow 60, planes 20/60/100, forearm ±40); Drink 12 (elev 70, elbow 120, neck 0/20) | drinking.py:97–102 START_GRID, SIP_START_GRID | 3×2 = 6; 3×2×2 = 12 | OK |
| methods.tex:104 | alternative optimum: within 5%, > 10° | `bench/runner.py:65` | 0.05, 10.0 | OK |
| methods.tex:111 | glass tilted 65.1°, 1 dl | decision §13 | θ = 65.1° | OK |
| methods.tex:113, 119 | rim 35 mm | decision §14; full_model `rim_height_mm` | 35.0 | OK |
| methods.tex:118 | w = 0.3, trunk factor 3, 17 of 18 | decision §11d | "w 0.3, trunk factor 3 for 17 of 18" | OK |
| methods.tex:120 | rim 15 of 18 | decision §14 (core rerun) | "chose 35 mm 15/18" | OK |
| methods.tex:120–121 | RMS 34.7–38.7 mm over 20–80 mm | decision §14 | 34.8/34.7/35.3/36.7/38.7 | OK |
| methods.tex:140 | Dewald posture 80° abd, elbow 90°; normaliser 31.9 N m | decision §14 | 31.9 Nm | OK |
| methods.tex:140–142 | k = 0.891; 0.85 secondary flexion; controls 0.44 | decision §14 (Fig. 4 digitised; recalibration 0.891) | as stated | OK |
| methods.tex:145–147 | co-contraction k = 0.25; EMG median 0.25, 14 subjects; patients 0.70 | `cocontraction_task12.csv` (0.2523, 0.7009, 14/7); decision §14 | as stated; model healthy median 0.247 (recomputed) | OK |
| methods.tex:150 | Dewald cohort FMA-UE 17–56 | decision §14 | 17–56/66 | OK |
| methods.tex:160 | 10 000 resamples | paper_stats.py; numbers.md header | 10 000 | OK |
| methods.tex:162 | primary measure named 2026-11-20 | decision §11d–12 date | 2026-11-20 | OK |
| methods.tex:166 | Holm over 12 measures per phase | recomputed Holm | matches `p_mannwhitney_holm` | OK |
| methods.tex:168–169 | 480 700 relabellings of 25 subjects | C(25,7) | 480 700 | OK |
| methods.tex:174 | Dewald 95% interval 0.67–1.04; gains 0.702 and 1.000 | synergy_gain_uncertainty.csv; decision §15 | 0.70218, 1.0 | OK |
| methods.tex:175 | test saturates at 0.95 | synergy_gain_uncertainty.csv `fraction_reached` | 0.95417 | OK |
| methods.tex:186–188 | Ellis posture 90° abd, 40° horiz. add., elbow 110°; loads 0–50% | decision §15 (Ellis full text row); ellis CSV `L` | as stated | OK |
| methods.tex:190 | elbow 70° sensitivity | ellis CSV | elbow 70 rows | OK |
| methods.tex:191 | Prange 0, 50, 100% support | prange CSV `fraction` | 0, 0.5, 1.0 | OK |
| methods.tex:204–205 | bench: first trial per subject; 50/100% gravity, 2 N m elbow | scorecards (1 trial/subject) | as stated | OK |
| methods.tex:207–208 | physics 2 ms, control 10 ms | `output/envs/reference_episodes.csv` timestep 0.002, dt_control 0.01 | as stated | OK |
| methods.tex:209 | min-jerk 1.576 s = healthy mean | `output/envs/b4_summary.csv` healthy_T_mean 1.5757; envs/plan.py:21 | 1.576 | OK |
| methods.tex:210 | sip held 1 s | envs/plan.py:145 `hold=1.0` | 1.0 | OK |
| methods.tex:211 | Kp 1600, Kd 80 | envs/patient_controller.py:10, 43 | 1600, 80 | OK |
| methods.tex:53–54 (Fig. 1) | 12 EMG channels, 10 used | as above | OK | OK |

### Results: kinematics and Table 1
| location | quoted value | source | verified value | verdict |
|---|---|---|---|---|
| results.tex:8–9, table1:158 | RMS 5.2 ± 0.8 mm healthy (18, 52) | ik_report, subject means | 5.217 ± 0.805; 18 / 52 | OK |
| results.tex:9, table1:158 | 4.4 ± 1.2 mm stroke (7, 18) | ik_report | 4.440 ± 1.196; 7 / 18 | OK |
| table1:159 | range 3.7–7.2; 3.3–6.8 | ik_report | 3.69–7.23; 3.27–6.77 | OK |
| results.tex:9, table1:160 | elbow at limit 0.0 | ik_report `elbow_at_limit_pct` | max 0.0 | OK |
| results.tex:10–11, table1:162 | agreement 6 patients (17); one patient's only trial lacks ELB_M | validation.csv vs ik_report | S12 (1 trial) missing; 6 / 17 | OK |
| results.tex:12, table1:165 | shoulder elevation r 0.98 (0.91), RMS 1.9; stroke 0.95, RMS 2.5 | validation.csv, mean of subject means | 0.984 (0.911), 1.85; 0.945 (0.835), 2.53 | OK |
| table1:166 | elbow r 1.00 (1.00), 1.1; 1.00 (1.00), 0.9 | validation.csv | 1.000 (0.999), 1.09; 0.999 (0.996), 0.86 | OK |
| results.tex:13, table1:167 | pro/sup healthy r 0.82 (0.60), RMS 7.3; stroke 0.96 (0.90), 4.3 | validation.csv | 0.823 (0.602), 7.34; 0.958 (0.897), 4.30 | OK |
| table1:168 | trunk forward 1.00 (0.99), 0.1; 1.00 (1.00), 0.1 | validation.csv | 0.999 (0.987), 0.06; 0.999 (0.996), 0.15 | OK |
| table1:169 | trunk lateral 1.00 (0.98), 0.1; 0.98 (0.93), 0.3 | validation.csv | 0.995 (0.977), 0.08; 0.981 (0.932), 0.32 | OK |
| table1:170 | trunk axial 1.00 (0.99), 0.0; 1.00 (1.00), 0.1 | validation.csv | 1.000 (0.994), 0.04; 1.000 (0.998), 0.11 | OK |
| results.tex:12–13 | RMS differences at most 2.5° (elbow, trunk, shoulder) | as above | max 2.53 | OK |
| results.tex:16–17 | sip shoulder 18.8° lower; 71.4 vs 52.5; −18.8 [−29.5, −8.2], p = 0.009 | paper_stats; recomputed | 71.373 / 52.541; −18.832 [−29.461, −8.195]; p 0.0094 | OK |
| results.tex:17–18, 26 | permutation p = 0.003; BCa [−28.9, −7.7] | paper_stats | 0.003; [−28.948, −7.706] | OK |
| results.tex:18–19 | wrist 77 mm lower, −77.3 [−116.4, −37.3], p = 0.002 | paper_stats; recomputed | −77.341 [−116.439, −37.315]; p 0.0023 | OK |
| results.tex:19 | 36 mm further forward, p = 0.029 | paper_stats | 35.623; 0.0292 | OK |
| results.tex:20 | elbow −1.8°, p = 0.70 | paper_stats | −1.834; 0.7007 | OK |
| results.tex:21 | trunk −0.8° and +0.1° | paper_stats | −0.784; +0.134 | OK |
| results.tex:21–22 | Pick elbow 16° more flexed, p = 0.012 | paper_stats | 15.847; 0.012 | OK |
| results.tex:22 | wrist 43 mm closer, p = 0.029 | paper_stats pick/wrist_forward | −43.291; 0.029 | OK |
| results.tex:22–23 | trunk 1.3° more forward, p = 0.012; chest 8.5 mm, p = 0.021 | paper_stats | 1.252, 0.012; 8.546, 0.021 | OK |
| results.tex:24 | 24 kinematic comparisons | 12 measures × 2 phases | 24 | OK |
| results.tex:27–28 | Holm: wrist height 0.028, shoulder 0.104, Pick none | paper_stats; recomputed | 0.028; 0.104; Pick min 0.139 | OK |
| results.tex:29–30 | permutation agrees with MWU at 0.05 for every measure; BCa moves no interval across zero | paper_stats (checked all 24 measures, measured and model) | no disagreement (right arms) | OK |

### Results: healthy model (Fig. 3)
| location | quoted value | source | verified value | verdict |
|---|---|---|---|---|
| results.tex:35 | shoulder bias −1.6° Pick, +1.6° Drink | full_model.csv, healthy subject means (recomputed) | −1.63; +1.59 | OK |
| results.tex:36 | Drink elbow bias +3.2°, RMS 7.0° | same | 3.18; 6.95 | OK |
| results.tex:38 | shoulder RMS 12.0° vs bias 1.6° | same | 12.00; 1.59 | OK |
| results.tex:40 | hand 24 mm too low; bias −24.3, RMS 46.7 | same | −24.30; 46.70 | OK |
| results.tex:43–44 | Pick elbow 28° too extended; plane 28° too far forward | same | −27.61; +28.23 | OK |
| results.tex:44 | shoulder 45–72 mm further back | decision §15 (Pick elbow row) | 45–72 mm | OK |
| results.tex:47 | forearm bias −44 to −48° | same | −44.24; −48.04 | OK |

### Results: stroke model vs patients (Fig. 4, Table 2)
| location | quoted value | source | verified value | verdict |
|---|---|---|---|---|
| results.tex:52–53 | no deficit: shoulder +0.4 [−1.5, 2.2], wrist −0.9 mm | paper_stats | 0.437 [−1.490, 2.213]; −0.853 | OK |
| results.tex:56–58 | stroke: shoulder 7.4° [−9.2, −5.7], hand 47 mm [−55.7, −36.4]; measured −18.8°, −77 mm | paper_stats | −7.428 [−9.201, −5.668]; −46.632 [−55.670, −36.430] | OK |
| results.tex:59 | gap 11.4 [0.8, 21.8] | paper_stats | 11.404 [0.823, 21.810] | OK |
| results.tex:60 | hand gap 30.7 [−8.6, 67.2] | paper_stats | 30.709 [−8.600, 67.204] | OK |
| results.tex:60–61 | elbow 4.8° more, gap 6.6 [1.4, 12.4] | paper_stats | 4.768; 6.603 [1.449, 12.412] | OK |
| results.tex:61 | hand 12 mm back vs 36 mm forward | paper_stats | −12.302; 35.623 | OK |
| results.tex:62 | lean 12.3° [−16.0, −8.0] | paper_stats | −12.340 [−15.952, −7.975] | OK |
| results.tex:63 | neck 16.9° [13.9, 19.6] | paper_stats | 16.880 [13.856, 19.644] | OK |
| results.tex:63 | patients lean +0.1° | paper_stats | 0.134 | OK |
| results.tex:65 | axial measured −2.0° | paper_stats | −1.973 | OK |
| results.tex:65 | medial 20.5 mm [10.7, 27.9]; measured −9.4 | paper_stats | 20.525 [10.669, 27.924]; −9.392 | OK |
| results.tex:65–67 | three Drink measures differ (MWU < 0.05) | paper_stats | shoulder, wrist height, wrist forward | OK |
| results.tex:69 | gains 0.702 and 1.000 vs 0.891; 36 solves converged | synergy_gain_uncertainty.csv `n_ok` 18 + 18; synergy_gain_runs.csv 36 rows | as stated | OK |
| results.tex:70–72 | shoulder −5.5 to −7.4 (largest at core); wrist −27.8 to −51.1; lean −5.3 to −14.9 | synergy_gain_uncertainty.csv | −5.48/−7.43/−6.04; −27.84/−46.63/−51.13; −5.33/−12.34/−14.93 | OK |
| table2_differences.tex, all rows | every cell | paper_stats.csv (script diff) | all match | OK |
| supplement S2 (tab:s2), all rows | every cell | paper_stats.csv (script diff) | all match | OK |
| supplement S3 (tab:s3), all rows | every cell (percentile, BCa, MWU, permutation, Holm) | paper_stats.csv (script diff) | all match | OK |
| Fig. 4 caption | 7 patients, 18 healthy | paper_stats n_stroke / n_healthy | 7 / 18 | OK |

### Results: left-arm replication
| location | quoted value | source | verified value | verdict |
|---|---|---|---|---|
| results.tex:86 | 30 left-arm trials | `output/ik4_left/ik_report.csv` | 30 (6 healthy, 24 stroke) | OK |
| results.tex:90 | IK RMS 3.8 mm healthy, 3.9 mm stroke, all passed | ik4_left/ik_report; decision §17 | 3.755; 3.867 (cohort subjects; decision gives 3.9 for the 6); 30/30 ok | OK |
| results.tex:90–91 | six patients after two perinatal exclusions | decision §17; docx (S6, S18) | 8 − 2 = 6 | OK |
| results.tex:92 | shoulder 11.1° lower [−17.9, −4.9], p = 0.022 | left_replication_stats | −11.145 [−17.895, −4.895]; 0.022 | OK |
| results.tex:92–93 | hand 63 mm [−98, −30], p = 0.006 | same | −62.907 [−97.571, −29.764]; 0.006 | OK |
| results.tex:93–94 | model −9.1° [−10.8, −7.2]; −37 mm [−46, −30] | same | −9.069 [−10.845, −7.185]; −36.623 [−46.033, −29.895] | OK |
| results.tex:95 | no-deficit −3.6°; deficits add about −5.5° | same | −3.612; −5.457 | OK |
| results.tex:96 | lean −7.1° [−11.3, −4.2]; measured +0.1° | same | −7.068 [−11.315, −4.249]; 0.113 | OK |
| results.tex:97 | axial +8.6°, measured +1.2° | same | 8.620; 1.207 | OK |
| results.tex:97–98 | hand back and medial vs forward and lateral | same | forward −21.4 vs +26.4; medial +23.0 vs −21.3 | OK |
| results.tex:98–99 | five of six non-dominant | docx (S2 left-dominant; S7–S9, S20, S21 right-dominant) | 5/6 | OK |
| results.tex:99–101 | pooled 13: −15.3° [−23.6, −7.4], p = 0.003; −71 mm; model −8.2°, −42 mm | left_replication_pooled_stats | −15.284 [−23.580, −7.355], 0.003; −70.679; −8.185; −42.013 | OK |

### Results: ablation (Fig. 5)
| location | quoted value | source | verified value | verdict |
|---|---|---|---|---|
| results.tex:104 | cost 2.2 → 5.7 | `output/posture/diagnostics/lean_parts.csv`, `lean_parts_split.csv` (7/7 ok each) | 2.22 → 5.68 | OK |
| results.tex:105 | trunk −5.6 vs −6.0° | same | −5.61 vs −6.04 | OK |
| results.tex:105 | shoulder 83.5 vs 73.4°; hand 103.2 vs 80.2 mm | same | 83.52 / 73.40; 103.22 / 80.24 | OK |
| results.tex:106–107 | synergy alone lean −24.2°, hand 64.8 mm, shoulder 81.0° | same | −24.15; 64.82; 80.99 | OK |
| results.tex:107–108 | combination 65.5°, lean −18.3°, wrist 34.5 mm | same | 65.54; −18.31; 34.46 | OK |
| results.tex:109–110 | lean 0: 72.2°, 40% higher cost (11.5 vs 8.2) | same | 72.19; 11.48 / 8.21 = 1.40 | OK |
| results.tex:110 | weakness alone and synergy alone bimodal | lean_parts_split per trial | weakness: 70–73° vs 112–115°; synergy: 36–94° | OK |
| Fig. 5 caption | first trial of each of 7 patients | lean_parts trials | 7 | OK |

### Results: passive triceps sensitivity, drive cap
| location | quoted value | source | verified value | verdict |
|---|---|---|---|---|
| results.tex:113 | gravity moment 0.1–0.45 N m | passive_task_postures.csv; decision §15 | group means −0.10 / −0.44 | OK |
| results.tex:115–118 | within about 30%; model 4.3–5.3 vs 3.5–4.1; 1.8× at 100°, 2.5× at 126°; elbow ≈ 130° | decision §15 (Kodek row); passive_task_postures elbow 128.8/133.5 | as stated | OK |
| results.tex:121 | lean −12.3° → −2.0 [−2.8, −1.2] | paper_stats_full_model_triceps_half.csv | −2.00 [−2.79, −1.17] | OK |
| results.tex:122–123 | shoulder −6.0°, hand −27 mm | same | −5.99; −27.47 | OK |
| results.tex:121–122 | axial and medial errors within a few degrees and mm | same | axial −1.0 vs −2.0; medial −1.8 vs −9.4 | OK |
| results.tex:123–124 | neck flexion of both models +12–14° | same (healthy 19.7 → 34.1, stroke 36.5 → 48.7) | +14.4; +12.1 | OK |
| results.tex:124 | healthy hand 81 → 59 mm | same | 81.1 → 58.7 | OK |
| results.tex:125 | healthy cost 2.3 → 1.1 | full_model / triceps_half | 2.29 → 1.09 | OK |
| results.tex:129–130 | drive cap: 176 solves unchanged, max 0.005 mm, 0.003° | full_model.csv vs full_model_drivecap.csv (recomputed) | 176/176; 0.0052 mm; 0.0032° | OK |

### Results: EMG (Fig. 6)
| location | quoted value | source | verified value | verdict |
|---|---|---|---|---|
| results.tex:134–135 | EMG factors 1.2 (biceps, deltoid) to 3.6 (triceps) | `output/emg_audit/emg_pattern_model_vs_emg.csv` | 1.156, 1.187; 3.616 | OK |
| results.tex:135–136 | significant: triceps, FDS, FCU, FCR | same `emg_p` | 0.0001, 0.0074, 0.0056, 0.0074 (ECU 0.079) | OK |
| results.tex:136–137 | same sign in 7 of 8 defined; deltoid 0.61 | same | 8 defined; deltoid 0.615 | OK |
| results.tex:137–139 | larger in all seven; 6.7–7.6 (biceps, triceps, BR); 9.4–10.4 (finger); 22 PT; 214 FCU | same | 6.71, 7.62, 6.65; 9.40, 10.42; 21.60; 213.51 | OK |
| results.tex:139 | ρ = 0.43, p = 0.29 | recomputed Spearman over 8 channels | 0.4286; 0.2894 | OK |
| Fig. 6 caption | 14/7 EMG, 18/7 model; arrows for healthy 0 | same `emg_n`, `model_n`; ECU, FCR model_healthy 0 | as stated | OK |

### Results: arm support (Fig. 7)
| location | quoted value | source | verified value | verdict |
|---|---|---|---|---|
| results.tex:145–146 | elbow 110: holds 12.5% only; biceps ×1.55 (patients 1.29) | ellis2017_fixed_posture.csv (recomputed ratios) | 1.551; Ellis 0.09/0.07 = 1.286 | OK |
| results.tex:146–148 | no equilibrium from 25%; patients to 50%, ×2.71 | same | residual 1.15–7.82 N m; 0.19/0.07 = 2.714 | OK |
| results.tex:148–150 | elbow 70: holds to 25%; ×1.85 and ×3.46; patients 1.29, 2.14 | same | 1.846, 3.460; 1.286, 2.143 | OK |
| results.tex:154–155 | 50% support: deltoid, biceps, triceps 27, 30, 14%; full 0, 10, 7% | prange2009_pick_support.csv (stroke, shoulder_elv, 7/7 ok per level; recomputed) | 27.2, 30.1, 14.0; 0.0, 9.9, 7.3 | OK |
| results.tex:156 | reductions 70–86%; Prange 25–50% | as above; literature | 70–86 | OK |
| results.tex:158 | brachioradialis 122 and 144% | same | 122.5; 143.7 | OK |
| results.tex:158–159 | drive cap did not change these results | notes/review_paper_v2.md:252 ("values unchanged, max difference < 0.001°") | as stated | OK |
| Fig. 7 caption | 7 patients | prange CSV | 7 | OK |

### Results: bench (Fig. 8)
| location | quoted value | source | verified value | verdict |
|---|---|---|---|---|
| results.tex:163 | 75 Drink solves converged, no alternative optima or drive warnings | three scorecards, Drink | 25 × 3, all ok & base_ok, multiple_optima 0, n_drive_gt1 0 | OK |
| results.tex:164–165 | cost −23.5 ± 2.2% healthy, −39.1 ± 1.8% stroke; 100%: 45.1, 65.1 | scorecards (recomputed) | −23.49 ± 2.24; −39.05 ± 1.77; −45.08; −65.06 | OK |
| results.tex:166 | shoulder stroke +11.1°, +22.0° | same | 11.11; 22.04 | OK |
| results.tex:167 | lean stroke +9.8, +13.0; healthy +0.3, +0.8 | same | 9.76, 12.96; 0.32, 0.79 | OK |
| results.tex:167–168 | neck −9.8, −21.4 | same | −9.84; −21.37 | OK |
| results.tex:168 | hand +40, +72 mm | same | 40.17; 72.45 | OK |
| results.tex:171 | elbow torque cost healthy +22.8 ± 1.5%, stroke +5.8 ± 6.2% | same | 22.80 ± 1.50; 5.82 ± 6.18 | OK |
| results.tex:172 | shoulder unchanged | same | −0.44; +0.12 | OK |
| results.tex:172–173 | stroke lean +5.3 ± 3.2°, neck −5.7 ± 0.5°, hand +15.1 ± 6.5 mm | same | 5.28 ± 3.22; −5.67 ± 0.55; 15.09 ± 6.50 | OK |
| Fig. 8 caption | 18 healthy, 7 patients | scorecards | 18 / 7 | OK |

### Results: dynamic environment
| location | quoted value | source | verified value | verdict |
|---|---|---|---|---|
| results.tex:178–180 | replan ratio 0.999 (50%), 0.996 (100%), 1.08 (elbow), five stroke models | b3_consistency.csv, median over the 5 (recomputed) | 0.9991; 0.99555; 1.0777 | OK |
| results.tex:182 | fixed: healthy 0.59, 0.50; stroke 0.51, 0.43 | b3_summary (healthy); b3_consistency 5 stroke | 0.5895, 0.5016; 0.5074, 0.4333 | OK |
| results.tex:183–185 | S1, S3 fail from about 0.15 s; drive > 1; S3 58.5 mm from rim | decision §16 (slack from t ≈ 0.15 s; drive 1.26/1.16; lips–rim 58.5 mm) | as stated | OK |
| results.tex:186–187 | 22 of 25 feasible at 1.0 s; two patients measured 2.3 s | c2_group_summary (5 + 17); c2_feasible_duration S11 2.257, S12 2.285 | 22; 2.3 | OK (the third non-1.0 s model, healthy 23 at 2.0 s, is not mentioned) |
| results.tex:187 | S3 3.25 s (measured 1.56 s) | c2_feasible_duration | 3.25; 1.555 | OK |
| results.tex:189–190 | S1 about 2.25 s outside the stretch; measured 4.0 s | c2_feasible_duration (2.25; mean 4.022); decision §16 | as stated | OK |
| results.tex:192–193 | shoulder path r 0.98 / 0.85; RMS 8.4 / 17.0° | b4_summary `line` | as stated | OK |
| results.tex:193 | elbow RMS 34–36° | b4_summary | 33.5 (healthy), 36.2 (stroke) | OK |
| results.tex:195–196 | movement times 1.58 ± 0.45 s, 1.92 ± 1.07 s, p = 0.98 | b4_summary | 1.5757 ± 0.4501; 1.9173 ± 1.0692; 0.9764 | OK |

### Discussion and conclusion
| location | quoted value | source | verified value | verdict |
|---|---|---|---|---|
| discussion.tex:10 | less than half of the measured 19° | paper_stats | 7.43 of 18.83 | OK |
| discussion.tex:19 | anterior-axis synergy raised the shoulder 26.6° (also S1 table:23) | decision §14 | "−18.8 vs +26.6°" | OK |
| discussion.tex:20–21 | 83.5 and 81.0 vs 73.4°; combination 65.5° | lean_parts* | as Results | OK |
| discussion.tex:26 | ablation on 7 patients | lean_parts | 7 | OK |
| discussion.tex:34–35 | lean −24° synergy alone, −6° weakness alone, same as healthy; patients 0.1° | lean_parts*; paper_stats | −24.15; −5.61 vs −6.04; 0.134 | OK |
| discussion.tex:39 | passive triceps about 5 N m vs gravity below 0.5 N m | passive_task_postures (total passive 4.6–5.2) | as stated (see the attribution note above for results.tex:112) | OK |
| discussion.tex:40 | within about 30% | decision §15 | as stated | OK |
| discussion.tex:43 | lean −12.3 to −2.0°; cost halves | triceps-half stats | as Results | OK |
| discussion.tex:46 | healthy trunk about 6° sideways | paper_stats `healthy_model` trunk_lateral −5.97 | 6 | OK |
| discussion.tex:50–52 | healthy hand 24 mm low; neck about 20°, lips 35 mm; other terms about 1 mm; no body-size effect | decision §15 (19.7°, 35 mm, +1 mm) | as stated | OK |
| discussion.tex:53 | healthy people tilt the head back about 30° | decision §13 (Nakatake) | ≈ 30° | OK |
| discussion.tex:55 | head upright raises the shoulder 4° further | decision §15 | "+4° further" | OK |
| discussion.tex:58 | stroke model bows the head 17° more | paper_stats neck 16.88 | 17 | OK |
| discussion.tex:62 | 25–50% Prange | literature | as stated | OK |
| discussion.tex:63–65 | forearm ratios up to 214 (FCU); two of them none | emg table | 213.5; ECU, FCR 0 | OK |
| discussion.tex:70 | no equilibrium from 25% (37.5% at elbow 70°) | ellis CSV | as stated | OK |
| discussion.tex:72–73 | stroke ext/flex 0.29; Ellis 2007 0.63 | decision §15 (0.285; Ellis 2007 paretic 0.63) | as stated | OK |
| discussion.tex:73–74 | healthy 0.41 (flexion 83, extension 34 N m) | decision §15 (82.8 / 33.6); MODEL_CARD | as stated | OK |
| discussion.tex:77–78 | MoBL-ARMS own ratio 0.42 | decision §15 (moment-arm row) | 0.42 | OK |
| discussion.tex:80–81 | passive about 1.8 times above the horizontal | decision §15 | ≈ 1.8× | OK |
| discussion.tex:83–84 | 10 N m vs 2.7 N m MoBL-ARMS; about 4 N m measured | decision §15 (10.3; 2.7; 3.8–4.3) | as stated | OK |
| discussion.tex:85–86 | halving TRIlong passive: 17 → 29%; no synergy 32%; patients 50% | `output/diagnostics/elbow_strength_feasible_load.csv` (elbow 110: core 0.172, TRIlong ×0.5 0.291, no synergy 0.318) | as stated | OK |
| discussion.tex:91 | shoulder 4–7 cm too far back | decision §15 (45–72 mm) | as stated | OK |
| discussion.tex:101 | cost about 40% (50%) and 65% | scorecards | 39.1; 65.1 | OK |
| discussion.tex:117–119 | 7 patients 16–20/20; Dewald 17–56/66 | docx; decision §14 | as stated | OK |
| discussion.tex:129–130 | two of the seven stroke models cannot follow; six further patients | c2; left_replication | as stated | OK |
| conclusion.tex:140 | less than half of the shoulder drop | paper_stats | 0.39 | OK |

### numbers.md
All values in numbers.md (Fig. 2, Table 1, Fig. 3, Fig. 4/Table 2, Fig. 5, Fig. 6, Fig. 7a/b, Fig. 8) were
compared with the source files above and agree to the printed precision (e.g. Fig. 3 RMS/bias recomputed from
`full_model.csv` to 2 decimals; Fig. 8 mean ± SD recomputed from the scorecards; Fig. 7a ratios recomputed).
numbers.md does not cover the replication, triceps-half, synergy-gain, drive-cap, dynamic-environment,
demographic and decision.md-sourced numbers; those were checked against their own files (tables above).

## 3. Summary

- Quantitative claims checked: about 250 text/caption values plus every cell of Tables 1, 2, S2 and S3.
- MISMATCH: 10 (2 substantive numeric: stroke cost 5.2 → 2.5 should be 8.2 → 3.9; stroke co-contraction
  "already exceeds 0.70" is false for the current model; 1 false comparison: synergy-gain range vs shoulder CI;
  1 attribution: 4.6–5.2 N m is total passive elbow, not the long head; 1 qualitative count: Pick wrist limits;
  1 citation: 0.71–0.90; 3 minor: 70–90 mm, 0.011°, Kodek elbow range; 1 metadata: numbers.md commit hash).
- ROUNDING: 4 (axial 7.5 vs 7.4; age 36.7 vs 36.6; Table 1 r 0.835; Fig. 2 representative tie).
- UNSOURCED: 2 ("three to six times"; per-row dates of Supplement Table S1).
- Cross-section consistency: every quantity quoted in more than one place (abstract, results, discussion,
  conclusion, tables, captions, numbers.md) agrees, except the stroke model's axial rotation (7.5 in results.tex:64,
  7.4 in Table S2).
