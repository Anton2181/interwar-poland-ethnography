"""Reconcile reviewed municipal combinations independently against both source tables."""
from pathlib import Path
import sys
import unittest

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
from gmina_growth import load_index, apply_combined


class CombinedIndex(unittest.TestCase):
    def test_components(self):
        ledger = pd.read_csv(ROOT/'config/combined_matches.csv')
        index = load_index().set_index(['part','vk','unit','section','page','name']).sort_index()
        seen = set()
        for vol, group in ledger.groupby('vol'):
            raw = pd.read_csv(ROOT/f'data/processed/skorowidz1921/{vol}_geocoded.csv').set_index(['page','row'])
            for r in group.itertuples():
                keys = []
                for item in r.source.split('|'):
                    page, row = item.split('/')
                    self.assertNotIn((vol,item), seen)
                    seen.add((vol,item))
                    keys.append((page,int(row)))
                parts = raw.loc[keys]
                self.assertTrue(parts.powiat.eq(r.powiat).all())
                self.assertEqual('|'.join(parts.name),r.names)
                if r.section == 'rural':
                    self.assertCountEqual(parts.kind, ['gmina','estate'])
                else:
                    self.assertIn(sorted(parts.kind), [['estate','town'],['gmina','town'],['gmina','town','town']])
                hit = index.loc[[(3,vol,r.index_unit,r.section,r.index_page,r.index_name)]]
                self.assertEqual(len(hit),1)
                self.assertEqual(hit.pop31.item(),r.pop31)
                for col, field, total in [('pop','population','pop21'),('bld','buildings','bld21')]:
                    self.assertEqual(parts[col].tolist(),list(map(int,getattr(r,field).split('|'))))
                    self.assertEqual(parts[col].sum(),getattr(r,total))
                    self.assertEqual(hit[total].item(),getattr(r,total))
        queue = pd.read_csv(ROOT/'outputs/coverage/geocoding_queue.csv')
        self.assertFalse(seen.intersection((r.vol,f'{r.page}/{r.row}') for r in queue.itertuples()))

    def test_city_requires_all_components(self):
        loc = pd.DataFrame(dict(vol='stanislawowskie',page=['p-029','p-028','p-028'],
                                row=[11,48,50],pop=[6633,28204,16554]))
        q = pd.DataFrame(dict(vk=loc.vol,uk='stanislawowski'))
        out = pd.DataFrame(index=loc.index,columns='part unit section gmina g21 g31 how'.split())
        apply_combined(loc.iloc[:2],q,out)
        self.assertTrue(out.isna().all().all())
        apply_combined(loc,q,out)
        self.assertTrue(out.g21.eq(51391).all() and out.g31.eq(60256).all())

    def test_growth_applied_to_reviewed_groups(self):
        fields = ['vol','powiat_1921','powiat','pop21','gmina_1932','growth_gmina','qid']
        loc = pd.read_csv(ROOT/'data/processed/localities_1931_downscaled.csv',usecols=fields)
        groups = loc.groupby(['vol','powiat_1921','gmina_1932'])
        for r in pd.read_csv(ROOT/'config/combined_matches.csv').itertuples():
            rows = groups.get_group((r.vol,r.powiat,r.index_name))
            self.assertCountEqual(rows.pop21,list(map(int,r.population.split('|'))))
            self.assertEqual(rows.powiat.nunique(),1)
            # Growth factors are rounded to one decimal in the atlas source.
            self.assertTrue(rows.growth_gmina.sub(r.pop31/r.pop21).abs().le(.051).all())
        korzowa = loc[loc.qid.eq('Q4233031')]
        self.assertEqual(korzowa.powiat.item(),'PODHAJECKI')
        self.assertEqual(korzowa.gmina_1932.item(),'Korzowa')

    def test_population_only_pairs(self):
        raw = pd.read_csv(ROOT/'data/processed/skorowidz1921/lwowskie_geocoded.csv').set_index(['page','row'])
        index = load_index()
        reviewed = pd.read_csv(ROOT/'config/reviewed_gazetteer.csv')
        combined = pd.read_csv(ROOT/'config/combined_matches.csv')
        for qid, name, delta in [('Q4319002','Gaje Niżne',4), ('Q4439770','Stara Ropa',-1)]:
            group = reviewed[reviewed.qid.eq(qid)]
            self.assertCountEqual(group.quality,['reviewed gazetteer','shared place proxy'])
            parts = raw.loc[list(zip(group.page,group.row))]
            unit = index[index.unit.eq(group.unit.iloc[0]) & index.name.eq(name)]
            self.assertEqual(parts['pop'].sum(),unit.pop21.item())
            self.assertEqual(parts.bld.sum()-unit.bld21.item(),delta)
            self.assertFalse(combined.qid.eq(qid).any())
