# Data audit

Lab frame: **Z up**, X subject right -> left, Y posterior (Vicon default; see UP in audit.py for the evidence).

## Cohort

| group | folder | trials | subjects |
|---|---|---|---|
| healthy | `.` | 52 | 18 (01, 03, 04, 05, 06, 07, 08, 09, 11, 12, 13, 14, 15, 16, 18, 19, 22, 23) |
| healthy | `corrupted` | 1 | 1 (15) |
| healthy | `tl = left` | 6 | 2 (02, 10) |
| stroke | `.` | 24 | 9 (S1, S11, S12, S13, S14, S16, S3, S4, S5) |
| stroke | `corrupted (dl=right , tl=right)` | 5 | 2 (S12, S19) |
| stroke | `don't focus rn/dl = left, tl = left` | 3 | 1 (S2) |
| stroke | `don't focus rn/dl = left, tl = right` | 3 | 1 (S17) |
| stroke | `don't focus rn/dl = right, tl = left` | 21 | 7 (S18, S20, S21, S6, S7, S8, S9) |
| stroke | `outlier` | 1 | 1 (S1) |

healthy: 18 subjects in the top-level (included) trials, 20 across all folders; only in set-aside folders: 02, 10.

stroke: 9 subjects in the top-level (included) trials, 19 across all folders; only in set-aside folders: S17, S18, S19, S2, S20, S21, S6, S7, S8, S9.

Duration (included): 3.2-12.2 s. Extra markers: 15_12_3 (Cylinder_1 Cylinder_2), 15_12_1 (Cylinder_1 Cylinder_2), 02_12_1 (Cylinder_1 Cylinder_2), 02_12_3 (Cylinder_1 Cylinder_2), 02_12_4 (Cylinder_1 Cylinder_2), S13_12_1 (Cylinder_1 Cylinder_2), S13_12_2 (Cylinder_1 Cylinder_2), S13_12_3 (Cylinder_1 Cylinder_2), S3_12_2 (Cylinder_1 Cylinder_2), S3_12_3 (Cylinder_1 Cylinder_2), S6_12_1 (Cylinder_1 Cylinder_2), S6_12_2 (Cylinder_1 Cylinder_2), S6_12_3 (Cylinder_1 Cylinder_2), S7_12_3 (Cylinder_1 Cylinder_2), S8_12_1 (Cylinder_1 Cylinder_2), S8_12_2 (Cylinder_1 Cylinder_2), S8_12_3 (Cylinder_1 Cylinder_2).

## Missing data (included trials)

Markers with any gap: ELB_M. All other markers are complete in every included trial.

- `ELB_M`: gaps in 65/76 trials; 30.1% of frames on average (max 99.9%); longest gap 6.06 s; missing in the first frame in 60 trials; entirely missing in 0.

## Chest plate (CS_1-4) at rest, included trials

Hand in front of the acromion at rest (checks anterior = -Y): 76/76 trials.
- normal_up: mean 0.37 (range 0.00 to 0.69)
- normal_anterior: mean 0.90 (range 0.71 to 1.00)
- normal_lateral: mean 0.08 (range 0.01 to 0.20)
- below_acromion_mm: mean 44.95 (range 0.80 to 92.30)
- anterior_of_acromion_mm: mean 74.52 (range 39.80 to 118.80)
- left_of_acromion_mm: mean 153.83 (range 131.80 to 183.40)
- out_of_plane_rms_mm: mean 0.51 (range 0.01 to 1.43)

## Noise (residual analysis, 4th-order Butterworth, zero-lag)

RMS(raw - filtered), mm, mean over markers and trials:

| cutoff | 1 Hz | 2 Hz | 4 Hz | 6 Hz | 8 Hz | 10 Hz | 15 Hz | 20 Hz | 30 Hz |
|---|---|---|---|---|---|---|---|---|---|
| RMS mm | 3.016 | 0.625 | 0.057 | 0.012 | 0.007 | 0.004 | 0.003 | 0.002 | 0.002 |

