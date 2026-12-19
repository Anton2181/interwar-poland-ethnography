"""Check the settlement-to-transcription links independently of display names."""
from pathlib import Path
import unittest

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT/'data/processed'


class SettlementSources(unittest.TestCase):
    def test_subtraction_review(self):
        folder = ROOT/'outputs/coverage'
        review = pd.read_csv(folder/'subtraction_review.csv')
        sources = pd.read_csv(folder/'settlement_sources.csv')
        mapped = review[review.status.eq('mapped')]
        self.assertEqual(set(mapped.record), set(sources.loc[
            sources.method.eq('derived_gmina_total'), 'record']))
        self.assertFalse(review.duplicated(['vol','page','row']).any())
        self.assertTrue(review.missing_key.str.split('|', regex=False).str.len()
                        .fillna(0).eq(review.missing_rows).all())
        brany = review[review.gmina.eq('Brany')].iloc[0]
        self.assertEqual((brany.status, brany.missing_key), ('pending', 'p-027/24'))
        index = pd.read_csv(folder/'municipal_points.csv')
        ref = index[index.unit.eq('horochowski') & index.name.eq('Brany')]
        self.assertEqual((brany.group_pop, brany.group_buildings),
                         (ref.pop21.item(), ref.bld21.item()))
        self.assertTrue(review.loc[review.check.isin(['unsupported_residual',
                        'pooled_residual','page_subtotal']), 'status'].eq('outside').all())

    def test_margin_decisions(self):
        points = pd.read_csv(DATA/'localities_1931_downscaled.csv', low_memory=False)
        audit = pd.read_csv(ROOT/'outputs/coverage/settlement_margins.csv')
        aligned = points.iloc[audit.record.to_numpy()-1].reset_index(drop=True)
        self.assertTrue(audit.pop21.eq(aligned.pop21).all())
        for field, prefix in [('nationality','nat_'), ('religion','rel_')]:
            cells = aligned.filter(regex='^'+prefix)
            total = cells.sum(axis=1)
            self.assertTrue(audit[field+'_sum'].eq(total).all())
            exact = total.eq(aligned.pop21)
            valid = (total-aligned.pop21).abs().le(aligned.pop21*.01)
            valid &= exact | audit.check.ne('index_supported')
            if field == 'nationality':
                valid &= cells.drop(columns='nat_unk').sum(axis=1).gt(0)
                expected = aligned.nat_unk.fillna(0).where(valid, 0)
                self.assertTrue(expected.eq(audit.unstated_redistributed).all())
            self.assertTrue(audit[field].eq('unused').eq(~valid).all())
            self.assertTrue(audit[field].eq('rescaled').eq(valid & ~exact).all())
            self.assertTrue(audit[field].eq('balanced').eq(valid & exact).all())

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
