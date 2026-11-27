"""Seated model for the controller (decision.md 11)."""
import unittest

import mujoco
import numpy as np

from myohemi.models.myoarm import arm_spec
from myohemi.models.seated import (BODY_MASS, HEAD_NECK_FRACTION, NECK_HINGE, NECK_PASSIVE, NECK_STRENGTH,
                                   TRUNK_ACTUATORS, TRUNK_STRENGTH, neck_passive_torque, seated_model)


def body(m, n):
    return mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_BODY, n)


def setq(m, d, pose):
    d.qpos[:] = m.qpos0
    for k, v in pose.items():
        d.qpos[m.jnt_qposadr[mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_JOINT, k)]] = np.radians(v)
    mujoco.mj_forward(m, d)


class TestSeatedModel(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = seated_model()
        cls.d = mujoco.MjData(cls.m)

    def test_structure(self):
        m = self.m
        self.assertEqual(m.nu, 63 + 6)
        for j in ("root_tx", "root_ty", "root_tz"):                       # pelvis fixed to the chair
            self.assertEqual(mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_JOINT, j), -1)
        for j in ("trunk_forward_lean", "trunk_lateral_lean", "trunk_axial_rotation"):
            jid = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_JOINT, j)
            self.assertEqual(mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_BODY, m.jnt_bodyid[jid]), "lumbar5")
        self.assertAlmostEqual(m.body_mass[body(m, "head")] + m.body_mass[body(m, "neck")],
                               HEAD_NECK_FRACTION * BODY_MASS, places=9)

    def test_trunk_sign_conventions(self):
        m, d = self.m, self.d
        for joint, axis, sign in (("trunk_forward_lean", 1, -1),         # head moves anterior (-Y)
                                  ("trunk_lateral_lean", 0, -1)):        # head moves right (-X)
            setq(m, d, {})
            h0 = d.xpos[body(m, "head")].copy()
            setq(m, d, {joint: 20})
            self.assertGreater(sign * (d.xpos[body(m, "head")][axis] - h0[axis]), 0.1, joint)
        setq(m, d, {"trunk_axial_rotation": 20})                         # chest turns left (+X)
        self.assertGreater(d.xmat[body(m, "chest")].reshape(3, 3)[:, 0][0], 0.3)

    def test_trunk_actuators(self):
        m, d = self.m, self.d
        for name, (joint, sign) in TRUNK_ACTUATORS.items():
            setq(m, d, {})
            d.ctrl[:] = 0
            d.ctrl[mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_ACTUATOR, name)] = 1.0
            mujoco.mj_forward(m, d)
            tau = d.qfrc_actuator[m.jnt_dofadr[mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_JOINT, joint)]]
            self.assertAlmostEqual(tau, sign * TRUNK_STRENGTH[name], places=6, msg=name)

    def test_arm_unchanged(self):
        # trunk joints, actuators and masses must not change the arm's muscles
        m, d = self.m, self.d
        a = arm_spec().compile()
        da = mujoco.MjData(a)
        setq(m, d, {})
        da.qpos[:] = a.qpos0
        mujoco.mj_forward(a, da)
        np.testing.assert_allclose(d.actuator_length[:63], da.actuator_length, atol=1e-12)
        np.testing.assert_array_equal(m.actuator_gainprm[:63], a.actuator_gainprm)

    def test_glass_and_left_arm_load_the_right_joints(self):
        m0 = seated_model()
        mg = seated_model(glass_mass=0.3)
        ml = seated_model(left_arm=True)
        pose = {"elv_angle": 90, "shoulder_elv": 90}
        bias = {}
        for lab, m in (("plain", m0), ("glass", mg), ("left", ml)):
            d = mujoco.MjData(m)
            setq(m, d, pose)
            bias[lab] = {k: d.qfrc_bias[m.jnt_dofadr[mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_JOINT, k)]]
                         for k in ("shoulder_elv", "trunk_lateral_lean")}
        self.assertGreater(bias["glass"]["shoulder_elv"], bias["plain"]["shoulder_elv"] + 0.5)
        self.assertAlmostEqual(bias["left"]["shoulder_elv"], bias["plain"]["shoulder_elv"], places=9)
        self.assertNotAlmostEqual(bias["left"]["trunk_lateral_lean"], bias["plain"]["trunk_lateral_lean"], places=3)

    def test_scaling_matches_ik(self):
        import myohemi.kinematics.ik as ik
        s = seated_model(1.1, 0.95)
        k = ik.build_model(1.1, 0.95)
        np.testing.assert_allclose(s.actuator_lengthrange[:63], k.actuator_lengthrange, rtol=1e-12)



class TestNeck(unittest.TestCase):
    """Optional neck hinge (decision.md 13)."""

    @classmethod
    def setUpClass(cls):
        cls.m = seated_model(neck=True)
        cls.d = mujoco.MjData(cls.m)

    def test_flexion_bows_the_head_about_the_hinge(self):
        m, d = self.m, self.d
        j = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_JOINT, "neck_flexion")
        setq(m, d, {})
        np.testing.assert_allclose(d.xanchor[j], NECK_HINGE, atol=1e-9)
        com0 = d.xipos[body(m, "head")].copy()
        setq(m, d, {"neck_flexion": 20})
        com = d.xipos[body(m, "head")]
        self.assertLess(com[1], com0[1] - 0.02)     # head forward (anterior = -Y)
        self.assertLess(com[2], com0[2])            # and down

    def test_neck_adds_only_the_hinge_and_two_actuators(self):
        m0 = seated_model()
        self.assertEqual(self.m.nq, m0.nq + 1)
        self.assertEqual(self.m.nu, m0.nu + 2)
        for n, tau in NECK_STRENGTH.items():
            a = mujoco.mj_name2id(self.m, mujoco.mjtObj.mjOBJ_ACTUATOR, n)
            self.assertAlmostEqual(abs(self.m.actuator_gear[a, 0]), tau)
        np.testing.assert_allclose(self.m.body_subtreemass[body(self.m, "head_attach")],
                                   HEAD_NECK_FRACTION * BODY_MASS, rtol=1e-9)

    def test_passive_torque_opposes_and_matches_fit(self):
        a, b = NECK_PASSIVE["flexion"]
        self.assertAlmostEqual(neck_passive_torque(np.radians(30)), -a / b * np.expm1(b * 30))
        a, b = NECK_PASSIVE["extension"]
        self.assertAlmostEqual(neck_passive_torque(np.radians(-30)), a / b * np.expm1(b * 30))
        self.assertEqual(neck_passive_torque(0.0), 0.0)


if __name__ == "__main__":
    unittest.main()
