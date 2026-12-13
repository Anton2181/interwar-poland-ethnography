"""Conservation checks for city aggregates and the underlying point estimates."""
from pathlib import Path
import sys
import unittest

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
from city_balance import balance
from model_v0 import GROUPS
from scenario_ranges import ALL


class CityBalance(unittest.TestCase):
    def test_limit_and_remainder(self):
        points, rest = balance(np.array([[2., 3., 0.], [2., 5., 1.]]), np.array([3.1, 0., 4.]))
        np.testing.assert_allclose(points, [[1.6, 0., 0.], [1.5, 0., 1.]])
        np.testing.assert_allclose(rest, [0., 0., 3.])

    def test_city_totals(self):
        data = ROOT/'data/processed'
        cities = pd.read_csv(ROOT/'research/short1931/districts.csv')
        frame = pd.read_csv(data/'localities_1931_downscaled.csv', low_memory=False)
        model = pd.read_csv(data/'model_v2_identity.csv')
        extra = frame[frame.quality.eq('city remainder')]
        self.assertIn('GDYNIA (MIASTO)', extra.powiat.values)
        self.assertTrue(extra.powiat.is_unique)
        self.assertTrue(extra.pop21.isna().all())
        self.assertTrue(set(extra.powiat) <= set(cities.loc[cities.status.eq('city only'),'powiat']))
        for sc in ALL:
            cols = [sc+'_'+g for g in GROUPS]
            actual = frame.groupby('powiat')[cols].sum().loc[extra.powiat]
            target = model.pivot(index='powiat',columns='group',values=sc).fillna(0)
            np.testing.assert_allclose(actual, target.loc[extra.powiat,GROUPS], atol=.01)
            self.assertTrue((extra[cols] >= 0).all().all())
