"""Saturating flexor synergy in the posture solver (Posture(synergy_mode="saturating")) and the
linear default left untouched."""
import unittest

import numpy as np

from myohemi.controller import drinking as D
from myohemi.controller.effort import effort_weights
from myohemi.controller.posture import Posture
from myohemi.models.seated import seated_model

X = np.radians([5, 2, 3, 60, 50, 10, 90, 20])          # trunk (3), arm (5), as in test_posture
GAINS = D.DEFICITS["stroke"]["synergy"]
# Computed with the code before synergy_mode existed (commit 0bf2cd8), OMP_NUM_THREADS=1:
# cost and sum of activations at X, cost_and_grad's J and sum of the gradient, sum of the drive.
HEAD_REF = (6.225209105715839, 4.058884732715838, 6.226875615791408, 20.18911622690686, 7.191657766897422)


class TestSynergyMode(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = seated_model(glass_mass=0.25)
        cls.C = D.coupling_matrix_for(cls.m, D.DEFICITS["stroke"]["cocontraction"])
        cls.W = effort_weights(cls.m, "pcsa", D.TRUNK_FACTOR_FROZEN)

    def _P(self, **kw):
        return Posture(self.m, w=D.W_FROZEN, weights=self.W, coupling=self.C, **kw)

    def test_linear_default_unchanged(self):
        P = self._P(synergy=GAINS)
        a, cost, res, lam = P.activations(X)
        J, g, _ = P.cost_and_grad(X)
        got = (cost, float(a.sum()), J, float(g.sum()), float(P.drive(a, X).sum()))
        np.testing.assert_allclose(got, HEAD_REF, rtol=1e-12, atol=0)
        Pl = self._P(synergy=GAINS, synergy_mode="linear")
        al, costl, _, _ = Pl.activations(X)
        self.assertEqual(costl, cost)
        np.testing.assert_array_equal(al, a)

    def test_saturated_equals_constant_drive(self):
        """e >> e_s: the drive is g on every target, the same as a direct constant-drive solve
        (synergy_saturation_bound.ConstantDrive's computation) with K = g."""
        g = 0.2
        P = self._P(synergy=GAINS, synergy_mode="saturating", synergy_params={"g": g, "e_s": 0.02})
        a, cost, res, _ = P.activations(X)
        self.assertTrue(P.sat["converged"] and P.sat["saturated"])
        self.assertGreater(P.sat["effort"], 5 * 0.02)
        self.assertEqual(P.sat["K"], g)
        self.assertEqual(int(P.kind.sum()), 17)                 # synergy targets (decision.md 14)
        P0 = self._P()                                          # no synergy: co-contraction only
        A, c = P0.statics(X)
        a0, cost0, res0, _ = P0._inner(A, c - A @ (g * P.kind))
        np.testing.assert_allclose(a, a0, rtol=0, atol=1e-12)
        self.assertAlmostEqual(cost, cost0, places=12)
        np.testing.assert_allclose(P.drive(a, X), P0.Mc @ (a0 + g * P.kind), atol=1e-12)
        self.assertAlmostEqual(P.synergy_effort(a, X), P.sat["effort"], places=12)

    def test_saturated_gradient_exact(self):
        P = self._P(synergy=GAINS, synergy_mode="saturating", synergy_params={"g": 0.2, "e_s": 0.02})
        _, gr, _ = P.cost_and_grad(X)
        f = lambda v: P.activations(v)[1] + P.passive_load_cost(v)
        fd = np.array([(f(X + e * 1e-5) - f(X - e * 1e-5)) / 2e-5 for e in np.eye(len(X))])
        np.testing.assert_allclose(gr, fd, atol=0.02)

    def test_fixed_point_below_saturation(self):
        g, es = 0.6, 2.0
        P = self._P(synergy=GAINS, synergy_mode="saturating", synergy_params={"g": g, "e_s": es})
        a, *_ = P.activations(X)
        s = P.sat
        self.assertTrue(s["converged"])
        self.assertFalse(s["saturated"])
        self.assertLess(abs(s["K"] - g * s["effort"] / es), 1e-6)
        self.assertGreater(s["K"], 0.0)
        self.assertAlmostEqual(P.synergy_effort(a, X), s["effort"], places=12)

    def test_effort_reported_linear(self):
        """Linear mode: synergy_effort = the effort row PostureSynergy applies (its matrix / gain)."""
        P = self._P(synergy=GAINS)
        a, *_ = P.activations(X)
        e = P.synergy_effort(a, X)
        P.set(X)
        import mujoco
        mujoco.mj_forward(self.m, P.d)
        Cs = P.synergy.matrix(P.d)[np.ix_(P.act, P.act)]
        t = list(P.act).index(P.synergy.targets["elbow_flexor"][0])
        self.assertAlmostEqual(Cs[t] @ a / GAINS["elbow_flexor"], e, places=12)
        self.assertTrue(np.isnan(self._P().synergy_effort(a, X)))

    def test_validation(self):
        with self.assertRaises(ValueError):
            self._P(synergy_mode="saturating")                  # no target groups
        with self.assertRaises(ValueError):
            self._P(synergy=GAINS, synergy_params={"g": 0.5})    # params need the saturating mode
        with self.assertRaises(ValueError):
            self._P(synergy=GAINS, synergy_mode="cubic")
        with self.assertRaises(ValueError):
            self._P(synergy=GAINS, synergy_mode="saturating", synergy_params={"g": 0.5, "e_s": 0.0})


if __name__ == "__main__":
    unittest.main()
