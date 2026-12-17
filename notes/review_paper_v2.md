# Review of paper/v2 draft (2026-12-17): hostile but fair, JNER level

Scope: abstract, intro, methods, results, discussion, conclusion, tables, figures 1–6 and 8, bib.
Excluded as known pending: the Prange 2009 paragraph and Fig 7 numbers, design B, author/declaration
placeholders, and [CHECK] markers on bib entries. Line numbers are file lines in `paper/v2/*.tex`.
Sources: `numbers.md` (N:line), `output/paper/paper_stats*.csv`, `notes/decision.md` (D:line).

Counts: **MAJOR 11 · MINOR 19 · NIT 9**

---

## MAJOR

**M1. "Frozen before comparison / nothing fitted to the patients" hides a model structure that was
iterated against the patient comparison.** abstract.tex:12–14, methods.tex:88–89, Fig 1 "Validation
(nothing fitted)". No parameter was fitted to the patients, but decision.md shows structural choices
made after looking at stroke-vs-healthy kinematics and EMG:
the Drink target was redefined after the first stroke test (D§12 last row → D§13:5);
the weakness source moved from McCrea to Dewald after "the EMG pattern fits much better" (D:274);
the synergy trigger axis was changed after the anterior-axis model gave shoulder elevation **+26.6°
vs −18.8° measured** (D:279, D:284–285);
the wrist went from locked to held, the neck was freed, and the healthy synergy was removed (D:278, D:291, D:308).
Every one of these was evaluated on the patient outputs ("fits best so far", D:287). A reviewer with
access to the repository will call this tuning by model selection.
*Fix:* add a "Model development history" paragraph (or a supplementary table) listing each structural
change, the reason for it, and whether patient data were seen. Soften to "no parameter was fitted to
the patients; structural choices were made during development with the patient comparison visible
(Supplement S1)".

**M2. Co-contraction is not a stroke deficit in the model, yet the paper says it is.** The code has the
same 0.250 elbow co-contraction in the healthy and stroke models (`drinking.DEFICITS`, comment "no
stroke excess (§14)"), and Fig 1 says "elbow co-contraction 0.25 (all groups)". The text contradicts this:
methods.tex:54 says "$M_c=I$ for the healthy model" (false);
abstract.tex:11–12, intro.tex:86–89 and results.tex:44 speak of "three deficits" or "the three deficits", and the abstract says all three were "taken from published patient measurements", but the 0.25 comes from the MHH healthy EMG (methods.tex:107);
methods.tex:123 says "an ablation ran each deficit alone", but there is no co-contraction-only arm (Fig 5).
*Fix:* describe the stroke model as weakness + flexor synergy on top of a normal elbow co-contraction
that both models share. Correct $M_c$ for the healthy model. Remove "three deficits" everywhere,
including the title of the contributions list and the conclusion.

**M3. "Reproduces the direction" overstates the result.** Abstract Conclusions (:23), discussion.tex:7–9, conclusion.tex:3–5, title "validated on drinking kinematics".
At Drink, four measured variables differ between the groups or are modelled as different (Table 2):
- shoulder elevation and wrist height: direction right;
- wrist forward: direction wrong (model −12.3 mm, measured +35.6 mm);
- elbow: model +4.8° [2.6, 6.9] where the patients show none;
- trunk lateral lean: model −12.3° where the patients show none.

Measures left out of Table 2 (M4) are also wrong. So the direction is right for 2 of 5 Drink outcomes.
*Fix:* say "reproduces the direction of the lowered shoulder and hand, but not the forward hand
position, and adds an elbow flexion and a trunk lean the patients do not show". Drop "validated" from
the title, e.g. "…an impaired musculoskeletal arm evaluated against drinking kinematics…".

**M4. Selective reporting of the measures.** `paper_stats.csv` holds 12 measures per phase, but Table 2 and Fig 4 show 6. The omitted Drink measures are mostly model failures:
- trunk axial: model +7.45 [4.05, 10.24] vs measured −1.97 (gap 9.4);
- wrist medial: +20.5 [10.7, 27.9] vs −9.4 mm (gap 29.9);
- pronation–supination: +7.0 vs −2.9;
- plane of elevation: −2.85 vs +0.30.

At Pick, trunk displacement p=0.021 (measured +8.5 mm) is significant but unreported. Results.tex:71–72 then cites "axial rotation and medial wrist errors" improving under the triceps sensitivity, although the paper never reported those errors.
*Fix:* report all 12 measures (main table or a supplement), or state the reason for the subset in advance (the D§11d list) and show the rest in a supplement.

**M5. The primary-measure justification is out of date, and part of it is false.** methods.tex:121–123 calls Drink shoulder elevation "the largest and most significant measured difference and the best-predicted healthy measure".
- Wrist height is more significant (p=0.002 vs 0.009; N:125 vs N:95).
- Drink shoulder elevation is badly predicted at the subject level: healthy RMS 12.0° against a bias of 1.6° (N:71), and Fig 3 shows a flat cloud (model 68–79° across measured 50–100°).
- The "best-predicted" claim comes from the old calibration (D:197, "bias −1.9°, r 0.89").

The pre-specification itself is documented: the D§11d row, commit 57f1983 at 04:01 on 2026-11-20, predates the first deficits (835caa9, 09:01). But it was made before the synergy existed, after the measured group differences had been seen, and before the Drink target was redefined (D§13). Measurements and model kept changing after it.
*Fix:* say "named before any deficit was implemented (D§11d, 2026-11-20); chosen as the largest significant measured difference at that time", and drop "best-predicted". Acknowledge that the target definition changed afterwards.

**M6. Mechanism claims contradict the ablation.** discussion.tex:17–20 says the synergy "is what pushes the solution toward a lower arm" and weakness "moves the posture little". Fig 5 and N:172–175 show the opposite:
- synergy alone raises the shoulder (81.0° vs 73.4°);
- weakness alone raises it too (83.5°) and raises the hand by 23 mm (103.2 vs 80.2);
- only the combination lowers the shoulder (65.5°).

results.tex:59–63 reports weakness raising the shoulder but omits synergy-alone at 81°. discussion.tex:21 then borrows support from kopke2021 and sketch2017 for "coupling not weakness".
*Fix:* say "neither deficit alone lowers the shoulder; the lowering appears only when the two interact (bimodal across patients)". Report synergy-alone shoulder elevation. Weaken the agreement-with-literature sentence.

**M7. "The direction is robust to every alternative we tried" is false.** discussion.tex:16–17. With the anterior-axis synergy trigger, the stroke model raised the shoulder by +26.6° (D:279). The other alternatives listed (weakness profile, neck fixed/free, rim height) have no results in the paper or a supplement.
*Fix:* delete the sentence, or list the alternatives in a supplementary table with their Drink shoulder and wrist differences, including the anterior-axis reversal.

**M8. A sensitivity is presented as an established cause in the conclusion.** conclusion.tex:6–7 says the lean "traces to the linear synergy and to MyoArm's passive triceps". The discussion (:31–40) lists three open explanations. The triceps link rests on a ×0.5 sensitivity that the paper itself declines to adopt (results.tex:69–75). The abstract (:19–20) correctly flags it as a sensitivity.
*Fix:* "…a sideways trunk lean the patients do not show; in the model it depends on the synergy, and in a sensitivity analysis on MyoArm's passive triceps".

**M9. The explanation for the overstated forearm EMG ratios conflicts with the project's own evidence.**
discussion.tex:48–50 blames the forearm ratios (FCU 214, PT 22) on "a synergy anchored on a more
impaired cohort". D:292 documents the cause as a near-silent healthy model:
- in static optimisation, forearm muscles without a torque job get zero drive (FCU, ECU and FCR 0.000 in the healthy model);
- the stroke model's forearm activity is entirely synergy drive;
- so the ratios divide by a near-zero denominator (two are undefined, Fig 6).

*Fix:* give that mechanism, drop the FCU 214 from the headline (or report differences rather than
ratios), and say the forearm ratios carry no information about the synergy's magnitude.

**M10. Trunk biases compare quantities that are not comparable.** results.tex:30 says the healthy model "leaned back and away… 3–5° more than measured", and discussion.tex:39 says "even the healthy model leans 6°". Measured trunk angles are change from the rest posture (D:68; CLAUDE.md: absolute trunk posture is not measurable). The model's trunk angle is absolute in the chair frame. Methods never states the measured definition.
*Fix:* state in Methods that measured trunk angles are relative to rest. Then either drop the absolute trunk bias or say that the model's 0 is not the subjects' rest posture, so only group differences are valid. The stroke − healthy lean comparison still stands.

**M11. Statistics: uncorrected multiplicity, and bootstrap intervals that reflect neither model nor parameter uncertainty.**
(a) The results quote 24 kinematic Mann–Whitney tests plus 10 EMG tests as "significant" with no correction. At Bonferroni or Holm over 24 tests, only Drink wrist height (p=0.002) comes near.
(b) With n=7, the percentile bootstrap undercovers (only 1716 distinct resamples).
(c) The model's CIs (e.g. −7.4 [−9.2, −5.7]) are narrow only because a deterministic model gives a near-constant sip across subjects (Fig 3, Drink). They contain no parameter uncertainty, e.g. Dewald's secondary flexion 0.85 has CI 0.67–1.04 (D:275).
*Fix:* call only the pre-specified primary measure confirmatory and the rest exploratory (or Holm-adjust). Use BCa or a permutation interval for n=7. Propagate synergy-gain uncertainty over Dewald's CI and say explicitly that model CIs reflect subject sampling only.

---

## MINOR

**m1. Numbers vs sources**
- methods.tex:88: rim height "chosen for 16 of 18". The current refit with the neck free gives 15/18 (D:309; MODEL_CARD:107). 16/18 is the superseded 2026-11-27 grid (D:227).
- results.tex:83–84: EMG "factors of 1.2 (clavicular deltoid) to 3.6". The minimum is biceps at 1.16 (N:210) vs deltoid 1.19 (N:209). Write "1.2 (biceps, clavicular deltoid)".
- results.tex:87: "9–10 for the finger muscles". The values are 9.4 and 10.4 (N:212–213), so write "9–10.4".
- results.tex:11: "RMS differences below 2.5°". Stroke shoulder RMS is exactly 2.5 (N:39), so write "at most 2.5°".
- discussion.tex:55: "Ellis's patients (0.63)". 0.63 comes from **Ellis 2007** absolute MVTs (D:313), not the Ellis 2017 cohort discussed in the paragraph. Cite ellis2007 and say it is a different cohort.

**m2. Rim-height independence contradicted.** discussion.tex:42 says the 24 mm healthy hand bias "is independent of the rim height". D:227 and D:309 show the bias changes monotonically with rim height (−14 → −24 mm over 20–80 mm). The rim height was also calibrated on the Drink wrist position, which is incompatible with independence.
*Fix:* "the bias changes little with rim height (−14 to −24 mm over 20–80 mm), and the rim height is weakly identified (flat error surface, D§14)". Disclose the weak identification in Methods.

**m3. Discussion misquotes the triceps sensitivity.** discussion.tex:35–36 says "removes most of the patients' lean difference": it is the model's difference, the patients' is +0.1. "Halves the cost" is not in the Results (source D:331). Also unreported: the sensitivity lowers the healthy wrist height from 81 to 59 mm, which worsens the already-reported 24 mm bias. Add it to results.tex:67–75.

**m4. Elbow torque controller: the Discussion claims an unreported result.** discussion.tex:70 says "increases biceps drive", but the Results report cost only (results.tex:118–120). The Results also say the torque "left the shoulder unchanged" and omit the stroke model's +5.3° lean and +15 mm wrist change (N:284, N:296; Fig 8).
*Fix:* report them, and replace "biceps drive" with the quantity actually shown.

**m5. "Effort" vs "cost".** abstract.tex:21 and discussion.tex:69 call the percentage changes in $J$ "effort". $J$ includes the reserve term and the passive charge. Write "cost" or "effort-plus-reserve cost".

**m6. Section map wrong.** intro.tex:113–120: Section 4 is not "the bench" and there is no Section 6. The actual sections are Methods 2, Results 3 (bench is §3.6), Discussion 4, Conclusion 5.

**m7. Fig 1 is never referenced or included** in main.tex or any section. Fig 1 says "surface EMG, 10 channels"; methods.tex:18 says "12 muscles". Reconcile them, and state that 14 healthy and 7 stroke subjects had EMG (Fig 6 caption only).

**m8. Table 1: agreement is computed on 6 (17) stroke subjects.** The reason (S12_12_1 lacks ELB_M, D§0) is not given. Add it to the caption.

**m9. Missing methods a reviewer will request:**
- muscle model in the statics (force–length, tendon, how $A(x)$ is obtained from MuJoCo moment arms);
- number of muscles and actuators;
- the "sip start grid" (methods.tex:72) and the six generic starts;
- SLSQP and L-BFGS-B tolerances;
- multiple-optima criterion (5% cost, 10°);
- trunk-strength norms and sources (only "D§11c");
- per-muscle weakness factors (table) and Dewald's action list and test posture;
- synergy target muscle list and the normaliser (31.9 Nm);
- co-contraction gain derivation (median biceps/triceps ratio over 14 healthy subjects, task 12, D:288);
- EMG processing (filter, envelope, window "30–70%");
- glass geometry behind the 65.1° tilt;
- chair-frame definition;
- which trial(s) the bench uses (75 = 25 subjects × 3 suggests first trials only);
- Ellis posture: 40° horizontal adduction is omitted in methods.tex:130 but used (D:320);
- "MyoSuite's own extension points" (intro.tex:91–92) is never described.

**m10. The Prange simulation task differs from Prange's task.** methods.tex:132–133 simulates at Pick with the measured wrist target. Prange measured table-top reaching (related_work §3). State the mismatch, and note that Prange found triceps unchanged in reach (related_work) when discussing "−25 to −50%" (discussion.tex:47–48), which currently omits that.

**m11. Ellis 2017 protocol provenance.** D:320 says "Ellis, Schut & Dewald 2017 not reachable, protocol from notes". related_work.md says "Full text". The two-elbow-angle ambiguity (methods.tex:131–132) suggests the paper was not read. Read the paper before submission and resolve the elbow angle.

**m12. "Wrist height size not reproduced" is not shown statistically.** results.tex:46 applies this to both measures, but the wrist gap is 30.7 [−8.6, 67.2], which includes 0. Say this for shoulder only (gap 11.4 [0.8, 21.8]) and note that the wrist gap CI includes zero.

**m13. Healthy-model fit is overstated.** results.tex:25–27: "reproduced the mean shoulder elevation". True for the mean, but Fig 3 Drink shows essentially no between-subject tracking (shoulder elevation, wrist height and pronation are flat). State r per measure. This matters for M11c: the model cannot express individual variation, so its group differences come only from the deficits.

**m14. Cohort facts not traceable.**
- methods.tex:16 says "2.3–8.5 years after stroke"; README:45 says "2–56 years" (whole set). Give the source file and the per-cohort range.
- "Strokes at birth and at age 4.7": README matches; cite `data/audit.COHORT_EXCLUDED`.
- Patients' partial FMA mean (17.75 ± 2.05/20, README:43) is not reported. Add it.

**m15. "Mildly impaired in the hand"** (discussion.tex:84, "whose hand function is good" :50). A partial 16–20/20 has no validated severity bands. Write "scored 16–20 of 20 on the partial FMA (hand plus three arm items)" without the label.

**m16. Discussion cites kopke2021 for "coupling".** discussion.tex:21. Kopke 2021 modelled co-activation (an activation floor) in an isometric task, not flexion synergy coupling. Rephrase it as "co-activation" and keep sketch2017 for coupling.

**m17. Limitations describe a dynamic environment** (discussion.tex:82–83, "plans the movement… with healthy timing") that intro.tex:104 says is not part of this paper. Remove it, or add it consistently once design B is in.

**m18. Pick bimodality is under-reported.** results.tex:56–57 and Fig 5 show bimodal weakness-only and synergy-only results. D:325 documents two branches (S1, S3 vs the other five, with the free wrist at its limits at Pick). One sentence on the wrist-at-limit cause belongs in the Results, because it undermines Pick comparisons.

**m19. Citations used for claims beyond what the notes support.**
- altmurphy2011: "content not verified" (related_work §2).
- faity2021: "confirm cohort/claim".
- iwamuro2008: abstract only, biceps only, cited for "shoulder and elbow muscle activity" (intro.tex:20).
- mcpherson2022: content not summarised.

Verify these or drop them. No cited key is missing from the bib; all 38 entries are used.

---

## NIT

- n1. Fig 6: the "healthy model 0" annotations overlap the legend text "Mann–Whitney p < 0.05". Move the legend.
- n2. Fig 6 caption: "model (18/7)". The EMG model ratio uses the healthy model on 18 healthy subjects, but the EMG has 14 healthy. Say that the groups differ.
- n3. results.tex:78: "all 176 solves of the full model". 176 = (52+18 healthy-model + 18 stroke-model) × 2 phases, i.e. both models. Write "all 176 solves (both models)".
- n4. "Reserve slack" (methods.tex:64, 141) is an equilibrium residual slack, not the force reserve. Rename it "equilibrium slack" to avoid confusion with the reserve term $w$.
- n5. Undefined bench jargon: "received drive" first appears as a warning (methods.tex:143). Define it at methods.tex:53 ("received drive $a=M_c u$, the activation a muscle actually gets"). "Scorecard" and "trunk factor" (Fig 1) are undefined in the text. "Reserve weight" is fine once eq. 1 is read, but name it at the equation.
- n6. "Drive", "activation", "effort" and "command" are used interchangeably (results §3.4, §3.5, abstract). Fix one term per quantity.
- n7. methods.tex:52: $u\in[0,1)$ open interval: explain that the barrier $u/(1-u)$ enforces it.
- n8. methods.tex:109: "anchor cohorts~\citep{dewald2001}" should be singular: one cohort.
- n9. Spelling is consistently British (optimiser, normalised, behaviour); no fix needed. Fig 2 shows S11 at a trunk lean of −21° vs the group −18.3°. Fine, but the caption could give the representative criterion's value (65.06°, N:16).

---

## Figures checked
Fig 1: content OK; unreferenced; EMG channel count conflicts with Methods (m7).
Fig 2: matches caption; readable.
Fig 3: matches caption; shows the flat Drink predictions (m13).
Fig 4: legend and symbols match the caption; Drink omits the failed measures (M4).
Fig 5: matches the caption; supports M6.
Fig 6: overlap (n1).
Fig 8: matches the caption; shows unreported elbow-torque lean and wrist effects (m4).
Fig 7: not reviewed (pending).
