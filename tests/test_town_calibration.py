"""Conservation and sample checks for the experimental town allocation."""
from pathlib import Path
import sys
import unittest

import numpy as np
import pandas as pd

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from town_calibration import ROOT, OUT, FIELDS, GROUPS, calibrate


class TownFit(unittest.TestCase):
    def test_report_matches_exports(self):
        from town_report import GUIDE, render
        text = GUIDE.read_text()
        self.assertEqual(render(text),text)

    def test_infeasible_target(self):
        with self.assertRaises(ValueError):
            calibrate(np.array([[1.,90.],[1.,8.]]),np.array([True,False]),.5)

    def test_export(self):
        source = pd.read_csv(ROOT/'data/processed/localities_1931_downscaled.csv',low_memory=False)
        trial = pd.read_csv(OUT/'town_sensitivity.csv')
        district = pd.read_csv(OUT/'town_calibration.csv').set_index('powiat')
        self.assertTrue(trial.record.is_unique)
        self.assertEqual(set(trial.powiat),set(district.index))
        self.assertTrue(district.index_pop.div(district.urban_pop).between(.98,1.02).all())
        self.assertTrue((trial[GROUPS]>=0).all().all())
        original = source.iloc[trial.record-1]
        np.testing.assert_array_equal(original.powiat,trial.powiat)
        np.testing.assert_allclose(original[FIELDS].sum(axis=1),trial[GROUPS].sum(axis=1),rtol=0,atol=.001)
        complete = source[source.powiat.isin(district.index)]
        np.testing.assert_allclose(complete.groupby('powiat')[FIELDS].sum(),
                                   trial.groupby('powiat')[GROUPS].sum(),rtol=0,atol=.001)
        towns = trial[trial.town].groupby('powiat')[GROUPS].sum()
        np.testing.assert_allclose(100*towns.pl/towns.sum(axis=1),district.target_pl_pct,atol=.0001)
        np.testing.assert_array_equal(trial.groupby('powiat').town.sum(),district.towns)
