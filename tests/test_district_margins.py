"""District reconstruction conserves the published census margins."""
import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from model_v0 import area_languages, checked_fit


class DistrictMargins(unittest.TestCase):
    def test_area_reconciliation(self):
        languages = np.array([45., 20., 35., 0.])
        urban, rural = area_languages(languages, np.array([.2, .5, .8, 0.]), 50.)
        np.testing.assert_allclose(urban + rural, languages)
        self.assertAlmostEqual(urban.sum(), 50., places=6)
        self.assertAlmostEqual(rural.sum(), 50., places=6)
        self.assertAlmostEqual(urban[0] * rural[1] / (rural[0] * urban[1]), .25)

    def test_agreeing_margins_unchanged(self):
        urban, rural = area_languages(np.array([25., 75.]), np.array([0., 1.]), 75.)
        np.testing.assert_array_equal(urban, [0., 75.])
        np.testing.assert_array_equal(rural, [25., 0.])

    def test_unreachable_column_rejected(self):
        with self.assertRaises(ArithmeticError):
            checked_fit(np.array([[1., 0.]]), np.array([10.]), np.array([9., 1.]))

    def test_all_exported_districts(self):
        report = pd.read_csv(ROOT / 'outputs/validation/district_margins.csv')
        base = pd.read_csv(ROOT / 'data/processed/powiat_base_1931.csv')
        self.assertTrue(report.powiat.is_unique)
        self.assertEqual(set(report.powiat), set(base[base.pop31 > 0].powiat))
        errors = report[['religion_error', 'language_error', 'population_error']]
        self.assertTrue((errors.abs() <= .001).all().all())

    def test_language_only_areas(self):
        import model_v0 as model
        import yaml
        base = pd.read_csv(ROOT / 'data/processed/powiat_base_1931.csv').set_index('powiat', drop=False)
        cfg = yaml.safe_load((ROOT / 'config/scenarios.yaml').read_text())
        tables = model.load_powiat_tables(include_language_only=True)
        complete = model.load_powiat_tables()
        seeds = [model.load_tabl10_seeds(section) for section in ('total', 'urban', 'rural')]
        missing = set(tables) - set(complete)
        self.assertIn('SUWALSKI', missing)
        for district in missing:
            row = base.loc[district]
            cells, urban, rural = model.fit_cells(row, cfg, *seeds, tables)
            for part, fit in [('urban', urban), ('rural', rural)]:
                np.testing.assert_allclose(fit.sum(axis=0), tables[district][part][1], atol=.001)
            np.testing.assert_allclose(cells.sum(axis=1), model.margins(row, cfg)[0], atol=.001)

    def test_total_only_language_details(self):
        import model_v0 as model
        import yaml
        base = pd.read_csv(ROOT / 'data/processed/powiat_base_1931.csv').set_index('powiat', drop=False)
        cfg = yaml.safe_load((ROOT / 'config/scenarios.yaml').read_text())
        tables = model.load_powiat_tables(include_language_only=True, include_totals=True)
        seeds = [model.load_tabl10_seeds(section) for section in ('total', 'urban', 'rural')]
        shares = model.town_shares_t11()
        for district, data in tables.items():
            if {'urban', 'rural'} <= data.keys():
                continue
            row = base.loc[district]
            cells, urban, rural = model.fit_cells(row, cfg, *seeds, tables, shares)
            np.testing.assert_allclose(cells.sum(axis=0), data['total'][1], atol=.001)
            if district in model.national_returns() and district not in shares:
                self.assertIsNotNone(urban)
                np.testing.assert_allclose(urban+rural, cells)
            elif district not in shares:
                self.assertIsNone(urban)
                self.assertIsNone(rural)
        with self.assertRaises(ValueError):
            changed = base.loc['DROHICKI'].copy()
            changed.lang31_oth += 1
            model.fit_cells(changed, cfg, *seeds, tables, shares)

    def test_short_language_groups(self):
        import model_v0 as m
        groups = [k for g in m.SHORT_GROUPS for k in g]
        self.assertCountEqual(groups, m.LANG)
        self.assertEqual(m.short_counts('OSZMIAŃSKI')[:,3].tolist(), [6,1556])
        self.assertEqual(m.short_counts('WILEŃSKO-TROCKI')[:,3].tolist(), [7,16928])
        seed = np.ones_like(m.SEED)
        languages = np.full(len(m.LANG), 10.)
        counts = np.array([[1.,2.,3.,4.,5.,15.],[9.,8.,7.,6.,15.,45.]])
        u = np.array([4.,6.,7.,8.,5.,0.,0.])
        urban, rural = m.short_fit(u.astype(int), (u*3).astype(int), languages.astype(int), seed, seed, counts.astype(int))
        np.testing.assert_allclose((urban+rural).sum(axis=0), languages, atol=.001)
        np.testing.assert_allclose(urban.sum(axis=1), u, atol=.001)
        for i, labels in enumerate(m.SHORT_GROUPS):
            columns = [m.LANG.index(k) for k in labels]
            np.testing.assert_allclose([urban[:,columns].sum(),rural[:,columns].sum()],
                                       counts[:,i],atol=.001)
