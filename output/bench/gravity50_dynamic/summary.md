# Dynamic test-bench scorecard (design B): gravity50

GravitySupport(0.5) on shoulder_elv: half the gravity moment of arm, hand and glass (and of the girdle moved by the shoulder rhythm) about shoulder elevation, at every posture.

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
| lips–rim distance at the end (mm) | 8.81 ± 21.93 | 0.21 ± 0.18 | -8.61 ± 21.77 |
| tracking RMS, movement (deg) | 4.04 ± 6.31 | 3.09 ± 4.78 | -0.95 ± 2.53 |
| max drift in the hold (deg) | 10.09 ± 16.98 | 1.24 ± 1.68 | -8.85 ± 15.98 |
| effort ∫Σc u² dt, episode | 12.681 ± 9.015 | 9.006 ± 7.410 | -3.675 ± 3.638 |
| effort, movement | 8.792 ± 7.772 | 6.785 ± 7.596 | -2.008 ± 2.093 |
| effort rate Σc u², hold mean | 3.888 ± 1.569 | 2.221 ± 0.295 | -1.667 ± 1.780 |
| A's cost rate (effort + reserve + passive charge), hold mean | 338.234 ± 791.613 | 6.671 ± 0.891 | -331.563 ± 792.412 |
| reserve slack ∫‖s‖² dt | 1168.944 ± 2428.691 | 690.957 ± 1785.104 | -477.989 ± 817.490 |
| max received drive | 0.966 ± 0.197 | 0.965 ± 0.150 | -0.001 ± 0.083 |
| synergy trigger e, max | 0.525 ± 0.252 | 0.397 ± 0.156 | -0.128 ± 0.107 |
| trunk excursion (deg) | 17.7 ± 4.5 | 17.7 ± 4.5 | -0.0 ± 0.0 |
| exoskeleton peak torque (N m) | 0.00 ± 0.00 | 5.15 ± 0.75 | 5.15 ± 0.75 |
| exoskeleton RMS torque (N m) | 0.00 ± 0.00 | 1.79 ± 0.13 | 1.79 ± 0.13 |
| device work, positive (J) | 0.000 ± 0.000 | 1.866 ± 0.893 | 1.866 ± 0.893 |
| device work, negative (J) | 0.000 ± 0.000 | -0.013 ± 0.005 | -0.013 ± 0.005 |

## stroke · plan replan

n subjects 7 (of 7); episodes ok 7/7; success: zero torque 6, with device 7

A's sip posture under the law vs without (largest |change| over the arm coordinates): median 11.4°, max 13.2°; A's sip cost change -3.203 ± 0.355.

| measure | zero torque | with device | change |
|---|---|---|---|
| success (fraction) | 0.86 ± 0.38 | 1.00 ± 0.00 | – |
| lips–rim distance at the end (mm) | 8.81 ± 21.93 | 0.37 ± 0.66 | -8.45 ± 22.01 |
| tracking RMS, movement (deg) | 4.04 ± 6.31 | 2.99 ± 5.90 | -1.05 ± 3.97 |
| max drift in the hold (deg) | 10.09 ± 16.98 | 5.10 ± 12.10 | -4.99 ± 16.22 |
| effort ∫Σc u² dt, episode | 12.681 ± 9.015 | 7.868 ± 7.687 | -4.813 ± 5.717 |
| effort, movement | 8.792 ± 7.772 | 5.707 ± 7.207 | -3.086 ± 3.882 |
| effort rate Σc u², hold mean | 3.888 ± 1.569 | 2.161 ± 0.619 | -1.727 ± 1.855 |
| A's cost rate (effort + reserve + passive charge), hold mean | 338.234 ± 791.613 | 46.104 ± 108.653 | -292.129 ± 807.861 |
| reserve slack ∫‖s‖² dt | 1168.944 ± 2428.691 | 2521.916 ± 6671.784 | 1352.973 ± 4372.572 |
| max received drive | 0.966 ± 0.197 | 1.001 ± 0.382 | 0.035 ± 0.257 |
| synergy trigger e, max | 0.525 ± 0.252 | 0.403 ± 0.267 | -0.122 ± 0.155 |
| trunk excursion (deg) | 17.7 ± 4.5 | 10.6 ± 3.1 | -7.1 ± 5.3 |
| exoskeleton peak torque (N m) | 0.00 ± 0.00 | 4.96 ± 0.53 | 4.96 ± 0.53 |
| exoskeleton RMS torque (N m) | 0.00 ± 0.00 | 1.80 ± 0.09 | 1.80 ± 0.09 |
| device work, positive (J) | 0.000 ± 0.000 | 3.076 ± 0.692 | 3.076 ± 0.692 |
| device work, negative (J) | 0.000 ± 0.000 | -0.012 ± 0.011 | -0.012 ± 0.011 |

## healthy · plan fixed

n subjects 18 (of 18); episodes ok 18/18; success: zero torque 18, with device 18

| measure | zero torque | with device | change |
|---|---|---|---|
| success (fraction) | 1.00 ± 0.00 | 1.00 ± 0.00 | – |
| lips–rim distance at the end (mm) | 0.11 ± 0.23 | 0.37 ± 0.44 | 0.25 ± 0.43 |
| tracking RMS, movement (deg) | 0.22 ± 0.10 | 0.37 ± 0.19 | 0.15 ± 0.18 |
| max drift in the hold (deg) | 0.70 ± 0.17 | 1.01 ± 0.44 | 0.30 ± 0.54 |
| effort ∫Σc u² dt, episode | 1.754 ± 0.288 | 1.347 ± 0.290 | -0.407 ± 0.049 |
| effort, movement | 1.001 ± 0.230 | 0.753 ± 0.238 | -0.249 ± 0.045 |
| effort rate Σc u², hold mean | 0.753 ± 0.108 | 0.594 ± 0.108 | -0.159 ± 0.011 |
| A's cost rate (effort + reserve + passive charge), hold mean | 2.254 ± 0.240 | 1.935 ± 0.247 | -0.319 ± 0.030 |
| reserve slack ∫‖s‖² dt | 0.001 ± 0.003 | 0.001 ± 0.003 | 0.000 ± 0.000 |
| max received drive | 0.427 ± 0.147 | 0.426 ± 0.153 | -0.001 ± 0.039 |
| synergy trigger e, max | – | – | – |
| trunk excursion (deg) | 12.5 ± 6.0 | 12.5 ± 6.0 | 0.0 ± 0.0 |
| exoskeleton peak torque (N m) | 0.00 ± 0.00 | 5.44 ± 0.33 | 5.44 ± 0.33 |
| exoskeleton RMS torque (N m) | 0.00 ± 0.00 | 1.90 ± 0.08 | 1.90 ± 0.08 |
| device work, positive (J) | 0.000 ± 0.000 | 2.421 ± 0.742 | 2.421 ± 0.742 |
| device work, negative (J) | 0.000 ± 0.000 | -0.018 ± 0.009 | -0.018 ± 0.009 |

## Warnings

- HOLD DRIFT ≥ 2° (check B2's criterion), zero torque: stroke S1_12_2 plan fixed: 25.56° (flexion)
- RESERVE SLACK (force the muscles could not produce), zero torque: stroke S1_12_2 plan fixed: max 146 N m
- HOLD DRIFT ≥ 2° (check B2's criterion), with device: stroke S1_12_2 plan fixed: 4.91° (deviation)
- RESERVE SLACK (force the muscles could not produce), with device: stroke S1_12_2 plan fixed: max 212 N m
- HOLD DRIFT ≥ 2° (check B2's criterion), zero torque: stroke S1_12_2 plan replan: 25.56° (flexion)
- RESERVE SLACK (force the muscles could not produce), zero torque: stroke S1_12_2 plan replan: max 146 N m
- HOLD DRIFT ≥ 2° (check B2's criterion), with device: stroke S1_12_2 plan replan: 32.54° (flexion)
- RESERVE SLACK (force the muscles could not produce), with device: stroke S1_12_2 plan replan: max 212 N m
- SIP NOT REACHED, zero torque: stroke S3_12_1 plan fixed: lips–rim 58.5 mm, tilt error 10.0°
- HOLD DRIFT ≥ 2° (check B2's criterion), zero torque: stroke S3_12_1 plan fixed: 42.26° (flexion)
- RESERVE SLACK (force the muscles could not produce), zero torque: stroke S3_12_1 plan fixed: max 60.4 N m
- RESERVE SLACK (force the muscles could not produce), with device: stroke S3_12_1 plan fixed: max 18.7 N m
- SIP NOT REACHED, zero torque: stroke S3_12_1 plan replan: lips–rim 58.5 mm, tilt error 10.0°
- HOLD DRIFT ≥ 2° (check B2's criterion), zero torque: stroke S3_12_1 plan replan: 42.26° (flexion)
- RESERVE SLACK (force the muscles could not produce), zero torque: stroke S3_12_1 plan replan: max 60.4 N m
- RESERVE SLACK (force the muscles could not produce), with device: stroke S3_12_1 plan replan: max 2.17 N m
- RESERVE SLACK (force the muscles could not produce), with device: healthy 13_12_1 plan fixed: max 0.0043 N m
- RESERVE SLACK (force the muscles could not produce), zero torque: healthy 23_12_3 plan fixed: max 1.04 N m
- RESERVE SLACK (force the muscles could not produce), with device: healthy 23_12_3 plan fixed: max 1.05 N m
