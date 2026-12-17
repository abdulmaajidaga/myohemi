"""
Mirroring of the left-arm trials onto the right-arm model (decision.md §17).

    python -m unittest tests.test_mirror

Tests that need the mocap (data/kinematic/, gitignored) are skipped without it.
"""
import os
import unittest

import numpy as np

from myohemi.data.audit import read_raw
from myohemi.data.mirror import SIDE_SWAP, left_arm_trials, load_mirrored, mirror_markers
from myohemi.data.preprocess import assign_acromion_by_position, assign_forearm_by_position
from myohemi.utils.config import get_path

RIGHT = os.path.join(get_path("data_stroke"), "S16_12_1.csv")
HAVE_DATA = os.path.exists(RIGHT)
need_data = unittest.skipUnless(HAVE_DATA, "needs data/kinematic/ (gitignored mocap)")


def _rest(M, k, n=50):
    return np.nanmedian(M[k][:n], axis=0)


def _plate_centre(M):
    return np.mean([_rest(M, f"CS_{i}") for i in (1, 2, 3, 4)], axis=0)


class TestMirrorSynthetic(unittest.TestCase):
    def setUp(self):
        rng = np.random.default_rng(0)
        names = ["WRA", "WRB", "ELB_L", "ELB_M", "SA_1", "SA_2", "SA_3",
                 "CS_1", "CS_2", "CS_3", "CS_4", "H_1", "RU_1", "Cylinder_1"]
        self.M = {k: rng.normal(size=(20, 3)) * 100 for k in names}
        self.M["ELB_M"][3:7] = np.nan

    def test_twice_is_identity(self):
        MM = mirror_markers(mirror_markers(self.M))
        self.assertEqual(set(MM), set(self.M))
        for k in self.M:
            np.testing.assert_array_equal(MM[k], self.M[k], k)

    def test_x_negated_yz_kept_and_plate_swapped(self):
        Mm = mirror_markers(self.M)
        for k, v in self.M.items():
            src = Mm[SIDE_SWAP.get(k, k)]
            np.testing.assert_array_equal(src[:, 0], -v[:, 0])
            np.testing.assert_array_equal(src[:, 1:], v[:, 1:])

    def test_input_untouched(self):
        before = {k: v.copy() for k, v in self.M.items()}
        mirror_markers(self.M)
        for k in before:
            np.testing.assert_array_equal(self.M[k], before[k])


@need_data
class TestMirrorData(unittest.TestCase):
    def test_thirty_left_arm_trials(self):
        L = left_arm_trials()
        self.assertEqual(len(L), 30)
        subj = sorted({os.path.basename(p).split("_")[0] for _, _, p in L})
        self.assertEqual(subj, sorted(["02", "10", "S2", "S6", "S7", "S8", "S9", "S18", "S20", "S21"]))

    def test_right_arm_mirrored_has_shoulder_on_other_side(self):
        M = read_raw(RIGHT)
        Mm = mirror_markers(M)
        across = lambda D: (_rest(D, "CS_4") - _rest(D, "CS_1"))[0]       # + = subject right -> left
        side = lambda D: (_rest(D, "SA_3") - _plate_centre(D))[0]
        self.assertGreater(across(M), 0)
        self.assertGreater(across(Mm), 0)           # plate convention restored by the name swap
        self.assertLess(side(M), -50)               # right arm: shoulder towards -X (subject's right)
        self.assertGreater(side(Mm), 50)            # mirrored: on the subject's left
        self.assertAlmostEqual(side(Mm), -side(M), places=6)

    def test_left_arm_mirrored_looks_like_a_right_arm(self):
        for _, _, p in left_arm_trials():
            Mm = load_mirrored(p)
            self.assertGreater((_rest(Mm, "CS_4") - _rest(Mm, "CS_1"))[0], 0, p)
            self.assertLess((_rest(Mm, "SA_3") - _plate_centre(Mm))[0], -50, p)
            # anatomical names survive the reflection: radial (WRA) medial of ulnar at rest,
            # lateral epicondyle towards the subject's right, as in the right-arm trials
            self.assertGreater((_rest(Mm, "WRA") - _rest(Mm, "WRB"))[0], 0, p)
            el, em = Mm["ELB_L"][:, 0], Mm["ELB_M"][:, 0]
            ok = ~np.isnan(em)
            if ok.sum() > 50:
                self.assertLess(np.median(el[ok] - em[ok]), 0, p)

    def test_position_assignment_runs_and_commutes_with_mirroring(self):
        # The naming rules use front/back and along-the-limb distances only, so they must
        # give the same mapping on a trial and on its mirror image.
        paths = [RIGHT] + [p for _, _, p in left_arm_trials()]
        for p in paths:
            M, Mm = read_raw(p), load_mirrored(p)
            self.assertEqual(assign_acromion_by_position(M), assign_acromion_by_position(Mm), p)
            self.assertEqual(assign_forearm_by_position(M), assign_forearm_by_position(Mm), p)
            for k in ("SA_1", "SA_2", "SA_3", "RU_1", "RU_2", "RU_3", "RU_4"):
                np.testing.assert_array_equal(Mm[k][:, 0], -M[k][:, 0])


class TestLabelTemplate(unittest.TestCase):
    def test_template_is_thirty_null_trials(self):
        # §17: the left-arm Pick/Drink/Place frames are set by hand; the tracked template
        # must stay empty (the filled copy is left_phase_indices.json).
        import json
        from myohemi.viz.phase_label_aid import TEMPLATE
        with open(TEMPLATE) as f:
            T = json.load(f)
        trials = {k: v for k, v in T.items() if not k.startswith("_")}
        self.assertEqual(len(trials), 30)
        self.assertTrue(all(v == [None, None, None] for v in trials.values()))


if __name__ == "__main__":
    unittest.main()
