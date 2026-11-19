# Decisions, from raw files to the stroke-compliant arm

Every choice made between the raw MHH motion-capture CSVs and the joint angles,
with the evidence behind it and the alternatives rejected. Ordered as the data
flows. Recorded 2026-11-18. Numbers are reproducible from the commands given;
commit hashes point at the change.

Principle throughout: use only measured quantities and verified facts. Where
something cannot be measured with this marker set, say so instead of assuming it.

---

## 0. Data and cohort

| Decision | Evidence | Where |
|---|---|---|
| **Right arms only.** The pipeline uses the 76 top-level right-arm trials. All 30 left-arm trials sit in set-aside folders and are not used. | Protocol: healthy tested on the dominant hand, stroke on the impaired arm. The 2 left-handed healthy subjects (02, 10) and 8 left-affected stroke patients (S2, S6–S9, S18, S20, S21) are exactly the `tl = left` folders. | `data/audit.py` |
| **Cohort is 18 healthy / 9 stroke subjects** in the used trials (52 / 24 trials); 7 stroke / 18 trials after excluding S5 and S14 (2026-11-19, below). Across all folders there are 20 / 19 subjects. | Stage-1 audit, `output/audit/summary.md`. | `d759d9b` |
| **`dl` / `tl` in folder names = dominant / tested limb.** | Matches the protocol paper's handedness and affected-side counts exactly. | — |
| **`15_12_1` is not used** (no `ELB_M` at all; moved to `healthy/corrupted/`). **`S12_12_1` gets no model-free angles** (stage 3 needs `ELB_M` for the elbow centre; it is seen in 3 frames) **but is processed by the IK**, which does not use `ELB_M`. | Audit; stage 3 reports it as skipped. | — |
| **Phase labels are hand-made and irreplaceable.** Pick / Drink / Place frames per trial, kept in `data/phase_indices/` and tracked in git. | Clicked in the old `phase_selector.py`; no code can regenerate them. | — |

## 1. Lab frame

| Decision | Evidence | Where |
|---|---|---|
| **Z is up**, X runs from the subject's right to left, −Y is anterior (Vicon's default). | The chest plate's `CS_1→CS_2` edge (vertical in the protocol's Figure 3) lies 0.91 along Z; `CS_1→CS_4` lies 0.99 along X; the table-to-mouth hand movement is 0.80 along Z; the resting hand is in front (−Y) of the acromion in 76/76 trials. | `4f3fb42` |
| *Rejected: Y up.* The original pipeline assumed it. That made the chest plate look "flat", broke the trunk formula (it measured tilt about the plate's own normal) and produced the old "65° tilt" alignment. Every orientation result made before this is invalid. | | |

## 2. Reading the markers (stage 2)

| Decision | Evidence | Where |
|---|---|---|
| **No low-pass filter.** | Residual analysis: filtering at 6 Hz changes markers by 0.01 mm RMS (4 Hz: 0.06 mm). The data were smoothed before release; the old 2 Hz filter removed only real movement (0.6 mm RMS). | `data/preprocess.py`, `8cc5124` |
| **No interpolation of gaps.** | Only `ELB_M` ever has gaps (65/76 trials, 30% of frames on average, up to 99.9%); the other 20 markers are complete, i.e. gap-filled by the dataset authors. Straight-line filling invented elbow trajectories (in `S12_12_1` from a single visible frame). | `8cc5124` |
| *Rejected: the old pipeline's averaging of the three acromion markers into a "shoulder" point.* It sits on the skin over the acromion, not at the joint. Individual markers are used instead. | | |

## 3. Marker names

| Decision | Evidence | Where |
|---|---|---|
| **Acromion markers named by position:** most anterior = `SA_2`, most posterior = `SA_1`, the one on top = `SA_3`. Applied to every trial; changes 5 (`03_12_2`, `03_12_4`, `04_12_4`, `06_12_2`, `06_12_4`), whose released names of `SA_2` and `SA_3` are swapped. | 111/116 trials share that arrangement (protocol Figure 3 and the user's reading of `S16_12_1`). In the 5, `SA_3` is in front and `SA_2` on top; relative to the chest plate their positions are exchanged to within 0.2–1.6 mm. Front/back is used, not height: `SA_1` and `SA_3` are nearly level and their height order flips in 30 trials with front/back unchanged. | `preprocess.assign_acromion_by_position`, `3e3ffa6` |
| *Rejected: majority vote within a subject.* It "fixed" the one correct trial of subjects 03 and 06 to match their two wrong ones. Reverted in `590ffdf`. | | |
| **Forearm cluster named by position:** `RU_2` (distal) and `RU_1` (proximal) on the `WRA` side, `RU_3` and `RU_4` on the `WRB` side, as in the protocol figure (palm forward). | Measured along the `WRA→WRB` line perpendicular to the forearm, the released names match in all 30 left-arm trials and are mirrored in all 86 right-arm trials (26–64 mm margins; the two pairs never disagree). The names follow the cluster, not the anatomy. | `preprocess.assign_forearm_by_position`, `40d5c19` |
| **`WRA` is the thumb (radial) side, `WRB` the other side.** | Protocol figure; Vicon's standard wrist-bar convention. Two physical tests from the data were inconclusive, so this rests on the protocol. | — |
| **Not a ladder.** Only `WRA`/`WRB` and `ELB_L`/`ELB_M` straddle the limb. `RU_1–4` and `H_1–6` are patches on the outer side of the forearm and upper arm (`RU_1` and `RU_4` are both nearer `ELB_L` than `ELB_M` in 106–108/108 trials; the `H` "rungs" run front-to-back, 88° from the epicondyle line). | | |

## 4. `ELB_M` (medial epicondyle)

| Decision | Evidence | Where |
|---|---|---|
| **Excluded from IK tracking.** | The upper-arm cluster (`H_1–6`) and `ELB_L` already fix the humerus; using `ELB_M` only where seen would make the fit switch between data sets frame to frame. | `kinematics/ik.py` (`TRACKED`) |
| **Rebuilt for the model-free angles (stage 3) only**, from the rigid body `ELB_L + H_1–6` (Kabsch), and **used rebuilt in every frame**, not only where occluded. | Held-out error 6–9 mm median (time-separated split). Mixing measured and rebuilt positions put steps into the forearm angle: 1.67°/frame at the switches vs 0.055° elsewhere. | `preprocess.rebuild_marker`, `landmark_angles.py` |
| *Rejected: rebuilding from the opposite pairs' widths and directions ("ladder").* Off by 74–116 mm, because the neighbouring pairs are not parallel to the epicondyle line. A distance-only version (trilateration to `ELB_L`, `H_1–6`) works (8–10 mm) but is slightly worse than the rigid body. | | |
| *Rejected: functional elbow axis (SARA) as a substitute.* It lies 11–16° from the epicondyle line. | | |

## 5. Shoulder centre (GH)

| Decision | Evidence | Where |
|---|---|---|
| **Functional centre (SCoRE)** between the upper-arm cluster and the acromion triad, **pooled over the subject's trials**. | Per trial it is poorly determined (estimates from the two halves of a trial differ by 23 mm) because the humerus moves only 12–14° relative to the scapula, mostly in one plane. Pooled, leaving one trial out moves it 4.0 mm (median over subjects); after the acromion naming fix subject 03 went from 50 to 3.3 mm. Worst: subject 08 (~17 mm, smallest shoulder movement). | `kinematics/functional.py`, `landmark_angles.subject_gh` |

## 6. Model-free angles (stage 3: the independent reference)

| Decision | Evidence | Where |
|---|---|---|
| **Arm angles relative to gravity and the measured heading**, not to a thorax anatomical frame. Heading per trial from the chest plate's across-chest edge. | The marker set has no thorax landmarks (C7, T8, IJ, PX). The chest plate sits 2–42° off vertical depending on the subject, so its axes are not anatomical axes. | `kinematics/landmark_angles.py` |
| **Trunk angles are change from rest** (the frames before the labelled Pick; the protocol has 3 s of rest), in 3 axes: forward lean, sideways lean, twist. Signs: + forward, + towards the right, + turning left. | Absolute trunk posture is not measurable with this marker set. A sign error in forward lean (stage 3 had it backwards) was caught by comparing with stage 4 and fixed in `ba81d3f`. | |
| *Rejected: the first 5 frames as the baseline, ±40° clipping, rejecting tilts > 30°, sideways lean forced to 0.* | Arbitrary choices in the old pipeline. | |
| **Pronation: 0 = palm forward**, as the angle from the lateral→medial epicondyle line to the radial→ulnar wrist line about the forearm axis. | Valid because `WRA` is the thumb side. Subject means: 115–126° at rest. | `d49a892` |
| **Elbow flexion = angle between the upper-arm and forearm axes.** | Matches the ISB flexion component; the carrying angle lowers the 3D value slightly. | |

## 7. Model

| Decision | Evidence | Where |
|---|---|---|
| **MyoSuite 3.1's MyoArm, with its joint ranges unchanged**, plus our trunk on a movable base (x/y/z, twist, then sideways and forward lean at L4/L5). | The user checked MyoSuite's ranges against their paper. Widened ranges found in the vendored model (elbow −11° to 149°, wrist ±69°/±34°) were reverted (`404fc6c`); a test enforces identity with MyoSuite. | `models/.../myoarm_ik.xml` |
| **Elbow flexion limit relaxed to 150° at load time, for the experiments.** | Model-free peak flexion exceeds MyoSuite's 130° in 29/75 trials (max 147.8°). Not caused by the `ELB_M` rebuild (measured `ELB_M` gives the same peak), the definition, or the shoulder centre; after a worst-case skin-artefact allowance, 19 trials from 9 subjects still exceed 130°. The IK never reaches 150°. | `analysis/elbow_limit_check.py`, `a692969` |
| **Wrist flexion/deviation and the 20 finger joints pinned at 0.** | No marker on the hand. Left free, the solver bent the wrist to its limits to hide marker error and the fingers kept random start values. | |
| **Shoulder rhythm: 9 of MyoArm's 11 joint couplings enforced; the 2 sternoclavicular joints are free.** | See stage 4. | |

## 8. IK (stage 4)

| Decision | Evidence | Where |
|---|---|---|
| **Scaling: the model is scaled to the subject**, upper arm and forearm separately: GH → `ELB_L` and `ELB_L` → `WRA`/`WRB` midpoint, against the same landmarks on MyoArm (its own lateral-epicondyle and styloid marker sites). | The data are no longer squeezed to fit the model. Using `ELB_L` rather than the epicondyle midpoint removes the IK's last use of `ELB_M` (so `S12_12_1` runs); factors differ from the midpoint version by 3.2% / 2.0% median, and marker RMS is unchanged (healthy 5.16 → 5.22 mm, stroke without S12 4.44 → 4.51 mm). | `ik.segment_lengths`, `ik.model_lengths` |
| **Calibration at rest:** pose the model from anatomical landmarks only (GH, epicondyles, styloids, matched to MyoArm's own marker sites), then place every marker's site where it sits on its bone (median over rest frames). | | |
| **Trunk from the chest plate alone, then the arm with the trunk held** (each segment's pose from its own markers). | With one global fit, trunk forward lean agreed poorly with the plate (r = 0.10 on 6 subjects): the plate's markers are 3–5 cm apart, so tilting the model's trunk costs little error at the plate and buys a lot at the arm. | `ik.track` |
| **Sternoclavicular joints free of the rhythm.** | MyoArm's fixed rhythm cannot follow a shoulder that shrugs or pushes forward. With the trunk from the plate and the full rhythm, shoulder residuals rose to 7.6 mm; freeing the two sternoclavicular joints brings them back (5 mm) while the trunk stays exact. Freeing them alone, in a global fit, did nothing: the trunk was absorbing the shoulder movement. The collarbone moves ~4–6° from rest to mouth. | `ik.Kin(free_girdle=True)` |
| **Solver: bounded nonlinear least squares per frame** (scipy TRF), analytic MuJoCo Jacobians, equal marker weights, warm start. | Replaces the old damped solver with hand-set damping weights, 20 random restarts and recovery thresholds. | |
| **Variant comparison (6 subjects)** | (a) global fit, full rhythm: RMS 3.9 mm, trunk vs plate r = 0.10. (c) plate trunk, full rhythm: 6.8 mm, acromion 7.6 mm. **(d) plate trunk, free sternoclavicular: 4.7 mm, trunk r = 1.00, shoulder elevation r = 0.99 (chosen).** | `ba81d3f`; viewer: IK shoulder comparison artifact |

**Result (76 trials; 70 after excluding S5 and S14 on 2026-11-19, the remaining trials bit-identical, `output/ik4/ik_report.csv`):** marker RMS 5.2 mm healthy, 4.8 mm stroke (4.4 mm for the 7-patient cohort)
(subject means; S12 alone is 6.8 mm). Against the model-free angles (`output/ik4/validation.csv`):
trunk r = 1.00, shoulder elevation r = 0.99 (1.9° RMS), elbow r = 1.00 (< 1°), pronation r = 0.89
(different zero). The IK motion can be rendered on MyoArm with `python -m myohemi.viz.replay <trial>`.

`python -m myohemi.kinematics.ik --no-trunk-from-plate --no-free-girdle` reproduces variant (a).

## 9. Impairment: weakness (Phase 1)

| Decision | Evidence | Where |
|---|---|---|
| **Build on MyoSuite's extension points, not beside them.** | MyoSuite 3.1 already has uniform sarcopenia, 3CC-r fatigue, motor noise, reafferentation and an `ExcitationStage` hook (README's earlier "nothing in MyoSuite" claim was wrong and is corrected). | `impairment/weakness.py` |
| **Two weakness mechanisms, kept separate:** muscle loss = scale a group's peak force (active and passive drop together, MuJoCo's muscle model); reduced neural drive = cap a group's excitation (passive unchanged), as a MyoSuite `ExcitationStage`. | Post-stroke weakness has both causes; keeping them apart lets calibration test which the data support. Tested: active torque of the weakened group scales exactly by the factor, other groups unchanged, factor 1 changes nothing, and the ceiling works inside `myoArmReachRandom-v0` through MyoSuite's `ExcitationStageWrapper`. | `apply_force_weakness`, `ActivationCeiling` |
| **Muscle groups from the model's moment arms**, not from names. Elbow/forearm/wrist: largest generalised moment arm, direction anchored to one anatomically unambiguous muscle per hinge (brachialis, pronator quadratus, FCR, ECU) because hinge signs differ between MyoArm versions. Shoulder: 3D moment about the glenohumeral joint recovered by least squares (the shoulder axes are not orthogonal), read in anatomical axes from the scapula's neutral frame (OpenSim convention), at near-anatomical postures (15–30° elevation). | The vendored MyoArm and MyoSuite 3.1's arm (different joint/body names and sign conventions) now agree on all 50 shared muscles. Three earlier versions were wrong and caught by anatomy checks: hard-coded hinge signs, summing non-orthogonal axes, and an anterior axis taken from the radius origin (56° off). | `muscle_groups`, `output/impairment/muscle_groups.csv` |
| **Weakness will be set per muscle, fitted to measured strength — not by muscle group.** Each muscle's strength (or activation cap) is solved so the model's maximal isometric torque per joint action (shoulder flexion/abduction/rotation, elbow flexion/extension, forearm rotation, wrist) matches published paretic strength. Groups stay only for reporting. | The goal is realism (an arm that behaves like a stroke patient's for exoskeleton testing). Patient weakness is per muscle and is measured clinically per movement; two-joint muscles (biceps, triceps) are then weakened consistently at every joint they cross, with no hand-made group choice. This supersedes the open question of which group two-joint and ambiguous shoulder muscles belong to. Catches: ~7 torque targets for 50–63 muscles needs a documented tie-breaker (closest to uniform weakness); targets must come from literature (McCrea et al. 2003, Beer et al. 1999). | to do |

## 9b. Impairment: co-contraction (Phase 1, 2026-11-19)

| Decision | Evidence | Where |
|---|---|---|
| **Co-contraction as a MyoSuite `ExcitationStage`: directional coupling plus optional tonic floor.** Each antagonist muscle receives k × the mean excitation of its agonist group, added to its own command and computed from the input command (pairs do not feed each other); a floor sets a tonic minimum; output clipped to [0, 1]. Written as a coupling matrix so flexor synergy (cross-joint coupling) can use the same form. | Same extension point as the weakness ceiling; runs inside MyoSuite 3.1's arm env (tested). In that env the stage sees excitations *after* MyoSuite's action-to-excitation sigmoid. | `impairment/cocontraction.py`, `tests/test_cocontraction.py` |
| **Antagonist pairs are the two directions of one joint action from the muscle groups**, not hand-picked muscles. In the vendored MyoArm no muscle is primarily an internal rotator, so that group is empty and cannot be coupled. | `weakness.SHOULDER_GROUPS`, `weakness.ACTIONS`. | `cocontraction.ANTAGONIST_PAIRS` |
| **Order with the activation ceiling not fixed yet** (ceiling after co-contraction also caps the co-activated drive). | Modelling choice, user's decision. | Open |
| **Excess elbow co-contraction is measured in the patients' EMG.** Task 12, all-task-normalised envelopes, whole recording, subject means, Mann–Whitney. Cohort of 14 healthy / 7 stroke (after excluding S5, S14): biceps/triceps CCI 0.40 → 0.74 (p = 0.010), gain (triceps per unit biceps, slope through origin) 0.25 → 0.70 (p = 0.002); brachioradialis/triceps gain 0.34 → 0.82 (p = 0.007), CCI 0.55 vs 0.56 (n.s.). (With all 9 top-level patients it was CCI 0.67, p = 0.021; gain 0.64, p = 0.015.) Wrist and finger pairs: no group difference, and their gains exceed 1 in healthy subjects too: the extensors are the more active side while holding the cup, so "flexor drives extensor" is the wrong reading there. Elbow gains are the data anchor for k; EMG fraction-of-peak is read as excitation, which is an approximation. | `python -m myohemi.analysis.cocontraction_emg` | `output/emg_audit/cocontraction_task12*.csv` |

## 10. Project scope and plan (2026-11-18)

| Decision | Evidence | Where |
|---|---|---|
| **One paper: a stroke-compliant arm, validated against the MHH patients. The project stops there.** An exoskeleton/controller benchmark is future work. | A benchmark is only credible once the impaired arm is shown to behave like patients; the model paper is that foundation and is feasible with the data we have. | README "Roadmap", "Paper" |
| **The dataset is for validation**, not for tuning the deficits. Deficits are parameterised from the literature. | Avoids fitting the model to the very data used to judge it. | |
| **All four deficits, with synergy and co-contraction treated as primary.** | Weakness alone under-explained paretic deficits in Kopke et al. 2021 (co-activation reproduced them) and Sketch et al. 2017 (abnormal coupling dominated). Our cohort (FMA 16–20) is in the range where flexor synergy dominates (Dewald-lab cohorts FMA 18–49). | `notes/literature_review.md` §2 |
| **One controller objective for healthy and impaired arms**, validated on the 18 healthy subjects first; then add deficits with the controller fixed and test whether motion moves to the patients; per-deficit ablation. Candidate objectives: muscle effort, and the force-reserve cost (Faity et al. 2024). | Separates the effect of the deficits from the effect of the controller. Faity 2024: force reserve predicts trunk compensation under shoulder weakness, i.e. a testable hypothesis for our measured trunk lean. | README "Roadmap" steps 2–3 |
| **EMG obtained (2026-11-18), but it is not synchronised with the kinematics; use it at the pattern level, not frame by frame.** | `data/emg/{healthy,stroke}/`: 8.5 GB, 30 tasks; files are `subject_task_trial.csv` with **unpadded** healthy IDs (`1_12_2` = kinematics `01_12_2`), a first line of NUL padding, then 12 columns (raw volts, no header) at 2 kHz, in the order given by the dataset's own reader `data/emg/read_emgfiles.m` (matches the paper's Table 3): deltoid clavicular, biceps, triceps, FDS, extensor digitorum, brachioradialis, FCU, ECU, pronator teres, FCR, abductor pollicis brevis, abductor digiti minimi. Task 12: 119 files; 62 of our 76 trials have one. But EMG files are ~1.06 s shorter than the kinematics (IQR 0.75–1.33 s), and the deltoid+biceps envelope agrees with the same-named trial's wrist speed no better than with another trial of the same subject (peak cross-correlation 0.43 vs 0.42, p = 0.38). With separate data-collection IDs in the paper (H5/P3 vs H4/P2), the EMG is treated as **separate takes of the same task**. Usable for time-normalised, per-subject and group-level activation patterns (co-contraction, deltoid–biceps synergy, phase timing from the EMG itself); not for aligning muscle activity to our joint angles. | `data/emg/` (gitignored) |
| **Dataset paper confirms (2026-11-19): kinematics and EMG are separate MHH experiments.** Averta et al. 2021 (*GigaScience* 10:giab043, PMC8212873, full text read) lists MHH kinematics as experiments H4 (healthy) / P2 (stroke) and EMG as H5 / P3; within an experiment a NI EtherCAT system sent start/stop triggers to the acquisition systems, but nothing links a KIN trial to an EMG trial. Matches our measurement (EMG ~1 s shorter, no cross-correlation). Also from the paper: MHH stroke group β = 20 patients, FMA-UE 17.8 ± 2.1 (max 20), 12 right-arm affected, tested on the impaired arm; healthy group B = 20, tested on the dominant arm; Delsys Trigno, 12 muscles (Table 3 order = `read_emgfiles.m` order), mini sensors on PT, FCR, APB, ADM; SENIAM placement, skin impedance < 30 kΩ. No MVC trials are described. Per-patient FMA-UE, MM score, tested/impaired/dominant limb and time since stroke are in `Patients_details_MHH_extended.doc` inside the Dataverse `MHH.rar` (doi:10.7910/DVN/FU3QZ9) — not yet in `data/`. | Paper full text; Dataverse file list. | |
| **The MHH severity score is a 20-point partial FMA, not FMA-UE /66.** `Patients_details_MHH_extended.docx` (Dataverse `MHH.rar`): "FMA-UE Part C (Hand), which was extended by three further arm movements (shoulder anteversion, shoulder abduction, elbow flexion). In total 20 points"; mean 17.75 ± 2.05. Our patients therefore score 16–20 **out of 20**: good function on those items. Not convertible to the 66-point scale; "severe" withdrawn everywhere. MM (Mini-Mental) > 24 was an inclusion criterion. | Patient file, read 2026-11-19. | README, CLAUDE.md, literature review corrected |
| **Cohort per patient** (tested = impaired limb in all 20; sides match our folder assignment exactly). Right-arm cohort: S1 (36.6 y, 5.9 y post, FMA 16/20), S3 (59.0, 3.3, 19), S4 (50.6, 7.3, 19), **S5 (24.9, 20.2, 19: stroke at age 4.7)**, S11 (67.2, 3.8, 18), S12 (50.3, 8.5, 20), S13 (60.2, 2.3, 19), **S14 (56.1, 56.1, 17: perinatal stroke)**, S16 (62.3, 5.8, 20). All right-dominant. Set aside: S17 (perinatal, left-dominant, right impaired), S19 (right). Left-arm: S2, S6 (perinatal), S7, S8, S9, S18 (perinatal), S20, S21. No kinematics: S10. | Patient file (chronicity in weeks; age at stroke = age − chronicity). | Open: whether perinatal/childhood stroke (S14, S5) belongs in an adult-stroke model; a developing brain reorganises differently (e.g. ipsilateral projections). User decision. |
| **S5 and S14 excluded from the cohort (user decision, 2026-11-19).** S14 had a perinatal stroke (time since stroke = age, 56 y), S5 a stroke at age 4.7: a developing brain reorganises unlike an adult's (e.g. ipsilateral motor projections), so neither fits an adult-stroke model. Implemented in code, not by moving files: `data/audit.COHORT_EXCLUDED` + `in_cohort()`, used by stage 3, the IK, the EMG analysis and the tests (whose fixture moved from S5 to S16, thresholds unchanged). Cohort: 7 stroke patients / 18 trials, 18 healthy / 52 trials. | Patient file. | `data/audit.py` |
| **Task list (SoftPro protocol, paper Table 7):** 1–10 intransitive gestures (3 = "exultation", arm raised overhead with closed fist), 11–20 transitive (12 = drink from a glass, 13 = phone to ear, 17 = hat on head, 19 = receive a tray), 21–30 tool-mediated (22 = grasp a tennis racket and play a forehand). The all-task EMG peaks fall where expected: triceps and deltoid most often in task 3 (arm overhead), forearm and finger flexors in task 22 (racket grip and swing). (The Dataverse `plot_EMG.m`, written for the TUM data, names task 22 "smartphone"; the paper's table for the protocol is taken as authoritative.) | Paper Table 7; `output/emg_audit/subject_peaks.csv`. | |
| **EMG quality (task 12, 119 files): usable, with two problem sources.** No flat channels, no clipping, little crosstalk (largest median raw correlation 0.15, FDS–FCU), mains interference only in **healthy subject 1** (strong 50 Hz on all channels, most low-SNR channels; its kinematics were also excluded by the old pipeline). Deltoid baseline ~2 mV (≈100× normal) in S19, S20, S21 (set-aside trials) and subject 1: likely ECG or electrode contamination, check before use. Physiology as expected: deltoid, biceps, brachioradialis 1.4–1.5× more active mid-trial than at the rest ends; triceps near-silent (gravity-assisted lowering). Abductor pollicis brevis is ~6× larger than abductor digiti minimi, but consistent across 32/40 subjects, movement-locked and larger in stroke: read as grip activity, not artefact. | `python -m myohemi.data.emg`; `output/emg_audit/` | 
| **EMG exclusions applied: healthy subject 1 entirely; file S2_13_2; deltoid in S19, S20, S21.** Dropped, not filtered. S2_13_2 found by the all-task peak scan: median channel peak 2189 µV vs 17–72 µV in S2's other 89 files, pronator 817 mV. EMG analyses use the subjects of the kinematic cohort (top-level right-arm kinematics): 14 healthy / 7 stroke for task 12 (S5, S14 excluded with the cohort, below). S17 (set aside, "don't focus rn") and S19 ("corrupted") have right-arm EMG but are left out with their kinematics. | Audit findings above; all-task scan (`output/emg_audit/file_peaks.csv`); user decisions 2026-11-19. | `data/emg.EXCLUDED_SUBJECTS`, `EXCLUDED_FILES`, `EXCLUDED_CHANNELS` |
| **EMG normalised to each subject's peak envelope per muscle over all 30 tasks (peak-dynamic reference).** | Surface EMG amplitude depends on electrode placement and tissue, so raw µV cannot be compared across muscles or subjects. The dataset has no MVC trials; the all-task peak is the largest effort each muscle made in the protocol, so drinking-task values read as "fraction of that subject's own capacity in this protocol". Checked: each subject–muscle peak against the highest peak of any *other* task, ratio median 1.23, 99th percentile 3.6, max 4.4 with S2_13_2 removed: a continuous tail (tasks differ in effort, e.g. grip tasks for forearm flexors), no further single-file outliers, so no cut-off applied. Limitation: a weak patient's peak is their own reduced maximum, so this is relative effort, not force; a uniform drop in a patient's peaks would raise every muscle equally, so differences *between* muscles are the robust readout. | User decision 2026-11-19. | `data/emg.subject_peaks`, `file_peaks`; `output/emg_audit/subject_peaks.csv` (peak, task that set it, ratio to next task) |
| **S19, S20, S21: every channel is ~100× normal in every task** (median channel peak 3–15 mV vs 20–70 µV in other subjects), not single spikes: a gain or unit difference across the whole recording, of which the deltoid baseline was one symptom. Not used now (none is in the kinematic cohort); before using them (left-arm mirroring), find out whether their files were exported at a different gain. | All-task scan, 2026-11-19. | Open |
| **Rejected: making the platform paper primary** (the previous roadmap). | Needs the validated arm plus tasks, baselines and adoption evidence; harder to finish, and unconvincing without validation. | |

---

## Open

- **EMG:** exclusions and all-task normalisation applied (above). First pattern (task 12, 14 healthy / 7 stroke subjects, mean over the middle 30–70% of the recording, stroke/healthy): deltoid 1.25, biceps 1.29, extensor digitorum 1.30, APB 1.51; triceps 3.95, FCU 4.11, ADM 3.11, FCR 2.74, ECU 2.56, FDS 2.27, brachioradialis 2.14, pronator teres 1.77. Antagonists and distal muscles rise far more than the prime movers: consistent with co-contraction (triceps against the lifting biceps; wrist flexors with extensors) and distal flexor recruitment. (Normalised within task 12 only, deltoid had looked lower in stroke; that reading was an artefact of the reference.) To be tested at subject level, not yet a result. EMG files have no phase labels: task phases must be found from the EMG itself.
- **Extract literature numbers** not reachable automatically: per-action strength (McCrea, Eng & Hodgson 2003), coupling torques (Dewald & Beer 2001).
- **Novelty check:** full-text search of 2024–2026 work on hemiparetic-arm simulation before claiming novelty.
- **Subject 08's shoulder centre** varies ~17 mm between trials (smallest shoulder movement in the cohort).
- **Left-arm trials** (2 healthy, 8 stroke patients): need mirroring into the right-arm model before use.
- **The old pipeline** (`ik_clean.py`, `cs_plate.py`, `trc_data_scaler.py`, `batch.py`, `convert_csv2trc.py`, `output/ik/`) was deleted on 2026-11-18; it is in git history. Not needed by the new paper.
