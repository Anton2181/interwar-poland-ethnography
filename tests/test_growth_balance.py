from pathlib import Path
import sys
import unittest

import numpy as np
import pandas as pd

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from growth_balance import OUT, ROOT, allocate, reference_pool, summarize


class GrowthBalance(unittest.TestCase):
    def test_only_the_total_enters_predictions(self):
        data = pd.DataFrame(dict(index_row=range(7),pop21=[100]*7,
                                 pop31=[80,120,90,110,130,140,150],x=range(7),y=0,block='a'))
        train = data.iloc[2:]
        a = allocate(train,data.iloc[:2])
        b = allocate(train,data.iloc[:2].assign(pop31=[50,150]))
        for field in ['uniform','spatial']:
            np.testing.assert_array_equal(a[field],b[field])
            self.assertAlmostEqual(a[field].sum(),200)

    def test_exported_folds(self):
        rows = pd.read_csv(OUT/'growth_balance_points.csv')
        self.assertTrue(rows.index_row.is_unique)
        refs,_ = reference_pool(pd.read_csv(ROOT/'outputs/coverage/municipal_points.csv'))
        refs = refs.set_index('index_row')
        ids = rows.neighbours.str.split('|',expand=True).astype(int)
        self.assertTrue(ids.nunique(axis=1).eq(5).all())
        neighbours = refs.loc[ids.values.ravel()]
        folds = (neighbours.x//10000 + 2*(neighbours.y//10000)) % 5
        self.assertTrue((folds.values!=rows.fold.repeat(5).values).all())
        for col in ['vk','unit']:
            np.testing.assert_array_equal(neighbours[col],rows[col].repeat(5))
        groups = rows.groupby(['vk','unit','fold'])
        for field in ['uniform','spatial']:
            np.testing.assert_allclose(groups[field].sum(),groups.pop31.sum(),atol=.0001)
        pd.testing.assert_frame_equal(summarize(rows),pd.read_csv(OUT/'growth_balance.csv'),
                                      atol=.0001,check_dtype=False)
