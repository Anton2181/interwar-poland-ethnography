"""Withhold all but the five partial short-return patterns in detailed districts."""
import pandas as pd
import numpy as np
import model_v0 as m
from short_national import OUT


def benchmark():
    detail = m.load_powiat_tables()
    scores = []
    for name in sorted(set(detail).intersection(m.national_returns())):
        table = detail[name]
        r, l = table['total']
        u, actual = table['urban']
        if r is None or u is None:
            continue
        def error(values, observed):
            return 50 * np.abs(values-observed).sum() / observed.sum()
        for pattern, (_, fields) in m.PARTIAL_FIELDS.items():
            raw = pd.DataFrame({'stratum':['T','R'],'pop':[u.sum(),r.sum()-u.sum()]})
            for k, (total, observed) in {
                    'rc':(r[0],u[0]), 'gc':(r[1],u[1]), 'jw':(r[4],u[4]),
                    'pl':(l[0],actual[0]), 'uk':(l[1],actual[1]), 'rue':(l[2],actual[2]),
                    'yi':(l[6:8].sum(),actual[6:8].sum()), 'de':(l[5],actual[5])}.items():
                if k in fields:
                    raw[k] = [observed, total-observed]
            town, _ = m.partial_fit(raw,r,l,m.SEED,m.SEED,m.SEED)
            scores.append(dict(pattern=pattern, district=name,
                pooled_language=error(l*actual.sum()/l.sum(),actual),
                fitted_language=error(town.sum(axis=0),actual),
                pooled_religion=error(r*u.sum()/r.sum(),u),
                fitted_religion=error(town.sum(axis=1),u)))
    return pd.DataFrame(scores)


if __name__ == '__main__':
    scores = benchmark()
    scores.round(6).to_csv(OUT/'partial_validation.csv',index=False)
    print(scores.groupby('pattern').mean(numeric_only=True).to_string())
