"""Reconcile the component review against the index and model records."""
from pathlib import Path
import sys
import unittest

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
from component_index import OUT, screen, DATA
from gmina_growth import unit_of


class ComponentIndex(unittest.TestCase):
    def test_links(self):
        rows = screen().reset_index(drop=True)
        pd.testing.assert_frame_equal(rows, pd.read_csv(OUT/'component_index.csv'))
        self.assertTrue(rows.index_row.is_unique)
        ledger = pd.read_csv(OUT/'municipal_points.csv').set_index('index_row')
        for col in ['pop21','bld21','pop31','section','unit']:
            self.assertEqual(rows[col].tolist(),ledger.loc[rows.index_row,col].tolist())
        restored = rows.dropna(subset=['record'])
        special = restored[restored.powiat.eq('Czarnków')]
        self.assertEqual(special.name_index.tolist(), ['Romanowo Dolne','Sokołowo','Stajkowo'])
        self.assertEqual(special.pop21.sum(), 1873)
        others = restored[~restored.powiat.eq('Czarnków')]
        review = pd.read_csv(DATA.parents[1]/'config/restored_components.csv')
        self.assertCountEqual(others.index_row, review.index_row)
        self.assertEqual(others.pop21.sum(), 8100)
        self.assertTrue(others.within_gap.all() and others.numbered.all() and others.verified.all())
        self.assertFalse(others.same_count_elsewhere.any())
        self.assertTrue(others.offset_m.le(2500).all())
        self.assertTrue(others.quality.eq('exact').all())
        model = pd.read_csv(DATA/'localities_1931_downscaled.csv', low_memory=False)
        mapped = model.iloc[others.record.astype(int)-1]
        self.assertEqual(others.unit.tolist(), mapped.powiat.map(unit_of).tolist())
        self.assertEqual(others.pop21.tolist(), mapped.pop21.tolist())
        self.assertTrue(rows.loc[rows.index_row.eq(2724),'record'].isna().all())
        sources = pd.read_csv(OUT/'settlement_sources.csv').set_index('record')
        for col in ['vol','page','row']:
            self.assertEqual(restored[col].tolist(),sources.loc[restored.record,col].tolist())
        self.assertFalse(rows.loc[rows.gap.isna() | rows.n_derived.gt(0),'within_gap'].any())
        self.assertTrue(rows.loc[rows.within_gap,'gap'].ge(rows.loc[rows.within_gap,'candidate_sum']).all())
