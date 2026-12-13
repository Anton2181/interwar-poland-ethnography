"""Experimental town population and language allocation, separate from the atlas baseline."""
import numpy as np
import pandas as pd

from town_calibration import ROOT, OUT, GROUPS, FIELDS, town_matches
from model_v0 import checked_fit, town_shares_t11, REL

JEW = GROUPS.index('jew')


def allocate(values, mask, weights, population, polish, proxy=None):
    """Match town totals and Polish count while retaining district group totals."""
    if not (0 <= polish <= population < values.sum()) or np.any(weights <= 0):
        raise ValueError('Invalid urban controls')
    rows = values.sum(axis=1)
    rows[mask] = weights * (population / weights.sum())
    rows[~mask] *= (values.sum()-population) / rows[~mask].sum()
    seed = np.stack([values[mask].sum(axis=0), values[~mask].sum(axis=0)])
    margins = seed.sum(axis=0)
    areas = np.array([population,values.sum()-population])
    target = np.zeros_like(seed)
    target[:,0] = [polish,margins[0]-polish]
    free = np.arange(len(margins)) != 0
    rest = areas-target[:,0]
    if min(rest) < 0 or target[1,0] < 0:
        raise ValueError('Infeasible Polish-language constraint')
    if proxy is not None:
        count = np.clip(proxy,max(0,margins[JEW]-rest[1]),min(margins[JEW],rest[0]))
        target[:,JEW] = [count,margins[JEW]-count]
        free[JEW] = False
        rest = np.maximum(0,rest-target[:,JEW])
    target[:,free] = checked_fit(seed[:,free]+1e-6,rest,margins[free])
    output = np.zeros_like(values)
    for i, index in enumerate([mask,~mask]):
        output[index] = checked_fit(values[index]+1e-6, rows[index],target[i])
    return output


def main():
    source = pd.read_csv(ROOT/'data/processed/localities_1931_downscaled.csv',low_memory=False)
    sample = pd.read_csv(OUT/'town_calibration.csv').set_index('powiat')
    short = pd.read_csv(ROOT/'research/short1931/districts.csv').query("status=='paired'").set_index('powiat')
    towns = town_matches(source).set_index('record')
    shares = town_shares_t11()
    identity = pd.read_csv(ROOT/'data/processed/model_v2_identity.csv')
    jewish = identity[identity.group.eq('jew')].set_index('powiat').literal
    results, parts = [], []
    for district, baseline in sample.iterrows():
        local = source[source.powiat.eq(district)]
        ids = local.index+1
        mask = ids.isin(towns.index)
        weights = towns.loc[ids[mask],'pop31'].to_numpy()
        target = short.loc[district]
        values = local[FIELDS].to_numpy(dtype=float)
        inputs = values,mask,weights,target.urban_pop,target.urban_pl
        fitted = allocate(*inputs)
        proxy = shares[district][REL.index('jew')]*jewish[district] if district in shares else None
        trial = allocate(*inputs,proxy=proxy) if proxy is not None else fitted
        row = dict(powiat=district,has_religion=proxy is not None,proxy_count=proxy,
                   town_population=target.urban_pop,original_population=values[mask].sum())
        for group in ('jew','de','ukr'):
            idx = GROUPS.index(group)
            for name in ('observed','original','revised'):
                row[name+'_'+group] = baseline[name+'_'+group]
            for label, allocation in [('population',fitted),('trial',trial)]:
                row[label+'_'+group] = 100*allocation[mask,idx].sum()/target.urban_pop
        results.append(row)
        part = pd.DataFrame(trial,columns=GROUPS)
        part.insert(0,'town',mask)
        part.insert(0,'record',ids)
        part.insert(0,'powiat',district)
        parts.append(part)
    scores = pd.DataFrame(results)
    scores.round(6).to_csv(OUT/'town_population.csv',index=False)
    pd.concat(parts).round(7).to_csv(OUT/'town_population_points.csv',index=False)
    for g in ['jew','de','ukr']:
        diffs = scores[[m+'_'+g for m in ['original','revised','population','trial']]].sub(scores['observed_'+g],axis=0).abs()
        print(diffs.mean().round(4).to_dict())


if __name__ == '__main__':
    main()
