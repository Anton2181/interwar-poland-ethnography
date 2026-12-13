"""Refit the province holdout after substituting paired Table 12 conflicts."""
import pandas as pd

from urban_holdout import OUT, evaluate, sample


def compare(data, detailed):
    changed = data.set_index('powiat').copy()
    baseline = evaluate(data).set_index('powiat')
    conflicts = detailed[detailed.pl_delta.fillna(0).ne(0)]
    for district, rows in conflicts.groupby('powiat'):
        if district not in changed.index:
            continue
        if sorted(rows.area) != ['rural', 'urban'] or rows.pl_delta.sum() != 0:
            raise ValueError(f'Unbalanced change for {district}')
        for r in rows.itertuples():
            field = r.area+'_pl'
            if (r.total != changed.at[district, r.area+'_pop'] or
                    r.pl - r.pl_delta != changed.at[district, field]):
                raise ValueError(f'Inconsistent reference for {district}')
            changed.at[district, field] = r.pl
    trial = evaluate(changed.reset_index()).set_index('powiat')
    results = []
    for method in ('district', 'rc_shift', 'regional_cv', 'huber'):
        pct, err = method+'_pct', method+'_error_pp'
        results.append(dict(method=method, districts=len(data),
                            changed_observations=int((trial.observed_pct != baseline.observed_pct).sum()),
                            baseline_mae_pp=baseline[err].abs().mean(),
                            trial_mae_pp=trial[err].abs().mean(),
                            max_prediction_shift_pp=(trial[pct]-baseline[pct]).abs().max(),
                            max_error_shift_pp=(trial[err]-baseline[err]).abs().max()))
    return pd.DataFrame(results)


if __name__ == '__main__':
    comparison = compare(sample(), pd.read_csv(OUT/'regional_table12_counts.csv'))
    comparison.round(9).to_csv(OUT/'urban_source_sensitivity.csv', index=False)
