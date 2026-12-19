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

    def test_numbered_components_require_index_and_balanced_counts(self):
        rows = pd.read_csv(checks.DATA/'skorowidz1921/pomorskie_geocoded.csv', low_memory=False)
        checks.classify(rows, rows.filter(regex='^rel_').columns, .01)
        with self.assertRaises(ValueError):
            checks.restore_numbered(rows.copy(), 'pomorskie', self.index.iloc[:0])
        altered = rows.copy()
        altered.loc[altered.name.eq('Rynkówka'), 'religion_sum'] = 1
        with self.assertRaises(ValueError):
            checks.restore_numbered(altered, 'pomorskie', self.index)
        before = rows.check.eq('component')
        checks.restore_numbered(rows, 'pomorskie', self.index)
        promoted = rows[before & rows.check.eq('standard')]
        self.assertEqual((len(promoted), promoted['pop'].sum()), (7,4069))

    def test_czarnkow_residual(self):
        rows = pd.read_csv(checks.DATA/'skorowidz1921/poznanskie_geocoded.csv', low_memory=False)
        checks.reviewed_components(rows, 'poznanskie')
        checks.classify(rows, rows.filter(regex='^rel_').columns, .01)
        group = rows.powiat.eq('Czarnków') & rows.gmina.eq('II. Gminy')
        total = rows.loc[group & rows.part_of.isna(), 'pop'].sum()
        self.assertEqual(total, 24172)
        with self.assertRaises(ValueError):
            checks.reviewed_subtotals(rows.copy(), 'poznanskie', self.index.iloc[:0])
        extra = checks.reviewed_subtotals(rows, 'poznanskie', self.index)
        self.assertEqual(extra, {'Czarnków': 1128})
        page = rows[group & rows.page.eq('p-030')].set_index('row')
        self.assertEqual(page.at[72,'check'], 'pooled_residual')
        self.assertTrue(page.loc[[71,79,80],'check'].eq('standard').all())
        self.assertEqual(rows.loc[group & rows.check.eq('standard'), 'pop'].sum()+1128,total)

    def test_halinin_residual(self):
        rows = pd.read_csv(checks.DATA/'skorowidz1921/warszawskie_geocoded.csv', low_memory=False)
        checks.classify(rows, rows.filter(regex='^rel_').columns, .01)
        with self.assertRaises(ValueError):
            checks.reviewed_subtotals(rows.copy(), 'warszawskie', self.index.iloc[:0])
        checks.reviewed_subtotals(rows, 'warszawskie', self.index)
        group = rows[rows.powiat.eq('Ciechanów') & rows.gmina.eq('Ojrzeń')]
        removed = group[group.check.eq('unsupported_residual')]
        self.assertEqual(removed.name.tolist(), ['Halinin'])
        self.assertEqual(group[group.check.eq('standard')]['pop'].sum(), 3680)
        self.assertEqual(group['pop'].sum(), 8680)

    def test_grodziec_and_kozieglowy(self):
        rows = pd.read_csv(checks.DATA/'skorowidz1921/kieleckie_geocoded.csv',low_memory=False)
        checks.classify(rows,rows.filter(regex='^rel_').columns,.01)
        with self.assertRaises(ValueError):
            checks.reviewed_subtotals(rows.copy(),'kieleckie',self.index.iloc[:0])
        extra = checks.reviewed_subtotals(rows,'kieleckie',self.index)
        page = rows[rows.page.eq('p-015')].set_index('row')
        self.assertEqual(page.at[14,'gmina'],'Grodziec')
        self.assertEqual(page.at[14,'check'],'standard')
        self.assertEqual(page.at[16,'check'],'municipal_total')
        self.assertEqual(page.at[18,'check'],'probable_municipal_total')
        details = page[page.gmina.eq('Koziegłowy') & page.check.eq('standard')]
        self.assertEqual(details['pop'].sum()+extra['Będzin'],page.at[18,'pop'])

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
