# Review of paper/v2, round 2 (2026-12-18): JNER, demanding reviewer

Scope: `paper/v2/*.tex`, `tables/`, Fig 1, Supplement S1–S3, `notes/decision.md` (D§n), the code
behind the methods, and the new left-arm replication (`analysis/left_replication.py`,
`output/posture/left_replication*.csv`). Points resolved in `notes/review_paper_v2.md` are not
repeated unless the fix does not hold in the text. Line numbers are file lines in `paper/v2/*.tex`.
Every number marked (computed) comes from a check run for this review on the committed outputs
(scripts in the session scratchpad; nothing in the repository was changed).

## Summary recommendation

**Major revision.** The round-1 fixes mostly hold. The new replication is useful and honestly
reported, but the paper overstates it in four ways:
- The sign criterion cannot fail for the shoulder: the no-deficit model already gives −3.6°.
- The left-arm measured effect is confounded with arm side and mirroring. The only data that could
  test this, the two left-handed healthy subjects, show an 11° offset of the same size as the effect.
  The paper does not report it.
- "Pre-registered" claims more than an unpushed local git commit can support.
- The replication contradicts the paper's headline "direction, not size". Left-arm gap
  2.1 [−4.0, 8.6]°; pooled gap 7.1 [−0.3, 15.2]°. Neither interval excludes zero.

Separately, three methods descriptions do not match the code: the co-contraction direction, the
muscle groups, and the synergy targets. The stroke synergy gain is also calibrated against a test
that the healthy model, by construction, fails. Counts: **MAJOR 9 · MINOR 22**.

---

## MAJOR

**M1. The replication criterion cannot fail for the primary measure, and it tests the patients, not
the model.**
*Problem.* D§17 (5) counts the replication as support if the model's Drink shoulder and
wrist-height differences have the measured sign (results.tex:88–90). The model is deterministic.
The deficits that lowered the right-arm shoulder are unchanged, so a negative model difference was
nearly certain. In fact the **no-deficit** model already gives −3.6 [−5.6, −1.3]° for these patients
(`left_replication_stats.csv`, `diff_nodeficit`). A healthy model therefore passes the shoulder half
of the criterion. Only the wrist half needs the deficits (no-deficit +2.0 mm). In practice the
criterion tested whether the left-arm *patients* show a lower shoulder and hand. That is a
replication of the measurement, not a test of the model.
*Evidence.* `output/posture/left_replication_stats.csv` row drink/shoulder_elv: diff_nodeficit
−3.61, diff_model −9.07, diff_meas −11.15.
*Why it matters.* The abstract (:17–19) and discussion (:130–133) present the criterion as evidence
for the model.
*Fix.*
- Say plainly that the criterion was weak, and why.
- Report the deficit increment against the impairment-attributable measured difference:
  - model: stroke − no-deficit = −5.5°;
  - measured: measured − no-deficit = −7.5°.
- Note that this comparison was not pre-specified.
- Report the left-arm gap with its CI (see M3).
- Do not call the met criterion "support for the model". Describe it as consistent with the model.

**M2. The two left-handed healthy subjects show an offset as large as the patients' effect. The
paper does not report it, and decision.md misdescribes them.**
*Problem.* The only left-arm healthy data are subjects 02 and 10. Both are left-handed and tested on
their dominant arm (D:17; methods.tex:10). Their measured Drink shoulder elevations are 52.1° and
68.0° (`left_replication_healthy_check.csv`). Their mean, 60.1°, is **11.3° below** the 18 right-arm
healthy subjects (71.4°). The left-arm patients sit 11.1° below. Wrist height: 46.5 and 115.4 mm,
mean 81 vs 105 mm (−24 mm). With n = 2 and a healthy SD of 12.5° (computed), this proves nothing
either way. But it means the data cannot exclude an offset from arm side, mirroring or session of the
same size as the effect.

The left-arm group also differs from the right-arm healthy group in other ways:
- **Body size:** upper-arm scale 0.964 vs 1.020 (computed from the `ik_report.csv` files). This is
  what produces the no-deficit −3.6°.
- **Marker RMS:** 3.8–3.9 mm vs 5.2 mm, which suggests a different session or marker set.
- **Table geometry:** Pick wrist 20 mm higher relative to the shoulder.

D§17 row 3 (5) says the left arm is non-dominant "in both left-arm healthy subjects". That
contradicts D:17, which calls 02 and 10 left-handed and tested on the dominant arm.
*Why it matters.* Results.tex:98–99 names only handedness as the confound. The 02/10 data show that
side and mirroring cannot be separated from impairment.
*Fix.*
- Report the 02/10 check in the results (measured and model, both measures).
- State that it cannot rule out a side or mirroring offset of about 11°.
- Name the confound "arm side, dominance and mirroring", not dominance alone.
- Correct D§17.
- Report the left cohort's segment scales and Pick geometry next to the right cohort's.

**M3. The replication contradicts the headline "direction, not size". The text keeps the
right-arm-only claim.**
*Problem.*
- Abstract :27–28: "reproduce the direction, not the size, of the patients' lower shoulder and hand".
- Conclusion :140 and discussion :10: "less than half of the measured shoulder drop".
- Intro contributions (:97–98): the same claim.

On the left arms the shoulder gap is +2.1 [−4.0, 8.6]° (model −9.1 vs measured −11.1). Pooled over
13 patients it is +7.1 [−0.3, 15.2]°, with the model at 54% of the measured value. Neither interval
excludes zero. Only the 7 development patients give a gap that excludes zero (11.4 [0.8, 21.8]).
The right-arm −18.8° was chosen as the primary measure because it was the largest difference
(methods.tex:162–163), so it is expected to overestimate the true effect (winner's curse). The
replication's smaller −11.1° is consistent with that.
*Fix.*
- Report the left and pooled gaps.
- Restate the size claim per cohort, e.g. "less than half in the development cohort; within the
  replication cohort's interval; 54% pooled".
- Note that selecting the primary measure for its size inflates the development effect.

**M4. "Pre-registered" overstates what was done.**
*Problem.* The plan is commit e4e333d (2026-12-17 23:37) in a local repository with **no remote**
(`git remote -v` is empty). Processing (411a760) followed 17 minutes later. Nothing timestamps the
plan independently, and it is not public. Further:
- **"Before any of them was examined" (results.tex:87) is not literally true.** The 2026-11-18
  stage-1 audit read every left-arm trial (`output/audit/anatomical_labels.csv` lists S7_12_*,
  S20_12_*). The EMG of S20 and S21 was inspected (D§10, gain problem). Neither involves outcome
  kinematics, but the sentence should be accurate.
- **The plan did not fix the following:**
  - the numeric IK acceptance threshold, set in row 2 (D§17) after the IK had run, with an
    alternative threshold discussed ("Against the provisional right-arm maxima … S8_12_1 would
    pass");
  - the switch to a Monte-Carlo permutation for the pooled table;
  - the healthy-left check;
  - which secondary measures would be reported.
*Fix.* Replace "pre-registered" (abstract :17, results, discussion :130, D§17 title) with "analysis
plan fixed in advance and time-stamped in the project's version control (commit e4e333d) before the
left-arm kinematics were processed". Better still, push the repository, or deposit the plan on
OSF/Zenodo with the release, and cite the hash. List what the plan did not fix.

**M5. Labelling: the protocol differs between the groups being compared, and the robustness check
that would clear it is not reported.**
*Problem.*
- The 52 healthy and 18 stroke right-arm labels came from an unknown earlier procedure ("old
  `phase_selector.py`, not in the repository … no written rule", `docs/LEFT_ARM_LABELLING.md`).
- The 18 left-arm patient labels were set on 2026-12-18 by an author, in a new tool (`viz/label_tool.py`).
  The tool shows wrist height, an outcome, and the trial name, which reveals the group. The labeller
  knew the right-arm result.
- In the replication contrast the two groups were therefore labelled by different people and tools.
- The Pick label also sets the rest window. That window calibrates the marker sites, defines the
  trunk zero and sets the chair frame (`drinking.trial_tasks`, `rest = A.iloc[:labels[0]]`).
Methods.tex:18–19 says only "labelled by hand".
*Evidence that it is probably harmless (computed).* At the Drink label, measured shoulder elevation
differs from its value at the wrist-height peak by a median of 0.0° in all four groups. The largest
difference is 1.5° (healthy 02_12_3). The Drink label sits at 100% of the wrist rise in every left
trial. The label-to-peak offset in left patients (median +1 frame) is similar to right patients
(+2.5).
*Fix.* State who labelled which trials, with which tool, and that the labeller was not blind to
group. Add this sensitivity: outcome at the label vs at the wrist-height peak, or ±10 frames. Note
that the Pick label also defines the rest reference.

**M6. Methods text and code disagree on the couplings.**
(a) **Co-contraction direction.** methods.tex:144–145: "Drive to the elbow flexors adds k of it to
the extensors **and vice versa**." The code is one-way: `impairment/cocontraction.py:9–12`
("Directional: (elbow_flexor, elbow_extensor) means flexor drive recruits the extensors, not the
reverse"). `drinking.DEFICITS` sets only that pair. The amount added is k times the **mean** drive
of the flexor group (`coupling_matrix`, `k/len(src)`), not k times each muscle's drive.

(b) **Muscle groups.** Methods.tex:136 says "MyoSuite's muscle groups". The groups are computed by
`weakness.muscle_groups`, which assigns each muscle to the action with its largest posture-averaged
moment arm. On the reference model (computed):
- elbow_flexor = BIClong, BRA, BRD, **PT**;
- elbow_extensor = TRIlat, TRImed, ANC;
- **TRIlong is a shoulder external rotator**, and BICshort a shoulder adductor.

The co-contraction therefore never drives TRIlong, and its source excludes BICshort. The synergy
adds both biceps heads by name (`synergy.py:55–59`), and that part is stated.

(c) **Synergy targets.** Methods lists elbow flexors, supinator and wrist and finger flexors. They
also include pronator teres (part of elbow_flexor) and palmaris longus. Pronator teres is one of the
two channels with the absurd ratios (22×), so it should be named.

*Why it matters.* A reader cannot reproduce the model from the text. TRIlong's group also shows why
the Ellis failure traces to it (discussion :80–86).
*Fix.* Describe the coupling as one-way and mean-based. Describe the group assignment rule and give
a supplementary table of muscle → group → weakness factor (the per-muscle table promised in round 1,
m9, is still missing).

**M7. The synergy gain is calibrated to Dewald's paretic total, but the healthy model fails the
controls' value of the same test.**
*Problem.* Methods.tex:140–143: k = 0.891 reproduces Dewald's paretic secondary elbow flexion, 0.85,
"controls 0.44". In the same test the controls produce 0.44 (D:275). D:255 originally modelled a
normal healthy synergy (k 0.459 → 0.44), which made the stroke **excess** 0.43. On 2026-11-30 the
healthy synergy was removed, with the patient comparison visible (S1 row 6), on the basis of Ellis
2007's controls. The stroke total was kept at 0.85. The healthy model now gives far less than 0.44 in
the calibration test. The modelled stroke − healthy coupling is therefore about twice Dewald's
measured stroke − control contrast. The synergy-gain uncertainty analysis (0.702–1.000) covers
sampling error of the paretic mean only, not this structural choice. A gain matching the 0.41 excess
is well below 0.702.
*Fix.*
- Report the healthy model's value in Dewald's test.
- Justify reproducing the paretic total rather than the excess over controls.
- Run the stroke model with the excess-matched gain as a sensitivity (shoulder, wrist, lean at
  Drink). Its result may change the shoulder conclusion, so it belongs in the results, not a footnote.

**M8. The replication's methods are missing from Methods, and its results are reported
selectively.**
*Problem.*
- **Not in Methods.** methods.tex:11 still says "we used right arms only". The mirroring (lab X
  negated; chest-plate names CS_1↔CS_4 and CS_2↔CS_3 swapped), the acceptance rule, the left cohort,
  the labelling and the statistics appear only in one results paragraph or in D§17.
- **No left-cohort demographics.** FMA 14–20/20 (mean 17.5; S20 scores 14, below the right cohort's
  range), age 38.4–67.6 y, 3.4–10.1 y since stroke (D§17 row 2).
- **No left-arm IK validation.** Table 1 lacks it, and the poor IK–stage-3 shoulder agreement in S9
  (r 0.49–0.70) is not mentioned.
- **Selective outcomes.** The text gives MWU p = 0.022 but omits:
  - the permutation p (0.045);
  - Holm (0.247);
  - the model's elbow error: +3.5° where patients extend −3.8 [−6.9, −0.9]° (gap 7.3 [4.0, 10.9]);
  - a measured plane-of-elevation difference, −12.0° (p 0.040), which the model reproduces in
    direction (−5.9°).

  The text says the wrist "moved forward and laterally" (results.tex:97–98). Neither is significant
  on the left arms (p 0.10, 0.28).
*Fix.*
- Add a Methods subsection for the replication.
- Add a supplementary table of all 12 measures × 2 phases for the left cohort and the pooled cohort,
  in the S2/S3 format.
- Add a left-arm column to Table 1.
- Give all three p values for the replication's primary.

**M9. The pooled analysis is presented as evidence but reuses the development cohort.**
*Problem.* Results.tex:99–101 and the abstract imply that the pooled 13-patient result
(p = 0.003) adds evidence. Seven of the 13 patients are the development cohort, with which the
model's structure was chosen (S1). The 18 healthy subjects are reused throughout and are also the
model's calibration set. The pooled permutation p is Monte-Carlo (200 000 draws; D§17 row 3 (3)),
while methods.tex:168 says "exact".
*Fix.* Label the pooled result as descriptive and not independent. State that only the patient side
of the replication is new. Correct the "exact" wording for the pooled table.

---

## MINOR

**m1. The primary-test wording.** results.tex:25–26 justifies the primary test by the exact
permutation p (0.003). The pre-specified test in methods.tex:159 is Mann–Whitney (0.009). Report the
pre-specified test first and the permutation test as a check.

**m2. The rest window includes the reach.** "Rest frames before Pick" (methods.tex:38–39) are all
frames before Pick, including the whole reach and any pause. Computed: the mean forward trunk angle
over [0, Pick) differs from the first 60 frames by a median of 0.5° (healthy) and 1.5° (stroke), up to
5°. The healthy–stroke difference in this contamination (about 0.7° forward on the right arms) is
half the reported Pick trunk-forward difference (+1.3°, p 0.012). Define rest as the still period
(e.g. wrist speed below a threshold) or report the sensitivity.

**m3. The M10 fix is incomplete.**
- results.tex:44–46: "with the trunk held at the measured angles the elbow matches".
- discussion.tex:91–92: "because the cost leans the trunk back".

Both use the measured trunk angles as absolute, which methods.tex:39–41 says is impossible. State the
assumption (rest = upright) or remove the claims.

**m4. The 63 muscles are fitted from 8 equations.** methods.tex:131–134 do not say that the problem
is regularised toward the mean ratio (`strength.fit_strength`). Wrist and hand muscles, which Dewald
did not test, get about the mean ratio by assumption. The paretic/**non-paretic** ratios are applied
to a healthy model, although the code comment says the non-paretic arm is about 15% weaker than
healthy (`strength.py:51–53`). That understates the weakness. State both.

**m5. Measured values are averaged over ±5 frames (±25 ms) around the label**
(`drinking.HALF`). This is not in Methods.

**m6. [CHECK] markers print in the PDF.**
- intro.tex:33, :55, :58 (bold);
- methods.tex:64: "McGill's paper not read". A citation to an unread paper must be fixed or removed
  before submission.
- The novelty claim (intro :56–58) is still flagged as unverified.

**m7. Fig 1** says "right arm", "18 healthy, 7 chronic stroke" and "surface EMG, 10 channels". 12
channels were recorded and 10 used (methods.tex:20, :24). The figure shows neither the replication nor
the dynamic environment.

**m8. The intro omits the replication.** The contributions list and section map (intro.tex:84–124)
mention neither the replication nor the dynamic results section.

**m9. Placement.** The replication is interpreted under "Future work" (discussion.tex:130–133). Move
it to "What the model gets right" and Limitations.

**m10. The "same errors" replicate almost by construction.** "Repeated the same errors … properties
of the model rather than of the seven right-arm patients" (abstract :19; discussion :131–132). A
deterministic model with the same deficits will produce the lean for any targets. The non-trivial
replicated finding is that the *patients* again do not lean (+0.1°). Say that.

**m11. Per-patient tracking is weak; say so.** Across the 6 left patients the model–measured
Spearman ρ is 0.60 for shoulder elevation and 0.09 for wrist height (right arms: 0.43, 0.54;
computed). The model gives every patient the same impairment, so it makes only group-level
predictions. State this, and say that patient-specific severity is outside the model.

**m12. The left IK RMS is lower** (3.8/3.9 mm vs 5.2/4.4 mm) with all 30 trials accepted. Explain it
(session, marker set) or report it as a difference between cohorts.

**m13. The saturating synergy has no results.** Methods.tex:143 introduces it, and discussion.tex:36–38
draws three conclusions from it ("removes the lean but leaves the hand high, cannot hold the sip"),
but the results give no numbers. Notation also changes from $C_\text{syn}$ to $K$. Add the numbers or
cut the claims.

**m14. The Ellis "17 → 29%" and "32%"** (discussion.tex:85–86) are continuous load limits that never
appear in Results, which reports only the protocol steps (12.5%, 25%). Explain how they were
obtained.

**m15. Agreement wording.** results.tex:12 says "r 1.00 for elbow and trunk". Stroke trunk lateral
lean is 0.98 (min 0.93) in Table 1.

**m16. "Largest significant measured difference"** (methods.tex:163; S1 row 1). Degrees and
millimetres cannot be ranked, and wrist height is now the more significant (0.002 vs 0.009). Say
"largest angular difference at that time".

**m17. Fig 4 caption** (results.tex:221–225) gives only percentile CIs and Mann–Whitney. Point to
Table S3 for BCa and permutation, and state "uncorrected, exploratory" in the caption itself.

**m18. Table 2 / S2** still lack the measured stroke-group mean column. Readers must back-compute
52.5° from 71.4 − 18.8.

**m19. Abstract Methods** describes only the right-arm cohort, then reports the left-arm replication
in Results. Add one sentence on the left-arm cohort and the mirroring.

**m20. Data availability.** No repository URL or DOI is given (main.tex:36–38). For the
pre-specification claims (D§11d, D§17) to mean anything, the git history must be released with the
paper.

**m21. Prange comparison.** In results.tex:156–157 the 50% support level, which Prange "did not
report", is compared with the 25–50% band. Say which support level Prange's band refers to, or drop
the comparison.

**m22. Dynamic results phrasing.** results.tex:177–179 puts two parenthetical asides in a row
("(the healthy models were run with the path fixed only) (ratio of changes…"). Rewrite it.

---

## Claims not supported by the evidence (quoted)

- "The analysis of the dataset's 30 left-arm trials was fixed before any of them was examined"
  (results.tex:86–87): the trials were read in the stage-1 audit, and the acceptance threshold was
  set after the IK ran (M4).
- "In a pre-registered replication" (abstract :17): a local, unpushed commit (M4).
- "Literature deficits reproduce the direction, not the size" (abstract :27–28); "reproduces less
  than half of the measured shoulder drop" (conclusion :140; discussion :10; intro :97): true only in
  the development cohort (M3).
- "The criterion was met" as support for the model (results.tex:94; discussion :130–133): the
  no-deficit model meets the shoulder half (M1).
- "Five of the six patients were tested on their non-dominant arm and the healthy subjects on their
  dominant arm, a confound the data cannot remove" (results.tex:98–99): the confound also includes
  arm side and mirroring, and the 02/10 data point to it (M2).
- "a hand moved back and medially where the patients' moved forward and laterally"
  (results.tex:97–98): the patients' left-arm wrist differences are not significant (p 0.10, 0.28).
- "Drive to the elbow flexors adds k of it to the extensors and vice versa" (methods.tex:144–145):
  the code is one-way (M6).
- "(MyoSuite's muscle groups)" (methods.tex:136): the groups are computed by largest moment arm (M6).
- "with the trunk held at the measured angles the elbow matches" (results.tex:45): the measured
  trunk is relative (m3).
- "a saturating form removes the lean but leaves the hand high, cannot hold the sip with its default
  parameters" (discussion.tex:37–38): no numbers in the paper (m13).

## Methods text vs code

| Text | Code | Ref |
|---|---|---|
| Co-contraction flexor→extensor "and vice versa", "k of it" | One-way, k × mean drive of the flexor group | `impairment/cocontraction.py:9–12, 46–61`; `drinking.DEFICITS` |
| "MyoSuite's muscle groups" | Largest posture-averaged action per muscle; TRIlong = shoulder external rotator, BICshort = adductor, PT = elbow flexor | `impairment/weakness.muscle_groups` |
| Synergy targets: elbow flexors, supinator, wrist and finger flexors | Also PT and PL | `synergy.target_muscles`, `drinking.DEFICITS` |
| Weakness "fitted so that … reproduce the ratios" | 8 equations, 63 unknowns, regularised to the mean ratio; untested muscles about the mean | `impairment/strength.fit_strength` |
| "Rest frames before Pick" | All frames before Pick (includes the reach) | `drinking.trial_tasks` |
| Measured value at the label | Mean over ±5 frames | `drinking.HALF` |
| Exact permutation (methods.tex:168) | Monte Carlo for the pooled replication | D§17 row 3 (3) |
| "Right arms only" (methods.tex:11) | Left arms mirrored and analysed | `data/mirror.py`, `analysis/left_replication.py` |

## Missing for reproducibility or trust

1. A Methods subsection for the replication: mirroring, plate-name swap, acceptance rule, labelling
   (who, tool, not blind) and the left cohort's demographics (M8).
2. A supplementary table of all measures for the left and pooled cohorts, and a left-arm column in
   Table 1 (M8).
3. The 02/10 healthy-left check, the cohorts' segment scales, and the Pick geometry (M2).
4. A per-muscle table: group, weakness factor, synergy and co-contraction membership (M6; round-1 m9).
5. The healthy model's value in Dewald's secondary-flexion test, and an excess-gain sensitivity
   (M7).
6. A label sensitivity analysis (M5).
7. The glass geometry behind 65.1° (round-1 m9, still open).
8. A public, time-stamped copy of the repository with the commits cited for the pre-specifications
   (D§11d 57f1983, D§17 e4e333d) (M4, m20).

## Round-1 resolutions that do not fully hold

- **M10** (absolute vs relative trunk): results.tex:44–46 and discussion.tex:91–92 still use
  absolute trunk (m3).
- **M3/M8** (direction-only claims): correct for the right arms, now contradicted by the replication
  (M3).
- **m9** (methods detail): the per-muscle table and glass geometry are still missing. The
  co-contraction description is now wrong (M6).
- **m19 / [CHECK]**: [CHECK] markers still print in the PDF (m6).
- **M1**: Fig 1's box label is fixed in `paper_figs.py:190`. The figure's content is outdated (m7).
