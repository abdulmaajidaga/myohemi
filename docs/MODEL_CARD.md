# Model card: myohemi simulated stroke arm (quasi-static exoskeleton test bench)

State on 2026-12-16 (commit `0bf2cd8`). Every number below comes from
`notes/decision.md` (cited as §n), `notes/status.md`, `notes/literature_arm_support.md`,
or from `output/` files named next to it. Where a value was recomputed for this card,
the file and method are given. If a number here disagrees with `decision.md`,
`decision.md` is right and this card is out of date.

---

## 1. Model overview

### What it is

- **Arm:** MyoSuite's upstream MyoArm from `myo_sim` 0.2.5 (`myoarm_r`). It has 63
  muscles, 11 shoulder-rhythm couplings and MyoSuite's joint ranges. It is loaded in
  code and nothing is vendored. Load-time edits: `_r` is stripped from names, and
  the elbow flexion limit is raised to 150° (§7). A test checks that the arm
  behaves exactly like upstream.
- **Seated body (§11):** the pelvis is fixed to the chair. The trunk has three
  joints at L5/S1 (forward lean, lateral lean, axial rotation). They are driven by
  direction-specific torque actuators (Danneskiold-Samsøe 2009; Pan et al. 2025)
  with passive stiffness from McGill et al. 1994 (§11c). The reference body is de
  Leva's 73 kg male, and the head and neck mass is corrected to 5.07 kg. The left
  arm is not modelled.
- **Neck (§13):** one flexion/extension hinge, used at Drink only. Its strength is
  from Cagnie et al. 2007 and its passive stiffness from Liu et al. 2025. In the
  core model it is free at the sip, so head flexion is a prediction (§14,
  2026-12-01). At Pick the model has no neck joint (the head is fixed neutral on the torso; an assistance law naming `neck_flexion` raises at Pick).
- **Per-subject scaling:** the upper arm and forearm are scaled separately to each
  subject as a similarity (sites, wrap surfaces and meshes; muscle length ranges are
  rescaled with them). The torso and head are not scaled. Peak forces, masses and
  inertias are not scaled (§8, §13).
- **Static:** a posture solver finds one posture and its muscle drive at a time
  (§11b). It does not simulate motion.

### Intended use

**Relative comparison of assistance laws on a stroke-like arm in two static task
postures** (Pick and the Drink sip). You plug in an assistance law `tau(q)` (joint
torques as a function of posture). The simulated patient then re-chooses its
posture and muscle drive under that law (§15). Read the results as changes against
the same model's no-assist baseline (§6 of this card).

### Not intended for

| Out of scope | Why |
|---|---|
| Dynamics, timing, velocity, smoothness, endurance | The solver is quasi-static (§11b, §15). The dynamic bench (§4, design B) simulates a planned movement with healthy timing; it does not predict timing. |
| Clinical prediction for an individual patient | All model subjects share one torso, head, body mass and cost. Only arm length differs between them, and the model barely varies between subjects (healthy Drink SD of wrist height 1.9 vs 40.4 mm measured; §13). The stroke test is at group level only. |
| Severities other than the anchor cohort's | The deficits come from Dewald & Beer 2001's 8 patients (FMA-UE 17–56/66). Other severities are not validated (README "Limits"). |
| Left arms | Right-arm model only. Left-arm data must be mirrored (`data/mirror.py`); one replication on 6 left-arm patients exists (decision.md §17), without matched left-arm controls. |
| Hand function, grip force, wrist strategy | No hand markers. Fingers are pinned and the wrist is held at neutral at the sip (§7, §13). The grip model is a switched-off extension with an unmeasured friction parameter (§14). |
| Spasticity | It is implemented but not used by the static model, and no parameter is set (§9d, status "Parked"). |
| Tasks other than drinking | One task (MHH task 12). Scaled arms have a known biceps-path artefact above about 90° elevation (§8). |

---

## 2. The simulated patient

### Controller (the "brain"), the same for both groups

| Part | Setting | Source |
|---|---|---|
| Cost | Effort Σ c_i a_i² (PCSA-weighted) + w · force-reserve penalty Σ a/(1−a) (Faity et al. 2024). Passive trunk, neck and wrist load is charged like active load. Reserve slack keeps the cost finite where equilibrium cannot be met. | §11b, §11c, §11d |
| Calibrated parameters | **w = 0.3, trunk factor = 3**, fitted by leave-one-subject-out on the **18 healthy subjects** (first trial each, Pick + Drink; 17 of 18 folds chose this point; the error surface is flat). Frozen for the patients. | §11d, §12 |
| Search | Multi-start SLSQP from fixed generic starts (6 at Pick; 12 "sip starts" at Drink). The lowest-cost solution that meets all constraints is kept. | §11c, §13 |
| Healthy coupling | Elbow flexor→extensor co-contraction 0.250 (healthy MHH EMG gain, median 0.25). **No** obligatory flexor synergy in the healthy model (Ellis et al. 2007's controls show none). | §14 (2026-11-30) |

The controller never sees stroke data. Stroke behaviour must come from the deficits
alone (`notes/modelling_approach.md`). This is an assumption that a stroke
patient's controller optimises the same cost, not a result.

### Deficits (stroke model only)

| Deficit | Core setting | Anchor |
|---|---|---|
| Weakness | Per-muscle factors on the active peak force, fitted so the model reproduces **Dewald & Beer 2001's** paretic/non-paretic strength ratios (EF 0.47, EE 0.33, SF 0.75, SE 0.47, ABD 0.63, ADD 0.44, ER 0.39, IR 0.59) at their test posture. Factors range 0.27–1.00 (mean 0.51). | §14 (single-cohort profile). Caveat: Dewald's reference is the non-paretic arm, about 15% weaker than healthy, and this is not corrected. |
| Flexor synergy, **core: linear** | The shoulder-abduction effort (moment about the arm's elevation axis, normalised by a fixed maximum at Dewald's posture) adds **0.891 × effort** of drive to the elbow flexors (both biceps heads), the supinator and the wrist + finger flexors. Stages are chained: synergy first, then co-contraction. | Dewald & Beer 2001 Fig. 4 (paretic secondary elbow flexion 0.85). The finger part matches Miller & Dewald 2012 (§14). |
| Flexor synergy, **sensitivity mode: saturating** | f(e) = min(e/e_s, 1) with **g 0.60, e_s 0.10**: in the drinking range (efforts 0.3–0.6) this is a constant involuntary drive. Available as `predict(synergy_mode="saturating")` and `--synergy saturating` in the bench, **never the default: contradicted by Ellis et al. 2017 (flat, infeasible at a fixed posture) and infeasible at the sip for all 7 patients with these defaults** (§15). | Fit to Ellis et al. 2007's dual task with the elbow extensors scaled to Ellis's extension/flexion ratio 0.63 (§14). This fit is weak: 2 parameters on 4 points, one of them unfittable. |
| Co-contraction | Elbow flexor→extensor **0.250**, one-way, the same as healthy. **No stroke excess**, so the final stroke model under-represents the patients' co-contraction (co-contraction gain, median 0.19 vs 0.70 in the EMG; corrected 2026-12-22 from 0.26, decision.md §18). | §14–15: decided when an earlier stroke model exceeded the EMG gain; not refitted, because that EMG is validation data. |
| Glass | 0.25 kg point mass on the hand; fingers pinned. | §11 (assumption; sensitivity 0.1–0.4 kg) |

### Anchor cohorts vs the MHH validation cohort

| Cohort | n | Severity | Used for |
|---|---|---|---|
| Dewald & Beer 2001 | 8 chronic | FMA-UE 17–56 **/66** | Weakness profile and synergy gain (core) |
| Miller & Dewald 2012 | 8 chronic | FMA-UE 10–37/66; Chedoke hand 2–5/7 | Check of the synergy's finger part |
| Ellis et al. 2007 | — | FMA-UE 18–49/66 | Dual-task check of the synergy; saturating fit |
| McCrea et al. 2003 | — | FMA 38 ± 19/66 | Earlier weakness profile, **superseded** |
| **MHH (validation)** | **7 stroke** (S1, S3, S4, S11, S12, S13, S16; 18 trials), **18 healthy** (52 trials) | **Partial FMA 16–20 out of 20** (FMA Part C hand + 3 arm items). **Not out of 66 and not convertible.** Good function on those items. | Validation only, never fitted to |

The stroke model is a Dewald-cohort patient. It is **more impaired than the MHH
patients**, especially in the hand. MHH validates the *pattern* of change, not its
magnitude (§14, 2026-11-30 decision). S5 and S14 (childhood and perinatal strokes)
are excluded (§10). The literature cohorts cannot be ranked against the MHH
partial FMA.

---

## 3. Tasks

| Task | Target | What it tests |
|---|---|---|
| **Pick** | The subject's **measured** wrist position at the labelled Pick frame (chair frame), with the glass upright, the wrist free and the head neutral (§11c). | **Little.** The measured target already carries the patients' strategy. The no-deficit model reproduces about 9.5° of the measured +15.8° stroke elbow difference from the targets alone (table below; §12). |
| **Drink** | A **task-defined sip**, independent of the subject's measured hand: the lowest rim point of the glass at the lips, with the glass tilted 65.1° so 1 dl of water reaches the rim. The rim is **35 mm** above the MCP line (calibrated on healthy subjects, leave-one-out 15/18; weakly identified). The neck is free and the wrist is held at neutral with its equilibrium kept (§13, §14). | **The real test:** the model chooses between lifting the glass, bowing the head and leaning. Because the target is task-defined, a model subject's Drink prediction is the same for all of that subject's trials (`full_model.csv`). |

---

## 4. Validation status

### Results table (recomputed for this card)

Source: `output/posture/full_model.csv` (176/176 solves ok). Method: mean over
trials within each subject, then over subjects (18 healthy, 7 stroke). Measured
p-values are Mann–Whitney tests on subject means. "No deficit" = the healthy model
run on the stroke trials. These values agree with `notes/status.md`.

| Phase | Measure (stroke − healthy) | Measured (p) | Model, no deficit | Model, full stroke |
|---|---|---|---|---|
| Drink | shoulder elevation | **−18.8° (0.009)** | +0.4° | −7.4° |
| Drink | wrist height rel. shoulder | **−77 mm (0.002)** | −1 mm | −47 mm |
| Drink | wrist forward | +36 mm (0.029) | +1 mm | −12 mm (wrong sign) |
| Drink | elbow flexion | −1.8° (0.70) | +0.6° | +4.8° |
| Drink | trunk lateral lean | +0.1° (0.88) | −0.1° | **−12.3° (spurious)** |
| Drink | trunk forward lean | −0.8° (0.75) | −0.1° | −1.6° |
| Drink | neck flexion | not measured | +1.3° | +16.9° (healthy 19.7°, stroke 36.6°) |
| Pick | elbow flexion | +15.8° (0.012) | +9.5° | +6.0° |
| Pick | shoulder elevation | −4.6° (0.13) | −4.6° | −3.4° |
| Pick | trunk forward lean | +1.3° (0.012) | −0.7° | +0.2° |

Absolute Drink group means, measured vs model: healthy shoulder elevation 71.4°
vs 73.0°, elbow 125.4° vs 128.5°, wrist forward 208 vs 208 mm, wrist height 105
vs 81 mm. Stroke shoulder elevation 52.5° vs 65.5°, wrist height 28 vs 34 mm,
trunk lateral lean −1.1° vs −18.3°.

### What matches

- **Healthy group posture at Drink:** shoulder elevation, elbow and wrist forward
  position are within 1.6°, 3.1° and 0 mm (above). Only group means match: the model
  does not predict individual subjects (across-subject r ≈ 0; §13).
- **Healthy shoulder elevation at the calibration fit:** bias −1.1° (r 0.85) at
  Pick and −1.9° (r 0.89) at Drink (§11d).
- **IK (the pipeline that produces the validation targets):** marker RMS 5.2 mm
  healthy and 4.4 mm stroke (subject means, 70 trials). Against the model-free
  angles: r = 1.00 for trunk and elbow and 0.99 for shoulder elevation (1.9° RMS)
  (§8, CLAUDE.md).
- **Healthy elbow co-contraction gain:** median 0.233 vs EMG 0.25 (calibration grid, healthy first trials, k 0.25; 0.218 in `full_model.csv`; §14, §18 correction of 2026-12-22).

### What partly matches

- **Stroke Drink hand height:** the stroke hand reaches the patients' height (34
  vs 28 mm). It gets there by head flexion, elbow flexion and sideways lean, not
  by the patients' lower shoulder (status.md). The no-deficit difference is about 0,
  so the effect does come from the deficits.

### What does not match (known failures)

| Failure | Size | Cause, as far as known | Source |
|---|---|---|---|
| Stroke shoulder elevation at Drink too high | 65.5° vs 52.5° measured (**13° high**; status.md rounds it to 12°) | The model lowers the hand by elbow flexion, plane and head, not by elevation. A low arm is costly because of the sip geometry (one-hinge neck, no forward head translation). | §14 (Drink diagnostic) |
| **The result depends on the synergy gain** | core gain 0.891: shoulder −7.4°, hand −47 mm, lean −12.3°; gain 0.430: −3.1°, −9 mm, −0.2° (measured −18.8°, −77 mm, +0.1°; right arms, sip) | The core gain reproduces Dewald's patients' total coupling (0.85), but the healthy model has none where controls show 0.44. Matching the excess (0.41) removes the lean and most of the effect (§15, `analysis/synergy_excess_matched.py`). **For any conclusion about a controller, run both gains: `--synergy linear linear-excess`.** |
| **The direction of the shoulder result depends on the weakness pattern** | Uniform weakness (every muscle × 0.509, Dewald's mean) with the core synergy: stroke − healthy shoulder **+18.9°** (hand +7.9 mm, lean −21.3°); without the synergy −0.3°. Dewald's ratios and synergy target drawn within their published uncertainty (24 draws, n = 4 per sex): shoulder negative in **10 of 22** complete draws, 95% prediction interval **[−8.8, +59.3]°**, excluding the measured −18.8°; hand lower in 21 of 22; lean negative in all 22. Structural choices (specification curve, 193 sip specifications): shoulder lower in 125, in 45 of the 49 with Dewald weakness and the elevation-axis trigger (median −5.0°, never beyond −9.8°); the thorax-anterior trigger or McCrea weakness alone raise it (+14.3°, +15.4°); every specification reaching the measured −18.8° has McCrea weakness, with 37% of its stroke solves failing (sip not held) | A high-arm optimum appears when internal rotation is weak (all 5 high-arm draws have a drawn internal-rotation ratio ≤ 0.42; Dewald 0.59); the synergy's strength on Dewald's test is the same with uniform weakness (0.852 vs 0.850), so the pattern, not the amount, decides. Bench: run `--synergy linear-uniform` next to the core and report only device effects that agree. | §18 (Result Tier 2 (1)–(3)); `output/paper/baselines_summary.csv`, `prediction_interval.csv`, `specification_curve_summary.csv` |
| **Spurious sideways trunk lean** (stroke model leans to the left, away from the arm) | −18.3° vs −1.1° measured | **The linear synergy's escape:** leaning cuts the synergy trigger by about 25% at the same gravity load. Synergy only: −24°; weakness only: −6° (the same as the healthy model). With a saturating (effort-independent) drive the lean disappears, but the hand stays high (70 mm vs 23 mm). **Mechanism tests (each subject's first trial, both models, not recalibrated; stroke − healthy lean, core −12.3°):** a force reserve with zero slope at zero activation −11.2° (no effect); passive trunk/neck moments priced like the actuators −7.1° (about 5° of the lean comes from the quadratic price of passive tissue); effort charged on the received drive −15.6°; peak force ∝ s² −11.7°; **the long head of triceps' shoulder-rotation moment arm scaled to MoBL-ARMS's (× 0.268) −0.2°**, with most other stroke-model errors gone, but the hand difference falls to −12 mm and the healthy model's fit breaks (shoulder bias +1.6 → −16.0°, hand −24 → −83 mm). | §14 (2026-12-01, 2026-12-16), §18 (2026-12-22; `output/paper/sensitivity_summary.csv`) |
| Healthy hand too low at Drink | 81 vs 105 mm (**24 mm**) | **The free neck's head flexion** (19.7°, a static-cost choice; Nakatake 2023's healthy subjects tip the head back). It lowers the lips 35 mm. Marker, shoulder-centre, girdle and trunk terms sum to +1 mm, and the bias does not depend on subject size. Re-solved with the head upright, the first-trial bias goes from −16 to +12 mm, but shoulder elevation moves +4° further off. Not a rim-height effect (−14 mm or worse at every rim height). | §15 (sip hand height), §14, status.md |
| Healthy model laterally leaned and twisted at Drink | lean −6.0° vs −1.2°; axial −10.6° vs −3.2° | A static cost does not explain why people keep the trunk upright. | §11d, table above |
| **Trunk outputs are not validated** | stroke lean −18.3° vs −1.1°; healthy lean −6.0° vs −1.2°, axial −10.6° vs −3.2°, chest −33 mm vs −8 mm (sip, `full_model.csv`) | Neither model reproduces the measured trunk at the sip, and most of the stroke lean depends on the long head of triceps (its passive force and its shoulder-rotation moment arm), the price of passive tissue in the cost and the synergy gain (rows above). **A device's effect on the trunk is a change in this model behaviour, not a prediction of a patient's trunk compensation.** The scorecards say so in their header. | §14, §15, §18 |
| Pick elbow too straight (healthy) | 30° vs 58° measured | Mostly the trunk posture the optimiser chooses: at Pick the healthy model leans back −4.6° (measured +0.9°) and moves the chest 33 mm back (measured 5 mm forward), and the shoulder sits 45–72 mm too far back on average (per subject 5–78 mm healthy, up to 111 mm in patients). With the trunk held at the measured angles (healthy first trials), 17 of 18 solve and the elbow error is −3.5° on average (median −2.5°, range −14.9 to +5.8°) against −27.6° with the trunk free. Stroke Pick has two branches (SD 37°), the free wrist at its limits in 5 of 7. | §11d, §15 (2026-12-17, extended 2026-12-22) |
| **BIClong wrapping discontinuity (MyoArm)** | On the design-B plan path of three arms scaled ≥1.05 with a low, wide Pick posture (S1, S3, healthy 23), BIClong's path length jumps 70–90 mm between neighbouring postures; for S1 the path cannot be held even at rest over phase 0.15–0.38 | Upstream wrapping geometry; single-joint sweeps (decision.md §7) missed it. Not modified (MyoArm stays upstream). Affects design B (dynamic) for those subjects; A's Pick/sip postures are not on the jump. | §16 (2026-12-18) |
| **Elbow extension strength (MyoArm, healthy)** | ext/flex 0.41 at Dewald's posture (82.8 / 33.6 Nm); stroke model 0.285 | Healthy norms 0.71–0.90 (Dewald & Beer 2001 non-paretic, Danneskiold-Samsøe 2009, McCrea 2003); not mainly the triceps moment arm: moment arms of all nine elbow muscles are within the cadaver spread at 90° (triceps 16 mm at its low end vs 18–20 mm, Murray 1995 / MoBL-ARMS; peak 24 vs 23 mm, Murray 2000) and explain only 0.41 → 0.45–0.49; the rest is the peak-force allocation (triceps/flexor force 0.67 vs 0.96 in Murray 2000 PCSAs), inherited from MoBL-ARMS, which itself reports 43/103 Nm (0.42) (`check_elbow_moment_arms`). Weakness factors reproduce Dewald's ratios; the deficit is upstream MyoArm's. Not changed. With Ellis 2017's loads the model holds at most 17% (elbow 110°) of its maximal abduction; fixing the extensors alone gives 20%, removing the synergy 32%, holding shoulder rotation 33% (`check_elbow_strength`). | §15 (2026-12-17) |
| **Passive triceps (MyoArm) large at the sip** | passive elbow −4.6 to −5.2 Nm at the sip (gravity's elbow term −0.1 to −0.45 Nm); −5.8 to −7.3 Nm at 90° abduction; slope 2–3× Ellis 2023's non-paretic data | Upstream MyoArm TRIlong passive force (0.44–0.64 F0); absolute human level unverified. Halving it (full cohort): stroke − healthy lateral lean −12.3° → −2.0° (measured +0.1°), axial and wrist-medial errors largely gone, but shoulder elevation and wrist height move further from measured and neck flexion rises by 12–14°: **most of the lean artefact depends on this parameter.** Not changed: against Kodek & Munih 2003 (independent, healthy) the model's passive moment is within ≈30% at the sip's shoulder elevation (≈70°) but ≈1.8× too high at 100° and ≈2.5× at 126° shoulder flexion (one subject; `analysis/check_passive_kodek.py`). Results with the arm above the horizontal (e.g. Ellis 2017's posture) inherit this excess. **Not the MuJoCo passive curve:** at the same posture MyoArm's TRIlong force equals MoBL-ARMS 4.1's in OpenSim (446 vs 448 N at Ellis's posture; 0.69–0.86× above the horizontal), and MoBL-ARMS itself gives more (5.2–18.4 Nm on Kodek's grid at shoulder 74–126°); with Thelen 2003's curve at MyoArm's normalisation the moment would fall below Kodek's (1.1–2.9 Nm). The excess is MoBL-ARMS' TRIlong fibre geometry (1.5–1.7 Lopt with the arm elevated). MyoArm adds passive force in TRImed/TRIlat (0.14–0.27 F0 at the sip, −2.2 Nm) that MoBL-ARMS does not have (`check_passive_curve`). | §15 (2026-12-17, 2026-12-18) |
| **Passive shoulder rotation (MyoArm) too high with the arm abducted** | −10.3 Nm (resisting internal rotation) at Ellis 2017's posture with the forearm horizontal; at the 90/90 posture −5.4 / −18.3 / −21.8 Nm at 0 / 47 / 64° internal rotation, 0.24 Nm/° | Healthy (Yoshida 2023, 11 pitchers): 3.8–4.3 Nm only at the end of the range (47–64°), 0.08–0.11 Nm/°; mid-range ≈1 Nm (Beardsley 2010). MoBL-ARMS in OpenSim: −2.7 Nm at Ellis's posture, −1.1 / −2.6 / −3.1 Nm at the 90/90 posture, i.e. within the measured range. Cause: MyoArm's TRIlong path has a 21–35 mm moment arm about humeral rotation vs 5–8 mm in MoBL-ARMS (same force), so it is a path artefact of the converted arm, not a curve or tissue property. It contributes to the Ellis 2017 failure (holding the rotation row raises the holdable load from 17% to 33%, `check_elbow_strength`). Not changed (upstream arm; fixing TRIlong's wrapping needs its own decision). | §15 (2026-12-18), `check_passive_curve` |
| EMG pattern (stroke/healthy per channel) | ρ 0.43 (p 0.29) over 8 channels. The model's forearm ratios are 9–214× (ECU, FCR undefined: healthy model 0) vs 1.4–3.0× measured; biceps 6.7× vs 1.2×. | The synergy at Dewald/Miller severity on patients with good hands, and the healthy model's forearm is nearly silent (no grip task in the core). | `output/emg_audit/emg_pattern_model_vs_emg.csv`; §14 |
| Stroke elbow co-contraction | model k 0.250 (simulated gain median 0.19, `full_model.csv` stroke-model rows; corrected 2026-12-22 from a stale 0.255) vs **0.70** measured | Not fixed. An excess would push the triceps past the measured rise. | §14 |
| Synergy fails Ellis et al. 2007's submaximal dual task | Stroke extension loss is too small at 25% abduction and far too large at 75%. The model cannot reduce flexion. | The synergy is linear in effort; the patients look saturating. On this model the dual task cannot tell the two forms apart. | §14 (2026-11-30, 2026-12-16) |
| Elbow extension/flexion strength ratio | **0.29** vs Ellis 2007's 0.63 | Unresolved: cohort difference or MyoArm's triceps. | §14 (2026-12-16) |
| MyoArm abduction strength–angle relation | Maximal abduction rises 31 → 85 Nm from 20° to 130° (×1.8 between Ellis's positions; measured: no difference) | Deltoid moment arms in MyoArm. Kept for upstream equivalence. | §14 |
| Absolute healthy strength | Model elbow flexion 73 Nm vs about 40 Nm in McCrea's controls | MyoArm parameters come from younger references. | §12 |
| **Multiple optima at the sip** | 2 of 7 patients (S13, S16) sit on a second optimum (elevation 112–115°) in the weakness-only bound run. At a constant synergy drive of 0.45, 4/7 jump to an overhead branch. | Non-convex outer problem. Only the cheapest of the starts is returned. | §14 (2026-12-16), §11c |
| Wrist deviation range looks reversed | 10° ulnar / 25° radial allowed | Upstream MyoArm; unchanged. | §13 |

### Arm-support validation (2026-12-16, decision.md §15)

Outputs in `output/bench/validation/`. No parameter was fitted to these data.

| Test | Measured | Model (core, linear synergy) | Verdict |
|---|---|---|---|
| **Ellis, Schut & Dewald 2017**: biceps at 90° abduction vs abduction load (0–50% of max), normalised to the unloaded (0%) solve; drive cap on (corrected 2026-12-17) | ×1 / 1.29 / 2.14 / 2.29 / 2.71 | elbow 110° (the protocol, full text checked 2026-12-17): ×1 / 1.51–1.55, **no equilibrium from 25%**; elbow 70° (sensitivity): ×1 / 1.53–1.85 / 2.52–3.46, no equilibrium at 37.5 and 50% | **Rises with load where the model can hold the posture, more steeply than measured; the model cannot hold Ellis's higher loads** (synergy-driven flexors overpower the weak extensors). The earlier "shape agrees" (normalised to the 50% solve, which has no equilibrium) was an overclaim. |
| Same, saturating synergy mode | — | flat, infeasible at every load | **Contradicted**; mode not used by default |
| **Prange et al. 2009**: EMG with vs without gravity compensation, reach, trunk strapped | −25 to −50% in 5 of 6 muscles; triceps unchanged | −90 to −100% (deltoid, biceps, forearm); triceps −93%; brachioradialis +43% | **Direction agrees, magnitude does not**; triceps disagrees |
| Prange 2009: elbow at target | +5° extension | +0.4° (the wrist target allows only 1–5° of elbow change) | Not testable here |
| **Drink sip under gravity support** | no data | arm rises 65.5 → 87.6°, lean −18.3 → −5.3°, hand 35 → 107 mm, cost −65% | **Prediction only** |
| Same, 50% support, core gain 0.891 vs excess-matched 0.430 (7 stroke, first trials) | no data | cost −39% vs −31%; shoulder +11.1 vs +9.5°; hand +40 vs +21 mm; neck −9.8 vs −6.1°; lean +9.8 vs +0.4°; clavicular deltoid +0.014 vs −0.029 | **Cost, shoulder, hand and neck directions hold at both gains; the lean relief and the sign of the deltoid change do not** (`output/bench/gravity50_gain_check/`) |

**What this means for users.** Effects of assistance on *posture* follow the model's
effort trade-off and are plausible but only partly validated. Effects on *muscle
activity* are overstated: static optimisation switches muscles fully off when they
are not needed, and has no movement-related activity. Treat activation changes as
direction-only. With the linear synergy the solver keeps every muscle's received drive at or below 1 (a
constraint of the inner problem since 2026-12-17, §15; `ok` is False if the capped optimum violates it); in
the saturating mode it is not capped, and the bench warns when it exceeds 1.

---

### Dynamic bench (design B, 2026-12-17, decision.md §16)

`python -m myohemi.bench run-dynamic` (BENCH_GUIDE §9) simulates the Pick → sip movement in MuJoCo
(activation dynamics) with a fixed reference patient: computed muscle control on A's inner problem,
tracking a minimum-jerk path between **A's** Pick and sip postures in the **healthy** mean movement
time (1.576 s) for both groups. Intended use: how a time- or velocity-dependent law changes effort,
feasibility and device torque/work **of that planned movement**, relative to zero torque. It does
not predict timing, path changes, learning or fatigue; spasticity is off; ideal torque source.
Release checks (output/envs/):

| Check | Result |
|---|---|
| B2 static consistency (A's sip held 2 s) | command vs A 0.07–0.34%, drift ≤ 0.53° (§16) |
| B3 A ↔ B, 3 reference controllers, 7 stroke + 18 healthy | same sign in every feasible subject; replanned hold reproduces A's assisted cost (ratio 0.99–1.01 gravity support, 1.03–1.08 median elbow assist); with A's no-device posture kept, about half of A's change (0.43–0.59) |
| B4 vs MHH IK, Pick → Drink time-normalised | healthy shoulder RMS 8.4° (r 0.98), elbow 33.5° (r 0.87; A's straight Pick elbow and the measured early elbow flexion), stroke shoulder 17.0°, elbow 36.2°: mostly A's endpoint errors; min-jerk adequate for shoulder and trunk, not the elbow |
| Feasibility | 2/7 stroke model subjects (S1, S3) cannot follow the healthy-timed plan at zero torque (forearm/wrist slack; S3 misses the sip) |
| Durations (imposed healthy mean) | measured healthy 1.58 ± 0.45 s, stroke 1.92 ± 1.07 s (medians 1.62 / 1.56; p = 0.98); S1 4.02 s |
| EMG timing | not testable: the EMG is not synchronised with the kinematics |

## 5. Known limitations and assumptions

1. **Static (design A).** There is no time, velocity or inertia (the dynamic bench, section 4, adds
   a planned movement but no timing prediction). Quasi-static results give no
   timing, smoothness or velocity outcomes, and a law's effect on movement speed
   or jerk cannot be judged.
2. **One task** (drinking: Pick and sip), right arm, seated, one chronic patient
   group with good hand function.
3. **No hand markers and no head markers.** Glass orientation, grip height, wrist
   angle and head posture are not measured. The sip constraint, the rim height
   (35 mm, weakly identified) and the neutral wrist are assumptions (§13). Head
   flexion is an untested prediction.
4. **The glass is a 0.25 kg point mass** on the hand. Its mass is not reported by
   MHH (§11).
5. **Fingers pinned** at 0 with no grip force in the core model. Wrist pinned at
   Pick in the IK and held at neutral at the sip. Wrist compensation cannot appear.
6. **Trunk angles are relative to rest** (frames before Pick). Absolute trunk
   posture is not measurable: there are no thorax landmarks (§6).
7. **Per-subject scaling covers the arm only.** Torso, head and mouth geometry are
   the reference body's, so wrist positions are compared relative to the shoulder
   centre (§13).
8. **Peak forces, masses and inertias are not scaled** (MHH records no body mass;
   §8). Absolute healthy strength exceeds older controls (§12).
9. **Ideal assistance device:** an exact torque source with no device mass,
   misalignment, interaction forces, saturation or dynamics. `GravitySupport` knows
   the model's own gravity exactly and does not compensate passive forces (§15).
10. **Fixed shoulder rhythm** in prediction (MyoArm has no muscles moving the
    clavicle or scapula). It causes a 3–6 cm shoulder-centre offset and the
    straight Pick elbow (§11c, §11d).
11. **One cost, effort + reserve.** Balance, gaze, comfort and dynamic costs are
    absent, so the trunk and head take shortcuts that only the trunk factor and
    passive charges restrain (§11d, §13).
12. **Deficits from one literature cohort** (Dewald & Beer 2001) more impaired than
    MHH. The synergy form (linear vs saturating) is unresolved (§14).
13. **Patients keep healthy trunk and neck strength.** No stroke values were found
    (§11, §14).
14. **Controller adaptation is assumed optimal:** the patient optimises the same
    cost with its coupled output (§14, coupling in the statics).
15. **Bench validation is partial** (section 4): posture effects plausible but only partly validated; muscle-activity effects overstated.

---

## 6. How to interpret bench results

1. **Compare against the same model's no-assist baseline**, on the same trials,
   group and settings. Do not compare absolute model values with patient data: the
   baseline itself is wrong in the ways listed in section 4 (shoulder 13° high,
   spurious lean).
2. **Use the linear synergy (default).** The saturating mode is contradicted by
   Ellis et al. 2017 and infeasible at the sip with its defaults (§15); it is kept
   only for sensitivity studies with other parameters. Part of any predicted benefit
   at Drink comes from removing the linear synergy's sideways-lean escape (the
   baseline's −18° lean falls to −9° at 50% gravity support): report lean and
   shoulder changes together.
3. **Treat muscle-activity changes as direction-only.** Static optimisation turns
   unneeded muscles fully off, so support effects on activation are overstated
   (Prange 2009: −25 to −50%; model −90 to −100%).
4. **Check the solves:**
   - `ok` must be True and `residual` < 10⁻³ N m for every row. Failed solves are
     not results.
   - **Multiple optima:** the bench flags a solve when another start converged
     within 5% of the best cost at a posture differing by more than 10° in an arm
     coordinate (summary.md WARNINGS). Large jumps between neighbouring assistance
     levels (elevation above 100°, the neck at its 48.9° limit) mean the solution
     changed branch, not that the law changed the behaviour.
   - **Received drive above 1:** capped at 1 with the linear synergy (§15); not capped in the saturating
     mode. The bench records `max_drive` and warns when it exceeds 1. Such solves are not physical.
5. **Read posture and drive together.** The model may answer support by moving
   (raising the arm) rather than by relaxing. In the demo, deltoid drive rose while
   the cost fell.
6. **Group level only:** subject-level differences between model subjects reflect
   arm length alone.
7. **Avoid scaled arms above about 90° elevation**: the biceps path can jump (§8).

---

## 7. Provenance

- **Data:** the MHH subset of the U-Limb dataset: Averta G et al. (2021), *U-Limb:
  a multi-modal, multi-center database on arm motion control in healthy and
  post-stroke conditions*, GigaScience 10:giab043 (PMC8212873). The dataset holds
  Vicon kinematics at 200 Hz (21 markers) and 12-channel EMG at 2 kHz. The EMG is
  a separate experiment, **not synchronised** with the kinematics, so it is used
  only at the pattern level (§10). Phase labels (`data/phase_indices/`) are
  hand-made.
- **Model:** `myo_sim` 0.2.5 (pinned in `pyproject.toml`), MyoSuite ≥ 3.1,
  MuJoCo 3.17, Python 3.11 (`myohemi` env).
- **Code version:** this card describes commit `0bf2cd8` (2026-12-16). The results
  table is from `output/posture/full_model.csv` and the EMG from
  `output/emg_audit/emg_pattern_model_vs_emg.csv` as committed then. Regenerate:
  `drinking.run_full()` (about 50 min) and `analysis/emg_pattern.py`.
- **Decisions and evidence:** `notes/decision.md` records every choice with its
  evidence and rejected alternatives. Current status and open items are in
  `notes/status.md`. The arm-support literature is in
  `notes/literature_arm_support.md`, and the deficit literature in
  `notes/literature_review.md`.
- **Assistance interface:** `bench/assist.py` (`GravitySupport`,
  `ConstantTorque`; sign = MuJoCo qfrc convention, + increases the joint angle),
  `Posture(assist=...)`; tests in `tests/test_assist.py` (§15).
