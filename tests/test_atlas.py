"""Check the delivered offline atlas against its source CSV."""
import base64
import gzip
import json
from pathlib import Path
import re
import unittest

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]


class Atlas(unittest.TestCase):
    def test_export_matches_source(self):
        html = (ROOT / 'outputs/maps/settlements.html').read_text()
        blob = re.search(r"atob\('([A-Za-z0-9+/=]+)'\)", html).group(1)
        data = json.loads(gzip.decompress(base64.b64decode(blob)))
        frame = pd.read_csv(ROOT / 'data/processed/localities_1931_downscaled.csv',
                            low_memory=False)
        groups = ['pl', 'ukr', 'bel', 'polesian', 'jew', 'de', 'lit', 'ru', 'cz', 'other']
        cols = [f'{s}_{g}' for s in data['scenarios'] for g in groups]
        np.testing.assert_array_equal(np.array(data['counts']) / 10, frame[cols].values)
        self.assertEqual([r[0] for r in data['meta']], frame.name.fillna('Unnamed record').tolist())
        coords = [(i, x, -y) for x, y, ids in data['positions'] for i in ids]
        np.testing.assert_array_equal(sorted(coords), frame[['x', 'y']].reset_index().values)

        pairs = {p['indexRow']:p for p in data['municipal'] if 'audit' in p}
        sequence = pd.read_csv(ROOT/'outputs/coverage/municipal_sequence.csv')
        district = sequence.dropna(subset=['reference'])
        outlines = {p['indexRow']:p for p in data['outlines']}
        names = {a['name'] for a in data['areas']}
        self.assertEqual(len(outlines),len(sequence)-len(district))
        for r in sequence[sequence.reference.isna()].itertuples():
            p = outlines[r.index_row]
            self.assertIn(p['district'],names)
            self.assertEqual(p['district'],r.indexed_district)
            self.assertEqual(p['audit']['metres'],r.boundary_m)
            self.assertEqual(p['audit']['id'],r.atlas_row-1)
            self.assertNotIn('x',p)
            self.assertNotIn('y',p)
        within = pd.read_csv(ROOT/'outputs/validation/municipal_gazetteer.csv').query('distance_m > 5000')
        self.assertEqual(len(pairs),len(district)+len(within))
        for kind, table in [('district',district),('within',within)]:
            for r in table.itertuples():
                point = pairs[r.index_row]
                audit = point['audit']
                self.assertEqual((audit['kind'],audit['id']), (kind,r.atlas_row-1))
                row = frame.iloc[audit['id']]
                distance = np.hypot(point['x']-row.x,point['y']+row.y)
                expected = r.shift_km*1000 if kind=='district' else r.distance_m
                self.assertAlmostEqual(distance,expected,delta=6)
                self.assertEqual(audit['priority'],getattr(r,'priority',False))

        for kind, columns in {
            'nationality': ['nat_pl','nat_rus','nat_bel','nat_tut','nat_jew','nat_de','nat_oth','nat_unk'],
            'religion': ['rel_rc','rel_gc','rel_orth','rel_jew','rel_ev','rel_ochr','rel_onchr','rel_unk'],
        }.items():
            census = data['census'][kind]
            valid = frame.pop21.gt(0) & frame[columns].sum(axis=1).eq(frame.pop21)
            self.assertEqual(len(census['labels']),len(columns))
            np.testing.assert_array_equal([r is not None for r in census['rows']],valid)
            observed = np.asarray([r for r in census['rows'] if r is not None],dtype=float)/10
            np.testing.assert_array_equal(observed,frame.loc[valid,columns].values)

        expected_register = frame.index[frame.quality.str.startswith('PRNG', na=False)]
        self.assertEqual(set(map(int,data['register'])),set(expected_register))
        for idx, (ref,kind,modern,volume,page,row) in data['register'].items():
            self.assertTrue(ref.startswith('places-poland'))
            self.assertEqual(volume,frame.at[int(idx),'vol'])
            self.assertTrue(page.startswith('p-'))
            self.assertTrue(modern and kind and isinstance(row,int))

        coverage = pd.read_csv(ROOT / 'outputs/coverage/districts.csv').set_index('powiat')
        methods = pd.read_csv(ROOT / 'outputs/validation/district_margins.csv').set_index('powiat')
        estimates = pd.read_csv(ROOT / 'data/processed/model_v2_identity.csv')
        wide = estimates.pivot(index='powiat', columns='group', values=data['scenarios'])
        ledger = pd.read_csv(ROOT/'outputs/coverage/settlement_sources.csv')
        self.assertEqual(data['provenance'], {
            str(r.record-1): [r.vol, r.page, r.row, r.method] for r in ledger.itertuples()})
        areas = data['areas']
        ledger = pd.read_csv(ROOT/'outputs/coverage/municipal_points.csv')
        pairs = pd.read_csv(ROOT/'outputs/coverage/settlement_municipal.csv')
        linked = {p['indexRow']: (p['censusRecord'],p['censusBuildings'],p['censusOffset'])
                  for p in data['municipal'] if 'censusRecord' in p}
        self.assertEqual(linked, {r.index_row:(r.record,r.bld21,r.offset_m) for r in pairs.itertuples()})
        claims = pd.read_csv(ROOT/'config/growth_collisions.csv')
        marked = {p['indexRow']:p for p in data['municipal'] if 'competing' in p}
        self.assertEqual(set(marked),set(claims.index_row))
        for index_row, rows in claims.groupby('index_row'):
            point = marked[index_row]
            self.assertEqual(point['recoveredGrowth'], bool(rows.decision.eq('use').any()))
            self.assertEqual(point['competing'], [
                dict(name=r.name,population=r.pop,key=f'{r.vol}/{r.page}/{r.row}')
                for r in rows[~rows.linked].itertuples()])
        missing = ledger[ledger.reference.isna()].set_index('index_row')
        pending = [r for a in areas for r in a['pending']]
        self.assertCountEqual([r['indexRow'] for r in pending], missing.index)
        for a in areas:
            self.assertEqual(a['pendingPop'], sum(r['pop31'] or 0 for r in a['pending']))
        self.assertEqual(sum(a['pendingPop'] for a in areas), missing.pop31.sum())
        for r in pending:
            self.assertEqual(r['status'], missing.at[r['indexRow'], 'status'])
            self.assertEqual(r['name'], missing.at[r['indexRow'], 'name'])
        returns = pd.read_csv(ROOT/'outputs/coverage/unlocated_returns.csv').set_index('index_row')
        exported = [(a['name'], r) for a in areas for r in a.get('unlocated', [])]
        self.assertCountEqual([r['indexRow'] for _, r in exported], returns.index)
        for district, r in exported:
            src = returns.loc[r['indexRow']]
            self.assertEqual(district, src.district)
            self.assertEqual(r['sequence'], src.sequence if pd.notna(src.sequence) else '')
            for kind in ('religion', 'nationality'):
                self.assertEqual(sum(n for _, n in r['counts'][kind]), src.pop21)
        base = pd.read_csv(ROOT/'data/processed/powiat_base_1931.csv').query('pop31 > 0').set_index('powiat')
        for prefix, keys in [('lang31', 'pl ukr rus bel ru de yi he oth'),
                             ('rel31', 'rc gc orth ev jew ochr oth')]:
            view = data['census'][prefix]
            rows = pd.DataFrame.from_dict(view['districts'], orient='index') / 10
            self.assertEqual(set(rows.index), set(base.index))
            self.assertEqual(view['labels'][-1], 'Unallocated')
            regional = view['regional']
            expected = [78,67,67] if prefix == 'lang31' else [100,73,72]
            self.assertEqual([sum(k in rows for rows in regional.values())
                              for k in ('total','urban','rural')],expected)
            for area in areas:
                if prefix == 'lang31':
                    raw = (area['t12'] or {}).get('counts',{})
                else:
                    raw = {r['area']:r for r in area['t11'] or []}
                mapped = regional.get(area['name'],{})
                self.assertEqual(set(mapped),set(raw))
                for scope, values in mapped.items():
                    self.assertEqual(len(values),len(view['labels']))
                    self.assertEqual(sum(values),10*raw[scope]['total'])
                    self.assertEqual(values[0],10*raw[scope]['pl' if prefix=='lang31' else 'rc'])
                    self.assertTrue(min(values)>=0)
                if len(mapped)==3:
                    np.testing.assert_array_equal(mapped['total'],np.add(mapped['urban'],mapped['rural']))
            self.assertTrue((rows >= 0).all().all())
            np.testing.assert_allclose(rows.sum(axis=1), base.loc[rows.index, 'pop31'])
            np.testing.assert_allclose(rows.iloc[:, :-1], base.loc[rows.index, [
                prefix+'_'+k for k in keys.split()]])
        self.assertEqual(len(areas), len(coverage))
        self.assertEqual({a['name'] for a in areas}, set(coverage.index))
        for area in areas:
            district = area['name']
            self.assertTrue(area['rings'])
            self.assertEqual(area['coverage'], coverage.at[district, 'mapped_pct'])
            self.assertEqual(area['mapped'], coverage.at[district, 'mapped'])
            self.assertEqual(area['method'], methods.at[district, 'area_method'])
            self.assertEqual(area['language'], methods.at[district, 'table12_total'])
        expected = wide.reindex(index=[a['name'] for a in areas],
                                columns=pd.MultiIndex.from_product([data['scenarios'], groups]))
        np.testing.assert_array_equal(np.array([a['sums'] for a in areas]) / 10, expected.values)
        modern = {r['qid']:r for r in data['references'] if r.get('qid')}
        links = [r for r in data['references'] if r.get('candidate')]
        self.assertEqual(len(links),87)
        for link in links:
            item = modern[link['candidate']]
            self.assertEqual(item['district'],link['district'])
            self.assertLessEqual(link['offset'],2000)
            self.assertNotIn('qid',link)
            self.assertNotIn('pop21',item)
            self.assertNotIn('pop31',item)


class TownPopulation(unittest.TestCase):
    def test_constraints(self):
        points = pd.read_csv(ROOT/'outputs/validation/town_population_points.csv')
        source = pd.read_csv(ROOT/'data/processed/localities_1931_downscaled.csv', low_memory=False)
        self.assertTrue(points.record.is_unique)
        local = source.iloc[points.record - 1]
        np.testing.assert_array_equal(local.powiat, points.powiat)
        groups = list(points.columns[3:])
        self.assertTrue(points[groups].ge(0).all().all())
        np.testing.assert_allclose(points.groupby('powiat')[groups].sum(),
            local.groupby('powiat')[['literal_'+g for g in groups]].sum(), atol=.001)
        towns = points[points.town].groupby('powiat')[groups].sum()
        short = pd.read_csv(ROOT/'research/short1931/districts.csv').query("status=='paired'").set_index('powiat').loc[towns.index]
        np.testing.assert_allclose(towns.sum(axis=1), short.urban_pop, atol=.001)
        np.testing.assert_allclose(towns.pl, short.urban_pl, atol=.001)
