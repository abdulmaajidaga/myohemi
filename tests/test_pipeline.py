"""
Regression tests for the pipeline: raw data -> names -> model-free angles -> IK.

    python -m unittest discover tests        # or: pytest tests

Tests that need the mocap (data/kinematic/, gitignored) are skipped without it.
The decisions these tests guard are recorded in notes/decision.md.
"""
import glob
import json
import os
import re
import unittest

import numpy as np
import pandas as pd

from myohemi.utils.config import get_path, get_project_root

ROOT = get_project_root()
HAVE_DATA = os.path.exists(os.path.join(get_path("data_stroke"), "S16_12_1.csv"))
need_data = unittest.skipUnless(HAVE_DATA, "needs data/kinematic/ (gitignored mocap)")


# ------------------------------------------------------------------ model
class TestModel(unittest.TestCase):
    def test_arm_is_upstream_myo_sim_unchanged(self):
        # The arm comes from MyoSuite's model package (myo_sim myoarm_r, pinned
        # version); our load-time renaming must not change its behaviour, and the
        # IK base adds joints without touching the arm's.
        import mujoco
        import myo_sim
        from importlib.metadata import version
        from myohemi.models.myoarm import MYO_SIM_VERSION, arm_spec, load_model
        self.assertEqual(version("myo-sim"), MYO_SIM_VERSION)
        up = myo_sim.load_spec("myoarm_r").compile()
        ours = arm_spec().compile()
        ik = load_model()
        du, do = mujoco.MjData(up), mujoco.MjData(ours)
        q = np.random.default_rng(0).uniform(up.jnt_range[:, 0], up.jnt_range[:, 1]) * 0.5
        du.qpos[:] = q
        do.qpos[:] = q
        mujoco.mj_forward(up, du)
        mujoco.mj_forward(ours, do)
        np.testing.assert_array_equal(du.ten_length, do.ten_length)
        np.testing.assert_array_equal(du.site_xpos, do.site_xpos)
        np.testing.assert_array_equal(up.actuator_gainprm, ik.actuator_gainprm)
        np.testing.assert_array_equal(up.actuator_biasprm, ik.actuator_biasprm)
        strip = lambda n: n[:-2] if n.endswith("_r") else n
        rng = {strip(mujoco.mj_id2name(up, mujoco.mjtObj.mjOBJ_JOINT, j)): up.jnt_range[j] for j in range(up.njnt)}
        for n, r in rng.items():
            np.testing.assert_array_equal(ik.jnt_range[mujoco.mj_name2id(ik, mujoco.mjtObj.mjOBJ_JOINT, n)], r, n)

    def test_segment_scaling_is_a_similarity(self):
        # Scaling both segments by s must scale the elbow lever arm of every muscle
        # that runs within them by exactly s, including where it wraps (wrap
        # surfaces scale with the segment). Unscaled must equal the plain model.
        import mujoco
        import myohemi.kinematics.ik as ik
        from myohemi.models.myoarm import load_model
        muscles = ["BRA", "BRD", "TRIlat", "TRImed", "ANC", "PT"]

        def lever_arms(m, elbow):
            d = mujoco.MjData(m)
            d.qpos[:] = m.qpos0
            jid = lambda n: mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_JOINT, n)
            d.qpos[m.jnt_qposadr[jid("shoulder_elv")]] = np.radians(20)
            d.qpos[m.jnt_qposadr[jid("elbow_flexion")]] = np.radians(elbow)
            mujoco.mj_forward(m, d)
            R = np.zeros((m.nu, m.nv))
            mujoco.mju_sparse2dense(R, d.actuator_moment, d.moment_rownnz, d.moment_rowadr, d.moment_colind)
            e = m.jnt_dofadr[jid("elbow_flexion")]
            return np.array([R[mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_ACTUATOR, x), e] for x in muscles])

        def max_forces(m, elbow):
            # full activation, at rest: force-length (active + passive) only
            d = mujoco.MjData(m)
            d.qpos[:] = m.qpos0
            jid = lambda n: mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_JOINT, n)
            d.qpos[m.jnt_qposadr[jid("shoulder_elv")]] = np.radians(20)
            d.qpos[m.jnt_qposadr[jid("elbow_flexion")]] = np.radians(elbow)
            d.act[:] = 1.0
            mujoco.mj_forward(m, d)
            return np.array([d.actuator_force[mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_ACTUATOR, x)] for x in muscles])

        base = ik.build_model(1.0, 1.0)
        plain = load_model()
        np.testing.assert_array_equal(base.actuator_lengthrange, plain.actuator_lengthrange)
        for elbow in (20, 90, 130):
            np.testing.assert_allclose(lever_arms(base, elbow), lever_arms(plain, elbow), rtol=0, atol=1e-12)
            for s in (0.88, 1.17):
                m = ik.build_model(s, s)
                np.testing.assert_allclose(lever_arms(m, elbow), s * lever_arms(base, elbow),
                                           rtol=1e-6, err_msg=f"s={s} elbow={elbow}")
                # length ranges rescaled with the segments: same force-length behaviour
                np.testing.assert_allclose(max_forces(m, elbow), max_forces(base, elbow),
                                           rtol=1e-6, err_msg=f"force s={s} elbow={elbow}")

    def test_ik_model_loads(self):
        import mujoco
        from myohemi.models.myoarm import load_model
        m = load_model()
        self.assertEqual(m.nu, 63)                                   # MyoArm's muscles
        for j in ("root_tx", "root_ty", "root_tz", "trunk_axial_rotation",
                  "trunk_lateral_lean", "trunk_forward_lean"):
            self.assertNotEqual(mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_JOINT, j), -1, j)


# ------------------------------------------------------------------ data
@need_data
class TestData(unittest.TestCase):
    def test_included_trials_are_right_arms(self):
        from myohemi.data.audit import list_trials
        from myohemi.data.audit import in_cohort
        inc = [(g, p) for g, folder, p in list_trials() if in_cohort(folder, p)]
        groups = [g for g, _ in inc]
        self.assertEqual((groups.count("stroke"), groups.count("healthy")), (18, 52))
        subj = lambda g: {os.path.basename(p).split("_")[0] for gg, p in inc if gg == g}
        self.assertEqual((len(subj("stroke")), len(subj("healthy"))), (7, 18))
        self.assertFalse({"S5", "S14"} & subj("stroke"))      # early-life strokes excluded
        left = [p for g, folder, p in list_trials() if "tl = left" in folder]
        self.assertEqual(len(left), 30)
        self.assertFalse(set(left) & {p for _, p in inc})

    def test_every_included_trial_has_phase_labels(self):
        from myohemi.data.audit import list_trials
        labels = {}
        for g in ("stroke", "healthy"):
            with open(get_path(f"phase_indices_{g}")) as f:
                labels.update(json.load(f))
        for _, folder, p in list_trials():
            if folder == "":
                self.assertEqual(len(labels.get(os.path.basename(p), [])), 3, p)

    def test_lab_frame_is_z_up(self):
        # CS_1 -> CS_2 is the plate's vertical edge (protocol Figure 3).
        from myohemi.data.audit import read_raw
        M = read_raw(os.path.join(get_path("data_stroke"), "S16_12_1.csv"))
        e = np.nanmedian(M["CS_2"] - M["CS_1"], axis=0)
        self.assertGreater(abs(e[2]) / np.linalg.norm(e), 0.8)


# ------------------------------------------------------------------ marker names
@need_data
class TestMarkerNames(unittest.TestCase):
    def test_acromion_rule_changes_exactly_the_five_swapped_trials(self):
        from myohemi.data.audit import list_trials, read_raw
        from myohemi.data.preprocess import assign_acromion_by_position
        changed = sorted(os.path.basename(p)[:-4] for _, _, p in list_trials()
                         if assign_acromion_by_position(read_raw(p)))
        self.assertEqual(changed, ["03_12_2", "03_12_4", "04_12_4", "06_12_2", "06_12_4"])

    def test_forearm_rule_renames_right_arms_only(self):
        from myohemi.data.audit import list_trials, read_raw
        from myohemi.data.preprocess import assign_forearm_by_position
        for _, folder, p in list_trials():
            self.assertEqual(bool(assign_forearm_by_position(read_raw(p))), "tl = left" not in folder, p)


# ------------------------------------------------------------------ stage 3
@need_data
class TestLandmarkAngles(unittest.TestCase):
    """Model-free angles on subject S16: verified facts hold and angles are continuous."""

    @classmethod
    def setUpClass(cls):
        from myohemi.data.preprocess import read_raw, rebuild_marker, assign_acromion_by_position
        from myohemi.kinematics.landmark_angles import subject_gh, trial_angles, heading_frame
        with open(get_path("phase_indices_stroke")) as f:
            cls.phase = json.load(f)
        Ms = []
        for p in sorted(glob.glob(os.path.join(get_path("data_stroke"), "S16_*.csv"))):
            M = read_raw(p)
            assign_acromion_by_position(M)
            _, _, info = rebuild_marker(M)
            M["ELB_M"] = info["pred"]
            Ms.append(M)
        cls.ghs, cls.ginfo = subject_gh(Ms)
        cls.M, cls.gh = Ms[0], cls.ghs[0]
        cls.i0, cls.i1, _ = cls.phase["S16_12_1.csv"]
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
        p = self.A.forearm_pronation[self.rest].mean()
        self.assertTrue(20 < p < 180, p)

    def test_drinking_flexes_elbow_and_raises_arm(self):
        at = lambda c, i: self.A[c].iloc[max(i - 20, 0):i + 20].mean()
        self.assertGreater(at("elbow_flexion", self.i1) - self.A.elbow_flexion[self.rest].mean(), 30)
        self.assertGreater(at("humerus_elevation", self.i1) - self.A.humerus_elevation[self.rest].mean(), 5)


# ------------------------------------------------------------------ stage 4
@need_data
class TestStage4IK(unittest.TestCase):
    """IK on subject S16: fit quality, model constraints, agreement with stage 3."""

    @classmethod
    def setUpClass(cls):
        import myohemi.kinematics.ik as ik
        from myohemi.kinematics.landmark_angles import subject_gh
        cls.ik = ik
        cls.trials = ik.load_subject(sorted(glob.glob(os.path.join(get_path("data_stroke"), "S16_*.csv"))))
        ph = ik._phase()
        cls.rests = []
        for t, M in cls.trials.items():
            r = np.zeros(len(M["WRA"]), bool)
            r[:ph[t + ".csv"][0]] = True
            cls.rests.append(r)
        ghs, _ = subject_gh(list(cls.trials.values()))
        cls.model, cls.kin, cls.info = ik.calibrate(cls.trials, ghs, cls.rests)
        M, rest = cls.trials["S16_12_1"], cls.rests[0]
        cls.A, cls.res = ik.track(cls.kin, M, rest, ik.rest_pose(cls.kin, M, rest))
        p = os.path.join(get_path("output_dir"), "angles", "stroke", "S16_12_1.csv")
        cls.L = pd.read_csv(p) if os.path.exists(p) else None

    def test_marker_fit(self):
        self.assertLess(np.sqrt(np.nanmean(self.res ** 2)), 6.0)

    def test_elb_m_not_used(self):
        self.assertNotIn("ELB_M", self.ik.TRACKED)

    def test_scaling_plausible(self):
        self.assertTrue(0.8 < self.info["s_upper"] < 1.25 and 0.8 < self.info["s_fore"] < 1.25)

    def test_elbow_limit_not_reached(self):
        self.assertLess(self.A.elbow_flexion.max(), self.ik.ELBOW_MAX_DEG - 0.05)

    def test_wrist_and_hand_pinned(self):
        import mujoco
        m, d = self.kin.m, self.kin.d
        x = self.A.iloc[300][self.kin.names].values.astype(float)
        x = np.array([v / 1000.0 if c.startswith("root_t") else np.radians(v) for c, v in zip(self.kin.names, x)])
        self.kin.set(x)
        for j in self.ik.PINNED:
            self.assertEqual(d.qpos[m.jnt_qposadr[mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_JOINT, j)]], 0.0, j)

    def test_girdle_rhythm_except_sternoclavicular(self):
        import mujoco
        m, d = self.kin.m, self.kin.d
        jid = lambda n: m.jnt_qposadr[mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_JOINT, n)]
        names = self.kin.names
        self.assertIn("sternoclavicular_r2", names)            # free by default
        x = self.A.iloc[100][names].values.astype(float)
        x = np.array([v / 1000.0 if c.startswith("root_t") else np.radians(v) for c, v in zip(names, x)])
        self.kin.set(x)
        self.assertAlmostEqual(d.qpos[jid("acromioclavicular_r3")], 0.396 * d.qpos[jid("shoulder_elv")], places=9)

    def test_trunk_matches_plate(self):
        if self.L is None:
            self.skipTest("stage-3 angles not generated")
        n, i0 = min(len(self.L), len(self.A)), self.rests[0].sum()
        a = self.A.trunk_forward_lean.values[:n] - self.A.trunk_forward_lean.values[:i0].mean()
        self.assertGreater(np.corrcoef(a, self.L.trunk_flexion.values[:n])[0, 1], 0.99)

    def test_elbow_matches_landmarks(self):
        if self.L is None:
            self.skipTest("stage-3 angles not generated")
        n = min(len(self.L), len(self.A))
        self.assertGreater(np.corrcoef(self.A.elbow_flexion[:n], self.L.elbow_flexion[:n])[0, 1], 0.99)


if __name__ == "__main__":
    unittest.main()
