"""Audit exact claims retained when weaker matches inflate the 1921 total."""
from pathlib import Path
import sys
import unittest

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from gmina_growth import resolve_collisions, usable


class GrowthCollisions(unittest.TestCase):
    def test_published_links(self):
        ledger = pd.read_csv(ROOT/'config/growth_collisions.csv')
        self.assertFalse(ledger.duplicated(['vol','page','row']).any())
        links = pd.read_csv(ROOT/'outputs/coverage/settlement_municipal.csv').set_index('index_row')
        points = pd.read_csv(ROOT/'data/processed/localities_1931_downscaled.csv', low_memory=False)
        sources = pd.read_csv(ROOT/'outputs/coverage/settlement_sources.csv')
        records = ledger.merge(sources,on=['vol','page','row'],validate='1:1',how='left')
        missing = records.record.isna()
        self.assertTrue(missing.eq(records.decision.eq('component') | records.name.eq('Mijazów')).all())
        for index_row, claims in records.groupby('index_row'):
            winner, = claims[claims.linked].itertuples()
            link = links.loc[index_row]
            self.assertEqual((winner.record,winner.pop,winner.bld21,winner.pop31),
                             (link.record,link.pop21,link.bld21,link.pop31))
            self.assertEqual(winner.match, 'unit')
            self.assertGreater(claims['pop'].sum(),winner.pop21)
            for r in claims.itertuples():
                if pd.isna(r.record):  # outside the final settlement layer
                    self.assertIn(r.decision, ['review','component'])
                    continue
                point = points.iloc[int(r.record)-1]
                self.assertEqual(point['name'],r.name)
                if r.decision in ['use','parent']:
                    self.assertTrue(r.linked)
                    self.assertEqual(point.gmina_1932,r.index_name)
                    self.assertEqual(link.growth_input,'consistent')
                else:
                    self.assertTrue(pd.isna(point.growth_gmina))

    def test_incomplete_or_changed_claims(self):
        ledger = pd.read_csv(ROOT/'config/growth_collisions.csv')
        loc = ledger[ledger.index_name.eq('Krościenko Wyżne')].copy()
        loc['weight'] = 1.05
        loc['verified'] = True
        loc['bld'] = loc.bld21
        out = loc.rename(columns={'index_name':'gmina','pop21':'g21','pop31':'g31'})
        out['how'] = out.match + '; 1921 differs: not used'
        out['ratio21'] = 2.
        with self.assertRaises(ValueError):
            resolve_collisions(loc, out.iloc[:1].copy())
        with self.assertRaises(ValueError):
            resolve_collisions(loc.assign(bld=1), out.copy())
        resolve_collisions(loc, out)
        self.assertEqual(usable(out).tolist(), loc.linked.tolist())
