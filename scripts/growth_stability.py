"""Repeat the fixed-total comparison on shifted and reflected test grids."""
from itertools import product
import pandas as pd

from growth_balance import OUT, ROOT, evaluate, reference_pool, summarize

GRIDS = list(product([0,5000],[0,5000],[2,-2]))
KEYS = ['vk','unit']


def compare(refs):
    runs = []
    for grid,(east,north,slope) in enumerate(GRIDS):
        rows = evaluate(refs,east,north,slope)
        runs.append(rows.assign(grid=grid,east_m=east,north_m=north,slope=slope))
    common = set.intersection(*(set(r.index_row) for r in runs))
    results = []
    for rows in runs:
        first = rows.iloc[0]
        for sample,subset in [('eligible',rows),('common',rows[rows.index_row.isin(common)])]:
            results.append(summarize(subset).assign(grid=first.grid,east_m=first.east_m,
                           north_m=first.north_m,slope=first.slope,sample=sample))
    return pd.concat(results,ignore_index=True)


def classify(results):
    scores = results[results['sample'].eq('common')].copy()
    scores['better'] = scores.improvement_pp.gt(.000001)
    scores['worse'] = scores.improvement_pp.lt(-.000001)
    summary = scores.groupby(KEYS).agg(records=('records','first'),population=('population','first'),
        grids=('grid','size'),better=('better','sum'),worse=('worse','sum'),
        low_pp=('improvement_pp','min'),median_pp=('improvement_pp','median'),
        high_pp=('improvement_pp','max')).reset_index()
    return summary


if __name__=='__main__':
    refs,_ = reference_pool(pd.read_csv(ROOT/'outputs/coverage/municipal_points.csv'))
    results = compare(refs)
    results.round(8).to_csv(OUT/'growth_grids.csv',index=False)
    classify(results).round(8).to_csv(OUT/'growth_stability.csv',index=False)
