"""Check the frozen village placements and the independent masking experiments."""
from pathlib import Path
import sys
import unittest
import pandas as pd
import numpy as np
from rapidfuzz.distance import Levenshtein

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from ordered_villages import DATA, ROOT, ROW, OUT, order, select, key


class OrderedVillages(unittest.TestCase):
    def test_evidence(self):
        fixes = pd.read_csv(ROOT/'config/ordered_villages.csv')
        self.assertEqual(len(fixes),34)
        self.assertEqual(fixes['pop'].sum(),4642)
        self.assertTrue(fixes.qid.is_unique)
        self.assertFalse(fixes.duplicated(ROW).any())
        self.assertEqual(len(select(fixes)),len(fixes))
        labels = order(fixes[ROW])
        pd.testing.assert_frame_equal(labels,fixes[ROW+['before','after']])
        places = pd.read_csv(DATA/'wikidata_places.csv').set_index('qid')
        for r in fixes.fillna('').itertuples():
            place = places.loc[r.qid]
            self.assertEqual((r.lat,r.lon,r.district,r.name),(place.lat,place.lon,place.powiat,place.modern))
            self.assertEqual(r.edits,Levenshtein.distance(key(r.source_name),key(r.name)))
            self.assertEqual(r.ordered,bool(r.before and r.before<r.nk<r.after))
        queue = pd.read_csv(ROOT/'outputs/coverage/geocoding_queue.csv')
        self.assertTrue(fixes.merge(queue,on=ROW).empty)

    def test_offsets(self):
        sample = pd.read_csv(OUT/'ordered_village_offsets.csv')
        self.assertEqual(set(sample.removed),{0,1,2})
        self.assertFalse(sample.duplicated(ROW+['removed']).any())
        np.testing.assert_allclose(np.hypot(sample.x-sample.x_actual,sample.y-sample.y_actual),
                                   sample.offset_m,rtol=0,atol=.002)
        for r in sample.itertuples():
            self.assertEqual(key(r.name_original)[r.removed:],r.name)
