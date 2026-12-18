# Test-bench scorecard: gravity50

GravitySupport(0.5) on shoulder_elv: half the gravity moment of arm, hand and glass (and of the girdle moved by the shoulder rhythm) about shoulder elevation, at every posture.

**Read this first.** The patient model is a quasi-static posture solver (MyoSuite MyoArm, effort +
force-reserve cost) calibrated on 18 healthy subjects and compared with 7 stroke patients (MHH
drinking task, right arms; FMA-UE subscore 16–20 of 20, i.e. mild hand impairment, not the 66-point
scale). Model card: [docs/MODEL_CARD.md](../../../docs/MODEL_CARD.md).

Validated scope and known limitations (status of the core model, notes/status.md):
- Static postures at two phases only (Pick: hand at the glass, following the measured wrist target, so
  Pick tests little; Drink: task-defined sip). No dynamics, no timing, no movement between phases.
- Drink, stroke model vs patients: the shoulder stays ~13° too high (65.5° vs 52.5°) and the stroke
  model's trunk leans about −18° sideways (patients ≈ 0°), an escape from the linear synergy (known
  artefact). Healthy model: hand ~24 mm low at the sip. Muscle pattern vs EMG: rank ρ 0.43; forearm activity overshoots.
- Synergy: linear (core). Under Ellis et al. 2017's abduction loads its biceps drive rises with load
  where the model can hold the posture (only 0–12.5% load at the protocol's elbow 110°), more steeply
  than measured, and the model cannot hold the higher loads; the saturating mode is contradicted by Ellis 2017 and infeasible
  at the sip with its defaults (§15).
- Muscle-activity changes are direction-only: static optimisation turns unneeded muscles fully off,
  so support effects on activation are overstated (Prange 2009: −25 to −50%; model −90 to −100%).
- The sip has multiple optima (flagged below); a change of branch is not a smooth effect of the device.
- The assistance is an ideal joint torque source: no device mass, misalignment, interaction forces,
  saturation or dynamics.

Run: groups stroke; phases drink; trials first; synergy modes linear, linear-excess; code version `src-25cbebba648f47ad`;
14 assisted solves, 0 failed (baseline or assisted). Changes = assisted − no assistance,
mean ± SD over subject means (failed solves excluded); measured = the MHH subjects' IK at the same
phase (subject means), "–" where not measured.

## stroke · drink · synergy linear

n subjects 7 (of 7); solves ok 7/7; multiple optima: baseline 0, assisted 0

posture shift, assisted vs no assistance (largest |change| over the arm coordinates): median 11.4°, max 13.2° (shoulder_elv, S1_12_2); 5/7 solves moved more than 10° (the multiple-optima distance). Not a branch test: a smooth effect can exceed it; check large shifts against the multiple-optima flags and the scorecard (arm_shift_deg).

| measure | no assistance | assisted | change | measured, patients | measured, healthy |
|---|---|---|---|---|---|
| shoulder elevation (deg) | 65.5 ± 1.5 | 76.6 ± 1.3 | 11.1 ± 1.7 | 51.8 ± 13.6 | 69.5 ± 12.7 |
| elbow flexion (deg) | 133.3 ± 2.5 | 130.4 ± 3.2 | -2.9 ± 0.8 | 123.1 ± 5.0 | 125.5 ± 5.3 |
| trunk lateral (deg, + right) | -18.3 ± 5.9 | -8.6 ± 2.8 | 9.8 ± 4.5 | -0.7 ± 2.5 | -1.3 ± 1.9 |
| trunk forward (deg) | -6.2 ± 0.6 | -5.4 ± 0.3 | 0.8 ± 0.4 | -2.5 ± 6.1 | -1.8 ± 3.4 |
| neck flexion (deg) | 36.5 ± 2.9 | 26.7 ± 2.2 | -9.8 ± 1.0 | – | – |
| wrist up (mm) | 34.5 ± 14.3 | 74.6 ± 8.8 | 40.2 ± 8.9 | 23.3 ± 50.9 | 97.0 ± 40.4 |
| wrist forward (mm) | 195.3 ± 8.7 | 200.7 ± 6.1 | 5.3 ± 3.9 | 246.7 ± 31.4 | 211.2 ± 35.9 |
| cost | 8.208 ± 0.928 | 5.005 ± 0.614 | -3.203 ± 0.355 | – | – |
| a deltoid clavicular | 0.134 ± 0.017 | 0.148 ± 0.010 | 0.014 ± 0.012 | – | – |
| a biceps | 0.291 ± 0.027 | 0.251 ± 0.021 | -0.040 ± 0.010 | – | – |
| a triceps | 0.054 ± 0.012 | 0.043 ± 0.006 | -0.011 ± 0.014 | – | – |
| synergy effort e | 0.326 ± 0.030 | 0.278 ± 0.018 | -0.049 ± 0.021 | – | – |
| peak assist torque (N m) | 0.0 ± 0.0 | 3.4 ± 0.1 | 3.4 ± 0.1 | – | – |

## stroke · drink · synergy linear-excess

n subjects 7 (of 7); solves ok 7/7; multiple optima: baseline 0, assisted 0

posture shift, assisted vs no assistance (largest |change| over the arm coordinates): median 9.8°, max 11.0° (shoulder_elv, S13_12_1); 3/7 solves moved more than 10° (the multiple-optima distance). Not a branch test: a smooth effect can exceed it; check large shifts against the multiple-optima flags and the scorecard (arm_shift_deg).

| measure | no assistance | assisted | change | measured, patients | measured, healthy |
|---|---|---|---|---|---|
| shoulder elevation (deg) | 69.8 ± 1.4 | 79.3 ± 1.5 | 9.5 ± 1.3 | 51.8 ± 13.6 | 69.5 ± 12.7 |
| elbow flexion (deg) | 129.6 ± 3.8 | 128.6 ± 3.8 | -1.0 ± 0.2 | 123.1 ± 5.0 | 125.5 ± 5.3 |
| trunk lateral (deg, + right) | -6.2 ± 0.4 | -5.8 ± 0.3 | 0.4 ± 0.1 | -0.7 ± 2.5 | -1.3 ± 1.9 |
| trunk forward (deg) | -4.6 ± 0.2 | -4.7 ± 0.1 | -0.1 ± 0.1 | -2.5 ± 6.1 | -1.8 ± 3.4 |
| neck flexion (deg) | 23.7 ± 3.1 | 17.6 ± 2.0 | -6.1 ± 1.2 | – | – |
| wrist up (mm) | 71.9 ± 2.7 | 92.8 ± 4.6 | 20.9 ± 2.9 | 23.3 ± 50.9 | 97.0 ± 40.4 |
| wrist forward (mm) | 210.5 ± 4.2 | 204.5 ± 4.5 | -6.0 ± 1.7 | 246.7 ± 31.4 | 211.2 ± 35.9 |
| cost | 5.567 ± 0.489 | 3.853 ± 0.410 | -1.714 ± 0.101 | – | – |
| a deltoid clavicular | 0.210 ± 0.008 | 0.181 ± 0.009 | -0.029 ± 0.003 | – | – |
| a biceps | 0.208 ± 0.024 | 0.186 ± 0.034 | -0.022 ± 0.014 | – | – |
| a triceps | 0.040 ± 0.006 | 0.037 ± 0.007 | -0.003 ± 0.002 | – | – |
| synergy effort e | 0.452 ± 0.013 | 0.360 ± 0.016 | -0.093 ± 0.010 | – | – |
| peak assist torque (N m) | 0.0 ± 0.0 | 3.5 ± 0.1 | 3.5 ± 0.1 | – | – |

## Warnings

None.
