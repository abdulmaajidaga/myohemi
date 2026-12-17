# Design B: dynamic environment (2026-12-17)

Design A (the quasi-static bench) answers: *given an assistance law tau(q), which posture and muscle
drive does the simulated patient choose at Pick and at the sip?* Design B adds time: the movement from
Pick to the sip is simulated in MuJoCo with muscle activation dynamics, so a controller can depend on
velocity and time, and its effect on effort, tracking and interaction torque over the movement can be
measured. B does **not** predict a new movement strategy; that stays A's job (below).

## Two entry points

1. **`DrinkExoEnv` (main): the user's exoskeleton controller, the simulated patient fixed.**
   - Action: exoskeleton joint torques (Nm) on a fixed list of assistable joints (the same names A
     accepts: `shoulder_elv`, `elv_angle`, `shoulder_rot`, `elbow_flexion`, `pro_sup`), bounded by a
     per-joint limit given at construction (default 20 Nm shoulder, 10 Nm elbow, 2 Nm forearm).
   - Observation: joint angles and velocities of the independent coordinates, the hand (wrist) position
     and velocity, the phase variable s ∈ [0, 1] of the movement, the glass tilt. No muscle state (an
     exoskeleton does not see muscles), optional flag to add it for research.
   - The patient: a **reference patient controller** (below) running inside the env.
2. **`DrinkMuscleEnv` (secondary): the user drives the muscles directly** (RL, neural controllers). The
   impairment stages sit between their command and the muscles, exactly as the received drive in A:
   weakness (strength scaling of the model, as A), synergy and co-contraction (coupling, clipped at 1:
   MyoSuite's `LinearCoupling` semantic), optional spasticity (`SpasticReflex`). Reward: task terms only
   (documented); the user can replace it.

## The reference patient controller (DrinkExoEnv)

**Plan (where to go):** from A. The start (Pick) and end (sip) postures are A's solutions for this subject
with this deficit set, **re-solved with the user's assistance evaluated statically** (tau(q, qdot=0, t))
if the controller provides one, so the patient adapts its posture to the device as in A. Between them a
minimum-jerk path in joint space; duration T = the healthy subjects' measured Pick→Drink time
(mean over the healthy cohort, from `data/phase_indices` and the IK frame rate; healthy data only, so no
patient data is fitted). A stroke patient's slower movement is not imposed; it is not predicted either
(stated as a limitation).

**Execution (how to get there): computed muscle control** (Thelen, Anderson & Delp 2003, J Biomech 36:321;
Thelen & Anderson 2006). At each control step (100 Hz):
1. desired acceleration of the independent coordinates qdd* = qdd_plan + Kp (q_plan − q) + Kd (qd_plan − qd),
   critically damped, Kp chosen from a settling time of 0.1 s (a standard CMC setting; fixed for healthy
   and stroke, not fitted);
2. required generalised force from the model's inverse dynamics at (q, qd, qdd*) minus the exoskeleton's
   torque (the patient feels the device: it is an external force in the equation, as in A);
3. the muscle command from the **same inner problem as A** (effort + reserve slack, coupling chain Mc
   with synergy and co-contraction, received drive ≤ 1, weakness in the model): A's `Posture._inner`
   on the dynamic equation instead of the static one;
4. that command is the excitation; MuJoCo's activation dynamics turn it into activation (so the patient is
   delayed and filtered like a real muscle; CMC compensates only through feedback).

Consistency with A by construction: with qd = qdd = 0 and the same posture, step 3 is A's problem, so the
held sip posture in B must reproduce A's activations. This is the first test (B2).

**Why CMC and not a learned or reflex controller:** it reuses A's validated cost and deficits unchanged, so
B adds no new fitted parameter beyond the two tracking gains (from the literature setting) and the movement
duration (healthy data). A learned patient policy would be a new, unvalidated model.

## Score (per episode, vs the same episode with zero exoskeleton torque)

- Task: success (sip reached: lips within 10 mm of the rim at the end, glass tilt within 10° of the sip
  tilt), final hand error, tracking RMS over the movement.
- Effort: ∫ Σ c_i u_i² dt (A's effort weights), and the reserve slack (unproduced force) ∫ ‖s‖² dt — a
  large slack means the patient cannot follow the plan.
- Received drive: max over time and muscles (≤ 1 by the cap), synergy trigger e(t).
- Trunk excursion, peak and RMS exoskeleton torque and power, and torque–velocity work (positive work =
  device drives the arm, negative = resists).
- Same "change vs no device" logic and warnings as A; time series saved.

## What B can and cannot claim

- It can show how a time/velocity-dependent device changes the muscle effort and the feasibility of a
  **planned** movement in a model with A's deficits.
- It cannot predict how a patient changes timing or path in response to a device (plan from A + fixed
  duration), nor learning, fatigue, spasticity (off by default), or device–human interface dynamics.
- Movement duration and path are healthy-derived for both groups; stroke timing differences in the data
  are **judged** against (B4), not imposed.

## Checks before release (B2–B4)

1. Static consistency: hold A's sip posture 2 s; activations match A's (relative error < 1%), drift < 2°.
2. No NaN, deterministic with seed, faster than 10× real time per episode on one core (target).
3. A↔B: the three reference controllers change effort in the same direction in B (hold phase) as in A.
4. Judged against data (no refitting): healthy hand path and joint trajectories vs the MHH healthy IK
   (time-normalised), stroke model vs patients; EMG onset order (time-normalised) vs MHH EMG.

**Status (2026-12-17, decision.md §16):** B2 passes; B3 passes in every feasible subject (same sign;
replanned hold = A's assisted cost within 1–2%); B4 done (mostly A's endpoint errors; min-jerk fits
shoulder and trunk, not the elbow); EMG timing not testable (unsynchronised EMG). Found: with the
healthy movement time 2 of 7 stroke model subjects (S1, S3) cannot follow the plan at zero torque.
CLI: `python -m myohemi.bench run-dynamic` (docs/BENCH_GUIDE.md §9).
