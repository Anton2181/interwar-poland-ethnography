import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import unittest
import pandas as pd
from municipal_points import locate, OUT


class MunicipalPoints(unittest.TestCase):
    def test_index(self):
        rows = locate()
        pd.testing.assert_frame_equal(rows.fillna(''), pd.read_csv(OUT).fillna(''), check_dtype=False)
        self.assertEqual(len(rows), 15264)
        self.assertTrue(rows.index_row.is_unique)
        self.assertEqual(rows.pop31.sum(), 31942151)
        mapped = rows.reference.notna()
        self.assertTrue(mapped.equals(rows.status.isin(['unique name','reviewed','PRNG','GeoNames'])))
        self.assertTrue(rows.loc[mapped,['x','y','section','page','powiat']].notna().all().all())
        self.assertTrue(rows.loc[~mapped,['x','y']].isna().all().all())
        points = rows[mapped]
        towns = rows.section.eq('towns')
        self.assertTrue(mapped[towns].equals(rows.pop31[towns].gt(0)))
        self.assertTrue(rows.loc[mapped & rows.qid.isna(),'status'].isin(['PRNG','GeoNames']).all())
        self.assertEqual(len(points[points.section.eq('city')]), 19)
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
