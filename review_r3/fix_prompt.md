# Fix round after review R3: make the stroke-arm paper ready for JNER

You are working in the repository `/home/abdul/Documents/myo-hemiparesis` (Claude Code, Linux).

The manuscript is `paper/v2/main.tex` and the files it `\input`s. Its title is "A stroke-impaired
musculoskeletal arm, evaluated against drinking kinematics, as an open test bench for upper-limb
exoskeleton controllers", and it is intended as a Research article in JNER (Journal of NeuroEngineering
and Rehabilitation, BMC). `paper/main.tex` is the old rejected manuscript: ignore it.

An independent review checked every number against the code and the outputs and wrote a referee report.
A separate agent then re-verified the review's main findings. The review's work is on branch `review-r3`,
in folder `review_r3/`.

Its verdict: the numbers hold up, but a demanding referee would ask for major revision. Your job is to fix
what it found, so that the paper can be submitted.

Work autonomously: decide, document and report. Don't stop to ask. Items that only the authors can
resolve get a visible `[AUTHORS: …]` note and go on a list at the end.

## 1. Read first, in this order

1. `CLAUDE.md`, `README.md` and `notes/decision.md`: the project's rules and its pipeline decisions.
2. `review_r3/verification_report.md`: every finding, with its evidence.
   - Labels: E = verified error, L = likely issue, R = reviewer risk, S = suggestion.
   - §7 lists the edits the review already applied.
   - §9 gives the independent re-verification.
   - §10 maps its PDF line numbers to the current build. Those numbers come from the manuscript as
     received, commit `9ff6d94`.
3. `review_r3/scientific_review.md`: the referee report, with major comments M1–M11.
4. `review_r3/proposed_changes.md`: P-1 to P-24, with before/after texts and the evidence for every
   number. Its line numbers refer to the current `review-r3` build.
5. `review_r3/submission_checklist.md`. It covers:
   - JNER's requirements and the 8 author placeholders;
   - how to package the Additional files;
   - the problems with the repository release;
   - the README and notes that contradict the paper.

**How to treat the review:**
- Treat its findings as correct unless you can reproduce a counter-computation from committed code or
  outputs.
- If you disagree with a finding, put the computation in the fix log. Never argue a finding away in prose.
- Don't edit the review's own reports (`review_r3/*.md`). Write your record in `review_r3/fix_log.md`.

## 2. Starting state

**Commit first:**
- The review's edits are uncommitted on `review-r3`: `README.md`, `paper/v2/*.tex`,
  `paper/v2/references_v2.bib`, the new `paper/v2/additional_file_1.tex` and the untracked `review_r3/`.
- Commit them there as one commit, leaving out PDF, aux and log files.
- Then create branch `fix-r3` from that commit and do all your work there.
- Commit in logical steps with clear messages. Don't push; there is no remote.

**Current state:**
- The paper compiles with 0 errors, 0 warnings, 0 overfull or underfull boxes and 0 undefined references
  (32 pages).
- `OMP_NUM_THREADS=1 python -m unittest discover tests` gives 152 OK, 3 skipped.
- Keep it that way.

## 3. Ground rules

1. **Never touch `data/`.** The raw data is not in git and cannot be recovered. Read it only where you
   need it, for example for demographics.
2. **Never change a reported result to make it look better.**
   - Every number you type must come from a committed output table, recomputed by you.
   - Never copy a number from `notes/`, `paper/v2/numbers.md`, the review or memory.
   - When an analysis changes a number, change the text to match the output and log the change with its
     source.
3. **Don't fit the model to the patients.**
   - Anything you add now is decided with the patient data visible.
   - Add every new analysis as a switchable sensitivity outside the core model. This is the project's
     rule: extensions are switchable and stay out of the core.
   - The core run must still reproduce `output/posture/full_model.csv` exactly.
   - If you conclude that the core itself must change, don't do it silently. Write the case in
     `notes/decision.md`, mark it "decided after seeing the patient data", and report it.
4. **Report what the analyses show, whichever way it goes.**
   - If the main result shrinks, loses its sign or becomes non-significant, the abstract, Discussion and
     Conclusions must say so.
   - No heuristic clips, thresholds or exclusions that hide behaviour.
5. **Never invent citations, DOIs, page numbers, author details, demographics, funding or ethics text.**
   - Add a citation only after confirming its metadata from Crossref or the publisher. Otherwise leave
     `[AUTHORS: cite …]`.
   - Leave the 8 author placeholders exactly as they are (checklist §2).
6. **Record every decision and new analysis in `notes/decision.md`, with its evidence.** CLAUDE.md
   requires this. Write the design of each new analysis there, and commit it, before you run it.
7. **Python environment:**
   - Use `/home/abdul/miniconda3/envs/myohemi/bin/python`.
   - Never install into, or upgrade, the frozen `MyoSuite` env.
   - Rendering works with `MUJOCO_GL=glfw` or `osmesa`, not EGL.
8. **Compute:**
   - Cheap reruns are fine: `paper_stats`, single solves, the IK (about 4 min) and the unit tests.
   - A full-model run (`controller.drinking.run_full`, `analysis.left_replication`) takes about 1.5 h on
     all cores. Run long jobs in the background, one at a time at full cores, or split the cores
     explicitly with `jobs`.
   - Log each long job in the fix log: command, start and end time, output file.
   - Fit the whole plan into about one day of compute. Where it doesn't fit, say what you cut.
9. **Shell:**
   - Use absolute paths, because `cd` persists between commands.
   - `grep` is aliased to ugrep and some regexes fail; use Python for complex searches.

## 4. The work, in priority order

- **Tier 1** must be done before submission.
- **Tier 2** is what a referee will ask for. Do it unless compute runs out, and say what you skipped.
- **Tier 3** is text only.

Write the final abstract, Conclusions and Table 3 (in T2) last, after the analyses, so that their numbers
are final.

### Tier 1

**T1. Specification curve over the structural choices made with the patient data visible (M1)**

This is the point a referee will attack first.

*Why:*
- Table S1 shows that 12 of 13 structural choices were made with the patient comparison visible.
- Two of them changed the primary result:
  - the thorax-anterior synergy trigger raised the patients' shoulder by +26.6°, against −18.8° measured;
  - freeing the neck moved the predicted shoulder difference from −3.2° to −7.3°, and the wrist
    difference from −25 to −50 mm.
- The paper reports this honestly. What it lacks is evidence of how much of the result comes from
  structure.

*Do:*
1. **Inventory what already exists:** Table S1, `notes/decision.md` §13–15, `output/posture/superseded/`
   and the calibration folders. Reuse a run only if it is comparable: same trials, and the same code apart
   from the factor.
2. **Factors, at least:**
   - the synergy trigger axis: arm elevation (core) or thorax-anterior (superseded);
   - the neck: free (core), held at 0°, or held at +10°;
   - the wrist condition: the core one, and the alternative in Table S1;
   - the synergy gain: 0.891 (core), 0.430 (excess-matched), and, if cheap, the interval ends 0.807 and
     0.985.

   Add the other visible choices in Table S1 where they can still be switched: the Drink target, the
   weakness source and the healthy model's couplings.
3. **Implement it as one driver** (e.g. `src/myohemi/analysis/specification_curve.py`) over switchable
   options. Don't change the core defaults.
4. **Output, for each combination,** the predicted stroke − healthy differences at Drink, as subject
   means with the bootstrap CI the paper uses:
   - shoulder elevation (measured −18.8°);
   - wrist height (measured −77.3 mm);
   - lateral lean (measured +0.1°).

   The trigger axis and the gain change only the stroke model; the neck and the wrist change both models.
5. **If the full grid does not fit the budget:**
   - run every combination on each subject's first trial;
   - run the one-factor-at-a-time alternatives on all trials;
   - show that the first-trial curve tracks the all-trial values, and say that you did this.

*Write:*
- A specification-curve figure and table, in the main text or in Additional file 1.
- A Discussion paragraph saying how often the sign survives and how much the size moves.
- Which results were not available when the model was shaped. As far as the review could tell, these are
  only the left-arm replication and the two arm-support experiments; check this against the git history.
- The replication plan is only "time-stamped in the project's git history". Describe it as an internal,
  time-stamped plan, with its commit hash, unless the authors archive it publicly (`[AUTHORS: …]`).

*Done when:* the curve is in the paper, its script and outputs are committed, and the abstract and
Conclusions agree with it.

**T2. Report both synergy calibrations (M2; P-1, P-2, P-4, P-8, P-22)**

*Why:* the synergy gain decides the size of the result.
- **The calibration double-counts.**
  - The core gain, 0.891, reproduces the total secondary elbow flexion of Dewald & Beer's patients
    (0.85 of maximum).
  - On the same test, the healthy model scores 0.00, against the controls' 0.44. The 0.00 is a
    construction: `calibrate.secondary_elbow_flexion` commands only muscles with a positive abduction
    action.
  - So the modelled stroke − healthy excess (0.85) is about twice the measured excess (0.41).
- **The size depends on the gain:**

  | Gain | Shoulder | Hand |
  |---|---|---|
  | 0.430 (excess-matched) | −3.1° | −9 mm |
  | 0.891 (core) | −7.4° | −46.6 mm |
  | Measured | −18.8° | −77 mm |

- **The dependence is not monotone:** −3.1, −7.2, −7.4 and −6.3° at gains 0.43, 0.81, 0.89 and 0.99.

*Do:*
1. **Dewald-like protocol for the healthy model:** all muscles free, and the elbow held isometric at
   maximal abduction effort.
   - If it produces the controls' 0.44, calibrate the excess on that basis as a sensitivity, and report
     it.
   - Either way, present both gains as co-primary, or state that the data do not identify the magnitude.
2. **Diagnose the non-monotone dependence.** Possible causes are saturating drive or changes of branch in
   the head and trunk trade-offs. Explain it in one or two sentences (P-8).
3. **Last, after T1 and T3, write the final texts.**
   - Apply the structured abstract (P-1), the Conclusions (P-2) and Table 3, calibration × cohort (P-4).
   - Re-check every number against the outputs. All of them were verified against the current outputs, so
     they hold unless your analyses change something.
   - Add P-22: the healthy model's 0.00 is by construction.

*Done when:*
- the abstract and Conclusions give the excess-matched numbers next to the core ones;
- Table 3 is in the paper;
- the abstract is at most 350 words with its headings. Aim for 335 or fewer, to leave margin; it is now
  343 (347 with headings).

**T3. The lean mechanism and the optimiser (M4, M5; P-9, P-13)**

*Why:* the stroke model's lateral lean (−12.3°, against +0.1° measured) is the model's largest error. The
review identified mechanisms that the paper does not report:

(a) **Cost structure.**
- The reserve term w·u/(1−u) prices active trunk torque linearly from zero activation (slope w = 0.3).
- Passive moments are priced quadratically, J_pas = Σ c_d (τ_d/τ_max,d)², so their marginal cost at zero
  is zero.
- The optimiser therefore leans the trunk until passive tissue carries the load.
- At the Drink optimum, both trunk actuators of a pair are off (healthy 01_12_1).
- In stroke S1_12_2, at −19.8° of lean, passive tissue carries 17.4 N m of the lateral moment. That is
  beyond the 16–24° range in which McGill's stiffness was measured.
- See `review_r3/scripts/check_kink_trunk.py`.

(b) **The passive long head of triceps loads shoulder rotation.**
- At the predicted sip posture its moment is −8.0 N m (healthy model) and −9.2 N m (stroke model).
- At the healthy subjects' measured posture it is −2.3 N m.
- The healthy model rotates the shoulder 21.2° further than measured (RMS 25.2°). In the Results this
  appears only in the panel titles of Fig. 2.
- MyoArm routes TRIlong with a rotation moment arm of 21–35 mm, against 5–8 mm in MoBL-ARMS.

(c) **The optimum is non-smooth.**
- Because of (a), J*(x) + J_pas(x) has kinks at the optima.
- One-sided finite-difference slopes differ in sign there: healthy trunk forward +5.6 / −2.2 per rad;
  stroke +6.9 / −7.0.
- So SLSQP's termination is not a KKT certificate, and the `ok` flag checks only the constraints.
- The envelope gradient is correct only at generic postures.

*Do:*
1. Report the trunk's passive/active moment split at the sip, for both models.
2. **Cost sensitivity:** a reserve term with zero slope at u = 0 (e.g. w·u²/(1−u)), or passive moments
   priced like active ones. Report the lean, the shoulder and the hand. If the lean disappears, the paper
   says that it is a property of the cost function.
3. **Targeted passive sensitivity:** TRIlong's shoulder-rotation moment arm reduced to MoBL-ARMS values,
   switchable and not in the core. Report the same measures and the rotation bias.
4. **Certify the optima with a check that allows for non-smoothness.** Do one or both of these:
   - random feasible perturbations around each Drink optimum;
   - a re-solve with a smoothed reserve term (w·√(u²+ε²) − w·ε), confirming that the posture is the same.

   Report the largest change in posture.
5. Add a unit test for the envelope gradient with the posture-dependent synergy, at generic postures.
6. **Write:**
   - P-9: disclose the rotation moment and the rotation bias in the Results.
   - P-13: J* is piecewise smooth; say how the optima were certified.
   - "Solved to tolerance", not "solved exactly", if the latter is still there.
   - Flag the bench's trunk outputs as not validated, in the bench's own summary output (the scorecard
     text) and in the model card.

*Done when:* the mechanism is named in the Results and Discussion with numbers, the sensitivities and the
certification are committed, and the new test passes.

**T4. Narrow the claims that go beyond their evidence (P-3, P-5, P-7, P-10, P-24; M3, M7, M9)**

*Pick elbow (E5, P-5).*
- **The evidence.** "With the trunk held at the measured angles the elbow matches" rests on three trials
  (`output/diagnostics/pick_fixed_trunk_solves.csv`):
  - S13 matches (71.6 vs 71.4°);
  - S16 falls 5.9° short;
  - the one healthy trial has no feasible solution.
- **The 45–72 mm.** These are configuration means (`pick_elbow_geometry.csv`). Per subject the offset is
  5–78 mm for the healthy model on the healthy subjects, and up to 111 mm on the patients.
- **A mismatch of references.** The test imposes the measured trunk angles on the model's absolute trunk,
  but those angles are changes from rest.
- **What to do.** Better than narrowing the claim:
  - run the fixed-trunk Pick test on every healthy subject's first trial;
  - report how many match and how many are infeasible;
  - write the claim that result supports.
- Correct `notes/decision.md` §15 and `notes/status.md` to match.

*Ellis 2017 (L2, P-10).*
- **What the paper reports:** one support variant (`elv_only`) and the held wrist.
- **Also report:**
  - `full_arm`: no equilibrium even unloaded at 110°, residual 1.65 N m.
  - The locked wrist. Its feasibility is the same, but the biceps ratios are lower:

    | Wrist | 110°, 12.5% load | 70°, 12.5% | 70°, 25% |
    |---|---|---|---|
    | Held | 1.55 | 1.85 | 3.46 |
    | Locked | 1.51 | 1.53 | 2.52 |
    | Patients | 1.29 | 1.29 | 2.14 |

  - The no-synergy control: biceps drive falls from 0.117 to 0 under load, while brachioradialis stays
    near 0.57.
- **Compare against reference intervals that allow for rounding.** The patients' ratios are ratios of
  group medians over a denominator of 0.07, so they are uncertain by ±12–15%.
- **Say that the drive cap binds in this test,** with received drive reaching 1.0 from 12.5% load, and
  never in the drinking task.
- Source: `output/bench/validation/ellis2017_fixed_posture.csv`.

*EMG pattern (L12, P-24).*
- The model's ratios average the Pick and Drink solves; the Methods now say so.
- Compared with the paper:

  | | Paper (Pick + Drink) | Drink alone |
  |---|---|---|
  | Biceps | 6.7 | 4.2 |
  | Triceps (EMG 3.6) | 7.6 | 3.4 |
  | Brachioradialis | 6.6 | 5.5 |
  | Channels with a defined model ratio | 8 | 7 |
  | … with the EMG's sign | 7 | 6 |
  | … larger than the EMG | 7 | 5 |
  | Rank correlation ρ | 0.43 (p 0.29) | 0.36 (p 0.43) |

- Add a phase option to `analysis/emg_pattern.py` and commit both outputs.
- Then either report both, or make Drink primary and update Fig. 6. Decide, and document why.

*Labelling sensitivity (L11, P-7).*
- No committed code or output produces "median 0.0°, at most 1.7° in the left arms".
- Copy `review_r3/scripts/label_sensitivity.py` into the package (keep the original) and commit its output
  table.
- Report:
  - the effect on the primary difference: right −18.83 → −18.97°, left −11.14 → −11.31°;
  - the largest change in each group (the review's definition gives 1.5° in the left arms).
- Look for the original definition in the git history. If the 1.7° cannot be reproduced, use the
  committed script's value.

*Dynamic environment (L3, P-3, M9).*
- **Present it as verification of the implementation.** The dynamic hold solves the same equilibrium as
  the static bench, so ratios of 0.999 and 0.996 are expected by construction.
- **Name healthy model 23.**
  - Its fixed-plan slack is 1.035–1.054 N m (1.035 at baseline), above the paper's 1 N m feasibility
    criterion.
  - Yet it is counted in the healthy medians: 0.589 and 0.502, or 0.589 and 0.501 without it.
  - It is the third model that is not feasible at 1.0 s (T_min 2.0 s, and not monotone).
  - It is also the healthy model shown in Fig. 4.
  - Decide whether to exclude its fixed-plan runs, and say which you chose.
- **Replace "close"** for the elbow-extension-assist ratio, whose median is 1.08 with a range of
  1.03–3.83.
- **Thresholds:**
  - report how S3's T_min depends on the threshold (slack 1.006 N m at 2.5 s);
  - justify why the static check uses 1e-3 N m and the dynamic one 1 N m.
- Sources: `output/envs/b3_consistency.csv`, `c2_feasible_duration.csv`, `c2_episodes.csv`.

*Measure-specific guidance (M3).*
- **The problem:**
  - Measured shoulder elevation and wrist height correlate at r = 0.94, so "lower shoulder and lower
    hand" are one observation.
  - Over the 12 Drink measures, the model's sign agrees with the measured one in 5 (Table S2).
- **Replace** "controller designers can use its directions, not its magnitudes" with a list:
  - outputs that have the measured direction: shoulder elevation and hand height;
  - outputs that don't: lateral lean, axial rotation, wrist forward and medial, elbow.
- **Decompose** the stroke model's hand-height difference into shoulder, elbow, head and trunk terms, as
  `sip_hand_height_terms.csv` does for the healthy bias.

*Left-arm replication (M7).*
- Conclude that it confirms the direction and the model's systematic errors, not the size of the
  deficits' effect.
- State that all 7 right-arm patients used their dominant arm, and 5 of the 6 left-arm patients their
  non-dominant arm.
- Consider moving the pooled analysis to Additional file 1.

**T5. Submission package and repository (checklist §3, §5, §6; P-6, P-23)**

*Demographics (P-6).* JNER expects a participant table, and the healthy cohort's age and sex are missing.
Look in the dataset documentation (read-only) and in the U-Limb paper (Averta et al. 2021). If they are
not there, add `[AUTHORS: …]`.

*Reference style.*
- Confirm JNER's reference style from the journal's own submission guidelines or the BMC LaTeX template.
  The review confirmed it only from sibling BMC journals.
- If it is numbered, switch to `unsrtnat` with `[numbers,sort&compress,square]`. This was tested and
  compiles cleanly.
- Reword any `\citet` that reads badly as a number.

*Additional file 1.*
- `paper/v2/additional_file_1.tex` builds the supplement on its own.
- At upload, remove the appended supplement from `main.tex` and keep the cross-references with `xr-hyper`
  (checklist §3.1).

*Additional file 2: the decision log as a PDF, made with pandoc, keeping the section numbers.* First:
- Fix the four rows flagged in checklist §3.3:
  - the Dewald interval: 0.67–1.04 → 0.77–0.94;
  - Yoshida: 3.8 vs 3.7 N m (check the source);
  - §15: the Pick elbow;
  - §15: the labelling sensitivity.
- Remove internal remarks and the names of anyone other than the authors.

*Additional file 3: a ZIP of the tracked `output/` CSVs.*
- **Write an index** that maps every table, figure and number in the text to its file.
- **Define the columns a reader could misread:**
  - `B_success` and `success` are the task-success flag (lips–rim distance under 10 mm and tilt under
    10°), not the 1 N m feasibility criterion. That is why S1 and S3 show `True` with 60–212 N m of slack.
  - The EMG model columns average Pick and Drink.
- **Label** the superseded folders as superseded.

*Figures.* Upload them by order of appearance: fig3 → Figure 2, fig4 → Figure 3, fig2 → Figure 4.

*Repository (checklist §5, §6):*
- Commit a lock file from the environment that produced the paper; the versions are in checklist §5.
- Add `gymnasium<1.3` to the dependencies. It is imported in `envs/drink_env.py`.
- Add a README "Data" section: where to get the U-Limb MHH files, the layout under `data/kinematic/`, and
  which files are set aside. Add the run times.
- Update CLAUDE.md's stale numbers: the IK agreement r values, and the test timings (42 s, or 173 s with
  `MYOHEMI_SLOW=1`).
- Update the stale entries in `notes/status.md` (checklist §6.3).
- Apply drafts 1, 2, 4 and 5 of checklist §6.2. In draft 2, use the final count of verified errors.
- These are the authors' decisions; list them:
  - the licence;
  - the public repository and the Zenodo DOI;
  - removing the internal README sections before the repository goes public.

*Scripts (P-23).*
- Copy the review's scripts into the package.
- Generate Tables 2, S2 and S3 from `make_stats_tables.py` via `\input`, so that they cannot drift.

### Tier 2: what a referee will ask for

- **A prediction interval for the model (M6).**
  - The model's bootstrap CIs reflect only body-size variation across subjects.
  - Propagate at least the synergy-gain interval (0.807–0.985) and the uncertainty of the weakness
    factors into a prediction interval for the stroke − healthy difference.
  - Compare that interval, not the bootstrap CI, with the measured difference.
  - Report the primary gap with percentile, BCa and Welch intervals (P-14): percentile [0.8, 21.8]°,
    Welch [−1.3, 24.1]° (p 0.073), exact permutation p 0.051.
  - Keep stating that the primary measure is not significant after Holm correction (p = 0.104).
- **Baselines (M11):**
  - a uniform-weakness baseline, as in Kopke et al.;
  - a skill score for each Drink measure, against trivial predictors: "patients = healthy mean" and
    "healthy mean − k".
- **Modelling sensitivities (M5):**
  - Charge effort on the received drive instead of the voluntary command. At present the synergy is a free
    elbow flexor at the sip.
  - Scale peak forces with s². Does the left arms' 3.6° body-size effect survive?
- **Positioning (M10).** Position the paper against:
  - Kopke et al. 2021 (JNER 18:134);
  - planar models of hemiparetic reaching (e.g. bioRxiv 139857);
  - MyoAssist.

  Verify every new citation.

### Tier 3: text items in `proposed_changes.md`

Apply each one after re-checking its numbers:
- P-8: the gain dependence is not monotone.
- P-12: define the co-contraction gain.
- P-14: a second interval for the primary gap.
- P-15: a Table S1 row for the cohort exclusion.
- P-16: Ellis 2007 gives 0.53–0.66 across arm positions.
- P-17: the head-bias residual of +9.5 mm (SD 48.5).
- P-18: Murray 2000, "within one SD": cite the table used, or drop the phrase.
- P-19: say how the glenohumeral centre was found. Add a verified citation, or `[AUTHORS: …]`.
- P-20: Prange 2009. "3.5 months after stroke" and "triceps did not change" are not in the abstract.
  Check the full text, or remove them.
- P-21: Yoshida 2023: 3.7–4.3 or 3.8–4.3 N m.
- P-22: the healthy model's 0.00 is by construction.

## 5. Verification

**After each step:**
- Recompile: `cd paper/v2 && pdflatex main && bibtex main && pdflatex main && pdflatex main`. The result
  must have 0 errors, 0 warnings, 0 bad boxes and 0 undefined references.
- Build `additional_file_1.tex` as well.
- Rerun `paper_stats` and confirm it reproduces the committed table, unless you changed it on purpose.
- Run the unit tests.

**At the end:**
1. Trace every number in the abstract, the Results tables and the Conclusions to a committed output.
   Extend `make_stats_tables.py` or write a check.
2. Spawn one independent subagent, and give it only the compiled PDF and `output/`: no code, notes, review
   files or git history.
   - It recomputes every number you changed and the headline values of every new analysis.
   - Drop or correct anything it cannot confirm.
3. Write `review_r3/fix_log.md`. For each item (E/L/R/S, M, P, T), give:
   - its status: done, partly done, author item, or not done (with the reason);
   - the files changed;
   - the numbers changed: before → after, with the source table;
   - the new outputs, with their command and run time.

## 6. Final report (your last message)

- What changed in the main result after T1–T3, in numbers.
- What you did not do, and why.
- The remaining author items:
  - the 8 placeholders;
  - the licence;
  - the public repository and DOI;
  - archiving the replication plan;
  - the demographics, if not found;
  - every `[AUTHORS: …]` note you added.
- An honest verdict on whether the paper is ready for JNER.
