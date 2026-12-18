"""Posture prediction (controller step 3, decision.md 11).

The trunk-compensation check takes ~30 s and runs only with MYOHEMI_SLOW=1.
"""
import os
import unittest

import mujoco
import numpy as np
from scipy.optimize import minimize

from myohemi.controller.posture import A_MAX, INDEPENDENT, Posture
from myohemi.models.seated import seated_model

SHOULDER = ("DELT1", "DELT2", "DELT3", "SUPSP", "INFSP", "SUBSC", "TMIN", "TMAJ",
            "PECM1", "PECM2", "PECM3", "LAT1", "LAT2", "LAT3", "CORB")


class TestInner(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.P = Posture(seated_model(glass_mass=0.3), w=1.0)
        cls.x = np.radians([5, 2, 3, 60, 50, 10, 90, 20])

    def test_equilibrium_and_bounds(self):
        a, cost, res, _ = self.P.activations(self.x)
        self.assertLess(res, 1e-5)
        self.assertTrue(np.all(a >= 0) and np.all(a < 1))

    def test_matches_primal_solver(self):
        P = self.P
        A, c = P.statics(self.x)
        a, cost, _, _ = P.activations(self.x, (A, c))
        r = minimize(lambda v: (P.cost_of(v), 2 * v + P.w / (1 - v) ** 2), np.full(A.shape[1], 0.05), jac=True,
                     method="SLSQP", constraints=[{"type": "eq", "fun": lambda v: A @ v - c, "jac": lambda v: A}],
                     bounds=[(0, A_MAX - 1e-3)] * A.shape[1], options={"maxiter": 1000, "ftol": 1e-12})
        self.assertTrue(r.success)
        self.assertAlmostEqual(cost, P.cost_of(r.x), places=5)

    def test_envelope_gradient(self):
        P, x = self.P, self.x
        _, g, _ = P.cost_and_grad(x)
        fd = np.array([(P.activations(x + e * 1e-5)[1] - P.activations(x - e * 1e-5)[1]) / 2e-5 for e in np.eye(len(x))])
        np.testing.assert_allclose(g, fd, atol=0.02)

    def test_heavier_glass_costs_more(self):
        costs = [Posture(seated_model(glass_mass=g), w=1.0).activations(self.x)[1] for g in (0.0, 0.3, 1.0)]
        self.assertTrue(costs[0] < costs[1] < costs[2], costs)


class TestNeck(unittest.TestCase):
    """The neck hinge as an independent coordinate (decision.md 13)."""

    @classmethod
    def setUpClass(cls):
        from myohemi.controller.effort import effort_weights
        m = seated_model(glass_mass=0.3, neck=True)
        cls.P = Posture(m, w=1.0, weights=effort_weights(m))
        cls.x = np.radians([5, 2, 3, 60, 50, 10, 90, 20, 15])

    def test_neck_is_independent_and_balanced(self):
        self.assertEqual(self.P.names[-1], "neck_flexion")
        a, _, res, _ = self.P.activations(self.x)
        self.assertLess(res, 1e-5)
        k = list(self.P.act).index(mujoco.mj_name2id(self.P.m, mujoco.mjtObj.mjOBJ_ACTUATOR, "neck_extensor"))
        self.assertGreater(a[k], 0.0)                 # head bowed 15 deg: extensors hold it

    def test_envelope_gradient_with_passive_neck(self):
        P, x = self.P, self.x
        _, g, _ = P.cost_and_grad(x)
        f = lambda v: P.activations(v)[1] + P.passive_load_cost(v)
        fd = np.array([(f(x + e * 1e-5) - f(x - e * 1e-5)) / 2e-5 for e in np.eye(len(x))])
        np.testing.assert_allclose(g, fd, atol=0.02)


class TestCoupling(unittest.TestCase):
    """Coupling impairments in the statics (decision.md 14): command u, muscles receive u + C u."""

    @classmethod
    def setUpClass(cls):
        from myohemi.impairment.cocontraction import coupling_matrix
        m = seated_model(glass_mass=0.3)
        cls.C = coupling_matrix(m, {("elbow_flexor", "elbow_extensor"): 0.4})
        cls.P = Posture(m, w=1.0, coupling=cls.C)
        cls.P0 = Posture(m, w=1.0)
        cls.x = np.radians([5, 2, 3, 60, 50, 10, 90, 20])

    def test_equilibrium_holds_with_the_coupled_drive(self):
        u, _, res, _ = self.P.activations(self.x)
        self.assertLess(res, 1e-5)
        A, c = self.P0.statics(self.x)                 # uncoupled statics, per unit of activation
        np.testing.assert_allclose(A @ self.P.drive(u), c, atol=1e-4)

    def test_extensors_receive_the_coupled_drive(self):
        u, _, _, _ = self.P.activations(self.x)
        a = self.P.drive(u)
        ext = [k for k, i in enumerate(self.P.act) if self.C[i].any()]
        self.assertTrue(ext)
        self.assertTrue(np.all(a[ext] >= u[ext] - 1e-12))

    def test_coupling_costs_effort(self):
        self.assertGreater(self.P.activations(self.x)[1], self.P0.activations(self.x)[1])

    def test_stages_chained_synergy_then_cocontraction(self):
        from myohemi.impairment.cocontraction import CoContraction
        from myohemi.impairment.synergy import FlexorSynergy
        self.assertLess(FlexorSynergy.order, CoContraction.order)   # MyoSuite runs lower orders first
        m = self.P.m
        P = Posture(m, w=1.0, coupling=self.C, synergy={"elbow_flexor": 0.5})
        A, _ = P.statics(self.x)
        u = np.zeros(len(P.act))
        u[[k for k, i in enumerate(P.act) if P.synergy.weights(P.d)[i] > 0]] = 0.5  # abductors only
        Csyn = P.synergy.matrix(P.d)[np.ix_(P.act, P.act)]
        Ccc = self.C[np.ix_(P.act, P.act)]
        v = u + Csyn @ u
        np.testing.assert_allclose(P.drive(u), v + Ccc @ v, atol=1e-12)
        ext = [k for k, i in enumerate(P.act) if self.C[i].any()]
        self.assertGreater(P.drive(u)[ext].min(), 0.0)              # extensors follow the synergy drive

    def test_envelope_gradient_with_coupling(self):
        P, x = self.P, self.x
        _, g, _ = P.cost_and_grad(x)
        f = lambda v: P.activations(v)[1] + P.passive_load_cost(v)
        fd = np.array([(f(x + e * 1e-5) - f(x - e * 1e-5)) / 2e-5 for e in np.eye(len(x))])
        np.testing.assert_allclose(g, fd, atol=0.02)


class TestSolve(unittest.TestCase):
    def test_reaches_target_in_equilibrium_and_beats_reference(self):
        P = Posture(seated_model(glass_mass=0.3), w=1.0)
        x_ref = np.radians([0, 0, 0, 70, 60, 0, 100, 0])
        target = P.wrist(x_ref)
        r = P.solve(target, np.radians([0, 0, 0, 45, 30, 0, 60, 0]))
        self.assertTrue(r["ok"], r["message"])
        self.assertLess(r["wrist_error_mm"], 0.5)
        self.assertLessEqual(r["cost"], P.activations(x_ref)[1] + 1e-6)

    def test_upright_grip_with_free_wrist(self):
        # Task constraint: grip line (index to little-finger MCP) vertical, index on top.
        P = Posture(seated_model(glass_mass=0.3), w=1.0, free_wrist=True)
        self.assertIn("flexion", P.names)
        target = P.wrist(np.radians([0, 0, 0, 70, 60, 0, 100, 0, 0, 0]))
        r = P.solve(target, np.radians([0, 0, 0, 45, 30, 0, 60, 0, 0, 0]), upright=True)
        self.assertTrue(r["ok"], r["message"])
        self.assertLess(r["grip_tilt_deg"], 1.0)
        self.assertLess(r["equilibrium_residual"], 1e-3)          # wrist joints balanced by muscles too

    def test_grip_axis_jacobian(self):
        P = Posture(seated_model(glass_mass=0.3), free_wrist=True)
        x = np.radians([5, 2, 3, 60, 50, 10, 90, 20, 10, 5])
        fd = np.array([(P.grip_axis(x + e * 1e-6) - P.grip_axis(x - e * 1e-6)) / 2e-6 for e in np.eye(len(x))]).T
        np.testing.assert_allclose(P.grip_axis_jac(x), fd, atol=1e-6)

    @unittest.skipUnless(os.environ.get("MYOHEMI_SLOW"), "slow (~30 s): set MYOHEMI_SLOW=1")
    def test_shoulder_weakness_produces_trunk_compensation(self):
        # Faity et al. 2024's mechanism must emerge: same far target, weaker shoulder
        # -> more forward trunk lean.
        def model(weak):
            m = seated_model(glass_mass=0.3)
            if weak:
                for n in SHOULDER:
                    m.actuator_gainprm[mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_ACTUATOR, n), 2] *= 0.3
            return m
        H = Posture(model(False), w=1.0)
        target = H.wrist(np.radians([0, 0, 0, 80, 85, 0, 20, 0])) + np.array([0, -0.05, 0])
        # Several optima: the same starts (trunk upright and 15 deg forward) for both models, lowest
        # cost kept. One upright start leaves the weak model in a worse, leaning-back optimum
        # (cost 7.764 vs 7.419; decision.md 11).
        starts = [np.radians([f, 0, 0, 70, 60, 0, 40, 0]) for f in (0, 15)]
        lean = {}
        for weak in (False, True):
            P = Posture(model(weak), w=1.0)
            ok = [r for r in (P.solve(target, x0) for x0 in starts) if r["ok"]]
            self.assertTrue(ok)
            best = min(ok, key=lambda r: r["cost"])
            lean[weak] = np.degrees(best["x"][INDEPENDENT.index("trunk_forward_lean")])
        self.assertGreater(lean[True], lean[False] + 5.0, lean)


if __name__ == "__main__":
    unittest.main()
