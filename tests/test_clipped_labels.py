"""Cross-check clipped labels and the withheld location comparison."""
from pathlib import Path
import unittest

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]


class ClippedLabels(unittest.TestCase):
    def test_offsets(self):
        rows = pd.read_csv(ROOT/'outputs/validation/clipped_offsets.csv')
        summary = pd.read_csv(ROOT/'outputs/validation/clipped_summary.csv')
        self.assertEqual(set(summary.removed),{1,2})
        for r in summary.itertuples():
            part = rows[rows.removed.eq(r.removed)]
            self.assertTrue(part.qid.is_unique and part.row.is_unique)
            self.assertEqual(r.candidates,len(part))
            self.assertGreaterEqual(r.hidden,r.eligible)
            self.assertGreaterEqual(r.eligible,r.candidates)
            selected = part.query('agree>=2 and fifth_m<8000 and radius_m<14000 and gap_m>350')
            self.assertEqual(len(selected),r.screened)
            self.assertEqual(r.within_km,selected.offset_m.le(1000).sum())
            self.assertAlmostEqual(r.median_m,selected.offset_m.median(),delta=.006)
            for x in part.itertuples():
                self.assertEqual(x.label[x.skip:],x.nk[x.lost:])
                self.assertGreaterEqual(len(x.suffix),5)

    def test_sources(self):
        fixes = pd.read_csv(ROOT/'config/reviewed_gazetteer.csv')
        batch = fixes[fixes.evidence.str.startswith('Provisional label review.')]
        self.assertEqual(batch.qid.nunique(),17)
        self.assertEqual(batch.loc[batch.previous.isin(['none','far']),'pop'].sum(),4047)
        for vol, group in batch.groupby('vol'):
            src = pd.read_csv(ROOT/f'data/processed/skorowidz1921/{vol}_geocoded.csv').set_index(['page','row'])
            for r in group.itertuples():
                hit = src.loc[(r.page,r.row)]
                self.assertIn(hit.label_ocr,r.evidence)
                self.assertEqual(hit.kind=='folwark',r.quality=='shared place proxy')
                self.assertEqual(hit['pop'],r.pop)
