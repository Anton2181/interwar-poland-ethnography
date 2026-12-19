from pathlib import Path
import sys
import unittest

import pandas as pd

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from growth_stability import GRIDS, KEYS, OUT, classify, evaluate


class GridChecks(unittest.TestCase):
    def test_grid_membership(self):
        rows = pd.DataFrame(dict(index_row=range(30),pop21=100,pop31=range(90,120),
            vk='region',unit='district',nk=range(30),x=[i*5100 for i in range(30)],
            y=[i*2800 for i in range(30)]))
        for grid in GRIDS:
            results = evaluate(rows,*grid).set_index('index_row')
            self.assertTrue(results.groupby('block').fold.nunique().eq(1).all())
            self.assertTrue(results.fold.nunique()>1)
            for record in results.itertuples():
                others = [int(i) for i in record.neighbours.split('|')]
                self.assertFalse(results.reindex(others).fold.eq(record.fold).any())

    def test_scores(self):
        results = pd.read_csv(OUT/'growth_grids.csv')
        first = results.query("sample=='eligible' and grid==0")
        original = pd.read_csv(OUT/'growth_balance.csv')
        pd.testing.assert_frame_equal(first[original.columns],original,atol=.000001)
        common = results.query("sample=='common'")
        groups = common.groupby(KEYS)
        self.assertTrue(groups.grid.nunique().eq(len(GRIDS)).all())
        self.assertTrue(groups.records.nunique().eq(1).all())
        self.assertTrue(groups.population.nunique().eq(1).all())
        pd.testing.assert_frame_equal(classify(results),pd.read_csv(OUT/'growth_stability.csv'),atol=.000001)
