"""Review R3 sensitivity options of the posture solver (decision.md 18); defaults are the core model."""
import unittest

import mujoco
import numpy as np
from scipy.optimize import minimize

from myohemi.controller.posture import A_MAX, Posture
from myohemi.models.seated import seated_model

SYN = {"elbow_flexor": 0.891, "forearm_supinator": 0.891, "wrist_flexor": 0.891}
X = np.radians([5, 2, 3, 60, 50, 10, 90, 20])          # a generic posture (as test_posture)


def fd_grad(P, x, h=1e-5):
    f = lambda v: P.activations(v)[1] + P.passive_load_cost(v)
    return np.array([(f(x + e * h) - f(x - e * h)) / (2 * h) for e in np.eye(len(x))])


class TestEnvelopeWithPostureSynergy(unittest.TestCase):
    """T3(5): the envelope gradient with the posture-dependent synergy (statics differentiated, the
    synergy matrix recomputed at each perturbed posture) matches central differences of J*."""

    @classmethod
    def setUpClass(cls):
        from myohemi.impairment.cocontraction import coupling_matrix
        cls.m = seated_model(glass_mass=0.25)
        cls.C = coupling_matrix(cls.m, {("elbow_flexor", "elbow_extensor"): 0.25})

    def check(self, **kw):
        P = Posture(self.m, w=0.3, coupling=self.C, synergy=SYN, **kw)
        P.statics(X)
        self.assertGreater(np.abs(P.Mc - P.Mc0).max(), 1e-3)            # the synergy is active here
        _, g, _ = P.cost_and_grad(X)
        np.testing.assert_allclose(g, fd_grad(P, X), atol=0.02, rtol=1e-3)

    def test_elevation_axis(self):
        self.check()

    def test_anterior_axis(self):
        self.check(synergy_axis="anterior")

    def test_synergy_effort_is_posture_dependent(self):
        P = Posture(self.m, w=0.3, coupling=self.C, synergy=SYN)
        P.statics(X)
        M1 = P.Mc.copy()
        P.statics(X + np.radians([0, 0, 0, 10, 10, 0, 0, 0]))
        self.assertGreater(np.abs(P.Mc - M1).max(), 1e-6)


class TestDefaultsIdentical(unittest.TestCase):
    def test_explicit_defaults_bit_identical(self):
        m = seated_model(glass_mass=0.25)
        a0 = Posture(m, w=0.3, synergy=SYN).activations(X)
        a1 = Posture(m, w=0.3, synergy=SYN, synergy_axis="elevation", reserve="core", passive_cost="quadratic",
                     moment_arm_scale=None).activations(X)
        self.assertEqual(a0[1], a1[1])
        np.testing.assert_array_equal(a0[0], a1[0])

    def test_unit_moment_arm_scale_is_identity(self):
        m = seated_model(glass_mass=0.25)
        A0, c0 = Posture(m, w=0.3).statics(X)
        A1, c1 = Posture(m, w=0.3, moment_arm_scale={("TRIlong", "shoulder_rot"): 1.0}).statics(X)
        np.testing.assert_array_equal(A0, A1)
        np.testing.assert_array_equal(c0, c1)


class TestMomentArmScale(unittest.TestCase):
    def test_passive_moment_is_moment_arm_times_force(self):
        # the tau0 correction assumes qfrc_actuator = R^T F at zero activation (no joint actuator limits)
        m = seated_model(glass_mass=0.25)
        P = Posture(m, w=0.3)
        P.statics(X)
        d = mujoco.MjData(m)
        d.qpos[:] = P.d.qpos
        mujoco.mj_forward(m, d)
        R = np.zeros((m.nu, m.nv))
        mujoco.mju_sparse2dense(R, d.actuator_moment, d.moment_rownnz, d.moment_rowadr, d.moment_colind)
        np.testing.assert_allclose(d.qfrc_actuator, R.T @ d.actuator_force, atol=1e-9)

    def test_scaled_column(self):
        m = seated_model(glass_mass=0.25)
        rho = 0.26
        P0, P1 = Posture(m, w=0.3), Posture(m, w=0.3, moment_arm_scale={("TRIlong", "shoulder_rot"): rho})
        A0, c0 = P0.statics(X)
        A1, c1 = P1.statics(X)
        i = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_ACTUATOR, "TRIlong")
        k = list(P0.act).index(i)
        others = [j for j in range(A0.shape[1]) if j != k]
        np.testing.assert_array_equal(A0[:, others], A1[:, others])     # other muscles untouched
        self.assertFalse(np.allclose(A0[:, k], A1[:, k]))
        self.assertFalse(np.allclose(c0, c1))                           # passive moment rescaled


class TestReserveVariants(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = seated_model(glass_mass=0.25)

    def check_primal(self, reserve):
        P = Posture(self.m, w=0.3, reserve=reserve)
        A, c = P.statics(X)
        a, cost, res, _ = P.activations(X, (A, c))
        self.assertLess(res, 1e-5)
        r = minimize(lambda v: (P.cost_of(v), P.c * P._df(v)), np.full(A.shape[1], 0.05), jac=True,
                     method="SLSQP", constraints=[{"type": "eq", "fun": lambda v: A @ v - c, "jac": lambda v: A}],
                     bounds=[(0, A_MAX - 1e-3)] * A.shape[1], options={"maxiter": 2000, "ftol": 1e-13})
        self.assertTrue(r.success, r.message)
        self.assertAlmostEqual(cost, P.cost_of(r.x), places=4)

    def test_zero_slope_matches_primal(self):
        self.check_primal("zero_slope")

    def test_smooth_matches_primal(self):
        self.check_primal("smooth")

    def test_zero_slope_at_rest(self):
        for reserve in ("zero_slope", "smooth"):
            P = Posture(self.m, w=0.3, reserve=reserve)
            self.assertAlmostEqual(float(P._df(np.array([0.0]))[0]), 0.0)
            self.assertAlmostEqual(float(P._f(np.array([0.0]))[0]), 0.0)
        P = Posture(self.m, w=0.3)
        u = np.linspace(0.01, 0.9, 7)
        np.testing.assert_allclose(P._f(u), u ** 2 + 0.3 * u / (1 - u))
        h = 1e-7
        for reserve in ("core", "zero_slope", "smooth"):
            P = Posture(self.m, w=0.3, reserve=reserve)
            np.testing.assert_allclose(P._df(u), (P._f(u + h) - P._f(u - h)) / (2 * h), rtol=1e-5)

    def test_passive_priced_like_active(self):
        P = Posture(self.m, w=0.3, passive_cost="active")
        q = np.array([X[i] for i in P.passive_ind])
        tau = P.passive_torques(q)
        J = 0.0
        for t, act in zip(tau, P._pas_act):
            if t:
                c, tmax = act[1 if t > 0 else -1]
                u = abs(t) / tmax
                J += c * (u ** 2 + 0.3 * u / (1 - u))
        self.assertAlmostEqual(P.passive_load_cost(X), J, places=12)
        self.assertGreater(P.passive_load_cost(X), Posture(self.m, w=0.3).passive_load_cost(X))


if __name__ == "__main__":
    unittest.main()
