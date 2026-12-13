import sys
import unittest
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import gazetteer_checks as checks


class PopulationEvidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.index, cls.districts = checks.index_evidence()
        records = pd.read_csv(checks.DATA / 'skorowidz1921/krakowskie_geocoded.csv',
                              low_memory=False)
        cls.row = records[(records.page == 'p-047') & (records.row == 10)].copy()
        cls.row['vol'] = 'krakowskie'

    def evaluate(self, row, index):
        checks.classify(row, row.filter(regex='^rel_').columns, .01)
        checks.corroborate(row, index, self.districts)
        return row.iloc[0]

    def test_reviewed_subtotals(self):
        for vol, category, pop, extra in [
                ('lodzkie','page_subtotal',4690,{'Łask':11}),
                ('bialostockie','probable_municipal_total',4020,{})]:
            rows = pd.read_csv(checks.DATA/f'skorowidz1921/{vol}_geocoded.csv',low_memory=False)
            self.assertEqual(checks.reviewed_subtotals(rows,vol,self.index),extra)
            self.assertEqual(rows.loc[rows.check.eq(category),'pop'].tolist(),[pop])
            with self.assertRaises(ValueError):
                checks.reviewed_subtotals(rows,vol,self.index.iloc[:0])

    def test_population_without_imputing_sexes(self):
        result = self.evaluate(self.row.copy(), self.index)
        self.assertEqual(result.check, 'index_supported')
        self.assertEqual(result.k, 0)
        self.assertTrue(result.ok_nat and result.ok_rel)

    def test_missing_or_ambiguous_evidence(self):
        for index in (self.index.iloc[:0], pd.concat([self.index, self.index])):
            self.assertEqual(self.evaluate(self.row.copy(), index).check, 'sex_mismatch')

    def test_near_match_is_insufficient(self):
        result = self.evaluate(self.row.assign(rel_rc=1435, nat_pl=1507), self.index)
        self.assertEqual(result.check, 'sex_mismatch')
