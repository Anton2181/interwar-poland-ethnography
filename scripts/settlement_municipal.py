"""Cross-reference mapped rural returns with nearby municipal markers."""
import numpy as np
import pandas as pd

from gmina_growth import key
from municipal_points import DATA, OUT
from model_v0 import GROUPS


def links():
    cols = ['vol','name','kind','powiat','pop21','x','y']
    estimates = ['best_'+g for g in GROUPS]
    frame = pd.read_csv(DATA/'localities_1931_downscaled.csv',
                        usecols=cols+estimates+['gmina_1932','growth_gmina'])
    frame['estimate31'] = frame[estimates].sum(axis=1).round(1)
    frame['record'] = frame.index+1
    frame = frame[frame.kind.isin(['gmina','estate']) & frame.name.notna()].copy()
    frame['section'] = frame.kind.map({'gmina':'rural','estate':'manor'})
    src = pd.read_csv(OUT.with_name('settlement_sources.csv'))
    rows = frame.merge(src, on=['vol','record'], validate='1:1')
    counts = pd.concat([pd.read_csv(DATA/f'skorowidz1921/{v}_geocoded.csv',
                        usecols=['page','row','bld','verified']).assign(vol=v)
                        for v in rows.vol.unique()])
    rows = rows.merge(counts, on=['vol','page','row'], validate='1:1')
    rows = rows[rows.verified & rows.bld.gt(0) & rows.method.ne('derived_gmina_total')].copy()
    rows['bld21'] = rows.bld
    index = pd.read_csv(OUT)
    index = index[index.section.isin(['rural','manor']) & index.name.notna()
                  & index.marks.isna() & index.pop31.gt(0) & index.x.notna()
                  & ~index.reference.str.startswith('settlement:', na=False)].copy()
    keys = ['powiat','section','nk','pop21','bld21']
    for table in (rows,index):
        table['nk'] = table.name.map(key)
    pairs = rows[rows.nk.str.len().ge(4)].drop_duplicates(keys,keep=False).merge(
        index.drop_duplicates(keys,keep=False), on=keys, suffixes=('','_index'),validate='1:1')
    pairs['offset_m'] = np.hypot(pairs.x-pairs.x_index,pairs.y-pairs.y_index)
    pairs = pairs[pairs.offset_m.le(2500)].copy()
    pairs['offset_m'] = pairs.offset_m.round(1)
    pairs['gap31'] = (pairs.estimate31-pairs.pop31).round(1)
    pairs['gap_pct'] = (100*pairs.gap31/pairs.pop31).round(2)
    # Published growth ratios are rounded to one decimal in the settlement export.
    consistent = pairs.gmina_1932.eq(pairs.name_index) & pairs.growth_gmina.eq(
        (pairs.pop31/pairs.pop21).round(1))
    pairs['growth_input'] = np.select(
        [pairs.growth_gmina.isna(), consistent], ['none','consistent'], default='other')
    return pairs[['record','vol','page','row','name','powiat','section','pop21','bld21',
                  'index_row','part','page_index','name_index','pop31','offset_m',
                  'estimate31','gap31','gap_pct','growth_input']].sort_values('record')


if __name__ == '__main__':
    data = links()
    data.to_csv(OUT.with_name('settlement_municipal.csv'), index=False)
    print(data.groupby('section').pop21.agg(['size','sum']))
