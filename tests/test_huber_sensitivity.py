from pathlib import Path
import sys
import unittest

import numpy as np
import pandas as pd

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from huber_sensitivity import OUT, compare, evaluate, sample


class Thresholds(unittest.TestCase):
    def test_all_fits(self):
        data = sample()
        summary, areas = compare(data)
        pd.testing.assert_frame_equal(summary.round(7),pd.read_csv(OUT/'huber_sensitivity.csv'))
        pd.testing.assert_frame_equal(areas.round(7),pd.read_csv(OUT/'huber_districts.csv'))
        baseline = pd.read_csv(OUT/'urban_polish_holdout.csv').set_index('powiat').loc[areas.powiat]
        np.testing.assert_allclose(areas.threshold_1_pct,baseline.huber_pct,atol=1e-7)
        shares = areas.filter(regex='^threshold_')
        np.testing.assert_allclose(shares.max(axis=1)-shares.min(axis=1),areas.spread_pp)
        for row in summary.itertuples():
            predicted = areas[f'threshold_{row.threshold_pp:g}_pct']
            rural = data.lang31_pl - predicted * data.urban_pop / 100
            self.assertTrue(rural.between(-1e-7,data.rural_pop+1e-7).all())
            error = (predicted - baseline.observed_pct.to_numpy()).abs()
            self.assertAlmostEqual(row.mae_pp,error.mean(),places=6)

    def test_invalid_thresholds(self):
        data = sample()
        for cutoff in (0,-1,np.nan,np.inf):
            with self.assertRaises(ValueError):
                evaluate(data,threshold_pp=cutoff)
