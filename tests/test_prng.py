"""A duplicated polygon match must never shift subsequent register positions."""
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

import geopandas as gpd
from shapely.geometry import box

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
import prng_places


class Register(unittest.TestCase):
    def test_overlap_before_unambiguous_point(self):
        rows = [dict(name=name, lat=52., lon=lon, type='village')
                for name, lon in [('Overlap', 20.), ('Unique', 21.), ('Outside', 22.)]]
        raw = ('window.PLACES = ' + json.dumps(rows) + ';').encode()
        polygons = gpd.GeoDataFrame({'district':['West','East']},
            geometry=[box(19,51,20.2,53),box(19.8,51,21.5,53)],crs=4326).to_crs(3035)
        with tempfile.TemporaryDirectory() as folder:
            Path(folder,'sample.js').write_bytes(raw)
            with patch.object(prng_places,'FILES',{'sample':hashlib.sha256(raw).hexdigest()}):
                result = prng_places.register(Path(folder),polygons)
        self.assertEqual(result.record.tolist(), ['sample:1','sample:2'])
        self.assertEqual(result.district.iloc[0],'East')
        self.assertTrue(result.district.isna().iloc[1])
        for r in result.itertuples():
            self.assertEqual((r.x,r.y),(r.geometry.x,r.geometry.y))
            actual = gpd.GeoSeries([r.geometry],crs=3035).to_crs(4326).iloc[0]
            self.assertAlmostEqual(actual.x,r.lon,places=6)
            self.assertAlmostEqual(actual.y,r.lat,places=6)

    def test_index_support(self):
        import pandas as pd
        from gmina_growth import load_index, key
        source = pd.read_csv(prng_places.ROOT/'config/prng_coordinates.csv')
        subset = source[source.section.notna()]
        keys = ['part','index_page','unit','section','index_name','pop','bld21']
        index = load_index().rename(columns={'page':'index_page','name':'index_name','pop21':'pop'})
        matches = subset.merge(index[keys],on=keys,validate='1:1')
        self.assertEqual(len(matches),len(subset))
        self.assertTrue(matches.quality.eq('PRNG estate proxy').equals(matches.section.eq('manor')))
        exact = matches.source_name.map(key).eq(matches.index_name.map(key))
        self.assertTrue((exact | (matches.bld.eq(matches.bld21) & matches.similarity.ge(60))).all())
        boundary = matches.record.eq('places-poland-parts:31504')
        self.assertEqual(matches.loc[boundary,'name'].tolist(),['Dobrzyń nad Drwęcą'])
        normal = matches[~boundary]
        self.assertTrue(normal.modern.map(key).eq(normal.index_name.map(key)).all())
        self.assertTrue((normal.agree.ge(3) & normal.fifth_m.le(14000) & normal.gap_m.gt(300)).all())

    def test_register_ocr(self):
        import pandas as pd
        import numpy as np
        from gmina_growth import key
        from rapidfuzz.distance import Levenshtein
        for file in ('config/register_ocr.csv','outputs/validation/register_ocr_offsets.csv'):
            records = pd.read_csv(prng_places.ROOT/file)
            self.assertTrue(records.record.is_unique)
            self.assertFalse(records.duplicated(['vol','page','row']).any())
            self.assertTrue(records.kind.isin(['wies','kolonja']).all())
            self.assertTrue(records.edits.isin([0,1]).all())
            self.assertTrue((records.agree>=3+records.edits).all())
            colonies = records[records.kind.eq('kolonja')]
            self.assertTrue((colonies.agree.ge(4)&colonies.edits.eq(0)).all())
            self.assertTrue((records.n.ge(4)&records.radius_m.lt(11000)&
                             records.gap_m.gt(350)&records.third_m.lt(7000)).all())
            if 'offset_m' in records:
                np.testing.assert_allclose(records.offset_m,np.hypot(records.x-records.x_actual,
                                            records.y-records.y_actual),atol=.001)
            for r in records.fillna('').itertuples():
                labels = [key(v) for v in [getattr(r,'source_name',r.name),r.label_ocr] if len(key(v))>=5]
                self.assertEqual(key(r.modern),r.nk)
                self.assertEqual(min(Levenshtein.distance(v,r.nk) for v in labels),r.edits)
