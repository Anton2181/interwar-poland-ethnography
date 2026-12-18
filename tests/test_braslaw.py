"""Audit screening and final point assignment on the Dzisna–Brasław boundary."""
from pathlib import Path
import sys
import unittest

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from braslaw_review import candidates, DATA, SEATS


class BraslawReview(unittest.TestCase):
    def test_candidate_list(self):
        rows = candidates().round({'radius_m':1,'offset_m':1}).reset_index(drop=True)
        pd.testing.assert_frame_equal(rows,pd.read_csv(ROOT/'outputs/coverage/braslaw_review.csv'))
        self.assertFalse(rows.duplicated(['page','row']).any())
        control = rows.query("selected and powiat=='Brasław' and quality=='exact'")
        self.assertGreaterEqual(len(control),70)
        self.assertGreater(control.offset_m.le(1000).mean(),.95)
        self.assertFalse(control.adopted.any())

    def test_district_moves(self):
        rows = pd.read_csv(ROOT/'outputs/coverage/braslaw_review.csv').query('adopted')
        self.assertTrue(rows.seat.isin(SEATS.values()).all())
        other = rows[~rows.qid.isin(['Q3917313','Q2626927'])]
        self.assertTrue(other.selected.all() and other.agree.ge(4).all())
        self.assertTrue((other.quality.isin(['none','far']) | other.offset_m.gt(10000)).all())
        loc = pd.read_csv(DATA/'localities_1931_downscaled.csv',
                          usecols=['vol','powiat','powiat_1921','qid','pop21','quality'])
        pts = loc[loc.qid.isin(rows.qid) & loc.powiat_1921.eq('Dzisna')]
        self.assertCountEqual(zip(pts.qid,pts.pop21),zip(rows.qid,rows['pop']))
        self.assertTrue(pts.powiat.eq('BRASŁAWSKI').all())
        self.assertEqual(pts.quality.eq('shared place proxy').sum(),1)

    def test_population_accounting(self):
        rows = pd.read_csv(ROOT/'outputs/coverage/braslaw_municipalities.csv')
        self.assertEqual(len(rows),15)
        self.assertTrue(rows.municipality.is_unique)
        self.assertEqual(rows.index21.sum(),124036)
        self.assertEqual(rows.index31.sum(),142475)
        parts = rows[['inside21','elsewhere21','pending21','residual21']]
        self.assertTrue(parts.sum(axis=1).eq(rows.index21).all())
