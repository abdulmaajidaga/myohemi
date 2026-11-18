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

import numpy as np

from myosuite.envs.muscle_stages import ExcitationStage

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


class CoContraction(ExcitationStage):
    """Antagonist co-activation proportional to agonist drive, plus a tonic floor."""

    name = "hemiparetic_cocontraction"
    order = None

    def __init__(self, m, gains=None, floor=None, groups=None):
        groups = groups or muscle_groups(m)[0]
        self.C = coupling_matrix(m, gains or {}, groups)
        self.floor = floor_vector(m, floor or {}, groups)

    def reset(self, env_ids=None):
        pass                                   # stateless

    def __call__(self, u, xp=np):
        C = xp.asarray(self.C, dtype=u.dtype)
        v = u + u @ C.T                        # works for (nu,) and (n_envs, nu)
        v = xp.maximum(v, xp.asarray(self.floor, dtype=u.dtype))
        return xp.clip(v, 0.0, 1.0)
