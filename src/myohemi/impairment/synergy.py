"""
Flexor synergy, the third Phase-1 impairment: shoulder-abduction effort recruits
the elbow, forearm, wrist and finger flexors.

After stroke, driving the shoulder abductors involuntarily drives the elbow
flexors (and wrist/finger flexors), more the harder the abduction (Dewald & Beer
2001; Ellis et al. 2007, who measured 44 ± 11% of maximal elbow-flexion torque,
biceps 45% and brachioradialis 36% of maximal EMG, during maximal abduction at
shoulder 20° abduction / elbow 90°). As a MyoSuite ``ExcitationStage``:

    effort = sum_i w_i u_i / sum_i w_i        (0 = no abduction, 1 = maximal)
    u_target += k_target * effort             (for each muscle of the target)

**Abduction effort** weights each muscle by the abduction torque it can make, its
abduction moment arm times its peak force, at a fixed reference posture
(``REFERENCE_POSE``: Ellis et al.'s position 4, where the anchor numbers were
measured). That is the literature's own scale, "% of maximum abduction torque".
Muscle-group labels are not used for the source: the shoulder groups from
``weakness.muscle_groups`` are unreliable (one label per muscle; e.g. the middle
deltoid's flexion moment exceeds its abduction moment at this posture). Muscles
that are targets (e.g. long-head biceps, which also abducts) are excluded from
the source, so flexion effort cannot recruit more flexion.

The weights are fixed (computed once) because an excitation stage only sees the
muscle commands, not the posture: away from the reference posture the effort
estimate is approximate. Decision of 2026-11-19: start with fixed weights; move
to posture-dependent weights if the results are not satisfactory.

**Targets** (``TARGETS``): elbow flexors, forearm supinator, wrist and finger
flexors (from ``muscle_groups``: these distal groups are reliable), and shoulder
external rotators (muscles whose largest shoulder action at the reference posture
is external rotation: infraspinatus and teres minor in MyoArm). External rotation is
part of the textbook pattern but **off by default** (gain 0): during abduction the
paretic arm's external rotation did not differ from controls (Dewald & Beer
2001), Kopke et al. 2021 call it an over-simplification, and no MHH channel
records a rotator to calibrate it.

Gains are calibrated, never copied from the literature or EMG (decision.md §9b).
"""
from __future__ import annotations

import mujoco
import numpy as np

from myosuite.core.muscle_conditions import _peak_force

from myohemi.impairment.coupling import LinearCoupling
from myohemi.impairment.weakness import actions, muscle_groups

# Ellis et al. 2007 position 4: shoulder 20° abduction in the frontal plane
# (MyoArm elv_angle 0 = frontal plane, checked), neutral rotation, elbow 90°.
REFERENCE_POSE = {"elv_angle": 0, "shoulder_elv": 20, "elbow_flexion": 90}
TARGETS = ("elbow_flexor", "forearm_supinator", "wrist_flexor", "shoulder_external_rotator")
DEFAULT_OFF = ("shoulder_external_rotator",)
# Elbow-flexor target = the elbow_flexor group plus both biceps heads by name (decision.md 14):
# muscle_groups files short-head biceps under shoulder adduction (its largest action), which
# left the targets with only 73% of maximal elbow flexion; the synergy literature's elbow
# flexors are biceps, brachialis and brachioradialis (Dewald & Beer 2001; Ellis et al. 2007).
BICEPS = ("BIClong", "BICshort")
# Abduction effort is normalised by the maximal abduction torque at one posture, Dewald & Beer
# 2001's test posture (where the gains are calibrated), not at the current posture (decision.md
# 14): measured maximal abduction barely changes with arm position (Ellis et al. 2007: 24.4 vs
# 22.2-24.3 Nm at 20 vs 75 deg abduction), while MyoArm's rises 1.8x, which let the solver escape
# the synergy by holding the arm high. Set as in calibrate.secondary_elbow_flexion.
NORM_POSE = {"elv_angle": 0, "shoulder_elv": 80, "elbow_flexion": 90}


def target_muscles(m, groups=None, pose=REFERENCE_POSE):
    """{target: [actuator ids]}. Distal targets from muscle_groups; external rotators by action at `pose`."""
    groups = groups or muscle_groups(m)[0]
    A = actions(m, [pose])
    sh = np.stack([A["flex"], A["abd"], A["introt"]], axis=1)
    er = [i for i in range(m.nu)
          if np.argmax(np.abs(sh[i])) == 2 and sh[i, 2] < 0 and abs(sh[i, 2]) > 1e-3]
    out = {t: list(groups.get(t, [])) for t in TARGETS if t != "shoulder_external_rotator"}
    for n in BICEPS:
        i = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_ACTUATOR, n)
        if i >= 0 and i not in out["elbow_flexor"]:
            out["elbow_flexor"].append(i)
    out["shoulder_external_rotator"] = er
    return out


def abduction_weights(m, targets=None, pose=REFERENCE_POSE):
    """(nu,) w_i = max(0, abduction moment arm_i) * peak force_i at `pose`; targets get 0."""
    targets = targets or target_muscles(m, pose=pose)
    A = actions(m, [pose])
    w = np.maximum(A["abd"], 0.0) * _peak_force(m)
    for ids in targets.values():
        w[ids] = 0.0
    # Muscles that do not cross the shoulder come out at ~1e-17 (round-off in the
    # least-squares recovery of the 3D moment), not exactly 0: machine-precision zero.
    w[w < 1e-9 * w.max()] = 0.0
    if w.sum() <= 0:
        raise ValueError("no muscle abducts the shoulder at the reference posture")
    return w


class FlexorSynergy(LinearCoupling):
    """Shoulder-abduction effort adds k * effort to each target muscle group."""

    name = "hemiparetic_flexor_synergy"
    # Runs before co-contraction (decision.md 14): co-contraction then responds to the flexors'
    # total drive, synergy included, as the EMG gain (triceps per unit biceps activity) measures.
    order = 60

    def __init__(self, m, gains=None, groups=None, pose=REFERENCE_POSE):
        gains = dict(gains or {})
        unknown = set(gains) - set(TARGETS)
        if unknown:
            raise KeyError(f"unknown synergy target(s) {sorted(unknown)}; allowed: {TARGETS}")
        for t, k in gains.items():
            if k < 0:
                raise ValueError(f"gain for {t} must be >= 0, got {k}")
        self.targets = target_muscles(m, groups, pose)
        self.weights = abduction_weights(m, self.targets, pose)
        effort_row = self.weights / self.weights.sum()
        C = np.zeros((m.nu, m.nu))
        for t, k in gains.items():
            if k and not self.targets[t]:
                raise KeyError(f"synergy target {t!r} has no muscles in this model")
            C[self.targets[t], :] += k * effort_row
        super().__init__(C)

    def effort(self, u):
        """Abduction effort (0-1) of a command u, as the stage computes it."""
        return np.asarray(u) @ (self.weights / self.weights.sum())


class PostureSynergy:
    """Flexor synergy with posture-dependent abduction weights, for the posture solver
    (decision.md 14). At each posture: w_i = max(0, abduction action_i) * peak force_i (the
    3D shoulder moment as in weakness.actions, from the current state, about the abduction axis
    ``axis``); effort = w . u / W, with
    W = sum w at ``norm_pose`` (default NORM_POSE, Dewald's test posture): the abduction torque
    commanded as a fraction of the subject's maximal abduction torque measured at one posture
    (it can exceed 1 where the model is stronger). ``matrix(d)`` returns C for the state in ``d``
    (after mj_forward). The fixed-weight ``FlexorSynergy`` stays the MyoSuite stage.

    axis: "elevation" (default): horizontal, perpendicular to the humerus (shoulder to elbow), i.e.
    the moment that lifts the arm against gravity in whatever plane it is elevated -- the Dewald
    lab's loading is the vertical force at the hand (Kalinowska et al. 2020), and the coupling
    holds with the arm swung 40 deg forward (Ellis et al. 2007). With the thorax's fixed
    anterior axis ("anterior", the earlier definition) the solver escaped the synergy by holding
    the arm high and to the side (decision.md 14). With the arm within 10 deg of vertical the
    plane is undefined and the anterior axis is used."""

    def __init__(self, m, gains, pose=REFERENCE_POSE, norm_pose=NORM_POSE, axis="elevation"):
        from myohemi.impairment.weakness import SHOULDER_BODIES
        self.m = m
        self.gains = dict(gains)
        unknown = set(self.gains) - set(TARGETS)
        if unknown:
            raise KeyError(f"unknown synergy target(s) {sorted(unknown)}; allowed: {TARGETS}")
        self.targets = target_muscles(m, pose=pose)
        self.F = _peak_force(m)
        bid = lambda n: mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_BODY, n)
        gh_bodies = {bid(n) for n in SHOULDER_BODIES} | {bid(n + "_r") for n in SHOULDER_BODIES}
        self.gh = [j for j in range(m.njnt) if m.jnt_bodyid[j] in gh_bodies and m.jnt_type[j] == mujoco.mjtJoint.mjJNT_HINGE]
        d = mujoco.MjData(m)
        d.qpos[:] = m.qpos0
        mujoco.mj_kinematics(m, d)
        scap = next(b for b in (bid("scapula"), bid("scapula_r")) if b >= 0)
        ant = d.xmat[scap].reshape(3, 3)[:, 0].copy()
        ant[2] = 0.0
        self.anterior = ant / np.linalg.norm(ant)              # as weakness.actions
        self.is_target = np.zeros(m.nu, bool)
        for ids in self.targets.values():
            self.is_target[ids] = True
        if axis not in ("elevation", "anterior"):
            raise ValueError(f"axis must be 'elevation' or 'anterior', not {axis!r}")
        self.axis = axis
        self.humerus, self.ulna = (next(b for b in (bid(n), bid(n + "_r")) if b >= 0) for n in ("humerus", "ulna"))
        d = mujoco.MjData(m)                                   # normalising maximum (as calibrate)
        d.qpos[:] = m.qpos0
        for j in range(m.njnt):
            n = mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_JOINT, j)
            if n in norm_pose:
                d.qpos[m.jnt_qposadr[j]] = np.radians(norm_pose[n])
        mujoco.mj_forward(m, d)
        self._sign = 1.0
        if axis == "elevation":                                # orient as -anterior (abduction +)
            self._sign = 1.0 if self.abduction_axis(d) @ -self.anterior > 0 else -1.0
        self.W = float(self.weights(d).sum())

    def abduction_axis(self, d):
        """Unit axis about which a positive moment abducts / elevates the arm at state d."""
        if self.axis == "anterior":
            return -self.anterior
        h = d.xpos[self.ulna] - d.xpos[self.humerus]
        ax = np.cross([0.0, 0.0, 1.0], h / np.linalg.norm(h))
        n = np.linalg.norm(ax)
        if n < np.sin(np.radians(10.0)):
            return -self.anterior
        return self._sign * ax / n

    def weights(self, d):
        m = self.m
        R = np.zeros((m.nu, m.nv))
        mujoco.mju_sparse2dense(R, d.actuator_moment, d.moment_rownnz, d.moment_rowadr, d.moment_colind)
        A = np.stack([d.xaxis[j] for j in self.gh], axis=1)
        torque = -R[:, [m.jnt_dofadr[j] for j in self.gh]] @ np.linalg.pinv(A)
        w = np.maximum(torque @ self.abduction_axis(d), 0.0) * self.F
        w[self.is_target] = 0.0
        w[w < 1e-9 * max(w.max(), 1e-300)] = 0.0
        return w

    def matrix(self, d):
        w = self.weights(d)
        C = np.zeros((self.m.nu, self.m.nu))
        if self.W <= 0:
            return C
        row = w / self.W
        for t, k in self.gains.items():
            if k:
                C[self.targets[t], :] += k * row
        return C
