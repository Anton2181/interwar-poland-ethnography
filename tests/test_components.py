"""Reviewed census subtotals must never enter a fit alongside their parts."""
from pathlib import Path
import sys
import unittest

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from gazetteer_checks import reviewed_components


class Components(unittest.TestCase):
    def test_components_and_parents(self):
        groups = pd.read_csv(ROOT / 'config/settlement_components.csv')
        for volume, entries in groups.groupby('vol'):
            rows = pd.read_csv(ROOT / f'data/processed/skorowidz1921/{volume}_geocoded.csv',
                               low_memory=False)
            reviewed_components(rows, volume)
            for entry in entries.itertuples():
                parent, = rows.index[(rows.page == entry.page) & (rows.row == entry.row)]
                self.assertTrue(pd.isna(rows.at[parent, 'part_of']))
                parts = rows.loc[parent + 1:parent + entry.children]
                self.assertTrue(parts.part_of.notna().all())
            if volume == 'krakowskie':
                rows.at[parent + 1, 'rel_rc'] += 1
                with self.assertRaises(ValueError):
                    reviewed_components(rows, volume)

    def test_reviewed_export(self):
        mapped = pd.read_csv(ROOT / 'data/processed/localities_1931_downscaled.csv',
                             usecols=['vol', 'name', 'pop21'])
        for volume, name, population in [('pomorskie', 'Brusy', 2260),
                                         ('cieszynskie', 'Chybie', 1376),
                                         ('cieszynskie', 'Drogomyśl', 1283)]:
            found = mapped[(mapped.vol == volume) & (mapped.name == name)]
            self.assertEqual(found.pop21.tolist(), [population])
        self.assertFalse(((mapped.vol == 'pomorskie') & (mapped.name == 'Brusy, wieś')).any())

    def test_janow_alignment(self):
        import gazetteer_checks as checks
        from gmina_growth import load_index
        rows = pd.read_csv(ROOT/'data/processed/skorowidz1921/lubelskie_geocoded.csv',low_memory=False)
        idx = load_index()
        checks.classify(rows,[c for c in rows if c.startswith('rel_')],.01)
        before = rows[['pop','m','k','rel_jew','nat_pl']].copy()
        checks.align_janow_towns(rows,idx)
        pd.testing.assert_frame_equal(rows[before.columns],before)
        pair = rows[rows.quality.eq('shifted label')]
        self.assertEqual(pair.geonameid.tolist(),[770425,767623])
        self.assertEqual(dict(zip(pair.name,pair['pop'])),{'Janów':6426,'Kraśnik':8289})
        with self.assertRaises(ValueError):
            checks.align_janow_towns(rows,idx)
        mapped = pd.read_csv(ROOT/'data/processed/localities_1931_downscaled.csv',
                             usecols=['quality','name','pop21','gmina'])
        exported = mapped[mapped.quality.eq('shifted label')]
        self.assertEqual(dict(zip(exported.name,exported.pop21)),{'Janów':6426,'Kraśnik':8289})
        self.assertTrue(exported.gmina.eq('(towns)').all())
