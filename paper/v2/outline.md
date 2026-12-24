# Paper v2 outline (draft, 2026-12-17)

**Working title:** A stroke-impaired musculoskeletal arm, validated on drinking kinematics, as an open
test bench for upper-limb exoskeleton controllers.

**Target:** Journal of NeuroEngineering and Rehabilitation (Research article). LaTeX, natbib author–year.
The earlier manuscript (v1, `paper/`) is not reused.

**Rule:** every number in the text comes from a committed file in `output/` produced at one pinned
commit (recorded in `paper/v2/numbers.md` with file, row filter and commit); every modelling claim has a
`notes/decision.md` row. Failures are results.

## The question and the answer (one paragraph each, for the abstract)

- Q: Do literature-based post-stroke deficits (weakness, flexor synergy, elbow co-contraction), added to a
  controller calibrated on healthy people, reproduce how stroke patients hold the arm while drinking, and
  can such a model serve as an open bench for testing exoskeleton assistance?
- A (honest): the deficits move the simulated sip toward the patients in direction (hand lower: −47 mm vs
  −77 mm measured; shoulder lower: −7° vs −19°), not fully in size, and partly by a sideways trunk lean the
  patients do not show (an escape from the linear synergy). The synergy's graded response to arm support
  agrees with Ellis 2017; muscle-activity changes under support agree in direction with Prange 2009 but are
  overstated. The bench reports, per controller, the change in posture, effort and muscle drive with these
  limits printed on every scorecard. [B results added if B passes its checks.]

## Sections

1. **Introduction** — drafted by agent (`intro.tex`), citations only from verified notes.
2. **Methods**
   2.1 Data: MHH drinking task (Averta 2021), 7 chronic stroke (partial FMA 16–20/20), 18 healthy, right arms;
       exclusions (S5, S14; healthy subject 1 EMG); Pick and Drink frames hand-labelled.
   2.2 Kinematics: Z-up lab frame, marker assignment by position, MyoArm (myo_sim 0.2.5) IK with trunk from
       the chest plate, sternoclavicular joints free; IK accuracy.
   2.3 Musculoskeletal model: MyoArm + trunk + neck (sip), similarity scaling, passive trunk/neck tissue,
       glass as point mass, wrist held.
   2.4 Controller: static posture optimisation (effort + force reserve; reserve slack); inner convex problem
       solved through its dual; outer SLSQP over multiple starts; received drive ≤ 1 (new constraint).
   2.5 Calibration on healthy subjects only (w, trunk factor, rim height; leave-one-out).
   2.6 Deficits from the literature: Dewald & Beer 2001 weakness; linear flexor synergy (gain 0.891,
       elevation-axis trigger); co-contraction 0.25 (MHH healthy EMG); alternatives tested (saturating synergy,
       McCrea weakness).
   2.7 Validation protocol: stroke − healthy differences on subject means; Mann–Whitney; 95% bootstrap CIs;
       ablation by deficit; EMG pattern (peak-normalised, separate takes); arm-support studies (Ellis 2017,
       Prange 2009) — validation only, nothing fitted.
   2.8 The bench (design A): assistance law tau(q) as an external generalised force; the patient re-solves;
       scorecard fields; warnings (failed, multiple optima, drive); cache; reference controllers.
   2.9 [If B passes] Dynamic environment: CMC patient with A's inner problem, plan from A, healthy timing.
3. **Results**
   3.1 IK accuracy (Table 1).
   3.2 Healthy calibration and fit (Fig 3).
   3.3 Stroke vs healthy: measured vs model at Pick and Drink (Fig 4, Table 2).
   3.4 Which deficit does what: ablation (Fig 5) and the lean mechanism.
   3.5 Muscle activity vs EMG (Fig 6).
   3.6 Arm-support validation (Fig 7).
   3.7 Bench: three reference controllers (Fig 8); [B example, Fig 9].
4. **Discussion** — what holds (direction, graded synergy), what fails and why (shoulder 13° high,
   lean, healthy hand 24 mm low, EMG magnitude, Pick elbow), how a bench user should read a scorecard,
   relation to prior hemiparetic models, limitations (static, two phases, 7 patients with mild hand
   impairment, Dewald-cohort deficits more severe than MHH, no device dynamics in A), future work.
5. **Conclusions**; availability (code, processed data); declarations placeholders.

## Figures and tables → source files

| Item | Content | Source (committed) |
|---|---|---|
| Fig 1 | Pipeline: markers → IK → targets; model; deficits; solver; bench | schematic (drawn in TikZ or matplotlib) |
| Fig 2 | Model at the sip, healthy vs stroke model, render | `viz/drink_pose.py` (MUJOCO_GL=osmesa) |
| Table 1 | IK marker RMS, agreement with model-free angles | `output/ik4/ik_report.csv`, `validation.csv` |
| Fig 3 | Healthy model vs healthy subjects per joint (Pick, Drink) | `output/posture/full_model.csv` + IK targets |
| Fig 4 / Table 2 | stroke − healthy: measured, no-deficit model, full model; CIs | `full_model.csv` (or `full_model_drivecap.csv` if adopted), IK |
| Fig 5 | Ablation by deficit; lean parts | `output/posture/diagnostics/stroke_decomposition*.csv`, `lean_parts*.csv` |
| Fig 6 | EMG pattern stroke/healthy ratio, model vs MHH | `output/emg_audit/emg_pattern_model_vs_emg.csv` |
| Fig 7 | Ellis 2017 biceps vs load; Prange 2009 EMG under support | `output/bench/validation/*.csv` |
| Fig 8 | Bench: change in cost, posture, drive for 3 controllers | `output/bench/{gravity50,gravity100,elbow_extension_assist}/scorecard.csv` |
| Fig 9 | [B] time series of one episode with and without device | `output/envs/...` |

## Statistics (to do in the figures stage)

- Subject means (trials averaged within subject), then group comparison: Mann–Whitney U, exact p; 95%
  bootstrap CI of the difference of means (10 000 resamples, subjects resampled within group, seed fixed).
- Model vs measured: same statistic on the model's per-subject predictions; report agreement as the
  difference of differences with its CI. No multiple-comparison claims beyond the pre-listed measures.
