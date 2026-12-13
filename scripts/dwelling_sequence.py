"""Check adjacent population and dwelling counts in the two published orders."""
import pandas as pd

from match_settlement_index import OUT, ROOT

DATA = ROOT/'data/processed'


def adjacent(frame, groups, pop, bld):
    frame = frame.copy()
    for side, shift in [('before',1),('after',-1)]:
        for field, column in [('pop',pop),('bld',bld)]:
            frame[side+'_'+field] = frame.groupby(groups)[column].shift(shift)
    return frame


def audit(leads):
    source = pd.concat([pd.read_csv(DATA/'skorowidz1921'/f'{v}_geocoded.csv',
                       usecols=['powiat','gmina','page','row','pop','bld']).assign(vol=v)
                       for v in leads.vol.unique()])
    source = adjacent(source.sort_values(['page','row']), ['vol','powiat','gmina'], 'pop','bld')
    index = pd.concat([pd.read_csv(DATA/'gmin1931'/f'gminy_cz{i}.csv').assign(part=i)
                       for i in (1,2,3)])
    index = adjacent(index.sort_values(['page','half','y']), ['part','unit','section'], 'pop21','bld21')
    index = index.rename(columns={'page':'page_index','name':'name_index','pop21':'pop','bld21':'bld'})
    keys = ['part','unit','section','page_index','name_index','pop','bld']
    fields = ['before_pop','before_bld','after_pop','after_bld']
    source_keys = ['vol','powiat','gmina','page','row','pop','bld']
    result = leads.merge(source,on=source_keys,how='left',validate='m:1').merge(index[keys+fields],on=keys,
                  suffixes=('_source','_index'),how='left',validate='m:1')
    for side in ['before','after']:
        def agrees(field):
            stem = side+'_'+field
            return result[stem+'_source'].gt(0) & result[stem+'_source'].eq(result[stem+'_index'])
        result[side+'_match'] = agrees('pop') & agrees('bld')
    return result


if __name__ == '__main__':
    rows = audit(pd.read_csv(OUT/'dwelling_leads.csv'))
    rows.to_csv(OUT/'dwelling_sequence.csv',index=False)
    print(rows.groupby(['before_match','after_match']).size())
