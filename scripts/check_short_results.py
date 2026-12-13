"""Simulate the abridged language table, withholding splits within its groups."""
import numpy as np
import pandas as pd
import model_v0 as m
from validate_urban import ROOT, OUT


def benchmark():
    base = pd.read_csv(ROOT / 'data/processed/powiat_base_1931.csv').set_index('powiat')
    town, rural = [m.load_tabl10_seeds(area) for area in ('urban','rural')]
    groups = [[m.LANG.index(k) for k in group] for group in m.SHORT_GROUPS]
    scores = []
    for district, data in sorted(m.load_powiat_tables().items()):
        v = base.at[district,'voiv']
        if v not in town or v not in rural:
            continue
        u, actual = data['urban']
        r, outside = data['rural']
        lang = data['total'][1]
        counts = np.array([[a[g].sum() for g in groups] for a in (actual, outside)])
        simple = np.zeros_like(lang)
        for i, g in enumerate(groups):
            if lang[g].sum():
                simple[g] = lang[g] * counts[0,i] / lang[g].sum()
        fitted, _ = m.short_fit(u,r,lang,town[v][0],rural[v][0],counts)
        def error(values):
            return 50 * np.abs(values-actual).sum() / u.sum()
        scores.append(dict(powiat=district, voiv=v, urban_population=u.sum(),
                           proportional_within=error(simple), short_fit=error(fitted.sum(axis=0))))
    return pd.DataFrame(scores)


if __name__ == '__main__':
    scores = benchmark()
    scores.round(6).to_csv(OUT/'short_results_errors.csv',index=False)
    print(scores.mean(numeric_only=True), (scores.short_fit < scores.proportional_within).sum(), len(scores))
