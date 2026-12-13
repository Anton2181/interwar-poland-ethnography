import sqlite3
import sys
import unittest
from pathlib import Path

import pandas as pd

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from regional_table11 import FIELDS, OUT, balanced, compare


class ReligionTables(unittest.TestCase):
    def test_counts(self):
        rows = compare(balanced())
        self.assertEqual(rows.powiat.nunique(),101)
        self.assertEqual(rows.volume.nunique(),9)
        self.assertEqual(len(rows),245)
        self.assertFalse(rows.duplicated(['powiat','area']).any())
        self.assertTrue(rows[FIELDS[1:]].sum(axis=1).eq(rows.total).all())
        self.assertTrue(rows[FIELDS].ge(0).all().all())
        saved = pd.read_csv(OUT/'regional_table11_counts.csv',dtype={'short_page':str})
        pd.testing.assert_frame_equal(rows,saved)
        with sqlite3.connect(OUT.parent/'interwar_poland.gpkg') as db:
            geo = pd.read_sql('SELECT * FROM regional_table11',db)
        pd.testing.assert_frame_equal(saved[FIELDS],geo[FIELDS])

    def test_comparison(self):
        rows = pd.read_csv(OUT/'regional_table11_counts.csv')
        common = rows[['rc_delta','orth_delta','ev_delta','jew_delta','gc_delta']].stack()
        self.assertEqual(len(common),333)
        self.assertTrue(common.eq(0).all())
        cases = rows[rows.ochr_delta.notna()]
        self.assertEqual(len(cases),12)
        self.assertEqual(cases.xc_grouped_delta.eq(0).sum(),11)
        self.assertTrue((cases.xc_grouped_delta.eq(0)|cases.ochr_delta.eq(0)).all())
