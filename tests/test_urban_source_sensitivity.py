import sys
import unittest
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
from urban_source_sensitivity import OUT, compare, sample


class UrbanSources(unittest.TestCase):
    def test_paired_substitution(self):
        rows = pd.read_csv(OUT/'regional_table12_counts.csv')
        metrics = compare(sample(), rows)
        pd.testing.assert_frame_equal(metrics.round(9), pd.read_csv(OUT/'urban_source_sensitivity.csv'))
        self.assertTrue(metrics.changed_observations.eq(1).all())
        self.assertAlmostEqual(metrics.max_error_shift_pp.max(), 1000/4455)
        shifts = metrics.set_index('method').max_prediction_shift_pp
        self.assertLess(shifts.regional_cv, .013)
        self.assertAlmostEqual(shifts.huber, .029867, places=5)
        with self.assertRaisesRegex(ValueError, 'Unbalanced'):
            compare(sample(), rows[rows.area != 'rural'])
