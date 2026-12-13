"""Predict urban Polish mother tongue with entire provinces held out."""
import numpy as np
import pandas as pd
from scipy.optimize import least_squares

from validate_urban import ROOT, OUT


def sample():
    returns = pd.read_csv(ROOT/'research/short1931/districts.csv').query("status == 'paired'")
    base = pd.read_csv(ROOT/'data/processed/powiat_base_1931.csv')
    data = returns.merge(base, on='powiat', how='left', validate='1:1')
    for field, key in [('pop','pop31'), ('pl','lang31_pl'), ('rc','rel31_rc')]:
        if not (data['urban_'+field] + data['rural_'+field]).eq(data[key]).all():
            raise ValueError(f'Unmatched district {field} totals')
    if not data[['urban_pop','rural_pop']].gt(0).all().all():
        raise ValueError('Both strata required')
    return data


def fit_other_provinces(features, target, province, *, robust=False, threshold_pp=1.0):
    """Exclude the entire target province from both fits."""
    predictions = np.empty(len(target))
    design = np.column_stack([np.ones(len(target)), features])
    for name in np.unique(province):
        test = province == name
        coefficients = np.linalg.lstsq(design[~test], target[~test], rcond=None)[0]
        if robust:
            # Huber loss becomes linear above the chosen threshold.
            fit = least_squares(lambda b: design[~test] @ b - target[~test],
                                coefficients, loss='huber', f_scale=threshold_pp/100)
            if not fit.success:
                raise RuntimeError(f'Huber fit failed for {name}: {fit.message}')
            coefficients = fit.x
        predictions[test] = design[test] @ coefficients
    return predictions


def evaluate(data, *, threshold_pp=1.0):
    if not np.isfinite(threshold_pp) or threshold_pp <= 0:
        raise ValueError("Threshold must be positive and finite")
    u = data.urban_pop
    p = data.lang31_pl / data.pop31
    rc = data.rel31_rc / data.pop31
    shift = data.urban_rc / u - rc
    observed = data.urban_pl / u
    # Account for the district gap between religious affiliation and language.
    jewish_gap = (data.rel31_jew - data.lang31_yi - data.lang31_he) / data.pop31
    features = np.column_stack([shift, p - rc, jewish_gap, data.rel31_orth / data.pop31,
                                data.rel31_gc / data.pop31, u / data.pop31])
    learned = fit_other_provinces(features, (observed-p).to_numpy(), data.voiv.to_numpy())
    huber = fit_other_provinces(features, (observed-p).to_numpy(), data.voiv.to_numpy(), robust=True, threshold_pp=threshold_pp)
    out = data[['powiat','voiv','pages','residual','urban_pop','rural_pop','lang31_pl']].copy()
    out['observed_pct'] = 100 * observed
    # Both implied counts must be feasible and add up to the district total.
    lo = (data.lang31_pl - data.rural_pop).clip(lower=0) / u
    hi = (data.lang31_pl / u).clip(upper=1)
    for key, raw in [('district', p), ('rc_shift', p+shift), ('regional_cv', p+learned),
                     ('huber', p+huber)]:
        share = raw.clip(lower=lo, upper=hi)
        out[key+'_pct'] = 100 * share
        out[key+'_error_pp'] = 100 * (share-observed)
    return out


if __name__ == '__main__':
    scores = evaluate(sample())
    reference = pd.read_csv(OUT/'urban_languages.csv').query("language == 'pl'")
    scores = scores.merge(reference[['powiat','voiv','observed','separate']],
                          on=['powiat','voiv'], how='left', validate='1:1')
    valid = scores.observed.notna()
    if not np.allclose(scores.loc[valid,'observed'], (scores.urban_pop*scores.observed_pct/100)[valid]):
        raise ValueError('Detailed and abridged urban counts differ')
    scores['ipf_pct'] = 100 * scores.separate / scores.urban_pop
    scores['ipf_error_pp'] = scores.ipf_pct - scores.observed_pct
    scores.drop(columns=['observed','separate'], inplace=True)
    scores.round(7).to_csv(OUT/'urban_polish_holdout.csv', index=False)
    comparison = scores.filter(like='_error_pp').abs()
    print('Common districts', valid.sum(), comparison[valid].mean())
    errors = comparison.drop(columns='ipf_error_pp')
    print(errors.agg(['mean','median','max']))
    provinces = errors.groupby(scores.voiv).mean()
    provinces.insert(0, 'districts', scores.groupby('voiv').size())
    provinces['huber_gain_pp'] = provinces.regional_cv_error_pp - provinces.huber_error_pp
    provinces.rename(columns=lambda c: c.replace('_error_pp','_mae_pp')).round(7).to_csv(
        OUT/'urban_polish_provinces.csv')
    print(provinces.round(2))
    print(errors.mul(scores.urban_pop,axis=0).sum()/scores.urban_pop.sum())
    print(errors.idxmin(axis=1).value_counts())
