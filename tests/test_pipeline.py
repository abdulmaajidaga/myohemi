"""
Regression tests for the IK pipeline.

    python -m unittest discover tests        # or: pytest tests

The reference-trial test needs data/kinematic/ (gitignored) and takes ~30 s;
it is skipped when the mocap is not present.
"""
import hashlib
import json
import os
import re
import tempfile
import unittest

import numpy as np
import pandas as pd

from myohemi.utils.config import get_path, get_project_root

ROOT = get_project_root()
MODEL = get_path("mujoco_arm_model")
BODY = os.path.join(ROOT, "src/myohemi/models/myo_sim/arm/assets/myoarm_body.xml")
REF_CSV = os.path.join(get_path("data_stroke"), "S5_12_1.csv")

# Update together, deliberately, when the IK is meant to change.
# Keep CLAUDE.md "Verifying a change to the IK" in sync.
REF_SHA256 = "1da4b2133a33bed4045eefe9336162fd1ce879424486a31047c4c2435c7c6773"
REF_MEAN_ERR_MM = 23.5802
REF_PER_MARKER_MM = {"V_Shoulder": 3.74, "V_Elbow": 5.56, "V_Wrist": 14.06, "V_Vector": 16.98}

# The original (manuscript) method, kept reproducible for the fair-baseline
# comparison: scaling="arm", recover=False, anchor_shoulder=False, alignment="arm".
ORIGINAL = dict(scaling="arm", recover=False, anchor_shoulder=False, alignment="arm")
ORIGINAL_SHA256 = "9e538e1763c5e870f57b28304eecdad6a14844c855cff578903dc74e9d679602"


def read_mot(path):
    with open(path) as f:
        lines = f.read().splitlines()
    return pd.read_csv(path, sep="\t", skiprows=lines.index("endheader") + 1)


@unittest.skipUnless(os.path.exists(REF_CSV), "needs data/kinematic/ (gitignored mocap)")
class TestReferenceTrial(unittest.TestCase):
    """End-to-end: raw CSV -> TRC -> MOT on S5_12_1 must be bit-identical."""

    @classmethod
    def setUpClass(cls):
        from contextlib import redirect_stdout
        from myohemi.data.convert_csv2trc import convert
        from myohemi.kinematics.ik_clean import run_ik

        cls.tmp = tempfile.TemporaryDirectory()
        trc = os.path.join(cls.tmp.name, "S5_12_1.trc")      # no <group>/trc layout:
        cls.mot = os.path.join(cls.tmp.name, "S5_12_1.mot")  # csv_path is passed instead
        with open(os.devnull, "w") as null, redirect_stdout(null):
            convert(REF_CSV, trc)
            cls.stats = run_ik(MODEL, trc, cls.mot, csv_path=REF_CSV)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_trunk_prescription_applied(self):
        # The failure mode this guards: CSV not found -> trunk silently zero.
        self.assertTrue(self.stats["cs_trunk"])

    def test_mean_error(self):
        self.assertAlmostEqual(self.stats["mean_err_mm"], REF_MEAN_ERR_MM, places=3)

    def test_per_marker_error(self):
        for k, v in REF_PER_MARKER_MM.items():
            self.assertAlmostEqual(self.stats[f"{k}_mm"], v, places=1, msg=k)

    def test_mot_bit_identical(self):
        with open(self.mot, "rb") as f:
            digest = hashlib.sha256(f.read()).hexdigest()
        self.assertEqual(digest, REF_SHA256,
                         "IK output changed. If intended, update REF_* here and in CLAUDE.md.")

    def test_unobservable_joints_pinned(self):
        from myohemi.kinematics.ik_clean import PINNED_JOINTS
        q = read_mot(self.mot)
        for j in PINNED_JOINTS:
            self.assertTrue((q[j] == 0).all(), j)
        self.assertTrue((q["trunk_lateral_lean"] == 0).all())
        self.assertGreater(q["trunk_forward_lean"].abs().max(), 0.0)

    def test_rest_pose_is_anatomical(self):
        # Upright alignment: hand on the table in front means the upper arm is
        # forward-flexed at rest (sagittal plane, well clear of the shoulder_elv=0
        # singularity the original arm-based alignment parked every trial at).
        q = read_mot(self.mot)
        self.assertAlmostEqual(np.degrees(q["elv_angle"].iloc[0]), 90, delta=20)
        self.assertGreater(np.degrees(q["shoulder_elv"].min()), 30)


@unittest.skipUnless(os.path.exists(REF_CSV), "needs data/kinematic/ (gitignored mocap)")
class TestOriginalMethod(unittest.TestCase):
    def test_original_method_still_bit_identical(self):
        from contextlib import redirect_stdout
        from myohemi.data.convert_csv2trc import convert
        from myohemi.kinematics.ik_clean import run_ik
        with tempfile.TemporaryDirectory() as tmp:
            trc, mot = os.path.join(tmp, "S5_12_1.trc"), os.path.join(tmp, "S5_12_1.mot")
            with open(os.devnull, "w") as null, redirect_stdout(null):
                convert(REF_CSV, trc)
                run_ik(MODEL, trc, mot, csv_path=REF_CSV, **ORIGINAL)
            with open(mot, "rb") as f:
                self.assertEqual(hashlib.sha256(f.read()).hexdigest(), ORIGINAL_SHA256)


class TestVirtualJoints(unittest.TestCase):
    def test_shoulder_is_centroid_of_all_three_acromial_markers(self):
        # Regression: Z once averaged SA_1, SA_3, SA_3.
        from myohemi.data.convert_csv2trc import calculate_virtual_joints
        markers = ["WRA", "WRB", "ELB_L", "ELB_M", "SA_1", "SA_2", "SA_3",
                   "CS_1", "CS_2", "CS_3", "CS_4"]
        cols = pd.MultiIndex.from_product([markers, ["X", "Y", "Z"]])
        df = pd.DataFrame(np.zeros((1, len(cols))), columns=cols)
        for ax, (a, b, c) in zip("XYZ", [(1, 2, 3), (4, 5, 6), (7, 8, 30)]):
            df[("SA_1", ax)], df[("SA_2", ax)], df[("SA_3", ax)] = a, b, c
        out = calculate_virtual_joints(df)
        for ax, want in zip("XYZ", [2.0, 5.0, 15.0]):
            self.assertAlmostEqual(out[("V_Shoulder", ax)].iloc[0], want, msg=ax)


class TestModel(unittest.TestCase):
    def test_joint_ranges_match_myosuite(self):
        # Our body file may add marker sites, never change MyoSuite's joint ranges.
        import myosuite
        upstream = os.path.join(os.path.dirname(myosuite.__file__),
                                "envs/myo/assets/arm/assets/myoarm_body.xml")
        pat = re.compile(r'<joint[^>]*name="([^"]+)"[^>]*range="([^"]+)"')
        with open(BODY) as a, open(upstream) as b:
            ours, theirs = dict(pat.findall(a.read())), dict(pat.findall(b.read()))
        self.assertEqual(ours, theirs)

    def test_trunk_model_loads(self):
        import mujoco
        m = mujoco.MjModel.from_xml_path(MODEL)
        self.assertEqual((m.njnt, m.nu), (40, 63))
        for s in ["V_Shoulder", "V_Elbow", "V_Wrist", "V_Vector", "CS_1", "CS_2", "CS_3", "CS_4"]:
            self.assertNotEqual(mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_SITE, s), -1, s)


@unittest.skipUnless(os.path.exists(REF_CSV), "needs data/kinematic/ (gitignored mocap)")
class TestTrialDiscovery(unittest.TestCase):
    def test_counts_and_subfolders_excluded(self):
        from myohemi.kinematics.batch import find_trials, subject_of
        # 15_12_1 (no ELB_M at all) was moved to healthy/corrupted/ on 2026-11-18.
        self.assertEqual(len(find_trials(include_excluded=True)), 76)
        self.assertNotIn("15_12_1", [t for _, t, _ in find_trials(include_excluded=True)])
        trials = find_trials()
        groups = [g for g, _, _ in trials]
        self.assertEqual((groups.count("stroke"), groups.count("healthy")), (24, 52))
        self.assertEqual(len({subject_of(t) for g, t, _ in trials if g == "stroke"}), 9)
        self.assertEqual(len({subject_of(t) for g, t, _ in trials if g == "healthy"}), 18)
        self.assertTrue(all(os.path.dirname(p) == get_path(f"data_{g}") for g, _, p in trials))

    def test_every_trial_has_phase_labels(self):
        from myohemi.kinematics.batch import find_trials
        for g in ("stroke", "healthy"):
            with open(get_path(f"phase_indices_{g}")) as f:
                labels = json.load(f)
            for _, t, _ in find_trials([g], include_excluded=True):
                self.assertEqual(len(labels.get(t + ".csv", [])), 3, t)


if __name__ == "__main__":
    unittest.main()


@unittest.skipUnless(os.path.exists(REF_CSV), "needs data/kinematic/ (gitignored mocap)")
class TestLandmarkAngles(unittest.TestCase):
    """Stage 3b on one subject (S5): verified facts hold and angles are continuous."""

    @classmethod
    def setUpClass(cls):
        import glob
        from myohemi.data.preprocess import read_raw, rebuild_marker
        from myohemi.kinematics.landmark_angles import subject_gh, trial_angles, heading_frame
        with open(get_path("phase_indices_stroke")) as f:
            cls.phase = json.load(f)
        paths = sorted(glob.glob(os.path.join(get_path("data_stroke"), "S5_*.csv")))
        Ms = []
        for p in paths:
            M = read_raw(p)
            _, _, info = rebuild_marker(M)
            M["ELB_M"] = info["pred"]
            Ms.append(M)
        cls.ghs, cls.ginfo = subject_gh(Ms)
        cls.M, cls.gh = Ms[0], cls.ghs[0]
        cls.i0, cls.i1, _ = cls.phase["S5_12_1.csv"]
        cls.rest = np.arange(len(cls.gh)) < cls.i0
        cls.A = trial_angles(cls.M, cls.gh, cls.rest)
        cls.H = heading_frame(cls.M, cls.rest)

    def test_heading_points_at_the_resting_hand(self):
        hand = 0.5 * (self.M["WRA"] + self.M["WRB"])[self.rest].mean(axis=0) - self.gh[self.rest].mean(axis=0)
        self.assertGreater(hand @ self.H[:, 0], 200)

    def test_shoulder_centre_repeatable(self):
        self.assertLess(self.ginfo["gh_loo_spread_mm"], 15)

    def test_trunk_zero_at_rest(self):
        for c in ("trunk_flexion", "trunk_lateral", "trunk_axial"):
            self.assertLess(abs(self.A[c][self.rest].mean()), 0.5, c)

    def test_angles_continuous(self):
        for c in ("humerus_elevation", "humerus_plane", "humerus_axial", "elbow_flexion", "forearm_pronation"):
            self.assertLess(self.A[c].diff().abs().max(), 5, c)

    def test_forearm_between_supination_and_pronation(self):
        # Grasping a glass on a table: forearm between neutral-ish and pronated.
        p = self.A.forearm_pronation[self.rest].mean()
        self.assertTrue(20 < p < 180, p)

    def test_drinking_flexes_elbow_and_raises_arm(self):
        at = lambda c, i: self.A[c].iloc[max(i - 20, 0):i + 20].mean()
        self.assertGreater(at("elbow_flexion", self.i1) - self.A.elbow_flexion[self.rest].mean(), 30)
        self.assertGreater(at("humerus_elevation", self.i1) - self.A.humerus_elevation[self.rest].mean(), 5)


@unittest.skipUnless(os.path.exists(REF_CSV), "needs data/kinematic/ (gitignored mocap)")
class TestAcromionLabels(unittest.TestCase):
    def test_position_rule_changes_exactly_the_five_swapped_trials(self):
        from myohemi.data.audit import list_trials, read_raw
        from myohemi.data.preprocess import assign_acromion_by_position
        changed = sorted(os.path.basename(p)[:-4] for _, _, p in list_trials()
                         if assign_acromion_by_position(read_raw(p)))
        self.assertEqual(changed, ["03_12_2", "03_12_4", "04_12_4", "06_12_2", "06_12_4"])


    def test_forearm_rule_renames_right_arms_only(self):
        from myohemi.data.audit import list_trials, read_raw
        from myohemi.data.preprocess import assign_forearm_by_position
        for _, folder, p in list_trials():
            left = "tl = left" in folder
            self.assertEqual(bool(assign_forearm_by_position(read_raw(p))), not left, p)


@unittest.skipUnless(os.path.exists(REF_CSV), "needs data/kinematic/ (gitignored mocap)")
class TestStage4IK(unittest.TestCase):
    """Stage-4 IK on subject S5: fit quality, joint limits, and agreement with stage 3."""

    @classmethod
    def setUpClass(cls):
        import glob
        import myohemi.kinematics.ik as ik
        from myohemi.kinematics.landmark_angles import subject_gh
        cls.ik = ik
        paths = sorted(glob.glob(os.path.join(get_path("data_stroke"), "S5_*.csv")))
        cls.trials = ik.load_subject(paths)
        ph = ik._phase()
        cls.rests = []
        for t, M in cls.trials.items():
            r = np.zeros(len(M["WRA"]), bool)
            r[:ph[t + ".csv"][0]] = True
            cls.rests.append(r)
        ghs, _ = subject_gh(list(cls.trials.values()))
        cls.model, cls.kin, cls.info = ik.calibrate(cls.trials, ghs, cls.rests)
        M, rest = cls.trials["S5_12_1"], cls.rests[0]
        cls.A, cls.res = ik.track(cls.kin, M, rest, ik.rest_pose(cls.kin, M, rest))

    def test_marker_fit(self):
        self.assertLess(np.sqrt(np.nanmean(self.res ** 2)), 6.0)

    def test_scaling_plausible(self):
        self.assertTrue(0.8 < self.info["s_upper"] < 1.25 and 0.8 < self.info["s_fore"] < 1.25)

    def test_girdle_rhythm_except_sternoclavicular(self):
        import mujoco
        m, d = self.kin.m, self.kin.d
        jid = lambda n: m.jnt_qposadr[mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_JOINT, n)]
        names = self.kin.names
        self.assertIn("sternoclavicular_r2", names)            # free by default
        x = self.A.iloc[100][names].values.astype(float)
        for i, c in enumerate(names):
            x[i] = x[i] / 1000.0 if c.startswith("root_t") else np.radians(x[i])
        self.kin.set(x)
        # the other couplings still hold exactly, e.g. acromioclavicular_r3 = 0.396 * shoulder_elv
        self.assertAlmostEqual(d.qpos[jid("acromioclavicular_r3")], 0.396 * d.qpos[jid("shoulder_elv")], places=9)

    def test_trunk_matches_plate(self):
        p = os.path.join(get_path("output_dir"), "angles", "stroke", "S5_12_1.csv")
        if not os.path.exists(p):
            self.skipTest("stage-3 angles not generated")
        L, n, i0 = pd.read_csv(p), None, self.rests[0].sum()
        n = min(len(L), len(self.A))
        a = self.A.trunk_forward_lean.values[:n] - self.A.trunk_forward_lean.values[:i0].mean()
        self.assertGreater(np.corrcoef(a, L.trunk_flexion.values[:n])[0, 1], 0.99)

    def test_elbow_matches_landmarks(self):
        L = pd.read_csv(os.path.join(get_path("output_dir"), "angles", "stroke", "S5_12_1.csv")) \
            if os.path.exists(os.path.join(get_path("output_dir"), "angles", "stroke", "S5_12_1.csv")) else None
        if L is None:
            self.skipTest("stage-3 angles not generated")
        n = min(len(L), len(self.A))
        self.assertGreater(np.corrcoef(self.A.elbow_flexion[:n], L.elbow_flexion[:n])[0, 1], 0.99)
