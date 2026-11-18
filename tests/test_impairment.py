"""Phase-1 impairment modifiers: weakness."""
import unittest

import mujoco
import numpy as np

from myohemi.utils.config import get_path
from myohemi.impairment.weakness import (
    muscle_groups, apply_force_weakness, ActivationCeiling, per_muscle_factors)

MODEL = get_path("mujoco_arm_model")
POSE = {"elbow_flexion": 90, "shoulder_elv": 30, "elv_angle": 60}


def load():
    return mujoco.MjModel.from_xml_path(MODEL)


def torque(m, groups, joint, active, stage=None, level=1.0):
    """Generalised force on `joint` with the `active` groups at `level` (isometric)."""
    d = mujoco.MjData(m)
    d.qpos[:] = m.qpos0
    for j, v in POSE.items():
        d.qpos[m.jnt_qposadr[mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_JOINT, j)]] = np.radians(v)
    u = np.zeros(m.nu)
    for g in active:
        u[groups[g]] = level
    if stage is not None:
        u = stage(u, np)
    d.act[:] = u
    mujoco.mj_forward(m, d)
    return d.qfrc_actuator[m.jnt_dofadr[mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_JOINT, joint)]]


class TestMuscleGroups(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = load()
        cls.groups, table = muscle_groups(cls.m)
        cls.of = {r["muscle"]: r["group"] for r in table}

    def test_every_muscle_in_exactly_one_group(self):
        ids = sorted(i for v in self.groups.values() for i in v)
        self.assertEqual(ids, list(range(self.m.nu)))

    def test_anatomical_anchors(self):
        # Assigned from moment arms, not names; these must still come out right.
        # Only muscles whose primary action is anatomically unambiguous.
        expect = {"BRA": "elbow_flexor", "BRD": "elbow_flexor", "BIClong": "elbow_flexor",
                  "TRIlat": "elbow_extensor", "TRImed": "elbow_extensor",
                  "PQ": "forearm_pronator", "SUP": "forearm_supinator",
                  "FCR": "wrist_flexor", "ECRB": "wrist_extensor", "ECU": "wrist_ulnar_deviator",
                  "DELT1": "shoulder_flexor", "DELT3": "shoulder_extensor", "LAT2": "shoulder_extensor",
                  "TMAJ": "shoulder_extensor", "PECM2": "shoulder_adductor",
                  "INFSP": "shoulder_external_rotator"}
        for mus, g in expect.items():
            self.assertEqual(self.of[mus], g, mus)


class TestMyoSuiteArm(unittest.TestCase):
    """The grouping must agree on MyoSuite 3.1's own arm (different joint/body names and
    sign conventions) and the ceiling must work inside its excitation pipeline."""

    @classmethod
    def setUpClass(cls):
        import os
        os.environ.setdefault("MUJOCO_GL", "osmesa")
        import gymnasium as gym
        import myosuite  # noqa: F401  (registers envs)
        cls.env = gym.make("myoArmReachRandom-v0")
        cls.m = cls.env.unwrapped.model

    def test_same_groups_as_vendored_model(self):
        ours = {r["muscle"]: r["group"] for r in muscle_groups(load())[1]}
        theirs = {r["muscle"]: r["group"] for r in muscle_groups(self.m)[1]}
        shared = set(ours) & set(theirs)
        self.assertGreaterEqual(len(shared), 50)
        self.assertEqual({k: ours[k] for k in shared}, {k: theirs[k] for k in shared})

    def test_ceiling_inside_myosuite_env(self):
        from myosuite.envs.wrappers import ExcitationStageWrapper
        groups, _ = muscle_groups(self.m)
        env = ExcitationStageWrapper(self.env, lambda: ActivationCeiling(self.m, {"elbow_flexor": 0.3}, groups))
        env.reset(seed=0)
        for _ in range(50):
            env.step(np.ones(env.action_space.shape))
        act = env.unwrapped.data.act
        np.testing.assert_allclose(act[groups["elbow_flexor"]], 0.3, atol=1e-6)
        self.assertGreater(act[groups["elbow_extensor"]].min(), 0.8)


class TestWeakness(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = load()
        cls.groups, _ = muscle_groups(cls.m)

    def test_factor_one_changes_nothing(self):
        m = load()
        before = m.actuator_gainprm.copy()
        apply_force_weakness(m, {g: 1.0 for g in self.groups}, self.groups)
        np.testing.assert_array_equal(m.actuator_gainprm, before)
        u = np.random.default_rng(0).random(m.nu)
        np.testing.assert_array_equal(ActivationCeiling(m, {}, self.groups)(u, np), u)

    def test_force_weakness_scales_active_torque_of_that_group_only(self):
        m = load()
        apply_force_weakness(m, {"elbow_flexor": 0.4}, self.groups)
        g = self.groups
        act = lambda mm: torque(mm, g, "elbow_flexion", ["elbow_flexor"]) - torque(mm, g, "elbow_flexion", [])
        self.assertAlmostEqual(act(m) / act(self.m), 0.4, places=6)
        ext = lambda mm: torque(mm, g, "elbow_flexion", ["elbow_extensor"]) - torque(mm, g, "elbow_flexion", [])
        self.assertAlmostEqual(ext(m), ext(self.m), places=9)

    def test_activation_ceiling_scales_active_torque_keeps_passive(self):
        g = self.groups
        c = ActivationCeiling(self.m, {"elbow_flexor": 0.4}, g)
        passive = torque(self.m, g, "elbow_flexion", [])
        full = torque(self.m, g, "elbow_flexion", ["elbow_flexor"]) - passive
        capped = torque(self.m, g, "elbow_flexion", ["elbow_flexor"], stage=c) - passive
        self.assertAlmostEqual(capped / full, 0.4, places=6)
        self.assertEqual(torque(self.m, g, "elbow_flexion", [], stage=c), passive)
        # below the ceiling nothing changes
        low = torque(self.m, g, "elbow_flexion", ["elbow_flexor"], level=0.3)
        self.assertEqual(torque(self.m, g, "elbow_flexion", ["elbow_flexor"], stage=c, level=0.3), low)

    def test_ceiling_is_a_myosuite_stage_and_batches(self):
        from myosuite.envs.muscle_stages import ExcitationStage
        c = ActivationCeiling(self.m, {"wrist_extensor": 0.2}, self.groups)
        self.assertIsInstance(c, ExcitationStage)
        u = np.ones((5, self.m.nu))
        out = c(u, np)
        self.assertEqual(out.shape, (5, self.m.nu))
        self.assertTrue(np.all(out[:, self.groups["wrist_extensor"]] == 0.2))

    def test_bad_inputs_rejected(self):
        with self.assertRaises(KeyError):
            per_muscle_factors(self.m, {"elbow_flexors": 0.5}, self.groups)
        with self.assertRaises(ValueError):
            per_muscle_factors(self.m, {"elbow_flexor": 1.5}, self.groups)


if __name__ == "__main__":
    unittest.main()
