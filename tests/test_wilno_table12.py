"""Reconcile district counts independently from the Table 12 OCR experiment."""
import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from wilno_table12 import DATA, OUT, FIELDS, reconstruct, sensitivity


class WilnoDetail(unittest.TestCase):
    def test_counts(self):
        rows,changes = reconstruct()
        pd.testing.assert_frame_equal(rows,pd.read_csv(OUT/'table12_reconstruction.csv'))
        pd.testing.assert_frame_equal(changes,pd.read_csv(OUT/'table12_changes.csv'))
        self.assertEqual(len(changes),13)
        self.assertEqual(len(rows),20)
        self.assertEqual(rows.lit_delta.dropna().ne(0).sum(),1)
        self.assertEqual(rows.loc[rows.lit_delta.eq(-1),'powiat'].tolist(),['WILEŃSKO-TROCKI'])
        self.assertEqual(rows.loc[rows.ocr_row.eq(21),'he'].item(),806)
        self.assertTrue(rows[FIELDS[1:]].sum(axis=1).eq(rows.total).all())

    def test_district_anchors(self):
        rows,_ = reconstruct()
        totals = rows.query("area == 'total'").set_index('powiat')
        base = pd.read_csv(DATA/'powiat_base_1931.csv').set_index('powiat').loc[totals.index]
        totals['oth'] = totals[['cz','lit','other','notgiven']].sum(axis=1)
        keys = ['pl','ukr','rus','bel','ru','de','yi','he','oth']
        expected = base[['lang31_'+k for k in keys]].to_numpy()
        # The harmonised base shifts population between these two districts.
        names = ['OSZMIAŃSKI','WILEŃSKO-TROCKI']
        unchanged = ~totals.index.isin(names)
        np.testing.assert_array_equal(totals.loc[unchanged,keys],expected[unchanged])
        np.testing.assert_allclose(totals.loc[names,keys].sum(),expected[~unchanged].sum(axis=0))
        ratio = base.loc[names[0],'pop31']/totals.loc[names[0],'total']
        np.testing.assert_allclose(totals.loc[names[0],keys].astype(float)*ratio,expected[totals.index.get_loc(names[0])])

    def test_estimates(self):
        result = sensitivity(reconstruct()[0]).round(6)
        pd.testing.assert_frame_equal(result,pd.read_csv(OUT/'table12_sensitivity.csv'))
        self.assertTrue(result.trial.ge(0).all())
        np.testing.assert_allclose(result.groupby('powiat').change.sum(),0,atol=.001)
        original = pd.read_csv(DATA/'model_v2_identity.csv')
        paired = result.merge(original,on=['powiat','group'],validate='1:1')
        self.assertEqual(len(paired),80)
        np.testing.assert_array_equal(paired.best_x.round(),paired.best_y)
