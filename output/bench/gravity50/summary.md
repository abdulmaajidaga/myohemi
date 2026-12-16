# Test-bench scorecard: gravity50

GravitySupport(0.5) on shoulder_elv: half the gravity moment of arm, hand and glass (and of the girdle moved by the shoulder rhythm) about shoulder elevation, at every posture.

**Read this first.** The patient model is a quasi-static posture solver (MyoSuite MyoArm, effort +
force-reserve cost) calibrated on 18 healthy subjects and compared with 7 stroke patients (MHH
drinking task, right arms; FMA-UE subscore 16–20 of 20, i.e. mild hand impairment, not the 66-point
scale). Model card: [docs/MODEL_CARD.md](../../../docs/MODEL_CARD.md).

Validated scope and known limitations (status of the core model, notes/status.md):
- Static postures at two phases only (Pick: hand at the glass, following the measured wrist target, so
  Pick tests little; Drink: task-defined sip). No dynamics, no timing, no movement between phases.
- Drink, stroke model vs patients: the shoulder stays ~12° too high and the trunk leans sideways
  (about −12°; patients ≈ 0°), an escape from the linear synergy (known artefact). Healthy model: hand
  ~24 mm low at the sip. Muscle pattern vs EMG: rank ρ 0.43; forearm activity overshoots.
- The synergy's form is unresolved (linear = core, saturating = sensitivity mode); an assistance
  benefit that differs between the two modes depends on that unresolved choice.
- The sip has multiple optima (flagged below); a change of branch is not a smooth effect of the device.
- The assistance is an ideal joint torque source: no device mass, misalignment, interaction forces,
  saturation or dynamics.

Run: groups stroke; phases drink; trials first; synergy modes linear; code version `29e6415165bb45cb2fd13602c839a2217b74d699`;
7 assisted solves, 0 failed (baseline or assisted). Changes = assisted − no assistance,
mean ± SD over subject means (failed solves excluded); measured = the MHH subjects' IK at the same
phase (subject means), "–" where not measured.

## stroke · drink · synergy linear

n subjects 7 (of 7); solves ok 7/7; multiple optima: baseline 0, assisted 0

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

## Warnings

None.
