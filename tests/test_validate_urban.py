import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from validate_urban import predict


class UrbanFit(unittest.TestCase):
    def test_equal_preferences_and_empty_categories(self):
        seed = np.ones((2, 3))
        urban = predict([20, 0], [30, 50], np.array([60., 40., 0.]), seed, seed)
        np.testing.assert_allclose(urban, [12, 8, 0])

    def test_areas_exhaust_each_language(self):
        town = np.array([[2., 1.], [1., 3.]])
        country = np.ones_like(town)
        total = np.array([60., 40.])
        u = predict([20, 10], [10, 60], total, town, country)
        r = predict([10, 60], [20, 10], total, country, town)
        np.testing.assert_allclose(u + r, total)
        self.assertAlmostEqual(u.sum(), 30)

    def test_inconsistent_totals(self):
        seed = np.ones((1, 1))
        with self.assertRaises(ValueError):
            predict([10], [20], np.array([29.]), seed, seed)

    def test_joint_fit_preserves_each_area_religion_and_district_language(self):
        from model_v0 import joint_fit
        town = np.array([[10., 1.], [1., 3.]])
        country = np.ones_like(town)
        u, r = joint_fit([20, 10], [10, 60], np.array([45., 55.]), town, country)
        np.testing.assert_allclose(u.sum(axis=1), [20, 10])
        np.testing.assert_allclose(r.sum(axis=1), [10, 60])
        np.testing.assert_allclose((u + r).sum(axis=0), [45, 55])
        self.assertGreater(u[0, 0] / 20, r[0, 0] / 10)
