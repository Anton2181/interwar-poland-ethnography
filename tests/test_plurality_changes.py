"""Plurality changes treat the census baseline separately and preserve ties."""
import unittest
from pathlib import Path
import sys
import pandas as pd

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from plurality_changes import ALL, GROUPS, OUT, audit, compare


class PluralityChanges(unittest.TestCase):
    def test_baseline_and_ties(self):
        counts = pd.DataFrame(0.,index=ALL,columns=GROUPS)
        counts['pl'] = 40.0
        counts['ukr'] = 35.0
        counts['jew'] = 25
        self.assertEqual(compare(counts)['status'],'same')
        counts.loc['literal',['pl','ukr']] = [35,40]
        self.assertEqual(compare(counts)['status'],'baseline_only')
        counts.loc['minority_max',['pl','ukr']] = [37.5,37.5]
        result = compare(counts)
        self.assertEqual(result['status'],'varies')
        self.assertEqual(result['minority_max'],'pl|ukr')
        self.assertEqual(result['minority_max_margin_pp'],0)
        self.assertEqual(result['best_margin_pp'],5)

    def test_published_leads(self):
        data = pd.read_csv(OUT/'plurality_changes.csv')
        pd.testing.assert_frame_equal(data,audit().round(6))
        self.assertFalse(data.duplicated(['powiat','area']).any())
        self.assertEqual(data.area.value_counts().to_dict(),dict(base=261,urban=254,rural=241))
        self.assertTrue(data.filter(like='_margin_pp').apply(lambda col: col.between(0,100)).all().all())
