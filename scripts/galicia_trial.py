"""Noncommercial research only. See research/galicia1939/README.md."""
import numpy as np
import pandas as pd
from pyproj import Transformer

from galicia1939 import DATA, OUT, ROOT, gg
from model_v0 import GROUPS


def crosswalk(trial_only):
    h = pd.read_csv(OUT/'communities.csv')
    h = h[h.scope.eq('within') & ~h.flag & ~h.ambiguous & h.qid.notna() & h.pop_total.gt(0)]
    source = pd.read_csv(DATA/'localities_1931_downscaled.csv',low_memory=False)
    source['record'] = source.index+1
    source['nk'] = source.name.fillna('').map(gg.key)
    keys = ['powiat','nk']
    source = source.drop_duplicates(keys, keep=False)
    if trial_only:
        trial = pd.read_csv(ROOT/'outputs/validation/identity_trial_points.csv')
        d = trial.merge(source,on=['powiat','record'],validate='1:1')
    else:
        d = source[source.pop21.gt(0) & source.gmina.str.match(r'^I{1,2}\.\s',na=False)].copy()
        d['town'] = gg.section_of(d)[0].eq('towns')
    d = d.merge(h.drop_duplicates(keys,keep=False),on=keys,validate='1:1',suffixes=('','_ref'))
    x,y = Transformer.from_crs(4326,3035,always_xy=True).transform(d.lon,d.lat)
    d['distance_m'] = np.hypot(x-d.x,y-d.y)
    d = d[d.distance_m.le(2000) & d.town.eq(d.hromada_type.eq('town')) &
          (d.qid.isna() | d.qid.eq(d.qid_ref))].copy()
    d['model_pop'] = d[['best_'+g for g in GROUPS]].sum(axis=1)
    d = d[d.model_pop.gt(0)].copy()
    d['pop_ratio'] = d.pop_total/d.model_pop
    d['strict'] = d.marks.isna() & d.distance_m.le(1000) & d.pop_ratio.between(.8,1.25)
    d['ref_jew'] = 100*d.pop_jews/d.pop_total
    d['ref_pl'] = 100*(d.pop_pl+d.pop_pl_kol)/d.pop_total
    d['ref_ukr'] = 100*(d.pop_ua+d.pop_ua_lang_pl)/d.pop_total
    d['latyn'] = 100*d.pop_latyn/d.pop_total
    return d


def matched():
    d = crosswalk(True)
    fields = ['powiat','record','name','town','quality','hromada_pl','povit_id','hromada_id',
              'page','marks','qid_ref','distance_m','model_pop','pop_total','pop_ratio','strict','latyn']
    for g in ['jew','pl','ukr']:
        d['original_'+g] = 100*d['best_'+g]/d.model_pop
        d['trial_'+g] = 100*d[g]/d[GROUPS].sum(axis=1)
        fields.extend(['ref_'+g,'original_'+g,'trial_'+g])
    return d[fields].sort_values(['powiat','record'])


def scores(rows):
    results = []
    for name,d in [('all',rows),('strict',rows[rows.strict]),('strict_exact',rows[rows.strict & rows.quality.eq('exact')]),('town',rows[rows.town]),
                   ('rural',rows[~rows.town]),*rows.groupby('powiat')]:
        if d.empty:
            continue
        for group in ['jew','pl','ukr']:
            for include in ([False] if group=='jew' else [False,True]):
                target = d['ref_'+group] + (d.latyn if include else 0)
                original = (d['original_'+group]-target).abs()
                trial = (d['trial_'+group]-target).abs()
                results.append(dict(sample=name,group=group,include_latyn=include,
                                    records=len(d),original_gap_pp=original.mean(),
                                    trial_gap_pp=trial.mean(),closer=int((trial<original).sum())))
    return pd.DataFrame(results)


if __name__ == '__main__':
    rows = matched()
    rows.round(6).to_csv(OUT/'identity_pairs.csv',index=False)
    scores(rows).round(6).to_csv(OUT/'identity_comparison.csv',index=False)
