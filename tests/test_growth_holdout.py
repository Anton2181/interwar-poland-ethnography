from pathlib import Path
import sys
import unittest

import numpy as np
import pandas as pd

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from growth_holdout import METHODS, OUT, ROOT, predict, sample, score


class GrowthHoldout(unittest.TestCase):
    def test_withheld_counts_do_not_affect_predictions(self):
        rows = pd.DataFrame(dict(index_row=range(7),voiv='region',unit='district',
                                 block=['A','A','B','C','D','E','F'],pop21=100,
                                 pop31=[80,90,90,100,110,120,180],x=range(7),y=0))
        first = predict(rows)
        rows.loc[:1,'pop31'] = 99999
        second = predict(rows)
        np.testing.assert_allclose(first.loc[:1,list(METHODS)],second.loc[:1,list(METHODS)])
        self.assertEqual(second.loc[0,'training'],5)
        self.assertAlmostEqual(second.loc[0,'pooled_local'],115)

    def test_export(self):
        source = sample(pd.read_csv(ROOT/'outputs/coverage/municipal_points.csv'))
        rows = pd.read_csv(OUT/'growth_holdout.csv')
        counts = source.groupby(['voiv','unit']).index_row.transform('size')
        training = counts-source.groupby(['voiv','unit','block']).index_row.transform('size')
        self.assertEqual(dict(zip(rows.index_row,rows.training)),
                         dict(zip(source.index_row[training.ge(5)],training[training.ge(5)])))
        self.assertTrue(rows.index_row.is_unique)
        np.testing.assert_allclose(rows.pooled_local,(rows.local+rows.pooled)/2,atol=.0001)
        results = pd.read_csv(OUT/'growth_scores.csv')
        pd.testing.assert_frame_equal(score(rows),results.query('block_km==10').drop(
            columns='block_km').reset_index(drop=True),atol=.001,check_dtype=False)
        self.assertEqual(set(results.block_km),{5,10,20})
