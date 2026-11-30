"""Phase-1 impairment modifiers: co-contraction."""
import unittest

import numpy as np

from myohemi.impairment.weakness import muscle_groups
from myohemi.impairment.cocontraction import CoContraction, ANTAGONIST_PAIRS, antagonist_of
from test_impairment import load, torque


class TestCoContraction(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = load()
        cls.groups, _ = muscle_groups(cls.m)

    def test_every_group_has_an_antagonist(self):
        # A pair's group can be empty in a model (no MyoArm muscle is
        # primarily an internal rotator); coupling it then raises KeyError.
        for g in self.groups:
            if g != "hand":
                self.assertIsNotNone(antagonist_of(g), g)
        for a, b in ANTAGONIST_PAIRS:
            self.assertEqual(antagonist_of(a), b)
            self.assertEqual(antagonist_of(b), a)

    def test_no_parameters_changes_nothing(self):
        u = np.random.default_rng(0).random(self.m.nu)
        np.testing.assert_array_equal(CoContraction(self.m, groups=self.groups)(u, np), u)

    def test_coupling_is_directional_and_proportional(self):
        g = self.groups
        c = CoContraction(self.m, {("elbow_flexor", "elbow_extensor"): 0.4}, groups=g)
        u = np.zeros(self.m.nu)
        u[g["elbow_flexor"]] = 0.5
        out = c(u, np)
        np.testing.assert_allclose(out[g["elbow_extensor"]], 0.2)
        np.testing.assert_array_equal(out[g["elbow_flexor"]], 0.5)
        others = np.setdiff1d(np.arange(self.m.nu), g["elbow_flexor"] + g["elbow_extensor"])
        self.assertTrue(np.all(out[others] == 0))
        # extensor drive does not recruit flexors
        u = np.zeros(self.m.nu)
        u[g["elbow_extensor"]] = 1.0
        self.assertTrue(np.all(c(u, np)[g["elbow_flexor"]] == 0))

    def test_coactivation_reduces_net_elbow_torque(self):
        g = self.groups
        c = CoContraction(self.m, {("elbow_flexor", "elbow_extensor"): 0.5}, groups=g)
        passive = torque(self.m, g, "elbow_flexion", [])
        healthy = torque(self.m, g, "elbow_flexion", ["elbow_flexor"]) - passive
        impaired = torque(self.m, g, "elbow_flexion", ["elbow_flexor"], stage=c) - passive
        self.assertEqual(np.sign(impaired), np.sign(healthy))
        self.assertLess(abs(impaired), abs(healthy))

    def test_floor_and_clip(self):
        g = self.groups
        c = CoContraction(self.m, {("wrist_flexor", "wrist_extensor"): 2.0},
                          floor={"wrist_flexor": 0.1}, groups=g)
        out = c(np.zeros(self.m.nu), np)
        np.testing.assert_allclose(out[g["wrist_flexor"]], 0.1)
        u = np.zeros(self.m.nu)
        u[g["wrist_flexor"]] = 0.9
        np.testing.assert_allclose(c(u, np)[g["wrist_extensor"]], 1.0)    # clipped

    def test_batches(self):
        c = CoContraction(self.m, {("shoulder_flexor", "shoulder_extensor"): 0.3}, groups=self.groups)
        u = np.random.default_rng(1).random((5, self.m.nu))
        out = c(u, np)
        self.assertEqual(out.shape, u.shape)
        np.testing.assert_allclose(out[2], c(u[2], np))

    def test_bad_inputs_rejected(self):
        with self.assertRaises(ValueError):       # not antagonists
            CoContraction(self.m, {("elbow_flexor", "wrist_extensor"): 0.3}, groups=self.groups)
        with self.assertRaises(KeyError):
            CoContraction(self.m, {("elbow_flexors", "elbow_extensor"): 0.3}, groups=self.groups)
        with self.assertRaises(ValueError):
            CoContraction(self.m, floor={"elbow_flexor": 1.5}, groups=self.groups)

    def test_inside_myosuite_env(self):
        import os
        os.environ.setdefault("MUJOCO_GL", "osmesa")
        import gymnasium as gym
        import myosuite  # noqa: F401
        from myosuite.envs.wrappers import ExcitationStageWrapper
        base = gym.make("myoArmReachRandom-v0")
        m = base.unwrapped.model
        groups, _ = muscle_groups(m)
        a = np.zeros(base.action_space.shape)
        a[groups["elbow_flexor"]] = 1.0

        def settle(env):
            env.reset(seed=0)
            for _ in range(50):
                env.step(a)
            return env.unwrapped.data.act.copy()
        # The env maps actions to excitations (a sigmoid) before the stages run, so
        # the expectation comes from the same env without the stage.
        plain = settle(base)
        env = ExcitationStageWrapper(base, lambda: CoContraction(m, {("elbow_flexor", "elbow_extensor"): 0.5}, groups=groups))
        act = settle(env)
        expect = plain[groups["elbow_extensor"]] + 0.5 * plain[groups["elbow_flexor"]].mean()
        np.testing.assert_allclose(act[groups["elbow_extensor"]], expect, atol=1e-3)
        np.testing.assert_allclose(act[groups["elbow_flexor"]], plain[groups["elbow_flexor"]], atol=1e-6)


class TestGripWristCoupling(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = load()

    def ids(self, names):
        return [self.m.actuator(n).id for n in names]

    def test_chain(self):
        from myohemi.impairment.cocontraction import FINGER_FLEXORS, GripWristCoupling, WRIST_EXTENSORS
        stage = GripWristCoupling(self.m, {"wrist_extensor": 2.0, "FCR": 0.5, "FCU": 0.3})
        u = np.zeros(self.m.nu)
        u[self.ids(FINGER_FLEXORS)] = 0.1
        v = stage(u)
        np.testing.assert_allclose(v[self.ids(WRIST_EXTENSORS)], 0.2)           # 2.0 x mean finger flexor
        self.assertAlmostEqual(v[self.ids(["FCR"])[0]], 0.1)                  # 0.5 x extensor drive (coupled)
        self.assertAlmostEqual(v[self.ids(["FCU"])[0]], 0.06)
        self.assertEqual(stage.order, 75)

    def test_wrist_extensor_command_drives_flexors_only(self):
        from myohemi.impairment.cocontraction import GripWristCoupling, WRIST_EXTENSORS, FINGER_FLEXORS
        stage = GripWristCoupling(self.m, {"wrist_extensor": 2.0, "FCR": 0.5})
        u = np.zeros(self.m.nu)
        u[self.ids(WRIST_EXTENSORS)] = 0.3
        v = stage(u)
        self.assertAlmostEqual(v[self.ids(["FCR"])[0]], 0.15)
        np.testing.assert_allclose(v[self.ids(FINGER_FLEXORS)], 0.0)           # no reverse coupling

    def test_rejects_unknown_and_negative(self):
        from myohemi.impairment.cocontraction import grip_wrist_matrix
        with self.assertRaises(KeyError):
            grip_wrist_matrix(self.m, {"PL": 0.3})
        with self.assertRaises(ValueError):
            grip_wrist_matrix(self.m, {"FCR": -0.1})


if __name__ == "__main__":
    unittest.main()
