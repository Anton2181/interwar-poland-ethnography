import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from identity_trial import FIELDS, GROUPS, OUT, ROOT, allocate, leaders


class IdentityTrial(unittest.TestCase):
    def test_margins(self):
        rows = pd.read_csv(OUT/'identity_trial_points.csv')
        before = pd.read_csv(ROOT/'data/processed/localities_1931_downscaled.csv',
                             usecols=['powiat',*FIELDS]).iloc[rows.record.to_numpy()-1]
        self.assertTrue(rows.record.is_unique)
        np.testing.assert_array_equal(rows.powiat,before.powiat)
        self.assertTrue(rows[GROUPS].ge(0).all().all())
        np.testing.assert_allclose(rows[GROUPS].sum(axis=1),before[FIELDS].sum(axis=1),atol=.001,rtol=0)
        np.testing.assert_allclose(rows.groupby('powiat')[GROUPS].sum(),
                                   before.groupby('powiat')[FIELDS].sum(),atol=.001,rtol=0)
        report = pd.read_csv(OUT/'identity_trial.csv')
        self.assertEqual(len(report),102)
        self.assertEqual(report.records.sum(),len(rows))
        changed = (leaders(before[FIELDS].to_numpy())!=leaders(rows[GROUPS].to_numpy())).any(axis=1)
        self.assertEqual(report.changed_leaders.sum(),changed.sum())

    def test_missing_area(self):
        with self.assertRaises(ValueError):
            allocate(np.ones((3,2)),np.ones(3,dtype=bool),np.ones((2,2)))
