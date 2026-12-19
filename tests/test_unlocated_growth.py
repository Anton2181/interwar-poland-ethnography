"""Check separation between test populations and prediction inputs."""
from pathlib import Path
import sys
import unittest

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
from unlocated_growth import ROOT, OUT, METHODS, predict, score


class Growth(unittest.TestCase):
    def test_withheld(self):
        folder = ROOT/'outputs/coverage'
        index = pd.read_csv(folder/'municipal_points.csv')
        ids = pd.read_csv(folder/'unlocated_returns.csv').index_row
        rows = predict(index, ids)
        self.assertCountEqual(ids, rows.index_row)
        index.loc[index.index_row.isin(ids), 'pop31'] *= 10
        index.drop(columns=['x', 'y'], inplace=True)
        other = predict(index, ids)
        pd.testing.assert_frame_equal(rows[METHODS], other[METHODS])
        pd.testing.assert_frame_equal(rows.reset_index(drop=True).round(5),
                                      pd.read_csv(OUT/'unlocated_growth.csv'))

    def test_scores(self):
        rows = pd.read_csv(OUT/'unlocated_growth.csv')
        exported = pd.read_csv(OUT/'unlocated_growth_scores.csv')
        for label, sample in [('full', rows), ('omit_largest', rows.drop(rows.pop31.idxmax()))]:
            actual = exported[exported['sample'].eq(label)].drop(columns='sample')
            pd.testing.assert_frame_equal(actual.reset_index(drop=True), score(sample), atol=1e-4)
