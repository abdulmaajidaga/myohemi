# Dynamic test-bench scorecard (design B): gravity100

GravitySupport(1.0) on shoulder_elv: the whole gravity moment of arm, hand and glass (and of the girdle moved by the shoulder rhythm) about shoulder elevation, at every posture.

**Read this first.** Design B simulates the movement from Pick to the sip (MuJoCo, muscle activation
dynamics) with a fixed reference patient: computed muscle control on design A's inner problem (A's
effort cost, deficits and drive cap; tracking settling time 0.1 s, not fitted). The patient model is
A's quasi-static posture solver (MyoSuite MyoArm) calibrated on 18 healthy subjects and compared with 7
stroke patients (MHH drinking task, right arms; FMA-UE subscore 16–20 of 20, i.e. mild hand impairment,
not the 66-point scale). Model card: [docs/MODEL_CARD.md](../../../docs/MODEL_CARD.md); spec: notes/design_B.md.

What B can and cannot claim (notes/design_B.md):
- It can show how a time/velocity-dependent device changes the muscle effort and the feasibility of a
  **planned** movement in a model with A's deficits.
- It cannot predict how a patient changes timing or path in response to a device: the path is
  minimum jerk between A's Pick and sip postures and the duration is the **healthy** mean Pick→Drink
  time (1.576 s) for both groups; the patients' measured mean is 1.92 ± 1.07 s (median 1.55, range 0.97–4.02; 7 subjects) vs healthy 1.58 ± 0.45 s (median 1.62), Mann–Whitney p = 0.98 (not imposed, not predicted).
  No learning, fatigue, spasticity (off) or device–human interface dynamics; the device is an ideal
  torque source (clipped at the env's per-joint limits).
- Judged against the MHH data (check B4, output/envs/b4_*.csv): healthy model vs healthy IK (median over 18 subjects): shoulder elevation RMS 8.4° (r 0.98; min-jerk shape alone, measured endpoints, 2.6°), elbow 33.5° (r 0.87): A's Pick elbow 27° straighter than measured (known, decision.md §11c) and the measured elbow flexes early (min-jerk shape alone 19°); wrist up 35 mm. Stroke model vs patients (7): shoulder 17.0° (r 0.85; sip end +19°), elbow 36.2° (r 0.96; Pick -47°), trunk lateral at the sip -18° (A's lean artefact).
- Measured feasibility limit (decision.md §16, check B3): in the healthy movement time, 2 of the 7
  stroke model subjects (S1, S3; zero torque) cannot produce the forearm and wrist torques in mid-
  movement (reserve slack up to ~150 N m, pronation/supination and wrist errors up to 55°/42°); S3
  does not reach the sip. Their effort numbers are not comparable with the others' (see Warnings).
- All of design A's limitations carry over (postures from A: stroke shoulder ~13° too high at the sip,
  trunk −18° sideways; muscle-activity changes direction-only).
- Measured artefact (decision.md §16): with gravity support the healthy hold oscillates (shoulder
  commands at ~8 Hz, SD 0.06; the asymmetric activation dynamics rectify it into a +0.036 activation
  bias; hold drift up to 1.84°, below the 2° criterion). Effort changes in the healthy hold under
  gravity support therefore carry this bias.
- Plan modes: **fixed** = A's no-device postures (the device's effect at the same movement: muscle
  only); **replan** = A's postures re-solved under the law, evaluated statically (the patient adapts
  its posture as in A; timing unchanged).

Run: groups stroke, healthy; plan modes fixed, replan (stroke); first cohort trial per subject; 32 device episodes,
0 failed; code version `src-4bf478c8df0da41b`. Changes = with device − zero torque (same plan, same subject),
mean ± SD over subjects (failed episodes excluded). Effort = A's weights, Σ c_i u_i² (voluntary command).

## stroke · plan fixed

n subjects 7 (of 7); episodes ok 7/7; success: zero torque 6, with device 7

| measure | zero torque | with device | change |
|---|---|---|---|
| success (fraction) | 0.86 ± 0.38 | 1.00 ± 0.00 | – |
| lips–rim distance at the end (mm) | 8.81 ± 21.93 | 0.26 ± 0.37 | -8.55 ± 21.97 |
| tracking RMS, movement (deg) | 4.04 ± 6.31 | 2.43 ± 4.20 | -1.61 ± 3.61 |
| max drift in the hold (deg) | 10.09 ± 16.98 | 1.16 ± 1.76 | -8.92 ± 16.07 |
| effort ∫Σc u² dt, episode | 12.681 ± 9.015 | 7.626 ± 6.030 | -5.054 ± 4.803 |
| effort, movement | 8.792 ± 7.772 | 5.749 ± 6.171 | -3.043 ± 3.072 |
| effort rate Σc u², hold mean | 3.888 ± 1.569 | 1.877 ± 0.280 | -2.011 ± 1.754 |
| A's cost rate (effort + reserve + passive charge), hold mean | 338.234 ± 791.613 | 5.737 ± 0.777 | -332.496 ± 792.325 |
| reserve slack ∫‖s‖² dt | 1168.944 ± 2428.691 | 476.007 ± 1258.480 | -692.937 ± 1256.566 |
| max received drive | 0.966 ± 0.197 | 0.936 ± 0.112 | -0.030 ± 0.098 |
| synergy trigger e, max | 0.525 ± 0.252 | 0.339 ± 0.130 | -0.187 ± 0.134 |
| trunk excursion (deg) | 17.7 ± 4.5 | 17.7 ± 4.5 | -0.0 ± 0.0 |
| exoskeleton peak torque (N m) | 0.00 ± 0.00 | 10.36 ± 1.39 | 10.36 ± 1.39 |
| exoskeleton RMS torque (N m) | 0.00 ± 0.00 | 3.57 ± 0.25 | 3.57 ± 0.25 |
| device work, positive (J) | 0.000 ± 0.000 | 3.782 ± 1.827 | 3.782 ± 1.827 |
| device work, negative (J) | 0.000 ± 0.000 | -0.053 ± 0.021 | -0.053 ± 0.021 |

## stroke · plan replan

n subjects 7 (of 7); episodes ok 7/7; success: zero torque 6, with device 7

A's sip posture under the law vs without (largest |change| over the arm coordinates): median 22.3°, max 23.7°; A's sip cost change -5.345 ± 0.673.

| measure | zero torque | with device | change |
|---|---|---|---|
| success (fraction) | 0.86 ± 0.38 | 1.00 ± 0.00 | – |
| lips–rim distance at the end (mm) | 8.81 ± 21.93 | 0.21 ± 0.13 | -8.60 ± 21.94 |
| tracking RMS, movement (deg) | 4.04 ± 6.31 | 1.27 ± 1.30 | -2.77 ± 5.62 |
| max drift in the hold (deg) | 10.09 ± 16.98 | 0.76 ± 0.36 | -9.33 ± 16.73 |
| effort ∫Σc u² dt, episode | 12.681 ± 9.015 | 4.430 ± 3.650 | -8.251 ± 7.003 |
| effort, movement | 8.792 ± 7.772 | 3.425 ± 3.764 | -5.367 ± 6.132 |
| effort rate Σc u², hold mean | 3.888 ± 1.569 | 1.005 ± 0.186 | -2.884 ± 1.688 |
| A's cost rate (effort + reserve + passive charge), hold mean | 338.234 ± 791.613 | 2.779 ± 0.400 | -335.455 ± 791.844 |
| reserve slack ∫‖s‖² dt | 1168.944 ± 2428.691 | 30.227 ± 79.972 | -1138.717 ± 2422.352 |
| max received drive | 0.966 ± 0.197 | 0.944 ± 0.138 | -0.022 ± 0.255 |
| synergy trigger e, max | 0.525 ± 0.252 | 0.355 ± 0.118 | -0.171 ± 0.244 |
| trunk excursion (deg) | 17.7 ± 4.5 | 3.3 ± 2.7 | -14.4 ± 4.0 |
| exoskeleton peak torque (N m) | 0.00 ± 0.00 | 10.85 ± 0.77 | 10.85 ± 0.77 |
| exoskeleton RMS torque (N m) | 0.00 ± 0.00 | 3.75 ± 0.14 | 3.75 ± 0.14 |
| device work, positive (J) | 0.000 ± 0.000 | 7.844 ± 1.391 | 7.844 ± 1.391 |
| device work, negative (J) | 0.000 ± 0.000 | -0.041 ± 0.011 | -0.041 ± 0.011 |

## healthy · plan fixed

n subjects 18 (of 18); episodes ok 18/18; success: zero torque 18, with device 18

| measure | zero torque | with device | change |
|---|---|---|---|
| success (fraction) | 1.00 ± 0.00 | 1.00 ± 0.00 | – |
| lips–rim distance at the end (mm) | 0.11 ± 0.23 | 0.20 ± 0.12 | 0.09 ± 0.22 |
| tracking RMS, movement (deg) | 0.22 ± 0.10 | 0.47 ± 0.16 | 0.25 ± 0.16 |
| max drift in the hold (deg) | 0.70 ± 0.17 | 0.77 ± 0.40 | 0.07 ± 0.51 |
| effort ∫Σc u² dt, episode | 1.754 ± 0.288 | 1.208 ± 0.291 | -0.546 ± 0.066 |
| effort, movement | 1.001 ± 0.230 | 0.707 ± 0.243 | -0.294 ± 0.057 |
| effort rate Σc u², hold mean | 0.753 ± 0.108 | 0.501 ± 0.105 | -0.252 ± 0.016 |
| A's cost rate (effort + reserve + passive charge), hold mean | 2.254 ± 0.240 | 1.743 ± 0.242 | -0.511 ± 0.036 |
| reserve slack ∫‖s‖² dt | 0.001 ± 0.003 | 0.001 ± 0.003 | 0.000 ± 0.000 |
| max received drive | 0.427 ± 0.147 | 0.503 ± 0.127 | 0.075 ± 0.038 |
| synergy trigger e, max | – | – | – |
| trunk excursion (deg) | 12.5 ± 6.0 | 12.5 ± 6.0 | 0.0 ± 0.0 |
| exoskeleton peak torque (N m) | 0.00 ± 0.00 | 10.88 ± 0.66 | 10.88 ± 0.66 |
| exoskeleton RMS torque (N m) | 0.00 ± 0.00 | 3.80 ± 0.17 | 3.80 ± 0.17 |
| device work, positive (J) | 0.000 ± 0.000 | 4.852 ± 1.483 | 4.852 ± 1.483 |
| device work, negative (J) | 0.000 ± 0.000 | -0.049 ± 0.016 | -0.049 ± 0.016 |

## Warnings

- RESERVE SLACK (force the muscles could not produce), with device: stroke S11_12_1 plan replan: max 0.211 N m
- HOLD DRIFT ≥ 2° (check B2's criterion), zero torque: stroke S1_12_2 plan fixed: 25.56° (flexion)
- RESERVE SLACK (force the muscles could not produce), zero torque: stroke S1_12_2 plan fixed: max 146 N m
- HOLD DRIFT ≥ 2° (check B2's criterion), with device: stroke S1_12_2 plan fixed: 5.09° (deviation)
- RESERVE SLACK (force the muscles could not produce), with device: stroke S1_12_2 plan fixed: max 124 N m
- HOLD DRIFT ≥ 2° (check B2's criterion), zero torque: stroke S1_12_2 plan replan: 25.56° (flexion)
- RESERVE SLACK (force the muscles could not produce), zero torque: stroke S1_12_2 plan replan: max 146 N m
- SIP NOT REACHED, zero torque: stroke S3_12_1 plan fixed: lips–rim 58.5 mm, tilt error 10.0°
- HOLD DRIFT ≥ 2° (check B2's criterion), zero torque: stroke S3_12_1 plan fixed: 42.26° (flexion)
- RESERVE SLACK (force the muscles could not produce), zero torque: stroke S3_12_1 plan fixed: max 60.4 N m
- RESERVE SLACK (force the muscles could not produce), with device: stroke S3_12_1 plan fixed: max 2.23 N m
- SIP NOT REACHED, zero torque: stroke S3_12_1 plan replan: lips–rim 58.5 mm, tilt error 10.0°
- HOLD DRIFT ≥ 2° (check B2's criterion), zero torque: stroke S3_12_1 plan replan: 42.26° (flexion)
- RESERVE SLACK (force the muscles could not produce), zero torque: stroke S3_12_1 plan replan: max 60.4 N m
- RESERVE SLACK (force the muscles could not produce), with device: stroke S3_12_1 plan replan: max 49.9 N m
- RESERVE SLACK (force the muscles could not produce), zero torque: healthy 23_12_3 plan fixed: max 1.04 N m
- RESERVE SLACK (force the muscles could not produce), with device: healthy 23_12_3 plan fixed: max 1.02 N m
