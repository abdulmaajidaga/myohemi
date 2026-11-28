"""
Weakness, the first Phase-1 impairment: per-muscle-group loss of strength.

MyoSuite 3.1 already models *uniform* weakness (sarcopenia: every muscle's peak
force times one factor, ``myosuite.core.muscle_conditions``). Post-stroke
weakness is not uniform -- it differs by muscle group -- and has two causes,
modelled separately here so calibration can tell them apart:

* ``apply_force_weakness(model, factors)`` -- muscle loss (atrophy). Scales each
  group's peak isometric force. In MuJoCo's muscle model the same peak force
  multiplies the active and the passive force, so passive stiffness drops too.
  Same mechanism as MyoSuite's sarcopenia (and its handling of automatic peak
  forces), but per group.
* ``ActivationCeiling(model, factors)`` -- reduced neural drive. Caps each
  group's excitation at its factor; passive properties are unchanged. It is a
  MyoSuite ``ExcitationStage``, the same extension point MyoSuite uses for
  fatigue and motor noise, so it can be inserted into a MyoSuite env's
  excitation pipeline unchanged.

Groups are assigned from the model: each muscle goes to the joint where its
moment arm is largest (averaged over a grid of arm postures), and to the
direction of that joint's anchor muscle if its moment arm has the anchor's sign
(``muscle_groups``). Only the six anchors are named; works on our MyoArm
(myohemi.models.myoarm, names unsuffixed) and on MyoSuite 3.1's own arm env
(side-suffixed joint names).
"""
from __future__ import annotations

import itertools

import mujoco
import numpy as np

from myosuite.core.muscle_conditions import _peak_force
from myosuite.envs.muscle_stages import ExcitationStage

# Elbow, forearm and wrist hinges: each direction is anchored, in whatever model is
# loaded, to one muscle whose action is anatomically unambiguous: (anchor muscle,
# group the anchor's direction is called, group the opposite direction is called).
# Hinge sign conventions can differ between MyoArm versions (they did between
# MyoSuite's legacy bundled arm and myo_sim's). The shoulder is classified in anatomical axes
# instead (see ``actions``), because MyoArm's shoulder coordinates are a rotation
# sequence, not muscle actions.
ACTIONS = {
    "elbow_flexion": ("BRA", "elbow_flexor", "elbow_extensor"),
    "pro_sup": ("PQ", "forearm_pronator", "forearm_supinator"),
    "flexion": ("FCR", "wrist_flexor", "wrist_extensor"),
    "deviation": ("ECU", "wrist_ulnar_deviator", "wrist_radial_deviator"),
}
HAND_JOINT_PREFIXES = ("cmc", "mp_", "ip_", "mcp", "pm", "md")

# Shoulder actions are classified near the anatomical position (arm close to the
# side), where textbook actions are defined; with the arm raised, a rotation about
# the body's front-to-back axis becomes spin about the arm's own length and
# "abduction" stops meaning abduction. 15-30 deg avoids the elevation = 0
# singularity of MyoArm's shoulder coordinates.
SHOULDER_POSE_GRID = {
    "elv_angle": (0, 45, 90),
    "shoulder_elv": (15, 30),
    "elbow_flexion": (90,),
}
# Elbow, forearm and wrist actions: averaged over the drinking task's range.
POSE_GRID = {
    "elv_angle": (30, 60, 90),
    "shoulder_elv": (20, 50, 80),
    "elbow_flexion": (20, 70, 120),
    "pro_sup": (-30, 20, 70),
}


def _jid(m, name):
    return mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_JOINT, name)


SHOULDER_GROUPS = (("shoulder_flexor", "shoulder_extensor"),
                   ("shoulder_abductor", "shoulder_adductor"),
                   ("shoulder_internal_rotator", "shoulder_external_rotator"))
SHOULDER_BODIES = ("humphant", "humphant1", "humerus")     # the glenohumeral rotations
DISTAL = ("elbow_flexion", "pro_sup", "flexion", "deviation")


def _base(n):
    """Joint name without MyoSuite 3.1's side suffix (elbow_flexion_r -> elbow_flexion)."""
    return n[:-2] if n.endswith(("_r", "_l")) else n


def actions(m, poses):
    """
    Per muscle, posture-averaged action (m of moment arm per N of tension):

    * shoulder: the 3D moment about the glenohumeral joint, recovered by least
      squares from the moment arms on MyoArm's shoulder rotations (whose axes all
      pass through the joint but are not orthogonal), read against anatomy -- flexion about the thorax's
      side-to-side axis, abduction about its front-to-back axis, internal
      rotation about the humerus's long axis. Signs follow anatomy for a right
      arm and are mirrored for a left arm.
    * elbow, forearm, wrist: generalised moment arm on the hinge (sign anchored
      later to an anatomically unambiguous muscle).
    * hand: largest |moment arm| on any finger or thumb joint.

    MuJoCo muscles pull with negative force, so action = -(moment arm).
    """
    d = mujoco.MjData(m)
    names = [mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_JOINT, j) for j in range(m.njnt)]
    left = any(n.endswith("_l") for n in names)
    bid = lambda n: mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_BODY, n)
    gh_bodies = {bid(n) for n in SHOULDER_BODIES} | {bid(n + "_r") for n in SHOULDER_BODIES} | {bid(n + "_l") for n in SHOULDER_BODIES}
    gh = [j for j in range(m.njnt) if m.jnt_bodyid[j] in gh_bodies and m.jnt_type[j] == mujoco.mjtJoint.mjJNT_HINGE]
    distal = {_base(n): m.jnt_dofadr[j] for j, n in enumerate(names) if _base(n) in DISTAL}
    hand = [m.jnt_dofadr[j] for j, n in enumerate(names) if _base(n).startswith(HAND_JOINT_PREFIXES)]
    first = lambda base: next(b for b in (bid(base), bid(base + "_r"), bid(base + "_l")) if b >= 0)
    humerus, ulna, scapula = first("humerus"), first("ulna"), first("scapula")
    # Anatomical axes: MyoArm's body frames follow the OpenSim convention (x anterior,
    # y up, z right). At the default pose the shoulder girdle is neutral and the
    # scapula frame has the thorax's orientation in both MyoArm versions (checked:
    # x-axis azimuth -90 deg in each, like the legacy model's thorax). Body names
    # differ between versions, so the scapula -- present in both -- is the reference.
    d.qpos[:] = m.qpos0
    mujoco.mj_kinematics(m, d)
    anterior = d.xmat[scapula].reshape(3, 3)[:, 0].copy()
    anterior[2] = 0.0
    anterior /= np.linalg.norm(anterior)
    up = np.array([0.0, 0.0, 1.0])
    right = np.cross(anterior, up)
    out = {k: np.zeros(m.nu) for k in ("flex", "abd", "introt", "hflex", *distal, "hand")}
    for pose in poses:
        d.qpos[:] = m.qpos0
        for j, v in pose.items():
            jj = next((i for i, n in enumerate(names) if _base(n) == j), None)
            if jj is not None:
                d.qpos[m.jnt_qposadr[jj]] = np.radians(v)
        mujoco.mj_forward(m, d)
        R = np.zeros((m.nu, m.nv))
        mujoco.mju_sparse2dense(R, d.actuator_moment, d.moment_rownnz, d.moment_rowadr, d.moment_colind)
        act = -R                                                   # tension pulls
        # Each shoulder joint's generalised force is the 3D moment projected on its
        # axis (all axes pass through the joint): tau_k = n . a_k. The axes are not
        # orthogonal (and there are four, with the coupled shoulder1_r2), so recover
        # n by least squares, n = tau A^+, not by summing tau_k a_k.
        A = np.stack([d.xaxis[j] for j in gh], axis=1)            # (3, K)
        tau = act[:, [m.jnt_dofadr[j] for j in gh]]               # (nu, K)
        torque = tau @ np.linalg.pinv(A)                           # (nu, 3) world
        long_axis = d.xpos[humerus] - d.xpos[ulna]                 # elbow -> shoulder
        long_axis /= np.linalg.norm(long_axis)
        sgn = -1.0 if left else 1.0
        out["flex"] += torque @ right                              # about the right-pointing axis
        out["abd"] += sgn * (torque @ -anterior)                   # right arm: about -anterior
        out["introt"] += sgn * (torque @ long_axis)                # right arm: about +long axis
        # horizontal flexion (abducted arm moved forward), about the vertical axis; sign checked:
        # pectoralis major (clavicular) and anterior deltoid +, posterior deltoid - (decision.md 14)
        out["hflex"] += sgn * (torque @ up)
        for j, k in distal.items():
            out[j] += act[:, k]
        if hand:
            h = act[:, hand]
            out["hand"] += h[np.arange(m.nu), np.argmax(np.abs(h), axis=1)]
    return {k: v / len(poses) for k, v in out.items()}


def muscle_groups(m):
    """
    {group: [actuator ids]}: each muscle goes to the action with the largest
    posture-averaged magnitude (see ``actions``). Shoulder groups are anatomical
    (flexor/extensor, abductor/adductor, internal/external rotator). For the
    elbow, forearm and wrist hinges the direction is anchored to the muscle in
    ACTIONS, since hinge sign conventions differ between MyoArm versions.
    Returns (groups, table); the table lists each muscle's group and action (mm).
    """
    grid = lambda G: [dict(zip(G, v)) for v in itertools.product(*G.values())]
    A = actions(m, grid(POSE_GRID))
    A_sh = actions(m, grid(SHOULDER_POSE_GRID))
    for k in ("flex", "abd", "introt"):
        A[k] = A_sh[k]
    act_id = lambda n: mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_ACTUATOR, n)
    anchor_sign = {}
    for j in DISTAL:
        if j in A:
            anchor = ACTIONS[j][0]
            anchor_sign[j] = np.sign(A[j][act_id(anchor)]) if act_id(anchor) >= 0 else 1.0
    shoulder = dict(zip(("flex", "abd", "introt"), SHOULDER_GROUPS))
    keys = [k for k in ("flex", "abd", "introt", *DISTAL, "hand") if k in A]
    groups, table = {}, []
    for a in range(m.nu):
        v = np.array([A[k][a] for k in keys])
        k = keys[int(np.argmax(np.abs(v)))]
        val = A[k][a]
        if k == "hand":
            g = "hand"
        elif k in shoulder:
            g = shoulder[k][0] if val > 0 else shoulder[k][1]
        else:
            _, same, opposite = ACTIONS[k]
            g = same if np.sign(val) == anchor_sign[k] else opposite
        groups.setdefault(g, []).append(a)
        table.append(dict(muscle=mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_ACTUATOR, a), group=g,
                          action=k, action_mm=round(1000 * val, 2),
                          **{f"{kk}_mm": round(1000 * A[kk][a], 2) for kk in keys}))
    return groups, table


def per_muscle_factors(m, factors, groups=None):
    """Expand {group: factor} to one factor per actuator (unlisted groups: 1.0)."""
    groups = groups or muscle_groups(m)[0]
    unknown = set(factors) - set(groups)
    if unknown:
        raise KeyError(f"unknown muscle group(s) {sorted(unknown)}; known: {sorted(groups)}")
    f = np.ones(m.nu)
    for g, ids in groups.items():
        if g in factors:
            if not 0.0 <= factors[g] <= 1.0:
                raise ValueError(f"factor for {g} must be in [0, 1], got {factors[g]}")
            f[ids] = factors[g]
    return f


def apply_force_weakness(m, factors, groups=None):
    """Scale each group's peak isometric force in place. Returns the per-actuator factors."""
    f = per_muscle_factors(m, factors, groups)
    m.actuator_gainprm[:, 2] = _peak_force(m) * f
    return f


class ActivationCeiling(ExcitationStage):
    """Cap each muscle group's excitation at its factor (reduced voluntary drive)."""

    name = "hemiparetic_activation_ceiling"
    order = None

    def __init__(self, m, factors, groups=None):
        self.ceiling = per_muscle_factors(m, factors, groups)

    def reset(self, env_ids=None):
        pass                                   # stateless

    def __call__(self, u, xp=np):
        return xp.minimum(u, xp.asarray(self.ceiling, dtype=u.dtype))
