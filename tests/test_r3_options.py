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


class TestEffortOnDrive(unittest.TestCase):
    """Tier 2 (4): effort charged on the received activation a = Mc u, u >= 0 kept."""

    @classmethod
    def setUpClass(cls):
        from myohemi.impairment.cocontraction import coupling_matrix
        cls.m = seated_model(glass_mass=0.25)
        cls.C = coupling_matrix(cls.m, {("elbow_flexor", "elbow_extensor"): 0.25})

    def posture(self, effort_on):
        return Posture(self.m, w=0.3, coupling=self.C, synergy=SYN, effort_on=effort_on)

    def test_equilibrium_and_bounds(self):
        P = self.posture("drive")
        u, cost, res, _ = P.activations(X)
        self.assertLess(res, 1e-4)        # the reserve slack's optimum (RHO finite): 1.2e-5 N m here
        a = P.drive(u)
        self.assertTrue(np.all(u >= 0) and np.all(a < 1))
        self.assertAlmostEqual(cost, P.cost_of(a), places=4)       # charged on the drive (+ slack cost)

    def test_matches_primal_solver(self):
        P = self.posture("drive")
        A0, c0 = P.statics(X)
        u, cost, _, _ = P.activations(X, (A0, c0))
        Mi = np.linalg.inv(P.Mc)
        Ad, c0 = A0 @ Mi, c0.copy()
        sc = 1.0 / np.linalg.norm(Ad, axis=1)            # row scaling, as the dual (SLSQP fails without)
        Ad, c0 = Ad * sc[:, None], c0 * sc
        r = minimize(lambda v: (P.cost_of(v), P.c * P._df(v)), np.full(Ad.shape[1], 0.05), jac=True, method="SLSQP",
                     constraints=[{"type": "eq", "fun": lambda v: Ad @ v - c0, "jac": lambda v: Ad},
                                  {"type": "ineq", "fun": lambda v: Mi @ v, "jac": lambda v: Mi}],
                     bounds=[(0, A_MAX - 1e-3)] * Ad.shape[1], options={"maxiter": 3000, "ftol": 1e-13})
        self.assertTrue(r.success, r.message)
        self.assertAlmostEqual(cost, P.cost_of(r.x), places=4)   # differs by the slack's saving only

    def test_costs_more_than_on_the_command(self):
        self.assertGreater(self.posture("drive").activations(X)[1], self.posture("command").activations(X)[1])

    def test_envelope_gradient(self):
        P = self.posture("drive")
        _, g, _ = P.cost_and_grad(X)
        np.testing.assert_allclose(g, fd_grad(P, X), atol=0.02, rtol=1e-3)


class TestForceScaling(unittest.TestCase):
    def test_s2_by_segment(self):
        from myohemi.controller.drinking import scale_forces_s2
        m0, m = seated_model(1.0, 1.0), seated_model(1.0, 1.0)
        used = scale_forces_s2(m, 1.1, 0.9)
        ids = {n: mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_ACTUATOR, n) for n in ("DELT2", "BIClong", "TRIlong", "PECM1")}
        self.assertEqual(used["DELT2"], 1.1)
        self.assertEqual(used["PECM1"], 1.1)
        self.assertEqual(used["BIClong"], 0.9)
        self.assertEqual(used["TRIlong"], 0.9)
        for n, i in ids.items():
            s = used[n]
            self.assertAlmostEqual(m.actuator_gainprm[i, 2], m0.actuator_gainprm[i, 2] * s ** 2)
            self.assertAlmostEqual(m.actuator_biasprm[i, 2], m0.actuator_biasprm[i, 2] * s ** 2)


class TestSpecificationCurveFactors(unittest.TestCase):
    """The factor effects pair only grid specifications: the one-off neck +10 deg / rim 50 mm
    specification must not be paired with (or duplicate) the grid's neck +10 deg one."""

    def test_rim_one_off_excluded(self):
        import pandas as pd
        from myohemi.analysis import specification_curve as sc
        base = dict(sc.CORE)
        rows = [dict(base), dict(base, neck=10.0), dict(base, neck=10.0, rim=50.0), dict(base, drink="wrist", rim="-")]
        for r, v in zip(rows, (-7.0, -5.0, -99.0, -88.0)):
            r.update({f"diff_{k}": v for k in sc.PRIMARY})
        E = sc.factor_effects(pd.DataFrame(rows))
        self.assertEqual(len(E), 1)
        e = E.iloc[0]
        self.assertEqual((e.factor, float(e.level), e.n_pairs), ("neck", 10.0, 1))
        self.assertAlmostEqual(e.mean_change_shoulder_elv, 2.0)
