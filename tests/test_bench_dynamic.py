"""Dynamic bench CLI (bench.dynamic, design B): the run path on a mocked plan (fixed endpoints, short
movement; no call to A's posture solver, no data), the law-to-policy wrapper, the plan cache key."""
import os
import subprocess
import sys
import tempfile
import unittest
import warnings

import numpy as np

warnings.filterwarnings("ignore", message="Attaching a spec")

from myohemi.bench import dynamic as BD  # noqa: E402
from myohemi.bench.runner import ControllerError  # noqa: E402
from myohemi.envs.drink_env import DrinkExoEnv, gravity_support_policy  # noqa: E402

CTRL = os.path.join(os.path.dirname(__file__), "..", "src", "myohemi", "bench", "controllers")
X_SIP = np.radians([2, -5, -8, 40, 70, 20, 125, 30, 20, 0, 0])
MOCK = dict(endpoints=(X_SIP, X_SIP), T=0.0, hold=0.08)     # a short hold: the inner solve stays warm


class TestDynamicBench(unittest.TestCase):
    def test_run_path_mocked_plan(self):
        S, md, TS = BD.run_dynamic(os.path.join(CTRL, "gravity50.py"), groups=("healthy",), jobs=1,
                                   trials={"healthy": [None]}, env_kwargs=MOCK, write=False)
        self.assertEqual(len(S), 1)
        r = S.iloc[0]
        self.assertTrue(r.ok and r.base_ok, r.get("error"))
        self.assertEqual(r.plan, "fixed")
        self.assertLess(r.delta_effort_integral, 0.0)            # support lowers the effort (same sign as A)
        self.assertLess(r.delta_costA_hold_mean, 0.0)            # and A's cost rate in the hold
        self.assertGreater(r.exo_peak_Nm, 0.0)
        self.assertIn("Dynamic test-bench scorecard (design B): gravity50", md)
        self.assertIn("What B can and cannot claim", md)
        self.assertIn("healthy/None/fixed/tau_exo", TS)
        self.assertEqual(TS["healthy/None/fixed/tau_exo"].shape, (8, 5))

    def test_none_controller_zero_change(self):
        S, _, _ = BD.run_dynamic(os.path.join(CTRL, "none.py"), groups=("healthy",), jobs=1,
                                 trials={"healthy": [None]}, env_kwargs=MOCK, write=False)
        self.assertEqual(S.iloc[0].delta_effort_integral, 0.0)

    def test_law_policy_equals_gravity_support_policy(self):
        env = DrinkExoEnv("healthy", endpoints=(X_SIP, X_SIP), T=0.0, hold=0.05)
        law = BD.load_dynamic_controller(os.path.join(CTRL, "gravity50.py"))[0]
        obs, _ = env.reset()
        np.testing.assert_allclose(BD.law_policy(env, law)(obs), gravity_support_policy(env, 0.5)(obs), atol=1e-12)

    def test_plan_key_stable_and_bad_joint(self):
        with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False) as f:
            f.write("def assist(P, x):\n    return {'trunk_forward_lean': 1.0}\n")
        try:
            law = BD.load_dynamic_controller(f.name)[0]
            self.assertTrue(repr(law).startswith("CheckedLaw(file-sha1:"))   # no memory address in the key
            self.assertEqual(repr(law), repr(BD.load_dynamic_controller(f.name)[0]))
            env = DrinkExoEnv("healthy", endpoints=(X_SIP, X_SIP), T=0.0, hold=0.05)
            obs, _ = env.reset()
            with self.assertRaises(ControllerError):
                BD.law_policy(env, law)(obs)
        finally:
            os.unlink(f.name)
        g = BD.load_dynamic_controller(os.path.join(CTRL, "gravity50.py"))[0]
        self.assertEqual(repr(g), "CheckedLaw(GravitySupport(0.5, joints=('shoulder_elv',)))")

    def test_cli_dispatch(self):
        r = subprocess.run([sys.executable, "-m", "myohemi.bench", "run-dynamic", "--help"], capture_output=True,
                           text=True, env={**os.environ, "OMP_NUM_THREADS": "1"})
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("--replan", r.stdout)
        with self.assertRaises(SystemExit):
            BD.main([os.path.join(CTRL, "gravity50.py"), "--quick", "--replan"])


if __name__ == "__main__":
    unittest.main()
