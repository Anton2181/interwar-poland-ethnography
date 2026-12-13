from pathlib import Path
import sys
import unittest
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import galicia1939
import wilno_history


class HistoricalSources(unittest.TestCase):
    def test_vilna_governorate(self):
        areas = wilno_history.historical()
        self.assertEqual(len(areas), 7)
        self.assertEqual(areas['pop'].sum(), 1591207)
        self.assertTrue(areas.is_valid.all())

    def test_wilno_short_results(self):
        d = pd.read_csv(ROOT / 'data/processed/model_v2_identity.csv')
        city = d[d.powiat == 'WILNO (MIASTO)'].set_index('group')
        self.assertEqual(city.at['lit', 'literal'], 1579)
        self.assertEqual(city.at['pl', 'literal'], 128628)
        self.assertEqual(city.literal.sum(), 195071)

    def test_galicia_checks(self):
        frames = [galicia1939.read_source(s) for s in galicia1939.BLOBS]
        issues = galicia1939.check(pd.concat(frames))
        source = pd.read_csv(galicia1939.OUT / 'upstream_checks.csv')
        fields = ['errorType','error_row','error_col','value','expected']
        self.assertEqual(set(issues.scope), {'within'})
        self.assertCountEqual(issues[fields].itertuples(index=False,name=None),
                              source[fields].itertuples(index=False,name=None))
