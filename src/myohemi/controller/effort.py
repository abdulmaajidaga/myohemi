"""
Effort weights for the posture cost (decision.md 11c).

The cost sum_i c_i [a_i^2 + w a_i/(1-a_i)] must not count one strong trunk torque
actuator like one small arm muscle (unweighted, the trunk was far too cheap:
healthy Pick predicted with 30 deg trunk lean, measured 3 deg). Weights:

* ``"pcsa"`` (default): arm muscle i: c_i = F_max,i (peak force, proportional to
  physiological cross-sectional area). Trunk actuator for direction d: the
  effort-equivalent of the MyoTorso muscles that produce that direction: a muscle
  group producing torque tau at minimum sum F_i a_i^2 costs tau^2 / sum F_i r_i^2,
  so one actuator of strength tau_max needs c_d = tau_max * sum F_i r_i / sum F_i r_i^2
  (r_i: moment arm about MyoTorso's master coordinate at L5, through its lumbar
  couplings; tau_max: our actuator's strength). Muscles with small moment arms
  count little, without a cut-off. Uses only peak forces and path geometry.
* ``"volume"``: c_i = F_max,i L0_i and c_d = tau_max * sum F r / sum F r^2/L0, with
  L0 MuJoCo's optimal fibre length (from the length range and operating range).
  **Not reliable here**: MyoTorso's converted operating ranges imply impossible
  fibre lengths (multifidus 1.85 m; 22 of 210 muscles > 0.5 m), and the forearm
  muscles carry MuJoCo's default range (0.75-1.05). Kept for comparison only;
  true volume weights need the original OpenSim fibre lengths.
* ``None``: all ones (unweighted).

Weights are divided by the mean arm-muscle weight (only ratios matter).
"""
from __future__ import annotations

import functools

import mujoco
import numpy as np

from myohemi.models.seated import TRUNK_ACTUATORS

# our trunk actuator -> (MyoTorso master coordinate index, sign of its positive direction)
# MyoTorso conventions (checked): flex_extension + = extension, lat_bending + = right,
# axial_rotation + = left.
_TORSO_DIRS = {"trunk_flexor": (0, -1), "trunk_extensor": (0, +1), "trunk_right_bender": (1, +1),
               "trunk_left_bender": (1, -1), "trunk_left_rotator": (2, +1), "trunk_right_rotator": (2, -1)}
_MASTERS = ("flex_extension", "lat_bending", "axial_rotation")


def _optimal_lengths(m):
    lr, g = m.actuator_lengthrange, m.actuator_gainprm
    return (lr[:, 1] - lr[:, 0]) / (g[:, 1] - g[:, 0])


@functools.lru_cache(maxsize=1)
def torso_ratios():
    """{actuator: (pcsa ratio sum F r / sum F r^2 [1/m], volume ratio sum F r / sum F r^2/L0 [-])} from MyoTorso."""
    import myo_sim
    m = myo_sim.load_spec("myotorso").compile()
    d = mujoco.MjData(m)
    d.qpos[:] = m.qpos0
    mujoco.mj_forward(m, d)
    jid = lambda n: mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_JOINT, n)
    G = np.zeros((m.nv, 3))
    for k, n in enumerate(_MASTERS):
        G[m.jnt_dofadr[jid(n)], k] = 1.0
    for e in range(m.neq):
        if m.eq_type[e] == mujoco.mjtEq.mjEQ_JOINT and m.eq_obj2id[e] >= 0:
            n2 = mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_JOINT, m.eq_obj2id[e])
            if n2 in _MASTERS:
                G[m.jnt_dofadr[m.eq_obj1id[e]], _MASTERS.index(n2)] = m.eq_data[e][1]
    R = np.zeros((m.nu, m.nv))
    mujoco.mju_sparse2dense(R, d.actuator_moment, d.moment_rownnz, d.moment_rowadr, d.moment_colind)
    act = -R @ G                                   # torque per N of tension (m)
    F, L0 = m.actuator_gainprm[:, 2], _optimal_lengths(m)
    out = {}
    for name, (k, sgn) in _TORSO_DIRS.items():
        r = sgn * act[:, k]
        S = r > 0
        out[name] = ((F[S] * r[S]).sum() / (F[S] * r[S] ** 2).sum(),
                     (F[S] * r[S]).sum() / (F[S] * r[S] ** 2 / L0[S]).sum())
    return out


def effort_weights(m, mode="pcsa", trunk_factor=1.0):
    """Weights for Posture (order: the model's muscles, then TRUNK_ACTUATORS).

    trunk_factor multiplies the six trunk weights (and so the passive-trunk-load
    charge, which uses them): the one parameter calibrated on the healthy subjects
    (decision.md 11d), because a static effort cost does not by itself reproduce how
    little healthy people use the trunk."""
    muscles = np.where(m.actuator_dyntype == mujoco.mjtDyn.mjDYN_MUSCLE)[0]
    trunk = [mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_ACTUATOR, n) for n in TRUNK_ACTUATORS]
    if mode is None:
        return np.ones(len(muscles) + len(trunk))
    F = m.actuator_gainprm[muscles, 2]
    tau = np.abs(m.actuator_gear[trunk, 0])
    rat = torso_ratios()
    if mode == "pcsa":
        cm = F
        ct = tau * np.array([rat[n][0] for n in TRUNK_ACTUATORS])
    elif mode == "volume":
        cm = F * _optimal_lengths(m)[muscles]
        ct = tau * np.array([rat[n][1] for n in TRUNK_ACTUATORS])
    else:
        raise ValueError(f"unknown mode {mode!r}")
    c = np.r_[cm, trunk_factor * ct]
    return c / cm.mean()
