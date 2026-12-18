"""Rural population comparisons without requiring coordinates. CC BY-NC 4.0."""
import pandas as pd

from galicia1939 import OUT, gg

IDS = ['povit_id', 'hromada_id']


def compare():
    h = pd.read_csv(OUT/'communities.csv').query(
        "scope == 'within' and hromada_type == 'rural' and not flag and not ambiguous and pop_total > 0"
    ).copy()
    h['unit'] = h.powiat.map(gg.unit_of)
    index = gg.load_index().query("part == 3 and section == 'rural'").copy()
    index['unit'] = index.unit.replace({'nodwornianski':'nadwornianski', 'radziecbowski':'radziechowski'})
    keys = ['unit', 'nk']
    fields = ['name','page','pop21','pop31','bld21','bld31']
    unique = index.drop_duplicates(keys,keep=False)[keys+fields].rename(columns={'page':'index_page'})
    paired = h.drop_duplicates(keys,keep=False).merge(unique,on=keys,validate='1:1')
    paired['comparison'] = 'index only'
    for label, file in [('single','scenario_pairs'), ('village and estate','estate_pairs')]:
        used = pd.read_csv(OUT/f'{file}.csv')
        match = paired.set_index(IDS).index.isin(used.set_index(IDS).index)
        if paired.loc[match,'comparison'].ne('index only').any():
            raise ValueError('Community used twice')
        paired.loc[match,'comparison'] = label
    paired['change_21_31_pct'] = 100*(paired.pop31/paired.pop21-1)
    paired['change_31_39_pct'] = 100*(paired.pop_total/paired.pop31-1)
    paired['pl_pct'] = 100*(paired.pop_pl+paired.pop_pl_kol)/paired.pop_total
    paired['ukr_pct'] = 100*(paired.pop_ua+paired.pop_ua_lang_pl)/paired.pop_total
    paired['latyn_pct'] = 100*paired.pop_latyn/paired.pop_total
    return paired[IDS+['powiat','name','index_page','hromada_pl','hromada_ua','page','marks','comparison',
                       'qid','bld21','bld31','pop21','pop31','pop_total','change_21_31_pct',
                       'change_31_39_pct','pl_pct','ukr_pct','latyn_pct']]


def summarize(pairs):
    return pairs.groupby('comparison').agg(
        communities=('name','size'), districts=('powiat','nunique'), references=('qid','count'),
        pop21=('pop21','sum'), pop31=('pop31','sum'), pop39=('pop_total','sum'),
        median_change_21_31_pct=('change_21_31_pct','median'),
        median_change_31_39_pct=('change_31_39_pct','median'),
        mean_pl_pct=('pl_pct','mean'), mean_ukr_pct=('ukr_pct','mean'), mean_latyn_pct=('latyn_pct','mean'))


def selection(pairs):
    """Compare equal-weight community means within each district with both samples."""
    rows = []
    for sample, d in [('all', pairs), ('unmarked', pairs[pairs.marks.isna()])]:
        for district, group in d.groupby('powiat'):
            other = group.comparison.eq('index only')
            if other.all() or not other.any():
                continue
            row = dict(sample=sample, powiat=district, index_only=other.sum(), compared=(~other).sum())
            for col in ['pl_pct','ukr_pct','latyn_pct','change_31_39_pct']:
                row[col+'_gap_pp'] = group.loc[other,col].mean()-group.loc[~other,col].mean()
            rows.append(row)
    return pd.DataFrame(rows)


if __name__ == '__main__':
    pairs = compare()
    pairs.round(4).to_csv(OUT/'rural_index.csv',index=False)
    summary = summarize(pairs).round(2)
    summary.to_csv(OUT/'rural_index_summary.csv')
    selection(pairs).round(4).to_csv(OUT/'rural_selection.csv',index=False)
    print(summary.to_string())
