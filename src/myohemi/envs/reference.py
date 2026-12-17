"""
Reference runs of design B (notes/design_B.md, decision.md §16):

    python -m myohemi.envs.reference          # -> output/envs/reference_episodes.csv, sip_hold.csv

For the first cohort trial of each group: (1) A's sip posture held 2 s, the command and the
activations compared with A's solution there (check B2); (2) the full episode (Pick -> sip in the
healthy movement time, 1 s hold) with zero exoskeleton torque and with bench.assist.GravitySupport(0.5)
on shoulder_elv as a policy tau(obs), the plan fixed (A's no-device postures).
"""
from __future__ import annotations

import os
import warnings

import numpy as np
import pandas as pd

from myohemi.envs.drink_env import DrinkExoEnv, gravity_support_policy
from myohemi.utils.config import get_path


def run_episode(env, policy=None):
    """Run one episode of a DrinkExoEnv with policy(obs) -> action (None: zero torque); its summary."""
    obs, _ = env.reset()
    done = False
    while not done:
        a = np.zeros(env.action_space.shape) if policy is None else policy(obs)
        obs, _, term, trunc, _ = env.step(a)
        done = term or trunc
    return env.episode_summary()


def sip_hold(group, trial=None, seconds=2.0):
    """Hold A's sip posture: relative error of B's command and activations vs A's u (plan cache)."""
    env = DrinkExoEnv(group, trial)
    x = env.plan.x1
    hold = DrinkExoEnv(group, env.trial, endpoints=(x, x), scales=env.scales, T=0.0, hold=seconds)
    s = run_episode(hold)
    uA = env.plan_info["drink"]["u"]
    dA = hold.P.drive(uA, x)[:hold.nm]
    u = hold.log["u"][-1]
    return dict(group=group, trial=env.trial, seconds=seconds,
                rel_err_command=float(np.linalg.norm(u - uA) / np.linalg.norm(uA)),
                rel_err_activation=float(np.linalg.norm(hold.d.act[hold.P.muscles] - dA) / np.linalg.norm(dA)),
                drift_max_deg=s["hold_drift_max_deg"], drift_end_deg=s["hold_drift_end_deg"],
                drift_coord=s["hold_drift_coord"], max_drive=s["max_drive"], wall_s=s["wall_s"])


def main():
    warnings.filterwarnings("ignore", message="Attaching a spec")
    out = os.path.join(get_path("output_dir"), "envs")
    os.makedirs(out, exist_ok=True)
    rows, holds = [], []
    for group in ("healthy", "stroke"):
        holds.append(sip_hold(group))
        print(holds[-1], flush=True)
        env = DrinkExoEnv(group)
        for name, pol in (("zero", None), ("gravity50", gravity_support_policy(env, 0.5))):
            s = run_episode(env, pol)
            rows.append(dict(policy=name, timestep_s=env.m.opt.timestep, dt_control_s=env.dt, **s))
            print(name, s, flush=True)
    pd.DataFrame(holds).to_csv(os.path.join(out, "sip_hold.csv"), index=False, float_format="%.6g")
    pd.DataFrame(rows).to_csv(os.path.join(out, "reference_episodes.csv"), index=False, float_format="%.6g")


if __name__ == "__main__":
    main()
