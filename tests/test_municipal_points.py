import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import unittest
import pandas as pd
from municipal_points import locate, OUT


class MunicipalPoints(unittest.TestCase):
    def test_qualified_villages(self):
        from gmina_growth import key
        rows = pd.read_csv(OUT)
        points = rows[rows.location_note.str.startswith('Unique village name', na=False)]
        self.assertEqual((len(points), points.pop31.sum()), (63, 146465))
        self.assertTrue(points.qid.is_unique)
        self.assertFalse(points.qid.isin(rows.drop(points.index).qid).any())
        self.assertTrue(points.section.eq('rural').all())
        self.assertTrue(points.name.map(key).eq(
            points.modern.str.split(' (', regex=False).str[0].map(key)).all())
        self.assertEqual(points.loc[points.index_row.eq(13722), 'powiat'].item(), 'ROHATYŃSKI')

    def test_district_variants(self):
        from municipal_points import INDEX_ALIASES, key, voiv_key
        from gmina_growth import unit_of
        rows = pd.read_csv(OUT)
        points = rows[rows.location_note.str.startswith('Unique name after matching', na=False)]
        self.assertEqual((len(points), points.pop31.sum()), (88, 328435))
        self.assertTrue(points.qid.is_unique)
        self.assertFalse(points.qid.isin(rows.drop(points.index).qid).any())
        for r in points.itertuples():
            self.assertEqual(r.section, 'rural')
            self.assertEqual(key(r.name), key(r.modern))
            self.assertEqual(INDEX_ALIASES[voiv_key(r.voiv), r.unit], unit_of(r.powiat))

    def test_index(self):
        rows = locate()
        pd.testing.assert_frame_equal(rows.fillna(''), pd.read_csv(OUT).fillna(''), check_dtype=False)
        self.assertEqual(len(rows), 15264)
        self.assertTrue(rows.index_row.is_unique)
        self.assertEqual(rows.pop31.sum(), 31942151)
        mapped = rows.reference.notna()
        self.assertTrue(mapped.equals(rows.status.isin(['unique name','reviewed','PRNG','GeoNames','1921 gazetteer'])))
        self.assertTrue(rows.loc[mapped,['x','y','section','page','powiat']].notna().all().all())
        self.assertTrue(rows.loc[~mapped,['x','y']].isna().all().all())
        points = rows[mapped]
        towns = rows.section.eq('towns')
        self.assertTrue(mapped[towns].equals(rows.pop31[towns].gt(0)))
        self.assertTrue(rows.loc[mapped & rows.qid.isna(),'status'].isin(['PRNG','GeoNames','1921 gazetteer']).all())
        self.assertEqual(len(points[points.section.eq('city')]), 19)
        linked = points[points.status.eq('1921 gazetteer')]
        self.assertTrue(linked.reference.is_unique)
        self.assertEqual((len(linked),linked.pop31.sum()), (958,613136))
        ids = linked.reference.str.removeprefix('settlement:').astype(int)-1
        source = pd.read_csv(OUT.parents[2]/'data/processed/localities_1931_downscaled.csv',
                             usecols=['pop21','x','y','powiat','kind']).iloc[ids]
        for col in ['pop21','x','y','powiat']:
            self.assertEqual(source[col].tolist(),linked[col].tolist())
        self.assertEqual(source.kind.map({'estate':'manor','gmina':'rural'}).tolist(),linked.section.tolist())
        register = points[points.section.eq('rural') & points.status.eq('PRNG')]
        self.assertEqual((len(register),register.pop31.sum()), (660,774765))
        self.assertTrue(register.reference.is_unique)
        checks = pd.read_csv(OUT.parent.parent/'validation/municipal_prng.csv')
        self.assertTrue(checks.index_row.is_unique)
        corrected = checks[checks.index_row.isin(register.index_row)]
        self.assertEqual(len(corrected),10)
        self.assertTrue(corrected.distance_m.gt(5000).all())
        self.assertEqual(corrected.set_index('index_row').record.to_dict(),
                         register.set_index('index_row').loc[corrected.index_row,'reference'].to_dict())
        checks = checks[~checks.index_row.isin(register.index_row)]
        self.assertEqual(checks.set_index('index_row').qid.to_dict(),
                         points.set_index('index_row').loc[checks.index_row,'qid'].to_dict())
        seats = points[points.section.eq('rural') & points.status.eq('GeoNames')]
        self.assertEqual((len(seats),seats.pop31.sum()), (170,578680))
        self.assertTrue(seats.reference.str.fullmatch(r'geonames:[0-9]+').all())
        self.assertIn('uncertain', seats.loc[seats.reference.eq('geonames:623259'),'location_note'].item())
        self.assertTrue(rows.loc[rows.name.eq('Hajduki Wielkie'),'reference'].isna().all())
        w = points[points.unit.eq('wilejski')]
        self.assertEqual((len(w),w.pop31.sum()), (13,130927))
        self.assertEqual(w.loc[w.name.eq('Wojstom'),'marks'].item(), 'a')
