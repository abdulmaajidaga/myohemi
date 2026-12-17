# Dynamic test-bench scorecard (design B): elbow_extension_assist

ConstantTorque: -2 N m on elbow_flexion (assisting extension) at every posture.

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

n subjects 7 (of 7); episodes ok 7/7; success: zero torque 6, with device 6

| measure | zero torque | with device | change |
|---|---|---|---|
| success (fraction) | 0.86 ± 0.38 | 0.86 ± 0.38 | – |
| lips–rim distance at the end (mm) | 8.81 ± 21.93 | 5.36 ± 13.34 | -3.46 ± 8.59 |
| tracking RMS, movement (deg) | 4.04 ± 6.31 | 4.09 ± 6.19 | 0.05 ± 0.19 |
| max drift in the hold (deg) | 10.09 ± 16.98 | 9.75 ± 16.48 | -0.34 ± 0.75 |
| effort ∫Σc u² dt, episode | 12.681 ± 9.015 | 13.895 ± 8.912 | 1.214 ± 0.844 |
| effort, movement | 8.792 ± 7.772 | 9.756 ± 7.714 | 0.963 ± 0.839 |
| effort rate Σc u², hold mean | 3.888 ± 1.569 | 4.140 ± 1.623 | 0.251 ± 0.160 |
| A's cost rate (effort + reserve + passive charge), hold mean | 338.234 ± 791.613 | 305.919 ± 726.956 | -32.315 ± 66.427 |
| reserve slack ∫‖s‖² dt | 1168.944 ± 2428.691 | 869.308 ± 1891.243 | -299.636 ± 553.736 |
| max received drive | 0.966 ± 0.197 | 1.025 ± 0.181 | 0.060 ± 0.042 |
| synergy trigger e, max | 0.525 ± 0.252 | 0.497 ± 0.192 | -0.028 ± 0.062 |
| trunk excursion (deg) | 17.7 ± 4.5 | 17.7 ± 4.5 | 0.0 ± 0.0 |
| exoskeleton peak torque (N m) | 0.00 ± 0.00 | 2.00 ± 0.00 | 2.00 ± 0.00 |
| exoskeleton RMS torque (N m) | 0.00 ± 0.00 | 0.89 ± 0.00 | 0.89 ± 0.00 |
| device work, positive (J) | 0.000 ± 0.000 | 0.076 ± 0.095 | 0.076 ± 0.095 |
| device work, negative (J) | 0.000 ± 0.000 | -3.458 ± 1.177 | -3.458 ± 1.177 |

## stroke · plan replan

n subjects 7 (of 7); episodes ok 7/7; success: zero torque 6, with device 6

A's sip posture under the law vs without (largest |change| over the arm coordinates): median 2.6°, max 4.3°; A's sip cost change 0.448 ± 0.424.

| measure | zero torque | with device | change |
|---|---|---|---|
| success (fraction) | 0.86 ± 0.38 | 0.86 ± 0.38 | – |
| lips–rim distance at the end (mm) | 8.81 ± 21.93 | 3.34 ± 7.93 | -5.47 ± 24.25 |
| tracking RMS, movement (deg) | 4.04 ± 6.31 | 2.38 ± 5.29 | -1.66 ± 4.53 |
| max drift in the hold (deg) | 10.09 ± 16.98 | 6.90 ± 16.44 | -3.18 ± 18.27 |
| effort ∫Σc u² dt, episode | 12.681 ± 9.015 | 10.715 ± 8.564 | -1.966 ± 8.357 |
| effort, movement | 8.792 ± 7.772 | 6.497 ± 6.428 | -2.296 ± 6.031 |
| effort rate Σc u², hold mean | 3.888 ± 1.569 | 4.218 ± 2.147 | 0.330 ± 2.735 |
| A's cost rate (effort + reserve + passive charge), hold mean | 338.234 ± 791.613 | 313.755 ± 806.917 | -24.478 ± 1173.989 |
| reserve slack ∫‖s‖² dt | 1168.944 ± 2428.691 | 622.904 ± 1648.050 | -546.040 ± 940.806 |
| max received drive | 0.966 ± 0.197 | 0.878 ± 0.104 | -0.088 ± 0.177 |
| synergy trigger e, max | 0.525 ± 0.252 | 0.471 ± 0.194 | -0.054 ± 0.147 |
| trunk excursion (deg) | 17.7 ± 4.5 | 13.2 ± 7.1 | -4.5 ± 5.9 |
| exoskeleton peak torque (N m) | 0.00 ± 0.00 | 2.00 ± 0.00 | 2.00 ± 0.00 |
| exoskeleton RMS torque (N m) | 0.00 ± 0.00 | 0.89 ± 0.00 | 0.89 ± 0.00 |
| device work, positive (J) | 0.000 ± 0.000 | 0.085 ± 0.139 | 0.085 ± 0.139 |
| device work, negative (J) | 0.000 ± 0.000 | -3.405 ± 0.834 | -3.405 ± 0.834 |

## healthy · plan fixed

n subjects 18 (of 18); episodes ok 18/18; success: zero torque 18, with device 18

| measure | zero torque | with device | change |
|---|---|---|---|
| success (fraction) | 1.00 ± 0.00 | 1.00 ± 0.00 | – |
| lips–rim distance at the end (mm) | 0.11 ± 0.23 | 0.16 ± 0.26 | 0.04 ± 0.12 |
| tracking RMS, movement (deg) | 0.22 ± 0.10 | 0.24 ± 0.10 | 0.02 ± 0.03 |
| max drift in the hold (deg) | 0.70 ± 0.17 | 0.72 ± 0.33 | 0.02 ± 0.25 |
| effort ∫Σc u² dt, episode | 1.754 ± 0.288 | 2.230 ± 0.305 | 0.476 ± 0.091 |
| effort, movement | 1.001 ± 0.230 | 1.244 ± 0.219 | 0.243 ± 0.082 |
| effort rate Σc u², hold mean | 0.753 ± 0.108 | 0.986 ± 0.139 | 0.233 ± 0.034 |
| A's cost rate (effort + reserve + passive charge), hold mean | 2.254 ± 0.240 | 2.780 ± 0.299 | 0.526 ± 0.065 |
| reserve slack ∫‖s‖² dt | 0.001 ± 0.003 | 0.001 ± 0.003 | 0.000 ± 0.000 |
| max received drive | 0.427 ± 0.147 | 0.484 ± 0.141 | 0.056 ± 0.035 |
| synergy trigger e, max | – | – | – |
| trunk excursion (deg) | 12.5 ± 6.0 | 12.5 ± 6.0 | -0.0 ± 0.0 |
| exoskeleton peak torque (N m) | 0.00 ± 0.00 | 2.00 ± 0.00 | 2.00 ± 0.00 |
| exoskeleton RMS torque (N m) | 0.00 ± 0.00 | 0.89 ± 0.00 | 0.89 ± 0.00 |
| device work, positive (J) | 0.000 ± 0.000 | 0.017 ± 0.011 | 0.017 ± 0.011 |
| device work, negative (J) | 0.000 ± 0.000 | -3.451 ± 0.528 | -3.451 ± 0.528 |

## Warnings

- RESERVE SLACK (force the muscles could not produce), with device: stroke S12_12_1 plan fixed: max 0.218 N m
- RESERVE SLACK (force the muscles could not produce), with device: stroke S16_12_1 plan fixed: max 0.718 N m
- HOLD DRIFT ≥ 2° (check B2's criterion), zero torque: stroke S1_12_2 plan fixed: 25.56° (flexion)
- RESERVE SLACK (force the muscles could not produce), zero torque: stroke S1_12_2 plan fixed: max 146 N m
- HOLD DRIFT ≥ 2° (check B2's criterion), with device: stroke S1_12_2 plan fixed: 23.61° (flexion)
- RESERVE SLACK (force the muscles could not produce), with device: stroke S1_12_2 plan fixed: max 133 N m
- HOLD DRIFT ≥ 2° (check B2's criterion), zero torque: stroke S1_12_2 plan replan: 25.56° (flexion)
- RESERVE SLACK (force the muscles could not produce), zero torque: stroke S1_12_2 plan replan: max 146 N m
- SIP NOT REACHED, with device: stroke S1_12_2 plan replan: lips–rim 21.3 mm, tilt error -1.8°
- HOLD DRIFT ≥ 2° (check B2's criterion), with device: stroke S1_12_2 plan replan: 44.18° (flexion)
- RESERVE SLACK (force the muscles could not produce), with device: stroke S1_12_2 plan replan: max 123 N m
- SIP NOT REACHED, zero torque: stroke S3_12_1 plan fixed: lips–rim 58.5 mm, tilt error 10.0°
- HOLD DRIFT ≥ 2° (check B2's criterion), zero torque: stroke S3_12_1 plan fixed: 42.26° (flexion)
- RESERVE SLACK (force the muscles could not produce), zero torque: stroke S3_12_1 plan fixed: max 60.4 N m
- SIP NOT REACHED, with device: stroke S3_12_1 plan fixed: lips–rim 35.6 mm, tilt error 6.7°
- HOLD DRIFT ≥ 2° (check B2's criterion), with device: stroke S3_12_1 plan fixed: 41.65° (flexion)
- RESERVE SLACK (force the muscles could not produce), with device: stroke S3_12_1 plan fixed: max 131 N m
- SIP NOT REACHED, zero torque: stroke S3_12_1 plan replan: lips–rim 58.5 mm, tilt error 10.0°
- HOLD DRIFT ≥ 2° (check B2's criterion), zero torque: stroke S3_12_1 plan replan: 42.26° (flexion)
- RESERVE SLACK (force the muscles could not produce), zero torque: stroke S3_12_1 plan replan: max 60.4 N m
- RESERVE SLACK (force the muscles could not produce), zero torque: healthy 23_12_3 plan fixed: max 1.04 N m
- RESERVE SLACK (force the muscles could not produce), with device: healthy 23_12_3 plan fixed: max 1.05 N m
