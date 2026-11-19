"""
Shared form of the coupling impairments (co-contraction, flexor synergy).

Each is a MyoSuite ``ExcitationStage`` that adds drive to some muscles in
proportion to the command sent to others:

    u_out = clip(max(u + C u, floor), 0, 1)

``C`` is an (nu, nu) matrix, computed from the *input* command, so couplings do
not feed each other and their order inside one stage does not matter. The
subclasses only differ in how they build ``C`` (and which couplings they allow).
"""
from __future__ import annotations

import numpy as np

from myosuite.envs.muscle_stages import ExcitationStage


class LinearCoupling(ExcitationStage):
    """u_out = clip(max(u + C u, floor), 0, 1). Subclasses set ``C`` and ``floor``."""

    name = "linear_coupling"
    order = None

    def __init__(self, C, floor=None):
        self.C = np.asarray(C, dtype=float)
        self.floor = np.zeros(len(self.C)) if floor is None else np.asarray(floor, dtype=float)

    def reset(self, env_ids=None):
        pass                                   # stateless

    def __call__(self, u, xp=np):
        C = xp.asarray(self.C, dtype=u.dtype)
        v = u + u @ C.T                        # works for (nu,) and (n_envs, nu)
        v = xp.maximum(v, xp.asarray(self.floor, dtype=u.dtype))
        return xp.clip(v, 0.0, 1.0)
