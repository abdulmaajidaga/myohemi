# Gym environments: design B, the dynamic drinking task

Spec: `notes/design_B.md`; decisions: `notes/decision.md` §16. The movement from Pick to the sip is
simulated in MuJoCo with muscle activation dynamics. The plan (where to go) comes from design A, the
quasi-static posture solver; B does not predict a new movement strategy.

| File | What |
|---|---|
| `plan.py` | simulation model (A's sip model, fingers welded, contacts off), A's Pick and sip postures per trial (cached in `output/envs/_plans/`), minimum-jerk plan, healthy movement time T = 1.576 s |
| `patient_controller.py` | reference patient: computed muscle control on A's inner problem (settling 0.1 s, Kp 1600, Kd 80) |
| `drink_env.py` | `DrinkExoEnv` (action: exoskeleton torques), `DrinkMuscleEnv` (action: voluntary command of all 71 actuators), `gravity_support_policy` |
| `reference.py` | reference runs -> `output/envs/reference_episodes.csv`, `sip_hold.csv` |

```python
from myohemi.envs.drink_env import DrinkExoEnv, gravity_support_policy
env = DrinkExoEnv("stroke")                  # first cohort trial (S11_12_1); A's plan solved once (~5 min), then cached
pol = gravity_support_policy(env, 0.5)       # bench.assist.GravitySupport(0.5) as tau(obs)
obs, _ = env.reset()
done = False
while not done:
    obs, r, term, trunc, info = env.step(pol(obs))
    done = term or trunc
print(env.episode_summary())
```

Action of `DrinkExoEnv`: N m on `exo_joints` (default shoulder_elv, elv_angle, shoulder_rot: ±20;
elbow_flexion ±10; pro_sup ±2), MuJoCo sign convention (+ increases the angle). Observation: the 11
independent coordinates (trunk 3, shoulder 3, elbow, pro_sup, neck, wrist 2) and their velocities,
wrist position and velocity, phase s, glass tilt (30 values; + 63 activations with
`observe_muscles=True`). Control period 0.01 s; physics MyoArm's 0.002 s Euler step.

Speed: about 5–8 s of wall time per 2.58 s episode on one core (the inner solve dominates), i.e.
2–3x slower than real time; the release target (10x faster than real time) is not met.

Bench CLI: `python -m myohemi.bench run-dynamic <controller.py>` (`bench/dynamic.py`, docs/BENCH_GUIDE.md
§9). Release checks B3/B4: `python -m myohemi.analysis.dynamic_checks` -> `output/envs/b3_*.csv`, `b4_*.csv`.
Known: with the healthy movement time, stroke model subjects S1 and S3 cannot follow the plan at zero
torque (decision.md §16).

Limits: the plan is A's (posture, no timing prediction); the duration is the healthy mean for both
groups; spasticity is off (no parameters); the device is an ideal torque source. See design_B.md.
