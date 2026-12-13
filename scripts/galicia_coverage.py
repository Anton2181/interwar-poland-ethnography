"""Account for every in-scope community. CC BY-NC 4.0, see research/galicia1939."""
import numpy as np
import pandas as pd
from pyproj import Transformer

from galicia1939 import DATA, OUT, gg
from model_v0 import GROUPS


def audit():
    h = pd.read_csv(OUT/'communities.csv').query("scope=='within'").copy()
    d = pd.read_csv(DATA/'localities_1931_downscaled.csv',low_memory=False)
    d['record'] = d.index+1
    d['nk'] = d.name.fillna('').map(gg.key)
    d['model_pop'] = d[['best_'+g for g in GROUPS]].sum(axis=1)
    d['town'] = gg.section_of(d)[0].eq('towns')
    keys = ['powiat','nk']
    d['namesakes'] = d.groupby(keys).record.transform('size')
    fields = ['name','record','x','y','quality','qid','pop21','gmina','town','model_pop']
    result = h.merge(d[keys+['namesakes']].drop_duplicates(),how='left',on=keys,validate='m:1')
    result = result.merge(d[d.namesakes.eq(1)][keys+fields],on=keys,how='left',
                          suffixes=('_ref',''),validate='m:1')
    x,y = Transformer.from_crs(4326,3035,always_xy=True).transform(result.lon,result.lat)
    result['distance_m'] = np.hypot(x-result.x,y-result.y)
    rules = {
        'source check':result.flag | result.pop_total.le(0),
        'ambiguous community':result.ambiguous,
        'missing reference':result.qid_ref.isna(),
        'no matching district name':result.namesakes.isna(),
        'multiple mapped records':result.namesakes.gt(1),
        'ineligible section':~(result.pop21.gt(0) & result.gmina.str.match(r'^I{1,2}\.\s',na=False)),
        'different area type':result.town.ne(result.hromada_type.eq('town')),
        'identifier conflict':result.qid.notna() & result.qid.ne(result.qid_ref),
        'over 2 km':result.distance_m.gt(2000),
        'no model population':result.model_pop.le(0)
    }
    result['reason'] = np.select(list(rules.values()),list(rules),default='matched')
    result['matched'] = result.reason.eq('matched')
    return result


def estate_pairs(audit_rows):
    """Require one municipality plus one estate and an exact index population."""
    from scenario_ranges import ALL
    from galicia_scenarios import CATEGORIES
    candidates = audit_rows[audit_rows.reason.eq('multiple mapped records') &
                            audit_rows.namesakes.eq(2) & audit_rows.hromada_type.eq('rural')]
    source = pd.read_csv(DATA/'localities_1931_downscaled.csv',low_memory=False)
    source['record'] = source.index+1
    source['nk'] = source.name.fillna('').map(gg.key)
    keys = ['powiat','nk']
    cols = [s+'_'+g for s in ALL for g in GROUPS]
    fields = ['record','pop21','gmina_1932','x','y','qid','voiv']
    grouped = candidates[keys+['povit_id','hromada_id','hromada_pl','page','pop_total','lat','lon',
                              'qid_ref','pop_ua','pop_ua_lang_pl','pop_pl','pop_pl_kol','pop_latyn','pop_jews']].copy()
    for kind in ['gmina','estate']:
        part = source[source.kind.eq(kind) & source.pop21.gt(0)].drop_duplicates(keys,keep=False)
        grouped = grouped.merge(part[keys+fields+cols],on=keys,validate='1:1',suffixes=('','_estate'))
    x,y = Transformer.from_crs(4326,3035,always_xy=True).transform(grouped.lon,grouped.lat)
    for suffix in ['', '_estate']:
        grouped['distance'+suffix] = np.hypot(x-grouped['x'+suffix],y-grouped['y'+suffix])
    keep = grouped.voiv.eq(grouped.voiv_estate)
    for suffix in ['', '_estate']:
        qid = grouped['qid'+suffix]
        keep &= (grouped['distance'+suffix].le(2000) &
                 grouped['gmina_1932'+suffix].map(gg.key).eq(grouped.nk) &
                 (qid.isna()|qid.eq(grouped.qid_ref)))
    grouped = grouped[keep].copy()
    grouped['unit'] = grouped.powiat.map(gg.unit_of)
    grouped['vk'] = grouped.voiv.map(gg.voiv_key)
    grouped['pop21'] += grouped.pop21_estate
    idx = gg.load_index().query("section=='rural'")
    join = ['unit','vk','nk','pop21']
    idx = idx.drop_duplicates(join,keep=False).rename(columns={'page':'index_page'})
    d = grouped.merge(idx[join+['part','index_page','pop31']],on=join,validate='m:1')
    d['ref_pl'] = 100*(d.pop_pl+d.pop_pl_kol)/d.pop_total
    d['ref_ukr'] = 100*(d.pop_ua+d.pop_ua_lang_pl)/d.pop_total
    d['ref_jew'] = 100*d.pop_jews/d.pop_total
    d['latyn'] = 100*d.pop_latyn/d.pop_total
    result = d[['powiat','record','record_estate','povit_id','hromada_id','hromada_pl','page','qid_ref',
                'distance','distance_estate','pop21','pop21_estate','part','index_page','pop31',
                'pop_total','ref_pl','ref_ukr','ref_jew','latyn']].copy()
    for s in ALL:
        counts = {g:d[s+'_'+g]+d[s+'_'+g+'_estate'] for g in GROUPS}
        total = sum(counts.values())
        if (total<=0).any():
            raise ValueError('Missing combined population')
        for g in CATEGORIES:
            result[s+'_'+g] = 100*counts[g]/total
    return result


def summary(d):
    rows = []
    for scope,part in [('all',d),('town',d[d.hromada_type.eq('town')]),
                       ('rural',d[d.hromada_type.eq('rural')]),*d.groupby('powiat')]:
        for status,group in part.groupby('matched'):
            n = group.pop_total.sum()
            rows.append(dict(scope=scope,matched=status,communities=len(group),population=n,
                             community_pct=100*len(group)/len(part),population_pct=100*n/part.pop_total.sum(),
                             pl_pct=100*(group.pop_pl+group.pop_pl_kol).sum()/n,
                             ukr_pct=100*(group.pop_ua+group.pop_ua_lang_pl).sum()/n,
                             latyn_pct=100*group.pop_latyn.sum()/n,jew_pct=100*group.pop_jews.sum()/n))
    return pd.DataFrame(rows)


if __name__ == '__main__':
    data = audit()
    fields = ['povit_id','hromada_id','powiat','hromada_pl','hromada_type','page','pop_total',
              'matched','reason','namesakes','record','name','quality','qid_ref','qid','distance_m']
    data[fields].round(3).to_csv(OUT/'coverage.csv',index=False)
    summary(data).round(5).to_csv(OUT/'coverage_summary.csv',index=False)
    from galicia_scenarios import compare, map_gaps
    additions = estate_pairs(data)
    additions.round(6).to_csv(OUT/'estate_pairs.csv',index=False)
    base = pd.read_csv(OUT/'scenario_pairs.csv')
    coords = data[['povit_id','hromada_id','lat','lon']]
    mapped = additions.merge(coords, on=['povit_id','hromada_id'],validate='1:1')
    map_gaps(pd.concat([base,mapped],ignore_index=True),'expanded_gaps.png')
    results = []
    for name, rows in [('estate', additions),('expanded',pd.concat([base,additions]))]:
        scores = compare(rows,overall_only=True)
        results.append(scores.assign(sample=name))
    pd.concat(results).round(6).to_csv(OUT/'estate_comparison.csv',index=False)
    print(data.groupby('reason').pop_total.agg(['size','sum']))
