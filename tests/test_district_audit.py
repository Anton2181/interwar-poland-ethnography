from pathlib import Path
import sys
import unittest
from types import SimpleNamespace

from shapely.geometry import box

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from audit_district_matches import classify


class DistrictAudit(unittest.TestCase):
    def flag(self, **overrides):
        data = dict(vk='pomorskie', unit='rrodnicki', voiv='POMORSKIE',
                    mapped_unit='brodnicki', x=500, y=500,
                    district='BRODNICKI', section='rural')
        data.update(overrides)
        return classify(SimpleNamespace(**data), {('pomorskie', 'brodnicki'): box(0, 0, 1000, 1000)})

    def test_variant_is_region_specific(self):
        self.assertEqual(self.flag(), ('label_variant', 0))
        self.assertEqual(self.flag(vk='poznanskie'), ('unresolved_unit', None))

    def test_measure_outside_polygon(self):
        self.assertEqual(self.flag(mapped_unit='other', x=4000), ('near_boundary', 3))
        self.assertEqual(self.flag(mapped_unit='other', x=6000), ('check_location', 5))

    def test_city_distinction(self):
        reason, _ = self.flag(mapped_unit='other', district='TEST (MIASTO)', section='towns')
        self.assertEqual(reason, 'city_boundary')
