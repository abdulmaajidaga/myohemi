# Proposed changes: not applied (Phase 6)

These changes alter what the paper claims or add new content, so they are left for the authors to
decide.

How to read each entry:
- **Location** gives the tex line on branch `review-r3`, the line in the line-numbered PDF of this
  branch ("PDF l.", the final build of Phase 7) and the section.
- **Before** is the current text, **After** the proposed text.
- Every number in an "After" text was recomputed for this review from the tracked `output/` tables;
  the table is named under **Evidence**.
- Finding labels (E = verified error, L = likely issue, R = reviewer risk, S = suggestion) refer to
  `verification_report.md`, and M-numbers to `scientific_review.md`.

Applied changes are not repeated here. They are listed in `verification_report.md` §7.

**Priority:**
1. P-1 (abstract)
2. P-5 (Pick elbow)
3. P-9 (passive triceps)
4. P-13 (non-smooth optimum)
5. P-3 (dynamic paragraph)
6. P-10 (Ellis variants)
7. P-7 (labelling)
8. P-6 (demographics)
9. P-2 (Conclusions)
10. P-4 (summary table)
11. P-24 (EMG averaging; added in Phase 7)
12. everything else

---

## P-1. Structured abstract, with margin under the 350-word limit

- **Location:** abstract.tex (PDF l.1–33).
- **Why:**
  - The current abstract is 343 words (347 with headings), with no margin.
  - Its Results bundle the left-arm caveat into a long clause.
  - "Could hold at most 17% of maximum" does not say of what, or what the patients held.
- **Before:** the current `abstract.tex`. It already contains the applied E4 fix ("it could hold at most
  17\% of maximum").
- **After:** 325 words, or 329 with the four headings. Every number matches Results and the tables:
  - 18.8, 77, 7.4, 47, 12: Table 2 and `paper_stats.csv`;
  - 11.1, 63, 9.1, 37, 3.6: `left_replication_stats.csv`;
  - 3.1, 9: `synergy_excess_matched.csv`;
  - 17%: `elbow_strength_feasible_load.csv`;
  - patients 50%: Ellis 2017;
  - 39% and 31%: the gravity50 and gravity50_gain_check scorecards.

```latex
\noindent\textbf{Background.} Exoskeleton controllers for the stroke-impaired arm are hard to compare early
in development: healthy volunteers lack the deficits, and patient studies are small. We asked whether
deficits from the literature, added to a musculoskeletal arm calibrated only on healthy people, reproduce
how chronic stroke patients hold the arm while drinking.

\noindent\textbf{Methods.} Postures at the sip of 18 healthy subjects and 7 patients (right arms) were
reconstructed from motion capture. A static optimiser on MyoSuite's MyoArm, calibrated on the healthy
subjects, chose posture and muscle command; weakness and a flexor synergy came from published
measurements. No parameter was fitted to the patients, though structural choices were made with the
comparison visible. The frozen model was then tested on six further patients (left arms; analysis plan
fixed in advance) and on two published arm-support experiments.

\noindent\textbf{Results.} The right-arm patients held the shoulder 18.8$^\circ$ and the hand 77~mm lower
than healthy subjects; the model predicted 7.4$^\circ$ and 47~mm, but also leaned the trunk 12$^\circ$
sideways and moved the hand back, which patients did not. In the left-arm patients, without matched
controls, the differences were 11.1$^\circ$ and 63~mm and the predictions 9.1$^\circ$ (3.6$^\circ$ of it
from body size alone) and 37~mm. Calibrating the synergy to the patients' excess over controls instead of
their total removed the lean but cut the right-arm predictions to 3.1$^\circ$ and 9~mm. Under abduction
load the model's biceps drive rose more steeply than measured, and the model held at most 17\% of its
maximal abduction torque (patients 50\%). Half gravity support lowered its effort cost at the sip by 39\%
(31\% with the weaker synergy).

\noindent\textbf{Conclusions.} Literature deficits reproduce the direction of the patients' lower shoulder
and hand but not its size, which depends on the synergy's calibration, and the core model adds
compensations patients do not show. Released as an open test bench that reports these limits, the model
can screen assistance laws for the direction of their effect, not its magnitude.
```

- **What was dropped:** the full-support figure (65%), which stays in Results.
- **What was added:**
  - the reference quantity for the 17%;
  - the patients' 50%;
  - the missing control group, stated as its own clause.
- **Ellis caveat:** "patients 50%" means the patients held every load tested, up to 50%. If the authors
  prefer, write "(patients held all loads tested, up to 50%)", which adds 4 words.

---

## P-2. Stronger Conclusions (about 160 words)

- **Location:** conclusion.tex (PDF l.759–768).
- **Why:**
  - The current Conclusions say "the core model reproduces less than half of the shoulder drop" without
    the numbers.
  - They do not say that the main error is cured by the same recalibration that shrinks the effect,
    which is the paper's most useful single finding.
  - "Screened for the direction of its effect … before it is tried on patients" overreaches: the bench's
    response to assistance is checked against one gravity-support study only.
- **Before:**
  > A posture optimiser calibrated on healthy people, given weakness and a flexor synergy from the
  > literature, lowers the simulated shoulder and hand at the sip, as measured in chronic stroke patients.
  > The direction held for both cohorts and for every synergy gain we tried. The size did not: it changes
  > with the synergy's calibration, and on the development cohort the core model reproduces less than
  > half of the shoulder drop. The core model also moves the hand back where the patients move it forward
  > and leans the trunk where they do not. Muscle-level predictions are exaggerated. We release the model
  > as a test bench in which every scorecard carries these limits, so that an assistance law can be
  > screened for the direction of its effect on a patient-like arm before it is tried on patients, and so
  > that the open questions (synergy strength and form, passive elbow moment, trunk control) can be
  > settled by data rather than by tuning.
- **After** (163 words):
  > Weakness and a flexor synergy taken from the literature, added to a musculoskeletal arm calibrated
  > only on healthy people, lower the simulated shoulder and hand at the sip, as measured in chronic stroke
  > patients. The direction held in six further, left-arm patients, although there body size alone gave
  > part of the shoulder difference, and at every synergy gain we tested. The size did not hold: the core
  > model reproduced 7.4$^\circ$ of the 18.8$^\circ$ shoulder drop in the development cohort, and
  > calibrating the synergy to the patients' excess over controls rather than their total shrank this to
  > 3.1$^\circ$ while removing the model's main error, a sideways trunk lean that the patients do not
  > show. The model also moves the hand back where patients move it forward, and it overstates
  > muscle-level changes. We release it as a test bench whose scorecards carry these limits. Run at both
  > synergy gains, it can screen assistance laws for the direction of their effect on a patient-like arm,
  > checked so far against one gravity-support study; it cannot predict the size of that effect.

---

## P-3. Results §3.7 "The dynamic environment": a stronger, more transparent paragraph (includes L3/P-11 and R5)

- **Location:** results.tex:202–224 (PDF l.571–598).
- **Why:**
  1. The replanned agreement (0.999/0.996) is presented as validation. The hold is the static
     equilibrium tracked by the same inner problem, so the agreement verifies the implementation, not
     the physiology (R5).
  2. The healthy representative model (subject 23) exceeds the paper's own 1 N m feasibility criterion
     in all three fixed-plan runs (`B_slack_max_Nm` 1.035, 1.051, 1.054), yet it is counted. It is also
     the unnamed third of "22 of 25" (L3).
     - Excluding it leaves the healthy medians at 0.59 and 0.50 (recomputed: 0.589 and 0.501), so the
       disclosure costs nothing.
     - Its `T_min` is non-monotone: feasible at 1.25–1.5 s and from 2.0 s, but not at 1.0, 1.58 or
       1.75 s (`c2_episodes.csv`).
  3. The paragraph has three findings (consistency, re-planning, timing) run together. Signposting them
     makes the section's contribution clear.
- **Before:** results.tex:204–217, from "With the path replanned, …" to "… (Additional file~2, §16)."
- **After** (the last part, "Weakness alone therefore …" to the end, is unchanged):

```latex
\emph{Consistency with the static bench.} With the path replanned, the dynamic hold reproduced the static
bench's cost change under gravity support in the five stroke models that could follow the plan (median
ratio of changes, dynamic/static, 0.999 for 50\% and 0.996 for 100\% support, range 0.985--1.013; held
posture within 0.003$^\circ$ of the static one), and less closely under the elbow torque (median 1.08,
range 1.03--3.8; Additional file~3). Because the hold is the static equilibrium tracked through the same
inner problem, this agreement verifies the implementation; it is not independent evidence about patients.
\emph{What movement adds.} With the path fixed at the unassisted plan, gravity support gave about half of
the static change (healthy 0.59 and 0.50, stroke 0.51 and 0.43 for 50 and 100\% support): the other half of
the static benefit requires the patient model to change its posture. The healthy models were run with the
path fixed only; the healthy model of subject 23 (Fig.~\ref{fig:renders}) slightly exceeded the 1~N\,m
slack criterion in these runs (at most 1.054~N\,m), and excluding it leaves the healthy medians unchanged.
\emph{Timing.} Two of the seven stroke models (S1, S3) could not follow the healthy-timed movement even
without a device: muscles fell short of the required torques from about 0.15~s, received drive exceeded
1, and S3 ended 58.5~mm from the rim. The shortest feasible movement time was 1.0~s or less in 22 of the
25 models, including two patients measured at 2.3~s, so strength did not set their time. The other
three were S3, which needed 3.25~s (measured 1.56~s); S1, whose path crosses a discontinuity in MyoArm's
biceps long-head wrapping (path length jumping 80~mm between neighbouring postures), where no movement
time is feasible, and which outside that stretch needed about 2.25~s, in the direction of its measured
4.0~s; and healthy subject 23, whose path crosses the same discontinuity (76~mm) and which was feasible
at 1.25--1.5~s and from 2.0~s but not at 1.0, 1.58 or 1.75~s (Additional file~2, §16).
```

- **Evidence:**
  - `output/envs/b3_consistency.csv`: medians recomputed, with and without 23;
  - `c2_feasible_duration.csv` and `c2_episodes.csv`: T_min, runs and jump_mm;
  - `output/bench/*_dynamic/scorecard.csv`: S3 `base_lips_rim_mm` 58.51.

---

## P-4. New Table 3: how the main result depends on calibration and cohort

- **Location:** results.tex, after the synergy-gain and replication paragraphs (PDF l.457–500). Cite it
  there: "Table~\ref{tab:calib} collects these results."
- **Why:** the paper's central result (direction robust, size and errors calibration-dependent) is
  spread over three paragraphs and about 40 numbers. One table makes it checkable at a glance. This is
  the table form asked for in the brief.
- **Numbers:**
  - right arms: `paper_stats.csv`, `synergy_gain_uncertainty.csv` and `synergy_excess_matched.csv`;
  - left and pooled: `left_replication_stats.csv`, `left_replication_pooled_stats.csv` and
    `synergy_excess_matched_left.csv`.
  - Point estimates are rounded as in the text. Note −14.6, not −14.7 (E9, applied).

```latex
\begin{table}[tbp]
\centering
\footnotesize
\setlength{\tabcolsep}{4pt}
\caption{Stroke $-$ healthy differences at the sip (subject means) by synergy calibration and cohort. Gain
0.891: core model (the patients' total secondary elbow flexion, 0.85); 0.807 and 0.985: the ends of
\citet{dewald2001}'s 95\% interval; 0.430: the stroke $-$ control excess (0.41). Brackets: 95\% bootstrap
CI. Healthy reference: the same 18 right-arm subjects in every row.}
\label{tab:calib}
\begin{tabular}{llrrr}
\toprule
Cohort & Source & Shoulder elev.\ (deg) & Wrist height (mm) & Lateral lean (deg) \\
\midrule
Right arms (7) & measured & $-18.8$ [$-29.5$, $-8.2$] & $-77.3$ [$-116.4$, $-37.3$] & $+0.1$ [$-1.7$, $2.2$] \\
 & no deficit & $+0.4$ [$-1.5$, $2.2$] & $-0.9$ [$-2.8$, $1.0$] & $-0.1$ [$-0.3$, $0.2$] \\
 & gain 0.807 & $-7.2$ & $-39.7$ & $-9.9$ \\
 & gain 0.891 (core) & $-7.4$ [$-9.2$, $-5.7$] & $-46.6$ [$-55.7$, $-36.4$] & $-12.3$ [$-16.0$, $-8.0$] \\
 & gain 0.985 & $-6.3$ & $-50.7$ & $-14.6$ \\
 & gain 0.430 (excess) & $-3.1$ & $-9.2$ & $-0.2$ \\
\midrule
Left arms (6) & measured & $-11.1$ [$-17.9$, $-4.9$] & $-62.9$ [$-97.6$, $-29.8$] & $+0.1$ [$-1.7$, $1.8$] \\
 & no deficit & $-3.6$ [$-5.6$, $-1.3$] & $+2.0$ [$-0.5$, $4.1$] & $+0.1$ [$0.0$, $0.3$] \\
 & gain 0.891 (core) & $-9.1$ [$-10.8$, $-7.2$] & $-36.6$ [$-46.0$, $-29.9$] & $-7.1$ [$-11.3$, $-4.2$] \\
 & gain 0.430 (excess) & $-6.7$ & $-5.0$ & $+0.1$ \\
\midrule
Pooled (13) & measured & $-15.3$ [$-23.6$, $-7.4$] & $-70.7$ [$-100.4$, $-41.7$] & $+0.1$ [$-1.3$, $1.6$] \\
 & gain 0.891 (core) & $-8.2$ [$-9.9$, $-6.5$] & $-42.0$ [$-49.3$, $-34.9$] & $-9.9$ [$-13.0$, $-6.8$] \\
\bottomrule
\end{tabular}
\end{table}
```

- **Caveats:**
  - The no-deficit row's wrist CI (−2.8, 1.0) and lean CI (−0.3, 0.2) are from `paper_stats.csv`.
  - The left no-deficit lean is +0.15 (0.1478), with CI [0.01, 0.28], shown as +0.1 [0.0, 0.3].
  - The other borderline cells were checked unrounded: left core shoulder CI lower bound −10.845
    (→ −10.8) and lean CI upper bound −4.249 (→ −4.2).
  - The pooled cohort includes the seven development patients. The caption or text should repeat that
    it is not independent evidence.
- **Dynamic results in a table?** Not recommended: the one-paragraph form in P-3 carries them. A table
  would add a fourth table for a check that mainly verifies the implementation.

---

## P-5. Pick elbow: the claim is wider than its evidence (E5, VERIFIED ERROR)

- **Location:**
  - results.tex:42–46 (PDF l.425–427), §3.2 The healthy model;
  - discussion.tex:110–112 (PDF l.701–702), §4.3 "Pick tests little".
- **Before (Results):**
  > the elbow error is geometric: the model's shoulder lies 45--72~mm further back than measured, and with
  > the trunk held at the measured angles the elbow matches (Additional file~2, §15).
- **After (Results):**
  > the elbow error is at least partly geometric: the model's shoulder lies further back than measured
  > (45--72~mm on average in the three model--cohort configurations; per subject 5--78~mm for the healthy
  > model on the healthy subjects and up to 111~mm on the patients). With the trunk held at the measured
  > angles, which are changes from rest and so are applied as if each subject sat upright at rest, the
  > elbow matched in one of the two patient trials tested (71.6 vs 71.4$^\circ$) and fell 5.9$^\circ$
  > short in the other; the one healthy trial tested had no feasible solution (Additional file~2, §15).
- **Before (Discussion):** "(the model's shoulder sits 4--7~cm too far back because …"
- **After (Discussion):** "(the model's shoulder sits on average 4.5--7~cm, in single subjects up to 11~cm,
  too far back because …"
- **Evidence:**
  - `output/diagnostics/pick_fixed_trunk_solves.csv`: S13_12_1 71.6 vs 71.4; S16_12_1 64.7 vs 70.6;
    01_12_1 0/6 starts feasible;
  - `pick_elbow_geometry.csv`: posterior shoulder offset `sh_pred_y − sh_meas_y` at Pick, subject means:
    45.5 mm (healthy model, healthy subjects; per subject 4.9–77.8), 71.5 (healthy model, patients;
    42.5–104.7), 64.9 (stroke model, patients; −3.3–111.4).
  - *Corrected in Phase 7:* an earlier version of this entry gave "17–100 mm across subjects", which no
    measure in the file reproduces.
  - Independently confirmed (Phase 7, B1). The verifier added the trunk-reference point now in the After
    text: the paper says the measured trunk angles are changes from rest, so imposing them on the model's
    absolute trunk assumes an upright rest posture.
- **Better still:** run the fixed-trunk test on every healthy subject's first trial. The fact that the
  one healthy test failed is itself a finding.

---

## P-6. Demographics (R7)

- **Location:** methods.tex:16–19 (PDF l.155–159), §2.1 Data.
- **Why:**
  - The healthy cohort's age and sex are not reported anywhere. JNER reviewers will ask for them, and
    the patients' ages (36.7–67.2) invite the comparison.
  - All seven right-arm patients were tested on their dominant arm (patient file; `notes/decision.md`
    §10 "All right-dominant"). The paper states dominance for the left-arm patients ("five of the six …
    non-dominant") but not for the right.
- **Before:**
  > (4 men, 3 women, aged 36.7--67.2 years, 2.3--8.5 years after stroke, from the same file; 18 trials) and
  > 18 healthy adults (52 trials).
- **After:**
  > (4 men, 3 women, aged 36.7--67.2 years, 2.3--8.5 years after stroke, all tested on their dominant arm,
  > from the same file; 18 trials) and 18 healthy adults ([age range and sex: authors to add from the
  > dataset]; 52 trials).
- **Not invented here:** the healthy subjects' age and sex were not found in the files read for this
  review.

---

## P-7. Labelling sensitivity: unreproducible number (L11, formerly E7; LIKELY ISSUE)

- **Phase 7:** downgraded from VERIFIED ERROR. The independent verifier confirmed that no file in
  `output/` supports the 1.7°. The 1.5° below rests on this review's own definition of the shift.

- **Location:** results.tex:116–118 (PDF l.493–495), §3.3 replication paragraph.
- **Before:**
  > moving Drink to the frame of peak wrist height changed shoulder elevation by a median of 0.0$^\circ$ in
  > every group (at most 1.7$^\circ$ in the left arms).
- **After:**
  > moving Drink to the frame of peak wrist height between Pick and Place changed a trial's shoulder
  > elevation by a median of at most 0.1$^\circ$ in every group (at most 1.5$^\circ$ in the left arms; up to
  > 6.6$^\circ$ in one right-arm healthy trial whose label lay 0.7~s from the peak) and moved the stroke
  > $-$ healthy difference from $-18.8$ to $-19.0^\circ$ (right arms) and from $-11.1$ to $-11.3^\circ$
  > (left arms).
- **Evidence:** `review_r3/scripts/label_sensitivity.py`:
  - group medians 0.00 / +0.03 / +0.13 / 0.00°;
  - maxima 6.59 (12_12_3, offset −141 frames) / 0.80 / 1.46 / 0.42°;
  - differences −18.83 → −18.97 and −11.14 → −11.31.
- **To commit:** the script, as `analysis/label_sensitivity.py`. If the authors' own definition differs
  (window, or peak search range), keep their numbers but commit the script that produces them. No
  committed code or table reproduces "1.7°".

---

## P-8. Synergy-gain interval: say the response is not monotonic (L8)

- **Location:** results.tex:80–84 (PDF l.457–461).
- **Before:**
  > Over the gains that reproduce the ends of Dewald and Beer's interval (0.807 and 0.985), the stroke
  > $-$ healthy shoulder difference ranged from $-6.3$ to $-7.4^\circ$, the hand's from $-40$ to $-51$~mm
  > and the lateral lean from $-9.9$ to $-14.6^\circ$ (Additional file~3).
- **After:**
  > At the gains that reproduce the ends of Dewald and Beer's interval (0.807 and 0.985), the stroke $-$
  > healthy shoulder difference was $-7.2$ and $-6.3^\circ$ (core $-7.4^\circ$: the shoulder's response to
  > the gain is not monotonic), the hand's $-40$ and $-51$~mm and the lateral lean $-9.9$ and
  > $-14.6^\circ$ (Additional file~3).
- **Evidence:** `synergy_gain_uncertainty.csv`: −7.155 / −7.428 / −6.264; −39.65 / −46.63 / −50.68;
  −9.868 / −12.340 / −14.647. Across 0.430 → 0.807 → 0.891 → 0.985 the shoulder goes −3.1 → −7.2 →
  −7.4 → −6.3.
- Independently flagged by the verifier (Phase 7, A1): at the two end gains the shoulder difference is
  −7.15 and −6.26°, so the −7.4 in the current range is the core gain's value.

---

## P-9. Passive triceps: disclose the shoulder-rotation load at the sip (L1 + L9; M4b)

- **Location:**
  - results.tex:132–134 (PDF l.507–509), §3.3 "Sensitivity to the passive triceps";
  - discussion.tex:52–58 (PDF l.644–649), explanation (iii).
- **Why:**
  - The paper defends MyoArm's passive triceps by its elbow component only ("within about 30%", one
    subject).
  - At the predicted sip posture, the long head's passive moment about shoulder rotation is 8.0 N m in
    the healthy model (healthy subjects) and 9.2 N m in the stroke model; all passive tissue gives 9.2
    and 10.5 N m.
  - At the measured sip posture of the same trials it is 2.3 N m (healthy). The model rotates the
    shoulder 21° more than measured (healthy-model bias +21.2°, RMS 25.2°, Fig. 2; not mentioned in the
    text).
  - Halving the triceps' passive force removes most of the lean. A referee will connect these.
- **Insert after** "…which the weakened elbow flexors must hold." (Results):
  > The long head of triceps also loads shoulder rotation: at the predicted sip posture its passive
  > moment about shoulder rotation is 8.0~N\,m in the healthy model and 9.2~N\,m in the stroke model
  > (all passive tissue 9.2 and 10.5~N\,m), against 2.3~N\,m at the healthy subjects' measured sip
  > posture, because the model rotates the shoulder 21$^\circ$ further than measured (Fig.~\ref{fig:healthy}).
- **Discussion (iii), before:**
  > independent measurements \citep{kodek2003} put it within about 30\% of a healthy subject's at the
  > sip's shoulder elevation, so a large error there is unlikely;
- **After:**
  > independent measurements in one subject \citep{kodek2003} put its elbow moment within about 30\% of
  > that subject's at the sip's shoulder elevation, so a large error in the elbow moment is unlikely there;
  > its moment about shoulder rotation at the sip (8--9~N\,m, from MyoArm's routing of the long head;
  > see below) has no such check, and the model's 21$^\circ$ excess shoulder rotation at the sip
  > enlarges it;
- **Evidence:** `output/diagnostics/passive_task_postures.csv`, phase drink, subject means:
  - TRIlong_shoulder_rot_Nm: pred −7.99 (healthy model, healthy subjects), −9.17 (stroke model);
    meas −2.28 (healthy);
  - shoulder_rot_passive_Nm: −9.17 and −10.54;
  - `full_model.csv`: healthy Drink shoulder_rot bias +21.2°, RMS 25.2°.
- **Requested analysis (M4b):** a sensitivity with TRIlong's rotation moment arm reduced to MoBL-ARMS
  values. It is the targeted test; halving all triceps passive force is not.

---

## P-10. Ellis 2017: disclose the support variants and the no-synergy control (L2)

- **Location:**
  - methods.tex:213–219 (PDF l.335–340), §2.6 "Against arm-support studies";
  - results.tex:163–171 (PDF l.537–544), §3.5.
- **Why:**
  - The analysis script (`bench_validation_ellis2017.py`) states that "every alternative is run and
    reported".
  - The paper reports one support variant (`elv_only`). The script itself calls the other (`full_arm`)
    the protocol's reading, "weight carried by the robot", and that variant is infeasible.
- **Insert in Methods, after the sentence ending "…ratios to the unloaded value are compared.":**
  > The load was applied as an abduction torque the muscles must supply about shoulder elevation, with
  > gravity about the other arm coordinates carried by the muscles. A second reading, in which the robot
  > carries the arm's weight about every arm coordinate, and a locked rather than held wrist were also
  > run (Additional file~3).
- **Insert in Results, after "…and cannot reach the higher loads.":**
  > With the arm's weight carried about every coordinate the model had no equilibrium at the protocol's
  > elbow angle even unloaded (equilibrium residual 1.65~N\,m) and none above 0\% load at 70$^\circ$.
  > Locking the wrist changed no feasibility but made the rise less steep (biceps 1.51 times unloaded at
  > 110$^\circ$, and 1.53 and 2.52 at 70$^\circ$). Without the synergy the biceps drive fell from 0.12 to 0
  > under load while brachioradialis stayed near 0.57, so the rise in biceps drive is the synergy's.
- **Evidence:** `output/bench/validation/ellis2017_fixed_posture.csv`:
  - linear/held/110: `elv_only` feasible at 0 and 12.5% (residual 0.0004), not from 25% (1.15);
  - `full_arm` residual 1.648 at 0%;
  - 70° `full_arm`: 0.0003 at 0%, 0.019 at 12.5%;
  - locked wrist: the same feasibility in all 12 combinations of elbow, form and support; biceps ratios
    0.4185/0.2777 = 1.51 at 110°, 0.2441/0.1590 = 1.53 and 0.4009/0.1590 = 2.52 at 70° (held: 1.55, 1.85,
    3.46; patients 1.29 and 2.14). Independently confirmed (Phase 7, B4);
  - form none/110: biceps 0.117 → 0 from 12.5%, brachioradialis 0.568–0.577.

---

## P-11. Healthy subject 23 in the dynamic check (L3)

Merged into P-3.

---

## P-12. Define the co-contraction measure (L6)

- **Location:** methods.tex:161–168 (PDF l.283–290); results.tex EMG paragraph.
- **Before:**
  > $k_\text{cc}=0.25$ is the value at which the healthy model's median triceps/biceps activity ratio
  > over the healthy subjects equals the median measured in their drinking EMG (0.25, 14 subjects …).
- **After:**
  > $k_\text{cc}=0.25$ is the value at which the healthy model's median co-contraction gain over the
  > healthy subjects equals the median measured in their drinking EMG (0.25, 14 subjects …); the gain is
  > the least-squares slope through the origin of triceps on biceps activity, over the samples of the
  > whole drinking recording in the EMG and over the Pick and Drink solves in the model.
- **Also state the limitation:** the model's slope rests on two postures per trial, the EMG's on the
  whole recording.
- **Evidence:**
  - `analysis/cocontraction_emg.py` docstring (EMG gain);
  - `controller/calibrate.cocontraction_gains` (model: slope over phases).

---

## P-13. State that the outer problem is non-smooth at the optimum (M5)

- **Location:** methods.tex:112–113 (PDF l.234–235).
- **Before:**
  > The gradient of $J^*$ follows from the envelope theorem and was checked against finite differences.
- **After:**
  > The gradient of $J^*$ follows from the envelope theorem and was checked against finite differences
  > at generic postures. $J^*$ is only piecewise smooth: an actuator turns on only when its marginal
  > benefit exceeds its reserve cost at zero activation, and at the Drink solutions checked both trunk
  > actuators of a pair were off, so the optimum lies on a kink (one-sided derivatives in trunk flexion
  > $-7.0$ and $+6.9$ per radian in a patient trial). SLSQP's termination there is not a certificate of
  > optimality; [certification method: authors to add, e.g.\ re-solving with a smoothed reserve term or
  > random feasible perturbations].
- **Evidence:**
  - `review_r3/scripts/check_inner_math.py` and `check_inner_math2.py`: one-sided slopes stable from
    h = 1e-6 to 1e-4;
  - `check_kink_trunk.py`: activations and thresholds at x*.
- **Requested:** the certification itself (`scientific_review.md` M5).

---

## P-14. Report a second interval for the primary gap (R1)

- **Location:** results.tex:59 (PDF l.437).
- **Before:** "(gap 11.4 [0.8, 21.8]$^\circ$)"
- **After:** "(gap 11.4 [0.8, 21.8]$^\circ$; Welch $t$ interval on the subjects' gaps [$-1.3$, $24.1$]$^\circ$)".
  Also add one sentence in Methods: the percentile interval only just excludes zero and is stable
  across bootstrap seeds (lower bound 0.5–1.3° over 200 seeds).
- **Why:** the main inferential claim ("the size was not reproduced") rests on an interval that excludes
  zero by 0.8°. A referee will ask how method-dependent it is.

---

## P-15. Table S1: record the cohort exclusion (R8, E10)

- **Location:** supplement_S1_history.tex, Table S1 (new first row).
- **Why:** git shows that the exclusion of S5 and S14 (commit `cdad1b4`, 2026-11-19 08:33) came 8 hours
  after a stroke − healthy EMG comparison that included them (commit `503b2f0`, 00:23: co-contraction
  gain 0.25 vs 0.64, p = 0.015). The Methods' "excluded before any analysis" was corrected on the branch
  to "before any model was compared with the patients" (E10). Table S1 should record the choice like
  the others.
- **Add:**
  > 2026-11-19 & Two patients with childhood or perinatal stroke (S5, S14) excluded (§10) & A developing
  > brain reorganises differently from an adult's & measured EMG only (co-contraction) \\

---

## P-16. Ellis 2007 strength ratio: give the range

- **Location:** discussion.tex:88–89 (PDF l.678–679).
- **Before:** "… in an earlier cohort of the same laboratory (0.63)"
- **After:** "… in an earlier cohort of the same laboratory (0.53--0.66 across their four arm positions)"
- **Evidence:** `pdfs/2.pdf`, extension/flexion torques: position 4 is 20.5/32.6 = 0.63, and positions
  1–3 are 0.53–0.66. "About half" still holds (0.29/0.53 = 0.55; 0.29/0.66 = 0.44).

---

## P-17. Head bias: mention the unexplained residual (L7)

- **Location:** discussion.tex:64–66 (PDF l.657–659).
- **After** "…together contribute about 1~mm,": insert "a residual of $+9.5$~mm (SD 48.5~mm across subjects)
  is not attributed by the decomposition,"
- **Evidence:** `sip_hand_height_terms.csv`: −24.3 = −35.1 + 1.4 + 9.5.

---

## P-18. Murray 2000: "within one standard deviation" cannot be checked (S1)

- **Location:** discussion.tex:93 (PDF l.683).
- **The problem:** `elbow_moment_arms.csv` has Murray's means but not their SDs, and the paper is not in
  `pdfs/`.
- **Fix:** cite the table or figure used, or write "close to cadaver data … except biceps (shorter) and
  brachioradialis (longer at its peak)".

---

## P-19. Say how the glenohumeral centre was found (S3)

- **Location:** methods.tex:36 (PDF l.175).
- **After** "(segment lengths from the glenohumeral centre,": insert "estimated functionally (SCoRE)
  between the upper-arm and acromion marker clusters and pooled over each subject's trials (Additional
  file~2, §5),"
- **Citation:** the authors should add the SCoRE reference after checking it. It was not added here.

---

## P-20. Prange et al. details that the abstract does not support

- **Location:** results.tex:176–178 (PDF l.550–551); discussion.tex:78–79.
- **The claims:** "(patients a median of 3.5 months after stroke)" and "their patients' triceps did not
  change".
- **What the abstract says:** "Eight patients with mild hemiparesis" and "decreased from 25% to 50% …
  in 5 out of 6 muscles". It gives no time since stroke and does not name the unchanged muscle.
- **Fix:** check both against the full text. If time since stroke is about 3.5 months, the cohort is
  subacute, and the comparison with a chronic-stroke model should say so.

---

## P-21. Yoshida 2023 passive torque

- **Location:** discussion.tex:102 (PDF l.694).
- **The discrepancy:** the paper says 3.7–4.3 N m; the decision log says 3.8–4.3 N m. The English abstract
  has no values.
- **Fix:** check the Japanese full text, and correct whichever is wrong.

---

## P-22. Healthy model's Dewald score of 0.00 (R4)

- **Location:** methods.tex:157 (PDF l.277).
- **Before:** "The healthy model has no synergy and scores 0.00 on the same test,"
- **After:** "The healthy model has no synergy and scores 0.00 on the same test by construction (the test
  commands only the abductors),"
- **Why:** this makes clear that the "total vs excess" contrast is a modelling choice, not a
  measurement.

---

## P-23. Commit the review's verification scripts into the repository

Commit these scripts, so that the typed tables cannot drift:
- `review_r3/scripts/make_stats_tables.py`:
  - it regenerates and diffs the rows of Tables 2, S2 and S3 against `paper_stats.csv` (0 mismatches);
  - `--write DIR` emits the row files;
  - `\input` those row files in the tables;
- `review_r3/scripts/label_sensitivity.py`: see P-7.

---

## P-24. EMG pattern: report the Drink-only ratios (L12; added in Phase 7)

- **Location:** results.tex:156–160 (PDF l.530–534), §3.4 Muscle activity.
- **Why:**
  - The model's ratios average the Pick and Drink solves. The Methods now say so (applied: a description
    of the code).
  - Pick dominates the average, because the healthy model's drive at Pick is near zero.
  - The Results themselves say that Pick differences should not be read as model predictions (results.tex:78).
  - With Drink alone, one of the stated agreements (the model ratio exceeds the EMG ratio in every
    channel) no longer holds.
- **Insert after "…the latter two with a near-zero healthy-model denominator.":**
  > These ratios average the Pick and Drink solves; at Drink alone they are smaller (biceps 4.2, triceps
  > 3.4, brachioradialis 5.5, finger muscles 6.2--7.1), pronator teres has no healthy-model drive, and the
  > triceps ratio falls just below the EMG's 3.6 (rank correlation $\rho=0.36$, $p=0.43$).
- **Evidence:**
  - Source: `output/posture/full_model.csv`, `pred_a_*` columns, with the row filter of
    `analysis/emg_pattern.modelled`.
  - With `phase == "drink"`:
    - biceps 4.222, triceps 3.382, brachioradialis 5.532;
    - flexor digitorum superficialis 7.064, extensor digitorum 6.186;
    - clavicular deltoid 0.595;
    - 7 defined channels, 6 with the EMG's sign, 5 larger than the EMG;
    - ρ = 0.36 (p 0.43).
  - Without the phase filter, the same code reproduces `emg_pattern_model_vs_emg.csv` exactly: 6.7143,
    7.6236 and 6.6467; ρ 0.43.
- **Alternative:**
  - If the authors prefer Drink alone as the primary comparison (it is the instant the paper treats as a
    prediction), the Results sentence becomes "same sign in six of the seven channels with a defined
    model ratio … larger in five of the six".
  - Fig. 6 then changes. This needs a phase filter in `emg_pattern.py` and a rerun (seconds).
