"""Experimental rural population reallocation, preserving mapped group margins."""
import numpy as np
import pandas as pd
from scipy.spatial import cKDTree

from municipal_points import INDEX_ALIASES as ALIASES
from gmina_growth import key, voiv_key, unit_of
from growth_holdout import ROOT, OUT, sample
from identity_trial import FIELDS, GROUPS, checked_fit, leaders


def reference_pool(index):
    reviews = pd.read_csv(ROOT/'outputs/coverage/municipal_sequence.csv')
    offsets = pd.read_csv(OUT/'municipal_gazetteer.csv')
    excluded_refs = set(reviews.index_row) | set(offsets.loc[offsets.distance_m.gt(5000),'index_row'])
    refs = sample(index[~index.index_row.isin(excluded_refs)])
    refs['vk'] = refs.voiv.map(voiv_key)
    refs['unit'] = [ALIASES.get((v,u),u) for v,u in zip(refs.vk,refs.unit)]
    refs['nk'] = refs.name.map(key)
    refs = refs.drop_duplicates(['vk','unit','x','y'],keep=False)
    return refs, set(reviews.atlas_row) | set(offsets.loc[offsets.distance_m.gt(5000),'atlas_row'])


def factors(train,rows):
    distance,idx = cKDTree(train[['x','y']]).query(rows[['x','y']],k=5)
    pooled = train.pop31.sum()/train.pop21.sum()
    local = np.median((train.pop31/train.pop21).to_numpy()[idx],axis=1)
    return rows.assign(pooled=pooled,local=local,training=len(train),
        fifth_km=distance[:,4]/1000,
        neighbours=['|'.join(map(str,ids)) for ids in train.index_row.to_numpy()[idx]])


def candidates(source,index):
    rural = source[source.kind.eq('gmina') & source.growth_gmina.isna() &
                   source.pop21.gt(0) & source[FIELDS].sum(axis=1).gt(0)].copy()
    rural['record'] = rural.index+1
    refs, exclusions = reference_pool(index)
    rural = rural[~rural.record.isin(exclusions)].copy()
    rural['block'] = (rural.x//10000).astype(int).astype(str)+'_'+(rural.y//10000).astype(int).astype(str)
    districts = dict(list(refs.groupby(['vk','unit'])))
    results = []
    for (district,voiv),group in rural.groupby(['powiat','voiv']):
        pool = districts.get((voiv_key(voiv),unit_of(district)))
        if pool is None or len(group)<2:
            continue
        for block,rows in group.groupby('block'):
            train = pool[pool.block.ne(block) & ~pool.nk.isin(rows.name.map(key))]
            if len(train)<5:
                continue
            results.append(factors(train,rows))
    return pd.concat(results)


def trial(rows):
    points, reports = [], []
    for district,group in rows.groupby('powiat'):
        if len(group)<2:
            continue
        base = group[FIELDS].to_numpy(dtype=float)
        old = base.sum(axis=1)
        raw = group.pop21.to_numpy()*(group.pooled+group.local).to_numpy()/2
        target = raw*(old.sum()/raw.sum())
        fitted = checked_fit(base+1e-6,target,base.sum(axis=0))
        data = group[['record','powiat','name','pop21','block','training','neighbours','fifth_km','pooled','local']].copy()
        data['baseline'] = old
        data['trial'] = target
        data['leader_changed'] = (leaders(base)!=leaders(fitted)).any(axis=1)
        data[GROUPS] = fitted
        points.append(data)
        reports.append(dict(powiat=district,records=len(group),pop21=group.pop21.sum(),
            mapped=old.sum(),redistributed=np.abs(target-old).sum()/2,
            leader_changes=data.leader_changed.sum()))
    return pd.concat(points).sort_values('record'),pd.DataFrame(reports)


if __name__=='__main__':
    source = pd.read_csv(ROOT/'data/processed/localities_1931_downscaled.csv',low_memory=False)
    index = pd.read_csv(ROOT/'outputs/coverage/municipal_points.csv')
    points,report = trial(candidates(source,index))
    points.round(6).to_csv(OUT/'growth_trial_points.csv',index=False)
    report.round(6).to_csv(OUT/'growth_trial.csv',index=False)
    print(len(report),report.sum(numeric_only=True))
