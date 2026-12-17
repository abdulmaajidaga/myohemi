"""Received drive <= 1 (Posture(drive_cap=True), decision.md 16)."""
import unittest

import numpy as np

from myohemi.analysis import bench_validation_ellis2017 as V
from myohemi.bench.assist import GravitySupport
from myohemi.controller import drinking as D
from myohemi.controller.effort import effort_weights
from myohemi.models.seated import TRUNK_JOINTS

FREE = ("shoulder_rot", "elbow_flexion", "elv_angle")


class DriveCap(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m, P0, cls.x, _ = V.build(110, "held", "linear")
        cls.names = P0.names

    def posture(self, cap, support, free=()):
        return V.FixedPosture(self.m, w=D.W_FROZEN, free_wrist=True,
                              weights=effort_weights(self.m, "pcsa", D.TRUNK_FACTOR_FROZEN),
                              fixed={n: self.x[i] for i, n in enumerate(self.names) if n not in free},
                              coupling=D.coupling_matrix_for(self.m, V.CC), synergy=V.SYN, drop=TRUNK_JOINTS,
                              drive_cap=cap, assist=GravitySupport(support, ("shoulder_elv",)))

    def test_inactive_cap_is_identical(self):
        # full support: uncapped drive < 1, so the capped problem has the same optimum, bit for bit
        r0 = self.posture(False, 1.0).activations(self.x)
        r1 = self.posture(True, 1.0).activations(self.x)
        self.assertEqual(r0[1], r1[1])
        np.testing.assert_array_equal(r0[0], r1[0])

    def test_cap_enforced(self):
        # no support: uncapped drive 1.44 (synergy + co-contraction); capped: <= 1, at higher cost
        P0, P1 = self.posture(False, 0.0), self.posture(True, 0.0)
        a0, c0, _, _ = P0.activations(self.x)
        a1, c1, _, _ = P1.activations(self.x)
        nm = len(P1.muscles)
        self.assertGreater(P0.drive(a0, self.x)[:nm].max(), 1.2)
        self.assertLessEqual(P1.drive(a1, self.x)[:nm].max(), 1.0 + P1.CAP_TOL)
        self.assertGreater(c1, c0)
        self.assertTrue(P1.cap_info["cap_ok"])
        self.assertGreater(P1.cap_info["active"], 0)

    def test_gradient_with_active_cap(self):
        P = self.posture(True, 0.4, FREE)
        J, g, _ = P.cost_and_grad(self.x)
        self.assertGreater(P.cap_info["active"], 0)
        for n in FREE:
            k, h = P.names.index(n), 1e-5
            xp, xm = self.x.copy(), self.x.copy()
            xp[k] += h
            xm[k] -= h
            fd = (P.cost_and_grad(xp)[0] - P.cost_and_grad(xm)[0]) / (2 * h)
            self.assertLess(abs(g[k] - fd) / abs(fd), 1e-4, n)

    def test_not_implemented_for_saturating(self):
        with self.assertRaises(NotImplementedError):
            V.FixedPosture(self.m, synergy=V.SYN, synergy_mode="saturating", drive_cap=True)


if __name__ == "__main__":
    unittest.main()
