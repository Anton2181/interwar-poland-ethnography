from pathlib import Path
import sys
import unittest

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from coverage_model import denominators, district_index


class CoverageModel(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.index = district_index()
        cls.base = pd.read_csv(ROOT / 'data/processed/powiat_base_1931.csv').set_index('powiat')

    def check_one(self, located=158018., estimate=177323., index=None, tolerance=.01):
        def series(value):
            return pd.Series({'WARSZAWSKI': value})
        result, review = denominators(series(located), series(estimate), series(285818.),
                                      self.base, self.index if index is None else index, tolerance)
        return result.iloc[0], review

    def test_unusually_fast_growth(self):
        value, review = self.check_one()
        self.assertEqual(value, 181585.)
        self.assertEqual(review.decision.iloc[0], 'use_index')

    def test_keep_gazetteer_when_sufficient(self):
        value, review = self.check_one(estimate=240000.)
        self.assertEqual(value, 240000.)
        self.assertTrue(review.empty)

    def test_reject_inconsistent_or_incomplete_evidence(self):
        for args in [dict(located=182000., estimate=185000.), dict(tolerance=.0001),
                     dict(index=self.index.assign(ok21=False)),
                     dict(index=self.index.assign(n_t1=99))]:
            self.assertEqual(self.check_one(**args)[0], 285818.)

    def test_index_shortfall_after_geocoding(self):
        def series(value):
            return pd.Series({'ZAWIERCIAŃSKI':value})
        for estimate in [89455.,93722.]:
            result, review = denominators(series(89324.),series(estimate),series(113218.),
                                          self.base,self.index)
            self.assertEqual(result.iloc[0],111418.)
            self.assertEqual(review.denominator.item(),111418.)
        self.assertEqual(review.trigger.item(),'index_shortfall')
        for idx in [self.index.assign(ok21=False), self.index.assign(pop31_sum=1.)]:
            result, review = denominators(series(89324.),series(93722.),series(113218.),
                                          self.base,idx)
            self.assertEqual(result.iloc[0],93722.)
            self.assertNotEqual(review.decision.item(),'use_index')

    def test_denominator_sensitivity(self):
        from coverage_sensitivity import compare
        table = compare().round(4)
        stored = pd.read_csv(ROOT/'outputs/coverage/thresholds.csv').set_index('powiat')
        pd.testing.assert_frame_equal(table,stored)
        ratios = table.filter(regex='^coverage_')
        self.assertTrue(ratios.diff(axis=1).iloc[:,1:].le(0).all().all())
        diagnostics = pd.read_csv(ROOT/'data/processed/localities_1931_powiats.csv')
        fits = diagnostics[diagnostics.method.isin(['powiat','voivodeship'])].set_index('powiat')
        self.assertTrue((table.coverage_90-100*fits.loc[table.index,'coverage']).abs().lt(.051).all())
