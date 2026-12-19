"""Withhold all unplaced returns together and predict provisional populations."""
import pandas as pd

from growth_holdout import ROOT, OUT

KEYS = ['voiv', 'unit', 'section']
COUNTS = ['pop21', 'pop31', 'bld21', 'bld31']
METHODS = ['unchanged', 'pooled', 'buildings', 'blend']


def eligible_rows(index):
    eligible = index.section.isin(['rural', 'manor']) & index.marks.isna()
    eligible &= index[COUNTS].gt(0).all(axis=1)
    return index.loc[eligible].copy()


def predict(index, withheld):
    index = eligible_rows(index)
    held = index.index_row.isin(withheld)
    train = index[~held].groupby(KEYS)
    totals = train[COUNTS].sum().add_prefix('train_')
    totals['training'] = train.size()
    test = index.loc[held, ['index_row', 'name', *KEYS, *COUNTS]]
    rows = test.join(totals, on=KEYS, validate='m:1')
    if len(rows) != len(withheld) or not rows.training.ge(5).all():
        raise ValueError('Check eligibility and training support for unplaced returns')
    growth = rows.train_pop31 / rows.train_pop21
    stock = rows.train_bld31 / rows.train_bld21
    rows['unchanged'] = rows.pop21
    rows['pooled'] = rows.pop21 * growth
    # Carry forward local occupancy adjusted by the district change in occupancy.
    rows['buildings'] = rows.pooled * (rows.bld31 / rows.bld21) / stock
    rows['blend'] = (rows.pooled + rows.buildings) / 2
    return rows.sort_values('index_row')


def score(rows):
    results = []
    for section, group in [('all', rows), *rows.groupby('section')]:
        for method in METHODS:
            error = group[method] - group.pop31
            population = group.pop31.sum()
            results.append(dict(section=section, method=method, records=len(group),
                                population=population, mae=error.abs().mean(),
                                wape=100 * error.abs().sum() / population,
                                bias=100 * error.sum() / population,
                                median_ape=(100 * error.abs() / group.pop31).median()))
    return pd.DataFrame(results)


if __name__ == '__main__':
    folder = ROOT/'outputs/coverage'
    rows = predict(pd.read_csv(folder/'municipal_points.csv'),
                   pd.read_csv(folder/'unlocated_returns.csv').index_row)
    scores = pd.concat([score(rows).assign(sample='full'),
                        score(rows.drop(rows.pop31.idxmax())).assign(sample='omit_largest')])
    rows.round(5).to_csv(OUT/'unlocated_growth.csv', index=False)
    scores.round(5).to_csv(OUT/'unlocated_growth_scores.csv', index=False)
    print(scores.round(2).to_string(index=False))
