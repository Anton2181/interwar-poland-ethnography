"""Withhold urban language splits and calibrate proxy weights outside each province."""
import numpy as np
import pandas as pd
import yaml
from scipy.special import expit

import model_v0 as model
from validate_urban import ROOT, OUT, predict

# Abridged language columns, corresponding district fields and comparison religion.
GROUPS = {
    'yi_he': (['yi','he'], ['yi','he'], 'jw'),
    'de': (['de'], ['de'], 'ev'),
    'ukr_rus': (['uk','rue'], ['ukr','rus'], 'gc'),
    'bel': (['be'], ['bel'], 'or'),
    'ru': (['ru'], ['ru'], 'or'),
}
REL = {'rc':[0], 'gc':[1], 'or':[2], 'ev':[3], 'jw':[4], 'xc':[5]}


def weight(ipf, proxy, actual):
    """Minimise absolute error of a convex combination via a weighted median."""
    delta = proxy - ipf
    keep = delta != 0
    if not keep.any():
        return 0.
    ratios = (actual[keep]-ipf[keep])/delta[keep]
    order = np.argsort(ratios)
    cumulative = np.cumsum(np.abs(delta[keep][order]))
    return np.clip(ratios[order[np.searchsorted(cumulative,cumulative[-1]/2)]], 0, 1)


def calibrate(data):
    out = data.copy()
    for (group, province), test in data.groupby(['language','voiv']):
        train = data[data.language.eq(group) & data.voiv.ne(province)]
        if train.empty:
            raise ValueError(f'No training districts for {group}')
        w = weight(*(train[k].to_numpy() for k in ('ipf_pct','proxy_pct','observed_pct')))
        # Typical difference in urban concentration between the two populations.
        log_odds = np.log((train.observed_count + .5) /
                          (train.district_count - train.observed_count + .5))
        adjustment = np.median(log_odds - train.proxy_log_odds)
        estimate = test.district_count * expit(test.proxy_log_odds + adjustment)
        estimate = estimate.clip(lower=(test.district_count-test.rural_pop).clip(lower=0),
                                 upper=np.minimum(test.urban_pop,test.district_count))
        out.loc[test.index,'adjustment'] = adjustment
        out.loc[test.index,'adjusted_pct'] = 100 * estimate / test.urban_pop
        out.loc[test.index,'training_districts'] = len(train)
        out.loc[test.index,'proxy_weight'] = w
        out.loc[test.index,'blend_pct'] = (1-w)*test.ipf_pct + w*test.proxy_pct
    out['training_districts'] = out.training_districts.astype(int)
    for method in ('district','ipf','proxy','blend','adjusted'):
        out[method+'_error_pp'] = out[method+'_pct'] - out.observed_pct
    return out


def evaluate():
    base = pd.read_csv(ROOT/'data/processed/powiat_base_1931.csv').set_index('powiat',drop=False)
    cfg = yaml.safe_load((ROOT/'config/scenarios.yaml').read_text())
    records = []
    for district, rows in model.national_returns().items():
        b = base.loc[district]
        town = rows.stratum.ne('R')
        u = rows.loc[town,'pop'].sum()
        rm, lm = model.margins(b,cfg)
        urban = model.abridged_urban(rows,rm,REL)
        # Fixed national seed avoids importing the held-out area's language breakdown.
        fitted = predict(urban, rm-urban, lm, model.SEED, model.SEED)
        for group,(fields,langs,rel) in GROUPS.items():
            counts = rows[fields].sum(axis=1,min_count=1)
            total = sum(b['lang31_'+k] for k in langs)
            religion = b['rel31_'+model.REL[REL[rel][0]]]
            if (counts.isna().any() or counts.sum()!=total or total<=0 or
                    rows[rel].isna().any() or rows[rel].sum()!=religion or religion<=0):
                continue
            idx = [model.LANG.index(k) for k in langs]
            if not np.isclose(lm[idx].sum(),total,atol=.001,rtol=0):
                continue
            town_rel = rows.loc[town,rel].sum()
            odds = np.log((town_rel + .5)/(religion - town_rel + .5))
            proxy = total * town_rel/religion
            proxy = np.clip(proxy,max(0,total-(b.pop31-u)),min(u,total))
            records.append(dict(powiat=district,voiv=b.voiv,language=group,
                pages='|'.join(str(int(x)) for x in rows.page.unique()),urban_pop=u,
                rural_pop=b.pop31-u,district_count=total,observed_count=counts[town].sum(),
                observed_pct=100*counts[town].sum()/u,district_pct=100*total/b.pop31,
                proxy_log_odds=odds,ipf_pct=100*fitted[idx].sum()/u,proxy_pct=100*proxy/u))
    return calibrate(pd.DataFrame(records))


if __name__ == '__main__':
    data = evaluate()
    data.round(8).to_csv(OUT/'language_holdout.csv',index=False)
    errors = data.filter(like='_error_pp').abs()
    print(data.groupby('language').agg({'powiat':'size','voiv':'nunique'}))
    print(errors.groupby(data.language).mean().round(4).to_string())
