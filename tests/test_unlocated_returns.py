"""Audit the reconciliation against both census publications."""
from pathlib import Path
import unittest

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'outputs/coverage'


class Unlocated(unittest.TestCase):
    def test_return_links(self):
        rows = pd.read_csv(OUT/'unlocated_returns.csv').set_index('index_row', verify_integrity=True)
        index = pd.read_csv(OUT/'municipal_points.csv').set_index('index_row')
        queue = pd.read_csv(OUT/'geocoding_queue.csv')
        pending = set(zip(queue.vol, queue.page+'/'+queue.row.astype(str)))
        seen = set()
        for col in ['pop21','bld21','pop31','part','page','section','name']:
            self.assertTrue(rows[col].eq(index.loc[rows.index,col]).all(), col)
        for vol, group in rows.groupby('vol'):
            raw = pd.read_csv(ROOT/f'data/processed/skorowidz1921/{vol}_geocoded.csv', low_memory=False)
            raw.index = raw.page+'/'+raw.row.astype(str)
            for _, r in group.iterrows():
                refs = r.source.split('|')
                for ref in refs:
                    self.assertIn((vol,ref), pending)
                    self.assertNotIn((vol,ref), seen)
                    seen.add((vol,ref))
                part = raw.loc[refs]
                self.assertEqual(' + '.join(part.name), r.labels)
                self.assertEqual(part['pop'].sum(), r.pop21)
                self.assertEqual(part.bld.sum(), r.bld21)
                for prefix in ('rel_', 'nat_'):
                    cells = r.filter(regex='^'+prefix).dropna()
                    self.assertEqual(cells.sum(), r.pop21)
                    self.assertEqual(cells.to_dict(), part.filter(regex='^'+prefix).sum().to_dict())
