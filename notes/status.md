# Status (2026-12-01)

One page: where the model stands against the data, what is open, what is parked.
Evidence and every decision: [`decision.md`](decision.md). Update this page when a result changes.

## The question

Do literature-based deficits, driven by the same controller that reproduces healthy
drinking, reproduce how the MHH patients move, and which deficit matters most?

## Core model

| Part | Setting | Anchor |
|---|---|---|
| Controller | static posture, effort + force reserve (w 0.3, trunk factor 3), reserve slack | calibrated on 18 healthy subjects (§11c–d) |
| Task | Pick: the measured wrist target. Drink: task-defined sip, lips on the rim (rim 35 mm above the MCP line), neck free (head flexion predicted), wrist held at neutral | §13, §14 (neck freed 2026-12-01) |
| Weakness | per-muscle strength fitted to Dewald & Beer 2001's patients | Table 2 |
| Flexor synergy | stroke only, gain 0.891 on elbow flexors, supinator, wrist + finger flexors, triggered by the moment that lifts the arm | Dewald & Beer 2001 Fig. 4 (0.85); finger part matches Miller & Dewald 2012 |
| Co-contraction | elbow flexor → extensor 0.250, both groups | MHH healthy EMG gain 0.25 |
| Glass | 0.25 kg point mass on the hand, fingers pinned | |

`drinking.run_full()` → `output/posture/full_model.csv` (176/176 ok, 50 min). Neck at 10°, rim 50 mm (before 2026-12-01): `full_model_neck10.csv`.

## Results: stroke − healthy (subject means)

| Phase | Measure | Measured (p) | Model, no deficit | Model, full |
|---|---|---|---|---|
| Drink | shoulder elevation | **−18.8° (0.009)** | +0.4° | −7.4° |
| Drink | wrist height | **−77 mm (0.002)** | −1 mm | −47 mm (stroke 35 mm, patients 28) |
| Drink | wrist forward | +36 mm (0.029) | +1 mm | −12 mm |
| Drink | trunk lateral | +0.1° (0.88) | −0.1° | **−12.3°** (spurious) |
| Drink | neck flexion | not measured | +1.3° | +16.9° (stroke 37°, healthy 20°) |
| Pick | elbow flexion | +15.8° (0.012) | +9.5° | +6.0° |
| Pick | shoulder elevation | −4.6° (0.13) | −4.6° | −3.4° |
| Pick | trunk forward | +1.3° (0.012) | −0.7° | +0.2° |

Pick follows the measured wrist target, which already carries the patients' strategy, so Pick
tests little. **Drink is the real test.** With the neck free the stroke hand reaches the patients' height,
but by head flexion, elbow flexion and sideways lean, not by the patients' 19° lower shoulder. The
healthy model's hand is 24 mm below the healthy subjects' at every rim height (refitted: 35 mm).

EMG, stroke / healthy per channel (MHH task 12 vs model): deltoid 1.19 vs 0.62, biceps 1.16 vs
6.7, triceps 3.6 vs 7.6, forearm channels 1.4–3.0 vs 6.6–214 (healthy forearm model activity
near 0). Rank correlation ρ 0.43 (p 0.29). The forearm overshoot is the synergy at Dewald /
Miller severity, while the MHH patients have good hands (16–20 of 20, FMA Part C + 3 items).

## What the diagnostics say (2026-12-01)

- **The head is the missing piece at Drink.** With the neck free, the stroke model flexes it to
  35° (healthy model 16–17°) and its wrist drops to 29 mm (patients 23 mm), at lower cost. The
  fixed 10° neck, calibrated on healthy subjects, suppressed this compensation. Head angle is
  not measured in MHH; the literature reports head movement in stroke drinking without angles.
- **The shoulder still stays high** (64° vs the patients' 52°): the model lowers the hand by
  elbow flexion and plane of elevation, the patients by elevation.
- **The sideways trunk lean (−17 to −24° in the stroke model) is how the model brings the lips to
  a low hand.** Held upright as in the patients, the model raises the arm instead.
- **A low arm is expensive for the model because of the task geometry, not the shoulder**: the
  deltoid works harder as the arm rises; the cost of a low arm is in reaching the lips (sideways
  lean, arm swung forward) with a one-hinge neck (no forward head translation) and a fixed sip
  (glass tilt, rim height). MyoArm's abduction strength–angle relation is not the cause.

## Open, in order of importance for the paper

1. Drink: the shoulder stays 12° too high and the trunk leans sideways (−11.5°). Neck freed
   (option a, 2026-12-01); next candidate: forward head translation (option b, a second neck DOF),
   which needs a literature anchor for its stiffness.
   **Cause of the lean (2026-12-01): the synergy.** Synergy only −24°, weakness only −6° (as healthy). Leaning
   left cuts the synergy trigger by 25% (0.40 → 0.30) at the same gravity load: less pectoralis
   antagonism, so less abductor drive, so less involuntary flexion to fight. Forward head (free,
   40 mm): shoulder −8° in both models, lean only −18 → −15°.
2. Healthy Drink: hand 24 mm low (forward and shoulder match); not a rim-height effect (refitted 35 mm, flat).
3. Synergy linear in effort: fails Ellis et al. 2007's submaximal dual task (§14).
4. Stroke elbow co-contraction 0.25 in the model vs 0.70 in the EMG.

## Parked (extensions, switchable, not in the core model)

- **Grip** (`EXTENSIONS["grip"]`): contact grasp + grip → wrist coupling. Friction μ (no data)
  sets the stroke grip (23–81 N) and the Pick elbow (93–50°) through the commands. Output:
  `full_model_grip.csv`.
- **Compliant contacts**: built and removed; they change neither commands nor posture (§14).
- **Spasticity**: implemented, not used by the static model.
- **Left-arm trials**: need mirroring.
