"""Check geographic separation and the published model comparison."""
import sys
import unittest
from pathlib import Path
import sqlite3

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
from urban_holdout import evaluate, sample, OUT


class UrbanHoldout(unittest.TestCase):
    def test_test_province_cannot_train_itself(self):
        data = sample()
        baseline = evaluate(data)
        for province in data.voiv.unique():
            held = data.voiv.eq(province)
            altered = data.copy()
            altered.loc[held,'urban_pl'] = 0
            altered.loc[held,'rural_pl'] = altered.loc[held,'lang31_pl']
            result = evaluate(altered)
            np.testing.assert_array_equal(result.loc[held,'huber_pct'],baseline.loc[held,'huber_pct'])
            np.testing.assert_array_equal(result.loc[held,'regional_cv_pct'],
                                          baseline.loc[held,'regional_cv_pct'])

    def test_exports(self):
        csv = pd.read_csv(OUT/'urban_polish_holdout.csv')
        self.assertEqual(len(csv), 217)
        self.assertEqual(csv.voiv.nunique(), 16)
        self.assertEqual(csv.ipf_pct.count(), 46)
        actual = evaluate(sample())
        pd.testing.assert_frame_equal(csv[actual.columns], actual.round(7))
        for method in ('district','rc_shift','regional_cv','huber','ipf'):
            share = csv[method+'_pct'].dropna()
            self.assertTrue(share.between(0,100).all())
            rural = csv.loc[share.index,'lang31_pl'] - share * csv.loc[share.index,'urban_pop'] / 100
            self.assertTrue(rural.between(-.001,csv.loc[share.index,'rural_pop']+.001).all())
            np.testing.assert_allclose(csv[method+'_error_pp'],csv[method+'_pct']-csv.observed_pct,atol=2e-7)
        with sqlite3.connect(OUT.parent/'interwar_poland.gpkg') as db:
            exported = pd.read_sql('SELECT powiat, regional_cv_pct FROM urban_polish_holdout',db)
        self.assertEqual(exported.set_index('powiat').regional_cv_pct.to_dict(),
                         csv.set_index('powiat').regional_cv_pct.to_dict())
