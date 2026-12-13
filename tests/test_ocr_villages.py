"""Verify text and geographic evidence for provisional 1921 village placements."""
from pathlib import Path
import sys
import unittest

import numpy as np
import pandas as pd
from rapidfuzz.distance import Levenshtein

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from gmina_growth import key


class OCRVillages(unittest.TestCase):
    def test_evidence(self):
        fixes = pd.read_csv(ROOT/'config/ocr_villages.csv').fillna('')
        ref = pd.read_csv(ROOT/'data/processed/wikidata_places.csv').set_index('qid')
        self.assertTrue(fixes.qid.is_unique)
        self.assertFalse(fixes.duplicated(['vol','page','row']).any())
        self.assertTrue(fixes.previous.isin(['none','far']).all())
        self.assertTrue((fixes.n>=4).all())
        self.assertTrue((fixes.agree>=3+fixes.edits).all())
        self.assertTrue((fixes.third_m<7000).all())
        self.assertTrue((fixes.gap_m>350).all())
        self.assertTrue((fixes.radius_m<11000).all())
        for r in fixes.itertuples():
            place = ref.loc[r.qid]
            self.assertEqual((r.lat,r.lon,r.district,r.name),
                             (place.lat,place.lon,place.powiat,place.modern))
            labels = [key(s) for s in [r.source_name,r.label_ocr] if len(key(s))>=5]
            self.assertEqual(r.edits,min(Levenshtein.distance(s,place.nk) for s in labels))
            self.assertIn(r.edits,[0,1])
            if r.edits:
                self.assertGreaterEqual(len(place.nk),6)

    def test_offsets(self):
        d = pd.read_csv(ROOT/'outputs/validation/ocr_village_offsets.csv')
        self.assertEqual(set(d.experiment),{'unchanged','first letter removed'})
        self.assertFalse(d.duplicated(['vol','page','row','experiment']).any())
        dropped = d[d.experiment.eq('first letter removed')]
        self.assertTrue(dropped.label_ocr.isna().all())
        self.assertEqual(dropped.name.tolist(),dropped.name_actual.map(key).str.slice(1).tolist())
        np.testing.assert_allclose(d.offset_m,np.hypot(d.x-d.x_actual,d.y-d.y_actual),atol=.001)
