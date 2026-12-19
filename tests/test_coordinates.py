"""Cross-check reviewed coordinates with the 1931 index and 1934 geography."""
from pathlib import Path
import sys
import unittest

import geopandas as gpd
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from gmina_growth import key, unit_of, voiv_key


class ReviewedCoordinates(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fixes = pd.read_csv(ROOT / 'config/settlement_coordinates.csv')

    def test_volhynia_clipped_labels(self):
        fixes = pd.read_csv(ROOT/'config/reviewed_gazetteer.csv')
        fixes = fixes[fixes.evidence.str.startswith('Provisional Volhynia location.')]
        self.assertEqual(len(fixes),8)
        self.assertTrue(fixes.ukrainian.notna().all())
        raw = pd.read_csv(ROOT/'data/processed/skorowidz1921/wolynskie_geocoded.csv').set_index(['page','row'])
        places = pd.read_csv(ROOT/'data/processed/wikidata_places.csv')
        for r in fixes.itertuples():
            src = raw.loc[(r.page,r.row)]
            self.assertEqual((src.gmina,src['pop'],src.quality),(r.gmina,r.pop,r.previous))
            district = places[places.unit.eq(r.unit)]
            if r.gmina == 'Brany':
                suffix = key(src.label_ocr)
                if suffix == 'laliczany':
                    suffix = suffix[1:]
                matches = district[district.nk.str.endswith(suffix,na=False)]
                self.assertEqual(matches.qid.tolist(),[r.qid])
                self.assertEqual(key(r.name)[1:],suffix)
            else:
                self.assertEqual(key(src['name']),key(r.modern))
                self.assertEqual(district[district.nk.eq(key(r.name))].qid.tolist(),[r.qid])

    def test_qualified_village_names(self):
        from gmina_growth import load_index
        places = pd.read_csv(ROOT / 'config/reviewed_gazetteer.csv')
        selected = places[places.evidence.str.contains('matches name and ')].copy()
        self.assertGreaterEqual(len(selected), 22)
        index = load_index().query("section == 'rural'")
        modern = pd.read_csv(ROOT / 'data/processed/wikidata_places.csv').set_index('qid')
        for r in selected.itertuples():
            place = modern.loc[r.qid]
            self.assertEqual((r.lat, r.lon, r.unit), (place.lat, place.lon, place.unit))
            hit = index[(index.vk == r.vol) & (index.nk == key(r.source_name)) &
                        (index.pop21 == r.pop)]
            self.assertEqual(len(hit), 1, r.name)
            entry = hit.iloc[0]
            self.assertEqual(entry.unit.replace('nodwornianski', 'nadwornianski'), r.unit)
            self.assertIn(f'part {entry.part} page {entry.page} ', r.evidence)

    def test_galician_municipalities(self):
        from gmina_growth import load_index
        places = pd.read_csv(ROOT / 'config/reviewed_gazetteer.csv')
        selected = places[places.evidence.str.contains('after OCR review with 1931 index')]
        self.assertGreaterEqual(len(selected), 14)
        index = load_index().query("section == 'rural'")
        modern = pd.read_csv(ROOT / 'data/processed/wikidata_places.csv').set_index('qid')
        for r in selected.itertuples():
            place = modern.loc[r.qid]
            self.assertEqual((r.lat, r.lon, r.unit, r.vol),
                             (place.lat, place.lon, place.unit, place.vk))
            matches = index[(index.vk == r.vol) & (index.unit == r.unit) &
                            (index.pop21 == r.pop)]
            self.assertEqual(len(matches), 1, r.name)
            entry = matches.iloc[0]
            self.assertIn(f'part {entry.part} page {entry.page} {entry["name"]} in {entry.unit}', r.evidence)

    def test_dwelling_leads_stay_in_queue(self):
        leads = pd.read_csv(ROOT/'outputs/coverage/dwelling_leads.csv')
        queue = pd.read_csv(ROOT/'outputs/coverage/geocoding_queue.csv')
        keys = ['vol','powiat','page','row','pop']
        self.assertEqual(len(leads.merge(queue, on=keys, validate='m:1')), len(leads))
        self.assertTrue(leads.bld.gt(0).all())
        self.assertTrue(leads.collision.eq((leads.queue_rows > 1) | (leads.index_rows > 1)).all())
        self.assertFalse(leads[~leads.collision].duplicated(keys).any())

    def test_reviewed_sequences(self):
        from dwelling_sequence import audit
        from gmina_growth import load_index
        from match_settlement_index import dwelling_leads
        reviewed = pd.read_csv(ROOT/'config/reviewed_gazetteer.csv')
        selected = reviewed[reviewed.evidence.str.contains('Adjacent matches')].copy()
        self.assertGreaterEqual(len(selected), 8)
        selected['kind'] = 'gmina'
        selected['label_ocr'] = selected.source_name
        rows = audit(dwelling_leads(selected,load_index()))
        self.assertEqual(len(selected),len(rows))
        self.assertTrue((rows.before_match | rows.after_match).all())
        for r in rows.itertuples():
            fix = selected[(selected.vol == r.vol) & (selected.page == r.page) &
                           (selected.row == r.row)].iloc[0]
            for side in ['before','after']:
                if getattr(r,side+'_match'):
                    pop = int(getattr(r,side+'_pop_source'))
                    bld = int(getattr(r,side+'_bld_source'))
                    self.assertIn(f'{side} {pop} people, {bld} dwellings',fix.evidence)

    def test_dwelling_geography(self):
        leads = pd.read_csv(ROOT/'outputs/coverage/dwelling_leads.csv').query('not collision')
        audit = pd.read_csv(ROOT/'outputs/coverage/dwelling_geography.csv')
        keys = ['vol','page','row']
        self.assertCountEqual(leads[keys].itertuples(index=False, name=None),
                              audit[keys].drop_duplicates().itertuples(index=False, name=None))
        matched = audit[audit.qid.notna()]
        self.assertTrue(matched.namesakes.eq(matched.groupby(keys).qid.transform('size')).all())
        self.assertTrue(matched.agree.between(0,5).all())
        self.assertTrue(matched.gap_m.le(matched.fifth_m).all())
        supported = matched[matched.status.eq('review location')]
        self.assertTrue(supported.inside.eq(True).all())
        self.assertTrue(supported.namesakes.eq(1).all())
        self.assertTrue(supported.gap_m.gt(350).all())
        self.assertTrue(supported.agree.ge(3).all())
        self.assertTrue(supported.fifth_m.le(12000).all())

    def test_reviewed_dwelling_counts(self):
        from audit_district_matches import ALIASES
        from gmina_growth import load_index
        from match_settlement_index import dwelling_leads
        reviewed = pd.read_csv(ROOT/'config/reviewed_gazetteer.csv')
        selected = reviewed[reviewed.evidence.str.contains('dwellings and population in index')].copy()
        self.assertGreaterEqual(len(selected), 8)
        selected['kind'] = 'gmina'
        selected['label_ocr'] = selected.source_name
        leads = dwelling_leads(selected, load_index())
        self.assertFalse(leads.collision.any())
        self.assertEqual(len(selected), len(leads))
        for r in leads.itertuples():
            fix = selected[(selected.vol == r.vol) & (selected.page == r.page) &
                           (selected.row == r.row)].iloc[0]
            self.assertEqual(fix['name'], r.name_index)
            self.assertEqual(fix.unit, ALIASES.get((r.vol, r.unit), r.unit))
            self.assertIn(f'{int(r.bld)} dwellings and population in index part {r.part} page {r.page_index}', fix.evidence)

    def test_krasne_sequence(self):
        raw = pd.read_csv(ROOT/'data/processed/skorowidz1921/lwowskie_geocoded.csv',low_memory=False)
        rows = raw[raw.page.eq('p-052') & raw.row.between(56,58) & raw.powiat.eq('Rzeszów')]
        index = pd.read_csv(ROOT/'outputs/coverage/municipal_points.csv')
        entries = index[index.index_row.between(12620,12622)]
        self.assertEqual(rows['pop'].tolist(),entries.pop21.tolist())
        self.assertEqual(rows.name.tolist(),['Kraczkowa','Krasna','Lecka'])
        self.assertEqual(entries.name.tolist(),['Kraczkowa','Krasne','Łęcka'])
        self.assertEqual((rows.bld.iloc[1],entries.bld21.iloc[1]),(3,311))
        places = pd.read_csv(ROOT/'data/processed/localities_1931_downscaled.csv',
                             usecols=['qid','powiat','name','pop21'])
        places = places.set_index('qid')
        for qid, name, district, pop in [('Q6436225','Krasne','RZESZOWSKI',1547),
                                         ('Q5191986','Krasna','KROŚNIEŃSKI',1403)]:
            p = places.loc[qid]
            self.assertEqual((p['name'],p.powiat,p.pop21),(name,district,pop))

    def test_municipal_offsets(self):
        fixes = pd.read_csv(ROOT/'config/reviewed_gazetteer.csv')
        selected = fixes[fixes.evidence.str.startswith('Municipal offset review.')]
        self.assertEqual((len(selected),selected['pop'].sum()), (7,3867))
        index = pd.read_csv(ROOT/'outputs/coverage/municipal_points.csv').set_index('index_row')
        for vol, group in selected.groupby('vol'):
            original = pd.read_csv(ROOT/f'data/processed/skorowidz1921/{vol}_geocoded.csv',
                                   low_memory=False).set_index(['page','row'])
            for fix in group.itertuples():
                raw = original.loc[(fix.page,fix.row)]
                entry = index.loc[int(fix.evidence.split('Index row ')[1].split()[0])]
                self.assertEqual((raw['pop'],raw.bld,key(raw['name'])),
                                 (entry.pop21,entry.bld21,key(entry['name'])))
                self.assertEqual((fix.qid,fix.lat,fix.lon),(entry.qid,entry.lat,entry.lon))
                self.assertGreater((raw.x-entry.x)**2+(raw.y-entry.y)**2,5000**2)

    def test_district_relocations(self):
        fixes = pd.read_csv(ROOT/'config/reviewed_gazetteer.csv')
        fixes = fixes[fixes.evidence.str.startswith('District relocation from ')]
        self.assertGreaterEqual(len(fixes), 37)
        places = pd.read_csv(ROOT/'data/processed/wikidata_places.csv').set_index('qid')
        for r in fixes.itertuples():
            place = places.loc[r.qid]
            self.assertEqual((r.lat,r.lon,r.unit), (place.lat,place.lon,place.unit))
            self.assertEqual(key(r.source_name), key(place.modern))
            self.assertNotEqual(unit_of(r.evidence.split(' from ')[1].split(' by ')[0]), r.unit)
        audit = pd.read_csv(ROOT/'outputs/coverage/relocation_review.csv')
        close = audit.boundary_check.eq('near_boundary')
        far = audit.boundary_check.eq('check_location')
        self.assertTrue(audit.loc[close,'boundary_km'].between(0,3).all())
        self.assertTrue(audit.loc[far,'boundary_km'].ge(3).all())
        self.assertTrue(audit.record.is_unique)
        self.assertFalse(audit.target.eq(audit.district.map(unit_of)).any())
        self.assertTrue(audit.loc[audit.qid.notna(),'agree'].between(0,5).all())
        self.assertTrue(audit.loc[audit.qid.isna(),'shift_km'].isna().all())
        self.assertTrue(audit.merge(fixes,on=['vol','page','row']).empty)

    def test_relocation_register(self):
        proof = pd.read_csv(ROOT/'config/relocation_register.csv')
        fixes = pd.read_csv(ROOT/'config/reviewed_gazetteer.csv')
        checked = proof.merge(fixes,on=['vol','page','row','qid'],validate='1:1')
        self.assertEqual(len(checked),len(proof))
        self.assertTrue(checked.record_pr.is_unique)
        self.assertTrue((checked.boundary_km.gt(3) & checked.shift_km.gt(5) &
                         checked.agree.ge(4) & checked.fifth_m.lt(12000) & checked.gap_m.gt(350)).all())
        points = gpd.GeoSeries(gpd.points_from_xy(checked.lon,checked.lat),crs=4326).to_crs(3035)
        distances = ((points.x-checked.x)**2+(points.y-checked.y)**2)**.5
        self.assertTrue((distances-checked.distance).abs().lt(.01).all())
        self.assertTrue(distances.le(500).all())
        self.assertTrue(checked.gmina.str.startswith('III.').eq(checked.quality.eq('shared place proxy')).all())
        for r in checked.itertuples():
            self.assertIn(r.record_pr,r.evidence)

    def test_halicz_namesakes(self):
        rows = pd.read_csv(ROOT/'data/processed/localities_1931_downscaled.csv',
                           usecols=['name','kind','powiat','pop21','x','y'])
        namesakes = rows[rows.name.eq('Halicz')].set_index('kind')
        self.assertEqual(namesakes.loc['town',['powiat','pop21']].tolist(), ['STANISŁAWOWSKI',3442])
        self.assertEqual(namesakes.loc['gmina',['powiat','pop21']].tolist(), ['PODHAJECKI',1447])
        delta = namesakes.loc['town',['x','y']] - namesakes.loc['gmina',['x','y']]
        self.assertAlmostEqual((delta**2).sum()**.5/1000,33.51,places=2)

    def test_kozmin_location_only(self):
        from gmina_growth import load_index
        index = pd.read_csv(ROOT/'data/processed/gmin1931/gminy_cz2.csv')
        match = index.query("name=='Koźmin' and unit=='krotoszynski' and section=='towns'")
        self.assertEqual(match[['page','bld21','pop21','marks']].values.tolist(), [[33,524,4999,'e']])
        self.assertTrue(load_index().query("name=='Koźmin' and unit=='krotoszynski'").empty)
        mapped = pd.read_csv(ROOT/'data/processed/localities_1931_downscaled.csv',
                             usecols=['qid','powiat','pop21','pop31_gmina'])
        town = mapped[mapped.qid.eq('Q679745')]
        self.assertEqual(town[['powiat','pop21']].values.tolist(), [['KROTOSZYŃSKI',4999]])
        self.assertTrue(town.pop31_gmina.isna().all())

    def test_nearby_names(self):
        from nearby_names import audit
        rows = pd.DataFrame([
            ('A', 'fuzzy', 0), ('B', 'exact', 50), ('C', 'reviewed gazetteer', 30),
            ('D', 'good', 100), ('D', 'exact', 240), ('E', 'fuzzy', 400)
        ], columns=['name','quality','x']).assign(y=0, pop21=12, vol='v', powiat_1921='p', gmina='g')
        result = audit(rows)
        self.assertEqual(result[['record','anchor_record','metres']].values.tolist(), [[1,3,30]])

    def test_unique_sources(self):
        self.assertFalse(self.fixes.duplicated(['vol', 'page', 'row']).any())
        self.assertTrue(self.fixes.geonameid.is_unique)

    def test_index(self):
        files = (ROOT / 'data/processed/gmin1931').glob('gminy_cz*.csv')
        towns = pd.concat(map(pd.read_csv, files))
        for f in self.fixes.itertuples():
            rows = towns[(towns.section == f.section) & (towns.unit == f.unit) & (towns.pop21 == f.index_pop21)]
            self.assertIn(key(f.name), rows.name.map(key).values, f.name)

    def test_grabow_export(self):
        rows = pd.read_csv(ROOT / 'data/processed/localities_1931_downscaled.csv',
                           low_memory=False, usecols=['vol', 'powiat_1921', 'name', 'pop21', 'powiat', 'voiv'])
        town = rows[(rows.vol == 'poznanskie') & (rows.powiat_1921 == 'Ostrzeszów')
                    & (rows.name == 'Grabów')]
        self.assertEqual(town[['pop21', 'powiat', 'voiv']].values.tolist(),
                         [[1730, 'KĘPIŃSKI', 'POZNAŃSKIE']])

    def test_district(self):
        districts = gpd.read_file(ROOT / 'data/processed/powiats_1934.gpkg').to_crs(3035)
        places = gpd.GeoDataFrame(self.fixes, geometry=gpd.points_from_xy(
            self.fixes.lon, self.fixes.lat), crs=4326).to_crs(3035)
        matches = gpd.sjoin(places, districts[['geometry', 'powiat', 'voiv']])
        self.assertEqual(len(matches), len(places))
        self.assertTrue(matches.index.is_unique)
        for f in matches.itertuples():
            if f.geonameid == 3098470:
                self.assertEqual(f.powiat_right, 'WIELUŃSKI')
                target = districts[districts.powiat.map(key) == f.unit]
                self.assertLess(target.distance(f.geometry).min(), 250)
                continue
            self.assertEqual(unit_of(f.powiat_right), f.unit, f.name)
            region = 'slaskie' if f.vol == 'cieszynskie' else f.vol
            self.assertEqual(voiv_key(f.voiv), region, f.name)


class IndexMatching(unittest.TestCase):
    def test_require_unique_index_and_same_region(self):
        from match_settlement_index import crosswalk
        q = pd.DataFrame([dict(name='Zblewo', gmina='II. Gminy', kind='gmina',
                               vol='pomorskie', pop=2169, page='p-059')])
        g = pd.DataFrame([dict(name='Zblewo', nk='zblewo', section='rural',
                               vk='pomorskie', pop21=2169, pop31=2476,
                               page=83, part=2, unit='starogardzki')])
        self.assertEqual(len(crosswalk(q, g)), 1)
        self.assertTrue(crosswalk(q, pd.concat([g, g])).empty)
        self.assertTrue(crosswalk(q, g.assign(vk='poznanskie')).empty)
        self.assertTrue(crosswalk(q.assign(gmina='Other village'), g).empty)
        from match_settlement_index import damaged_names
        damaged = q.assign(name=None)
        self.assertEqual(damaged_names(damaged, g).name.tolist(), ["Zblewo"])
        self.assertTrue(damaged_names(q, g).empty)
        self.assertTrue(damaged_names(damaged, pd.concat([g, g])).empty)
        self.assertTrue(damaged_names(pd.concat([damaged, damaged]), g).empty)


class HistoricalDistricts(unittest.TestCase):
    def test_bedzin_search_area(self):
        from geocode_localities import stem_powiats
        targets, _ = stem_powiats('Będzin', 'KIELECKIE')
        self.assertIn('ZAWIERCIAŃSKI', targets)
        self.assertIn('BĘDZIŃSKI', targets)

    def test_konstantynow_search_area(self):
        from geocode_localities import POWIATS_1921
        self.assertEqual(set(POWIATS_1921['lubelskie']['Konstantynów']),
                         {'BIALSKI (BIAŁA PODLASKA)', 'SIEDLECKI'})

    def test_reviewed_locations(self):
        fixes = pd.read_csv(ROOT / 'config/district_coordinates.csv')
        self.assertFalse(fixes.duplicated(['vol', 'page', 'row']).any())
        from rapidfuzz.distance import Levenshtein
        for f in fixes.itertuples():
            if key(f.source_name) != key(f.gn_name):
                # One OCR substitution is supported by a matching gmina seat.
                self.assertEqual(key(f.gmina), key(f.gn_name))
                self.assertEqual(Levenshtein.distance(key(f.source_name), key(f.gn_name)), 1)

        pw = gpd.read_file(ROOT / 'data/processed/powiats_1934.gpkg')
        points = gpd.GeoDataFrame(fixes, geometry=gpd.points_from_xy(
            fixes.lon, fixes.lat), crs=4326).to_crs(pw.crs)
        joined = gpd.sjoin(points, pw[['geometry', 'powiat']], predicate='within')
        self.assertEqual(len(joined), len(fixes))
        self.assertTrue(joined.index.is_unique)
        self.assertTrue((joined.powiat_right == joined.district).all())


class WikidataMatches(unittest.TestCase):
    def test_reference_and_census(self):
        import gmina_growth as gg
        ref = pd.read_csv(ROOT / 'data/processed/wikidata_places.csv')
        fixes = pd.read_csv(ROOT / 'config/wikidata_coordinates.csv')
        self.assertFalse(fixes.duplicated(['vol', 'page', 'row']).any())
        fixes['vk'] = fixes.vol
        fixes['nk'] = fixes.name_index.map(key)
        keys = ['vk', 'unit', 'nk']
        unique = ref.drop_duplicates(keys, keep=False)
        joined = fixes.merge(unique, on=keys + ['qid', 'modern', 'lon', 'lat'], validate='m:1')
        self.assertEqual(len(joined), len(fixes))
        fixes['pop21'] = fixes.index_pop
        index = gg.load_index()
        census_keys = keys + ['section', 'pop21']
        unique_index = index.drop_duplicates(census_keys, keep=False)
        self.assertEqual(len(fixes.merge(unique_index, on=census_keys, validate='m:1')), len(fixes))
        proxies = fixes.quality.eq('merged village proxy')
        self.assertTrue((fixes.loc[~proxies, 'pop'] == fixes.loc[~proxies, 'index_pop']).all())
        for _, group in fixes[proxies].groupby('qid'):
            self.assertEqual(group['pop'].sum(), group.index_pop.iloc[0])
        self.assertTrue((fixes.section.eq('manor') == fixes.quality.eq('estate proxy')).all())

    def test_exported_points(self):
        data = ROOT / 'data/processed'
        rows = pd.read_csv(data / 'localities_1931_downscaled.csv', low_memory=False)
        self.assertFalse(rows.loc[rows.quality.eq('fuzzy'), 'name'].fillna('').str.strip().eq('').any())
        lisko = rows[rows.qid.eq('Q611086')]
        self.assertEqual(lisko[['name','powiat','pop21']].values.tolist(), [['Lisko','LESKI',3806]])
        selected = rows[rows.qid.notna()].copy()
        fixes = pd.read_csv(ROOT / 'config/wikidata_coordinates.csv')
        fixes = pd.concat([fixes, pd.read_csv(ROOT / 'config/neighbour_coordinates.csv')])
        fixes = pd.concat([fixes, pd.read_csv(ROOT / 'config/shared_relocations.csv')])
        fixes = pd.concat([fixes, pd.read_csv(ROOT / 'config/building_coordinates.csv')])
        fixes = pd.concat([fixes, pd.read_csv(ROOT / 'config/sequence_coordinates.csv')])
        fixes = pd.concat([fixes, pd.read_csv(ROOT / 'config/reviewed_gazetteer.csv')])
        fixes = pd.concat([fixes, pd.read_csv(ROOT / 'config/ocr_villages.csv')])
        fixes = pd.concat([fixes, pd.read_csv(ROOT / 'config/ordered_villages.csv')])
        selected['unit'] = selected.powiat.map(unit_of)
        fields = ['vol', 'qid', 'unit', 'name', 'quality', 'pop21']
        expected = fixes.rename(columns={'pop': 'pop21'})
        self.assertCountEqual(selected[fields].itertuples(index=False, name=None),
                              expected[fields].itertuples(index=False, name=None))

    def test_prng_matches(self):
        fixes = pd.read_csv(ROOT / 'config/prng_coordinates.csv')
        self.assertTrue(fixes.record.is_unique)
        self.assertFalse(fixes.duplicated(['vol','page','row']).any())
        self.assertTrue(fixes.previous.isin(['none','far']).all())
        auto = fixes[fixes.quality.eq('PRNG match')]
        self.assertTrue(auto.name.map(key).eq(auto.modern.map(key)).all())
        self.assertTrue((auto.gap_m > 350).all())
        self.assertTrue((auto.radius_m <= 12000).all())
        self.assertTrue((auto.third_m <= 7000).all())
        manual = fixes[fixes.quality.eq('PRNG reviewed')]
        review = pd.read_csv(ROOT/'config/prng_review.csv')
        pd.testing.assert_frame_equal(review,manual[review.columns].reset_index(drop=True))
        self.assertTrue(manual.record.str.startswith(('places-poland-parts:', 'places-poland:')).all())
        self.assertTrue(manual[manual.powiat.eq('Warszawa')].district.eq('WARSZAWSKI').all())
        self.assertTrue(all(r.name.endswith(r.modern) for r in manual.itertuples()))
        rows = pd.read_csv(ROOT/'data/processed/localities_1931_downscaled.csv', low_memory=False)
        mapped = rows[rows.quality.str.startswith('PRNG', na=False)]
        self.assertTrue(mapped.qid.isna().all())
        fields = ['vol','name','quality','pop21','powiat']
        moves = pd.read_csv(ROOT/'config/prng_relocations.csv')
        fixes = pd.concat([fixes,moves[moves.accepted],pd.read_csv(ROOT/'config/register_ocr.csv')])
        self.assertTrue(fixes.record.is_unique)
        points = gpd.GeoSeries(gpd.points_from_xy(fixes.lon, fixes.lat), crs=4326).to_crs(3035)
        fixes = fixes.assign(x=points.x.to_numpy().round(1),y=points.y.to_numpy().round(1))
        fields += ['x','y']
        expected = fixes.rename(columns={'pop':'pop21','powiat':'source','district':'powiat'})
        self.assertCountEqual(mapped[fields].itertuples(index=False, name=None),
                              expected[fields].itertuples(index=False, name=None))

    def test_relocation_evidence(self):
        review = pd.read_csv(ROOT/'config/prng_relocations.csv')
        self.assertFalse(review.duplicated(['vol','page','row']).any())
        moves = review[review.accepted]
        self.assertTrue(moves.support_qid.is_unique)
        self.assertTrue((moves.n >= 8).all())
        self.assertTrue((moves.old_radius_m > 15000).all())
        self.assertTrue((moves.radius_m <= 7000).all())
        self.assertTrue((moves.third_m <= 7000).all())
        self.assertTrue((moves.offset_m > 15000).all())
        self.assertTrue(moves.name.map(key).eq(moves.modern.map(key)).all())
        ref = pd.read_csv(ROOT/'data/processed/wikidata_places.csv')
        source = ref.set_index('qid').loc[moves.support_qid]
        self.assertEqual(source.nk.tolist(),moves.name.map(key).tolist())
        def points(frame):
            return gpd.GeoSeries(gpd.points_from_xy(frame.lon,frame.lat),crs=4326).to_crs(3035)
        distances = points(source).distance(points(moves))
        self.assertTrue((distances <= 500).all())
        self.assertTrue(((distances - moves.wiki_m.to_numpy()).abs() < 0.1).all())

    def test_neighbour_matches(self):
        fixes = pd.read_csv(ROOT / 'config/neighbour_coordinates.csv')
        self.assertTrue(fixes.qid.is_unique)
        self.assertFalse(fixes.duplicated(['vol','page','row']).any())
        self.assertTrue(fixes.quality.eq('neighbour match').all())
        self.assertTrue(fixes.previous.isin(['none','far']).all())
        self.assertTrue((fixes.gap_m > 350).all())
        self.assertTrue((fixes.third_m <= 7000).all())
        self.assertTrue((fixes.radius_m <= 12000).all())
        self.assertTrue(fixes.name.map(key).eq(fixes.modern.map(key)).all())
        ref = pd.read_csv(ROOT/'data/processed/wikidata_places.csv')
        fields = ['qid','modern','lat','lon','district']
        joined = fixes.merge(ref.rename(columns={'powiat':'district'}),on=fields,validate='1:1')
        self.assertEqual(len(fixes),len(joined))
        self.assertTrue(joined.types.str.contains('village').all())

    def test_building_matches(self):
        from gmina_growth import load_index
        fixes = pd.read_csv(ROOT/'config/building_coordinates.csv')
        self.assertTrue(fixes.qid.is_unique)
        self.assertFalse(fixes.duplicated(['vol','page','row']).any())
        self.assertTrue((fixes.similarity>=60).all())
        self.assertTrue((fixes.gap_m>300).all())
        self.assertTrue(fixes.section.eq('manor').equals(fixes.quality.eq('estate proxy')))
        idx = load_index().rename(columns={'vk':'vol','bld21':'bld','pop21':'pop'})
        unique = idx.drop_duplicates(['vol','pop','bld'],keep=False)
        joined = fixes.merge(unique,on=['vol','section','name','pop','bld','unit'],validate='1:1')
        self.assertEqual(len(fixes),len(joined))
        for volume,group in fixes.groupby('vol'):
            original = pd.read_csv(ROOT/f'data/processed/skorowidz1921/{volume}_geocoded.csv',low_memory=False)
            keys = ['powiat','page','row','pop','bld']
            self.assertEqual(len(group.merge(original,on=keys)),len(group))
        offsets = pd.read_csv(ROOT/'outputs/validation/building_offsets.csv')
        self.assertTrue(offsets.offset_m.notna().all())
        self.assertLess(offsets.offset_m.median(),500)

    def test_population_sequences(self):
        fixes = pd.read_csv(ROOT/'config/sequence_coordinates.csv')
        source = pd.read_csv(ROOT/'data/processed/skorowidz1921/krakowskie_geocoded.csv',low_memory=False)
        index = pd.read_csv(ROOT/'data/processed/gmin1931/gminy_cz3.csv')
        wiki = pd.read_csv(ROOT/'data/processed/wikidata_places.csv')
        for page, unit, start, names in [
                ('p-045','bialski',23,['Babice','Broszkowice','Brzeszcze','Brzezinka',
                                     'Dwory','Grójec','Harmęże','Jawiszowice']),
                ('p-026','chrzanowski',20,['Rudawa','Rudno'])]:
            town = index[(index.unit==unit)&(index.section=='rural')&index.name.isin(names)]
            self.assertEqual(town.name.tolist(),names)
            counts = source[source.page.eq(page)&source.row.between(start,start+len(names)-1)]
            self.assertEqual(counts['pop'].tolist(),town.pop21.tolist())
            linked = fixes[fixes.page.eq(page)]
            self.assertEqual(linked.name.tolist(),[n for n in names if n!='Dwory'])
            for row in linked.itertuples():
                self.assertEqual(row.name,names[row.row-start])
                item, = wiki[wiki.qid.eq(row.qid)].itertuples()
                self.assertEqual((item.unit,item.nk,item.lat,item.lon),
                                 (unit,key(row.name),row.lat,row.lon))
