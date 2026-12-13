"""Audit the multi-language experiment and its GIS export."""
from pathlib import Path
import sqlite3
import sys
import unittest

import numpy as np
import pandas as pd

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from language_holdout import OUT, calibrate, evaluate, weight


class LanguageHoldout(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = evaluate()

    def test_population_constraints(self):
        d = self.data
        self.assertFalse(d.duplicated(['powiat','language']).any())
        self.assertEqual(d.groupby('language').size().to_dict(),
                         dict(bel=19,de=83,ru=18,ukr_rus=48,yi_he=169))
        for col in d.filter(regex='_pct$'):
            urban = d[col] * d.urban_pop / 100
            self.assertTrue(urban.between(-.001,d.urban_pop+.001).all())
            self.assertTrue((d.district_count-urban).between(-.001,d.rural_pop+.001).all())

    def test_training_excludes_province(self):
        d = self.data
        altered = d.copy()
        test = d.voiv.eq('BIAŁOSTOCKIE')
        altered.loc[test,['observed_count','observed_pct']] = 0
        result = calibrate(altered)
        for key in ['blend_pct','adjusted_pct']:
            np.testing.assert_array_equal(result.loc[test,key],d.loc[test,key])
        expected = d.groupby('language').powiat.transform('size') - d.groupby(['language','voiv']).powiat.transform('size')
        np.testing.assert_array_equal(expected,d.training_districts)

    def test_weight(self):
        a,b,y = np.array([3,5,7]),np.array([13,5,2]),np.array([6,7,5])
        self.assertAlmostEqual(weight(a,b,y),.3)
        self.assertEqual(weight(a,a,y),0)

    def test_exports(self):
        data = pd.read_csv(OUT/'language_holdout.csv')
        pd.testing.assert_frame_equal(data,self.data.round(8))
        with sqlite3.connect(OUT.parent/'interwar_poland.gpkg') as db:
            gis = pd.read_sql('SELECT powiat, language, adjusted_pct FROM language_holdout',db)
        pd.testing.assert_frame_equal(gis,data[gis.columns])
