"""Cross-validate population reconstruction on consecutive municipal index entries."""
import pandas as pd

from unlocated_growth import KEYS, ROOT, OUT, eligible_rows, predict, score


def cross_validate(index):
    rows = eligible_rows(index).sort_values('index_row')
    groups = rows.groupby(KEYS)
    size = groups.index_row.transform('size')
    # Seven records leave at least five training entries in each of five folds.
    fold = 5 * groups.cumcount() // size
    results = []
    for i in range(5):
        ids = rows.loc[size.ge(7) & fold.eq(i), 'index_row']
        results.append(predict(rows, ids).assign(fold=i))
    return pd.concat(results).sort_values('index_row')


def summarize(rows):
    return pd.concat([score(group).assign(region=region)
                      for region, group in [('All', rows), *rows.groupby('voiv')]],
                     ignore_index=True)


if __name__ == '__main__':
    data = pd.read_csv(ROOT/'outputs/coverage/municipal_points.csv')
    rows = cross_validate(data)
    scores = summarize(rows)
    rows.round(5).to_csv(OUT/'index_growth.csv', index=False)
    scores.round(5).to_csv(OUT/'index_growth_scores.csv', index=False)
    print(scores[scores.section.eq('all')].pivot(index='region', columns='method',
                                                values='wape').round(2))
    print(scores.head(12).round(2).to_string(index=False))
