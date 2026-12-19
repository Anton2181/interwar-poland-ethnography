from pathlib import Path
import sys
import unittest

import numpy as np
import pandas as pd

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from growth_trial import FIELDS, GROUPS, OUT, ROOT, leaders


class GrowthTrial(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = pd.read_csv(OUT/'growth_trial_points.csv')
        cls.base = pd.read_csv(ROOT/'data/processed/localities_1931_downscaled.csv',low_memory=False)
        cls.source = cls.base.iloc[cls.rows.record-1].reset_index(drop=True)

    def test_margins(self):
        actual = self.rows.groupby('powiat')[GROUPS].sum()
        original = self.source.groupby('powiat')[FIELDS].sum()
        self.assertListEqual(actual.index.tolist(),original.index.tolist())
        np.testing.assert_allclose(actual,original,atol=.001)
        np.testing.assert_allclose(self.rows[GROUPS].sum(axis=1), self.rows.trial,atol=.001)
        np.testing.assert_allclose(self.source[FIELDS].sum(axis=1), self.rows.baseline)
        self.assertTrue(self.rows.record.is_unique)
        self.assertTrue(self.source.growth_gmina.isna().all())
        self.assertTrue(self.source.kind.eq('gmina').all())
        self.assertTrue((self.rows[GROUPS]>=0).all().all())
        changes = (leaders(self.rows[GROUPS].values)!=leaders(self.source[FIELDS].values)).any(axis=1)
        np.testing.assert_array_equal(changes,self.rows.leader_changed)

    def test_neighbours(self):
        refs = pd.read_csv(ROOT/'outputs/coverage/municipal_points.csv').set_index('index_row')
        pending = pd.read_csv(ROOT/'outputs/coverage/municipal_sequence.csv')
        far = pd.read_csv(OUT/'municipal_gazetteer.csv').query('distance_m>5000')
        excluded = pd.concat([pending,far])
        self.assertFalse(self.rows.record.isin(excluded.atlas_row).any())
        ids = self.rows.neighbours.str.split('|',expand=True).astype(int)
        self.assertTrue(ids.nunique(axis=1).eq(5).all())
        neighbours = refs.loc[ids.values.ravel()]
        self.assertFalse(neighbours.index.isin(excluded.index_row).any())
        blocks = (neighbours.x//10000).astype(int).astype(str)+'_'+(neighbours.y//10000).astype(int).astype(str)
        self.assertTrue((blocks.values!=self.rows.block.repeat(5).values).all())
        ratios = (neighbours.pop31/neighbours.pop21).values.reshape(-1,5)
        np.testing.assert_allclose(np.median(ratios,axis=1),self.rows.local,atol=.000001)
