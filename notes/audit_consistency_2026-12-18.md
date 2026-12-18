# Paper v2: consistency and copy-edit audit (2026-12-18)

Scope: `paper/v2/*.tex`, `tables/*.tex`, `figures/*.png|pdf`, compiled `main.pdf` (27 pp., built
17:24 from the current sources; every figure page was viewed). Numbers were checked against
`output/paper/paper_stats.csv`, `output/envs/b3_summary.csv`, `notes/decision.md` and
`data/Patients_details_MHH_extended.docx`. No file other than this one was edited.

Line numbers are source lines (`file:line`); PDF pages are `p.N`.

---

## A. Errors (wrong, contradicts the data or another part of the paper, or blocks submission)

**E1. Fig. 2 caption and Results say the stroke model does not lower the shoulder; it does.**
`results.tex:76-78` ("rather than by lowering the shoulder as the patients do") and Fig. 2 caption
`results.tex:204-205` ("not by lowering the shoulder"). The render itself shows 65° vs 73°, and the
paper's headline is that the model lowers the shoulder by 7.4°.
Replace in Results: "Figure~\ref{fig:renders} shows the two models at the sip: the stroke model brings
the lips to its lower hand by bowing the head, flexing the elbow and leaning sideways, and lowers the
shoulder by less than half as much as the patients do."
Replace in caption: "The stroke model lowers the hand partly by head flexion, elbow flexion and a
sideways trunk lean, and lowers the shoulder less than the patients."

**E2. Wrist condition: Methods say the wrist is held at neutral; Results say it is free at Pick.**
`methods.tex:68-70` ("the fingers are pinned and the wrist is held at neutral by its muscles ... because
freed it runs to its range limits") reads as applying to both instants, and Fig. 1 ("wrist held at
neutral") likewise. `results.tex:82-84`: "the wrist, which is free at Pick and has no passive stiffness
in the core model, at its flexion and deviation limits". Supplement S1 says only the sip wrist is held.
Replace in Methods: "The fingers are pinned. At Drink the wrist is held at neutral by its muscles (its
angle fixed, its equilibrium kept), because freed it runs to its range limits (D§13); at Pick it is
free, with MyoArm's own (near-zero) passive stiffness, and it does reach its limits in five patients
(Section~\ref{sec:res-stroke})." Fig. 1 box: "wrist held at neutral (Drink)".

**E3. Equilibrium equation is dimensionally inconsistent with the definition of A.**
`methods.tex:80-82` defines the columns of A as generalised force *per unit activation*; `methods.tex:88`
says "the actuators' moment per unit command in A"; eq. (1) writes `A(x) u + s = b(x)`. With
`a = M_c u`, equilibrium is `A(x) M_c(x) u + s = b(x)`. Either write that in eq. (1), or define
`\tilde A(x) = A(x)M_c(x)` and say "per unit command". Proposed eq.:
`\quad\text{s.t.}\quad A(x)\,M_c(x)\,u + s = b(x),\qquad M_c(x)\,u \le 1,`
and line 88: "where ... $A M_c u = b$ is static equilibrium ... (the actuators' generalised force per unit
activation in $A$)".

**E4. Symbol k used for two different gains.** `methods.tex:140` synergy gain `k = 0.891`;
`methods.tex:144-145` co-contraction "adds k of it ... k = 0.25". Rename the second:
"Drive to the elbow flexors adds a fraction $k_\text{cc}$ of it to the extensors and vice versa.
$k_\text{cc}=0.25$ is ...". Also `methods.tex:143`: K, g, e_s of the saturating form are undefined;
add "(g = 0.60, e_s = 0.10; K replaces $k\,e$)" or drop the formula and refer to D§15.

**E5. Sign conventions are never defined, yet signed values carry the argument.** Nowhere does the paper
say + lateral lean = toward the drinking arm, + forward lean = forward, + axial = turning left (D§6),
+ wrist medial = medial, wrist height/forward relative to what. Readers must infer "−12.3° = away from
the arm" and that a bench change of "+9.8°" *reduces* the lean (`results.tex:166-167`, `172`).
For the replication (mirrored left arms) "toward the arm" also needs stating.
Add to Methods, Validation (after `methods.tex:158`): "Signs: forward lean +forward; lateral lean
+toward the tested arm's side (so negative = away from the arm); axial rotation +toward the
contralateral side; wrist positions are the styloid midpoint relative to the glenohumeral centre in
the chair frame (height +up, forward +anterior, medial +toward the midline). Mirrored left arms use the
same conventions after mirroring."

**E6. Wrist height/forward/medial reference is undefined, and the Fig. 3 caption is contradicted by
the panel.** Table 2 gives healthy Pick wrist height −210.7 mm and Drink +105.4 mm with no reference
point (it is styloid midpoint minus the shoulder, D§15 "Why the healthy hand is 24 mm too low").
Fig. 3 caption (`results.tex:213-214`) says Pick wrist height "fits by construction", but the panel
shows RMS 7.9 mm, bias −5.9 mm, because the target is in the chair frame and the measure is relative to
the model's shoulder, which sits 45–72 mm off. Fix with E5's definition, and caption: "Pick follows the
measured wrist target (chair frame), so wrist height differs only through the model's shoulder
position."

**E7. Healthy elbow ext/flex ratio range attributed to the wrong sources.** `discussion.tex:74-75`:
"0.71--0.90 in healthy adults~\citep{dewald2001,mccrea2003}". Per D§15 (Ellis-loads row) Dewald &
Beer's non-paretic arms give 0.73–0.75 and McCrea's healthy 0.74; 0.71–0.90 is Danneskiold-Samsøe 2009,
which is not in the bibliography. Replace: "against 0.73--0.75 in Dewald and Beer's non-paretic arms
and 0.74 in McCrea's healthy subjects~\citep{dewald2001,mccrea2003} (0.71--0.90 across sex and age in
population norms~\citep{danneskiold2009})" and add the bib entry.

**E8. Missing citations for numerical model inputs.** `methods.tex:61-62`: trunk strengths "flexion 137
and extension 313 N m, seated men aged 40–59; lateral bending and axial rotation from published ratios"
have no citation (D§11: Danneskiold-Samsøe et al. 2009; Pan et al. 2025). Neither is in
`references_v2.bib`. Add both.

**E9. Unresolved [CHECK] markers visible in the PDF (4).** `intro.tex:121-122` (cost/duration of
exoskeleton trials), `intro.tex:143` (code availability), `intro.tex:146-148` (literature search; also
points to `related_work.md`), `methods.tex:64` (McGill via Watt 2022). Plus the hidden
`intro.tex:165` `% [CHECK faity2021]`. The abstract's first sentence ("tested on patients late and at
high cost") rests on the unsupported intro claim (`intro.tex:121`). Resolve or remove before submission;
for McGill cite the secondary source explicitly: "...from in-vivo measurements~\citep{mcgill1994}, as
tabulated by \citet{watt2022}".

**E10. "D§n" references are unreadable to a journal reader.** ~35 occurrences (`methods.tex`,
`results.tex`, `discussion.tex:52,54`, Supplement S1) point to `notes/decision.md`, which the paper
never introduces. Either define once (Methods, first paragraph): "Each design decision, with its
evidence, is recorded in a dated decision log released with the code (Additional file 2); D§n refers to
its section n." and ship it as an additional file, or remove them. Same for code paths in running text
(`results.tex:46,72,101,118,125`; `methods.tex:215`), which belong in Availability or the supplement.

**E11. D§ pointers that go to the wrong section.**
- `methods.tex:41` "(D§11)" for trunk angles relative to rest and the chair frame: the definitions are
  in D§6 (trunk = change from rest) and D§11c (chair frame). Replace with "(D§6, D§11c)".
- `methods.tex:63` "D§11c" for trunk strengths: the row is in D§11. Replace with "D§11".
- `methods.tex:133` "(D§12)" for the Dewald weakness: D§12 defines weakness as factors, but the switch
  to Dewald & Beer is in D§14 (2026-11-28; Supplement S1 row 3). Replace with "(D§12, D§14)".
- `discussion.tex:54-55` "(D§13, Supplement S1)" for the head-held-at-extension test: Supplement S1 has
  no such row. Either add a row to Table S1 (2026-11-27, head held at −31.3°: healthy postures
  unreachable; one calibrated head angle instead; visible: yes) or drop "Supplement S1".

**E12. Abstract over JNER's 350-word limit.** Structured abstract is ~438 words (PDF text,
Background–Conclusions). Cut ~90 words; candidates: the methods sentence on structural choices, the
Ellis/limit sentence, the replication's repeated-errors clause.

**E13. JNER structure and declarations incomplete.** `main.tex:34-39` has "Availability of data and
materials" and one placeholder "Declarations". JNER requires, under "Declarations": Ethics approval and
consent to participate; Consent for publication; Availability of data and materials; Competing
interests; Funding; Authors' contributions; Acknowledgements (plus "List of abbreviations" before
Declarations when abbreviations are used). JNER research articles also use "Background" (not
"Introduction", `intro.tex:3`) and "Conclusions" (not "Conclusion", `conclusion.tex:2`). Proposed
`main.tex` block:
```
\section*{List of abbreviations}
BCa: bias-corrected and accelerated; CI: confidence interval; EMG: electromyography; FMA(-UE):
Fugl-Meyer Assessment (upper extremity); IK: inverse kinematics; MHH: Medizinische Hochschule
Hannover; PCSA: physiological cross-sectional area; RMS: root mean square; SD: standard deviation.
\section*{Declarations}
\subsection*{Ethics approval and consent to participate}  [to be completed: MHH ethics approval of the U-Limb recordings; secondary analysis]
\subsection*{Consent for publication}  Not applicable.
\subsection*{Availability of data and materials}  (move current text here)
\subsection*{Competing interests}  [to be completed]
\subsection*{Funding}  [to be completed]
\subsection*{Authors' contributions}  [to be completed]
\subsection*{Acknowledgements}  [to be completed]
```

**E14. Figures are not numbered in order of first citation.** First citations: Fig. 1 (`methods.tex:42`),
Fig. 3 (`results.tex:36`), Fig. 4 (`results.tex:53`), Fig. 2 (`results.tex:76`). JNER requires
citation order. Either cite Fig. 2 in Section 3.2/3.3 first sentence, or move `fig:renders` after
`fig:diff` (renumber).

**E15. "Primary measure ... confirmatory" for the *measured* difference is not valid as worded.**
`methods.tex:162-165`, `results.tex:24-28`, Table 2 caption: Drink shoulder elevation was chosen "as the
largest significant measured difference at that time". A p value for a difference chosen *because* it
was significant is not a confirmatory test of that difference; what was pre-specified is the measure on
which the *model* is judged. Replace `results.tex:24-28` with: "Drink shoulder elevation was named
before any deficit was implemented as the measure on which the model is judged (Section 2.6); it was
chosen after the measured group differences had been seen, so its p value, like the others, is
descriptive. If it is pooled with the eleven other Drink measures and Holm-adjusted, only Drink wrist
height remains below 0.05 ($p_\mathrm{Holm}=0.028$; shoulder elevation 0.104; at Pick none)." Adjust
Table 2 caption ("Only Drink shoulder elevation is a confirmatory test") and Table S2 caption
accordingly ("primary model-evaluation measure").

**E16. "The replication's patients used their non-dominant arm" is wrong for one patient.**
`discussion.tex:132` vs `results.tex:98` ("Five of the six"; S2 is left-dominant per the patient
file). Replace "its patients used their non-dominant arm" with "five of its six patients used their
non-dominant arm".

**E17. Hand-size conclusion contradicts the hand-gap CI.** Abstract Conclusions (`abstract.tex:30-31`)
"reproduce the direction, not the size, of the patients' lower shoulder and hand" — but the hand gap is
30.7 [−8.6, 67.2] mm (`results.tex:59-60`: interval includes zero). Replace: "Literature deficits
reproduce the direction of the patients' lower shoulder and hand at the sip, but less than half the
shoulder drop, not their forward hand position, and partly through compensations the patients do not
use."

**E18. Fig. 1: the "segment scaling" arrow points to the Deficits box.** (p.5; dashed arrow from
"Inverse kinematics" lands on "Deficits (literature)".) Segment scaling feeds the musculoskeletal model.
Redraw the arrow to "Musculoskeletal model" (or label the arrow's target clearly). The Deficits box text
"weakness (Dewald & Beer 2001)" touches the box border; "all groups" should be "both models".

**E19. Stroke model axial rotation value.** `results.tex:64` "7.5° ([4.1, 10.2])"; `paper_stats.csv`
gives 7.449 and Table S2 prints 7.4. Replace with "7.4°".

**E20. Hyperlinks of Tables S1/S2 go to Tables 1/2.** Log: "destination with the same identifier
(name{table.2})". `main.tex:47-48` resets the counter without a hyperref counter. Add after line 48:
`\renewcommand{\theHtable}{S\arabic{table}}` (and `\theHsection` likewise if sections are linked).

**E21. Stray space before comma.** `intro.tex:97-98`: `...mcpherson2022}` newline `, and` renders
"2022) , and" (PDF p.2). Join the lines: `...mcpherson2022}, and agonists are`.

---

## B. Inconsistencies (terminology, numbers, scope stated differently in different places)

**I1. "Controller" means two different things.** The patient's posture optimiser is called "posture
controller" (abstract:4, discussion:5, conclusion:3), "controller" (intro:168, Fig. 1 box, S1
"Controller frozen"), "posture solver" (intro:183, Discussion "Pick tests little"), "static posture
optimiser" (abstract:10, Fig. 1 caption), "simulated patient" (methods §2.4 title); the device side is
"assistance law" (methods:197), "reference laws" (methods:204), "reference controllers" (results:161,
Fig. 8 caption, intro:210), "controller designer" (abstract). Recommend: "posture optimiser" for the
patient model throughout; "assistance law" for the device; keep "controller" only in "exoskeleton
controller". Fig. 1 box "Controller" → "Posture optimiser"; Fig. 8 caption "three reference
controllers" → "three reference assistance laws"; `results.tex:161` heading → "The bench with three
reference assistance laws".

**I2. Assistance-law symbol.** Methods `methods.tex:197` writes $\tau(P,x)$; Fig. 1 writes τ(q). $P$ is
never defined. Use one symbol ($\tau(x)$) and define its arguments.

**I3. "Pre-registered" vs "fixed in advance".** Abstract:23 "pre-registered replication"; results:87
"fixed before any of them was examined (D§17)"; discussion:130 "analysis fixed in advance". There was no
public registration (the plan is a dated row in the project's decision log), and the left-arm IK had
been run (provisionally) before the plan's analysis. Use one wording everywhere: "a replication whose
analysis plan and success criterion were recorded before any left-arm stroke − healthy comparison was
computed". Drop "pre-registered".

**I4. The replication is in the abstract and Results but missing from Methods, Introduction and
Conclusions.** `methods.tex:10-11` says "we used right arms only"; the mirroring, labelling, cohort
(6 patients, 18 trials; FMA 14–20 — S20 scored 14, below the main cohort's 16–20; ages, chronicity) and
criterion appear only in Results. Add a Methods paragraph ("Replication on left arms", in §2.1 or §2.6),
update `methods.tex:10-11` ("...we used right arms for the main analysis; the left-arm patients form a
replication cohort, Section X"), add a clause to the contributions list (`intro.tex:183-190`), to the
roadmap (`intro.tex:208-210`), to Limitations (`discussion.tex:117-118` gives only "7 patients") and to
the Conclusions.

**I5. Left-arm healthy trials.** `results.tex:90` "All 30 trials passed the IK acceptance (marker RMS
3.8 mm healthy, 3.9 mm stroke)": the reader is never told there are 2 left-handed healthy subjects
(6 trials) or why they are not the comparison group. Replace: "All 30 left-arm trials (2 left-handed
healthy subjects, 6 trials; 8 patients, 24 trials) passed the IK acceptance (marker RMS 3.8 and
3.9 mm). The two perinatal strokes (S6, S18) were excluded as in the main cohort, leaving 6 patients;
as planned, they were compared with the 18 right-arm healthy subjects."

**I6. Ellis load limit: 12.5% vs 17%.** Abstract:28 and results:145 "held only the 12.5% load";
discussion:85 "raises the load the model can hold from 17 to 29% of its maximal abduction, removing the
synergy to 32%". The 17/29/32% come from a separate feasibility search (D§15, linear program, elbow
110°) and "its maximal abduction" is the model's own maximum, not Ellis's normalisation. Replace in
Discussion: "in a finer feasibility search at the protocol's elbow angle the largest load with a static
equilibrium is 17\% of maximal abduction; halving TRIlong's passive force raises it to 29\%, removing
the synergy to 32\%, and neither reaches the 50\% the patients held."

**I7. Prange support level.** `methods.tex:191-192` "(ii) \citet{prange2009nnr}: muscle activity under
0, 50 and 100\% gravity support of the shoulder" reads as Prange's protocol; `results.tex:157` and
Fig. 7b say Prange's support fraction was not reported. Replace: "(ii) \citet{prange2009nnr}: the
reduction of muscle activity under gravity compensation of the arm (support fraction not reported). We
simulated 0, 50 and 100\% gravity support of shoulder elevation at Pick, the nearest instant of our
task to their table-top reaching, with the measured wrist target and the trunk held."

**I8. Hard-coded "Prange et al." vs "(2009a)".** Two Prange 2009 papers are cited, so natbib prints
"2009a" (Fig. 7 caption) but `methods.tex:192` and `results.tex:156` print "Prange et al." with no
year. Use `\citet{prange2009nnr}`. Same for hard-coded refs in Table S1 (`McCrea et al.\ (2003)`,
`Dewald and Beer (2001)`, `Ellis et al.\ (2007)`): use `\citet`.

**I9. EMG "every recorded channel".** `results.tex:134`: 12 channels were recorded, 10 analysed (APB,
ADM have no counterpart). Replace with "in every one of the ten analysed channels".

**I10. IK agreement summary.** `results.tex:12` "$r$ 1.00 for elbow and trunk": Table 1 stroke trunk
lateral lean is 0.98. Replace "$r$ 0.98--1.00 for elbow and trunk".

**I11. Dynamic replan agreement overstated for the elbow law.** `results.tex:177-181` "reproduced the
static bench's change under every reference law ... 1.08 for the elbow torque". `b3_summary.csv` gives
the elbow-law replanned ratio median 1.10 (all 7) with range 1.03–3.8 in decision.md (excluding S3:
≤3.8). The 0.999/0.996 values are not in `decision.md` (which gives medians 1.00, ranges
0.985–1.013) or in `b3_summary.csv` (1.007/1.002 over 7). State the subset and source: "(median ratio
of changes over the five feasible stroke models, dynamic/static: 1.00 for 50\% and 100\% gravity support
(range 0.985--1.013), 1.08 for the elbow torque (range 1.03--3.8))" and soften "reproduced ... under
every reference law" to "reproduced the static change for gravity support and approximately for the
elbow torque". Also remove the nested parentheses "(the healthy models were run with the path fixed
only) (ratio of changes, ...".

**I12. Supplement S1 is not the complete list Methods says it is.** `methods.tex:122-124` "Supplement S1
lists each". Missing structural decisions taken with the patient comparison visible: linear synergy
kept as core and saturating form made a sensitivity mode (2026-12-16, D§15); passive triceps kept
unchanged after the ×0.5 sensitivity (2026-12-17, D§15); MyoArm not modified for the two upstream
discrepancies (2026-12-18, D§15); head held at −31.3° rejected (2026-11-27, D§13, see E11). Also the
Methods list omits the drive cap, which S1 includes. Add the rows; align the Methods list.

**I13. Saturating synergy results appear only in the Discussion.** `discussion.tex:36-38` ("removes
the lean but leaves the hand high, cannot hold the sip with its default parameters") reports results
not shown in Results or Supplement. Add a sentence (with numbers) to Results or a supplementary table,
or cut to "(D§14--15)".

**I14. Ablation cost vs sensitivity cost.** Results:104-110 (Fig. 5) give the stroke model's cost 8.2
(first trials) and healthy 2.2; results:124-125 give "healthy 2.3 to 1.1, stroke 5.2 to 2.5". The
two stroke costs (8.2 vs 5.2) are on different trial sets/averages and are not explained. State the
basis in the triceps paragraph, e.g. "(mean over all trials)", or report the same basis.

**I15. Terms for the trunk and wrist measures differ between tables.** Table S2 "chest forward
displacement" vs Table S3 "trunk displacement" vs Results:23 "the chest 8.5 mm further forward";
Table S2 "pronation--supination" vs S3 "pronation-supination"; text "sideways lean" vs tables "trunk
lateral lean"; "wrist height" vs "hand" in Abstract/Discussion. Pick one per measure (suggest "lateral
lean (sideways)" once, then "lateral lean"; "chest forward displacement"; use "wrist height" where a
number is given).

**I16. Cost reduction rounding.** Abstract:30 "39% ... and 65%"; Discussion:101 "about 40%"; Results
39.1 and 65.1. Use 39% in the Discussion as well.

**I17. Fig. 3 trunk panels vs Results.** `results.tex:40-42` says trunk biases are "not interpretable"
(model absolute, measured relative to rest), but Fig. 3 prints RMS and bias for the four trunk panels
without that caveat. Add to the caption: "Trunk: model angles are absolute and measured angles are
changes from rest, so trunk RMS and bias are not interpretable."

**I18. Fig. 7 caption omits the 40° horizontal adduction** given in `methods.tex:186`. Caption (a): "at
90° abduction and 40° horizontal adduction with the forearm horizontal".

**I19. Fig. 8 caption omits first trials.** Methods:204 says bench runs use each subject's first trial.
Caption: "... healthy model on the first trial of 18 healthy subjects (open) and stroke model on the
first trial of 7 patients (hatched) ...".

**I20. Discussion "MoBL-ARMS ... the same 0.42 ratio"** (`discussion.tex:77`) while MyoArm's is 0.41.
Replace "the same 0.42 ratio" with "a similar ratio (0.42)". Also `discussion.tex:72`: "The model's
elbow extension/flexion strength ratio (0.29)" → "The stroke model's ...".

**I21. "Holding the head upright removes the hand bias"** (`discussion.tex:55`): D§15 shows −15.9 →
+12.2 mm, i.e. reverses it. Replace "removes the hand bias" with "reverses the hand bias (−16 to
+12~mm, first trials)".

**I22. Introduction roadmap omits the dynamic environment and replication.** `intro.tex:208-210`:
"...the arm-support experiments and three reference controllers on the bench." Replace with "...the
left-arm replication, the per-deficit ablation, the arm-support experiments, three reference assistance
laws on the bench and the dynamic environment."

**I23. Methods do not describe two analyses reported in Results.** The movement-time search
(`results.tex:185-190`, "Searching for the shortest movement time ...", D§16 design C2) and the
Pick→Drink path comparison (median r, RMS; `results.tex:191-194`) have no Methods description. Add two
sentences to "Dynamic environment" (`methods.tex:207-215`).

**I24. Fig. 4b p-value placement.** In panel (b) "p=0.012" for trunk forward lean is printed between the
lateral- and forward-lean rows; it reads as belonging to either. Align each p label with its row.

**I25. Fig. 5 measured reference lines vs model points.** Model dots are first trials; the dashed lines
are means over all trials of all subjects (`paper_stats.csv`). Caption: "Dashed: measured means over all
trials (patients orange, healthy blue)". Neck panel has no measured line: add "neck not measured".

**I26. Limitations miss two documented limits.** (a) The torso and head are not scaled per subject
(D§13), which is why the model "barely varies between subjects" (Results 3.2); (b) spasticity is not
modelled (the Introduction discusses spasticity models; readers will ask). Add to `discussion.tex:120`:
"Only the arm is scaled; the torso and head are the reference body's. Spasticity is not modelled, as the
posture model is quasi-static."

**I27. "30 activities of daily living"** (`methods.tex:9`): tasks 1–10 of the protocol are intransitive
gestures (D§10). Replace with "30 tasks (gestures and activities of daily living)".

**I28. "Place" undefined.** `results.tex:88` "Pick, Drink and Place frames": Place is never defined
(Methods defines Pick and Drink only). Either define in §2.1 ("and the glass returned to the table,
*Place*") or drop "and Place".

**I29. "Dewald-cohort patient, more impaired in the hand than the MHH patients"** (`methods.tex:151`):
an impairment comparison across a 66-point and a 20-point scale. It is supported by Miller & Dewald 2012
(D§14), not by the scores. Add the citation and basis: "more impaired in the hand than the MHH
patients, whose hand items are near ceiling~\citep{miller2012}" — and keep it clear no score is mapped.

---

## C. Style (language, repetition, hedging, figure quality)

**S1. Repetition in 3.1.** `results.tex:17-18` already gives "exact permutation $p=0.003$, BCa interval
[−28.9, −7.7]°"; `results.tex:25-26` repeats both. Delete the repeat (see E15 replacement).

**S2. Long sentences** (>45 words) to split: `intro.tex:143-148` (54 words + [CHECK]); `methods.tex:20-25`
(EMG, 73 words); `methods.tex:31-35` (model scaling, 66 words); `methods.tex:162-171` (primary measure
and permutation, two sentences of 50–68 words); `methods.tex:172-176` (synergy gain interval). Proposed
for the last: "The one parameter uncertainty we propagated is the synergy gain's. The stroke model was
rerun at Drink with the gains that reproduce the ends of Dewald and Beer's 95\% interval of secondary
elbow flexion (0.67--1.04). The lower end gives 0.702. The model cannot exceed 0.95, reached when the
coupled drive hits 1 at gain 1.000, so the upper end is unreachable and we used 1.000."

**S3. Grammar.** `results.tex:61` "where the patients' moved 36 mm forward" → "where the patients'
hands moved 36 mm forward"; `results.tex:97` "where the patients' moved forward" → "where the patients'
hands moved forward". `results.tex:22-23` "...the trunk 1.3° more forward (p=0.012), and the chest" →
"...the trunk 1.3° more forward (p=0.012) and the chest". `results.tex:9` "(7, 18)" → "(7 patients, 18
trials)". `results.tex:17` "(71.4 vs 52.5°" → "(52.5 vs 71.4°" (patients first, matching "patients held
... lower").

**S4. Undefined abbreviations.** MHH (never expanded), EMG, IK (used from `methods.tex:38`, Table 1, but
never introduced), PCSA (`methods.tex:90`), MCP (Fig. 2 README only), MWU (Table S3 header), RMS, SD. Define at first use and in the
abbreviation list (E13).

**S5. Overclaim in the abstract Conclusions.** "its directions, not its magnitudes or muscle-level
outputs, are what a controller designer can rely on" — Results 3.6 say gravity support's predicted
changes are largely the model's own lean artefact, and the hand-forward direction is wrong. Replace:
"Only the directions of the shoulder and hand changes have support in patient data; the bench reports
every result with the model's tested scope and known failures."

**S6. Structure.** The replication's outcome sits under "Future work" (`discussion.tex:130-133`); move
it to a Discussion paragraph (e.g. end of "What the model gets right") and keep only the dominance
confound as future work. Section "What the model gets right" opens with what is *not* robust
(`discussion.tex:17-19`); lead with the finding.

**S7. Hedging/precision.** `discussion.tex:41` "so a large error there is unlikely" — the sip elbow
(~130°) is outside every published range (`results.tex:118-119`); replace with "so a large error at the
sip's shoulder elevation is not indicated by the data available, which stop at 110° of elbow flexion".
`methods.tex:190-191` "An elbow of 70°, an earlier reading of the protocol made before the full text
was checked, is kept as a sensitivity" → "A second elbow angle (70°) is reported as a sensitivity."
`methods.tex:79` "barrier term" vs `methods.tex:90` "force-reserve penalty": use one name.

**S8. Abstract methods wording.** `abstract.tex:11-12` "both models share an elbow co-contraction
measured in the healthy subjects' EMG" → "calibrated on the healthy subjects' EMG" (the gain is fitted
to match the EMG ratio, not measured).

**S9. Units/format.** Text uses °, figures "deg" and hyphen-minus ("-6 deg" in Fig. 2); use the minus
sign and ° in figures. `discussion.tex:91` "4–7 cm" vs `results.tex:44` "45–72 mm": use mm.
Abstract CI given as magnitudes "(95% CI 5.7–9.2)" while the body uses signed [−9.2, −5.7]: use signed
in both.

**S10. Figure quality.**
- Font size at print: figures are inserted at \linewidth (160 mm). Fig. 3 (6.68 in native, ×0.94),
  Fig. 5 (×0.95), Fig. 8 (×0.94) have tick labels and panel titles of roughly 5–6 pt at print; Fig. 4
  (7.12 in native, ×0.88) about 5.5 pt. Fig. 6 is drawn at 4.34 in and enlarged ×1.45, so its fonts are
  ~2× those of its neighbours. Redraw all at final width (JNER: 85 mm or 170 mm) with ≥7 pt text and
  one font size scheme.
- Fig. 2: text annotations overlap the pelvis/ribs in the side views; the label "(23)" vs caption
  "healthy subject 23" — use the same ID style as patients (e.g. "H23"). The figure is 3.37 in native
  (raster renders) enlarged ×1.87: check render resolution in the PDF.
- Fig. 1: smallest box text ~6 pt; the Deficits box text overflows (E18). No arrow from "Measured
  posture" to "Evaluation" although the evaluation compares with it; replication and dynamic environment
  absent from the diagram.
- Fig. 5: x-tick labels hyphenated ("weak-ness", "syn-ergy"); use "weakness", "synergy" on two lines
  without hyphens, or abbreviate in the legend.
- Fig. 6: asterisks sit below the measured points and can be read as data; place them above the axis
  labels or in a row at the top.
- Colour: the blue/orange (and green/black in Fig. 7) palette is colour-blind safe, and every series also
  differs by marker or hatch. Fig. 4's grey "no deficit" squares are light on white; darken.

**S11. Figures all float to pp. 21–25,** far from their first citation. For review, use `[tbp]` and
`\FloatBarrier` per section, or (JNER) submit figures as separate files and keep only captions in text.

**S12. Table S3 header "$p$ MWU"** → "$p$ (Mann--Whitney)".

---

## Checked and consistent (no action)

- Project rules: MHH score always "of 20" / "20-point partial"; never compared numerically with the
  66-point scale; no "severe"; cohort 7 + 18 (+6 replication) always as people; trials quoted only as
  trials; trunk angles stated as relative to rest (methods:39-41, results:40-42, discussion:46-47, S2
  caption); MyoArm = upstream `myo_sim` 0.2.5 loaded unmodified.
- Demographics vs patient file: 4 men / 3 women; age 36.65–67.24 y (paper 36.7–67.2); chronicity
  2.3–8.5 y; FMA 16–20, mean 18.7; exclusions S5 (age 4.7) and S14 (perinatal); replication S6, S18
  perinatal; S2 left-dominant (5 of 6 non-dominant).
- Table 2 and Table S2 gaps equal full-model minus measured differences in every row (±0.1 rounding);
  Table 2 vs Table S2 vs Table S3 CIs and p values agree; Holm values (0.028, 0.104, Pick ≥0.139) agree
  with text; 480 700 = C(25,7).
- Fig. 3 RMS/bias labels match Results 3.2 (−1.6/+1.6°, +3.2/7.0°, −24.3/46.7 mm, +28.2°, −27.6°,
  −44/−48°). Fig. 4 points match Table 2. Fig. 5 values match Results (83.5, 81.0, 65.5, 72.2°;
  −24.2, −18.3°; 103.2, 64.8, 34.5 mm; cost 2.2/5.7/8.2/11.5). Fig. 6 ratios and asterisks match Results
  3.4 (eight defined ratios, ECU and FCR undefined; ρ 0.43, p 0.29). Fig. 7 values match Results 3.5
  (1.55/1.29; 1.85, 3.46; 2.14, 2.71; 27/30/14 and 0/10/7%; BR 122/144%). Fig. 8 bars match Results 3.6.
- Replication numbers (abstract, results:92-101) match D§17. Synergy-gain range (results:69-74), passive
  triceps sensitivity (results:112-126) and Ellis diagnostics (discussion:69-88) match D§15 apart from
  the items above.
- Cross-references `\ref`/`\cite` all resolve (no "??"; no natbib warnings in the last build).
