"""Conservation and source-label checks for shared atlas positions."""
from pathlib import Path
import sys
import unittest
import pandas as pd

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from shared_origins import ALL, COLS, FIELDS, ROOT, OUT, origins


class SharedOrigins(unittest.TestCase):
    def test_sections_and_unknown_names(self):
        frame = pd.DataFrame(0.,index=range(8),columns=COLS)
        for scenario in ALL:
            frame[scenario+'_pl'] = [1,2,1,1,1,1,1,1]
            frame[scenario+'_bel'] = [2,1,1,1,1,1,1,1]
        frame = frame.assign(x=[1,1,2,2,3,3,4,4],y=0,pop21=1,vol='v',
                             powiat_1921=['A','A','A','A','A','B','A','A'],
                             gmina=['One','Two','II. Gminy','III. Obszary dworskie',
                                    'One','One',None,'Two'])
        result = origins(frame)
        self.assertEqual(result.first_record.tolist(),[1,1,5,5])
        self.assertEqual(result.level.tolist(),['municipality']*2+['district']*2)
        self.assertEqual(result.best_differs.tolist(),[True,True,False,False])
        self.assertEqual(result.best.tolist(),['bel','pl','pl|bel','pl|bel'])

    def test_export(self):
        source = pd.read_csv(ROOT/'data/processed/localities_1931_downscaled.csv',usecols=FIELDS)
        report = pd.read_csv(OUT/'shared_origins.csv',dtype={'records':str})
        pd.testing.assert_frame_equal(report,origins(source))
        records = report.records.str.split('|').explode().astype(int)-1
        self.assertFalse(records.duplicated().any())
        self.assertEqual(source.loc[records,'pop21'].sum(),report.pop21.sum())
        self.assertFalse((report.best_differs & ~report.any_differs).any())
        self.assertTrue(report.groupby('first_record').size().ge(2).all())
