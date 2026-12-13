"""Publish balanced 1931 religion rows with separate source comparisons."""
import pandas as pd

from model_v0 import T11_REL, national_returns
from validate_urban import ROOT, OUT

DATA = ROOT/'data/processed'
FIELDS = ['total', *sum(T11_REL.values(), [])]
SHORT = {'rc':'rc','gc':'gc','orth':'or','ev':'ev','jew':'jw','ochr':'xc'}


def balanced():
    raw = pd.concat(pd.read_csv(path) for path in sorted((DATA/'tabl11').glob('*.csv')))
    raw = raw[raw.sex.eq('r') & raw.area.isin(['total','urban','rural']) &
              ~raw.powiat.str.startswith('?') & raw.powiat.ne('VOIVODESHIP')]
    records = []
    for (district,area), rows in raw.groupby(['powiat','area']):
        if not rows.status.isin(['ocr','derived_t-u','derived_t-r','derived_u+r']).all():
            continue
        if sorted(rows.category) != sorted(FIELDS) or rows.n.isna().any():
            continue
        counts = rows.set_index('category').n.loc[FIELDS]
        if (counts < 0).any() or counts.iloc[1:].sum() != counts.total or (counts % 1).any():
            raise ValueError(f'Invalid Table 11 counts for {district} {area}')
        info = {k:'|'.join(sorted(rows[k].unique())) for k in ['volume','page','match','status']}
        records.append(dict(powiat=district,area=area,**info,**counts.astype(int).to_dict()))
    return pd.DataFrame(records)


def compare(rows):
    base = pd.read_csv(DATA/'powiat_base_1931.csv').set_index('powiat')
    abridged = national_returns()
    results = []
    for district, group in rows.groupby('powiat'):
        areas = group.set_index('area')
        if len(areas) == 3 and not (areas.loc['total',FIELDS] ==
                                    areas.loc['urban',FIELDS]+areas.loc['rural',FIELDS]).all():
            raise ValueError(f'Inconsistent area totals for {district}')
        for area in ['total','urban','rural']:
            if area not in areas.index:
                continue
            values = areas.loc[area].to_dict()
            if area == 'total':
                values['base_pop_delta'] = values['total'] - base.at[district,'pop31']
            elif district in abridged:
                short = abridged[district]
                subset = short[short.stratum.eq('R') == (area == 'rural')]
                if len(subset) and subset['pop'].sum() == values['total']:
                    values['short_page'] = '|'.join(map(str,sorted(subset.page.unique())))
                    for key,field in SHORT.items():
                        if subset[field].notna().all():
                            values[key+'_delta'] = sum(values[c] for c in T11_REL[key])-subset[field].sum()
                    if 'ochr_delta' in values:
                        omitted = [k for k in ('gc','orth','ev') if subset[SHORT[k]].isna().all()]
                        extra = sum(values[c] for k in omitted for c in T11_REL[k])
                        values['xc_omitted'] = '|'.join(omitted)
                        values['xc_grouped_delta'] = values['ochr_delta'] + extra
            results.append(dict(area=area,**values))
    return pd.DataFrame(results)


if __name__ == '__main__':
    counts = compare(balanced())
    counts.to_csv(OUT/'regional_table11_counts.csv',index=False)
    print(counts.groupby('area').size())
