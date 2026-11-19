"""
Seated MyoArm for posture prediction and simulation (controller, decision.md 11).

Built from ``myo_sim``'s MyoArm (``models.myoarm.arm_spec``) with load-time edits:

* **Pelvis fixed to the chair** (no root joints).
* **Trunk joints at L5/S1** (on ``lumbar5``): ``trunk_forward_lean`` (+ = forward),
  ``trunk_lateral_lean`` (+ = to the right) and ``trunk_axial_rotation`` (+ = to
  the left), each 0.70 rad range, about the world axes (X = right->left,
  -Y = anterior, Z = up). L5 because the trunk-strength data were measured about
  an axis through L5 (Danneskiold-Samsoe et al. 2009). ``myo_sim``'s torso has no
  muscles, so the trunk is driven by **six direction-specific torque actuators**
  (``trunk_flexor``, ``trunk_extensor``, ``trunk_right_bender``, ...), each with
  ctrl in [0, 1] and gear = its maximum torque (``TRUNK_STRENGTH``), so they enter
  the cost like muscles (activation in [0, 1]).
* **Reference body: de Leva's (1996) 73.0 kg male.** MyoArm's right arm already
  matches it; head + neck raised to 6.94% of 73.0 kg (5.07 kg), centre of mass
  kept, inertia scaled with the mass.
* **Optional:** a glass (point mass at the hand's centre of mass) and the left
  arm (4.94% of 73.0 kg, at the mirror image of the right arm's centre of mass,
  for the sensitivity run only).
* The same per-subject segment scaling and length-range rescaling as the IK
  (``models.myoarm.scale_segments``, ``rescale_length_ranges``) and the relaxed
  150 deg elbow limit.
"""
from __future__ import annotations

import mujoco
import numpy as np

from myohemi.models.myoarm import arm_spec, rescale_length_ranges, scale_segments

BODY_MASS = 73.0                       # kg, de Leva 1996 male reference (Table 4)
HEAD_NECK_FRACTION = 0.0694            # de Leva 1996 Table 4, male head and neck
ARM_FRACTION = 0.0271 + 0.0162 + 0.0061    # de Leva 1996 Table 4, male upper arm + forearm + hand
ELBOW_MAX_DEG = 150.0
TRUNK_RANGE = 0.70                     # rad, same as the IK's trunk joints

# Maximum isometric trunk torques (Nm) about L5, decision.md 11. Flexion/extension:
# Danneskiold-Samsoe et al. 2009 Appendix VIII, men 40-49 (n 11: 127 / 290) and
# 50-59 (n 10: 147 / 339), weighted by n. Bending and rotation: Pan et al. 2025's
# ratios to flexion (men: 0.95, 0.91, 0.74, 0.64 over 1.15 Nm/kg) times that flexion.
_FLEX = (11 * 127 + 10 * 147) / 21
_EXT = (11 * 290 + 10 * 339) / 21
TRUNK_STRENGTH = {
    "trunk_flexor": _FLEX,
    "trunk_extensor": _EXT,
    "trunk_left_bender": _FLEX * 0.95 / 1.15,
    "trunk_right_bender": _FLEX * 0.91 / 1.15,
    "trunk_left_rotator": _FLEX * 0.74 / 1.15,
    "trunk_right_rotator": _FLEX * 0.64 / 1.15,
}
# Sensitivity: Pan et al. 2025 absolute values (men, Nm/kg) at the 73 kg reference body.
TRUNK_STRENGTH_PAN = {
    "trunk_flexor": 1.15 * BODY_MASS, "trunk_extensor": 1.74 * BODY_MASS,
    "trunk_left_bender": 0.95 * BODY_MASS, "trunk_right_bender": 0.91 * BODY_MASS,
    "trunk_left_rotator": 0.74 * BODY_MASS, "trunk_right_rotator": 0.64 * BODY_MASS,
}
# Passive trunk stiffness (decision.md 11c): McGill, Seguin & Bennett 1994 (Spine 19:696), in
# vivo, pelvis fixed, angle measured pelvis -> xiphoid (the whole trunk, as our L5 joints),
# EMG-checked passive; 37 young adults (~21 y). Stiffness (Nm/deg) at angle (deg) as
# reproduced in Watt et al. 2022 (Med Biol Eng Comput, PMC9293810) Tables 2-4 (McGill's own
# paper not read). One side measured for bending (right) and twist (clockwise): taken as
# symmetric. Exponential k = a exp(b theta) fitted in log space (McGill fitted exponentials);
# beyond the measured range (16-24 deg) it is an extrapolation.
MCGILL_STIFFNESS = {
    "flexion": [(2, 0.29), (4, 0.36), (6, 0.45), (8, 0.56), (10, 0.69), (12, 0.86), (14, 1.08), (16, 1.34)],
    "extension": [(2, 0.17), (4, 0.20), (6, 0.23), (8, 0.28), (10, 0.32), (12, 0.38), (14, 0.45), (16, 0.53),
                  (18, 0.62), (20, 0.73), (22, 0.86)],
    "lateral": [(2, 0.32), (4, 0.40), (6, 0.49), (8, 0.61), (10, 0.75), (12, 0.93), (14, 1.14), (16, 1.41),
                (18, 1.75), (20, 2.16)],
    "axial": [(2, 0.13), (4, 0.15), (6, 0.17), (8, 0.20), (10, 0.23), (12, 0.26), (14, 0.31), (16, 0.36),
              (18, 0.41), (20, 0.48), (22, 0.56), (24, 0.64)],
}


def _fit_exponential(points):
    th, k = np.array(points, float).T
    b, ln_a = np.polyfit(th, np.log(k), 1)
    return float(np.exp(ln_a)), float(b)            # k = a exp(b theta), theta in deg


TRUNK_PASSIVE = {d: _fit_exponential(p) for d, p in MCGILL_STIFFNESS.items()}


def passive_moment(theta_deg, direction):
    """Passive moment magnitude (Nm) at |theta| deg: integral of the stiffness, (a/b)(e^{b theta} - 1)."""
    a, b = TRUNK_PASSIVE[direction]
    return a / b * np.expm1(b * np.abs(theta_deg))


def trunk_passive_torques(forward_rad, lateral_rad, axial_rad):
    """Passive generalised torques (Nm) on (trunk_forward_lean, trunk_lateral_lean,
    trunk_axial_rotation), opposing the displacement. + forward = flexion."""
    f, l, x = np.degrees([forward_rad, lateral_rad, axial_rad])
    t_f = -passive_moment(f, "flexion") if f >= 0 else passive_moment(f, "extension")
    return np.array([t_f, -np.sign(l) * passive_moment(l, "lateral"), -np.sign(x) * passive_moment(x, "axial")])


# actuator -> (joint, sign of its torque on that joint)
TRUNK_ACTUATORS = {
    "trunk_flexor": ("trunk_forward_lean", +1), "trunk_extensor": ("trunk_forward_lean", -1),
    "trunk_right_bender": ("trunk_lateral_lean", +1), "trunk_left_bender": ("trunk_lateral_lean", -1),
    "trunk_left_rotator": ("trunk_axial_rotation", +1), "trunk_right_rotator": ("trunk_axial_rotation", -1),
}
TRUNK_JOINTS = ("trunk_forward_lean", "trunk_lateral_lean", "trunk_axial_rotation")
_TRUNK_AXES = {"trunk_forward_lean": (1, 0, 0), "trunk_lateral_lean": (0, -1, 0), "trunk_axial_rotation": (0, 0, 1)}


def _default_frames(spec):
    m = spec.compile()
    d = mujoco.MjData(m)
    d.qpos[:] = m.qpos0
    mujoco.mj_forward(m, d)
    return m, d


def seated_spec(s_upper=1.0, s_fore=1.0, glass_mass=0.0, trunk_strength=None, left_arm=False):
    """Editable seated model. glass_mass in kg (0: none); trunk_strength: {actuator: Nm}."""
    trunk_strength = dict(TRUNK_STRENGTH if trunk_strength is None else trunk_strength)
    if set(trunk_strength) != set(TRUNK_ACTUATORS):
        raise KeyError(f"trunk_strength needs exactly {sorted(TRUNK_ACTUATORS)}")
    spec = arm_spec()
    m0, d0 = _default_frames(spec)                 # unscaled default pose: frames, COMs
    bid = lambda n: mujoco.mj_name2id(m0, mujoco.mjtObj.mjOBJ_BODY, n)
    local = lambda body, v: d0.xmat[bid(body)].reshape(3, 3).T @ np.asarray(v, float)

    # trunk joints at L5/S1 and their actuators
    l5 = spec.body("lumbar5")
    for j in TRUNK_JOINTS:
        jt = l5.add_joint()
        jt.name, jt.type = j, mujoco.mjtJoint.mjJNT_HINGE
        jt.axis = local("lumbar5", _TRUNK_AXES[j])
        jt.range = [-TRUNK_RANGE, TRUNK_RANGE]
        jt.limited = mujoco.mjtLimited.mjLIMITED_TRUE
    for name, (joint, sign) in TRUNK_ACTUATORS.items():
        a = spec.add_actuator()
        a.name, a.target, a.trntype = name, joint, mujoco.mjtTrn.mjTRN_JOINT
        a.gear = [sign * trunk_strength[name], 0, 0, 0, 0, 0]
        a.ctrlrange = [0.0, 1.0]
        a.ctrllimited = mujoco.mjtLimited.mjLIMITED_TRUE

    # head + neck to de Leva's 6.94% of 73 kg (inertia scaled with mass, COM kept)
    head = spec.body("head")
    neck_mass = m0.body_mass[bid("neck")]
    k = (HEAD_NECK_FRACTION * BODY_MASS - neck_mass) / m0.body_mass[bid("head")]
    head.mass = m0.body_mass[bid("head")] * k
    head.inertia = m0.body_inertia[bid("head")] * k
    head.ipos = m0.body_ipos[bid("head")]
    head.iquat = m0.body_iquat[bid("head")]
    head.explicitinertial = True

    if left_arm:                                   # mirror of the right arm's COM about the midline
        p = d0.subtree_com[bid("clavicle")].copy()
        p[0] = 2 * d0.xpos[bid("root")][0] - p[0]
        b = spec.body("chest").add_body()
        b.name, b.pos = "left_arm_mass", local("chest", p - d0.xpos[bid("chest")])
        b.mass, b.inertia, b.explicitinertial = ARM_FRACTION * BODY_MASS, [1e-4] * 3, True

    if glass_mass > 0:                             # point mass at the hand's centre of mass
        hand_com = d0.subtree_com[bid("lunate")]
        b = spec.body("lunate").add_body()
        b.name, b.pos = "glass", local("lunate", hand_com - d0.xpos[bid("lunate")])
        b.mass, b.inertia, b.explicitinertial = glass_mass, [1e-6] * 3, True

    spec.joint("elbow_flexion").range = [0.0, np.radians(ELBOW_MAX_DEG)]
    scale_segments(spec, s_upper, s_fore)
    return spec


def seated_model(s_upper=1.0, s_fore=1.0, **kw):
    """Compiled seated model with scaled segments and rescaled muscle length ranges."""
    m = seated_spec(s_upper, s_fore, **kw).compile()
    if s_upper != 1.0 or s_fore != 1.0:
        rescale_length_ranges(m)
    return m
