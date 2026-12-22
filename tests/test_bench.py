"""Test-bench runner (bench.runner) and the baseline controllers (bench/controllers)."""
import glob
import os
import tempfile
import unittest
from unittest import mock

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
        e, core = R.model_kwargs("stroke", "linear-excess"), R.model_kwargs("stroke", "linear")
        self.assertEqual((e["synergy_mode"], set(e["synergy"].values())), ("linear", {R.EXCESS_GAIN}))
        self.assertEqual(core["synergy"], R.D.DEFICITS["stroke"]["synergy"])     # the core is untouched
        u = R.model_kwargs("stroke", "linear-uniform")         # uniform weakness, core synergy
        self.assertEqual((u["weakness"], u["synergy_mode"]), ("uniform", "linear"))
        self.assertEqual(u["synergy"], R.D.DEFICITS["stroke"]["synergy"])
        self.assertEqual(core["weakness"], R.D.WEAKNESS_PROFILE)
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
        self.assertEqual(R.resolve_selection(R.build_parser().parse_args(["run", "x.py"]))["synergy"], ["linear"])
        self.assertEqual(inspect.signature(R.run).parameters["modes"].default, ("linear",))


def _write(d, name, body):
    path = os.path.join(d, name)
    with open(path, "w") as f:
        f.write(body)
    return path


class TestControllerValidation(unittest.TestCase):
    """Broken user controllers give a one-line ControllerError naming the file, before any solve
    (probe posture) or, at a posture where the law fails, as that solve's recorded error."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.probe = {ph: R.probe_posture(ph) for ph in ("pick", "drink")}

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def assertControllerError(self, fn, *parts):
        with self.assertRaises(R.ControllerError) as cm:
            fn()
        msg = str(cm.exception)
        self.assertNotIn("\n", msg)
        for p in parts:
            self.assertIn(p, msg)
        return msg

    def check(self, law, phase="drink", src="ctrl.py"):
        P, x = self.probe[phase]
        return R._assist_at(P, R.CheckedLaw(law, src), x)

    def test_probe_names(self):
        """The probe postures have the documented coordinates (BENCH_GUIDE §3)."""
        pick = ("trunk_forward_lean", "trunk_lateral_lean", "trunk_axial_rotation", "elv_angle", "shoulder_elv",
                "shoulder_rot", "elbow_flexion", "pro_sup", "flexion", "deviation")
        self.assertEqual(self.probe["pick"][0].names, pick)
        self.assertEqual(self.probe["drink"][0].names, pick[:8] + ("neck_flexion",) + pick[8:])

    def test_load_errors(self):
        d = self.tmp.name
        f = _write(d, "no_entry.py", "NAME = 'x'\n")
        self.assertControllerError(lambda: R.load_controller(f), f, "neither assist nor make_assist")
        f = _write(d, "import_fails.py", "import no_such_module_xyz\n")
        self.assertControllerError(lambda: R.load_controller(f), f, "ModuleNotFoundError")
        f = _write(d, "factory_fails.py", "def make_assist():\n    return 1 / 0\n")
        self.assertControllerError(lambda: R.load_controller(f), f, "make_assist() raised ZeroDivisionError")
        f = _write(d, "not_callable.py", "assist = 3.0\n")
        self.assertControllerError(lambda: R.load_controller(f), f, "must be a callable")
        f = os.path.join(d, "missing.py")
        self.assertControllerError(lambda: R.load_controller(f), f, "no such controller file")

    def test_bad_return_values(self):
        cases = ((lambda P, x: [("shoulder_elv", 1.0)], "must return a dict"),
                 (lambda P, x: 1.0, "must return a dict"),
                 (lambda P, x: {"no_such_joint": 1.0}, "unknown joint 'no_such_joint'"),
                 (lambda P, x: {3: 1.0}, "joint names must be strings"),
                 (lambda P, x: {"shoulder_elv": float("nan")}, "'shoulder_elv' is not finite"),
                 (lambda P, x: {"shoulder_elv": np.inf}, "is not finite"),
                 (lambda P, x: {"shoulder_elv": "2"}, "must be one real number"),
                 (lambda P, x: {"shoulder_elv": np.ones(2)}, "must be one real number"),
                 (lambda P, x: {"shoulder_elv": 1j}, "must be one real number"),
                 (lambda P, x: {"shoulder_elv": None}, "must be one real number"),
                 (lambda P, x: {"shoulder_elv": 1 / 0}, "raised ZeroDivisionError"),
                 (lambda P, x: {"shoulder_elv": x[P.names.index("nope")]}, "raised ValueError"))
        for law, part in cases:
            with self.subTest(part=part):
                self.assertControllerError(lambda: self.check(law), "ctrl.py: ", part)

    def test_joint_rules(self):
        """neck_flexion at Pick (no neck) and a pinned finger joint are refused with a hint."""
        self.assertControllerError(lambda: self.check(lambda P, x: {"neck_flexion": 1.0}, "pick"),
                                   "unknown joint 'neck_flexion'", "guard it", "Pick")
        self.assertControllerError(lambda: self.check(lambda P, x: {"mcp2_flexion": 1.0}), "pinned")
        # accepted: numpy scalars, ints, 0-d arrays, a dependent shoulder-rhythm joint, a held wrist
        out = self.check(lambda P, x: {"shoulder_elv": np.float32(1), "elbow_flexion": 2, "flexion": np.array(0.5),
                                       "sternoclavicular_r2": 0.1})
        self.assertEqual(out, {"shoulder_elv": 1.0, "elbow_flexion": 2.0, "flexion": 0.5, "sternoclavicular_r2": 0.1})

    def test_shipped_controllers_pass_probe(self):
        for f in sorted(glob.glob(os.path.join(CONTROLLERS, "*.py"))):
            R.check_controller(R.load_controller(f)[0], f, ("pick", "drink"))

    def test_run_refuses_before_any_solve(self):
        """run() and the CLI stop with the one-line error before building the pool or the cache."""
        f = _write(self.tmp.name, "nan_law.py", "def assist(P, x):\n    return {'shoulder_elv': float('nan')}\n")
        with mock.patch.object(R, "ProcessPoolExecutor", side_effect=AssertionError("pool started")), \
                mock.patch.object(R, "code_version", side_effect=AssertionError("cache touched")):
            self.assertControllerError(lambda: R.run(f, phases=("drink",)), f, "not finite")
            with self.assertRaises(SystemExit) as cm:
                R.main(["run", f, "--phases", "drink"])
            self.assertIn(f, str(cm.exception.code))
            self.assertIn("not finite", str(cm.exception.code))

    def test_failure_at_one_posture_fails_that_solve_only(self):
        """A law that breaks at some posture the solver visits: R.solve records the failure (it
        never raises), with the file and the problem in rec["error"]."""
        f = _write(self.tmp.name, "breaks_high.py",
                   "def assist(P, x):\n    q = x[P.names.index('shoulder_elv')]\n"
                   "    return {'shoulder_elv': 1.0 if q < 1.0 else float('inf')}\n")
        law = R._law(f)
        P, x = R.probe_posture("drink")

        def fake_predict(task, phase, *a, assist=None, **kw):
            for q in (0.5, 1.5):                         # the second posture breaks the law
                x2 = x.copy()
                x2[P.names.index("shoulder_elv")] = q
                P.statics(x2)
            raise AssertionError("not reached")
        with mock.patch.object(R.D, "trial_tasks", return_value={}), \
                mock.patch.object(R.D, "predict", side_effect=fake_predict):
            P.assist = law
            rec = R.solve("stroke", "S0_12_1", "drink", "linear", law)
        self.assertFalse(rec["ok"])
        self.assertTrue(rec["error"].startswith("ControllerError: " + f))
        self.assertIn("'shoulder_elv' is not finite", rec["error"])
        self.assertIn("ControllerError", R.summary_md(
            pd.DataFrame([dict(rec, base_ok=True, base_error="", mode="linear")]), pd.DataFrame(), "t", "",
            dict(groups=("stroke",), phases=("drink",), trials="first", modes=("linear",), out="t"), "v"))


class TestInputs(unittest.TestCase):
    def test_missing_inputs(self):
        with self.assertRaises(R.BenchError) as cm:
            R.check_inputs([])
        self.assertIn("no cohort trials", str(cm.exception))
        with self.assertRaises(R.BenchError) as cm:
            R.check_inputs([("stroke", "S0_99_9")])
        self.assertIn("2 input file(s) missing", str(cm.exception))
        self.assertIn("python -m myohemi.kinematics.ik", str(cm.exception))
        self.assertNotIsInstance(cm.exception, R.ControllerError)


class TestQuickAndShift(unittest.TestCase):
    def test_quick_cli(self):
        with self.assertRaises(SystemExit):                # --quick fixes the selection
            with mock.patch("sys.stderr"):
                R.main(["run", "x.py", "--quick", "--groups", "healthy"])
        self.assertTrue(R.build_parser().parse_args(["run", "x.py", "--quick"]).quick)

    def test_quick_selection(self):
        if not R.D.cohort_trials("stroke"):
            self.skipTest("no kinematic data")
        q = R.quick_selection()
        self.assertEqual((q["groups"], q["phases"], q["modes"]), (("stroke",), ("drink",), ("linear",)))
        self.assertEqual(q["trial_list"], {"stroke": R.D.cohort_trials("stroke", first_only=True)[:1]})

    def test_arm_shift_and_summary(self):
        row = dict(delta_x_shoulder_elv=-12.0, delta_x_elbow_flexion=3.0, delta_x_trunk_lateral_lean=40.0)
        self.assertEqual(R.arm_shift(row), dict(arm_shift_deg=12.0, arm_shift_coord="shoulder_elv"))
        self.assertTrue(np.isnan(R.arm_shift({})["arm_shift_deg"]))
        S = pd.DataFrame([dict(group="stroke", subject=s, trial=f"{s}_12_1", phase="drink", mode="linear", ok=True,
                               base_ok=True, cost=1.0, base_cost=2.0, delta_cost=-1.0, error="", base_error="",
                               **R.arm_shift(dict(delta_x_shoulder_elv=d)))
                          for s, d in (("S1", 4.0), ("S2", 15.0), ("S3", 8.0))])
        args = dict(groups=("stroke",), phases=("drink",), trials="first", modes=("linear",), out="t", quick=True)
        md = R.summary_md(S, pd.DataFrame(), "t", "", args, "v")
        self.assertTrue(md.startswith(f"> **{R.QUICK_NOTE}**"))
        self.assertIn("median 8.0°, max 15.0° (shoulder_elv, S2_12_1); 1/3 solves moved more than 10°", md)


if __name__ == "__main__":
    unittest.main()
