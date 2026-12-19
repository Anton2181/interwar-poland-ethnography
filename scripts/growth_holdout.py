"""Predict rural growth with 10 km squares withheld, using only other index rows."""
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.spatial import cKDTree

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'outputs/validation'
METHODS = ('pooled','median','local','blend','pooled_local')


def sample(index, width=10000):
    d = index.loc[index.section.eq('rural') & index.pop21.gt(0) & index.pop31.gt(0)
                  & index.marks.isna() & index.x.notna() & index.y.notna(),
                  ['index_row','name','voiv','unit','x','y','pop21','pop31']].copy()
    d['block'] = (d.x//width).astype(int).astype(str)+'_'+(d.y//width).astype(int).astype(str)
    return d


def predict(d):
    parts = []
    for _,district in d.groupby(['voiv','unit']):
        for block,test in district.groupby('block'):
            train = district[district.block.ne(block)]
            if len(train)<5:
                continue
            growth = (train.pop31/train.pop21).to_numpy()
            dist,ids = cKDTree(train[['x','y']]).query(test[['x','y']],k=5)
            pooled = train.pop31.sum()/train.pop21.sum()
            median = np.median(growth)
            local = np.median(growth[ids],axis=1)
            parts.append(test.assign(training=len(train), fifth_km=dist[:,-1]/1000,
                pooled=test.pop21*pooled, median=test.pop21*median, local=test.pop21*local,
                pooled_local=test.pop21*(pooled+local)/2, blend=test.pop21*(median+local)/2))
    return pd.concat(parts).sort_values('index_row')


def score(d):
    results = []
    for label,group in [('All',d),*d.groupby('voiv')]:
        for method in METHODS:
            delta = group[method]-group.pop31
            results.append(dict(region=label,method=method,records=len(group),
                population=group.pop31.sum(),mae=delta.abs().mean(),
                wape=100*delta.abs().sum()/group.pop31.sum(),
                bias=100*delta.sum()/group.pop31.sum(),
                median_ape=(100*delta.abs()/group.pop31).median()))
    return pd.DataFrame(results)


if __name__=='__main__':
    index = pd.read_csv(ROOT/'outputs/coverage/municipal_points.csv')
    summaries = []
    for km in (5,10,20):
        rows = predict(sample(index,km*1000))
        summaries.append(score(rows).assign(block_km=km))
        if km==10:
            rows.round(4).to_csv(OUT/'growth_holdout.csv',index=False)
    summary = pd.concat(summaries,ignore_index=True)
    summary.round(4).to_csv(OUT/'growth_scores.csv',index=False)
    print(summary[summary.region.eq('All')].round(3).to_string(index=False))
