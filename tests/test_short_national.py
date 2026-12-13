import sys
import unittest
from pathlib import Path
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import short_national as s
import model_v0 as m


class NationalReturns(unittest.TestCase):
    def test_matched_returns(self):
        raw = pd.read_csv(s.OUT/'strata.csv')
        base = pd.read_csv(s.ROOT/'data/processed/powiat_base_1931.csv')
        self.assertEqual(len(raw), 536)
        result = s.reconcile(raw, base)
        self.assertEqual(result.status.value_counts().to_dict(),
                         {'paired':217, 'review':17, 'rural only':7, 'city only':19})
        compared = 0
        detailed = m.load_powiat_tables()
        for row in result[result.status.eq('paired')].itertuples():
            self.assertEqual(row.urban_pop + row.rural_pop, row.pop)
            if row.powiat in detailed:
                self.assertEqual(detailed[row.powiat]['urban'][1][0], row.urban_pl)
                compared += 1
        self.assertEqual(compared, 46)

    def test_matched_margins(self):
        import numpy as np
        import yaml
        base = pd.read_csv(s.ROOT/'data/processed/powiat_base_1931.csv').set_index('powiat',drop=False)
        cfg = yaml.safe_load((s.ROOT/'config/scenarios.yaml').read_text())
        for district, rows in m.national_returns().items():
            rm, lm = m.margins(base.loc[district], cfg)
            religion, language = m.national_areas(rows, rm, lm)
            town = rows[rows.stratum.ne('R')]
            self.assertAlmostEqual(religion[0], town.rc.sum())
            self.assertAlmostEqual(language[0], town.pl.sum())
            for total, urban in [(rm,religion),(lm,language)]:
                self.assertAlmostEqual(urban.sum(), town['pop'].sum())
                self.assertTrue(np.all((urban >= 0) & (urban <= total + 1e-6)))

    def test_city_pages_and_review(self):
        raw = pd.read_csv(s.OUT/'strata.csv')
        base = pd.read_csv(s.ROOT/'data/processed/powiat_base_1931.csv')
        result = s.reconcile(raw, base)
        self.assertEqual(raw['pop'].sum(), result['pop'].sum())
        returns = m.national_returns()
        self.assertEqual(set(returns['BĘDZIŃSKI'].page), {179,181,183,185})
        self.assertEqual(set(returns['KATOWICKI'].page), {584,586,588})
        audit = s.audit_pooled(pd.read_csv(s.ROOT/'outputs/validation/district_margins.csv'),
                               result, base)
        self.assertEqual(audit.scope.value_counts().to_dict(), {'city':20,'rural':7,'review':7})
        self.assertEqual(audit.set_index('powiat').at['PŁOCKI','pop_delta'], -32998)

    def test_partial_returns(self):
        import numpy as np
        import yaml
        base = pd.read_csv(s.ROOT/'data/processed/powiat_base_1931.csv').set_index('powiat',drop=False)
        cfg = yaml.safe_load((s.ROOT/'config/scenarios.yaml').read_text())
        self.assertEqual(len(m.partial_returns()),5)
        for district, rows in m.partial_returns().items():
            self.assertNotIn(district,m.national_returns())
            rm, lm = m.margins(base.loc[district],cfg)
            u,r = m.partial_fit(rows,rm,lm,m.SEED,m.SEED,m.SEED)
            self.assertAlmostEqual(u.sum(),rows.loc[rows.stratum.ne('R'),'pop'].sum(),places=3)
            np.testing.assert_allclose((u+r).sum(axis=0),lm,atol=.001)
            np.testing.assert_allclose((u+r).sum(axis=1),rm,atol=.001)
            changed = rows.copy()
            changed.iloc[0,-1] += 1
            with self.assertRaises(ValueError):
                m.partial_fit(changed,rm,lm,m.SEED,m.SEED,m.SEED)
        self.assertNotIn('rc',m.partial_returns()['PUŁAWSKI'])
        self.assertNotIn('jw',m.partial_returns()['PUŁAWSKI'])
        self.assertNotIn('pl',m.partial_returns()['NIESZAWSKI'])

    def test_provisional_strata(self):
        from check_provisional import audit
        report = audit().set_index('powiat')
        self.assertEqual(len(report),7)
        self.assertEqual(report.at['PŁOCKI','estimated_missing_city'],32998)
        self.assertEqual(report.at['PŁOCKI','indexed_city'],32777)
        self.assertAlmostEqual(report.at['JĘDRZEJOWSKI','source_minus_base'] +
                               report.at['MIECHOWSKI','source_minus_base'],0,places=4)
        self.assertEqual(report.at['BÓBRECKI','source_type'],'residual')
        self.assertEqual(report.model_minus_index.abs().idxmax(),'NOWOTARSKI')
