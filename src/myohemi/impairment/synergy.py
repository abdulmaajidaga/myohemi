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

import numpy as np

from myosuite.core.muscle_conditions import _peak_force

from myohemi.impairment.coupling import LinearCoupling
from myohemi.impairment.weakness import actions, muscle_groups

# Ellis et al. 2007 position 4: shoulder 20° abduction in the frontal plane
# (MyoArm elv_angle 0 = frontal plane, checked), neutral rotation, elbow 90°.
REFERENCE_POSE = {"elv_angle": 0, "shoulder_elv": 20, "elbow_flexion": 90}
TARGETS = ("elbow_flexor", "forearm_supinator", "wrist_flexor", "shoulder_external_rotator")
DEFAULT_OFF = ("shoulder_external_rotator",)


def target_muscles(m, groups=None, pose=REFERENCE_POSE):
    """{target: [actuator ids]}. Distal targets from muscle_groups; external rotators by action at `pose`."""
    groups = groups or muscle_groups(m)[0]
    A = actions(m, [pose])
    sh = np.stack([A["flex"], A["abd"], A["introt"]], axis=1)
    er = [i for i in range(m.nu)
          if np.argmax(np.abs(sh[i])) == 2 and sh[i, 2] < 0 and abs(sh[i, 2]) > 1e-3]
    out = {t: list(groups.get(t, [])) for t in TARGETS if t != "shoulder_external_rotator"}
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
