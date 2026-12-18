"""District and population-size sensitivity for rural comparisons. CC BY-NC 4.0."""
import numpy as np
import pandas as pd

from galicia_index import IDS, OUT
from galicia_scenarios import CATEGORIES, ALL


def weights():
    rural = pd.read_csv(OUT/'rural_index.csv')
    estimates = pd.concat([pd.read_csv(OUT/f'{kind}_pairs.csv') for kind in ('scenario','estate')])
    fields = ['latyn'] + ['ref_'+g for g in CATEGORIES] + [s+'_'+g for s in ALL for g in CATEGORIES]
    rural = rural.merge(estimates[IDS+fields],how='left',on=IDS,validate='1:1')
    matched = rural.comparison.ne('index only')
    if rural.loc[matched,fields].isna().any().any() or rural.loc[~matched,fields].notna().any().any():
        raise ValueError('Rebuild rural index and community pairs together')
    rural['size'] = pd.cut(rural.pop31,[0,500,1000,2000,np.inf],
                           labels=['1–500','501–1000','1001–2000','2001+'])
    rural['matched_pop'] = rural.pop31.where(matched,0)
    cells = []
    for method, keys in [('district',['powiat']), ('district_size',['powiat','size'])]:
        grouped = rural.groupby(keys,observed=True)
        counts = grouped.agg(target=('pop31','sum'), represented=('matched_pop','sum'),
                             communities=('pop31','size'), pairs=('best_pl','count')).reset_index()
        counts['method'] = method
        cells.append(counts)
        total = grouped.pop31.transform('sum')
        used = grouped.matched_pop.transform('sum')
        rural[method] = rural.matched_pop * total / used.where(used.gt(0))
    return rural[matched].copy(), pd.concat(cells,ignore_index=True)


def scores(rows):
    results = []
    for group in CATEGORIES:
        low = rows['ref_'+group]
        high = low if group == 'jew' else low+rows.latyn
        for scenario in ALL:
            share = rows[scenario+'_'+group]
            gap = share-share.clip(lower=low,upper=high)
            for method in ['pop31','district','district_size']:
                w = rows[method]
                results.append(dict(group=group,scenario=scenario,method=method,
                    population=w.sum(),effective_n=w.sum()**2/(w*w).sum(),
                    largest_weight_pct=100*w.max()/w.sum(),
                    outside_pp=np.average(gap.abs(),weights=w),
                    signed_pp=np.average(gap,weights=w)))
    return pd.DataFrame(results)


if __name__ == '__main__':
    rows, cells = weights()
    cells.to_csv(OUT/'rural_cells.csv',index=False)
    scores(rows).round(5).to_csv(OUT/'rural_weights.csv',index=False)
