"""Test-bench runner (bench.runner) and the baseline controllers (bench/controllers)."""
import glob
import os
import unittest

import mujoco
import numpy as np
import pandas as pd

from myohemi.bench import runner as R
from myohemi.bench.assist import ConstantTorque, GravitySupport
from myohemi.controller.posture import Posture
from myohemi.models.seated import seated_model

CONTROLLERS = os.path.join(os.path.dirname(R.__file__), "controllers")
X = np.radians([5, 2, 3, 60, 50, 10, 90, 20])


class TestControllers(unittest.TestCase):
    def test_load_all(self):
        files = sorted(glob.glob(os.path.join(CONTROLLERS, "*.py")))
        names = {os.path.basename(f)[:-3] for f in files}
        self.assertTrue({"none", "gravity50", "gravity100", "elbow_extension_assist"} <= names)
        for f in files:
            law, name, desc = R.load_controller(f)
            self.assertEqual(name, os.path.basename(f)[:-3])
            self.assertTrue(desc)
            self.assertTrue(law is None or callable(law))
        self.assertIsNone(R.load_controller(os.path.join(CONTROLLERS, "none.py"))[0])
        law = R.load_controller(os.path.join(CONTROLLERS, "gravity50.py"))[0]
        self.assertIsInstance(law, GravitySupport)
        self.assertEqual((law.fraction, law.joints), (0.5, ("shoulder_elv",)))

    def test_elbow_extension_sign(self):
        """-2 N m on elbow_flexion assists extension: less triceps, more elbow flexor drive at a
        flexed elbow holding a glass."""
        law = R.load_controller(os.path.join(CONTROLLERS, "elbow_extension_assist.py"))[0]
        self.assertEqual(law.torques, {"elbow_flexion": -2.0})
        m = seated_model(glass_mass=0.25)
        ids = lambda names: [list(Posture(m).act).index(mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_ACTUATOR, n))
                             for n in names]
        tri, flex = ids(("TRIlong", "TRIlat", "TRImed")), ids(("BIClong", "BICshort", "BRA", "BRD"))
        a0 = Posture(m, w=1.0).activations(X)[0]
        a1 = Posture(m, w=1.0, assist=law).activations(X)[0]
        self.assertGreater(a1[flex].sum(), a0[flex].sum())
        self.assertLessEqual(a1[tri].sum(), a0[tri].sum() + 1e-9)


class TestRunnerParts(unittest.TestCase):
    def test_multiple_optima(self):
        names = ["trunk_forward_lean"] + list(R.ARM)
        best = np.zeros(len(names))
        near = dict(x=best + np.radians(3), cost=1.01, ok=True)            # same branch
        other = dict(x=best + np.radians([0, 0, 25, 0, 0, 0]), cost=1.04, ok=True)
        dear = dict(x=best + np.radians([0, 0, 25, 0, 0, 0]), cost=1.2, ok=True)
        bad = dict(x=best + np.radians([0, 0, 25, 0, 0, 0]), cost=1.0, ok=False)
        self.assertFalse(R.multiple_optima([near, dear, bad], best, 1.0, names)[0])
        flag, n, dmax, gap = R.multiple_optima([near, other, dear], best, 1.0, names)
        self.assertTrue(flag)
        self.assertEqual(n, 1)
        self.assertAlmostEqual(dmax, 25.0)
        self.assertAlmostEqual(gap, 0.04)
        trunk = dict(x=best + np.radians([30, 0, 0, 0, 0, 0]), cost=1.0, ok=True)   # trunk only: not arm
        self.assertFalse(R.multiple_optima([trunk], best, 1.0, names)[0])

    def test_model_kwargs(self):
        h, s = R.model_kwargs("healthy", "none"), R.model_kwargs("stroke", "saturating")
        self.assertIsNone(h["weakness"])
        self.assertNotIn("synergy", h)
        self.assertEqual(s["weakness"], R.D.WEAKNESS_PROFILE)
        self.assertEqual(s["synergy"], R.D.DEFICITS["stroke"]["synergy"])
        self.assertEqual(s["synergy_mode"], "saturating")
        for kw in (h, s):
            self.assertEqual(kw["rim_height"], R.D.RIM_HEIGHT_FROZEN)
            self.assertEqual(kw["neck_deg"], R.D.NECK_CORE)

    def test_summary(self):
        """summary_md on a synthetic scorecard: changes as subject means, failures and flags warned."""
        rows = []
        for i, (subj, d_elv, ok) in enumerate((("S1", 2.0, True), ("S2", 4.0, True), ("S3", 99.0, False))):
            rows.append(dict(group="stroke", subject=subj, trial=f"{subj}_12_1", phase="drink", mode="linear",
                             ok=ok, base_ok=True, cost=1.0, base_cost=2.0, delta_cost=-1.0,
                             pred_shoulder_elv=60 + d_elv, base_pred_shoulder_elv=60.0, delta_pred_shoulder_elv=d_elv,
                             assist_peak_Nm=3.0, base_assist_peak_Nm=0.0, delta_assist_peak_Nm=3.0,
                             multiple_optima=(i == 1), n_alt_optima=int(i == 1), alt_optimum_arm_deg=30.0,
                             alt_optimum_cost_frac=0.02, base_multiple_optima=False, error="", base_error="",
                             residual=0.0 if ok else 5.0, wrist_error_mm=0.0, message="m",
                             synergy_converged=True, base_synergy_converged=True,
                             max_drive=1.2 if i == 0 else 0.9, max_drive_muscle="BIClong", n_drive_gt1=int(i == 0),
                             base_max_drive=0.8, base_max_drive_muscle="BIClong", base_n_drive_gt1=0))
        S = pd.DataFrame(rows)
        M = pd.DataFrame([dict(group="stroke", subject="S1", trial="S1_12_1", phase="drink", meas_shoulder_elv=50.0),
                          dict(group="healthy", subject="H1", trial="H1_12_1", phase="drink", meas_shoulder_elv=70.0)])
        md = R.summary_md(S, M, "t", "d", dict(groups=("stroke",), phases=("drink",), trials="first",
                                                modes=("linear",), out="t"), "abc")
        self.assertIn("| shoulder elevation (deg) | 60.0 ± 0.0 | 63.0 ± 1.4 | 3.0 ± 1.4 | 50.0 | 70.0 |", md)
        self.assertIn("FAILED assisted: stroke S3_12_1", md)
        self.assertIn("MULTIPLE OPTIMA, assisted: stroke S2_12_1", md)
        self.assertIn("MODEL_CARD.md", md)
        self.assertIn("RECEIVED DRIVE > 1 in 1 solve(s)", md)
        self.assertIn("worst 1.200 (BIClong, assisted: stroke S1_12_1", md)
        self.assertNotIn(R.SATURATING_NOTE, md)
        md = R.summary_md(S.assign(mode="saturating"), M, "t", "d",
                          dict(groups=("stroke",), phases=("drink",), trials="first", modes=("saturating",), out="t"),
                          "abc")
        self.assertTrue(md.startswith(f"> **{R.SATURATING_NOTE}**"))

    def test_cli_default_linear(self):
        import inspect
        self.assertEqual(R.build_parser().parse_args(["run", "x.py"]).synergy, ["linear"])
        self.assertEqual(inspect.signature(R.run).parameters["modes"].default, ("linear",))


if __name__ == "__main__":
    unittest.main()
