"""Screen component labels against 1921 totals in the later municipal index."""
import pandas as pd

from gmina_growth import key, voiv_key
from gazetteer_checks import DATA

OUT = DATA.parents[1]/'outputs/coverage'
GROUP = ['powiat','gmina']
MATCH = ['vk','section','nk','pop21','bld21']


def screen():
    index = pd.read_csv(OUT/'municipal_points.csv')
    index = index[index.marks.isna() & index.pop21.gt(0) & index.pop31.gt(0)].copy()
    index['vk'] = index.voiv.map(voiv_key)
    index['nk'] = index.name.fillna('').map(key)
    index = index.drop_duplicates(MATCH, keep=False)
    results = []
    for path in sorted((DATA/'skorowidz1921').glob('*_geocoded.csv')):
        volume = path.name.removesuffix('_geocoded.csv')
        raw = pd.read_csv(path, low_memory=False)
        parts = raw[raw.part_of.notna() & raw.kind.isin(['gmina','estate']) &
                    raw['pop'].gt(0) & raw.bld.gt(0)].copy()
        if parts.empty:
            continue
        parts['section'] = parts.kind.map({'gmina':'rural','estate':'manor'})
        parts['vk'] = volume
        parts['nk'] = parts.name.fillna('').map(key)
        parts['pop21'] = parts['pop']
        parts['bld21'] = parts.bld
        parts['numbered'] = parts.label_ocr.str.match(r'^\D{0,3}\d+[., ]',na=False)
        hits = parts.merge(index[MATCH+['unit','name','page','part','pop31','index_row','x','y','status']],
                           on=MATCH, suffixes=('','_index'), validate='m:1')
        if hits.empty:
            continue
        hits['sex_sum'] = hits.m + hits.k
        hits['religion_sum'] = hits.filter(regex='^rel_').sum(axis=1, min_count=1)
        hits['nationality_sum'] = hits.filter(regex='^nat_').sum(axis=1, min_count=1)
        hits['balanced'] = hits[['sex_sum','religion_sum','nationality_sum']].eq(hits.pop21,axis=0).all(axis=1)
        hits['offset_m'] = ((hits.x-hits.x_index)**2+(hits.y-hits.y_index)**2).pow(.5).round(1)
        totals = pd.read_csv(path.with_name(volume+'_gminas.csv'))
        totals = totals.drop_duplicates(GROUP, keep=False)
        hits = hits.merge(totals[GROUP+['printed_verified','printed_pop','sum_pop','n_derived']],
                          on=GROUP, how='left', validate='m:1')
        hits['gap'] = hits.printed_pop - hits.sum_pop
        hits['candidate_sum'] = hits.groupby(GROUP).pop21.transform('sum')
        hits['within_gap'] = (hits.printed_verified.eq(True) & hits.n_derived.eq(0)
                              & hits.candidate_sum.le(hits.gap))
        hits['same_count_elsewhere'] = [
            ((raw.powiat == r.powiat) & (raw.gmina == r.gmina) & raw.part_of.isna()
             & raw['pop'].eq(r.pop21) & raw.bld.eq(r.bld21)).any()
            for r in hits.itertuples()]
        results.append(hits)
    rows = pd.concat(results,ignore_index=True).rename(columns={'vk':'vol'})
    sources = pd.read_csv(OUT/'settlement_sources.csv')
    rows = rows.merge(sources[['vol','page','row','record']],on=['vol','page','row'],
                      how='left',validate='1:1')
    cols = ['vol',*GROUP,'page','row','label_ocr','section','name_index','unit','part',
            'page_index','index_row','pop21','bld21','pop31','numbered','same_count_elsewhere',
            'sex_sum','religion_sum','nationality_sum','balanced',
            'printed_pop','sum_pop','n_derived','gap','candidate_sum','within_gap','quality','verified','status','offset_m','record']
    return rows[cols].sort_values(['vol','page','row'])


if __name__ == '__main__':
    rows = screen()
    rows.to_csv(OUT/'component_index.csv',index=False)
    print(rows.groupby(['within_gap','numbered','same_count_elsewhere']).pop21.agg(['size','sum']))
