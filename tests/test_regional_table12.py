"""Audit the reconstructed Table 12 rows, category definitions and model trial."""
from pathlib import Path
import sys
import unittest

import numpy as np
import pandas as pd

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from regional_table12 import DATA, FIXES, OUT, reconstruct, sensitivity
from build_atlas import source_tables


class RegionalTables(unittest.TestCase):
    def test_population_and_sources(self):
        rows,changes = reconstruct()
        pd.testing.assert_frame_equal(rows,pd.read_csv(OUT/'regional_table12_counts.csv'))
        pd.testing.assert_frame_equal(changes,pd.read_csv(OUT/'regional_table12_changes.csv'))
        self.assertEqual(len(changes),30)
        self.assertEqual(rows.powiat.nunique(),70)
        self.assertEqual(rows[rows.area.eq('total')].total.sum(),5696479)
        self.assertEqual(set(rows[rows.provisional].powiat),set(FIXES))
        self.assertTrue(rows.tut.notna().equals(rows.voiv.eq('POLESKIE')))
        self.assertTrue(rows.rus.isna().equals(rows.voiv.eq('POLESKIE')))
        self.assertEqual(rows[rows.area.eq('urban')].total.size,61)
        deltas = rows.set_index(['powiat','area']).filter(like='_delta').stack()
        self.assertEqual(deltas[deltas!=0].to_dict(),{
            ('GRUDZIĄDZKI','urban','pl_delta'):10,
            ('GRUDZIĄDZKI','rural','pl_delta'):-10,
            ('KOBRYŃSKI','urban','ru_delta'):2})

    def test_trial(self):
        rows,_ = reconstruct()
        trial = sensitivity(rows[rows.provisional].fillna({'rus':0,'tut':0})).round(6)
        pd.testing.assert_frame_equal(trial,pd.read_csv(OUT/'regional_table12_trial.csv'))
        baseline = pd.read_csv(DATA/'model_v2_identity.csv')
        paired = trial.merge(baseline,on=['powiat','group'],validate='1:1')
        self.assertEqual(len(paired),100)
        np.testing.assert_array_equal(paired.best_x.round(),paired.best_y)
        np.testing.assert_allclose(paired.groupby('powiat').change.sum(),0,atol=.001)
        self.assertTrue(paired.trial.ge(0).all())

    def test_atlas_tables(self):
        source = source_tables()
        self.assertEqual(len(source),78)
        self.assertEqual(source['ŁUNINIECKI']['counts']['rural']['tut'],76948)
        self.assertNotIn('rus',source['ŁUNINIECKI']['counts']['rural'])
        self.assertEqual(source['WĄBRZESKI']['counts']['urban']['de'],1117)
        self.assertEqual(source['OSTROŁĘCKI']['counts']['rural']['total'],99246)
        self.assertEqual(source['KOBRYŃSKI']['conflicts'],[['urban','ru',609,607]])
