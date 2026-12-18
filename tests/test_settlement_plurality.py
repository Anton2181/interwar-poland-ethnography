"""Check map aggregation before comparing plurality across scenarios."""
import sys
import unittest
from pathlib import Path
import pandas as pd

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from settlement_plurality import ALL, COLS, ROOT, OUT, compare_points


class SettlementPlurality(unittest.TestCase):
    def test_shared_location(self):
        rows = pd.DataFrame(0.,index=range(3),columns=COLS)
        rows['x'] = [1,2,1]
        rows['y'] = 1
        for sc in ALL:
            rows[sc+'_pl'] = [8,2,1]
            rows[sc+'_bel'] = [2,2,6]
        rows.loc[0,['minority_max_pl','minority_max_bel']] = [6,4]
        rows.loc[1,'literal_pl'] = 3
        report = compare_points(rows)
        self.assertEqual(report.first_record.tolist(),[1,2])
        self.assertEqual(report.status.tolist(),['varies','baseline_only'])
        self.assertEqual(report.varying_records.tolist(),[0,0])
        self.assertEqual(report.best.tolist(),['pl','pl|bel'])
        self.assertEqual(report.different_leader_records.tolist(),[2,0])

    def test_export(self):
        source = pd.read_csv(ROOT/'data/processed/localities_1931_downscaled.csv',usecols=['x','y',*COLS])
        result = pd.read_csv(OUT/'settlement_plurality.csv')
        pd.testing.assert_frame_equal(compare_points(source),result)
        self.assertEqual(result.records.sum(),len(source))
        self.assertFalse(result.duplicated(['x','y']).any())
        self.assertTrue(result.loc[result.records.eq(1),'different_leader_records'].eq(0).all())
