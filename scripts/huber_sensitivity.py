"""Fixed threshold comparison using identical province holdouts and count bounds."""
import numpy as np
import pandas as pd

from urban_holdout import OUT, evaluate, sample

THRESHOLDS = (.25, .5, 1., 2., 4.)


def compare(data):
    results, predictions = [], []
    for threshold in THRESHOLDS:
        fit = evaluate(data, threshold_pp=threshold)
        error = fit.huber_error_pp.abs()
        gain = fit.regional_cv_error_pp.abs() - error
        results.append(dict(threshold_pp=threshold, districts=len(data),
                            mae_pp=error.mean(), median_pp=error.median(),
                            p90_pp=error.quantile(.9), worst_pp=error.max(),
                            population_mae_pp=np.average(error, weights=fit.urban_pop),
                            districts_improved=int(gain.gt(0).sum()),
                            provinces_improved=int(gain.groupby(fit.voiv).mean().gt(0).sum())))
        predictions.append(fit.huber_pct.rename(f'threshold_{threshold:g}_pct'))
    values = pd.concat(predictions,axis=1)
    bounds = data[['powiat','voiv']].copy()
    bounds['min_pct'] = values.min(axis=1)
    bounds['max_pct'] = values.max(axis=1)
    bounds['spread_pp'] = bounds.max_pct - bounds.min_pct
    return pd.DataFrame(results), pd.concat([bounds,values],axis=1)


if __name__ == '__main__':
    scores, districts = compare(sample())
    scores.round(7).to_csv(OUT/'huber_sensitivity.csv', index=False)
    districts.round(7).to_csv(OUT/'huber_districts.csv', index=False)
