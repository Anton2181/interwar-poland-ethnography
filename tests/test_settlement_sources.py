"""Check the settlement-to-transcription links independently of display names."""
from pathlib import Path
import unittest

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT/'data/processed'


class SettlementSources(unittest.TestCase):
    def test_transcriptions(self):
        points = pd.read_csv(DATA/'localities_1931_downscaled.csv', low_memory=False)
        sources = pd.read_csv(ROOT/'outputs/coverage/settlement_sources.csv')
        self.assertFalse(sources.duplicated(['vol','page','row']).any())
        ordinary = ~points.quality.isin(['gmina seat','city centre','city remainder'])
        self.assertEqual(sources.record.tolist(), (points.index[ordinary]+1).tolist())
        for vol, group in sources.groupby('vol'):
            raw = pd.read_csv(DATA/f'skorowidz1921/{vol}_geocoded.csv', low_memory=False)
            matched = group.merge(raw, on=['page','row'], validate='1:1', suffixes=('','_raw'))
            self.assertEqual(len(matched), len(group))
            self.assertTrue(matched.method.eq(matched.method_raw).all())
            frame = points.iloc[matched.record.to_numpy()-1]
            self.assertTrue(frame.vol.eq(vol).all())
            self.assertEqual(frame.pop21.tolist(), matched['pop'].tolist(), vol)
