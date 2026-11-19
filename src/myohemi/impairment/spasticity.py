"""
Spasticity, the fourth Phase-1 impairment: a stretch reflex whose threshold has
fallen into the joint's working range (the tonic stretch reflex threshold, TSRT,
of Feldman's lambda model; Levin & Feldman 1994, Calota, Feldman & Levin 2008).

A target muscle is driven reflexively once it is stretched beyond a threshold
length that falls with stretch velocity:

    threshold_i(t) = l*_i - mu * v_i(t - delay)
    reflex_i(t)    = gain * max(0, l_i(t - delay) - threshold_i(t))
    u_i            = min(1, u_i + reflex_i)

* l, v: MuJoCo's normalised fibre length and velocity (optimal fibre lengths,
  optimal lengths per second), derived from the muscle's own length range: what
  MuJoCo's force-length curve uses. With MuJoCo's rigid tendon, fibre and
  musculotendon lengths differ by a constant, so stretch is the same in both.
* l*_i is set from a **joint angle**, as TSRT is measured clinically: each target
  muscle's normalised length when that joint is at the threshold angle, at a
  reference posture (seated, arm at the side). For a muscle crossing only that
  joint the length-space rule equals the clinical one, angle threshold =
  lambda - mu * angular velocity (mu in seconds), because both sides scale with
  the muscle's moment arm.
* delay: 30 ms (Koo & Mak 2006, as in SpasticMyoElbow, Yu et al. 2024).
* Added to the command and capped at 1, as in SpasticMyoElbow's Eq. 1.

The reflex form keeps SpasticMyoElbow's machinery (length + velocity feedback,
delay, cap) but takes its threshold from the TSRT so that it is task-independent
and expressed in a clinically measured quantity (decision 2026-11-19). There are
no default parameter values: threshold, mu and gain must come from verified data.
The MHH data has no spasticity measure, so they cannot be calibrated per patient.

Unlike co-contraction and synergy this stage needs the muscle state, so it is a
MyoSuite *env-aware* stage (``myosuite.envs.wrappers.CtrlStageWrapper``, CPU
only), installed with :func:`wrap`. The reflex maths is :func:`reflex` (plain
arrays) and :class:`SpasticReflex` (with the delay buffer), usable outside gym.
In a MyoSuite env the stage runs once per control step (every 20 ms in the arm
env), so the reflex is updated at the control rate, not continuously.
"""
from __future__ import annotations

from collections import deque

import mujoco
import numpy as np

ELBOW_FLEXORS = ("BIClong", "BICshort", "BRA", "BRD")   # the muscles recorded in TSRT studies
REFERENCE_POSE = {"elv_angle": 0, "shoulder_elv": 20, "pro_sup": 0}   # seated, arm at the side
DELAY_S = 0.030


def _base(n):
    return n[:-2] if n.endswith(("_r", "_l")) else n


def _joint(m, name):
    for j in range(m.njnt):
        if _base(mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_JOINT, j)) == name:
            return j
    raise KeyError(f"no joint {name!r}")


def _actuator(m, name):
    for a in range(m.nu):
        if _base(mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_ACTUATOR, a)) == name:
            return a
    raise KeyError(f"no muscle {name!r}")


def optimal_lengths(m):
    """(L0, LT) per actuator: MuJoCo muscle optimal fibre length and tendon length."""
    lr = m.actuator_lengthrange
    r0, r1 = m.actuator_gainprm[:, 0], m.actuator_gainprm[:, 1]
    L0 = (lr[:, 1] - lr[:, 0]) / (r1 - r0)
    return L0, lr[:, 0] - r0 * L0


def normalised_state(m, d, ids):
    """Normalised fibre length and velocity of actuators `ids`."""
    L0, LT = optimal_lengths(m)
    return (d.actuator_length[ids] - LT[ids]) / L0[ids], d.actuator_velocity[ids] / L0[ids]


def reflex(length, velocity, threshold, mu, gain):
    """Reflex excitation: gain * max(0, length - (threshold - mu * velocity)). Arrays or scalars."""
    return gain * np.maximum(0.0, np.asarray(length) - (np.asarray(threshold) - mu * np.asarray(velocity)))


def threshold_lengths(m, ids, joint, angle_deg, pose=REFERENCE_POSE):
    """Each muscle's normalised length with `joint` at `angle_deg` (MuJoCo convention) at `pose`."""
    d = mujoco.MjData(m)
    d.qpos[:] = m.qpos0
    for k, v in {**pose, joint: angle_deg}.items():
        d.qpos[m.jnt_qposadr[_joint(m, k)]] = np.radians(v)
    mujoco.mj_forward(m, d)
    return normalised_state(m, d, ids)[0]


class SpasticReflex:
    """
    Delayed TSRT stretch reflex on a set of muscles.

    Args:
        m: MjModel.
        threshold_deg: joint angle (MuJoCo convention; elbow_flexion 0 = full
            extension) at which the reflex starts at zero velocity.
        mu: velocity sensitivity (s): the threshold falls by mu * stretch velocity.
        gain: reflex excitation per optimal fibre length of stretch beyond threshold.
        muscles: target muscle names (default: the elbow flexors).
        joint: the joint `threshold_deg` refers to.
        delay: reflex delay (s).
    """

    def __init__(self, m, threshold_deg, mu, gain, muscles=ELBOW_FLEXORS, joint="elbow_flexion",
                 delay=DELAY_S, pose=REFERENCE_POSE):
        if mu < 0 or gain < 0 or delay < 0:
            raise ValueError("mu, gain and delay must be >= 0")
        self.ids = np.array([_actuator(m, n) for n in muscles])
        self.muscles, self.joint, self.mu, self.gain, self.delay = tuple(muscles), joint, mu, gain, delay
        self.threshold_deg = threshold_deg
        self.threshold = threshold_lengths(m, self.ids, joint, threshold_deg, pose)
        self.reset()

    def reset(self, *_):
        self._hist = deque()

    def step(self, t, length, velocity):
        """Record the state at time t; return the reflex excitation at t (from the state at t - delay)."""
        h = self._hist
        h.append((t, np.asarray(length, float).copy(), np.asarray(velocity, float).copy()))
        while len(h) > 2 and h[1][0] <= t - self.delay:
            h.popleft()                      # keep one sample at or before t - delay
        tq = t - self.delay
        if tq <= h[0][0]:                    # not enough history yet: earliest state
            l, v = h[0][1], h[0][2]
        else:                                # linear interpolation between samples
            (t0, l0, v0), (t1, l1, v1) = h[0], h[1]
            w = (tq - t0) / (t1 - t0)
            l, v = l0 + w * (l1 - l0), v0 + w * (v1 - v0)
        return reflex(l, v, self.threshold, self.mu, self.gain)

    def excitation(self, m, d):
        """Reflex excitation of the target muscles for the current MjData (records it)."""
        return self.step(d.time, *normalised_state(m, d, self.ids))

    # MyoSuite env-aware stage interface: apply(env, ctrl) -> ctrl, reset(env)
    def apply(self, env, ctrl):
        base = env.unwrapped
        r = self.excitation(base.model, base.data)
        ctrl = np.array(ctrl, copy=True)
        ctrl[self.ids] = np.minimum(1.0, ctrl[self.ids] + r)
        return ctrl


def wrap(env, reflex_stage, name="hemiparetic_spasticity", order=None):
    """Install a SpasticReflex in a MyoSuite env (CtrlStageWrapper, CPU only)."""
    from myosuite.envs.wrappers import CtrlStageWrapper
    return CtrlStageWrapper(env, reflex_stage.apply, name=name, order=order, reset=reflex_stage.reset)
