"""Regression cases for district matching in partial census volumes."""
import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from assemble_powiat_tables import complete, identify


class DistrictMatching(unittest.TestCase):
    def test_exact_match_survives_earlier_fragment(self):
        base = pd.DataFrame({'powiat': ['KOLBUSZOWSKI', 'JAWOROWSKI'],
                             'pop31': [69565, 86762]})
        for fragment in ('', 'Kolbuszowa'):
            with self.subTest(fragment=fragment):
                blocks = [{'name': fragment}, {'name': 'Kolbuszowa'}]
                groups = [dict(T=i, U=None, R=None,
                               vals={'total': (np.array([[n]]), 'ocr')})
                          for i, n in enumerate([69521, 69565])]
                identify(groups, blocks, base, [])
                self.assertEqual([g['T'] for g in groups], [0, 1])
                self.assertIsNone(groups[0]['powiat'])
                self.assertEqual(groups[1]['powiat'], 'KOLBUSZOWSKI')
                self.assertEqual(groups[1]['how'], 'pop_exact')


class PopulationChecks(unittest.TestCase):
    def test_negative_sibling_invalidates_split(self):
        group = dict(T=0, U=1, R=2, U20=None)
        blocks = [dict(v=np.array([[n]], float), ok=True) for n in (1, -3, 4)]
        rows = complete(group, blocks)
        for _, status in rows.values():
            self.assertIn('conflict_negative', status)
        self.assertEqual(rows['urban'][0][0, 0], -3)

    def test_valid_sibling_can_replace_negative_reading(self):
        group = dict(T=0, U=1, R=2, U20=None)
        blocks = [dict(v=np.array([[n]], float), ok=True) for n in (7, -3, 4)]
        values, status = complete(group, blocks)['urban']
        self.assertEqual(status, 'derived_t-r')
        self.assertEqual(values[0, 0], 3)


if __name__ == '__main__':
    unittest.main()
