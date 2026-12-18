"""Reconcile every district's cell contributions with the unrounded area export."""
from pathlib import Path
import sys
import unittest

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from model_v0 import GROUPS
from scenario_ranges import ALL


class ScenarioDrivers(unittest.TestCase):
    def test_all_scenario_differences(self):
        out = ROOT/'outputs/validation'
        cells = pd.read_csv(out/'scenario_drivers.csv')
        areas = pd.read_csv(out/'area_identity.csv')
        self.assertEqual(set(cells.powiat),set(areas.powiat))
        self.assertFalse(cells.duplicated(['powiat','rel','lang','group']).any())
        self.assertTrue(cells[ALL].ge(0).all().all() and cells[ALL].le(1).all().all())
        self.assertTrue((cells[ALL].max(axis=1)>cells[ALL].min(axis=1)).all())
        np.testing.assert_allclose(cells.total,cells.urban+cells.rural,atol=.001,rtol=0)
        weights = cells[ALL].sub(cells.best,axis=0)
        for area in ('urban','rural','total'):
            source = areas if area=='total' else areas[areas.area.eq(area)]
            counts = source.groupby(['powiat','scenario'])[GROUPS].sum()
            expected = counts.xs('best',level='scenario')
            delta = weights.mul(cells[area],axis=0).groupby([cells.powiat,cells.group]).sum()
            for sc in ALL:
                actual = delta[sc].unstack().reindex(index=expected.index,columns=GROUPS).fillna(0)
                change = counts.xs(sc,level='scenario')-expected
                np.testing.assert_allclose(actual,change,atol=.001,rtol=0,err_msg=f'{sc} {area}')


if __name__ == '__main__':
    unittest.main()
