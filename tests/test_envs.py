"""Design B: dynamic drinking environments (envs.drink_env, envs.patient_controller, envs.plan).

Fast tests use the healthy model, unscaled, at a fixed sip-like posture (no call to A's posture
solver, no data). MYOHEMI_SLOW=1 adds the 2 s hold of the release check (design_B.md B2)."""
import os
import unittest
import warnings

import numpy as np

warnings.filterwarnings("ignore", message="Attaching a spec")

from myohemi.envs.drink_env import DrinkExoEnv, DrinkMuscleEnv, gravity_support_policy  # noqa: E402
from myohemi.envs.plan import MinJerkPlan, dynamic_model, patient_posture  # noqa: E402
from myohemi.models.seated import seated_model  # noqa: E402

SLOW = os.environ.get("MYOHEMI_SLOW") == "1"
# trunk (3), elv_angle, shoulder_elv, shoulder_rot, elbow, pro_sup, neck, wrist flexion, deviation
X_SIP = np.radians([2, -5, -8, 40, 70, 20, 125, 30, 20, 0, 0])
X_PICK = np.radians([0, 0, 0, 45, 35, 10, 60, 10, 0, 5, 0])


def _hold(env, seconds):
    env.reset()
    for _ in range(int(round(seconds / env.dt))):
        _, _, term, trunc, info = env.step(np.zeros(env.action_space.shape))
        if term or trunc:
            break
    return info


class TestModelAndEquation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m, _ = dynamic_model(1.0, 1.0, "healthy")
        cls.P = patient_posture(cls.m, "healthy")

    def test_welded_model_statics_equal_A(self):
        # fingers welded instead of pinned: A's statics unchanged (decision.md 16)
        P0 = patient_posture(seated_model(glass_mass=0.25, neck=True), "healthy")
        A, c = self.P.statics(X_SIP)
        A0, c0 = P0.statics(X_SIP)
        np.testing.assert_allclose(A, A0, rtol=0, atol=1e-8)
        np.testing.assert_allclose(c, c0, rtol=0, atol=1e-8)

    def test_dynamic_equation_at_rest_is_statics(self):
        from myohemi.envs.patient_controller import PatientController
        C = PatientController(self.P)
        self.P.set(X_SIP)
        A1, c1 = C.equation(self.P.d.qpos.copy(), np.zeros(self.m.nv), np.zeros(len(X_SIP)))
        A, c = self.P.statics(X_SIP)
        np.testing.assert_allclose(A1, A, rtol=0, atol=1e-8)
        np.testing.assert_allclose(c1, c, rtol=0, atol=1e-8)

    def test_min_jerk(self):
        p = MinJerkPlan(X_PICK, X_SIP, 1.5, 1.0)
        q, qd, qdd = p(0.0)
        np.testing.assert_allclose(q, X_PICK)
        self.assertEqual(np.abs(qd).max(), 0.0)
        np.testing.assert_allclose(p(0.75)[0], 0.5 * (X_PICK + X_SIP))
        np.testing.assert_allclose(p(2.0)[0], X_SIP)
        self.assertEqual(p.duration, 2.5)


class TestExoEnv(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.env = DrinkExoEnv("healthy", endpoints=(X_PICK, X_SIP), T=0.6, hold=0.1, seed=0)

    def test_spaces_and_determinism(self):
        env = self.env
        o1, _ = env.reset()
        self.assertEqual(o1.shape, env.observation_space.shape)
        self.assertEqual(env.action_space.shape, (5,))
        traj1 = [env.step(np.zeros(5))[0] for _ in range(10)]
        o2, _ = env.reset()
        traj2 = [env.step(np.zeros(5))[0] for _ in range(10)]
        np.testing.assert_array_equal(o1, o2)
        np.testing.assert_array_equal(np.array(traj1), np.array(traj2))

    def test_short_episode_finite(self):
        env = self.env
        env.reset()
        pol = gravity_support_policy(env, 0.5)
        n, done = 0, False
        obs = env._obs()
        while not done:
            obs, r, term, trunc, info = env.step(pol(obs))
            self.assertTrue(np.all(np.isfinite(obs)) and np.isfinite(r))
            done = term or trunc
            n += 1
        self.assertFalse(term)
        self.assertEqual(n, env.n_steps)
        s = env.episode_summary()
        self.assertLess(s["tracking_rms_deg"], 2.0)
        self.assertLessEqual(s["max_drive"], 1.0 + 1e-6)
        self.assertGreater(s["exo_peak_Nm"], 0.0)


class TestStaticConsistency(unittest.TestCase):
    """Holding a posture: B's command and activations reproduce A's inner optimum there."""

    def check(self, seconds, tol):
        env = DrinkExoEnv("healthy", endpoints=(X_SIP, X_SIP), T=0.0, hold=seconds)
        info = _hold(env, seconds)
        uA = env.P.activations(X_SIP)[0]
        dA = env.P.drive(uA, X_SIP)[:env.nm]
        err_u = np.linalg.norm(info["u"] - uA) / np.linalg.norm(uA)
        err_a = np.linalg.norm(env.d.act[env.P.muscles] - dA) / np.linalg.norm(dA)
        s = env.episode_summary()
        self.assertLess(err_u, tol, f"command rel. error {err_u:.4f}")
        self.assertLess(err_a, tol, f"activation rel. error {err_a:.4f}")
        self.assertLess(s["hold_drift_max_deg"], 2.0)
        return err_u, err_a, s["hold_drift_max_deg"]

    def test_hold_half_second(self):
        self.check(0.5, 0.03)            # 0.5 s: still settling (~1.5% / 0.05 deg measured)

    @unittest.skipUnless(SLOW, "MYOHEMI_SLOW=1")
    def test_hold_two_seconds(self):
        self.check(2.0, 0.01)            # design_B.md B2: < 1%, drift < 2 deg


class TestMuscleEnv(unittest.TestCase):
    def test_step(self):
        env = DrinkMuscleEnv("healthy", endpoints=(X_SIP, X_SIP), T=0.0, hold=0.05)
        o, _ = env.reset(seed=1)
        self.assertEqual(env.action_space.shape, (71,))
        self.assertEqual(o.shape, env.observation_space.shape)
        u = np.full(71, 0.05)
        done = False
        while not done:
            o, r, term, trunc, info = env.step(u)
            self.assertTrue(np.all(np.isfinite(o)))
            self.assertTrue(np.all(info["drive"] <= 1.0) and np.all(info["drive"] >= 0.0))
            done = term or trunc
        # co-contraction (elbow flexors -> TRIlat, TRImed, ANC): triceps receive more than the commanded 0.05
        names = [env.m.actuator(i).name for i in env.P.muscles]
        self.assertGreater(info["drive"][names.index("TRIlat")], 0.05)


if __name__ == "__main__":
    unittest.main()
