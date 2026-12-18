"""Preserve original coordinates and location checks for the shared-marker review."""
from pathlib import Path
import sys
import unittest

import numpy as np
import pandas as pd
import geopandas as gpd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from gmina_growth import key


class SharedRelocations(unittest.TestCase):
    def test_locations(self):
        fixes = pd.read_csv(ROOT/'config/shared_relocations.csv')
        self.assertTrue(fixes.qid.is_unique)
        self.assertTrue(fixes.name.map(key).eq(fixes.modern.map(key)).all())
        self.assertTrue((fixes.n.ge(4) & fixes.old_agree.eq(0) & fixes.old_m.gt(10000)).all())
        self.assertTrue((fixes.new_m.lt(fixes.old_m/2) & fixes.fifth_m.lt(12000)).all())
        self.assertTrue((fixes.claims.eq(1) & fixes.gap_m.gt(350) & fixes.separation_m.gt(350)).all())
        self.assertTrue(fixes.agree.between(4,5).all())
        poland = fixes.country.eq('poland')
        self.assertTrue(fixes.register.notna().eq(poland).all())
        self.assertTrue(fixes.loc[poland,'register_m'].le(500).all())
        self.assertTrue(fixes.loc[~poland,'agree'].eq(5).all())
        self.assertTrue(fixes.loc[~poland,'new_m'].le(8000).all())
        points = gpd.GeoSeries(gpd.points_from_xy(fixes.lon,fixes.lat),crs=4326).to_crs(3035)
        np.testing.assert_allclose(points.x,fixes.nx,atol=.01,rtol=0)
        np.testing.assert_allclose(points.y,fixes.ny,atol=.01,rtol=0)
        np.testing.assert_allclose(np.hypot(fixes.rx-fixes.nx,fixes.ry-fixes.ny),
                                   fixes.register_m,atol=.01,rtol=0)

    def test_mapped_districts(self):
        fixes = pd.read_csv(ROOT/'config/shared_relocations.csv').set_index('qid')
        frame = pd.read_csv(ROOT/'data/processed/localities_1931_downscaled.csv',
                            usecols=['qid','quality','powiat','x','y'])
        moved = frame[frame.quality.eq('shared relocation')].set_index('qid')
        self.assertEqual(set(moved.index),set(fixes.index))
        self.assertTrue(moved.powiat.eq(fixes.loc[moved.index,'district']).all())
        np.testing.assert_allclose(moved[['x','y']],fixes.loc[moved.index,['nx','ny']],atol=.06,rtol=0)
