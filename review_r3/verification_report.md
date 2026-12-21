# Verification report: numbers, statistics and consistency (Phases 2–7)

Manuscript: `paper/v2/main.tex`, compiled fresh from commit `9ff6d94`. Branch `review-r3`.
Line numbers marked **PDF l.** come from the line-numbered PDF of the manuscript as received (commit
`9ff6d94`; the abstract is lines 1–33). The edits on this branch shift later lines by up to 10 (20 in the
back matter): §10 maps every finding to the current `paper/v2/main.pdf`. Tex lines are given as
`file.tex:n` and can be off by a few lines for the same reason; the quoted text identifies each place.

Labels: **VERIFIED ERROR** (proof given) · **LIKELY ISSUE** · **REVIEWER RISK** (correct, but a referee
will attack it) · **SUGGESTION**. "Applied" means the text was corrected on this branch (logged in §7);
"proposed" means the change is in `proposed_changes.md` and has not been applied.

Nothing from `notes/`, `numbers.md`, the README or earlier reviews was taken as evidence. Every value below
was recomputed from the tracked `output/` tables, from code rerun on this branch, or from scripts written
for this review (`review_r3/scripts/`), which do not import the project's statistics code.

---

## 1. Summary

| Severity | Count | Items |
|---|---|---|
| VERIFIED ERROR | 10 | E1–E6, E8–E11 (E8 from the citation checks, §8.2; E9 and E10 found in Phase 6; E11 found by the independent verifier, Phase 7) |
| LIKELY ISSUE | 12 | L1–L12 (L11 is the former E7, downgraded in Phase 7; L12 found in Phase 7) |
| REVIEWER RISK | 8 | R1–R8 (R8 partly superseded by E10) |
| SUGGESTION | 7 | S1–S7 (S7 found in Phase 7) |

**Independent re-verification (Phase 7, §9):**
- A separate agent, with only the compiled PDF and `output/`, recomputed 17 items: the ten main findings
  and every number changed on this branch.
- It confirmed 15. It confirmed one in part (B5 viii), and that part is this review's point: the PDF does
  not name healthy model 23.
- It could not check one, A8: the per-channel EMG p values are not in `output/`. It did confirm the Holm
  result from the p values the table gives.
- Downgraded: E7, now L11. No output supports the paper's 1.7°, but this review's 1.5° rests on its own
  definition.
- Corrected in this report: E5's per-subject range (5–78 mm, not 17–100), and the PDF locations of E9,
  E10 and L10.
- Added: E11, L12 and S7.
- E8 and E10 lay outside the verifier's materials and rest on this review's own check (§9).

**What reproduces exactly:**
- `paper_stats.py`, rerun on this branch, reproduces `output/paper/paper_stats.csv` with zero difference
  (25 rows × 28 columns).
- An independent reimplementation (`review_r3/scripts/independent_stats.py`) gives the same:
  - subject means and differences;
  - Mann–Whitney p;
  - exact permutation p (all C(25,7) = 480 700 splits, |d| ≥ |d₀|);
  - Holm-adjusted p.
- Bootstrap intervals rerun with a different seed agree to within Monte-Carlo error (2.5–7.7% of the CI
  width).
- Table 2 and Supplementary Tables S2–S3 match the CSV in all 63 typed rows
  (`review_r3/scripts/make_stats_tables.py`: 13 + 25 + 25 rows, 0 mismatches, no lost minus signs).
- Table 1 (IK accuracy) reproduces in full.

**Headline numbers in the abstract and Results:**
- Correct as typed, apart from the items below.
- The errors found are local (a wrong label, a range off by one rounding step, a claim wider than its
  evidence). None changes the direction of a result.
- Four items need disclosure rather than correction, because the paper says less than the outputs
  show: L1 (passive artefacts at the sip), L2 (Ellis support variant), L3 (healthy model 23 in the
  dynamic check) and L12 (the EMG ratios average Pick and Drink).

**Unit tests:** 152 tests, all pass.
- `OMP_NUM_THREADS=1`: 3 skipped (slow), 42 s.
- `MYOHEMI_SLOW=1`: 0 skipped, 173 s.

---

## 2. The four known inconsistencies (brief item c)

| # | Text | Why the numbers differ | Resolution |
|---|---|---|---|
| c1 | 73.4° (results.tex:126, PDF l.495) vs 72.2° (results.tex:130, PDF l.498) | They are different quantities:<br>• 73.4° (73.40) is the no-deficit ("healthy") model on the patients' first trials (`output/posture/diagnostics/lean_parts.csv`, model `healthy`).<br>• 72.2° (72.19) is the full stroke model with trunk lean held at 0.<br>The text calls 72.2° "the healthy model's elevation", which is wrong (→ **E1**).<br>For reference, the healthy model on the healthy subjects (all trials) gives 73.0°. | Applied: "returned the shoulder to 72.2° (healthy model on the same trials 73.4°)". |
| c2 | cost 2.2 (results.tex:125, PDF l.494) vs 2.3 (results.tex:146, PDF l.515) | Both are correct but describe different populations:<br>• 2.2 (2.22): the no-deficit model on the 7 patients' first trials.<br>• 2.3 (2.29): the healthy model on the 18 healthy subjects (`paper_stats_full_model_triceps_half.csv` context; healthy model on healthy subjects 2.29 → 1.09).<br>The text names neither population. | Applied: both sentences now name the population. |
| c3 | passive elbow 4.6–5.2 N m (results.tex:133–134, PDF l.502) vs 4.3–5.3 N m (results.tex:137, PDF l.506) | Two different postures:<br>• 4.6–5.2 N m: total passive elbow moment at each model's own predicted sip posture (`output/diagnostics/passive_task_postures.csv`, Drink, pred). Healthy model on healthy subjects 5.20 (subject means); stroke model 4.58 (trial mean; 4.55 as a subject mean, so "4.5" on the paper's usual subject-mean basis).<br>• 4.3–5.3 N m: the reference model in Kodek's sagittal protocol at 74° shoulder flexion, elbow 90/100/110° = 4.31/4.95/5.29 N m (`passive_kodek.csv`).<br>The sentence pairs 4.3–5.3 with "elbow 90–105°", but 5.3 belongs to 110°; over 90–105° the model gives 4.3–5.1 (→ **E3**). | Applied: "model 4.3–5.3 N m at elbow 90–110°, measured about 3.5–4.1 N m at 90–105°". The 4.6 vs 4.5 subject-mean rounding is logged as S6 and not changed. |
| c4 | shoulder agreement r 0.98 / 0.95 (paper: Table 1, PDF l.721; methods PDF l.390) vs 0.99 (README, CLAUDE.md) | The paper's values are correct: mean of subject-mean r over 18 healthy subjects (0.98) and 6 patients (0.95) (`output/ik4/validation.csv`).<br>"0.99" matches only the healthy median trial r (0.991). The README and CLAUDE.md are stale. | Paper unchanged. README draft fix in `submission_checklist.md` §5. CLAUDE.md flagged, not edited. |

---

## 3. Findings by severity

### VERIFIED ERROR

**E1. "72.2°, the healthy model's elevation"**
- Location: results.tex:130 · PDF l.498 · §3.3 "Which deficit does what".
- The healthy (no-deficit) model on the same trials gives 73.40° (lean_parts.csv). The same paragraph
  quotes 73.4 two lines earlier (PDF l.495). 72.19° is the full model with lean = 0. Its cost of 11.48 vs
  8.21 (+40%) is correct.
- Status: applied (see c1).

**E2. EMG model ratios "6.7–7.6 for biceps, triceps and brachioradialis"**
- Location: results.tex:159 · PDF l.525 · §3.4.
- `output/emg_audit/emg_pattern_model_vs_emg.csv` gives biceps 6.714, triceps 7.624 and brachioradialis
  6.647, so the range is 6.6–7.6.
- Status: applied.

**E3. Kodek comparison pairs the model's 4.3–5.3 N m with "elbow 90–105°"**
- Location: results.tex:137–138 · PDF l.506–507 · §3.3 "Sensitivity to the passive triceps".
- The model values are at elbow 90–110° (4.31 / 4.95 / 5.29 N m at 74° shoulder flexion, sagittal plane;
  `passive_kodek.csv`). Kodek's 3.5–4.1 N m are at 90–105° (`check_passive_kodek.py` docstring).
- The "within about 30%" claim holds either way: 4.31/3.5 = 1.23 and 5.29/4.1 = 1.29.
- Status: applied.

**E4. Abstract: "it could not hold loads above 12.5% of maximum"**
- Location: abstract.tex:22 · PDF l.25.
- This contradicts the Discussion (discussion.tex:104–106, PDF l.≈690). There, a bisection search finds
  the largest holdable load at the protocol's elbow angle to be 17% (`elbow_strength_feasible_load.csv`:
  core, elbow 110°, L_max = 0.172).
- "12.5%" is only the last grid level held (0/12.5/25/37.5/50%).
- Status: applied: "it could hold at most 17% of maximum". The word count drops by 1.

**E5. Pick elbow: "with the trunk held at the measured angles the elbow matches"**
- Location: results.tex:44–46 · PDF l.418–419 · §3.2 (The healthy model).
- Evidence is `output/diagnostics/pick_fixed_trunk_solves.csv`, which holds three trials:
  - S13_12_1 (stroke model): elbow 71.6° vs measured 71.4°;
  - S16_12_1 (stroke model): 64.7° vs 70.6°, 5.9° short;
  - 01_12_1, the only healthy trial: no feasible solution (0/6 starts; elbow 0.6° vs 37.7°).
- The sentence explains the *healthy* model's 28° Pick error. The one healthy test failed, and one of the
  two patient tests is 6° off.
- "45–72 mm" is a range of configuration means of the posterior shoulder offset at Pick
  (`sh_pred_y − sh_meas_y`, subject means), not a per-subject range:
  - healthy model on healthy subjects: 45.5 mm;
  - stroke model on patients: 64.9 mm;
  - healthy model on patients: 71.5 mm.
- Per subject the offset runs from 5 to 78 mm for the healthy model on the healthy subjects, and from −3
  to 111 mm over all three configurations (`pick_elbow_geometry.csv`).
- *Corrected in Phase 7:* the first version of this entry gave 17–100 mm. No per-subject measure in the
  file reproduces that range.
- The test also mixes references. The paper itself says, two sentences earlier, that the measured trunk
  angles are changes from rest and the model's are absolute. Holding the model's trunk "at the measured
  angles" therefore assumes that each subject sat upright at rest.
- Independently confirmed (Phase 7, B1).
- Status: proposed (P-5): the claim needs narrowing, which is substantive.

**E6. Head held upright: "reverses the hand bias (from −16 to +12 mm)"**
- Location: discussion.tex:70 · PDF l.655 · §4 "The head bows instead of tilting back".
- The values are correct, but for a different subset than the "24 mm too low" two sentences earlier
  (PDF l.649–650):
  - −24.3 mm is all 52 healthy trials as subject means;
  - −15.9 → +12.2 mm is each subject's first trial (18 solves; `sip_hand_height_neck0.csv`, recomputed).
- "Raises the shoulder 4°" checks out: shoulder bias +3.5 → +7.4° on the same 18 trials.
- Read together, the paragraph appears to give two different biases for the same quantity.
- Status: applied: "(each subject's first trial: from −16 to +12 mm)".

**E7.** Downgraded to **L11** in Phase 7 (see there).

**E8. Chavarrías et al. 2025 cited as an arm study**
- Location: intro.tex (gait/arm paragraph) and discussion.tex "Relation to prior work".
- The source (arXiv 2503.11433) trains a controller for a **knee** exoskeleton under spasticity; the
  paper cited it for the arm. Details in §8.2.
- Not re-checked by the independent verifier: the evidence is the cited paper's arXiv abstract, which lay
  outside its materials (§9).
- Status: applied (moved to the gait sentence; the Discussion now names elbow and knee).

**E9. Synergy-gain interval: lateral lean "−14.7°" should be −14.6°**
- Location: results.tex:84 · PDF l.453–454 · §3.3 "Dependence on the synergy gain".
- Independently confirmed (Phase 7, A1).
- `synergy_gain_uncertainty.csv`, gain 0.98514: `diff_trunk_lateral` = −14.64729. Recomputed
  independently from `synergy_gain_runs.csv` (stroke subject means) and `full_model.csv` (healthy
  subject means): −14.64729, and −9.86836 at 0.807, so the method matches the summary.
- A rounding error with no effect on any conclusion.
- Status: applied (−14.6). The proposed Table 3 (P-4) uses −14.6.

**E10. "Excluded before any analysis" (S5, S14) is contradicted by the repository history**
- Location: methods.tex:16–17 · PDF l.156–157 · §2.1 Data.
- Commit `503b2f0` (2026-11-19 00:23) computed a stroke − healthy EMG co-contraction comparison
  including S5 and S14: gain 0.25 vs 0.64, p = 0.015; CCI 0.40 vs 0.67, p = 0.021, with 9 patients.
- The exclusion commit `cdad1b4` came at 08:33 the same day. The IK had also been run on all 76 trials.
- The first model-vs-patient comparisons came later: commits `6173a50` (healthy posture run) and
  `835caa9` ("first stroke test"), 2026-11-20.
- The exclusion rule (childhood or perinatal stroke) is principled and unlikely to be outcome-driven.
  The statement is still false as written.
- Not re-checked by the independent verifier: the evidence is the git history, which lay outside its
  materials (§9). Re-checked here in Phase 7: `git show -s --format='%h %ci %s' 503b2f0 cdad1b4 6173a50
  835caa9` gives the timestamps above.
- Status: applied: "excluded before any model was compared with the patients". Table S1 row proposed
  (P-15).

**E11. Excess-matched synergy: axial rotation "−2.0°" should be −1.9°**
- Location: results.tex:85 · PDF l.457 · §3.3 "Dependence on the synergy gain".
- `output/paper/synergy_excess_matched.csv`, row `excess_matched`: `diff_trunk_axial` is −1.94861, which
  rounds to −1.9°.
- The measured value in the same parenthesis is −1.97271, which correctly reads −2.0°.
- The sentence's other numbers come from the same row and are rounded correctly: lean −0.21, elbow 1.03,
  shoulder −3.15, hand −9.2.
- Found by the independent verifier (Phase 7, §9) and recomputed here.
- A rounding error with no effect on any conclusion.
- Status: applied (−1.9).

### LIKELY ISSUE

**L1. Passive artefacts at the sip are disclosed only for the elbow and only for Ellis's posture**
- Location: results.tex:133–147 (PDF l.501–517); discussion.tex:52–58 (PDF l.637–643, explanation
  (iii)); discussion.tex:98–104.
- At the predicted sip posture (`passive_task_postures.csv`, subject means):
  - TRIlong's passive shoulder-*rotation* moment is 8.0 N m (healthy model) and 9.2 N m (stroke model);
  - the total passive rotation moment is 9.2 and 10.5 N m.
- The paper's own Discussion (PDF l.≈684–687) calls TRIlong's rotation routing a MyoArm artefact
  (moment arm 21–35 vs 5–8 mm in MoBL-ARMS, ≈4× too large).
- Explanation (iii) dismisses the passive triceps using its elbow component only ("within about 30%").
- The triceps-half sensitivity removes most of the lean (−12.3 → −2.0°).
- A referee will ask whether the trunk lean and axial rotation are the model escaping a spurious
  ~9 N m internal-rotation load.
- Status: proposed (P-9): disclose the rotation component at the sip in Results and in (iii).

**L2. Ellis 2017: the support variant reported is not the one the code calls the protocol's, and the
alternatives are not disclosed**
- Location: methods.tex:216–222; results.tex:164–171; Fig. 6a.
- `analysis/bench_validation_ellis2017.py` runs several support variants and its docstring says "every
  alternative is run and reported".
  - The paper reports `elv_only`.
  - `full_arm`, which the docstring describes as the protocol's ("weight carried by the robot"), is
    infeasible at every load including 0% at elbow 110° (residual 1.65 N m), and above 0% at 70°.
  - A wrist-locked variant also exists.
- None of this is in the paper or in decision.md.
- Also unreported, and in the model's favour: without the synergy, biceps drive falls to 0 under load.
  That is a useful negative control for the synergy's role.
- Status: proposed (P-10).

**L3. Dynamic check: the healthy representative model (subject 23) breaks the paper's own feasibility
criterion but is counted**
- Location: results.tex:206–223 · PDF l.565–587 · §3.7.
- `output/envs/b3_consistency.csv`, fixed-plan runs for subject 23: `B_slack_max_Nm` 1.035, 1.051 and
  1.054 N m, all > 1 N m (the criterion at methods PDF l.380), yet `ok = True`.
- These runs are included in the "healthy 0.59 and 0.50" medians.
- Subject 23 is the healthy model shown in Fig. 4. It is also the unnamed third of the "22 of 25 models"
  feasible at 1.0 s (T_min = 2 s, non-monotone in T).
- S1 and S3 (slack 60–212 N m, also `ok = True` in the file) are excluded explicitly in the text.
  Subject 23 is not.
- Independently confirmed (Phase 7, B5):
  - subject 23's fixed-plan slacks are 1.035–1.054 N m with `ok = True`;
  - its zero-torque baseline slack is also 1.035 N m;
  - it is the third model that is not feasible at 1.0 s.
- `B_success` in that file is the environment's task-success flag (lips–rim distance under 10 mm and tilt
  under 10°; `envs/drink_env.py:225`), not the 1 N m criterion. That is why S1 and S3 carry
  `B_success = True` with 60–212 N m of slack. The scorecards warn separately about any slack above
  1e-3 N m (`bench/dynamic.py`).
- Status: proposed (P-11, merged into P-3): name subject 23, and either exclude its fixed-plan runs or
  report them as marginally infeasible. The medians barely move with 17 instead of 18 subjects, but a referee who opens
  the CSV will find the inconsistency.

**L4. Head-upright and rim-height RMS: "RMS wrist error 34.7–38.7 mm" is a per-coordinate RMS**
- Location: methods.tex:128 · PDF l.244–245.
- `controller/calibrate.rim_errors` computes `Σ_k (pred−meas)²/3` over the three coordinates. The 3-D
  RMS distance is √3 larger, 60.0–67.0 mm.
- The metric is undefined in the text and reads as a 3-D error.
- Status: applied: "per-coordinate RMS wrist error".

**L5. EMG "significantly in triceps, flexor digitorum superficialis and the two carpal flexors"**
- Location: results.tex:155–157 · PDF l.521–523 · §3.4.
- These are uncorrected Mann–Whitney p-values over 10 channels. The exact values (14 vs 7, no ties) are
  triceps 0.00012 (U = 3), FCU 0.00564 (U = 13), FDS and FCR 0.00745 (U = 14).
- With Holm over the 10 channels, FCU's adjusted p is 9 × 0.00564 = 0.051, so only triceps survives.
- The paper uses Holm everywhere else for kinematics.
- Independent check (Phase 7, A8):
  - The per-subject channel values are not in `output/`, so the p values could not be recomputed there.
  - The verifier confirmed that the table's p values are the exact two-sided Mann–Whitney values for
    14 vs 7 without ties.
  - It also confirmed that Holm over the 10 channels leaves only triceps: adjusted 0.0012; FCU 0.051;
    FDS and FCR 0.060.
  - The finding rests on those two steps, so it stands.
- Status: applied: "(uncorrected; only triceps after Holm correction over the 10 channels)".

**L6. Co-contraction "gain" metric differs between EMG and model**
- Location: methods §2.5 (deficits) and results EMG paragraph.
- The EMG gain is a least-squares slope through the origin (antagonist on agonist), over the whole
  task-12 recording (`analysis/cocontraction_emg.py`). The model side is a slope over the Pick/Drink
  solves.
- The Methods' 30–70% window applies to the activation-pattern comparison, not to this gain. The text
  calls it a "ratio".
- Status: proposed (P-12): one sentence defining it.

**L7. Head "bows" bias decomposition: the unexplained residual is not mentioned**
- Location: discussion.tex:64–66 · PDF l.649–651.
- "Marker, shoulder-centre, girdle and trunk terms together contribute about 1 mm" is correct (+1.4 mm;
  `sip_hand_height_terms.csv`). It omits a residual "rest" term of +9.5 ± 48.5 mm (SD across subjects),
  which is larger than the explained terms.
- The −24.3 mm total is only accounted for as −35.1 + 1.4 + 9.5.
- Status: suggestion only: add "and a residual of +9.5 mm (SD 48.5) that the decomposition does not
  attribute".

**L8. Synergy-gain interval: "ranged from −6.3 to −7.4°"**
- Location: results.tex:83 · PDF l.452–453.
- At the interval ends the shoulder difference is −7.15° (gain 0.807) and −6.26° (0.985). −7.43° is the
  core gain's own value.
- The response is non-monotone in the gain: −3.1 / −7.2 / −7.4 / −6.3° at 0.43 / 0.81 / 0.89 / 0.99
  (`synergy_gain_uncertainty.csv`, `synergy_excess_matched.csv`).
- "Ranged" over the interval is defensible, since the core lies inside it, but the non-monotonicity
  deserves a clause.
- Independently flagged by the verifier (Phase 7, A1).
- Status: proposed (P-8).

**L9. Kodek reference = one subject, figure-read; the angle convention is unverified**
- Location: results.tex:134–139; discussion.tex:53–55.
- The script's docstring says Kodek's values for the shoulder at or above the horizontal come from one
  subject, read off figures (±0.3 N m), and that the angle convention is "marked CHECK" in the
  repository's notes.
- The paper says "the measured subject's", which is honest, but the Discussion's "independent
  measurements put it within about 30% of a healthy subject's at the sip's shoulder elevation, so a large
  error there is unlikely" leans harder on n = 1 than it can bear.
- The sip's elbow (~130°) is outside Kodek's 0–110° range, as the Results say.
- Status: proposed (P-9, merged with L1).

**L10. Prange et al. 2009: two details the available source does not support**
- Location: results.tex:176–178 (PDF l.543–544); discussion.tex:78–79 (PDF l.663).
- The claims are "(patients a median of 3.5 months after stroke)" and "their patients' triceps did not
  change". The Europe PMC abstract says only "Eight patients with mild hemiparesis" and "decreased from
  25% to 50% … in 5 out of 6 muscles". The full text was not available.
- If the time since stroke is about 3.5 months, the cohort is subacute, which matters for a comparison
  with a chronic-stroke model.
- Status: flagged (P-20).

**L11 (formerly E7). Labelling sensitivity "median of 0.0° in every group (at most 1.7° in the left arms)" cannot be
reproduced**
- Location: results.tex:117–118 · PDF l.487–489 · §3.3 (replication paragraph).
- No committed script or output table produces this number. `review_r3/scripts/label_sensitivity.py`
  recomputes it with the obvious definition: the ±5-frame mean of IK shoulder elevation centred on the
  frame of maximal wrist-marker height between Pick and Place, vs the same at the Drink label. The label
  value reproduces `full_model.csv`'s `meas_shoulder_elv` to 5e-5°. Results:

  | group | trials | median Δ | max \|Δ\| | median offset |
  |---|---|---|---|---|
  | right healthy | 52 | 0.00° | 6.59° (12_12_3) | −2 frames |
  | right stroke | 18 | +0.03° | 0.80° | −2.5 frames |
  | left healthy | 6 | +0.13° | 1.46° (02_12_3) | +2 frames |
  | left stroke | 18 | 0.00° | 0.42° | −1 frame |

- The left-arm maximum is 1.5°, not 1.7°. The author's own round-2 note also says 1.5°.
- The sentence omits that the right-arm healthy labels sit up to 141 frames (0.7 s) from the peak in
  12_12_3. Trials there change by up to 6.6°.
- The conclusion survives, and more strongly than stated: the primary difference moves from −18.83° to
  −18.97° (right) and from −11.14° to −11.31° (left).
- *Downgraded from VERIFIED ERROR in Phase 7.* The independent verifier confirmed that no file in
  `output/` reports this sensitivity, or allows it to be recomputed (B2). The 1.5° rests on this review's
  own definition of the shift, and the authors' definition is unknown. The number is therefore
  unsupported, but not proven wrong.
- Status: proposed (P-7): report the effect on the primary difference and commit the script. The number
  is not changed here, because the authors' definition is unknown.

**L12. EMG pattern: the model's drive averages Pick and Drink, which the text did not say, and one
stated result depends on it**
- Location:
  - methods.tex:209–213 (PDF l.324–328), Methods "Muscle activity";
  - results.tex:153–160 (PDF l.521–527), §3.4.
- `analysis/emg_pattern.modelled` averages each subject's `pred_a_*` over all rows of `full_model.csv`,
  that is, over the Pick and Drink solves.
- This reproduces the table exactly: biceps 6.7143, triceps 7.6236, brachioradialis 6.6467, clavicular
  deltoid 0.6146.
- The two instants differ widely, because the healthy model's drive at Pick is near zero:

  | Channel | EMG ratio | Model, Pick + Drink (paper) | Model, Drink only | Model, Pick only |
  |---|---|---|---|---|
  | Biceps | 1.16 | 6.71 | 4.22 | 16.5 |
  | Triceps | 3.62 | 7.62 | 3.38 | 22.2 |
  | Brachioradialis | 1.78 | 6.65 | 5.53 | 9.5 |
  | Flexor digitorum superficialis | 2.43 | 10.42 | 7.06 | 107.6 |
  | Extensor digitorum | 1.76 | 9.40 | 6.19 | 42.3 |
  | Clavicular deltoid | 1.19 | 0.61 | 0.60 | 0.65 |

- With Drink alone, 7 channels have a defined model ratio (pronator teres loses its healthy
  denominator). Six of them have the same sign as the EMG.
- The model's ratio is then larger in 5 of those 6. Triceps is the exception: 3.38 against the EMG's
  3.62.
- The rank correlation is then ρ = 0.36 (p 0.43), against the paper's 0.43 (p 0.29). The paper's
  "same sign in seven of the eight … larger in all seven" holds only with Pick included.
- The Results themselves say that Pick differences "should not be read as model predictions" (PDF
  l.448–449), and Pick contributes most of the averaged ratio.
- Averaging two instants to stand for an EMG window that spans the movement is defensible. It has to be
  stated, and its sensitivity shown.
- Found while resolving the verifier's A3 note: the verifier had used Drink alone and could not reproduce
  the table.
- Status:
  - The Methods now state the averaging. Applied: it describes what the code does and changes no number.
  - The Drink-only sensitivity is proposed (P-24).

### REVIEWER RISK

**R1. Primary-measure gap 11.4 [0.8, 21.8]° rests on a percentile bootstrap that only just excludes 0**
- Location: results.tex:59 · PDF l.430.
- The lower bound is stable across 200 bootstrap seeds (0.51–1.29°), so it is not a seed artefact.
- A Welch interval gives [−1.3, 24.1]°, p = 0.073.
- The stroke model's per-patient predictions span 64–68°, against measured 38–70.5° (bimodal). The
  healthy model's between-subject SD is 3.2° vs 12.5° measured.
- The model reproduces direction with nearly no between-subject variance, so the gap CI is driven by the
  measured spread.
- State the method's dependence. Report the Welch/BCa alternative alongside, as S3 does for the
  differences.

**R2. Direction agreement 5/12 Drink measures**
- 11 of the 12 model differences have CIs excluding 0, against 3 significant measured differences.
- The model is "more significant" than the data on measures where the data show nothing (lean, axial
  rotation, wrist medial).
- Table 2 already shows this. The abstract's "reproduce the direction" applies to the two primary
  measures only.

**R3. Holm p = 0.104 for the primary measure**
- The primary measure is not significant after the paper's own family correction (PDF l.403–404).
- The text is honest about it. A referee will still weigh it against the selection of shoulder
  elevation as primary (first_read.md doubt 1).

**R4. The healthy model's Dewald test scores 0.00 secondary flexion by construction**
- Only muscles with abd > 0 are commanded (`calibrate.secondary_elbow_flexion`), so a model without a
  synergy scores 0 by definition. Dewald's controls show 0.44.
- This makes "total (0.891) vs excess (0.430)" a modelling choice, not a measurement contrast. The
  paper's framing, that the excess calibration is the alternative, is fair. The 0.00 control value,
  where cited, should be described as a protocol artefact.

**R5. Dynamic agreement is close to tautological**
- Location: PDF l.565–569.
- The dynamic hold is static equilibrium plus PD tracking of the same posture. A dynamic/static cost
  ratio of 0.999 checks the implementation, not the physiology.
- "Close" is used for an elbow-torque ratio whose range reaches 3.8 (PDF l.568).
- S3's T_min is fragile to the threshold: slack 1.006 N m at 2.5 s; fails at 3.0 s, passes at 3.25 s.
- The three subjects with the BIClong wrapping jump are S1 (79.8 mm), S3 (89.6 mm) and healthy 23
  (76.4 mm). The paper does not name them.
- The "58.5 mm from the rim" for S3 is verified: `base_lips_rim_mm` 58.51 in every
  `output/bench/*_dynamic/scorecard.csv` (zero-torque, healthy-timed run). The c2 table's 57.3 mm is a
  different run (T = 3.0 s).

**R6. Left-arm replication**
- Every number reproduces: −11.1 [−17.9, −4.9]°, p 0.022 / perm 0.045 / Holm 0.247; model −9.1; hand
  −63 / −37 mm; no-deficit −3.6 [−5.6, −1.3]°.
- What a referee will attack is the design, not the numbers:
  - controls are right-arm only;
  - 3.6° of the 9.1° prediction comes from segment scaling (left upper-arm scale 0.964 vs 1.020);
  - the two left-handed controls sit 11.3° below the right-arm healthy mean;
  - five of six patients are on the non-dominant arm;
  - the plan is time-stamped only in a local git commit.
- All of this is disclosed. Phase 3 discusses the inferential weight.

**R7. Demographics**
- The right-arm cohort is 4 men and 3 women, aged 36.7–67.2, 2.3–8.5 years post-stroke, FMA-UE 16–20
  of 20 (Part C + 3 items), all tested on the dominant side.
- The paper does not state that all seven right-arm patients are on the dominant side. It does state
  "five of six" non-dominant for the left arms.
- Healthy-cohort age and sex are not reported anywhere in the paper.
- JNER reviewers will expect both.

**R8. The cohort exclusion of S5 and S14 was decided on 2026-11-19 (commit `cdad1b4`), one day before the
primary measure was named (2026-11-20)**
- The IK had already been run on all 76 trials.
- The exclusion rule (childhood or perinatal stroke) is principled and stated. The timing is worth one
  sentence in Table S1, because it is a choice made with the data available.

### SUGGESTION

**S1.** "Moment arms within one standard deviation of cadaver data (Murray et al. 2000)"
(discussion.tex:92, PDF l.676): this cannot be checked from the outputs, because
`elbow_moment_arms.csv` has Murray's means but not their SDs, and Murray 2000 is not in `pdfs/`. Cite the
table and figure used, or drop "one standard deviation".

**S2.** Trunk strengths 137 / 313 N m (methods PDF l.192) check out: they are the n-weighted means of
Danneskiold-Samsøe App. VIII men 40–49 (127/290, n 11) and 50–59 (147/339, n 10), which give 136.5 and
313.3. Say "n-weighted mean of the 40–49 and 50–59 groups".

**S3.** Glenohumeral-centre method is not described (methods PDF l.176 names it as a landmark). Say how
it was estimated (functional? regression?).

**S4.** The inner solver: the paper says L-BFGS-B on the dual, gtol 1e-10. That matches the core path.
The Newton refinement and the `EPS_CONTACT` contact term exist only in the grip path, which the core does
not use. No change needed, but "solved exactly" should be "solved to tolerance".

**S5.** The Pick wrist of S4 sits at −43 to −45°, at the flexion limit (−45°) in all three trials (core
model). Worth one clause where Pick wrist posture is discussed, or the Pick wrist results read as
predictions when they are limit-bound.

**S6.** Passive elbow moment at the stroke model's sip: 4.55 N m as a subject mean (the paper's usual
basis), 4.58 as a trial mean. The text's "4.6" uses the trial mean. Leave it or write "about 4.5".

**S7. Two method statements made to match the code (found by the independent verifier, Phase 7)**
- Duration search (methods.tex:265–268 · PDF l.379–380 · Methods "Dynamic environment"):
  - The text said "durations of 1.0–6.0 s in steps of 0.25 s", which reads as a full grid.
  - `analysis/c2_feasible_duration.py` searches that grid by bisection, starting at the off-grid
    1.576 s. It checks monotonicity at further durations, and runs the whole grid only where that check
    fails.
  - `output/envs/c2_episodes.csv`: 22 models ran four durations (1.0, 1.25, 1.576 and 2.0 s), S1 two
    (1.576 and 6.0 s) and S3 nine. Subject 23, the one model whose feasibility is not monotone, ran the
    whole grid.
  - Status: applied (the search is now described).
- Long-head halving (discussion.tex:105 · PDF l.690 · §4):
  - "Halving that passive force raises it from 17 to 29%" halves the long head of triceps only
    (`elbow_strength_feasible_load.csv`, variant `TRIlong passive x0.5`).
  - The Results' sensitivity halves all three heads.
  - Status: applied ("halving the long head's passive force").

---

## 4. Numbers verified as correct (selection; full log in the scripts' output)

| Claim (location) | Recomputed | Source |
|---|---|---|
| Shoulder −18.8 [−29.5, −8.2]°, p 0.009, perm 0.003, BCa [−28.9, −7.7] (PDF l.393–395) | identical | paper_stats.csv; independent_stats.py |
| Wrist −77.3 [−116.4, −37.3] mm (PDF l.395) | identical | same |
| Model shoulder −7.4 [−9.2, −5.7]°, hand −47 [−55.7, −36.4] mm (PDF l.427–429) | identical | same |
| Lean −12.3 [−16.0, −8.0]°; axial +7.4 [4.1, 10.2]° | identical | same |
| Holm: wrist height 0.028, shoulder 0.104, Pick min 0.139 | identical | own Holm |
| IK RMS 5.2 ± 0.8 (3.7–7.2) / 4.4 ± 1.2 (3.3–6.8) mm; r values in Table 1 | identical | ik_report.csv, validation.csv |
| Healthy model bias −1.6/+1.6°, elbow +3.2°, RMS 7.0, 12.0°, wrist −24.3 mm RMS 46.7 | identical | full_model.csv |
| Synergy gain interval: shoulder −7.15/−7.43/−6.26°, hand −39.7/−46.6/−50.7 mm, lean −9.87/−12.34/−14.65° | identical except the upper lean: the paper's −14.7 should be −14.6 (**E9**; an earlier version of this table wrongly marked it identical) | synergy_gain_uncertainty.csv, recomputed from synergy_gain_runs.csv |
| Excess-matched: shoulder −3.1°, hand −9 mm, lean −0.2°, elbow 1.0°; left −6.7°, −5 mm | identical; the axial rotation is −1.9°, not −2.0° (**E11**, found in Phase 7) | synergy_excess_matched*.csv |
| Left replication (every number in §3.3) | identical | left_replication_*stats.csv |
| Left IK RMS 3.8 / 3.9 mm; left-handed controls 52.1 / 68.0° (mean 60.1, −11.3°), wrist −24 mm | identical | ik4_left/, left_replication_healthy_check.csv |
| Ablation 2.2→5.7; 83.5 vs 73.4°; 103.2 vs 80.2 mm; −24.2°; 64.8 mm; 81.0°; 65.5°; −18.3°; 34.5 mm; 11.5 vs 8.2 | identical | lean_parts.csv |
| Triceps-half: lean −2.0 [−2.8, −1.2]°; shoulder −6.0°; hand −27 mm; neck +12–14°; healthy hand 81→59 mm; cost 2.3→1.1, 8.2→3.9 | identical | full_model_triceps_half.csv, paper_stats_full_model_triceps_half.csv |
| Drive cap: max change 0.005 mm, 0.003° over 176 solves | 0.0052 mm, 0.0032° | full_model_drivecap.csv |
| EMG ρ 0.43, p 0.29; EMG ratios 1.2–3.6 | identical | emg_pattern_model_vs_emg.csv |
| Ellis: 1.55 (patients 1.29); 1.85 / 3.46 at 70°; 2.14, 2.71 | identical | ellis2017_fixed_posture.csv |
| Holdable load 17 / 29 / 32% (Discussion) | 17.2 / 29.1 / 31.8% | elbow_strength_feasible_load.csv |
| EE/EF 0.29 stroke, 0.41 healthy (83 / 34 N m) | 0.285, 0.406 | elbow_strength_model.csv |
| Prange: 27 / 30 / 14% and 0 / 10 / 7%; 7/7 ok | identical | prange2009_pick_support.csv |
| Bench: −23.5 ± 2.2 / −39.1 ± 1.8%; −45.1 / −65.1%; elbow +22.8 / +5.8%; gain check −30.9 ± 1.5% | identical | output/bench/*/scorecard.csv |
| Dynamic ratios 0.999 / 0.996 (0.985–1.013); elbow 1.08 (1.03–3.8); fixed 0.59 / 0.50 / 0.51 / 0.43 | identical | b3_consistency.csv |
| Movement times 1.58 ± 0.45 vs 1.92 ± 1.07 s, p 0.98 | 1.576 ± 0.450, 1.917 ± 1.069, p 0.976 | b4 / c2 tables |
| LOSO (0.3, 3) chosen 17/18; rim 35 mm 15/18 | identical | calib/loo.csv, calib/rim_loo.csv |
| kcc: healthy median gain 0.252 (14), stroke EMG 0.70 (7) | identical | cocontraction_task12*.csv |
| Head: 19.7° flexion, lips −35.1 mm, other terms +1.4 mm; neck-0 first trials −15.9 → +12.2 mm, shoulder +3.5 → +7.4° | identical | sip_hand_height_*.csv |
| Trunk strength 137 / 313 N m | 136.5 / 313.3 | models/seated.py |
| Demographics: 4 M / 3 F; 36.65–67.24 y; 2.3–8.5 y post-stroke; FMA 16–20 (of 20) | identical | data/Patients_details_MHH_extended.docx (copy read) |
| Dewald Fig. 4 interval 0.77–0.94 (paper) | read from the figure, page 278: whisker 0.77–0.93 | pdfs/4.pdf |

**numbers.md.** Every value it lists for Figs 2, 4–8 and Tables 1–2 matches the outputs. It covers
neither the text-only numbers (ablation, sensitivities, replication, dynamic) nor Tables S2–S3, so it is
not a full source of truth for the paper.

**Note on the author's notes.** The decision log, row 275, still lists the superseded Dewald interval
0.67–1.04. The paper's 0.77–0.94 is the correct reading. This is flagged only: the decision notes were not
edited.

---

## 5. Tables S2–S3 and the triceps-half sensitivity (brief item e)

- S2 and S3 are hand-typed. They were checked row by row against `paper_stats.csv` with
  `review_r3/scripts/make_stats_tables.py`: 50 rows, 0 mismatches.
- The S3 caption claims were also checked:
  - BCa never changes whether an interval excludes 0 (24 measured rows, 25 model rows);
  - permutation and MWU agree at α = 0.05 for every measure.
- The triceps-half numbers in Results and Discussion (−2.0 [−2.8, −1.2]°, −6.0°, −27 mm, +12–14° neck,
  81 → 59 mm, 2.3 → 1.1 and 8.2 → 3.9) match `paper_stats_full_model_triceps_half.csv` and
  `full_model_triceps_half.csv`.
- **Recommendation:** commit `make_stats_tables.py` to `src/myohemi/viz/` (or `analysis/`) and `\input`
  the generated row files. Its `--write DIR` option writes `table2_rows.tex`, `tableS2_rows.tex` and
  `tableS3_rows.tex`. The typed tables could then never drift from the CSV.

---

## 6. Unit tests (brief item f)

```
OMP_NUM_THREADS=1 python -m unittest discover tests                → Ran 152 tests in 42.4 s, OK (skipped=3)
MYOHEMI_SLOW=1 OMP_NUM_THREADS=1 python -m unittest discover tests → Ran 152 tests in 173.2 s, OK
```

- CLAUDE.md says ~20 s and "~30 s more" for the slow tests. On this machine they took 42 s and +131 s.
  The slow set now includes the 3–4 min assistance test (`test_assist.py:109`). Timing note only.
- The gradient tests check the envelope gradient against finite differences:
  - at one posture without coupling (`test_envelope_gradient`);
  - with co-contraction (`test_envelope_gradient_with_coupling`);
  - with the neck (`test_envelope_gradient_with_passive_neck`);
  - with an active drive cap (`test_drive_cap.test_gradient_with_active_cap`).
- None uses the posture-dependent `PostureSynergy` of the core stroke model. That case is covered by the
  Phase 3 check (`review_r3/scripts/check_inner_math.py`; results in `scientific_review.md` §3).

---

## 7. Change log (text changes applied on this branch from this report)

| # | File:line (before) | Before | After | Proof |
|---|---|---|---|---|
| 1 | results.tex:130 | "returned the shoulder to 72.2$^\circ$, the healthy model's elevation, at a 40\% higher cost" | "returned the shoulder to 72.2$^\circ$ (healthy model on the same trials 73.4$^\circ$), at a 40\% higher cost" | lean_parts.csv: healthy 73.40, lean-0 72.19 |
| 2 | results.tex:125 | "weakness alone raised the cost from 2.2 to 5.7" | "weakness alone raised the cost from 2.2 (healthy model on the same trials) to 5.7" | lean_parts.csv 2.22 / 5.68 |
| 3 | results.tex:146 | "(healthy 2.3 to 1.1, stroke 8.2 to 3.9" | "(healthy model on the healthy subjects 2.3 to 1.1, stroke model 8.2 to 3.9" | triceps-half tables |
| 4 | results.tex:137–138 | "model 4.3--5.3~N\,m vs about 3.5--4.1~N\,m at elbow 90--105$^\circ$" | "model 4.3--5.3~N\,m at elbow 90--110$^\circ$, measured about 3.5--4.1~N\,m at 90--105$^\circ$" | passive_kodek.csv |
| 5 | results.tex:159 | "6.7--7.6" | "6.6--7.6" | emg_pattern_model_vs_emg.csv BRD 6.647 |
| 6 | results.tex:156 | "significantly in triceps, …" | "significantly (uncorrected; only triceps after Holm correction over the 10 channels) in triceps, …" | exact MWU, §3 L5 |
| 7 | abstract.tex:22 | "it could not hold loads above 12.5\% of maximum" | "it could hold at most 17\% of maximum" | elbow_strength_feasible_load.csv L_max 0.172; Discussion PDF l.≈690 |
| 8 | methods.tex:128 | "RMS wrist error 34.7--38.7~mm" | "per-coordinate RMS wrist error 34.7--38.7~mm" | calibrate.rim_errors |
| 9 | discussion.tex:70 | "reverses the hand bias (from $-16$ to $+12$~mm)" | "reverses the hand bias (each subject's first trial: from $-16$ to $+12$~mm)" | sip_hand_height_neck0.csv |

Changes applied after Phase 2 (Phases 4–6):

| # | File:line (before) | Change | Proof / reason |
|---|---|---|---|
| 10 | intro.tex (gait/arm sentences) | Chavarrías et al. moved from the arm sentence to the gait sentence (knee exoskeleton) | E8; arXiv abstract |
| 11 | discussion.tex (Relation to prior work) | "…for robot-assisted assessment of the elbow (Yu) or for training knee exoskeleton controllers (Chavarrías)" | E8 |
| 12 | references_v2.bib, methods.tex | key `liu2025neck` → `liu2026neck` (entry year 2026); rendered text unchanged | Crossref |
| 13 | discussion.tex:88–89 | "(0.63;~\citealp{ellis2007})" → "measured by \citet{ellis2007} … (0.63)" | renders correctly in author–year and numbered styles |
| 14 | methods, results, discussion, supplement, main | 51 "D§" pointers → "Additional file~2, §n" (or "§n" in Table S1); 16 repository paths removed; supplement mentions → "Additional file~1, Table~\ref{…}"; Additional files section; Availability names Additional file 3 | JNER packaging; full list in `submission_checklist.md` §4 |
| 15 | main.tex, supplement | `array` package; Table S1 ragged-right at `\footnotesize`; supplement floats `[!ht]` with `\clearpage`; Table S2 caption "as Table 2 of the main text" | removes all overfull/underfull boxes and float warnings; standalone Additional file 1 |
| 16 | main.tex (abbreviations) | added SD, SLSQP, L-BFGS-B; removed CMC (unused) | BMC: every abbreviation used is listed |
| 17 | methods.tex:259 | "a PD law" → "a proportional–derivative law" (used once) | |
| 18 | methods.tex:18 | "18 trials; same patient file" → "from the same file; 18 trials" | a leftover of the removed file name |
| 19 | methods.tex:41–44 | rest-window sentence merged with the chair-frame sentence | clarity; no content change |
| 20 | methods.tex:65–66 | "seated men aged 40--59" → "the subject-weighted means of the seated men aged 40--49 and 50--59" | S2; Danneskiold App. VIII: 136.5 / 313.3 |
| 21 | methods.tex:102–104 | "convex and separable in $u$ and is solved exactly through its dual" → "convex and its Lagrangian is separable in $u$, so it is solved through its dual" | S4, M5: the constraints couple $u$; solved to tolerance |
| 22 | methods.tex:104–112 | $J_\text{pas}$ defined with the outer problem: "$\sum_d c_d(\tau_d/\tau_{\max,d})^2$ … like the quadratic effort term of the torque actuator acting in the same direction, without a reserve term" (was "like the actuators acting in the same direction", in a later sentence) | `controller/posture.passive_load_cost` (docstring and code); M4(a) |
| 23 | methods.tex:117–118 | "…at the lips, with no sideways tilt" → "…at the lips, and it has no sideways tilt" | grammar |
| 24 | methods.tex:181 | "``Hand'' height below means…" → "Below, ``hand'' height means…" | grammar |
| 25 | methods.tex:203–204 | "(0.41) rather than the patients' total (gain 0.430)" → "(0.41; gain 0.430) rather than the patients' total" | the parenthesis attached the excess gain to "the patients' total" |
| 26 | methods.tex:213–219 | Ellis sentence given a verb ("measured biceps activity … as the abduction load rose from 0 to 50\% … in steps of 12.5\%"); content unchanged | grammar |
| 27 | methods.tex:16–17 | "excluded before any analysis" → "excluded before any model was compared with the patients" | **E10** (git `503b2f0`, `cdad1b4`) |
| 28 | results.tex:17 | "(71.4 vs 52.5$^\circ$" → "(52.5 vs 71.4$^\circ$" | the sentence's subject is the patients; paper_stats: healthy 71.37, stroke 52.54 |
| 29 | results.tex:38–40 | run-on sentence split ("It also held the hand 24~mm too low…") | clarity |
| 30 | results.tex:61 | "where the patients' moved" → "where the patients' hand moved" | grammar |
| 31 | results.tex:84 | lateral lean "$-14.7^\circ$" → "$-14.6^\circ$" | **E9** (−14.64729) |
| 32 | results.tex:190–193 | "reduced its sideways lean (…), its neck flexion (…) and raised the hand" → "reduced its sideways lean (…) and its neck flexion (…) and raised the hand" | grammar |
| 33 | README.md | five factual corrections (IK r values, `envs/`, EMG "to obtain", `paper/` row and layout line, `controller/` in the layout) | `submission_checklist.md` §6.1 |
| 34 | paper/v2/additional_file_1.tex (new) | standalone build of the supplement as Additional file 1 | packaging |

Changes applied in Phase 7 (after the independent re-verification):

| # | File:line (before) | Change | Proof / reason |
|---|---|---|---|
| 35 | results.tex:85 | excess-matched axial rotation "$-2.0^\circ$" → "$-1.9^\circ$" | **E11** (−1.94861) |
| 36 | methods.tex:209–210 | "(mean over a muscle's heads)" → "(mean over a muscle's heads, averaged over each subject's Pick and Drink solves)" | **L12**; `emg_pattern.modelled` |
| 37 | methods.tex:265–268 | "durations of 1.0--6.0~s in steps of 0.25~s plus the hold" → "a grid of 1.0--6.0~s in steps of 0.25~s plus the hold, searched by bisection from 1.576~s with monotonicity checked at further durations; where it failed, the whole grid was run and the shortest duration from which every longer one is feasible was taken" | **S7**; `c2_feasible_duration.py`, `c2_episodes.csv` |
| 38 | discussion.tex:105 | "halving that passive force" → "halving the long head's passive force" | **S7**; variant `TRIlong passive x0.5` |

The exact final wording is in `changes.diff`.

**Numbers changed in the text:**
- E2: 6.7 → 6.6;
- E3: the model's elbow range 90–105 → 90–110°;
- E4: 12.5% → 17%, which now matches the Discussion's own search;
- E9: −14.7 → −14.6;
- E11: −2.0 → −1.9.

Each is proved by an output table (§3). None strengthens a result. E4 makes the model hold more than the
abstract said, but 17% is the paper's own finding and still far below the patients' 50%.

**Status of the E-fixes:**
- applied: E1–E4, E6 and E8–E11;
- proposed: E5 (P-5);
- the former E7 is now L11 (P-7).

---

## 8. Citation checks (Phase 4)

### 8.1 Bibliographic metadata

`references_v2.bib` has 54 entries, 52 with a DOI. All 52 DOIs were resolved at Crossref and compared
field by field (title similarity ≥ 0.9, year, volume, issue, pages, first author).

- **All 52 resolve to the cited work.**
- **Year differences.** Three entries use the print year where Crossref's "issued" date is the online
  date. This is the standard citation year, so no change was made:
  - ellis2007: print 2007, online 2006;
  - ellis2008: print 2008, online 2007;
  - altmurphy2011: print 2011, online 2010.
- **mcgill1994.** Crossref's own record has a title typo ("Lumber") and issue "Supplement". The .bib
  (Spine 19(6):696–704) is kept.
- **danneskiold2009.** Issue "Suppl 673" vs Crossref "s673". Equivalent.

The entries the brief asked about:

| Key | Check | Result |
|---|---|---|
| caggiano2022 | PMLR page | PMLR 168:492–507 (2022), authors Caggiano, Wang, Durandau, Sartori, Kumar: **correct** (no DOI exists) |
| myosim | PyPI JSON API | myo-sim 0.2.5 uploaded 2026-11-11, Apache-2.0: **correct** |
| robbins2026myoassist | Crossref | DOI 10.64898/2026.08.25.746839 resolves (type posted-content, bioRxiv). Title and all 10 authors match: **correct**. The unusual prefix is valid. |
| yu2025 | Crossref | ICORR 2025, pp. 925–931, DOI matches: **correct** |
| liu2025neck | Crossref | The Spine Journal 26(3):633–641, 2026: entry **correct**. The key's year (2025) did not match the entry (2026). **Key renamed to liu2026neck** (bib + methods.tex). Rendered output unchanged. |
| yoshida2023 | Crossref + J-STAGE abstract | Jpn J Phys Fitness Sports Med 72(3):243–251: **correct**. Content: 11 healthy male college pitchers, passive internal-rotation torque by isokinetic dynamometer. **The 3.7–4.3 N m cited (discussion.tex:102) is not in the English abstract**, and the author's decision log says 3.8–4.3 N m. Unverifiable here (Japanese full text). Flagged. |

### 8.2 Content of cited claims

| Source | Claim in paper | Checked against | Result |
|---|---|---|---|
| Dewald & Beer 2001 | Weakness ratios; non-paretic EE/EF 0.73–0.75; secondary elbow flexion 0.85 (95% interval 0.77–0.94); controls 0.44 | pdfs/4.pdf: Table 2 (EE/EF non-paretic 33.30/44.55 = 0.75 women, 59.43/80.93 = 0.73 men); Fig. 4, p. 278 (bars are 95% CIs, caption) | **Correct.** The decision log row 275 still gives the superseded 0.67–1.04 (flag only). |
| McCrea et al. 2003 | Control EE/EF about 0.73; digitised paretic/control ratios | pdfs/1.pdf Fig. 3 (p. 13): control EE ≈ 0.405, EF ≈ 0.545 Nm/kg → 0.74 | **Correct** ("about"). The digitised ratios used for the sensitivity profile (EE 0.55 … ER 0.43) match the bars. |
| Danneskiold-Samsøe et al. 2009 | Trunk flexion 137, extension 313 N m, seated men 40–59 | pdfs/7.pdf App. VIII (isometric, men): 40–49 y n 11: 290/127; 50–59 y n 10: 339/147; test seated, isometric upright | **Correct** (n-weighted means). The appendix header gives units "N" while the text gives Nm: a typo in the source. |
| Ellis et al. 2007 | Patient EE/EF 0.63 | pdfs/2.pdf: position 4 EE 20.5 / EF 32.6 N m = 0.63; positions 1–3 ≈ 0.53–0.66 | **Correct for one position.** Suggest the range. |
| Ellis et al. 2017 | Posture 90° abd, 40° horiz. add., elbow 110°; loads 0–50%; patient medians 1.29 / 2.14 / 2.29 / 2.71 | Author manuscript PMC5507628 (via fetch) | **Protocol correct.** The medians are ratios of the reported group medians (lift EMG 0.07 / 0.09 / 0.15 / 0.16 / 0.19), uncertain by ±12–15% from rounding. Cohort n = 26, arm FMA 27 ± 6 of 66. The source's Methods say "13.5%" once (its Results say 12.5%). |
| Prange et al. 2009a | Activity falls 25–50%; support level not reported; mild patients | Europe PMC abstract | **Consistent**: 8 mild patients, EMG ↓ 25–50% in 5 of 6 muscles, device at elbow and forearm. "Their triceps did not change" needs the full text (not checked). |
| Kodek & Munih 2003 | Passive elbow moments, sagittal plane, robot | Europe PMC abstract: six healthy individuals, industrial robot, sagittal plane | **Consistent.** "One subject" for the above-horizontal data and the figure reading are from the authors' script (not checkable from the abstract). |
| Chavarrías et al. 2025 | Intro: "For the arm … train exoskeleton controllers on a model with spasticity" | arXiv 2503.11433 abstract: "for a **knee** exoskeleton under joint spasticity conditions" | **VERIFIED ERROR** (wrong limb). Fixed in intro.tex (moved to the gait sentence). Discussion now names the joints (elbow / knee). |
| Averta et al. 2021 (U-Limb) | MHH dataset source | Crossref: GigaScience 10(6), giab043 | Metadata **correct**. Content (task list, EMG channels) not re-read; the paper's channel mapping cites their Table 3. |

**Not available locally and not fetched:** Murray et al. 2000 (moment-arm SDs) and Holzbaur et al. 2005
(103 / 77 / 43 / 52 N m). Both claims are taken from the authors' digitisation and remain unverified
here.

---

## 9. Independent re-verification (Phase 7)

**Set-up:**
- A separate agent re-checked the main findings and every number changed on this branch.
- It had access only to the compiled `paper/v2/main.pdf` (the Phase-6 build) and the tracked `output/`
  tables. It did not see the code, `notes/`, this review's files or the git history.
- It recomputed each value itself. Its line numbers refer to the Phase-6 build; §10 gives the current
  ones.

| Item | What it checked | Verdict | What was done |
|---|---|---|---|
| A1 | E9: lean −9.9 to −14.6° at gains 0.807 and 0.985 | CONFIRMED (−9.868, −14.647) | It also flagged the shoulder range, as L8 does; P-8 stands |
| A2 | E4: holdable load 17% (0.172); 29% with the long head's passive force halved; 32% without the synergy | CONFIRMED | Its note that the 29% halves only the long head, unlike the three-head sensitivity in the Results, led to S7 (applied) |
| A3 | E2: model ratios 6.6–7.6 | CONFIRMED against the table. It could not reproduce the table from `full_model.csv` using Drink alone | Resolved here: the table averages Pick and Drink and reproduces exactly. This became L12 |
| A4 | E1: ablation costs and shoulder angles | CONFIRMED | — |
| A5 | E3: model 4.31 / 4.95 / 5.29 N m at elbow 90 / 100 / 110° | CONFIRMED | — |
| A6 | E6: −15.9 → +12.2 mm on first trials; −24.3 mm over all trials; shoulder +3.5 → +7.4° | CONFIRMED | — |
| A7 | 52.5 vs 71.4°; −18.8 [−29.5, −8.2]; p 0.009; permutation p 0.003 | CONFIRMED | — |
| A8 | L5: EMG significance and Holm | CANNOT CHECK the p values: `output/` has no per-subject channel values. It confirmed that the table's p values are the exact Mann–Whitney values for 14 vs 7, and that Holm leaves only triceps | L5 kept: it rests on the table's p values and the Holm step, both confirmed |
| B1 | E5: Pick elbow | Table CONFIRMED; "the elbow matches" NOT SUPPORTED as written | E5 kept. Its per-subject range corrected: 5–78 mm for the healthy model on healthy subjects, −3 to 111 mm overall (this review had said 17–100 mm). Trunk-reference caveat added to E5 and P-5 |
| B2 | L11 (former E7): no output supports the labelling sensitivity | CONFIRMED: none in `output/`, and it cannot be recomputed there | E7 downgraded to L11, because the 1.5° rests on this review's own definition |
| B3 | L1 / P-9: long-head rotation moment −8.0 / −9.2 N m, and −2.3 at the measured posture; rotation bias +21.2° (RMS 25.2) | CONFIRMED. In the Results these appear only in a panel title of Fig. 2 | — |
| B4 | L2 / P-10: Ellis variants | CONFIRMED; the PDF omits the variants | Its locked-wrist ratios (1.51; 1.53 and 2.52 at 70°) added to P-10 |
| B5 (i)–(vii) | L3 / P-3: subject 23 and the dynamic numbers | CONFIRMED | Two notes, below the table |
| B5 (viii) | Which models are not feasible at 1.0 s | PARTLY CONFIRMED: S1, S3 and healthy 23; the PDF names only S1 and S3 | This is L3's point; P-3 names subject 23 |
| B6 | R1 / P-14: Welch interval for the primary gap | CONFIRMED: 11.40, Welch [−1.28, 24.08], p 0.073; permutation p 0.051 | — |
| B7 | P-4 table | CONFIRMED: 36 of 36 cells | — |
| B8 | P-1 abstract numbers | CONFIRMED | — |
| B9 | Bench numbers of §3.6 | CONFIRMED | — |
| (extra) | Excess-matched axial rotation | The PDF's −2.0° is −1.94861 in the table | New **E11**, applied |

**The two B5 notes:**
- Its note that the Methods describe a full grid led to S7 (applied).
- Its note that `B_success` is True despite large slack needs no finding. The flag is task success, not
  the 1 N m criterion (`envs/drink_env.py:225`), and the scorecards warn about slack separately. The
  index of Additional file 3 must define the column.

**Not given to the verifier, by design:**
- E8: the evidence is the arXiv abstract of the cited paper.
- E10: the evidence is the git history.

Both lie outside the verifier's materials, so neither was re-verified independently. They are kept as
verified errors, because their evidence is direct and takes a minute to check:
- `git show -s --format='%h %ci %s' 503b2f0 cdad1b4 6173a50 835caa9`, re-run in Phase 7 with the same
  timestamps;
- arXiv 2503.11433.

*Assumption:* the brief's "drop or downgrade anything it can't confirm" applies to findings the verifier
could test with the materials it was allowed.

---

## 10. Locations in the current PDF

The findings above cite the PDF as received (`9ff6d94`). The current `paper/v2/main.pdf` on this branch
puts the same text at these lines. The map was made by aligning the line-numbered text of the two builds;
lines that an edit rewrote are matched to their closest counterpart.

| Finding | As received (`9ff6d94`) | Current PDF |
|---|---|---|
| E1 | 498, 495 | 504, 501 |
| E2 | 525 | 532 |
| E3 | 506–507 | 512–513 |
| E4 | 25, 690 | 25, 697 |
| E5 | 418–419 | 426–427 |
| E6 | 655, 649–650 | 663, 656–657 |
| E9 | 453–454 | 460–461 |
| E10 | 156–157 | 155–156 |
| E11 | 457 | 463–464 |
| L1 | 501–517, 637–643, 684–687 | 507–523, 644–650, 691–694 |
| L3 | 565–587, 380 | 572–594, 387 |
| L4 | 244–245 | 246–248 |
| L5 | 521–523 | 527–530 |
| L7 | 649–651 | 656–658 |
| L8 | 452–453 | 459–460 |
| L10 | 543–544, 663 | 550–551, 670 |
| L11 | 487–489 | 493–495 |
| L12 | 324–328, 521–527 | 328–332, 527–534 |
| R1 | 430 | 437 |
| R3 | 403–404 | 411–412 |
| R5 | 565–569, 568 | 572–576, 575 |
| S1 | 676 | 683 |
| S2 | 192 | 191 |
| S3 | 176 | 175 |
| S7 | 379–380, 690 | 384–387, 697 |

Offsets over the whole document (line as received → add this to get the current line):
1–66: +0 · 67–68: +1 · 69–147: +0 · 148–180: -1 · 181: +0 · 182: -1 · 183–184: +0 · 185: -3 · 186–193: -1 · 194–195: +0 · 196–202: -1 · 203–221: +0 · 222–225: +1 · 226–232: +3 · 233–244: +2 · 245–249: +3 · 250–262: +2 · 263–277: +3 · 278–321: +4 · 322: +5 · 323–324: +4 · 325–327: +5 · 328: +4 · 329–330: +5 · 331: +6 · 332–379: +5 · 380–383: +7 · 384–421: +8 · 422–457: +7 · 458: +2 · 459–498: +6 · 499–500: +7 · 501–522: +6 · 523–654: +7 · 655–659: +8 · 660–764: +7 · 765: +8 · 766: +7 · 767–777: +9 · 778–983: +10 · 984–991: +20
