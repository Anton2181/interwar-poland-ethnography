import sys
import unittest
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
from dwelling_collisions import classify, OUT, SOURCE, TARGET


class DwellingCollisions(unittest.TestCase):
    def test_no_competing_supported_link(self):
        frame = pd.read_csv(OUT/'dwelling_sequence.csv')
        candidate = frame[frame.collision].iloc[0].to_dict()
        candidate.update(before_match=True, after_match=False)
        other = dict(candidate, name_index='Second')
        for rival in [other, dict(candidate, row=999)]:
            self.assertFalse(classify(pd.DataFrame([candidate,rival])).isolated.any())
        other.update(before_match=False)
        self.assertEqual(classify(pd.DataFrame([candidate,other])).isolated.tolist(), [True,False])

    def test_all_options_retained(self):
        original = classify(pd.read_csv(OUT/'dwelling_sequence.csv'))
        audit = pd.read_csv(OUT/'dwelling_collisions.csv')
        keys = SOURCE + TARGET
        actual = audit.drop_duplicates(keys)
        self.assertCountEqual(original[keys].itertuples(index=False,name=None),
                              actual[keys].itertuples(index=False,name=None))
        self.assertTrue((audit.anchors <= audit.total_anchors).all())
        self.assertTrue(audit.district_majority.eq(
            (audit.anchors >= 5) & (2*audit.anchors > audit.total_anchors)).all())
        brodnica = audit[audit.unit.eq('rrodnicki')]
        self.assertTrue(brodnica.district_key.eq('brodnicki').all())
        links = actual[actual.isolated]
        self.assertTrue(links.sides.gt(0).all())
        self.assertFalse(links.duplicated(SOURCE).any())
        self.assertFalse(links.duplicated(TARGET).any())
