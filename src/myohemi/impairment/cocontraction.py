"""
Co-contraction, the second Phase-1 impairment: abnormal antagonist activity.

After stroke, driving a muscle group also drives its antagonist (excess
co-activation), and some antagonists stay active at rest. Two parts, both in one
MyoSuite ``ExcitationStage`` so it can be inserted into a MyoSuite env's
excitation pipeline unchanged (as ``weakness.ActivationCeiling`` is):

* **coupling** ``gains={(agonist, antagonist): k}``: every muscle of the antagonist
  group receives ``k`` times the mean excitation of the agonist group, added to
  its own command. Directional: (elbow_flexor, elbow_extensor) means flexor drive
  recruits the extensors, not the reverse. Computed from the *input* command, so
  pairs do not feed each other and the order of pairs does not matter.
* **floor** ``floor={group: f}``: a tonic minimum excitation.

Output is clipped to [0, 1]. Antagonist pairs are not chosen by hand: they are the
opposite directions of the same joint action defined for the muscle groups in
``weakness`` (shoulder flexor/extensor, abductor/adductor, internal/external
rotator; elbow, forearm and wrist hinge directions). The coupling is a matrix, so
the same stage form can later carry cross-joint couplings (flexor synergy).

Stage order matters when combined with ``ActivationCeiling``: installed after this
stage, the ceiling also caps the co-activated drive. That is a modelling choice to
make explicitly, not a default.
"""
from __future__ import annotations

import mujoco
import numpy as np

from myohemi.impairment.coupling import LinearCoupling
from myohemi.impairment.weakness import ACTIONS, SHOULDER_GROUPS, muscle_groups

ANTAGONIST_PAIRS = tuple(SHOULDER_GROUPS) + tuple((same, opp) for _, same, opp in ACTIONS.values())


def antagonist_of(group):
    for a, b in ANTAGONIST_PAIRS:
        if group == a:
            return b
        if group == b:
            return a
    return None


def coupling_matrix(m, gains, groups=None):
    """(nu, nu) C with u_out = u + C u for the given {(agonist, antagonist): k}."""
    groups = groups or muscle_groups(m)[0]
    C = np.zeros((m.nu, m.nu))
    for (ag, an), k in gains.items():
        for g in (ag, an):
            if g not in groups:
                raise KeyError(f"unknown muscle group {g!r}; known: {sorted(groups)}")
        if antagonist_of(ag) != an:
            raise ValueError(f"{an!r} is not the antagonist of {ag!r} (pairs: {ANTAGONIST_PAIRS})")
        if k < 0:
            raise ValueError(f"gain for {(ag, an)} must be >= 0, got {k}")
        src, dst = groups[ag], groups[an]
        C[np.ix_(dst, src)] += k / len(src)
    return C


def floor_vector(m, floor, groups=None):
    groups = groups or muscle_groups(m)[0]
    f = np.zeros(m.nu)
    for g, v in floor.items():
        if g not in groups:
            raise KeyError(f"unknown muscle group {g!r}; known: {sorted(groups)}")
        if not 0.0 <= v <= 1.0:
            raise ValueError(f"floor for {g} must be in [0, 1], got {v}")
        f[groups[g]] = v
    return f


class CoContraction(LinearCoupling):
    """Antagonist co-activation proportional to agonist drive, plus a tonic floor."""

    name = "hemiparetic_cocontraction"
    order = 70          # after the flexor synergy (60): responds to the total drive (decision.md 14)

    def __init__(self, m, gains=None, floor=None, groups=None):
        groups = groups or muscle_groups(m)[0]
        super().__init__(coupling_matrix(m, gains or {}, groups), floor_vector(m, floor or {}, groups))


# ---------------------------------------------------------------- grip -> wrist co-contraction
# (decision.md 14, user decision 2026-11-30.) While gripping, the long finger flexors also flex the
# wrist, and the wrist extensors co-activate to hold it; the wrist flexors co-activate with the
# extensors. In the MHH EMG (task 12, healthy medians): ECU 2.10 x FDS; FCR 0.54 x ECU, FCU 0.33 x
# ECU; no stroke-healthy difference in any of them (p 0.44-0.86), so this is normal coupling in both
# groups. Groups by anatomy, by name: muscle_groups labels each muscle by its largest action, which
# files ECU under ulnar deviation, ECRL under radial deviation and the finger muscles under the wrist.
FINGER_FLEXORS = ("FDS2", "FDS3", "FDS4", "FDS5", "FDP2", "FDP3", "FDP4", "FDP5")
WRIST_EXTENSORS = ("ECRL", "ECRB", "ECU")         # only ECU is recorded; the radial extensors follow it
WRIST_FLEXOR_TARGETS = ("FCR", "FCU")
GRIP_WRIST_KEYS = ("wrist_extensor",) + WRIST_FLEXOR_TARGETS


def grip_wrist_matrix(m, gains):
    """(nu, nu) C with u_out = u + C u: the chain finger flexors -> wrist extensors (gain
    gains["wrist_extensor"], per unit mean finger-flexor command) -> each wrist flexor (gains["FCR"],
    gains["FCU"], per unit mean wrist-extensor drive, the coupled part included):
    I + C = (I + C2)(I + C1)."""
    unknown = set(gains) - set(GRIP_WRIST_KEYS)
    if unknown:
        raise KeyError(f"unknown grip-wrist gain(s) {sorted(unknown)}; allowed: {GRIP_WRIST_KEYS}")
    for k, v in gains.items():
        if v < 0:
            raise ValueError(f"gain for {k} must be >= 0, got {v}")
    ids = lambda names: [mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_ACTUATOR, n) for n in names]
    ff, we = ids(FINGER_FLEXORS), ids(WRIST_EXTENSORS)
    if min(ff + we) < 0:
        raise KeyError("model lacks a finger flexor or wrist extensor named in cocontraction")
    C1, C2 = np.zeros((m.nu, m.nu)), np.zeros((m.nu, m.nu))
    C1[np.ix_(we, ff)] = gains.get("wrist_extensor", 0.0) / len(ff)
    for t in WRIST_FLEXOR_TARGETS:
        C2[np.ix_(ids([t]), we)] = gains.get(t, 0.0) / len(we)
    I = np.eye(m.nu)
    return (I + C2) @ (I + C1) - I


class GripWristCoupling(LinearCoupling):
    """Grip -> wrist extensor -> wrist flexor co-activation (MyoSuite ExcitationStage)."""

    name = "grip_wrist_cocontraction"
    order = 75          # after the elbow co-contraction (70)

    def __init__(self, m, gains=None):
        super().__init__(grip_wrist_matrix(m, gains or {}))
