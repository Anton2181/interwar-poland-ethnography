"""Withhold district urban and rural language counts from the IPF fit."""
from pathlib import Path

import numpy as np
import pandas as pd

import model_v0 as model

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'outputs/validation'


def predict(urban_rel, rural_rel, languages, urban_seed, rural_seed):
    """Fit both areas jointly, using only district-wide language totals."""
    urban, _ = model.joint_fit(urban_rel, rural_rel, languages, urban_seed, rural_seed)
    return urban.sum(axis=0)


def evaluate(religion=False):
    base = pd.read_csv(ROOT / 'data/processed/powiat_base_1931.csv').set_index('powiat')
    pooled, town, country = [model.load_tabl10_seeds(area)
                             for area in ('total', 'urban', 'rural')]
    records = []
    for district, data in sorted(model.load_powiat_tables().items()):
        v = base.at[district, 'voiv']
        if v not in town or v not in country:
            continue
        u, actual = data['urban']
        r, rural = data['rural']
        rel, lang = data['total']
        if not (np.array_equal(u + r, rel) and np.array_equal(actual + rural, lang)
                and u.sum() == actual.sum() and u.sum() > 0 and r.sum() > 0):
            raise ValueError(f'Inconsistent reference data for {district}')
        common = pooled[v][0] if v in pooled else model.SEED
        if religion:
            pooled_fit, _ = model.language_fit(actual, rural, rel, common, common, common)
            blend_fit, _ = model.language_fit(actual, rural, rel, common, town[v][0], country[v][0])
            separate_fit, _ = model.joint_fit(actual, rural, rel, town[v][0].T, country[v][0].T)
            for i, category in enumerate(model.REL):
                records.append(dict(powiat=district, voiv=v, religion=category, observed=u[i],
                                    pooled=pooled_fit[i].sum(), blend=blend_fit[i].sum(),
                                    separate=separate_fit[:, i].sum()))
            continue
        forecasts = {
            'proportional': lang * (u.sum() / rel.sum()),
            'generic': predict(u, r, lang, model.SEED, model.SEED),
            'pooled': predict(u, r, lang, common, common),
            'separate': predict(u, r, lang, town[v][0], country[v][0]),
            'blend': predict(u, r, lang, np.sqrt(common * town[v][0]),
                             np.sqrt(common * country[v][0])),
        }
        for i, language in enumerate(model.LANG):
            records.append(dict(powiat=district, voiv=v, language=language,
                                observed=actual[i], **{k: val[i] for k, val in forecasts.items()}))
    detail = pd.DataFrame(records)
    keys = ['voiv', 'powiat']
    scores = detail.groupby(keys)['observed'].sum().to_frame('urban_population')
    for method in ('proportional', 'generic', 'pooled', 'separate', 'blend'):
        if method not in detail:
            continue
        errors = detail.assign(err=(detail[method] - detail.observed).abs())
        scores[method] = 50 * errors.groupby(keys).err.sum() / scores.urban_population
    return detail, scores


if __name__ == '__main__':
    detail, scores = evaluate()
    OUT.mkdir(exist_ok=True, parents=True)
    detail.round(5).to_csv(OUT / 'urban_languages.csv', index=False)
    scores.round(5).to_csv(OUT / 'urban_errors.csv')
    print(scores.groupby(level=0).mean().round(3).to_string())
    print(scores.mean(), (scores.separate < scores.pooled).sum(), len(scores))

    religion, comparison = evaluate(religion=True)
    religion.round(5).to_csv(OUT / 'urban_religions.csv', index=False)
    comparison.round(5).to_csv(OUT / 'urban_religion_errors.csv')
    print(comparison.mean(), (comparison.blend < comparison.pooled).sum(), len(comparison))
