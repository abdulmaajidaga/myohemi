# Status (2026-12-19; stale entries corrected 2026-12-22)

Review R3 fixes (2026-12-21/22): `review_r3/fix_log.md`.

One page: where the project stands, what is open, what is parked. Evidence and every decision:
[`decision.md`](decision.md). Plan of the current autonomous run: [`plan_autonomous_2026-12-17.md`](plan_autonomous_2026-12-17.md).
Update this page when a result changes.

## Autonomous run 2026-12-17: report

**Done**
- Drive cap (received drive ≤ 1): implemented, tested; does not bind in the drinking task (full model unchanged to 0.005 mm); binds in the Ellis posture.
- Ellis 2017: overclaim corrected; full text read later the same day: the protocol is elbow 110°, where the model holds only 12.5% load (biceps ×1.55 vs ×1.29) and fails from 25%. Prange 2009 rerun: unchanged.
- Passive triceps: full-cohort ×0.5 sensitivity (removes most of the lean, worsens shoulder/hand/neck); checked against independent data (Kodek & Munih 2003): plausible at the sip's shoulder elevation, ≈1.8× too high above horizontal. Core kept.
- Bench A hardened (controller checks, input pre-flight, `--quick`, arm-shift report). Design B built, checked (B1–B5) and merged.
- Paper v2 drafted end to end, reviewed by a hostile reviewer agent, review applied, citations verified.

**Failed / found wrong (reported, not hidden)**
- The model's lateral lean (−12.3° vs patients +0.1°) remains; its causes (linear synergy, passive triceps, static cost) are documented, none fixed by tuning.
- Two stroke models cannot follow healthy timing in design B.
- My decision-log entries on the triceps/Ellis link were wrong twice (sign, then the "triceps at max" reading: TRIlong was at 0); corrected with `check_elbow_strength`.

**Not reached**
- Healthy hand 24 mm low at the sip: explained (`check_sip_hand_height`): the free neck bows the head ~20° (healthy people tilt it back ~30°, Nakatake 2023). Kept free (no angle chosen by fit); paper discussion updated.
- Strength ratio: investigated (`check_elbow_strength`): upstream MyoArm extends weakly (healthy ext/flex 0.41 vs 0.71–0.90); with TRIlong passive force on shoulder rotation it explains most of the Ellis failure. Not changed (upstream model; moment-arm check against Murray 2000 pending).
- **Left-arm replication done (2026-12-18; decision.md §17).** User labelled all 30 trials (`viz/label_tool.py`); IK final, all accepted (RMS 3.8 / 3.9 mm). Criterion fixed in advance **met, but weak for the shoulder** (the no-deficit model also passes it; the 2 left-arm healthy subjects sit as low as the patients): 6 new patients vs the 18 healthy, Drink shoulder measured −11.1° (p 0.022), model −9.1°; wrist −63 mm (p 0.006), model −37 mm. Of the model's −9.1°, −3.6° is already in the no-deficit model. The known errors replicate (lean −7.1° vs +0.1°, axial rotation, hand forward/medial). Confound: non-dominant arms in 5/6. `python -m myohemi.analysis.left_replication`.
- A dynamic patient that predicts timing (design C): note `notes/design_C.md`. C2 done: strength does not set movement time in 22/25 models, so weakness alone does not predict the durations; C1 not warranted yet by the note's own rule. **New MyoArm artefact:** BIClong's wrapping jumps 70–90 mm on the plan path of three large-scaled subjects (S1, S3, 23), making S1's path infeasible (decision.md §16). Not modified (user decision: MyoArm stays upstream); affects design B for those subjects.
- Paper: BCa / permutation intervals, propagated synergy-gain uncertainty; sketch2017 citation check; authors and declarations.

## Paper audit (2026-12-18/19; decision.md §15, last row)

- **Main finding: effect size and spurious lean both depend on what the synergy gain is matched to.** Patients' total (core, 0.891): shoulder −7.4°, hand −47 mm, lean −12.3°. Patients' excess over controls (0.430): −3.1°, −9 mm, −0.2°. Measured −18.8°, −77 mm, +0.1°. Core unchanged; bench mode `--synergy linear-excess`; run both.
- Five audits (numbers, citations, consistency, novelty, hostile review): reports in `notes/audit_*_2026-12-18.md`, `notes/review_paper_v2_round2.md`. Paper revised throughout; `full_model.csv` reproduces from a clean checkout.
- Open for the authors: names, affiliations, declarations, repository and data DOIs.

## End goal (2026-12-16)

An open platform where anyone can test an exoskeleton controller on a stroke-impaired arm validated on
the MHH drinking data, with everything documented. Paper drafted afterwards (`paper/v2/`).

| Part | State |
|---|---|
| **A: quasi-static bench** (`python -m myohemi.bench run <controller.py>`) | Working, documented (`docs/BENCH_GUIDE.md`, `docs/MODEL_CARD.md`). Controller checks with one-line errors, `--quick` smoke test (~4.5 min), input checks for a fresh clone, arm-shift report. Reference runs of three controllers committed. |
| **B: dynamic environment** (`myohemi.envs`, `python -m myohemi.bench run-dynamic <controller.py>`) | Done. `DrinkExoEnv` / `DrinkMuscleEnv`; computed muscle control on A's inner problem. Replanned, B reproduces A's change (ratio 0.996–1.08, posture within 0.011°); with the plan fixed, gravity support gives about half of A's change. **2 of 7 stroke models (S1, S3) cannot follow the healthy-timed movement** (decision.md §16). Reference dynamic runs of three controllers committed. |
| **Paper** (`paper/v2/`) | Full draft, compiles (latexmk, ~25 pp): all sections, Supplement S1 (development history) and S2 (all measures), figures 1–8, tables 1–2. Hostile review applied (`notes/review_paper_v2.md`, response appended); citations audited (`notes/citation_check.md`). Author/declaration placeholders remain. |

## The question

Do literature-based deficits, driven by the same controller that reproduces healthy drinking,
reproduce how the MHH patients move, and which deficit matters most?

## Core model

| Part | Setting | Anchor |
|---|---|---|
| Controller | static posture, effort + force reserve (w 0.3, trunk factor 3), reserve slack, **received drive ≤ 1** (constraint, 2026-12-17) | calibrated on 18 healthy subjects (§11c–d) |
| Task | Pick: the measured wrist target. Drink: task-defined sip, rim 35 mm above the MCP line, neck free, wrist held at neutral | §13, §14 |
| Weakness | per-muscle strength fitted to Dewald & Beer 2001's patients | Table 2 |
| Flexor synergy | stroke only, linear, gain 0.891 on elbow flexors, supinator, wrist + finger flexors, triggered by the elevation-axis abduction effort | Dewald & Beer 2001 Fig. 4 |
| Co-contraction | elbow flexor ↔ extensor 0.250, both groups | MHH healthy EMG |
| Glass | 0.25 kg point mass on the hand, fingers pinned | |

## Results: stroke − healthy (subject means, 95% bootstrap CI; `output/paper/paper_stats.csv`)

| Phase | Measure | Measured (p) | Model, no deficit | Model, full |
|---|---|---|---|---|
| Drink | shoulder elevation | **−18.8° [−29.5, −8.2] (0.009)** | +0.4° | −7.4° [−9.2, −5.7] |
| Drink | wrist height | **−77 mm [−116, −37] (0.002)** | −1 mm | −47 mm [−56, −36] |
| Drink | wrist forward | +36 mm (0.029) | +1 mm | −12 mm (wrong sign) |
| Drink | trunk lateral | +0.1° (0.88) | −0.1° | **−12.3°** (spurious) |
| Drink | neck flexion | not measured | +1.3° | +16.9° |
| Pick | elbow flexion | +15.8° (0.012) | +9.5° | +6.0° |

Drink is the real test (Pick follows the measured wrist). The deficits move the sip in the measured
direction but reproduce under half of the shoulder drop, and add a sideways lean the patients do not show.

**Robustness (review R3, 2026-12-22; decision.md §18).** The shoulder's direction is conditional on Dewald
& Beer's weakness pattern: uniform weakness with the core synergy raises the shoulder (+18.9°); with the
weakness ratios and synergy target drawn within their published uncertainty it is negative in 10 of 22
draws (95% PI [−8.8, +59.3]°, excluding the measured −18.8°; a high-arm optimum whenever the drawn
internal-rotation ratio is ≤ 0.42). The lower hand survives (21 of 22 draws); the lean is present in all. Structural choices (specification curve, 193 sip specifications): shoulder lower in 125; in 45 of 49 with Dewald weakness and the elevation trigger, but never by more than 9.8°; reversed by the thorax-anterior trigger or McCrea weakness alone; every specification reaching the measured drop has McCrea weakness, under which 37% of stroke solves fail.
The lean depends on the long head of triceps' shoulder-rotation moment arm (scaled to MoBL-ARMS: lean gone,
healthy fit broken) and partly on the static cost's price of passive moments (−7.1°); the reserve's slope
and the synergy's free drive do not cause it. Outputs: `output/paper/{prediction_interval,baselines_summary,
sensitivity_summary,specification_curve}*.csv`; paper Table 4, Figure 6, Tables S4–S5.

## Validation against arm-support studies (nothing fitted)

- **Ellis et al. 2017** (corrected 2026-12-17, drive cap on): biceps drive rises with abduction load where
  the model can hold the posture (0–12.5% or 0–25% load), more steeply than measured; the model cannot
  hold the higher loads. Saturating synergy: contradicted.
- **Prange et al. 2009**: activity falls under gravity support, as measured, but by 70–100% vs 25–50%;
  brachioradialis rises.

## Diagnostics this run (2026-12-17)

- **Passive triceps (MyoArm)** gives ≈ 5 N m at the elbow at the sip, against a gravity moment < 0.5 N m.
  Since checked against a human reference (Kodek & Munih 2003: plausible at the sip's shoulder elevation,
  ≈1.8× too high above horizontal) and run as a full-cohort ×0.5 sensitivity
  (`full_model_triceps_half.csv`; item under "Done" above and "Parked" below). Core not changed.
- **Pick elbow** (30° vs 58°): geometric, the model's shoulder 45–72 mm too far back (trunk lean chosen
  by the cost, rhythm retraction, no protraction). With the trunk held at the measured chest angles the
  healthy model's elbow error falls from −27.6° to −3.5° on average (17/18 first trials solved; per subject
  −14.9 to +5.8°; decision.md 15, 2026-12-22).
- **Bench Pick results jump between branches** (up to 42° arm change for a 2 N m elbow torque); Drink
  stays within 4°. The guide warns.

## Open, in order of importance

1. Drink: shoulder too high and spurious lean. Candidate causes, none adopted (each would be fitted to
   the validation data): synergy form, MyoArm's passive triceps (force and shoulder-rotation moment arm;
   tested 2026-12-22, decision.md §18), a static cost's price of passive moments.
1b. The shoulder's direction depends on the weakness pattern (internal-rotation ratio above all).
   Per-action strength measured in the predicted patients would test it.
2. Healthy Drink hand too low at the sip: explained, not fixed (the free neck bows the head; item under
   "Not reached" above and the paper's Discussion). No head angle is chosen by fit.
3. Elbow extension/flexion strength ratio 0.29 vs Ellis's patients 0.63.
4. Stroke elbow co-contraction: model k 0.25 (simulated gain median 0.19) vs 0.70 in the EMG.
5. Muscle-level outputs overstated (static optimisation).
6. Design B: healthy hold oscillates under gravity support (drift 1.84°, activation lag vs CMC gains);
   episodes 2–3× slower than real time.

## Parked (extensions, switchable, not in the core model)

- **Grip** (`EXTENSIONS["grip"]`): contact grasp + grip → wrist coupling; output `full_model_grip.csv`.
- **Passive triceps halved** (`EXTENSIONS["triceps_passive_half"]`): sensitivity only. Full cohort: the stroke lateral-lean difference goes from −12.3° to −2.0° (measured +0.1°), but shoulder, wrist height and neck get worse (decision.md §15).
- **Saturating synergy** (`synergy_mode="saturating"`): contradicted; sensitivity only.
- **Spasticity**: implemented, off in A and B.
