"""Verify every district fold excludes its own provisional populations."""
from pathlib import Path
import sys
import unittest

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
from index_growth import KEYS, ROOT, OUT, cross_validate, eligible_rows, summarize


class IndexGrowth(unittest.TestCase):
    def test_folds(self):
        index = pd.read_csv(ROOT/'outputs/coverage/municipal_points.csv')
        eligible = eligible_rows(index)
        expected = eligible[eligible.groupby(KEYS).index_row.transform('size').ge(7)]
        rows = cross_validate(index).reset_index(drop=True)
        self.assertCountEqual(expected.index_row, rows.index_row)
        self.assertTrue(rows.training.ge(5).all())
        self.assertTrue(rows.groupby(KEYS).fold.nunique().eq(5).all())
        total = rows.groupby(KEYS).pop31.transform('sum')
        held = rows.groupby(KEYS + ['fold']).pop31.transform('sum')
        self.assertTrue(rows.train_pop31.eq(total - held).all())
        pd.testing.assert_frame_equal(rows.round(5), pd.read_csv(OUT/'index_growth.csv'))
        pd.testing.assert_frame_equal(summarize(rows).round(5),
                                      pd.read_csv(OUT/'index_growth_scores.csv'))
