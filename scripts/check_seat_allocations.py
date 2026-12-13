"""Audit original municipal classifications and model settlement weights."""
from itertools import product
import numpy as np
import pandas as pd
from downscale_localities import CITY_PAGES, GMINA_LAND, MERGED_1934, seat_weights
from audit_settlements import DATA, OUT, GROUPS, ROOT


def audit():
    loc = pd.read_csv(DATA/'localities_1931_downscaled.csv',low_memory=False)
    loc = loc.loc[loc.quality.eq('gmina seat')].copy()
    loc['estimate'] = loc[['best_'+g for g in GROUPS]].sum(axis=1)
    areas = pd.read_csv(ROOT/'outputs/validation/area_estimates.csv')
    records = []
    for district, (part,unit,_) in GMINA_LAND.items():
        raw = pd.read_csv(DATA/f'gmin1931/gminy_cz{part}.csv')
        frame = raw[raw.unit.eq(unit) & ~raw.name.isin([n for u,n in MERGED_1934 if u==unit])].copy()
        town, weights = seat_weights(district, frame)
        frame['model_area'] = np.where(town,'urban','rural')
        frame['powiat'] = district
        frame['city_page'] = frame.name.map(CITY_PAGES.get(district,{}))
        frame['weight'] = weights
        frame['kind'] = np.where(town,'miasto','gmina')
        actual = loc[loc.powiat.eq(district)][['gmina','kind','estimate']].rename(columns={'gmina':'name'})
        frame = frame.merge(actual,how='outer',on=['name','kind'],validate='1:1')
        if frame[['estimate','weight']].isna().any().any():
            raise ValueError(f'Seat mismatch in {district}')
        sub = areas[areas.powiat.eq(district)].set_index('area')
        if not sub.empty:
            frame['expected'] = frame.model_area.map(sub.population)*frame.weight/frame.groupby('model_area').weight.transform('sum')
        else:
            frame['expected'] = frame.weight*frame.estimate.sum()/frame.weight.sum()
        frame['delta'] = frame.estimate-frame.expected
        records.append(frame[['powiat','name','section','model_area','pop31','city_page','expected','estimate','delta']])
    return pd.concat(records,ignore_index=True)


def nowotarski():
    towns = pd.read_csv(DATA/'gmin1931/gminy_cz3.csv')
    towns = towns[towns.unit.eq('nowotarski') & towns.section.eq('towns')]
    totals = pd.read_csv(DATA/'gmin1931/powiaty_cz3.csv')
    total, = totals[totals.unit.eq('nowotarski') & totals.section.eq('towns')].itertuples()
    assert len(towns) == total.n_gm == 3 and towns.pop31.sum() == total.pop31
    short = pd.read_csv(ROOT/'research/short1931/strata.csv')
    urban, = short[short.county.eq('KRA.nowytarg') & short.stratum.eq('T')].itertuples()
    choices = []
    for mask in product((False,True),repeat=len(towns)):
        selected = towns.loc[list(mask)]
        pop = selected.pop31.sum()
        choices.append(dict(included=' | '.join(selected.name) or 'none',population=pop,
                            short_urban=urban.pop,difference=pop-urban.pop))
    return pd.DataFrame(choices).sort_values('difference',key=abs)


if __name__ == '__main__':
    records = audit()
    records.round(3).to_csv(OUT/'seat_allocations.csv',index=False)
    nowotarski().to_csv(ROOT/'research/short1931/nowotarski.csv',index=False)
    print(records.groupby('powiat').delta.agg(['min','max']))
