# Referee report

**Manuscript:** "A stroke-impaired musculoskeletal arm, evaluated against drinking kinematics, as an open
test bench for upper-limb exoskeleton controllers" (draft of 21 Dec 2026)

**Journal:** Journal of NeuroEngineering and Rehabilitation, Research article

**Recommendation: major revision**

Line numbers refer to the line-numbered PDF compiled from commit `9ff6d94`; `verification_report.md` §10
maps them to the current branch PDF. My claims about the code and
outputs come from checks I ran myself. The scripts are in `review_r3/scripts/` and the numerical
verification is in `verification_report.md`.

---

## 1. Summary of the submission

**What the authors did:**
- Added two literature-derived deficits to MyoSuite's MyoArm, seated, with a torque-driven trunk and a
  free neck:
  - per-muscle weakness fitted to Dewald & Beer's (2001) paretic/non-paretic strength ratios;
  - a linear, posture-dependent flexor synergy with its gain matched to Dewald & Beer's secondary
    elbow-flexion torque.
- Chose postures by a two-level static optimisation (Eq. 1):
  - inner: a convex activation problem solved through its dual;
  - outer: SLSQP over the posture;
  - calibrated on 18 healthy subjects.
- Compared the model with 7 right-arm chronic stroke patients at the sip of a drinking task.

**Main findings:**
- The model reproduces the sign of the patients' lower shoulder (−7.4° vs −18.8° measured) and lower
  hand (−47 vs −77 mm).
- It adds a sideways trunk lean, an axial rotation and a backward hand that the patients do not show.
- The size of the effect depends on whether the synergy gain matches the patients' total coupling
  (0.891) or their excess over controls (0.430). At 0.430 the predictions shrink to −3.1° and −9 mm.
- A replication on 6 mirrored left-arm patients, with a plan written in advance, confirms the sign.
- Two published arm-support experiments are simulated without fitting.
- The model is offered as an open static bench (with a dynamic, CMC-based variant) for exoskeleton
  assistance laws.

**Strengths:**
- The work is careful and unusually candid: failures are reported as results and the development
  history is disclosed (Table S1).
- The measurement pipeline is well documented.
- The question matters for the rehabilitation-robotics community.

**Why major revision:**
- The central claim, that literature deficits reproduce the direction of the patients' posture, is
  weaker than the abstract suggests: the direction survives only in sign, it depends on a calibration
  choice, and the measured "two directions" are effectively one.
- The model's trunk outputs are driven by identifiable artefacts of the cost function and of MyoArm's
  passive properties. The bench as offered cannot yet separate these from deficit effects.
- Several reporting gaps must be closed before the bench can be recommended to controller designers.

---

## 2. Major comments

### M1. Independence of the test: "no parameter was fitted to the patients" is true but not sufficient

The authors disclose (PDF l.246–248, Table S1) that 12 of 13 structural choices were made with the
patient comparison visible:
- the Drink target;
- the weakness source;
- the wrist condition;
- the synergy's trigger axis;
- the neck;
- the healthy model's couplings.

Two of them changed the sign or the size of the primary result:
- **Trigger axis.** The thorax-anterior trigger raised the patients' shoulder by **+26.6° against
  −18.8° measured** (Table S1, row 2026-11-30). It was replaced by the arm-elevation axis, which lowers
  it. The one property the paper claims the model gets right was set by a choice made after seeing
  that property.
- **Free neck.** Freeing the neck at the sip moved the predicted shoulder difference from −3.2° to
  −7.3° and the wrist difference from −25 to −50 mm (decision log, 2026-12-01).

The primary measure (Drink shoulder elevation) was named on 2026-11-20, after the IK of all trials had
been run. The cohort exclusion of S5/S14 was decided a day earlier (2026-11-19 08:33). That was eight
hours after a stroke − healthy EMG co-contraction comparison that included them had been computed
(commit `503b2f0`: gain 0.25 vs 0.64, p = 0.015). The Methods' "excluded before any analysis" was
therefore inaccurate (verification E10; corrected on the branch to "before any model was compared with
the patients"). The rule itself, excluding childhood and perinatal strokes, is principled. The paper says the primary measure
was "the largest significant difference" (PDF l.305–309), which is honest, but it means the reported
p-values are conditional on a selection. After Holm correction the primary measure is not significant
(p = 0.104, PDF l.404).

"No parameter was fitted to the patients" is therefore correct for numerical parameters but not for
model structure. The abstract's wording (l.15–16) is fair. The Discussion and Conclusions should not
present the right-arm agreement as an out-of-sample test.

**Requested:**
1. A specification-curve analysis of the primary measure over the visible structural choices: at
   least the trigger axis, the neck (free / held at 0° / held at +10°), the wrist (held / locked) and
   the synergy gain (0.891 / 0.430). Report the predicted shoulder and hand differences for each
   combination. The repository already has most of these runs (decision log §13–15). A table would
   show how much of the result is structure.
2. State explicitly which result was not available to the developers when the model was shaped. As
   far as I can tell that is only the left-arm replication and the two arm-support experiments.
3. The replication plan is "time-stamped in the project's git history" (PDF l.343). A local commit
   is not a public registration. Archive the plan with its commit hash (e.g. OSF/Zenodo) and cite it,
   or describe it as an internal plan.

### M2. The synergy calibration decides the result, and the "total" calibration double-counts

At the core gain (0.891), the weakened model reproduces Dewald & Beer's patients' total secondary
elbow flexion (0.85 of maximum). The healthy model scores 0.00 on the same test, so the modelled
stroke − healthy coupling (0.85) is about twice the measured stroke − control excess (0.41).

The 0.00 is a protocol artefact. `calibrate.secondary_elbow_flexion` commands only muscles with a
positive abduction action, so a model without a synergy scores 0 by construction. Dewald's controls
produce 0.44 through normal biarticular mechanics and co-activation.

At the excess-matched gain (0.430):
- the lean disappears;
- the shoulder difference falls to −3.1° (16% of the measured −18.8°);
- the hand difference falls to −9 mm (12% of −77 mm).

The response is not monotone in the gain: −3.1, −7.2, −7.4 and −6.3° at 0.43, 0.81, 0.89 and 0.99.
The paper's argument for keeping 0.891 ("fixed before the analysis") is procedural, not scientific.

**Requested:**
1. Either show that the healthy model under a Dewald-like protocol (all muscles free to hold the elbow
   isometric at maximal abduction effort) produces the controls' 0.44, and calibrate the excess on
   that basis, or present both gains as co-primary and state that the magnitude is not identified by
   the available data.
2. Explain the non-monotone gain dependence. I suspect it comes from the drive structure: received
   drive saturates on some targets, and the head/trunk trade-offs change branch.
3. The abstract and Conclusions should give the excess-matched numbers next to the core ones,
   as the Results do.

### M3. The two "directions" reproduced are one measured dimension, and the model reaches it partly by another route

Across the 25 subjects, measured Drink shoulder elevation and wrist height correlate at r = 0.94
(within groups: healthy 0.91, stroke 0.94). The measured hand lowers by 3.4–4.1 mm per degree of
shoulder elevation. "Lower shoulder and lower hand" are therefore effectively one observation.

The model's hand moves 6.3 mm per degree of shoulder change, and within groups the model shows no
shoulder–hand relation (r −0.21 healthy, 0.32 stroke). Part of the model's lower hand comes from the
head: the stroke model bows the head 16.9° more, and the paper itself calls the head bow an artefact
(§4, "The head bows instead of tilting back").

Across all twelve Drink measures the model's sign agrees with the measured sign in 5 of 12 (Table S2).
Eleven of the twelve model differences have intervals excluding zero, against 3 significant measured
differences. The model also gets wrong the sign of one of those three significant measured differences
(wrist forward).

"Controller designers can use its directions, not its magnitudes" (abstract l.31, §4.4) is not
supported as a general statement.

**Requested:**
- Make the guidance measure-specific: list which outputs have the measured direction (shoulder
  elevation / hand height) and which do not (trunk lateral lean, axial rotation, wrist forward and
  medial, elbow).
- Decompose the predicted hand-height difference into shoulder, elbow, head and trunk terms. The
  authors already have such a decomposition for the healthy bias (`sip_hand_height_terms.csv`).

### M4. The trunk lean is an artefact of the cost structure and of MyoArm's passive properties: the mechanism is identifiable

The paper offers four candidate explanations for the spurious lean (§4, PDF l.630–648). My checks
point to two concrete mechanisms.

**(a) The force-reserve term makes active trunk torque L1-priced near zero, while passive tissue
torque is priced quadratically.**
- The reserve term is w·u/(1−u), with slope w = 0.3 at u = 0. Each actuator's cost therefore rises
  linearly from zero activation.
- J_pas charges passive trunk and neck moments as Σ c_d (τ/τ_max)², which has zero marginal cost at
  zero passive moment.
- The trunk is driven only by antagonist pairs of torque actuators. The optimiser therefore leans the
  trunk until passive tissue carries the load whose marginal cost equals the actuators' threshold
  cost.

I verified this at the Drink optimum of one healthy and one stroke solve (`check_kink_trunk.py`):
- **Healthy 01_12_1:**
  - both trunk-forward actuators are exactly off, as are both lateral benders;
  - the required net generalised force on those coordinates is 0.000 N m, so passive tissue balances
    gravity exactly;
  - the multipliers sit on the activation threshold (s_i / (c_i w) = 0.997 and 0.999).
- **Stroke S1_12_2:**
  - the forward pair is off in the same way;
  - at its −19.8° lateral lean, passive tissue carries 17.4 N m of the lateral moment, and the
    active bender only the remaining ≈ 10 N m;
  - the McGill stiffness used is measured only to 16–24° and extrapolated beyond (the code says so).

**(b) TRIlong's passive shoulder-rotation moment.** At the predicted sip postures it is 8.0 N m
(healthy model) and 9.2 N m (stroke model); the total passive rotation moment is 9.2 and 10.5 N m
(`passive_task_postures.csv`).
- At the healthy subjects' *measured* sip posture, the same muscle gives only 2.3 N m.
- The model rotates the shoulder 21.2° further than measured at the sip (healthy-model bias, RMS
  25.2°; `full_model.csv`). That bias appears in Fig. 2's panel annotations but not in the text.
- The model therefore chooses a posture that stretches TRIlong, and then carries the resulting load.
- The Discussion attributes this routing to MyoArm (moment arm 21–35 vs 5–8 mm in MoBL-ARMS) and
  discusses it only for Ellis's posture.
- Explanation (iii) dismisses the passive triceps using only its elbow component ("within about 30%"
  of Kodek's subject).
- The triceps-half sensitivity removes most of the lean (−12.3 → −2.0°) and halves the cost.

**Requested:**
1. Report the trunk's passive and active moment split at the sip for both models.
2. Run a sensitivity in which passive moments are priced like active ones, or the reserve term has
   zero slope at u = 0 (e.g. w u²/(1−u)). If the lean disappears, it is a property of the cost
   function, and the paper should say so.
3. Disclose the shoulder-rotation component of the passive artefact at the sip. Run a sensitivity
   with TRIlong's rotation moment arm reduced to MoBL-ARMS values, a targeted test of the cause,
   rather than halving all triceps passive force.
4. Flag the bench's trunk outputs as not validated, and say so in the bench's own summary output.

### M5. Eq. 1: the inner problem is fine; the outer problem is non-smooth where it converges

I checked the mathematical claims directly (`check_inner_math*.py`).

**Convexity and separability (inner problem):**
- f(u) = u² + w u/(1−u) has f'' = 2 + 2w/(1−u)³ > 0 on [0, 1).
- The constraints A u + s = b and M_c u ≤ 1 are linear.
- e(x,u) is linear in u: posture-dependent weights w_i(x) = max(0, abduction action_i) × F_i, with no
  clipping in u.
- The inner problem is therefore strictly convex with a unique optimum, and its Lagrangian is
  separable. "Separable" applies to the objective and Lagrangian, not to the problem.
- The saturating synergy (bench sensitivity mode only) is non-convex, and the code treats it as a
  fixed point.

**Dual solution:**
- With the equilibrium imposed as hard equality constraints, a direct primal SLSQP solve reproduces
  the dual optimum at the Drink solution to 1.3e-6 (healthy) and 3.3e-5 (stroke) in cost, and to
  ≤ 1e-5 in activation.
- The remainder is the reserve-slack cost ρ‖s‖² at residual ≈ 1e-5 N m.
- The implementation is correct. "Solved exactly" should read "solved to tolerance".

**Envelope-theorem gradient:**
- Away from the solutions, the code's gradient matches central finite differences to a relative
  0.02–0.4% (stroke and healthy models, three perturbed postures each).
- **At the solutions it does not.** One-sided finite-difference slopes differ in sign and are stable
  from h = 1e-6 to 1e-4. Examples:
  - healthy trunk forward lean +5.6 / −2.2 per rad;
  - stroke +6.9 / −7.0;
  - lateral, axial and neck coordinates likewise.
- The optimum sits on a kink of J*(x) + J_pas(x), created by the dead zone of M4(a) (both actuators
  of a pair off).
- The paper's statement that "the gradient of J* follows from the envelope theorem and was checked
  against finite differences" (PDF l.233) is true only at generic postures.
- SLSQP assumes a smooth objective. At such a kink its termination is not a KKT certificate, and the
  `ok` flag checks constraints, not optimality.

**Requested:**
- State that J* is piecewise smooth.
- Certify local optimality by a non-smooth-aware check: random feasible perturbations, or re-solving
  with a smoothed reserve term (e.g. replace w·u by w·√(u² + ε²) − wε) and confirming that the same
  posture results.
- Add a unit test for the envelope gradient with the posture-dependent synergy. The existing tests
  cover only no coupling, co-contraction, the neck and the cap.

**Other modelling choices a referee will query:**
- **Effort charged on the voluntary command.** The involuntary drive is free, so the optimiser can
  use the synergy as a free elbow flexor. The decision log (row 277) shows it doing exactly that at
  the sip: 4.7 N m of synergy-driven elbow flexion "charged to the abductors' command". This is a
  modelling hypothesis with behavioural consequences (the elbow flexes 4.8° more, against −1.8°
  measured). It should be stated as such and tested with the alternative (cost on received drive).
- **Drive cap.** It never binds in the drinking task: the largest change over 176 solves is
  0.005 mm / 0.003°, which I verified. It does bind in the Ellis test (received drive 1.0 at
  L ≥ 12.5%). Say so.
- **Similarity scaling without scaling peak forces or masses.** Segment geometry scales with each
  subject, strength does not. That is defensible given no body mass. But the left-arm prediction's
  3.6° "from body size" (abstract l.21–22) is then a geometric effect at constant strength.
  Requested: a sensitivity with F_max ∝ s², and say whether the 3.6° survives it.

### M6. What the statistics can carry with n = 7

**The primary gap, 11.4 [0.8, 21.8]°:**
- This is a percentile bootstrap. The lower bound is seed-stable (0.5–1.3° over 200 seeds).
- A Welch interval gives [−1.3, 24.1]°, p = 0.073.

**The model's "intervals" are not prediction intervals:**
- The model's between-subject SD at the sip is 3.2° (healthy) vs 12.5° measured. The stroke model's
  per-patient predictions span 64–68° against measured 38–70.5°.
- The model's CI (e.g. −7.4 [−9.2, −5.7]°) reflects only body-size variation across subjects. It
  contains none of the parameter uncertainty: synergy gain, weakness factors, passive properties,
  reserve weight.

**Requested:**
- Propagate at least the synergy-gain interval and the weakness-factor uncertainty into a model
  prediction interval.
- Compare that interval, not the bootstrap CI, with the measured difference.
- Report the gap with BCa and Welch alongside the percentile interval (Table S3 does this for the
  differences, not for the gap).

**Other statistics items:**
- **EMG.** The four "significant" channels (PDF l.522) are uncorrected. With Holm over 10 channels
  only triceps survives: the second smallest adjusted p is 9 × 0.00564 = 0.051. This has been
  corrected on the branch.
- **Labelling sensitivity** (PDF l.487–489). It is not reproducible from the repository, so the
  number is unsupported, though not proven wrong (verification L11). My reconstruction, with my own
  definition of the shift, gives:
  - left-arm maximum 1.5°, not 1.7°;
  - one right-arm healthy trial changes by 6.6°;
  - the primary difference moves only from −18.8 to −19.0° (left −11.1 to −11.3°).

  Report the latter, and commit the script.
- **EMG pattern** (PDF l.521–527). The model's stroke/healthy ratios average the Pick and Drink solves.
  The manuscript did not say so; it is now stated on the branch.
  - At Drink alone, the instant the paper treats as a prediction:
    - the triceps ratio is 3.4, against the EMG's 3.6;
    - pronator teres loses its denominator;
    - the model's ratio exceeds the EMG's in five of six channels, not all seven;
    - the rank correlation is 0.36 (p 0.43), not 0.43 (p 0.29).
  - Report both (verification L12, proposed change P-24).

### M7. The left-arm replication tests direction only, and the design cannot exclude a side effect

Every replication number reproduces from the outputs. The inferential weight is limited:
1. **Weak criterion.** It is sign agreement, and a model that always predicts "lower shoulder" passes
   it with near certainty.
2. **Body size.** The no-deficit model already gives −3.6° [−5.6, −1.3]° for the left-arm patients
   (right arms +0.4°). This is a body-size effect: left upper-arm scale 0.964 vs 1.020.
3. **Side and session.** Controls are right-arm only. The two left-handed controls sat 11.3° below
   the right-arm healthy mean, as far as the patients.
4. **Dominance.** Five of six patients used the non-dominant arm, and all seven right-arm patients the
   dominant arm. The latter is not stated in the paper.

The authors state most of this. The Discussion should conclude that the replication confirms
directional consistency and the model's systematic errors (lean, axial rotation, hand placement),
not the deficits' quantitative effect.

The pooled analysis (13 patients) adds no independent evidence, as the paper says. It can go to the
supplement.

### M8. The external tests are plausibility checks, and the Ellis test reports the more favourable support variant

**Ellis et al. 2017** (checked against the author manuscript, PMC5507628):
- Protocol matches: 90° abduction, 40° horizontal adduction, elbow 110°, loads
  0 / 12.5 / 25 / 37.5 / 50% (the source's Methods say 13.5% once; its Results say 12.5%).
- The patient "medians" 1.29 / 2.14 / 2.29 / 2.71 are ratios of the reported group medians of
  baseline-corrected lift EMG: 0.09 / 0.15 / 0.16 / 0.19 over 0.07.
  - With a two-digit denominator of 0.07, rounding alone makes them uncertain by ±12–15%.
  - They are ratios of medians, not medians of individual ratios.
- Ellis's cohort (n = 26, arm FMA 27 ± 6 of 66) is more impaired than the MHH patients.

The analysis script runs two support variants and states that "every alternative is run and reported":
- **`elv_only`** (reported in the paper): only the shoulder-elevation coordinate is assisted. Holds
  0 and 12.5% at 110°.
- **`full_arm`**, which the script describes as the protocol's "weight carried by the robot": the
  core model is infeasible at every load, including 0% (residual 1.65 N m), at 110°.
  - The likely cause is the passive artefact of M4(b). With gravity removed from the other
    coordinates, nothing offsets TRIlong's passive rotation moment.

Neither variant nor its result is in the paper or the decision log.

Unreported, and in the model's favour: without the synergy, biceps drive falls to 0 under load,
while brachioradialis stays near 0.57.

Also unreported: the paper's run holds the wrist. With it locked instead, feasibility is unchanged, but
the biceps rise is less steep: 1.51 at 110°, and 1.53 and 2.52 at 70°. That is closer to the patients'
1.29 and 2.14. The size of the "too steep" result therefore depends on that choice too.

**Requested:**
- Report both support variants, both wrist conditions and the no-synergy control.
- Make the comparison against rounding-aware reference intervals.

**Prange et al. 2009a:**
- What the abstract states: 8 mildly impaired patients, reach and retrieval, a device at the elbow and
  forearm, EMG down 25–50% in 5 of 6 muscles.
- The support level is not stated in the abstract.
- The model's larger fall is an expected property of static optimisation, as the paper says.
- This is a test of direction only, and should be labelled so.

### M9. The dynamic environment is an implementation check, and it is not reported consistently

The dynamic hold solves the same equilibrium as the static bench, so a cost-change ratio of
0.999 / 0.996 is expected by construction. The section should be presented as verification of the
implementation, not validation.

Specific issues (`b3_consistency.csv`):
- **Healthy model 23**, shown in Fig. 4, has fixed-plan slack of 1.035–1.054 N m, above the paper's
  own 1 N m feasibility criterion (PDF l.380). It is nevertheless included in the 0.59 / 0.50
  medians, and is the unnamed third model of "22 of 25" feasible at 1.0 s.
- **"Close"** describes an elbow-torque ratio whose range reaches 3.8 (PDF l.568).
- **Unnamed subjects.** The three subjects with the biceps-wrapping discontinuity are S1, S3 and
  healthy 23.
- **S3's T_min** depends on the threshold: slack 1.006 N m at 2.5 s, failure at 3.0 s, pass at
  3.25 s.
- **Thresholds.** Static acceptance uses ‖s‖ < 10⁻³ N m, dynamic feasibility 1 N m. Justify the
  1000-fold difference.

### M10. Novelty and positioning

My literature search (sources below) found:
- no MyoSuite or MyoArm model of the stroke-impaired arm;
- MyoAssist 0.1 / 1.0 pairing MyoSuite models with devices, with unimpaired models;
- SpasticMyoElbow: elbow-only spasticity with a robot;
- Kopke et al. 2021: OpenSim, uniform weakness plus co-activation in isometric tasks;
- Chavarrías et al. 2025: a knee exoskeleton under simulated spasticity, not the arm;
- planar optimal-feedback models of hemiparetic reaching, e.g. the 2017 bioRxiv preprint 139857;
- data-driven drinking-task analyses.

The combination is new: a full arm with trunk and neck, literature-derived weakness and
posture-dependent synergy, tested against patient kinematics in a functional task, and released with
an assistance interface.

The paper should position itself more precisely against:
- Kopke 2021, the closest model, which also uses weakness and co-activation;
- the planar hemiparetic-reaching models;
- MyoAssist.

It should also correct the misplaced citation: Chavarrías et al. is cited "for the arm" (PDF l.69).
This has been fixed on the branch.

### M11. Missing analyses and baselines

1. **A uniform-weakness baseline** (Kopke-style), to show that Dewald's action-specific factors matter.
2. **A skill score against trivial predictors**, e.g. "patients = healthy mean" and
   "patients = healthy mean − k", for each Drink measure.
3. **A hand-height decomposition** for the stroke model (see M3).
4. **Pick.** The authors call it a weak test. The healthy model's 28° Pick elbow error is attributed
   to geometry "with the trunk held at the measured angles the elbow matches". The evidence is two
   patient trials (one matches to 0.2°, one is 5.9° short). The only healthy trial tested has no
   feasible solution.
   - The test also imposes the measured trunk angles on the model's absolute trunk. The manuscript
     itself says those angles are changes from rest, so the test assumes an upright rest posture.
   - The claim should be narrowed (proposed change P-5).
5. **Demographics and dominance.** Healthy-cohort age and sex are missing. All right-arm patients
   used the dominant side, which is not stated. JNER will expect a participant table.
6. **The glenohumeral-centre method** (it underlies every wrist measure) is not described.

---

## 3. Minor comments (selection; full list in `verification_report.md`)

- Verified errors, corrected on the branch (logged in `verification_report.md` §7):
  - lateral lean at the upper synergy gain −14.7 → −14.6° (E9: −14.647);
  - excess-matched axial rotation −2.0 → −1.9° (E11: −1.949);
  - "excluded before any analysis" (E10, see M1);
  - Chavarrías et al. cited as an arm study; it is a knee exoskeleton (E8);
  - 72.2° mislabelled as the healthy model's elevation;
  - EMG range 6.7 → 6.6;
  - Kodek elbow-angle range;
  - abstract 12.5% → 17%;
  - the populations behind 2.2 vs 2.3;
  - the per-coordinate RMS definition;
  - the subset behind the head-upright −16/+12 mm.
- "Moment arms within one SD of Murray et al. (2000)" cannot be checked from the outputs (no SDs).
  Cite the table used.
- Kodek & Munih's above-horizontal values come from one subject, read from figures (±0.3 N m), with
  an unverified angle convention. Say so where the 30% agreement is used as evidence (§4).
- The Yoshida et al. (2023) passive torque, 3.7–4.3 N m (PDF l.687), is not in the English abstract.
  The repository's decision log gives 3.8–4.3 N m. Check against the Japanese full text.
- Ellis et al. (2007) give 0.63 for one arm position (position 4: EE 20.5 / EF 32.6 N m). Positions
  1–3 span about 0.53–0.66. Say "0.53–0.66 across positions".
- The 51 "D§" pointers and the repository paths in the text should become references to Additional
  files, and "Table S2" is typed literally in places. Both are done on the branch.
- Prange et al. (2009): "a median of 3.5 months after stroke" and "their patients' triceps did not
  change" are not in the abstract. Check them against the full text: a subacute cohort matters for the
  comparison (L10).
- The EMG gain is a slope through the origin over the whole recording; define it (P-12).
- The shortest-feasible-duration search was described as a full grid; it was a bisection on the grid.
  The long-head halving in the Discussion was not distinguished from the three-head sensitivity in the
  Results. Both are now described as run (S7).

---

## 4. Assessment of the central claims

| Claim | Supported? | Comment |
|---|---|---|
| Literature deficits reproduce the direction of the lower shoulder and hand | **Partly** | Sign only. One measured dimension (r = 0.94). Depends on gain (16% of the effect at 0.430). The sign itself was set by a structural choice made with the data visible (M1). |
| The core model adds compensations the patients do not show | **Yes** | And the mechanism is identifiable (M4): cost structure + passive artefact. |
| Magnitude depends on synergy calibration | **Yes** | Should be in the Conclusions with both numbers. |
| Pre-registered left-arm replication confirms the direction | **Weakly** | Sign agreement is a near-certain pass. Body size 3.6° of 9.1°. Side/session confound (M7). |
| Biceps under abduction load rises too steeply; model cannot hold loads > 17% | **Yes, with caveats** | The protocol-faithful support variant fails at 0% (M8). Reference ratios uncertain by ±12–15%. |
| Gravity support lowers effort cost 39% / 65% | **Yes (model property)** | Not validated against any patient outcome. |
| Dynamic bench agrees with static | **Yes, by construction** | Implementation check (M9). |
| Open, usable bench for controller designers | **Not yet** | Needs measure-specific guidance, flagged trunk outputs, an archived release and pinned dependencies (see `submission_checklist.md` §5). |

## 5. Recommendation

**Major revision.**
- The work is careful and honest, and the bench would be useful to the community.
- The main finding is currently a sign that depends on a gain choice and on structural decisions made
  with the data visible.
- Its most visible failure, the lean, has an identifiable mechanism in the cost function that the
  paper does not yet report.

A revision that does the following would make this a solid JNER contribution:
1. reports the specification curve (M1);
2. resolves or co-reports the gain question (M2);
3. tests the cost-structure and passive-artefact mechanisms of the lean (M4);
4. states the non-smoothness of the outer problem and certifies the optima (M5);
5. replaces bootstrap CIs with prediction intervals for the model (M6);
6. reports the Ellis support variants (M8);
7. gives measure-specific guidance for users.

---

### Sources consulted for the novelty and citation checks
- Kopke, Hargrove & Ellis 2021, JNER 18:134: https://jneuroengrehab.biomedcentral.com/counter/pdf/10.1186/s12984-021-00924-1.pdf
- Ellis, Schut & Dewald 2017 (author manuscript): https://pmc.ncbi.nlm.nih.gov/articles/PMC5507628/
- Chavarrías et al. 2025 (arXiv abstract): https://arxiv.org/abs/2503.11433
- SpasticMyoElbow (Yu et al. 2025): https://arxiv.org/html/2412.04700v1
- MyoSuite (PMLR 168:492–507): https://proceedings.mlr.press/v168/caggiano22a.html
- MyoSuite repository: https://github.com/MyoHub/myosuite
- Hemiparetic planar-arm model (bioRxiv 139857): https://www.biorxiv.org/content/10.1101/139857.full.pdf
- Augenstein/Krishnan OpenSim reaching-force study: https://par.nsf.gov/servlets/purl/10332392
- Elbow-exosuit closed-loop simulation platform: https://www.frontiersin.org/articles/10.3389/frobt.2022.768841/full
- Drinking-task markerless vs optical capture in stroke: https://arxiv.org/html/2411.14992v1
- Yoshida et al. 2023 (J-STAGE abstract): https://www.jstage.jst.go.jp/article/jspfsm/72/3/72_243/_article/-char/en
- Prange et al. 2009 and Kodek & Munih 2003 abstracts: Europe PMC REST API (DOI 10.1177/1545968308328720; PMID 12697951)
- Crossref metadata for all 52 DOIs in `references_v2.bib`: https://api.crossref.org/works/
