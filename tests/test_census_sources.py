from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from assemble_tabl10 import load_blocks, assign_sections, anchor_totals
from audit_census_sources import inventory


class CensusSources(unittest.TestCase):
    def test_kielce_sections(self):
        blocks = assign_sections([b for b in load_blocks('Woj_kieleckie') if b['rel']])
        self.assertEqual({(b['page'], b['section']) for b in blocks},
                         {('p058.json', 'total'), ('p060.json', 'urban20k')})
        totals = {b['section']: b['r'][0] for b in blocks if b['rel'] == 'total'}
        self.assertEqual(totals['total'], anchor_totals('Woj_kieleckie')['pop31'])
        self.assertEqual(totals['urban20k'], 526598)

    def test_seed_inventory(self):
        rows = inventory().set_index('voiv')
        self.assertTrue(rows.index.is_unique)
        k = rows.loc['KIELECKIE']
        self.assertEqual(k.total_seed_rows, 'gc orth jew ochr')
        self.assertEqual(k.urban_seed_rows, '')
        self.assertEqual(k.rural_seed_rows, '')

    def test_volhynia_combined_only(self):
        import pandas as pd
        volume = 'Woj_wołyńskie'
        root = Path(__file__).resolve().parents[1]
        rows = pd.read_csv(root / 'data/processed/tabl10' / (volume + '.csv'))
        jewish = rows[rows.religion == 'jew']
        combined = jewish[jewish.sex == 'r'].pivot(
            index='language', columns='section', values='n')
        self.assertEqual(len(combined), 13)
        self.assertTrue((combined.urban + combined.rural == combined.total).all())
        self.assertEqual(combined.loc['total', 'total'], anchor_totals(volume).rel31_jew)
        for area in ['urban', 'total']:
            self.assertEqual(combined[area].sum(), 2 * combined.loc['total', area])
            detail = jewish[(jewish.section == area) & (jewish.sex != 'r')]
            self.assertEqual(len(detail), 26)
            self.assertTrue(detail.n.isna().all())
        rc = rows[(rows.religion == 'rc') & (rows.section == 'rural')]
        self.assertEqual(set(rc.status), {'ocr_unverified'})
