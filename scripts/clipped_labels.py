"""Screen missing initial letters against modern villages in the historical district."""
import numpy as np
import pandas as pd
from scipy.spatial import cKDTree

from ordered_villages import DATA, ROOT, OUT, GROUP, ROW, key, references


def search(targets, frame, ref):
    anchor = frame[frame.quality.isin(['exact','good','reviewed gazetteer','reviewed'])].copy()
    anchor = anchor[anchor.groupby(['x','y']).gmina.transform('nunique').eq(1)].drop_duplicates(['x','y'])
    centre = anchor.groupby(GROUP).agg(cx=('x','median'),cy=('y','median'),n=('x','size'))
    counts = anchor.groupby(GROUP+['district']).size().rename('votes').reset_index().join(centre,on=GROUP)
    areas = counts[(counts.n>=3)&(counts.votes>counts.n/2)]
    labels = targets.merge(areas,on=GROUP)
    labels['label'] = labels.label_ocr.fillna('').map(key)
    labels = pd.concat([labels.assign(suffix=labels.label.str.slice(i),skip=i) for i in range(3)])
    labels = labels[labels.suffix.str.len().ge(5)]
    variants = pd.concat([ref.assign(suffix=ref.nk.str.slice(k),lost=k) for k in range(3)])
    keys = ['district','suffix']
    hits = labels.merge(variants.drop_duplicates(keys,keep=False),on=keys)
    hits = hits.sort_values('skip',kind='stable').drop_duplicates(ROW)
    hits = hits[hits.lost.gt(0)].drop_duplicates('qid',keep=False).copy()
    xy = hits[['x','y']].to_numpy()
    dist,ix = cKDTree(anchor[['x','y']]).query(xy,k=5)
    hits['agree'] = sum((anchor.iloc[ix[:,j]][GROUP].values==hits[GROUP].values).all(axis=1).astype(int)
                        for j in range(5))
    hits['fifth_m'] = dist[:,4]
    hits['gap_m'] = cKDTree(frame[['x','y']]).query(xy)[0]
    hits['radius_m'] = np.hypot(hits.x-hits.cx,hits.y-hits.cy)
    return hits.sort_values('pop',ascending=False)


def inputs():
    cols = ['vol','powiat_1921','powiat','gmina','name','quality','x','y','kind','pop21']
    frame = pd.read_csv(DATA/'localities_1931_downscaled.csv',usecols=cols)
    frame = frame.rename(columns={'powiat':'district','powiat_1921':'powiat'})
    queue = pd.read_csv(ROOT/'outputs/coverage/geocoding_queue.csv')
    return queue[queue.kind.eq('wies')],frame,references()


def holdout(frame, ref):
    """Hide a fifth of exact village rows, then remove one or two initial letters."""
    held = frame[frame.quality.eq('exact') & frame.kind.eq('wies') &
                 frame.name.notna() & (frame.index%5==0)].copy()
    training = frame.drop(index=held.index)
    cases = []
    for lost in [1,2]:
        labels = held[GROUP+['name','pop21']].rename(columns={'pop21':'pop'})
        labels['page'] = 'test'
        labels['row'] = labels.index
        labels['label_ocr'] = labels.name.map(key).str.slice(lost)
        matches = search(labels,training,ref)
        actual = held.loc[matches.row,['x','y']].to_numpy()
        matches['offset_m'] = np.hypot(matches.x-actual[:,0],matches.y-actual[:,1])
        cases.append(matches.assign(removed=lost, hidden=len(held),
                                    eligible=labels.label_ocr.str.len().ge(5).sum()))
    return pd.concat(cases,ignore_index=True)


if __name__ == '__main__':
    targets,frame,ref = inputs()
    leads = search(targets,frame,ref)
    leads.round(2).to_csv(ROOT/'outputs/coverage/clipped_labels.csv',index=False)
    offsets = holdout(frame,ref).round(2)
    offsets.to_csv(OUT/'clipped_offsets.csv',index=False)
    summary = []
    for missing, test in offsets.groupby('removed'):
        screened = test.query('agree>=2 and fifth_m<8000 and radius_m<14000 and gap_m>350')
        summary.append(dict(removed=missing,hidden=test.hidden.iloc[0],eligible=test.eligible.iloc[0],
                            candidates=len(test),screened=len(screened),
                            within_km=screened.offset_m.le(1000).sum(),median_m=screened.offset_m.median()))
    pd.DataFrame(summary).round(2).to_csv(OUT/'clipped_summary.csv',index=False)
