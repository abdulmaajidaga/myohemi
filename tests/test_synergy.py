"""Phase-1 impairment modifiers: flexor synergy."""
import os
import unittest

import mujoco
import numpy as np

from myohemi.impairment.weakness import muscle_groups
from myohemi.impairment.synergy import FlexorSynergy, abduction_weights, target_muscles
from test_impairment import load


def name(m, i):
    return mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_ACTUATOR, i)


def elbow_torque(m, u, pose=None):
    """Generalised force on elbow_flexion (isometric) for command u at Ellis position 4."""
    pose = pose or {"elv_angle": 0, "shoulder_elv": 20, "elbow_flexion": 90}
    d = mujoco.MjData(m)
    d.qpos[:] = m.qpos0
    for j, v in pose.items():
        d.qpos[m.jnt_qposadr[mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_JOINT, j)]] = np.radians(v)
    d.act[:] = u
    mujoco.mj_forward(m, d)
    return d.qfrc_actuator[m.jnt_dofadr[mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_JOINT, "elbow_flexion")]]


class TestFlexorSynergy(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = load()
        cls.groups, _ = muscle_groups(cls.m)
        cls.targets = target_muscles(cls.m, cls.groups)
        cls.w = abduction_weights(cls.m, cls.targets)
        cls.src = np.where(cls.w > 0)[0]

    def test_abduction_source_is_anatomical(self):
        src = {name(self.m, i) for i in self.src}
        self.assertTrue({"SUPSP", "DELT2"} <= src, src)            # the abductors
        self.assertNotIn("BIClong", src)                          # abducts, but is a target
        self.assertNotIn("INFSP", src)                            # external-rotation target
        for mus in ("PECM2", "LAT2", "TRIlat", "BRA"):            # no abduction
            self.assertNotIn(mus, src)

    def test_external_rotators_by_action(self):
        er = {name(self.m, i) for i in self.targets["shoulder_external_rotator"]}
        self.assertEqual(er, {"INFSP", "TMIN"})

    def test_no_gains_changes_nothing(self):
        u = np.random.default_rng(0).random(self.m.nu)
        np.testing.assert_array_equal(FlexorSynergy(self.m, groups=self.groups)(u, np), u)

    def test_external_rotation_off_by_default(self):
        s = FlexorSynergy(self.m, {"elbow_flexor": 0.4}, groups=self.groups)
        u = np.zeros(self.m.nu)
        u[self.src] = 1.0
        out = s(u, np)
        self.assertTrue(np.all(out[self.targets["shoulder_external_rotator"]] == 0))

    def test_effort_scales_recruitment(self):
        s = FlexorSynergy(self.m, {"elbow_flexor": 0.4, "wrist_flexor": 0.2}, groups=self.groups)
        for level in (0.25, 0.5, 1.0):
            u = np.zeros(self.m.nu)
            u[self.src] = level
            self.assertAlmostEqual(s.effort(u), level)
            out = s(u, np)
            np.testing.assert_allclose(out[self.targets["elbow_flexor"]], 0.4 * level)
            np.testing.assert_allclose(out[self.targets["wrist_flexor"]], 0.2 * level)
            np.testing.assert_array_equal(out[self.src], level)    # source untouched
            others = np.setdiff1d(np.arange(self.m.nu),
                                  np.r_[self.src, self.targets["elbow_flexor"], self.targets["wrist_flexor"]])
            self.assertTrue(np.all(out[others] == 0))

    def test_directional(self):
        s = FlexorSynergy(self.m, {"elbow_flexor": 0.5}, groups=self.groups)
        u = np.zeros(self.m.nu)
        u[self.targets["elbow_flexor"]] = 1.0                    # flexing does not recruit anything
        np.testing.assert_array_equal(s(u, np), u)

    def test_abduction_effort_weakens_elbow_extension(self):
        # Ellis et al. 2007 / Beer et al. 1999 qualitatively: with abduction effort,
        # the net elbow-extension torque the arm can make falls.
        s = FlexorSynergy(self.m, {"elbow_flexor": 0.4}, groups=self.groups)
        u = np.zeros(self.m.nu)
        u[self.groups["elbow_extensor"]] = 1.0
        u[self.src] = 1.0
        ext_sign = np.sign(elbow_torque(self.m, np.where(np.isin(np.arange(self.m.nu), self.groups["elbow_extensor"]), 1.0, 0.0))
                           - elbow_torque(self.m, np.zeros(self.m.nu)))
        healthy = ext_sign * elbow_torque(self.m, u)
        impaired = ext_sign * elbow_torque(self.m, s(u, np))
        self.assertLess(impaired, healthy)

    def test_bad_inputs_rejected(self):
        with self.assertRaises(KeyError):
            FlexorSynergy(self.m, {"elbow_extensor": 0.3}, groups=self.groups)
        with self.assertRaises(ValueError):
            FlexorSynergy(self.m, {"elbow_flexor": -0.1}, groups=self.groups)

    def test_batches(self):
        s = FlexorSynergy(self.m, {"elbow_flexor": 0.3, "forearm_supinator": 0.1}, groups=self.groups)
        u = np.random.default_rng(1).random((5, self.m.nu))
        out = s(u, np)
        self.assertEqual(out.shape, u.shape)
        np.testing.assert_allclose(out[3], s(u[3], np))


class TestMyoSuiteArm(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ.setdefault("MUJOCO_GL", "osmesa")
        import gymnasium as gym
        import myosuite  # noqa: F401
        cls.base = gym.make("myoArmReachRandom-v0")
        cls.m = cls.base.unwrapped.model

    def test_same_source_and_targets_as_our_model(self):
        v = load()
        ours_t = target_muscles(v)
        theirs_t = target_muscles(self.m)
        for t in ours_t:
            self.assertEqual({name(v, i) for i in ours_t[t]}, {name(self.m, i) for i in theirs_t[t]}, t)
        wv, wm = abduction_weights(v, ours_t), abduction_weights(self.m, theirs_t)
        self.assertEqual({name(v, i) for i in np.where(wv > 0)[0]}, {name(self.m, i) for i in np.where(wm > 0)[0]})

    def test_inside_myosuite_env(self):
        from myosuite.envs.wrappers import ExcitationStageWrapper
        m = self.m
        groups, _ = muscle_groups(m)
        s = FlexorSynergy(m, {"elbow_flexor": 0.5}, groups=groups)
        src = np.where(s.weights > 0)[0]
        a = np.zeros(self.base.action_space.shape)
        a[src] = 1.0

        def settle(env):
            env.reset(seed=0)
            for _ in range(50):
                env.step(a)
            return env.unwrapped.data.act.copy()
        plain = settle(self.base)                     # env maps actions through a sigmoid
        act = settle(ExcitationStageWrapper(self.base, lambda: s))
        expect = plain[s.targets["elbow_flexor"]] + 0.5 * s.effort(plain)
        np.testing.assert_allclose(act[s.targets["elbow_flexor"]], expect, atol=1e-3)


class TestPostureSynergy(unittest.TestCase):
    """Effort normalised by a fixed maximum (Dewald's posture), not the current posture's
    (decision.md 14): maximal abduction is effort 1 there, and the normaliser does not grow
    where MyoArm's abduction capacity does."""

    @classmethod
    def setUpClass(cls):
        from myohemi.controller.posture import Posture
        from myohemi.impairment.synergy import NORM_POSE, PostureSynergy
        from myohemi.models.seated import seated_model
        cls.m = seated_model()
        cls.P = Posture(cls.m)
        cls.S = PostureSynergy(cls.m, {"elbow_flexor": 1.0})
        cls.NORM_POSE = NORM_POSE

    def _state(self, pose, rhythm):
        m, d = self.m, self.P.d
        if rhythm:
            x = np.zeros(len(self.P.names))
            for k, v in pose.items():
                x[self.P.names.index(k)] = np.radians(v)
            self.P.set(x)
        else:
            d.qpos[:] = m.qpos0
            for j in range(m.njnt):
                n = mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_JOINT, j)
                if n in pose:
                    d.qpos[m.jnt_qposadr[j]] = np.radians(pose[n])
        mujoco.mj_forward(m, d)
        return d

    def test_maximal_abduction_is_one_at_norm_pose(self):
        d = self._state(self.NORM_POSE, rhythm=False)
        self.assertAlmostEqual(self.S.weights(d).sum() / self.S.W, 1.0, places=9)

    def test_normaliser_fixed_across_postures(self):
        # MyoArm's abduction capacity at 110 deg elevation is larger than at Dewald's 80 deg;
        # the effort of maximal abduction there exceeds 1 instead of being rescaled to 1
        d = self._state({"shoulder_elv": 110, "elv_angle": 0, "elbow_flexion": 90}, rhythm=True)
        w = self.S.weights(d)
        C = self.S.matrix(d)
        tgt = self.S.targets["elbow_flexor"][0]
        self.assertGreater(w.sum(), self.S.W)
        self.assertAlmostEqual(C[tgt] @ (w > 0), w.sum() / self.S.W, places=9)


if __name__ == "__main__":
    unittest.main()
