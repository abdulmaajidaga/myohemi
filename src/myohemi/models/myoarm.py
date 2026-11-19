"""
MyoArm from MyoSuite's upstream model package, ``myo_sim`` (model ``myoarm_r``).

MyoSuite 3.1 builds its arm from ``myo_sim``; the copy bundled inside MyoSuite
(``envs/myo/assets/arm``) is its legacy fallback. This project used that copy
until 2026-11-19 and now loads ``myo_sim`` directly (decision.md §7): nothing is
vendored. Compared with the legacy copy the arm is the same (63 muscles, joints,
ranges, shoulder rhythm, passive forces, 498/499 path points) except supraspinatus'
active force (339 N vs 497 N) and one supinator path point (2.7 mm).

Load-time edits only, the files are never changed:

* the ``_r`` suffix is stripped from body and joint names (and from the contact
  exclusions and joint equalities that refer to them), so downstream names stay
  ``humerus``, ``elbow_flexion``... Behaviour is unchanged: tendon lengths, site
  positions and moment arms are identical (tested). Site and geom names keep their
  suffix (contact pairs refer to geoms by name; nothing here uses them).
* ``ik_spec`` puts the trunk on a movable base, as before: x/y/z slides and
  ``trunk_axial_rotation`` on the pelvis body (renamed ``root``), then
  ``trunk_lateral_lean`` and ``trunk_forward_lean`` at L4/L5 (on ``lumbar4``). The
  rest of ``myo_sim``'s torso scaffold (lumbar vertebrae, torso, chest) is rigid;
  ``chest`` plays the role the legacy model's ``thorax`` had.
"""
from __future__ import annotations

import functools

import mujoco
import numpy as np

MYO_SIM_MODEL = "myoarm_r"
MYO_SIM_VERSION = "0.2.5"          # numbers in output/ were produced with this version


def _strip(name):
    return name[:-2] if name and name.endswith("_r") else name


def arm_spec(check_version=True):
    """myo_sim's myoarm_r as an editable MjSpec, with body/joint names unsuffixed."""
    from importlib.metadata import version
    import myo_sim
    if check_version and version("myo-sim") != MYO_SIM_VERSION:
        raise RuntimeError(f"myo_sim {version('myo-sim')} installed; results here use {MYO_SIM_VERSION}")
    spec = myo_sim.load_spec(MYO_SIM_MODEL)
    for coll in (spec.bodies, spec.joints):
        for e in coll:
            e.name = _strip(e.name)
    for e in spec.excludes:
        e.bodyname1, e.bodyname2 = _strip(e.bodyname1), _strip(e.bodyname2)
    for q in spec.equalities:
        q.name1, q.name2 = _strip(q.name1), _strip(q.name2)
    spec.body("Full Body").name = "root"
    return spec


def _add_joint(body, name, jtype, axis, lo, hi):
    j = body.add_joint()
    j.name, j.type = name, jtype
    j.axis = np.asarray(axis, float)
    j.range = [lo, hi]
    j.limited = mujoco.mjtLimited.mjLIMITED_TRUE
    return j


def ik_spec():
    """arm_spec plus the movable trunk base used by the IK (world axes: X lateral, -Y anterior, Z up)."""
    spec = arm_spec()
    # joint axes are expressed in each body's local frame: read the scaffold's frames
    m0 = spec.compile()
    d0 = mujoco.MjData(m0)
    mujoco.mj_kinematics(m0, d0)
    local = lambda body, world_axis: d0.xmat[mujoco.mj_name2id(m0, mujoco.mjtObj.mjOBJ_BODY, body)].reshape(3, 3).T @ np.asarray(world_axis, float)
    root, l4 = spec.body("root"), spec.body("lumbar4")
    for name, axis in (("root_tx", (1, 0, 0)), ("root_ty", (0, 1, 0)), ("root_tz", (0, 0, 1))):
        _add_joint(root, name, mujoco.mjtJoint.mjJNT_SLIDE, local("root", axis), -2.0, 2.0)
    _add_joint(root, "trunk_axial_rotation", mujoco.mjtJoint.mjJNT_HINGE, local("root", (0, 0, 1)), -np.pi, np.pi)
    # same world axes as the legacy wrapper: lateral lean about -Y (anterior), forward lean about +X
    _add_joint(l4, "trunk_lateral_lean", mujoco.mjtJoint.mjJNT_HINGE, local("lumbar4", (0, -1, 0)), -0.70, 0.70)
    _add_joint(l4, "trunk_forward_lean", mujoco.mjtJoint.mjJNT_HINGE, local("lumbar4", (1, 0, 0)), -0.70, 0.70)
    return spec


def load_model():
    """Compiled IK model (unscaled, no marker sites): the default MyoArm for impairment work."""
    return ik_spec().compile()


# --------------------------------------------------------------- per-subject scaling
UPPER_ARM_BODIES = {"humerus"}
FOREARM_BODIES = {"ulna", "radius"}


def scale_segments(spec, s_upper=1.0, s_fore=1.0):
    """Scale the upper arm and forearm of `spec` in place (a similarity per segment).

    Each segment is scaled uniformly about its body origin, so everything on it
    scales by the same factor: the child body positions (elbow, forearm, wrist),
    sites (markers, muscle path points, wrap sidesites), wrap surfaces and
    collision shapes (position and size), and the bone meshes. Without the geoms,
    muscles wrapping near the elbow kept the default wraps (brachioradialis at
    s = 1.17 had 0.39x instead of 1.17x its elbow lever arm at 90 deg).
    Decision 2026-11-19 (decision.md 8). Muscle length ranges are rescaled after
    compiling: :func:`rescale_length_ranges`.
    """
    spec.body("ulna").pos = np.asarray(spec.body("ulna").pos) * s_upper
    spec.body("radius").pos = np.asarray(spec.body("radius").pos) * s_fore
    spec.body("lunate").pos = np.asarray(spec.body("lunate").pos) * s_fore
    factor = lambda body: s_upper if body in UPPER_ARM_BODIES else s_fore if body in FOREARM_BODIES else None
    for site in spec.sites:
        f = factor(site.parent.name)
        if f is not None:
            site.pos = np.asarray(site.pos) * f
    for g in spec.geoms:
        f = factor(g.parent.name)
        if f is None:
            continue
        g.pos = np.asarray(g.pos) * f
        if not np.isnan(g.fromto[0]):
            g.fromto = np.asarray(g.fromto) * f
        if g.type == mujoco.mjtGeom.mjGEOM_MESH:
            mesh = spec.mesh(g.meshname)
            mesh.scale = np.asarray(mesh.scale) * f
        else:
            g.size = np.asarray(g.size) * f
    return spec


def default_pose_lengths(m):
    """Muscle (actuator) lengths at the default pose qpos0."""
    d = mujoco.MjData(m)
    d.qpos[:] = m.qpos0
    mujoco.mj_forward(m, d)
    return d.actuator_length.copy()


@functools.lru_cache(maxsize=1)
def unscaled_default_lengths():
    """{muscle name: length at qpos0} of the unscaled arm."""
    m = arm_spec().compile()
    names = [mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_ACTUATOR, a) for a in range(m.nu)]
    return dict(zip(names, default_pose_lengths(m)))


def rescale_length_ranges(m):
    """Multiply each muscle's length range by its length ratio scaled/default at qpos0 (in place).

    The OpenSim scale-tool rule: MuJoCo derives each muscle's optimal fibre and
    tendon length from its declared range, so a muscle lying within the scaled
    segments keeps exactly its force-length behaviour (tested); unscaled muscles
    are untouched. Decision 2026-11-19.
    """
    ref = unscaled_default_lengths()
    L = default_pose_lengths(m)
    for a in range(m.nu):                          # the arm's muscles, matched by name
        name = mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_ACTUATOR, a)
        if name in ref:
            m.actuator_lengthrange[a] *= L[a] / ref[name]
    return m
