from pathlib import Path
import sys
import unittest

import numpy as np
import pandas as pd

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from galicia_growth import OUT, PERIODS, panel, regularity, summarize


class GaliciaGrowth(unittest.TestCase):
    def test_same_sample_and_training(self):
        data = panel()
        groups = ['voiv','powiat']
        n = data.groupby(groups).qid.transform('size')-data.groupby(groups+['block']).qid.transform('size')
        eligible = data[n.ge(5)].copy()
        eligible['training'] = n
        eligible = eligible.set_index('qid').sort_index()
        rows = pd.read_csv(OUT/'growth_predictions.csv')
        for period,start,end in PERIODS:
            predictions = rows[rows.period.eq(period)].set_index('qid').sort_index()
            self.assertListEqual(predictions.index.tolist(),eligible.index.tolist())
            for key,source in [('training','training'),('observed',end),('start_population',start)]:
                np.testing.assert_array_equal(predictions[key],eligible[source])
            for _,p in predictions.iloc[::100].iterrows():
                train = data[data.powiat.eq(p.powiat) & data.block.ne(p.block)]
                ratio = (train[end]/train[start]).median()
                self.assertAlmostEqual(p['median'],p.start_population*ratio,delta=.0001)

    def test_scores(self):
        rows = pd.read_csv(OUT/'growth_predictions.csv')
        scores = pd.read_csv(OUT/'growth_scores.csv')
        keys = ['period','sample','method']
        pd.testing.assert_frame_equal(scores.sort_values(keys).reset_index(drop=True),
            summarize(rows).sort_values(keys).reset_index(drop=True),atol=.001)
        counts = pd.read_csv(OUT/'growth_regularity.csv')
        pd.testing.assert_frame_equal(counts,regularity(rows),atol=.001)
