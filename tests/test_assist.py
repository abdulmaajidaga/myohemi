"""Exoskeleton assistance in the posture solver (Posture(assist=...), bench.assist)."""
import os
import unittest

import mujoco
import numpy as np

from myohemi.bench.assist import ConstantTorque, GravitySupport
from myohemi.controller.posture import Posture
from myohemi.models.seated import seated_model

ARM = ("elv_angle", "shoulder_elv", "shoulder_rot", "elbow_flexion", "pro_sup")
DELTOID = ("DELT1", "DELT2")
X = np.radians([5, 2, 3, 60, 50, 10, 90, 20])          # trunk (3), arm (5), as in test_posture


class TestAssist(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = seated_model(glass_mass=0.25)
        cls.P0 = Posture(cls.m, w=1.0)
        cls.A0, cls.c0 = cls.P0.statics(X)
        cls.a0, cls.cost0, _, _ = cls.P0.activations(X)
        nm = len(cls.P0.muscles)
        cls.arm_muscles = [k for k in range(nm)
                           if np.any(cls.A0[[cls.P0.names.index(n) for n in ARM], k] != 0)]
        cls.delt = [list(cls.P0.act).index(mujoco.mj_name2id(cls.m, mujoco.mjtObj.mjOBJ_ACTUATOR, n))
                    for n in DELTOID]

    def _with(self, assist):
        P = Posture(self.m, w=1.0, assist=assist)
        return P, P.activations(X)

    def test_none_and_zero_identical(self):
        P, (a, cost, res, _) = self._with(ConstantTorque({n: 0.0 for n in ARM}))
        A, c = P.statics(X)
        np.testing.assert_array_equal(A, self.A0)
        np.testing.assert_array_equal(c, self.c0)
        np.testing.assert_array_equal(a, self.a0)
        self.assertEqual(cost, self.cost0)

    def test_full_gravity_moment_silences_arm_muscles(self):
        """Assistance = the arm coordinates' whole load with the muscles off (gravity minus the
        passive muscle force, statics' right-hand side): the arm muscles need not act."""
        load = {n: float(self.c0[self.P0.names.index(n)]) for n in ARM}
        P, (a, cost, res, _) = self._with(ConstantTorque(load))
        _, c = P.statics(X)
        np.testing.assert_allclose(c[[P.names.index(n) for n in ARM]], 0.0, atol=1e-12)
        self.assertLess(res, 1e-5)
        self.assertGreater(np.max(self.a0[self.arm_muscles]), 0.05)     # unassisted: arm active
        self.assertLess(np.max(a[self.arm_muscles]), 1e-6)
        self.assertLess(cost, self.cost0)

    def test_gravity_support_cancels_gravity_term(self):
        """GravitySupport(1) on the arm leaves only the passive muscle force on those rows."""
        P, _ = self._with(GravitySupport(1.0, ARM))
        _, c = P.statics(X)
        Pg = Posture(self.m, w=1.0)
        Pg.statics(X)
        grav = Pg.G(X).T @ Pg.d.qfrc_bias
        rows = [P.names.index(n) for n in ARM]
        np.testing.assert_allclose(c[rows], self.c0[rows] - grav[rows], atol=1e-10)
        self.assertGreater(grav[P.names.index("shoulder_elv")], 0.0)   # support lifts the arm

    def test_lifting_assistance_lowers_deltoid(self):
        """Sign: + shoulder_elv (raising) lowers the deltoid, - raises it."""
        _, (up, *_) = self._with(ConstantTorque({"shoulder_elv": 1.0}))
        _, (down, *_) = self._with(ConstantTorque({"shoulder_elv": -1.0}))
        d0, du, dd = (float(np.mean(v[self.delt])) for v in (self.a0, up, down))
        self.assertLess(du, d0)
        self.assertGreater(dd, d0)

    def test_gradient_includes_assistance(self):
        """Envelope gradient (finite-differenced statics) matches the FD of the inner cost with a
        posture-dependent assistance."""
        P, _ = self._with(GravitySupport(0.5, ARM))
        _, g, _ = P.cost_and_grad(X)
        f = lambda v: P.activations(v)[1] + P.passive_load_cost(v)
        fd = np.array([(f(X + e * 1e-5) - f(X - e * 1e-5)) / 2e-5 for e in np.eye(len(X))])
        np.testing.assert_allclose(g, fd, atol=0.02)
        _, g0, _ = self.P0.cost_and_grad(X)
        self.assertGreater(np.max(np.abs(g - g0)), 0.05)               # the assistance changes it

    def test_joint_validation(self):
        P = Posture(self.m, w=1.0, assist=ConstantTorque({"flexion": 1.0}))      # wrist pinned
        with self.assertRaises(ValueError):
            P.statics(X)
        P = Posture(self.m, w=1.0, assist=ConstantTorque({"no_such_joint": 1.0}))
        with self.assertRaises(KeyError):
            P.statics(X)

    def test_dependent_joint_acts_through_rhythm(self):
        """A torque on a shoulder-rhythm joint reaches its driver as t * dq_dep/dq_ind."""
        P0 = self.P0
        j1, j2, _ = next((j1, j2, c) for j1, j2, c in P0.coupled if j2 in P0.ind)
        name = mujoco.mj_id2name(self.m, mujoco.mjtObj.mjOBJ_JOINT, j1)
        P = Posture(self.m, w=1.0, assist=ConstantTorque({name: 1.0}))
        _, c = P.statics(X)
        k = P0.ind.index(j2)
        ratio = P0.G(X)[self.m.jnt_dofadr[j1], k]
        expected = self.c0.copy()
        expected[k] -= ratio
        np.testing.assert_allclose(c, expected, atol=1e-12)


class TestRunFullUntouched(unittest.TestCase):
    """predict(assist=None) reproduces output/posture/full_model.csv (healthy 01_12_1, Drink, the
    run_full healthy configuration). The CSV is rounded to 5 decimals, so the tolerance is half a
    unit of the last digit. ~3-4 min (12 sip starts): runs only with MYOHEMI_SLOW=1."""

    @unittest.skipUnless(os.environ.get("MYOHEMI_SLOW"), "slow (~4 min): set MYOHEMI_SLOW=1")
    def test_predict_reproduces_full_model(self):
        import pandas as pd
        from myohemi.controller import drinking as D
        from myohemi.utils.config import get_path
        if not os.path.exists(os.path.join(get_path("output_dir"), "ik4", "healthy", "01_12_1.csv")):
            self.skipTest("needs the per-trial IK: python -m myohemi.kinematics.ik")
        T = pd.read_csv(os.path.join(get_path("output_dir"), "posture", "full_model.csv"))
        row = T[(T.trial == "01_12_1") & (T.phase == "drink") & (T.group == "healthy")
                & (T.weakness == "none")].iloc[0]
        task = D.trial_tasks("healthy", "01_12_1")
        r = D.predict(task, "drink", D.W_FROZEN, 0.25, trunk_factor=D.TRUNK_FACTOR_FROZEN, weakness=None,
                      rim_height=D.RIM_HEIGHT_FROZEN, neck_deg=D.NECK_CORE, assist=None, **D.deficits("healthy"))
        self.assertTrue(r["ok"])
        self.assertLessEqual(abs(r["cost"] - row.cost), 5e-6 + 1e-12)
        for k in ("shoulder_elv", "elbow_flexion", "trunk_lateral", "wrist_up_mm", "neck_flexion"):
            self.assertLessEqual(abs(r["pred"][k] - row["pred_" + k]), 5e-6 + 1e-9, k)


if __name__ == "__main__":
    unittest.main()
