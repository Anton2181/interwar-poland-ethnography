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
        w = points[points.unit.eq('wilejski')]
        self.assertEqual((len(w),w.pop31.sum()), (13,130927))
        self.assertEqual(w.loc[w.name.eq('Wojstom'),'marks'].item(), 'a')
