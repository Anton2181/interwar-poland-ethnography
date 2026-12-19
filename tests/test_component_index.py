"""Reconcile the component review against the index and model records."""
from pathlib import Path
import sys
import unittest

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
from component_index import OUT, screen


class ComponentIndex(unittest.TestCase):
    def test_links(self):
        rows = screen().reset_index(drop=True)
        pd.testing.assert_frame_equal(rows, pd.read_csv(OUT/'component_index.csv'))
        self.assertTrue(rows.index_row.is_unique)
        ledger = pd.read_csv(OUT/'municipal_points.csv').set_index('index_row')
        for col in ['pop21','bld21','pop31','section','unit']:
            self.assertEqual(rows[col].tolist(),ledger.loc[rows.index_row,col].tolist())
        restored = rows.dropna(subset=['record'])
        self.assertEqual(restored.name_index.tolist(), ['Romanowo Dolne','Sokołowo','Stajkowo'])
        self.assertEqual(restored.pop21.sum(), 1873)
        sources = pd.read_csv(OUT/'settlement_sources.csv').set_index('record')
        for col in ['vol','page','row']:
            self.assertEqual(restored[col].tolist(),sources.loc[restored.record,col].tolist())
        self.assertFalse(rows.loc[rows.gap.isna() | rows.n_derived.gt(0),'within_gap'].any())
        self.assertTrue(rows.loc[rows.within_gap,'gap'].ge(rows.loc[rows.within_gap,'candidate_sum']).all())
