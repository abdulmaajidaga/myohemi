"""Interactive labeller (viz/label_tool): keys set frames, labels save to the file given, never the template."""
import json
import os
import tempfile
import unittest

import matplotlib
import matplotlib.pyplot as plt


class _Ev:
    def __init__(self, key):
        self.key = key


class TestLabelTool(unittest.TestCase):
    def test_keys_set_and_save(self):
        import myohemi.viz.label_tool as T
        plt.switch_backend("Agg")
        with open(T.TEMPLATE) as f:
            template_before = f.read()
        real_before = os.path.exists(T.LABELS)
        saved = T.LABELS
        with tempfile.TemporaryDirectory() as d:
            T.LABELS = os.path.join(d, "labels.json")
            try:
                doc = T.load_labels()
                tr = T.left_trials(os.path.join(d, "no_ik"))[:2]     # no IK: elbow panel says so
                if not tr:
                    self.skipTest("needs the left-arm mocap (data/kinematic)")
                L = T.Labeller(tr, doc)
                for k in ["shift+right"] * 10 + ["1"] + ["shift+right"] * 5 + ["2", "right", "3"]:
                    L.on_key(_Ev(k))
                with open(T.LABELS) as f:
                    self.assertEqual(json.load(f)[tr[0][0] + ".csv"], [100, 150, 151])
                L.on_key(_Ev("0"))
                with open(T.LABELS) as f:
                    self.assertEqual(json.load(f)[tr[0][0] + ".csv"], [None, None, None])
                plt.close("all")
            finally:
                T.LABELS = saved
        with open(T.TEMPLATE) as f:
            self.assertEqual(f.read(), template_before)
        self.assertEqual(os.path.exists(T.LABELS), real_before)


if __name__ == "__main__":
    unittest.main()
