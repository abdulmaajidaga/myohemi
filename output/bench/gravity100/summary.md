# Test-bench scorecard: gravity100

GravitySupport(1.0) on shoulder_elv: the whole gravity moment of arm, hand and glass (and of the girdle moved by the shoulder rhythm) about shoulder elevation, at every posture.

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
- Synergy: linear (core), its graded response to arm support agrees with Ellis et al. 2017; the
  saturating mode is contradicted by Ellis 2017 and infeasible at the sip with its defaults (§15).
- Muscle-activity changes are direction-only: static optimisation turns unneeded muscles fully off,
  so support effects on activation are overstated (Prange 2009: −25 to −50%; model −90 to −100%).
- The sip has multiple optima (flagged below); a change of branch is not a smooth effect of the device.
- The assistance is an ideal joint torque source: no device mass, misalignment, interaction forces,
  saturation or dynamics.

Run: groups stroke, healthy; phases pick, drink; trials first; synergy modes linear; code version `src-df3c4dc0a1f544a9`;
50 assisted solves, 0 failed (baseline or assisted). Changes = assisted − no assistance,
mean ± SD over subject means (failed solves excluded); measured = the MHH subjects' IK at the same
phase (subject means), "–" where not measured.

## stroke · pick · synergy linear

n subjects 7 (of 7); solves ok 7/7; multiple optima: baseline 0, assisted 0

| measure | no assistance | assisted | change | measured, patients | measured, healthy |
|---|---|---|---|---|---|
| shoulder elevation (deg) | 40.4 ± 14.3 | 39.8 ± 11.0 | -0.6 ± 7.1 | 40.6 ± 7.9 | 45.0 ± 6.8 |
| elbow flexion (deg) | 36.2 ± 37.1 | 37.7 ± 24.3 | 1.5 ± 17.0 | 72.8 ± 10.3 | 57.7 ± 13.5 |
| trunk lateral (deg, + right) | -3.4 ± 1.4 | -4.6 ± 1.1 | -1.2 ± 1.5 | -1.3 ± 1.0 | -0.5 ± 0.6 |
| trunk forward (deg) | -3.7 ± 3.2 | -5.6 ± 0.5 | -1.9 ± 2.9 | 2.3 ± 1.8 | 0.6 ± 1.1 |
| wrist up (mm) | -217.4 ± 26.1 | -220.4 ± 24.3 | -3.0 ± 3.5 | -218.1 ± 24.5 | -212.3 ± 29.1 |
| wrist forward (mm) | 432.8 ± 64.8 | 445.8 ± 30.8 | 13.0 ± 45.3 | 371.0 ± 19.6 | 413.6 ± 43.2 |
| cost | 2.921 ± 0.973 | 0.636 ± 0.322 | -2.284 ± 1.237 | – | – |
| a deltoid clavicular | 0.076 ± 0.033 | 0.000 ± 0.000 | -0.076 ± 0.033 | – | – |
| a biceps | 0.290 ± 0.176 | 0.003 ± 0.006 | -0.287 ± 0.177 | – | – |
| a triceps | 0.104 ± 0.111 | 0.008 ± 0.005 | -0.096 ± 0.114 | – | – |
| synergy effort e | 0.164 ± 0.078 | 0.002 ± 0.005 | -0.162 ± 0.078 | – | – |
| peak assist torque (N m) | 0.0 ± 0.0 | 8.8 ± 1.1 | 8.8 ± 1.1 | – | – |

## stroke · drink · synergy linear

n subjects 7 (of 7); solves ok 7/7; multiple optima: baseline 0, assisted 0

| measure | no assistance | assisted | change | measured, patients | measured, healthy |
|---|---|---|---|---|---|
| shoulder elevation (deg) | 65.5 ± 1.5 | 87.6 ± 1.7 | 22.0 ± 1.6 | 51.8 ± 13.6 | 69.5 ± 12.7 |
| elbow flexion (deg) | 133.3 ± 2.5 | 128.5 ± 3.7 | -4.8 ± 1.3 | 123.1 ± 5.0 | 125.5 ± 5.3 |
| trunk lateral (deg, + right) | -18.3 ± 5.9 | -5.3 ± 0.3 | 13.0 ± 6.2 | -0.7 ± 2.5 | -1.3 ± 1.9 |
| trunk forward (deg) | -6.2 ± 0.6 | -5.0 ± 0.1 | 1.2 ± 0.5 | -2.5 ± 6.1 | -1.8 ± 3.4 |
| neck flexion (deg) | 36.5 ± 2.9 | 15.2 ± 1.4 | -21.4 ± 1.9 | – | – |
| wrist up (mm) | 34.5 ± 14.3 | 106.9 ± 4.0 | 72.4 ± 12.0 | 23.3 ± 50.9 | 97.0 ± 40.4 |
| wrist forward (mm) | 195.3 ± 8.7 | 194.1 ± 4.8 | -1.3 ± 5.5 | 246.7 ± 31.4 | 211.2 ± 35.9 |
| cost | 8.208 ± 0.928 | 2.863 ± 0.361 | -5.345 ± 0.673 | – | – |
| a deltoid clavicular | 0.134 ± 0.017 | 0.157 ± 0.005 | 0.023 ± 0.020 | – | – |
| a biceps | 0.291 ± 0.027 | 0.211 ± 0.036 | -0.080 ± 0.013 | – | – |
| a triceps | 0.054 ± 0.012 | 0.038 ± 0.006 | -0.017 ± 0.014 | – | – |
| synergy effort e | 0.326 ± 0.030 | 0.216 ± 0.013 | -0.111 ± 0.032 | – | – |
| peak assist torque (N m) | 0.0 ± 0.0 | 6.8 ± 0.2 | 6.8 ± 0.2 | – | – |

## healthy · pick · synergy none

n subjects 18 (of 18); solves ok 18/18; multiple optima: baseline 2, assisted 0

| measure | no assistance | assisted | change | measured, patients | measured, healthy |
|---|---|---|---|---|---|
| shoulder elevation (deg) | 43.8 ± 9.6 | 44.5 ± 10.2 | 0.7 ± 3.6 | 40.6 ± 7.9 | 45.0 ± 6.8 |
| elbow flexion (deg) | 30.2 ± 16.1 | 30.6 ± 16.4 | 0.4 ± 6.0 | 72.8 ± 10.3 | 57.7 ± 13.5 |
| trunk lateral (deg, + right) | -4.2 ± 0.8 | -4.4 ± 1.0 | -0.3 ± 0.9 | -1.3 ± 1.0 | -0.5 ± 0.6 |
| trunk forward (deg) | -4.5 ± 3.0 | -4.8 ± 3.0 | -0.3 ± 0.5 | 2.3 ± 1.8 | 0.6 ± 1.1 |
| wrist up (mm) | -216.3 ± 29.0 | -217.2 ± 29.4 | -0.9 ± 2.2 | -218.1 ± 24.5 | -212.3 ± 29.1 |
| wrist forward (mm) | 460.9 ± 36.0 | 459.5 ± 40.1 | -1.4 ± 12.3 | 371.0 ± 19.6 | 413.6 ± 43.2 |
| cost | 0.638 ± 0.472 | 0.344 ± 0.266 | -0.293 ± 0.242 | – | – |
| a deltoid clavicular | 0.123 ± 0.020 | 0.000 ± 0.000 | -0.123 ± 0.020 | – | – |
| a biceps | 0.017 ± 0.018 | 0.003 ± 0.007 | -0.014 ± 0.021 | – | – |
| a triceps | 0.005 ± 0.005 | 0.004 ± 0.004 | -0.001 ± 0.006 | – | – |
| synergy effort e | – | – | – | – | – |
| peak assist torque (N m) | 0.0 ± 0.0 | 9.2 ± 1.0 | 9.2 ± 1.0 | – | – |

## healthy · drink · synergy none

n subjects 18 (of 18); solves ok 18/18; multiple optima: baseline 0, assisted 0

| measure | no assistance | assisted | change | measured, patients | measured, healthy |
|---|---|---|---|---|---|
| shoulder elevation (deg) | 73.0 ± 3.2 | 92.0 ± 3.3 | 19.0 ± 0.5 | 51.8 ± 13.6 | 69.5 ± 12.7 |
| elbow flexion (deg) | 128.5 ± 2.8 | 126.7 ± 2.8 | -1.8 ± 0.2 | 123.1 ± 5.0 | 125.5 ± 5.3 |
| trunk lateral (deg, + right) | -6.0 ± 0.2 | -5.2 ± 0.2 | 0.8 ± 0.2 | -0.7 ± 2.5 | -1.3 ± 1.9 |
| trunk forward (deg) | -4.6 ± 0.3 | -4.4 ± 0.2 | 0.2 ± 0.1 | -2.5 ± 6.1 | -1.8 ± 3.4 |
| neck flexion (deg) | 19.7 ± 4.7 | 3.8 ± 2.4 | -15.9 ± 2.3 | – | – |
| wrist up (mm) | 81.1 ± 1.7 | 125.6 ± 3.5 | 44.5 ± 3.5 | 23.3 ± 50.9 | 97.0 ± 40.4 |
| wrist forward (mm) | 207.6 ± 6.5 | 188.0 ± 5.2 | -19.7 ± 1.4 | 246.7 ± 31.4 | 211.2 ± 35.9 |
| cost | 2.289 ± 0.238 | 1.265 ± 0.210 | -1.024 ± 0.032 | – | – |
| a deltoid clavicular | 0.225 ± 0.008 | 0.175 ± 0.008 | -0.050 ± 0.005 | – | – |
| a biceps | 0.069 ± 0.024 | 0.055 ± 0.018 | -0.014 ± 0.008 | – | – |
| a triceps | 0.016 ± 0.005 | 0.017 ± 0.007 | 0.001 ± 0.002 | – | – |
| synergy effort e | – | – | – | – | – |
| peak assist torque (N m) | 0.0 ± 0.0 | 6.7 ± 0.2 | 6.7 ± 0.2 | – | – |

## Warnings

- MULTIPLE OPTIMA, baseline: healthy 07_12_2 pick none: 4 other start(s) within 0.7% of the best cost, arm differing by up to 22°
- MULTIPLE OPTIMA, baseline: healthy 13_12_1 pick none: 2 other start(s) within 0.3% of the best cost, arm differing by up to 20°
