"""Per-muscle weakness fitted to McCrea et al. 2003 (decision.md 12)."""
import unittest

import mujoco
import numpy as np

from myohemi.impairment.strength import MCCREA_RATIOS, apply_strength, capacity_matrix, fit_strength
from myohemi.models.seated import seated_model


class TestStrengthFit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = seated_model()
        cls.f, cls.achieved = fit_strength(cls.m)

    def test_reproduces_measured_ratios(self):
        for k, r in MCCREA_RATIOS.items():
            self.assertAlmostEqual(self.achieved[k], r, places=3, msg=k)

    def test_factors_bounded(self):
        self.assertTrue(np.all(self.f >= 0) and np.all(self.f <= 1))

    def test_applied_model_has_the_ratios(self):
        # recompute the capacities on a weakened copy: the fit must hold in the model itself
        weak = seated_model()
        apply_strength(weak, self.f)
        P0, P1 = capacity_matrix(self.m), capacity_matrix(weak)
        for k, r in MCCREA_RATIOS.items():
            self.assertAlmostEqual(P1[k].sum() / P0[k].sum(), r, places=3, msg=k)

    def test_passive_force_unchanged(self):
        weak = seated_model()
        apply_strength(weak, self.f)
        mus = np.where(self.m.actuator_dyntype == mujoco.mjtDyn.mjDYN_MUSCLE)[0]
        np.testing.assert_array_equal(weak.actuator_biasprm[mus], self.m.actuator_biasprm[mus])


if __name__ == "__main__":
    unittest.main()
