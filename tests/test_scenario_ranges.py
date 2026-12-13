from pathlib import Path
import sys
import unittest

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from scenario_ranges import ALL, national_totals, panel_counts


class ScenarioRanges(unittest.TestCase):
    def test_district_extremes_cannot_be_mixed(self):
        d = pd.DataFrame(dict(group=['a', 'a'], literal=[0, 0],
                              polish_max=[2, 8], best=[5, 5], minority_max=[8, 2]))
        totals = national_totals(d)
        self.assertEqual(totals.loc['a', 'low'], 10)
        self.assertEqual(totals.loc['a', 'high'], 10)
        totals = national_totals(d.assign(best_split_low=[3, 5], best_split_high=[6, 6]))
        self.assertEqual(totals.loc['a', 'low'], 8)
        self.assertEqual(totals.loc['a', 'high'], 12)

    def test_combined_panel_preserves_offsets(self):
        d = pd.DataFrame({f'{sc}_{group}': [i if group == 'a' else 10-i]
                          for i, sc in enumerate(ALL) for group in ('a', 'b')})
        self.assertTrue((panel_counts(d, ['a', 'b']) == 10).all().all())
        self.assertEqual(panel_counts(d, ['a']).min(axis=1).iloc[0], 0)
