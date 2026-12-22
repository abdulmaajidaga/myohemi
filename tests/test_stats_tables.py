"""The table rows that paper/v2 \\input-s equal what stats_tables writes from paper_stats.csv (P-23)."""
import os
import unittest

import pandas as pd

from myohemi.analysis import stats_tables as T


class TestStatsTables(unittest.TestCase):
    def test_committed_rows_match_paper_stats(self):
        rendered = T.render(pd.read_csv(T.STATS))
        for name, txt in rendered.items():
            with open(os.path.join(T.OUT_DIR, name)) as fh:
                self.assertEqual(fh.read(), txt, f"{name} is stale: run python -m myohemi.analysis.stats_tables")

    def test_tables_input_the_rows(self):
        root = os.path.join(T.ROOT, "paper", "v2")
        t2 = open(os.path.join(root, "tables", "table2_differences.tex")).read()
        s = open(os.path.join(root, "supplement_S1_history.tex")).read()
        self.assertIn("tables/generated/table2_rows.tex", t2)
        self.assertIn("tables/generated/tableS2_rows.tex", s)
        self.assertIn("tables/generated/tableS3_rows.tex", s)
        self.assertIn("tables/generated/tableS4_rows.tex", s)
        self.assertIn("tables/generated/tableS5_rows.tex", s)
        t4 = open(os.path.join(root, "tables", "table4_robustness.tex")).read()
        self.assertIn("tables/generated/table4_rows.tex", t4)
        self.assertIn("tables/table4_robustness", open(os.path.join(root, "results.tex")).read())


if __name__ == "__main__":
    unittest.main()
