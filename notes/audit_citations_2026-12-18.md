# Citation audit, paper v2 (2026-12-18)

Scope: every `\cite`/`\citep`/`\citet`/`\citealp` in `paper/v2/*.tex` (abstract, conclusion and
supplement contain none), plus the metadata of every entry in `references_v2.bib`.
`notes/citation_check.md`, `notes/passive_elbow_literature.md` and `paper/v2/related_work.md` were read
but re-verified, not trusted. No repo file other than this one was edited.

## Sources

- **Local full text** (`pdfs/`): 1 = McCrea 2003 (author manuscript), 2 = Ellis 2007 (author manuscript),
  3 = Faity 2024, 4 = Dewald & Beer 2001, 5 = Chae 2002, 7 = Danneskiold-Samsøe 2009.
- **Full text via NCBI E-utilities** (`efetch db=pmc`): Averta 2021, McPherson 2022, Kopke 2021, Miller 2012,
  Ellis 2016, Ellis 2017, Prange 2010, Kopke 2025, Arnold 2025, Esser 2025, Faity 2021, Zhou 2020,
  Nakatake 2023. (Europe PMC's `fullTextXML` returned HTTP 500 throughout.)
- **Full text from the web**: Holzbaur 2005 (nmbl.stanford.edu PDF), Murray 2000 (nmbl.stanford.edu PDF),
  Yoshida 2023 (J-STAGE PDF, Table 2), Caggiano 2022 (PMLR PDF), Wang 2022 (arXiv 2205.13600 via ar5iv),
  Sketch 2017 (bioRxiv 139857 full text).
- **Supplement**: Nakatake 2023 Table S1 (`data/literature/nakatake2023_tableS1_joint_angles.xlsx`).
- **Abstract only** (PubMed / Europe PMC): Prange 2009 NNR, Prange 2009 JEK, Iwamuro 2008, Alt Murphy 2011,
  Cirstea 2000, Michaelsen 2001, Jayasinghe 2021, Sukal 2007, Ellis 2008, Al Borno 2020, Yu 2025,
  Chavarrías 2025, Thelen 2003, Kodek 2003, McGill 1994, Cagnie 2007, Liu 2025.
- **Not reachable**: Prange 2009 NNR full text (UTwente/EUR repositories 403, publisher paywall),
  Kodek 2003 full text (IOS Press 403).
- **Metadata**: Crossref `api.crossref.org/works/<doi>` for all 43 DOIs; PMLR page for Caggiano 2022.

## 1. Bibliography metadata

All 43 DOIs resolve (Crossref) to the paper named in the bib, with matching title, journal, volume,
issue and pages. Remaining points:

| key | finding | fix |
|---|---|---|
| caggiano2022 | No DOI (PMLR). Pages 492–507 confirmed (PMLR citation_firstpage/lastpage). | none |
| mcgill1994 | Crossref gives the given names as "John Seguin" and "Greg Bennett"; the bib has "Jacques" and "Gerry". PubMed has initials only (McGill S, Seguin J, Bennett G). Crossref lists the issue as "Supplement"; PubMed has 19(6). | Use initials: `McGill, S. and Seguin, J. and Bennett, G.`; keep number 6. |
| mcgill1994 | The numbers come from Watt et al. 2022, which is not in the bib (methods.tex:64 has a [CHECK]). | Add: Watt AA, Callaway AJ, Williams JM. In vivo through-range passive stiffness of the lumbar spine: a meta-analysis of measurements and methods. Med Biol Eng Comput 60(8):2133–2157, 2022. doi:10.1007/s11517-022-02609-w (verified via Europe PMC, PMC9293810). |
| liu2025neck | First author is Mingyue Liu. The year 2026 matches the issue, but the key says 2025. | Optional: `Liu, Mingyue`. Keep the key, but decision.md's "Liu et al. 2024" should become 2026 (online 2025). |
| yoshida2023 | Title is the official English title; the paper is in Japanese. | none (the note is there) |
| others | Match Crossref. | none |

## 2. Claim-by-claim verdicts

Format: claim (file:line) → evidence → **verdict** → fix.

### Deficits

**dewald2001** (Dewald & Beer 2001, full text, pdfs/4.pdf)
- intro.tex:7, "weakness differs between joint actions". Evidence: "the distribution of weakness was
  nonuniform (F[7,49] = 4.63; P < 0.001)"; RS abduction > adduction, flexion > extension, IR > ER.
  **VERIFIED.**
- intro.tex:9, involuntary elbow, wrist and finger flexion with shoulder abduction effort (group citation).
  Evidence: significant secondary elbow flexion with abduction MVTs in the paretic limb (P < 0.001). Wrist
  and fingers were "immobilized with a fiberglass cast", so this paper supports the elbow part only; the
  wrist/finger part rests on miller2012 and mcpherson2022. **VERIFIED as a group citation.**
- intro.tex:65, methods.tex:150, discussion Limitations: cohort scored 17–56 on the 66-point FMA. Table 1:
  56, 50, 50, 41, 33, 27, 18, 17; "Based on Fugl-Meyer scale (maximum score = 66)". 8 patients.
  **VERIFIED.**
- methods.tex:133, weakness fitted to paretic/non-paretic ratios. Table 2 (MVTs per sex) and Fig. 3
  (RS) exist as described. **VERIFIED.**
- methods.tex:140, Dewald's test posture "80° abduction, elbow 90°". Text: "80° shoulder abduction, 0°
  shoulder flexion ... and 90° elbow flexion". **VERIFIED.**
- methods.tex:142–143, secondary elbow flexion "0.85 of maximal elbow flexion (their Fig. 4, digitised);
  controls 0.44". Re-digitised from page 278 at 600 dpi (axis ticks 0 / 0.5 / 1 at pixel rows
  749.5 / 430.5 / 117; 632.5 px per unit). AB primary direction: paretic bar 0.853, non-paretic 0.404,
  controls 0.440. **VERIFIED.**
- **methods.tex:172–176 and results.tex:69: "Dewald and Beer's 95% interval of the secondary elbow flexion
  (0.67–1.04)". WRONG.** The paretic AB error bar (only the upper half is drawn) ends at **0.937**
  (pixel row 157). The symmetric 95% CI is therefore **0.853 ± 0.084, i.e. about 0.77–0.94**. 1.04 sits
  at the bottom of the significance asterisk drawn above the bar (rows 88–117 = 1.00–1.05), which was
  evidently read as the whisker. The same procedure gives the other two bars correctly: non-paretic
  whisker top 0.658 (0.40 ± 0.25 → 0.15–0.66) and controls 0.668 (0.44 ± 0.23 → 0.21–0.67), as in
  decision.md §14 row 275. So only the paretic interval was misread.
  **Fix:** replace 0.67–1.04 with about 0.77–0.94; rerun `analysis/synergy_gain_uncertainty.py` with the
  gains that reproduce 0.77 and 0.94. The upper end (0.94) is below the 0.954 ceiling, so it should now be
  reachable and bound the gain from above. Update the text ("larger gains are not excluded by the
  interval" becomes false), results.tex:69 and decision.md row 275/338.
- **discussion.tex:74–75: healthy elbow extension/flexion ratio "0.71–0.90 in healthy
  adults~\citep{dewald2001,mccrea2003}". WRONG attribution.** Dewald Table 2, *non-paretic* arms
  (Dewald's 4 controls have no tabulated MVTs): women 33.30/44.55 = 0.75, men 59.43/80.93 = 0.73.
  McCrea Fig. 3, healthy non-dominant ≈ 0.40/0.55 = 0.73 (less-affected arm ≈ 0.84). The range 0.71–0.90
  comes from Danneskiold-Samsøe et al. 2009 App. VI (decision.md row 334), which the paper does not cite.
  **Fix:** "against 0.73–0.75 in the non-paretic arms of Dewald and Beer's patients and about 0.73 in
  McCrea's controls~\citep{dewald2001,mccrea2003}". If 0.71–0.90 is wanted, add Danneskiold-Samsøe B et al.
  Acta Physiol 197(Suppl 673):1–68, 2009, doi:10.1111/j.1748-1716.2009.02022.x (pdfs/7.pdf) and cite it for
  that range.
- discussion.tex:75, "the weakness factors reproduce Dewald's patients' ratios": a model statement,
  consistent with Table 2 (paretic 0.47–0.57). **VERIFIED as far as the source goes.**

**mccrea2003** (McCrea, Eng & Hodgson 2003, full text, pdfs/1.pdf)
- intro.tex:7, weakness differs between joint actions. The text reports a joint-action effect on
  normalised peak torque in every condition, healthy included ("similar ranking of joint actions"). It
  does not test whether the paretic deficit (the ratio) differs between actions. The per-action ratios
  differ in Fig. 3 (0.37–0.59 as digitised in decision.md), but without a statistical test. 20 stroke
  (FMA 38.2 ± 19/66), 10 controls. **PARTLY.** **Fix:** keep dewald2001 as the support for non-uniform
  weakness; McCrea can stay as "see also", or write "weakness is substantial in every joint action and
  its size varies between them".
- discussion.tex:75 (ratio range): see dewald2001 above. **WRONG attribution.**

**ellis2007** (Ellis, Acosta, Yao & Dewald 2007, full text, pdfs/2.pdf)
- intro.tex:9 (coupling): secondary elbow flexion during abduction MVTs is 67–83% at positions 1–3 and
  44% at position 4. Forearm, wrist and hand were cast, so the paper supports the elbow part only.
  **VERIFIED as a group citation.**
- intro.tex:65: "Stroke subjects scored 18–49 out of 66 on the Fugl-Meyer". 11 stroke patients.
  **VERIFIED.**
- discussion.tex:72–73, extension/flexion ratio "0.63" in "an earlier cohort of the same laboratory".
  Absolute paretic MVTs: flexion position 4 32.6 Nm (positions 1–3 27.6–36.3), extension position 4
  20.5 Nm (14.6–23.9); 20.5/32.6 = 0.63. Same laboratory (Northwestern, Dewald). **VERIFIED** (the value is
  for position 4; positions 1–3 give 0.53–0.66).

**miller2012** intro.tex:9. Abstract: involuntary paretic wrist/finger flexion forces and EMG
"progressively increased with SABD load"; 8 patients. **VERIFIED.**

**mcpherson2022** intro.tex:9. Full text: the flexion synergy is defined as "shoulder abduction coupled
with elbow, wrist, and finger flexion". The bib title is now the correct one. **VERIFIED.**

**chae2002** intro.tex:10–11, "agonists are accompanied by antagonist co-contraction". Full text
(pdfs/5.pdf): 26 chronic patients, isometric **wrist** flexion/extension; "the degree of cocontraction
was significantly greater in the paretic limb (P < 0.001)". **VERIFIED, wrist only.** The model applies
co-contraction at the elbow; for that the MHH EMG is the source (methods), so no change is needed. The
wording could say "(shown at the wrist)".

**sukal2007, ellis2008, ellis2016** intro.tex:12–13, work area shrinks with abduction loading.
Sukal (abstract): "an incremental increase of abnormal coupling of elbow flexion for greater levels of
shoulder abduction ... results in a reduction in available work area", 18 patients. Ellis 2008
(abstract): "A reproducible test-retest reduction in work area was found when participants were required
to support up to and beyond the weight of their limb", 11 patients. Ellis 2016 (full text): a review of
the work-area paradigm. **VERIFIED.**

**ellis2017** (Ellis, Schut & Dewald 2017, full text PMC5507628)
- intro.tex:14–15, biceps activity at lift rises with abduction load. "Lift" = "the instantaneous moment
  125ms after lifting the arm and acquiring the home position"; biceps medians 0.07 / 0.09 / 0.15 /
  0.16 / 0.19 at 0 / 12.5 / 25 / 37.5 / 50% (χ²(4) = 45.76). 26 patients, FMA 27.19 ± 6.00/66.
  **VERIFIED.**
- methods.tex:186–190: home posture "90º shoulder abduction, 110º of elbow flexion, and 40º of shoulder
  flexion (horizontal adduction)" ✓; loads as percentages of "maximum isometric abduction strength" ✓
  (Methods prints 13.5%, Results 12.5%: a typo in the source); EMG "normalized to the maximum EMG values
  obtained during the entire protocol" ✓. Two details are not right:
  - "the patient medians are those of their figure": the medians are printed in the Results text (also
    plotted in Fig. 5). **Minor fix:** "those of their Results (Fig. 5)".
  - "with the forearm horizontal": not stated in the paper. The ACT3D "allows motion of the arm in the
    horizontal plane"; no forearm, wrist or trunk-restraint description was found. **OVERSTATED.** **Fix:**
    "with the forearm horizontal (our assumption; the ACT3D supports the arm in the horizontal plane)".
- results.tex:144–152: ratios 1.29 (0.09/0.07), 2.14 (0.15/0.07), 2.71 (0.19/0.07) ✓; patients
  performed the 50% condition ✓. **VERIFIED.**
- discussion.tex:28, 38 (graded biceps response): 0.07 → 0.19 is a graded rise with a plateau at
  25–37.5% (0.15 → 0.16) and wide IQRs. **VERIFIED.**

### Compensation

**cirstea2000, michaelsen2001, altmurphy2011, jayasinghe2021** intro.tex:15–16, "patients compensate,
most visibly with the trunk". Abstracts: Cirstea, "All but one subject involved the trunk"; Michaelsen,
"abnormal trunk recruitment ... correlated with the degree of clinical stroke severity"; Alt Murphy
(drinking task, 19 + 19), "measures of compensatory trunk and arm movements discriminated" moderate from
mild; Jayasinghe, "trunk displacement and rotation were significantly higher when using the paretic"
arm. **VERIFIED** as a group. "Most visibly" is the authors' synthesis.

### Arm support

**prange2009nnr** (abstract read; full text not reachable)
- intro.tex:20–21, support lowers shoulder and elbow muscle activity. Abstract: "SRE values were
  decreased from 25% to 50% during movements with gravity compensation in 5 out of 6 muscles"; 8
  patients with "mild hemiparesis". **VERIFIED.**
- intro.tex:21, "the changes in posture in table-top reaching are small". The abstract supports this
  ("Movement performance was similar with and without gravity compensation") but calls the task
  "functional, 3-dimensional reaching". Table-top and the posture numbers (start elevation 53 → 59°,
  elbow at target 132 → 137°) come from `notes/literature_arm_support.md` §4a, recorded from a full text
  I could not re-open. **UNVERIFIABLE here (paywalled; UTwente/EUR repositories return 403).**
- results.tex:154–157, discussion.tex:61–63: "25–50%" ✓ (abstract); "their patients' triceps did not
  change" and "at a support level they did not report". **UNVERIFIABLE here (full text)**; the project
  notes record "every muscle except triceps was lower" during reach, and that the compensation fraction
  "is not printed". Keep, but re-check against the PDF before submission. Note also that the cohort was
  subacute (notes: median 3.5 months post-stroke), unlike MHH; the paper does not claim otherwise.
- methods.tex:191–193: the simulation description only. **n/a.**

**iwamuro2008** intro.tex:21. PubMed abstract: "a reduction in biceps activity across all targets during
the reach (P<.05) ... marginally significant reduction in activity of the anterior deltoid (P<.055). No
changes ... in triceps (P=.47) or brachioradialis". 10 chronic patients. **VERIFIED.**

**prange2010** intro.tex:22–23. Full text: "Maximal elbow (E) and shoulder elevation (SE) angles (at the
end of reach) and their excursions (ROM) were 7° to 14° smaller with resistance (p ≤ 0.004)";
13 chronic patients and 5 healthy; full arm-weight compensation vs resistance. **VERIFIED.**

**kopke2025, arnold2025, esser2025** intro.tex:24–27, "evaluated in five to nine participants, the
latter two in cohorts mixing stroke with other conditions". Kopke 2025: "Five participants consented,
enrolled, and completed", chronic stroke; LDA myoelectric pattern recognition ✓. Arnold 2025: "5
individuals post-stroke and 4 living with ALS"; "ML intention detection model" ✓. Esser 2025: 9
participants (MS, stroke ×3, brachial plexus injury ×2, LDM, polio, one unlabelled); support set at 30
or 40% ✓. **VERIFIED.**

**prange2009jek** intro.tex:28–29. Abstract: 10 healthy elderly; "The level of muscle activity was lower
with gravity compensation in all muscles"; "only influenced the level of muscle activity but not the
muscle activation pattern in terms of timing". **VERIFIED.**

### Simulation and models

**delp2007, todorov2012** intro.tex:38: platforms. **VERIFIED** (by title and abstract).

**caggiano2022, wang2022**
- intro.tex:38–39, MyoSuite provides "arm models with dozens of muscles". Caggiano 2022 (PMLR full text):
  MyoFinger (5 muscles), MyoElbow (6), MyoHand (38/39). **VERIFIED.**
- **methods.tex:31 "MyoSuite's MyoArm (myo_sim 0.2.5, right arm)~\citep{caggiano2022,wang2022}": OVERSTATED.**
  Neither paper describes MyoArm, the 63-muscle shoulder–arm–hand model. Caggiano 2022 has only the three
  models above; Wang 2022 (arXiv full text) has MyoElbow ("based on OpenSim's default testing arm model")
  and MyoHand ("based on ... MoBL"), and "In the MyoElbow model, we locked shoulder movements".
  **Fix:** keep both papers as the framework and conversion pipeline, and add a citation for the model
  itself (the myo_sim release, GitHub/Zenodo for v0.2.5, or the MyoChallenge publication that introduced
  MyoArm, if one exists).
- discussion.tex:81, "MoBL-ARMS, from which MyoArm was converted": no citation. Wang 2022 documents the
  OpenSim→MuJoCo pipeline and MoBL as a MyoHand source, but not MyoArm. **Fix:** cite the myo_sim
  documentation or repository (or say "MyoArm's documentation" with a URL), or rely on the project's own
  passive-force comparison (decision.md row 337).

**alborno2020** intro.tex:39–40. Abstract: dynamic optimisation of reaching in an upper-extremity model.
**VERIFIED.**

**green2022** intro.tex:41. Title and Crossref: closed-chain arm–robot systems in OpenSim. **VERIFIED**
(abstract not retrieved; the title supports the claim).

**chavarrias2025** intro.tex:42, 51–53; discussion.tex:108–109. Abstract: RL torque control of a knee
exoskeleton, trained on a digital twin with "a differentiable spastic reflexes model"; simulated only.
**VERIFIED.**

**yu2025**
- intro.tex:51–53 (single joint, synthetic data): abstract, elbow; "simulation based on synthetic data
  without experimental data from human subjects". **VERIFIED.**
- **intro.tex:41–42 "to train exoskeleton controllers on models with spasticity~\citep{chavarrias2025,yu2025}"
  and discussion.tex:108 "spasticity models for exoskeleton training": OVERSTATED for yu2025.** Yu et al.
  build a framework for robot-assisted spasticity *assessment* (constant-velocity stretch, evaluating
  spasticity models). They do not train an exoskeleton controller. **Fix:** "...and to train exoskeleton
  controllers~\citep{chavarrias2025} or test robot-assisted assessment~\citep{yu2025} on models with
  spasticity"; in the Discussion, "spasticity models for robot training and assessment".

**kopke2021** (full text PMC8425046)
- intro.tex:44–48: 12 chronic patients (FMA 26.9 ± 8.4) and 12 controls; an OpenSim shoulder model with
  linear programming of activations; strength 25/50/75% "across all 18 muscle segments" (uniform); a
  "minimum activation of 10 or 20%"; "Loss of strength alone does not account for this drop in
  performance ... increased co-activation (hypertonia) may account for" it. Isometric rotation torques.
  **VERIFIED.**
- discussion.tex:25, 107–108: "We explored loss of strength and co-activation separately". **VERIFIED.**

**sketch2017** (bioRxiv full text; ICORR version has the same abstract)
- intro.tex:48–51: planar torque-driven RR arm, MPC + UKF ("near-optimal"); coupling worse than noise or
  weakness; "subjectively similar" to patients (qualitative). **VERIFIED.**
- discussion.tex:23–25: "muscular strength is likely to play a much larger role in motor performance in
  the presence of gravity or external loads"; deficits were simulated separately. **VERIFIED.**
- discussion.tex:107–108. **VERIFIED.**

**faity2021** intro.tex:76–77. Title: "The reserve of joint torque determines movement coordination"; 26
healthy young adults. The sentence makes no cohort claim. **VERIFIED.** Remove the `% [CHECK faity2021]`
comment.

**faity2024** (full text, pdfs/3.pdf)
- intro.tex:78–80: 20 healthy participants with dumbbells (induced shoulder deficit); "traditional and
  reserve functions accurately predicted trunk compensation, only the reserve function effectively
  predicted joint torques". **VERIFIED.** The reserve cost was not the only cost that predicted trunk
  compensation, and the intro does not say it was.
- methods.tex:91, "the term u/(1−u) is a force-reserve penalty ...~\citep{faity2024}". Faity's penalty is
  p_i = τ_max,i/(τ_max,i − τ_i) − 1 = (τ/τ_max)/(1 − τ/τ_max), scaled by τ_max (Eqs. 2–5), applied to
  **joint torques** of a 3-DOF planar model. The functional form matches; its use per muscle activation,
  weighted by peak force, is this paper's adaptation. **OVERSTATED (minor).** **Fix:** "a force-reserve
  penalty, adapted from the joint-torque form of~\citet{faity2024} to muscle activations".
- intro.tex:96 ("after Faity"). **VERIFIED.**
- discussion.tex:112, "inherits the limits of static optimisation~\citep{faity2024}". Faity: "Our
  assumptions were tested on a simplified model (static, two dimensional, 3-DOF) ... extending the cost
  function to dynamics". **VERIFIED** loosely. Faity's model is a static posture optimisation over joint
  torques, not muscle-level static optimisation.

**thelen2003cmc** methods.tex:210. Abstract: CMC "uses static optimization along with feedforward and
feedback controls to drive the kinematic trajectory". **VERIFIED.**

### Data

**averta2021ulimb** (full text PMC8212873)
- methods.tex:8–9, "30 activities of daily living, of which we used task 12 (reach for a glass, drink, put
  it back)". Table 4 lists 30 tasks. Task 12 is "Reach and grasp a glass, drink for 3 seconds, and replace
  it in the initial position" ✓. Tasks 1–10, however, are intransitive gestures ("Ok gesture", "Thumb
  down", "Silence gesture"...), not ADLs. **OVERSTATED (minor).** **Fix:** "30 tasks (gestures and
  activities of daily living)".
- methods.tex:20: EMG "of 12 upper arm and forearm muscles" (Table 3, Trigno) ✓. Kinematics and EMG are
  separate experiment IDs (H4/H5, P2/P3), consistent with "separate takes". **VERIFIED.**
- intro.tex:67–68: group β (MHH) mean FMA "17.8 ± 2.1 (≤20)" in Table 2 ✓. The definition (Part C hand +
  three arm items) comes from the dataset's patient file, not the paper; the methods cite the file.
  **VERIFIED.**
- intro.tex:98, main.tex:36. **VERIFIED.**

### Neck, trunk and passive properties

**mcgill1994** methods.tex:63. Abstract: in vivo passive torso stiffness, 22 men and 15 women, flexion,
extension, lateral bending, axial rotation. **VERIFIED (abstract)**; the values used are from Watt 2022.
Resolve the [CHECK] by citing both (see §1).

**zhou2020** methods.tex:65. Full text: dual fluoroscopy, per-segment C0–T1 flexion–extension ROM
(e.g. C4-5 19.4 ± 2.9°). **8 female** asymptomatic subjects (aged 33.4 ± 5.7) were analysed, measured
standing. **VERIFIED.** Worth stating the cohort in D§13 or the model card.

**cagnie2007** methods.tex:66. Abstract: Biodex isometric neck flexion/extension in 96 healthy adults;
men 24 / 36.4 N m, women 16.6 / 26.5 N m. **VERIFIED.**

**liu2025neck** methods.tex:66. Abstract: passive neck stiffness in 80 adults aged 20–79, three zones
per direction. **VERIFIED.**

**nakatake2023** discussion.tex:53, "Healthy people tilt the head back by about 30° to drink". Main text
gives absolute neck extension at the glass-at-mouth instant: young males 60.2°, young females 44.6°,
older males 43.5°. Supplementary Table S1 (Plug-in-Gait head relative to thorax), start → mouth: young
−20.9 → −53.4° (Δ −32.5°), old −16.5 → −46.7° (Δ −30.1°). The trunk changes by only 1–2°. 32 adults, 5 ml
sips. **VERIFIED as a change** from the seated start. **Suggested precision:** "extend the neck by about
30° from their seated start posture to drink (Supplementary Table S1 of~\citealp{nakatake2023})". The
absolute angles carry Plug-in-Gait offsets.

**kodek2003**
- results.tex:114–118, discussion.tex:39–41, 80–81: "the only published passive elbow moments at several
  shoulder angles that we found" (hedged, fine). The numbers (model within about 30% at the sip's
  elevation, 1.8× at 100°, 2.5× at 126°; measured 3.5–4.1 N m at elbow 90–110°) are figure readings of one
  subject. Abstract: 6 healthy subjects, sagittal plane, "a large passive moment adjacent angle
  dependency". **UNVERIFIABLE here (full text paywalled, IOS Press 403)**; the abstract supports the
  design only. The shoulder-angle convention (q1 → shoulder flexion 90 + q1) is still marked CHECK in
  `notes/passive_elbow_literature.md`. Before submission, re-open the PDF and confirm the figure readings
  and the convention. Note that discussion.tex:80 says "about 1.8 times ... above the horizontal", while
  results give 1.8 at 100° and 2.5 at 126°. Write "1.8–2.5 times".

**murray2000** (full text, nmbl.stanford.edu PDF)
- **discussion.tex:75–76, "The moment arms of the elbow muscles lie within cadaver data": OVERSTATED.**
  Murray Table 2 gives mean (SD), 10 specimens, peak / average moment arm (cm): BRD 7.7 (0.7) / 5.4 (0.6),
  BIC 4.7 (0.4) / 3.7 (0.3), BRA 2.6 (0.3) / 2.1 (0.3), PT 1.7 (0.3) / 1.2 (0.2), ECRL 3.2 (0.5) /
  2.1 (0.4), TRI 2.3 (0.3) / 2.0 (0.2). The model values (decision.md row 335) are TRI 2.41 / 1.83,
  BRA 2.4 / 1.8, PT 1.5 / 1.2 and ECRL 3.2 / 2.2, all within about 1 SD. But BIC is 4.1 / 3.0 (average
  2.3 SD below the mean) and BRD is 9.0 / 6.2 (peak 1.9 SD above). The paper gives no specimen ranges
  in the table. **Fix:** "The moment arms of triceps and of most flexors are within about one standard
  deviation of cadaver data~\citep{murray2000} (biceps somewhat shorter, brachioradialis longer); the
  deficit comes mainly from...".
- "flexor peak forces that are high relative to measured cross-sections": Murray's PCSAs (BRD 1.2,
  BRA 5.4, PT 2.8, ECRL 1.5, BIC 5.1, TRI 14.9 cm²) are consistent with decision.md row 335's comparison.
  **VERIFIED (source data).**

**holzbaur2005** (full text, nmbl.stanford.edu PDF)
- **discussion.tex:77–78, "inherited from MoBL-ARMS, whose authors report the same 0.42 ratio for their
  model": OVERSTATED (minor).** Holzbaur et al. report a peak elbow-flexion moment of 103 N m (literature
  ∼77) and a peak extension moment of "approximately 43 Nm, lower than the 52 Nm in the literature". The
  ratio 0.42 is derived from these, not reported, and is a ratio of peaks that occur at different
  angles. The 2005 paper is Holzbaur's model; MoBL-ARMS is its later dynamic version (Saul et al. 2015).
  **Fix:** "inherited from the Holzbaur et al. model behind MoBL-ARMS, whose authors report peak
  flexion and extension moments of 103 and about 43 N m (a ratio of 0.42), above and below the
  experimental 77 and 52 N m~\citep{holzbaur2005}". This also supports the paper's point directly.

**yoshida2023** discussion.tex:83–84, "about 4 N m measured at the end of the healthy range". J-STAGE PDF,
Table 2: peak passive torque at maximal internal rotation, dominant arm 4.31 ± 1.66 (pre), 3.75 / 3.70
(post); non-dominant 3.79 / 2.89 / 2.93 N m. 11 healthy male college pitchers, shoulder abducted 90°,
elbow 90°. **VERIFIED.** Suggest naming the population ("in young male pitchers at 90° abduction").
Thrower adaptation of the dominant arm is a known caveat.

## 3. Items needing action (all non-VERIFIED)

| # | where | verdict | fix |
|---|---|---|---|
| 1 | methods.tex:172–176, results.tex:69 (dewald2001) | **WRONG**: the 95% CI of secondary elbow flexion is about 0.77–0.94, not 0.67–1.04 (1.04 is the asterisk) | Recompute the gain range for 0.77 and 0.94 and rerun the uncertainty analysis; drop "larger gains are not excluded"; update decision.md rows 275 and 338 |
| 2 | discussion.tex:74–75 (dewald2001, mccrea2003) | **WRONG attribution**: 0.71–0.90 is Danneskiold-Samsøe 2009. Dewald (non-paretic) gives 0.73–0.75, McCrea (healthy) about 0.73 | Quote 0.73–0.75 for the cited sources, or add Danneskiold-Samsøe 2009 for 0.71–0.90 |
| 3 | discussion.tex:75–76 (murray2000) | **OVERSTATED**: biceps average about 2.3 SD below, brachioradialis peak about 1.9 SD above Murray's means | "triceps and most flexors within about 1 SD; biceps shorter, brachioradialis longer" |
| 4 | discussion.tex:77–78 (holzbaur2005) | **OVERSTATED (minor)**: the 0.42 is derived from reported peaks (103 / ~43 N m); Holzbaur ≠ MoBL-ARMS | Quote the peaks; say "the Holzbaur model behind MoBL-ARMS" |
| 5 | methods.tex:31 (caggiano2022, wang2022) | **OVERSTATED**: neither paper describes MyoArm | Add a citation for the MyoArm model (myo_sim release/repository) |
| 6 | discussion.tex:81 (no citation) | **Unsupported**: "MoBL-ARMS, from which MyoArm was converted" | Cite myo_sim documentation, or rest it on the project's own comparison |
| 7 | intro.tex:41–42, discussion.tex:108 (yu2025) | **OVERSTATED**: Yu et al. is a spasticity-*assessment* framework, not exoskeleton-controller training | Split the citation (training: chavarrias2025; assessment: yu2025) |
| 8 | intro.tex:7 (mccrea2003) | **PARTLY**: no test that the paretic deficit differs by action | Rely on dewald2001; keep McCrea as supporting |
| 9 | methods.tex:91 (faity2024) | **OVERSTATED (minor)**: Faity's penalty is on joint torques | "adapted from the joint-torque form of" |
| 10 | methods.tex:187, fig. 7 caption (ellis2017) | **OVERSTATED (minor)**: "forearm horizontal" not stated; medians are printed in the text, not only in a figure | Mark the forearm as an assumption; "medians from their Results (Fig. 5)" |
| 11 | methods.tex:9 (averta2021ulimb) | **OVERSTATED (minor)**: 30 tasks include 10 intransitive gestures | "30 tasks (gestures and activities of daily living)" |
| 12 | intro.tex:21, results.tex:154–157, discussion.tex:61–63 (prange2009nnr) | **UNVERIFIABLE here** (full text paywalled; repositories 403): table-top task, triceps unchanged, support level not reported | Abstract supports 25–50% in 5 of 6 muscles. Re-open the PDF before submission; consider noting the cohort was subacute |
| 13 | results.tex:114–118, discussion.tex:39–41, 80–81 (kodek2003) | **UNVERIFIABLE here** (IOS Press paywall): figure readings and the shoulder-angle convention | Re-check against the PDF; harmonise "1.8 times" (discussion) with "1.8–2.5 times" (results) |
| 14 | methods.tex:63–64 (mcgill1994) | VERIFIED (abstract), with the open [CHECK] | Add Watt et al. 2022 (doi:10.1007/s11517-022-02609-w) and cite both |
| 15 | bib mcgill1994 | Given names differ from Crossref | Use initials |
| 16 | intro.tex:77 (faity2021) | VERIFIED | Remove the stale `% [CHECK faity2021]` comment |

Everything else in §2 is VERIFIED against the passage quoted there.
