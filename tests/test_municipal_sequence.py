from pathlib import Path
import sys
import unittest

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from municipal_sequence import adjacent, review, DATA, OUT


class MunicipalSequence(unittest.TestCase):
    def test_adjacent(self):
        frame = pd.DataFrame({'district':[1,1,1,2,2], 'pop':[12,0,9,10,7]})
        adjacent(frame,['district'],'pop')
        self.assertEqual(frame.before.dropna().tolist(),[12,10])
        self.assertEqual(frame.after.dropna().tolist(),[9,7])

    def test_pending(self):
        pending = pd.read_csv(OUT.with_name('municipal_sequence.csv'))
        pd.testing.assert_frame_equal(pending,review().reset_index(drop=True),check_dtype=False)
        self.assertTrue(pending.index_row.is_unique and pending.atlas_row.is_unique)
        self.assertTrue(((pending.before & pending.after) |
                        ((pending.before | pending.after) & pending.buildings)).all())
        self.assertTrue(pending.loc[pending.priority,'reference'].notna().all())

    def test_placements(self):
        decisions = pd.read_csv(ROOT/'config/municipal_sequence_review.csv')
        self.assertEqual((len(decisions),decisions.pop21.sum()),(13,3792))
        self.assertTrue(decisions.priority.all())
        self.assertTrue((decisions.proposed_agree.eq(5)|(decisions.before&decisions.after)).all())
        index = pd.read_csv(OUT)
        adjacent(index,['voiv','unit','section'],'pop21')
        index = index.set_index('index_row')
        mapped = pd.read_csv(DATA/'localities_1931_downscaled.csv',
                             usecols=['name','qid','pop21','powiat','quality'])
        for vol, group in decisions.groupby('vol'):
            src = pd.read_csv(DATA/f'skorowidz1921/{vol}_geocoded.csv',low_memory=False)
            adjacent(src,['powiat','kind'],'pop')
            for r in group.itertuples():
                raw = src[src.page.eq(r.page)&src.row.eq(r.row)&src.name.eq(r.name)]
                entry = index.loc[r.index_row]
                self.assertEqual((raw['pop'].item(),raw.bld.item()),(entry.pop21,entry.bld21))
                for side in ['before','after']:
                    if getattr(r,side):
                        self.assertEqual(raw[side].item(),entry[side])
                point = mapped[mapped.qid.eq(entry.qid)]
                self.assertEqual((point.name.item(),point.powiat.item(),point.pop21.item()),
                                 (entry['name'],entry.powiat,entry.pop21))
                self.assertEqual(point.quality.item(),'reviewed gazetteer')
