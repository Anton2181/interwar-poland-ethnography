"""Look for modern village names near independently located members of a gmina."""
from pathlib import Path
import argparse

import numpy as np
import pandas as pd
from scipy.spatial import cKDTree
from rapidfuzz.distance import Levenshtein

from gmina_growth import key
from ocr_villages import references
from shared_origins import ROOT, OUT

GROUP = ['vol','powiat_1921','gmina']


def candidates(source=ROOT/'data/processed', audit_dir=OUT):
    frame = pd.read_csv(source/'localities_1931_downscaled.csv',
        usecols=GROUP+['name','pop21','kind','quality','x','y','powiat'])
    frame['record'] = frame.index+1
    audit = pd.read_csv(audit_dir/'shared_origins.csv')
    audit['record'] = audit.records.str.split('|')
    overlap = audit.explode('record').astype({'record':int})
    data = frame[frame.gmina.notna() & ~frame.gmina.str.match(r'^I{1,3}\.\s|^\(towns\)$',na=False)]
    anchors = data[data.quality.isin(['exact','reviewed','reviewed gazetteer']) &
                   ~data.record.isin(overlap.record)].drop_duplicates(['x','y'])
    centre = anchors.groupby(GROUP).agg(cx=('x','median'),cy=('y','median'),n=('x','size'))
    targets = data[data.kind.eq('wies') & data.quality.isin(['exact','good','fuzzy'])]
    targets = targets.merge(overlap[['record','best_differs','first_record']],on='record')
    targets = targets.merge(centre.query('n>=4').reset_index(),on=GROUP)
    targets['old_m'] = np.hypot(targets.x-targets.cx,targets.y-targets.cy)
    ref = references()
    tree = cKDTree(ref[['x','y']])
    names = ref.nk.to_numpy()
    results = []
    for r in targets[targets.old_m>5000].itertuples():
        name = key(r.name)
        if len(name)<5:
            continue
        hits = [(i,Levenshtein.distance(name,names[i],score_cutoff=1))
                for i in tree.query_ball_point([r.cx,r.cy],20000)]
        hits = [(i,d) for i,d in hits if d==0 or (d==1 and len(name)>=6)]
        if len(hits)!=1:
            continue
        i,d = hits[0]
        results.append((r.record,i,d))
    pairs = pd.DataFrame(results,columns=['record','idx','edits'])
    leads = targets.merge(pairs,on='record').join(
        ref[['qid','modern','district','x','y']].rename(columns={'x':'nx','y':'ny'}),on='idx')
    xy = leads[['nx','ny']].to_numpy()
    leads['new_m'] = np.hypot(leads.nx-leads.cx,leads.ny-leads.cy)
    leads['gap_m'] = cKDTree(frame[['x','y']]).query(xy)[0]
    dist,ix = cKDTree(anchors[['x','y']]).query(xy,k=5)
    leads['fifth_m'] = dist[:,4]
    leads['agree'] = sum((anchors.iloc[ix[:,j]][GROUP+['powiat']].values==
                          leads[GROUP+['district']].values).all(axis=1).astype(int) for j in range(5))
    old = cKDTree(anchors[['x','y']]).query(leads[['x','y']],k=5)[1]
    leads['old_agree'] = sum((anchors.iloc[old[:,j]][GROUP].values==leads[GROUP].values).all(axis=1).astype(int)
                             for j in range(5))
    leads['claims'] = leads.groupby('qid').qid.transform('size')
    leads['separation_m'] = cKDTree(leads[['nx','ny']]).query(xy,k=2)[0][:,1]
    return leads.drop(columns='idx').sort_values(['best_differs','pop21'],ascending=False)


def corroborate(leads, register):
    """Select a batch from a frozen review. No scenario or population ranking filter."""
    eligible = leads.query('agree>=4 and old_agree==0 and gap_m>350 and fifth_m<12000 '
                           'and claims==1 and new_m<old_m*0.5 and edits==0 '
                           'and separation_m>350 and old_m>10000')
    ref = pd.read_csv(ROOT/'data/processed/wikidata_places.csv').drop_duplicates('qid',keep=False)
    rows = eligible.merge(ref[['country','qid','lat','lon','nk','unit']],on='qid',validate='m:1')
    pr = register[['nk','record','x','y']].rename(columns={'record':'register','x':'rx','y':'ry'})
    rows = rows.merge(pr,on='nk',how='left')
    rows['register_m'] = np.hypot(rows.rx-rows.nx,rows.ry-rows.ny)
    rows = rows.sort_values('register_m').drop_duplicates('qid')
    poland = rows.country.eq('poland')
    rows.loc[~poland,['register','rx','ry','register_m']] = np.nan
    rows = rows[(poland & rows.register_m.le(500)) |
                (~poland & rows.agree.eq(5) & rows.new_m.le(8000))]
    fields = ['powiat','gmina','name','pop','quality','kind']
    raw = ROOT/'data/processed/skorowidz1921'
    source = pd.concat([pd.read_csv(raw/f'{v}_geocoded.csv',
                       usecols=fields+['page','row','label_ocr','x','y']).assign(vol=v)
                       for v in rows.vol.unique()])
    source['nk'] = source.name.fillna('').map(key)
    source = source.drop_duplicates(['vol','powiat','gmina','kind','nk'],keep=False)
    rows = rows.rename(columns={'powiat':'old_district','powiat_1921':'powiat','pop21':'pop'})
    rows = rows.merge(source,on=fields+['vol','nk'],suffixes=('','_actual'),validate='1:1')
    rows = rows[np.hypot(rows.x-rows.x_actual,rows.y-rows.y_actual)<.1]
    rows = rows.drop(columns=['record','first_record','best_differs','x','y','edits'])
    rows = rows.rename(columns={'quality':'previous'}).assign(source_name=rows.name,quality='shared relocation')
    return rows.sort_values(['vol','page','row']).reset_index(drop=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--verify',type=Path,help='Directory with both baseline CSVs and PRNG snapshot')
    directory = parser.parse_args().verify
    if directory:
        import geopandas as gpd
        from prng_places import register
        districts = gpd.read_file(ROOT/'data/processed/powiats_1934.gpkg').to_crs(3035)
        pr = register(directory,districts.rename(columns={'powiat':'district'}))
        frozen = corroborate(candidates(directory,directory).round(2),pr)
        expected = pd.read_csv(ROOT/'config/shared_relocations.csv')
        pd.testing.assert_frame_equal(frozen[expected.columns],expected,check_dtype=False,atol=.001,rtol=0)
        print(f'Confirmed {len(frozen)} provisional relocations')
    else:
        candidates().round(2).to_csv(ROOT/'outputs/coverage/shared_candidates.csv',index=False)
