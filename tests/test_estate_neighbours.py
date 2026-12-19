"""Verify recovered blank labels independently of the remaining review queue."""
from pathlib import Path
import unittest

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]


class EstateNeighbours(unittest.TestCase):
    def test_inferred_labels(self):
        from estate_neighbours import audit
        from gmina_growth import load_index, key
        from match_settlement_index import dwelling_leads

        fixes = pd.read_csv(ROOT/'config/reviewed_gazetteer.csv')
        fixes = fixes[fixes.evidence.str.startswith('Estate neighbour check.')].copy()
        fixes['kind'] = 'gmina'
        fixes['label_ocr'] = fixes.source_name
        leads = dwelling_leads(fixes, load_index())
        self.assertEqual(len(leads), len(fixes))
        self.assertFalse(leads.collision.any())
        evidence = audit(leads).set_index('candidate')
        self.assertEqual(evidence.loc['Cebłów /','estate'], 'p-059/23')
        self.assertEqual(evidence.loc['Wołczatycze','estate'], 'p-018/7')
        self.assertEqual(set(evidence.index.map(key)), set(fixes.name.map(key)))
        self.assertTrue((evidence.village_pop + evidence.estate_pop).eq(evidence.index_pop).all())
        self.assertTrue((evidence.village_bld + evidence.estate_bld).eq(evidence.index_bld).all())
        for field in ['bld','pop']:
            changed = leads.copy()
            changed[field] += 1
            self.assertTrue(audit(changed).empty)
