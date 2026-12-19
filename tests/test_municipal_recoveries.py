"""Recheck the three municipal returns promoted to settlement markers."""
from pathlib import Path
import sys
import unittest

import pandas as pd
from scipy.spatial import cKDTree

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
from dwelling_sequence import audit
from match_settlement_index import dwelling_leads
from gmina_growth import key, load_index


class MunicipalRecoveries(unittest.TestCase):
    def test_crosswalk(self):
        folder = ROOT/'outputs/coverage'
        links = pd.read_csv(folder/'settlement_municipal.csv')
        self.assertTrue(links.record.is_unique and links.index_row.is_unique)
        self.assertTrue({5064,6353,12931}.issubset(links.index_row))
        index = pd.read_csv(folder/'municipal_points.csv').set_index('index_row')
        target = index.loc[links.index_row].reset_index()
        self.assertFalse(target.reference.str.startswith('settlement:').any())
        self.assertTrue(target.marks.isna().all())
        points = pd.read_csv(ROOT/'data/processed/localities_1931_downscaled.csv', low_memory=False)
        source = points.iloc[links.record.to_numpy()-1].reset_index(drop=True)
        for col in ['pop21','powiat']:
            self.assertTrue(source[col].eq(target[col]).all())
        self.assertTrue(target.bld21.eq(links.bld21).all())
        from model_v0 import GROUPS
        estimate = source[['best_'+g for g in GROUPS]].sum(axis=1).round(1)
        self.assertTrue(estimate.eq(links.estimate31).all())
        self.assertTrue((estimate-target.pop31).round(1).eq(links.gap31).all())
        self.assertTrue((100*links.gap31/target.pop31).round(2).eq(links.gap_pct).all())
        self.assertTrue(source.growth_gmina.isna().eq(links.growth_input.eq('none')).all())
        used = links.growth_input.eq('consistent')
        self.assertTrue(source.loc[used,'gmina_1932'].eq(target.loc[used,'name']).all())
        self.assertTrue(source.loc[used,'growth_gmina'].eq(
            (target.pop31/target.pop21).round(1)[used]).all())
        self.assertTrue(source['name'].map(key).eq(target['name'].map(key)).all())
        distance = ((source.x-target.x)**2 + (source.y-target.y)**2)**.5
        self.assertTrue(distance.le(2500).all())
        self.assertTrue(distance.round(1).eq(links.offset_m).all())

    def test_locations(self):
        points = pd.read_csv(ROOT/'data/processed/localities_1931_downscaled.csv', low_memory=False)
        anchors = points[points.quality.eq('exact')].drop_duplicates(['x','y'],keep=False)
        tree = cKDTree(anchors[['x','y']])
        index = pd.read_csv(ROOT/'outputs/coverage/municipal_points.csv').set_index('index_row')
        ledger = pd.read_csv(ROOT/'outputs/coverage/settlement_sources.csv').set_index(['vol','page','row'])
        candidates = []
        for vol, page, row, entry in [('lwowskie','p-057',30,12931), ('poznanskie','p-101',65,5064),
                                      ('poznanskie','p-144',21,6353)]:
            marker = index.loc[entry]
            record = ledger.at[(vol,page,row),'record']
            point = points.iloc[record-1]
            self.assertEqual((point['name'],point.pop21,point.powiat),
                             (marker['name'],marker.pop21,marker.powiat))
            self.assertAlmostEqual(point.x, marker.x, delta=.2)
            self.assertAlmostEqual(point.y, marker.y, delta=.2)
            distance, ids = tree.query([point.x,point.y],5)
            self.assertLess(distance[-1], 5200)
            nearby = anchors.iloc[ids]
            self.assertTrue(nearby.vol.eq(vol).all())
            self.assertTrue(nearby.powiat_1921.eq(point.powiat_1921).all())
            candidates.append(dict(vol=vol, page=page, row=row, powiat=point.powiat_1921,
                                   gmina=point.gmina, name=point['name'], kind=point.kind, pop=point.pop21, label_ocr=''))
        matches = audit(dwelling_leads(pd.DataFrame(candidates), load_index()))
        self.assertCountEqual(matches.name_index,['Zawoje','Szymonki','Kosowo'])
        self.assertFalse(matches.collision.any())
        self.assertTrue(matches.before_match.all())
        self.assertTrue(matches.loc[matches.name_index.eq('Zawoje'),'after_match'].item())
