"""Round-trip checks for the delivered GIS package."""
import sys
import unittest
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from build_geopackage import ALL, CRS, DATA, FILE, GROUPS, WARSAW


class Package(unittest.TestCase):
    def test_source_audits(self):
        for layer in ['estate_neighbours','subtraction_review','settlement_municipal']:
            actual = gpd.read_file(FILE, layer=layer, ignore_geometry=True)
            expected = pd.read_csv(FILE.parent/'coverage'/f'{layer}.csv')
            pd.testing.assert_frame_equal(actual.convert_dtypes(), expected.convert_dtypes())

    def test_growth_collisions(self):
        claims = gpd.read_file(FILE,layer='growth_collisions',ignore_geometry=True)
        source = pd.read_csv(FILE.parents[1]/'config/growth_collisions.csv')
        pd.testing.assert_frame_equal(claims.convert_dtypes(),source.convert_dtypes())

    def test_ordered_villages(self):
        fixes = gpd.read_file(FILE,layer='ordered_villages',ignore_geometry=True)
        points = gpd.read_file(FILE,layer='settlements',columns=['quality','qid','name'],ignore_geometry=True)
        selected = points[points.quality.eq('ordered village')]
        self.assertEqual(len(fixes),34)
        self.assertEqual(fixes.set_index('qid').modern.to_dict(),selected.set_index('qid').name.to_dict())

    def test_shared_relocations(self):
        fixes = gpd.read_file(FILE,layer='shared_relocations',ignore_geometry=True)
        points = gpd.read_file(FILE,layer='settlements',columns=['quality','qid','powiat'],ignore_geometry=True)
        selected = points[points.quality.eq('shared relocation')].set_index('qid')
        self.assertEqual(len(fixes),164)
        self.assertEqual(fixes.set_index('qid').district.to_dict(),selected.powiat.to_dict())

    def test_settlement_records(self):
        points = gpd.read_file(FILE, layer='settlements').sort_values('record')
        rows = pd.read_csv(DATA / 'localities_1931_downscaled.csv', low_memory=False)
        self.assertEqual(points.crs.to_epsg(), CRS)
        np.testing.assert_array_equal(points.record, rows.index + 1)
        ledger = pd.read_csv(DATA.parents[1]/'outputs/coverage/settlement_sources.csv')
        source = points[points.point_type.eq('settlement')]
        for c in ('page','row','method'):
            np.testing.assert_array_equal(source['source_'+c], ledger[c])
        np.testing.assert_array_equal(source.record, ledger.record)
        margins = pd.read_csv(DATA.parents[1]/'outputs/coverage/settlement_margins.csv')
        for field in ('religion','nationality'):
            np.testing.assert_array_equal(source[field+'_fit'], margins[field])
        np.testing.assert_array_equal(source.unstated_redistributed, margins.unstated_redistributed)
        np.testing.assert_array_equal(points.geometry.x, rows.x)
        np.testing.assert_array_equal(points.geometry.y, rows.y)
        for sc in ALL + ['low', 'high']:
            cols = [f'{sc}_{g}' for g in GROUPS]
            np.testing.assert_array_equal(points[cols], rows[cols])

    def test_register_links(self):
        points = gpd.read_file(FILE,layer='settlements',columns=['prng_record','quality'],ignore_geometry=True)
        self.assertTrue(points.prng_record.notna().equals(points.quality.str.startswith('PRNG',na=False)))
        self.assertTrue(points.prng_record.dropna().is_unique)
        matches = gpd.read_file(FILE,layer='register_ocr',ignore_geometry=True)
        self.assertCountEqual(matches.record,points.loc[points.quality.eq('PRNG OCR'),'prng_record'])

    def test_district_estimates(self):
        areas = gpd.read_file(FILE, layer='districts').set_index('powiat')
        source = pd.read_csv(DATA / 'model_v2_identity.csv')
        self.assertTrue(areas.index.is_unique)
        parts = areas[['settlement_pop','seat_pop','centre_pop','city_remainder']]
        np.testing.assert_allclose(parts.sum(axis=1),areas.mapped,atol=.01)
        self.assertTrue(areas.proxy_pop.between(0,areas.settlement_pop).all())
        np.testing.assert_allclose(areas.nonproxy_pct,
                                   100*(areas.settlement_pop-areas.proxy_pop)/areas.best_pop,atol=.0051)
        self.assertTrue((areas.nonproxy_pct <= areas.settlement_pct).all())
        self.assertTrue((areas.settlement_pct <= areas.mapped_pct).all())
        methods = pd.read_csv(DATA.parents[1] / "outputs/validation/district_margins.csv").set_index("powiat")
        self.assertEqual(areas.area_method.to_dict(), methods.area_method.to_dict())
        self.assertEqual(areas.table12_total.to_dict(), methods.table12_total.to_dict())
        self.assertEqual(set(areas.index), set(source.powiat))
        self.assertEqual(areas.loc[WARSAW, 'best_pop'], 1171898)
        self.assertTrue(areas.is_valid.all())
        for sc in ALL + ['low', 'high']:
            wide = source.pivot(index='powiat', columns='group', values=sc)
            np.testing.assert_array_equal(areas.loc[wide.index, [f'{sc}_{g}' for g in wide]],
                                          wide)

    def test_silesian_votes(self):
        keys = ['unit', 'section', 'name']
        places = gpd.read_file(FILE, layer='silesia').set_index(keys).sort_index()
        for filename, fields in [
            ('plebiscite1921/gminas.csv', ['pl10', 'de10', 'v_pl', 'v_de', 'pop31']),
            ('sejm_slaski1930/gminas_1931.csv', ['valid', 'de', 'pop31']),
        ]:
            expected = pd.read_csv(DATA / filename).set_index(keys).sort_index()
            pd.testing.assert_frame_equal(places[fields], expected[fields], check_dtype=False)

    def test_municipal_join(self):
        rows = gpd.read_file(FILE, layer='municipal_index', ignore_geometry=True)
        points = gpd.read_file(FILE, layer='municipal_points')
        self.assertEqual(points.crs.to_epsg(), CRS)
        self.assertTrue(points.index_row.is_unique)
        expected = rows.dropna(subset=['reference']).set_index('index_row')
        self.assertEqual(points.set_index('index_row').reference.to_dict(), expected.reference.to_dict())
        np.testing.assert_array_equal(points.geometry.x, points.x)
        np.testing.assert_array_equal(points.geometry.y, points.y)
        np.testing.assert_array_equal(points.source_y, expected.loc[points.index_row,'y'])

    def test_wilno_layers(self):
        refs = gpd.read_file(FILE, layer='wilno_reference')
        seats = gpd.read_file(FILE, layer='wilno_municipalities')
        review = gpd.read_file(FILE, layer='wilno_1921_review')
        self.assertTrue(refs.qid.is_unique)
        self.assertNotIn('pop31', refs)
        self.assertNotIn('pop31', review)
        self.assertFalse(review.duplicated(['vol', 'page', 'row']).any())
        self.assertEqual(seats.groupby('unit').pop31.sum().to_dict(),
                         {'oszmianski':104633, 'swiecianski':136305, 'wilenskotrocki':214070})
        for layer in (refs, seats, review):
            self.assertEqual(layer.crs.to_epsg(), CRS)
            self.assertNotIn('best_pl', layer)
        modern = refs.set_index('qid')
        for layer, count in [(seats,41),(review,46)]:
            candidates = layer.dropna(subset=['candidate_id'])
            self.assertEqual(len(candidates),count)
            for record in candidates.itertuples():
                place = modern.loc[record.candidate_id]
                self.assertEqual(record.powiat,place.powiat)
                self.assertAlmostEqual(record.geometry.distance(place.geometry),
                                       record.offset_m,delta=.051)
            self.assertTrue(layer[layer.link_status.eq('ambiguous')].candidate_id.isna().all())

    def test_area_identity(self):
        import sqlite3
        with sqlite3.connect(FILE) as con:
            rows = pd.read_sql_query('SELECT * FROM area_identity', con)
            populations = pd.read_sql_query('SELECT * FROM area_estimates', con)
        self.assertEqual(len(rows),495*len(ALL))
        self.assertFalse(rows.duplicated(['powiat','area','scenario']).any())
        self.assertEqual(set(rows.scenario),set(ALL))
        self.assertTrue(rows[GROUPS].ge(0).all().all())
        joined = rows.merge(populations,on=['powiat','area','area_method','voiv'],validate='m:1')
        self.assertEqual(len(joined),468*len(ALL))
        national = pd.read_csv(FILE.parent/'validation/area_national.csv').set_index(['scenario','area'])
        summed = rows.groupby(['scenario','area'])[GROUPS].sum()
        self.assertEqual(len(national),12)
        np.testing.assert_allclose(summed,national.loc[summed.index,GROUPS],atol=.0001,rtol=0)
        np.testing.assert_allclose(national.groupby(level='scenario').population.sum(),
                                   31915779,atol=.01,rtol=0)
        singles = rows[rows.area_method.eq('pooled')]
        self.assertEqual(singles.area.value_counts().to_dict(),{'urban':120,'rural':42})
        self.assertFalse(singles.duplicated(['powiat','scenario']).any())
        base_pop = pd.read_csv(DATA/'powiat_base_1931.csv').set_index('powiat').pop31
        np.testing.assert_allclose(singles[GROUPS].sum(axis=1),singles.powiat.map(base_pop),atol=.001,rtol=0)
        np.testing.assert_allclose(joined[GROUPS].sum(axis=1),joined.population,atol=.001,rtol=0)
        base = pd.read_csv(DATA/'model_v2_identity.csv')
        for scenario in ALL:
            totals = rows[rows.scenario.eq(scenario)].groupby('powiat')[GROUPS].sum()
            original = base.pivot(index='powiat',columns='group',values=scenario)
            np.testing.assert_allclose(totals,original.loc[totals.index,GROUPS],atol=.50001,rtol=0)

    def test_area_estimates(self):
        import sqlite3
        with sqlite3.connect(FILE) as con:
            areas = pd.read_sql_query('select * from area_estimates',con)
        self.assertEqual(len(areas),468)
        self.assertFalse(areas.duplicated(['powiat','area']).any())
        self.assertEqual(set(areas.area),{'urban','rural'})
        self.assertEqual(areas.area_method.eq('partial').sum(),10)
        for prefix in ['rel_', 'lang_']:
            values = areas.filter(regex='^'+prefix)
            np.testing.assert_allclose(values.sum(axis=1),areas.population,atol=.001,rtol=0)
        base = pd.read_csv(DATA/'powiat_base_1931.csv').set_index('powiat')
        totals = areas.groupby('powiat').population.sum()
        np.testing.assert_allclose(totals,base.loc[totals.index,'pop31'],atol=.001,rtol=0)

    def test_seat_allocations(self):
        import sqlite3
        from check_seat_allocations import nowotarski
        from model_v0 import GROUPS
        with sqlite3.connect(FILE) as con:
            seats = pd.read_sql_query('select * from seat_allocations',con)
            points = pd.read_sql_query("select * from settlements where quality='gmina seat'",con)
        self.assertEqual(len(seats),364)
        self.assertLess(seats.delta.abs().max(),.51)
        city = points[points.gmina.isin(['Siemianowice Śląskie','Mysłowice','Rybnik'])].set_index('gmina')
        self.assertTrue(city.kind.eq('miasto').all())
        targets = pd.Series({'Mysłowice':22696,'Siemianowice Śląskie':37790,'Rybnik':22962})
        for scenario in ALL:
            sums = city[[scenario+'_'+g for g in GROUPS]].sum(axis=1)
            np.testing.assert_allclose(sums.loc[targets.index],targets,atol=.51,rtol=0)
        choices = nowotarski()
        self.assertEqual(len(choices),8)
        self.assertEqual(choices.difference.abs().min(),1493)
