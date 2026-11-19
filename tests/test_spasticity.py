"""Phase-1 impairment modifiers: spasticity (TSRT stretch reflex)."""
import os
import unittest

import mujoco
import numpy as np

from myohemi.impairment.spasticity import (
    ELBOW_FLEXORS, SpasticReflex, reflex, normalised_state, threshold_lengths, wrap)
from test_impairment import load


def stretch_onsets(m, stage, speed_dps, start=130.0, stop=5.0, dt=0.002):
    """Extend the elbow at constant speed (kinematically, arm at the side) and return,
    per target muscle, the elbow angle at which its reflex first exceeds zero."""
    d = mujoco.MjData(m)
    jid = lambda n: mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_JOINT, n)
    el, se = jid("elbow_flexion"), jid("shoulder_elv")
    stage.reset()
    onset = [None] * len(stage.ids)
    t, ang = 0.0, start
    while ang >= stop:
        d.qpos[:] = m.qpos0
        d.qpos[m.jnt_qposadr[se]] = np.radians(20)
        d.qpos[m.jnt_qposadr[el]] = np.radians(ang)
        d.qvel[:] = 0
        d.qvel[m.jnt_dofadr[el]] = -np.radians(speed_dps)        # extension stretches the flexors
        d.time = t
        mujoco.mj_forward(m, d)
        r = stage.excitation(m, d)
        for k in range(len(onset)):
            if onset[k] is None and r[k] > 0:
                onset[k] = ang
        t += dt
        ang -= speed_dps * dt
    return onset


class TestReflexMaths(unittest.TestCase):
    def test_threshold_and_velocity(self):
        self.assertEqual(reflex(0.9, 0.0, 1.0, 0.1, 2.0), 0.0)                    # below threshold
        self.assertAlmostEqual(reflex(1.1, 0.0, 1.0, 0.1, 2.0), 0.2)              # linear above it
        self.assertAlmostEqual(reflex(0.95, 1.0, 1.0, 0.1, 2.0), 2.0 * 0.05)      # stretching lowers it
        self.assertEqual(reflex(1.05, -1.0, 1.0, 0.1, 2.0), 0.0)                  # shortening raises it

    def test_delay_buffer(self):
        m = load()
        s = SpasticReflex(m, threshold_deg=90, mu=0.0, gain=1.0, delay=0.03)
        L = s.threshold
        self.assertTrue(np.all(s.step(0.00, L - 0.1, 0 * L) == 0))
        self.assertTrue(np.all(s.step(0.02, L + 0.1, 0 * L) == 0))                # stretch not yet seen
        r = s.step(0.04, L + 0.1, 0 * L)                                          # t - 30 ms = 0.01: halfway
        np.testing.assert_allclose(r, 0.0)                                       # (L - 0.1 + L + 0.1)/2 - L = 0
        np.testing.assert_allclose(s.step(0.06, L + 0.1, 0 * L), 0.1)             # now fully delayed stretch
        s.reset()
        self.assertTrue(np.all(s.step(0.0, L - 0.1, 0 * L) == 0))


class TestStretchReflex(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = load()

    def test_flexors_lengthen_with_extension(self):
        ids = SpasticReflex(self.m, 90, 0.0, 1.0).ids
        flexed = threshold_lengths(self.m, ids, "elbow_flexion", 120)
        extended = threshold_lengths(self.m, ids, "elbow_flexion", 20)
        self.assertTrue(np.all(extended > flexed), dict(zip(ELBOW_FLEXORS, extended - flexed)))

    def test_onset_at_threshold_angle_without_velocity_term(self):
        # mu = 0: the reflex starts where the stretched muscle passes its threshold
        # length, i.e. at the threshold angle, seen one delay later (speed * delay).
        for speed in (30.0, 180.0):
            s = SpasticReflex(self.m, threshold_deg=80.0, mu=0.0, gain=1.0)
            for name, ang in zip(ELBOW_FLEXORS, stretch_onsets(self.m, s, speed)):
                self.assertAlmostEqual(ang, 80.0 - speed * s.delay, delta=speed * 0.002 + 0.05, msg=(name, speed))

    def test_faster_stretch_starts_reflex_earlier(self):
        # Velocity dependence (Lance 1980): with mu > 0 the reflex starts at a more
        # flexed angle the faster the stretch; for a muscle crossing only the elbow
        # (brachialis) close to the clinical rule lambda - mu * omega.
        mu = 0.1
        onset = {}
        for speed in (30.0, 180.0):
            s = SpasticReflex(self.m, threshold_deg=80.0, mu=mu, gain=1.0)
            onset[speed] = dict(zip(ELBOW_FLEXORS, stretch_onsets(self.m, s, speed)))
        for name in ELBOW_FLEXORS:
            self.assertGreater(onset[180.0][name], onset[30.0][name], name)
        for speed in (30.0, 180.0):
            expected = 80.0 + mu * speed - speed * DELAY
            self.assertAlmostEqual(onset[speed]["BRA"], expected, delta=0.1 * mu * speed + speed * 0.002 + 0.1)

    def test_validation_of_parameters(self):
        with self.assertRaises(ValueError):
            SpasticReflex(self.m, 90, -0.1, 1.0)
        with self.assertRaises(KeyError):
            SpasticReflex(self.m, 90, 0.1, 1.0, muscles=("NOPE",))


DELAY = 0.030


class TestMyoSuiteEnv(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ.setdefault("MUJOCO_GL", "osmesa")
        import gymnasium as gym
        import myosuite  # noqa: F401
        cls.make = staticmethod(lambda: gym.make("myoArmReachRandom-v0"))

    def _ctrl_after_step(self, env, elbow_deg, stage=None):
        base = env.unwrapped
        env.reset(seed=0)
        if stage is not None:
            stage.reset()
        m, d = base.model, base.data
        j = [k for k in range(m.njnt) if mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_JOINT, k).startswith("elbow_flexion")][0]
        d.qpos[m.jnt_qposadr[j]] = np.radians(elbow_deg)
        d.qvel[:] = 0
        mujoco.mj_forward(m, d)
        env.step(np.zeros(env.action_space.shape))
        return d.ctrl.copy()

    def test_reflex_inside_myosuite_env(self):
        plain = self.make()
        m = plain.unwrapped.model
        ref = self._ctrl_after_step(plain, 10.0)
        s = SpasticReflex(m, threshold_deg=60.0, mu=0.0, gain=2.0)
        env = wrap(self.make(), s)
        got = self._ctrl_after_step(env, 10.0, s)            # elbow at 10 deg: flexors stretched past 60 deg threshold
        self.assertTrue(np.all(got[s.ids] > ref[s.ids]))
        others = np.setdiff1d(np.arange(m.nu), s.ids)
        np.testing.assert_allclose(got[others], ref[others])
        got = self._ctrl_after_step(env, 100.0, s)           # flexed: below threshold, nothing added
        ref = self._ctrl_after_step(plain, 100.0)
        np.testing.assert_allclose(got, ref)


if __name__ == "__main__":
    unittest.main()
