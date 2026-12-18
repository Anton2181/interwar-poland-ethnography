"""Check unresolved village names against gazetteer order and nearby reference points."""
import numpy as np
import pandas as pd
from scipy.spatial import cKDTree
from rapidfuzz.distance import Levenshtein

from gmina_growth import key
from ocr_villages import references
from shared_origins import ROOT, OUT

DATA = ROOT/'data/processed'
GROUP = ['vol','powiat','gmina']
ROW = ['vol','page','row']
FIELDS = GROUP+['page','row','name','pop','quality']


def order(rows):
    parts = []
    for vol in rows.vol.unique():
        src = pd.read_csv(DATA/'skorowidz1921'/f'{vol}_geocoded.csv',
                          usecols=['powiat','gmina','page','row','name','kind','quality'])
        src = src[src.kind.eq('wies')].sort_values(['page','row']).copy()
        src['nk'] = src.name.fillna('').map(key).where(src.quality.isin(['good','exact']))
        grouped = src.groupby(['powiat','gmina']).nk
        src['before'] = grouped.shift(1)
        src['after'] = grouped.shift(-1)
        parts.append(src.assign(vol=vol)[ROW+['before','after']])
    return rows.merge(pd.concat(parts),on=ROW,validate='1:1')


def search(rows, frame, ref):
    shared = frame.groupby(['x','y']).gmina.transform('nunique')>1
    anchors = frame[~shared & frame.quality.isin(['exact','good','reviewed','shared relocation',
                    'reviewed gazetteer','PRNG index'])].drop_duplicates(['x','y'])
    centre = anchors.groupby(GROUP).agg(cx=('x','median'),cy=('y','median'),n=('x','size'))
    labels = rows.merge(centre.query('n>=4').reset_index(),on=GROUP)
    tree = cKDTree(ref[['x','y']])
    names = ref.nk.to_numpy()
    pairs = []
    for i,r in enumerate(labels.itertuples()):
        name = key(r.name) if pd.notna(r.name) else ''
        if len(name)<4:
            continue
        hits = [(Levenshtein.distance(name,names[j],score_cutoff=2),j)
                for j in tree.query_ball_point([r.cx,r.cy],20000)]
        hits.sort()
        if not hits or hits[0][0]>2 or (len(hits)>1 and hits[0][0]==hits[1][0]):
            continue
        d,j = hits[0]
        if d and len(names[j])<4+2*d:
            continue
        pairs.append((i,j,d))
    links = pd.DataFrame(pairs,columns=['i','j','edits'])
    leads = links.join(labels,on='i').join(ref,on='j').drop(columns=['i','j'])
    xy = leads[['x','y']].to_numpy()
    dist,ix = cKDTree(anchors[['x','y']]).query(xy,k=5)
    leads['agree'] = sum((anchors.iloc[ix[:,j]][GROUP+['district']].values==
                          leads[GROUP+['district']].values).all(axis=1).astype(int) for j in range(5))
    leads['fifth_m'] = dist[:,4]
    leads['gap_m'] = cKDTree(frame[['x','y']]).query(xy)[0]
    leads['radius_m'] = np.hypot(leads.x-leads.cx,leads.y-leads.cy)
    leads['ordered'] = leads.before.fillna('').ne('') & leads.before.fillna('').lt(leads.nk) & leads.after.fillna('').gt(leads.nk)
    occupied = frame[frame.kind.eq('wies')].copy()
    occupied['nk'] = occupied.name.fillna('').map(key)
    leads = leads.merge(occupied[GROUP+['nk']].drop_duplicates(),on=GROUP+['nk'],how='left',indicator=True)
    leads['occupied'] = leads.pop('_merge').eq('both')
    leads['claims'] = leads.groupby('qid').qid.transform('size')
    return leads.sort_values('pop',ascending=False)


def inputs(queue, mapped):
    frame = pd.read_csv(mapped,usecols=['vol','powiat_1921','powiat','gmina','name','quality','x','y','kind'])
    frame = frame.rename(columns={'powiat':'district','powiat_1921':'powiat'})
    rows = pd.read_csv(queue)
    targets = rows[rows.kind.eq('wies') & rows.gmina.str.fullmatch(r'[^().0-9]+',na=False)]
    return order(targets[FIELDS]),frame


def select(leads):
    a = leads.query('agree>=3 and gap_m>350 and claims==1 and not occupied '
                    'and fifth_m<12000 and radius_m<11000')
    exact = a.edits.eq(0) & (a.ordered | a.agree.ge(4))
    one = a.edits.eq(1) & ((a.ordered & a.agree.ge(4)) | a.agree.eq(5))
    two = a.edits.eq(2) & a.ordered & a.agree.ge(4) & a.nk.str.len().ge(10)
    return a[a.nk.str.len().ge(5) & (exact | one | two)].copy()


def holdout(frame,ref):
    # Hold out exact villages on every fifth settlement row.
    held = frame[frame.quality.eq('exact') & frame.kind.eq('wies') &
                 frame.gmina.str.fullmatch(r'[^().0-9]+',na=False) & (frame.index%5==0)]
    keys = GROUP+['name']
    raw = pd.concat([pd.read_csv(DATA/'skorowidz1921'/f'{v}_geocoded.csv',
                    usecols=['powiat','gmina','name','page','row','pop','kind']).assign(vol=v)
                    for v in held.vol.unique()])
    raw = raw[raw.kind.eq('wies')].drop_duplicates(keys,keep=False)
    held = held.drop_duplicates(keys,keep=False)
    test = order(held.merge(raw,on=keys)[FIELDS])
    training = frame.drop(index=held.index)
    cases = []
    for missing in (0,1,2):
        sample = test.copy()
        sample['name'] = sample.name.map(key).str.slice(missing)
        matches = select(search(sample,training,ref))
        matches = matches.merge(test[ROW+['name']],on=ROW,suffixes=('','_original'))
        matches = matches.merge(held.rename(columns={'name':'name_original'})[
            GROUP+['name_original','x','y']].drop_duplicates(GROUP+['name_original'],keep=False),
            on=GROUP+['name_original'],suffixes=('','_actual'))
        matches['offset_m'] = np.hypot(matches.x-matches.x_actual,matches.y-matches.y_actual)
        cases.append(matches.assign(removed=missing))
    return pd.concat(cases,ignore_index=True)


def placements(rows,frame,ref):
    selected = select(search(rows,frame,ref)).rename(columns={'quality':'previous','name':'source_name'})
    selected['name'] = selected.modern
    selected['quality'] = 'ordered village'
    return selected.sort_values(ROW).reset_index(drop=True)


if __name__ == '__main__':
    import argparse
    from pathlib import Path
    parser = argparse.ArgumentParser()
    parser.add_argument('--verify',type=Path,help='Directory containing the two baseline input CSVs')
    location = parser.parse_args().verify
    ref = references()
    if location:
        rows,frame = inputs(location/'geocoding_queue.csv',location/'localities_1931_downscaled.csv')
        pd.testing.assert_frame_equal(placements(rows,frame,ref),pd.read_csv(ROOT/'config/ordered_villages.csv'))
    else:
        rows,frame = inputs(ROOT/'outputs/coverage/geocoding_queue.csv',DATA/'localities_1931_downscaled.csv')
        search(rows,frame,ref).round(2).to_csv(ROOT/'outputs/coverage/ordered_villages.csv',index=False)
        holdout(frame,ref).round(3).to_csv(OUT/'ordered_village_offsets.csv',index=False)
