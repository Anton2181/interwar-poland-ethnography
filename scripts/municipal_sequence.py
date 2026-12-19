"""Audit district assignments against adjacent populations in the two GUS lists."""
import geopandas as gpd
import numpy as np
from shapely.geometry import Point
import pandas as pd
from rapidfuzz.distance import Levenshtein
from scipy.spatial import cKDTree

from municipal_points import INDEX_ALIASES as ALIASES
from gmina_growth import key, unit_of, voiv_key
from municipal_points import DATA, OUT


def adjacent(frame, groups, column):
    grouped = frame.groupby(groups,sort=False)
    for side,step in [('before',1),('after',-1)]:
        neighbour = grouped[column].shift(step)
        frame[side] = neighbour.where(neighbour.gt(0))


def review():
    index = pd.read_csv(OUT)
    adjacent(index,['voiv','unit','section'],'pop21')
    index['vk'] = index.voiv.map(voiv_key)
    index['target'] = [ALIASES.get((v,u),u) for v,u in zip(index.vk,index.unit)]
    keys = ['name','pop21','vol','powiat_1921','gmina','quality','kind']
    atlas = pd.read_csv(DATA/'localities_1931_downscaled.csv',usecols=keys+['powiat','x','y'])
    atlas['atlas_row'] = atlas.index+1
    mapped = atlas[atlas.kind.isin(['gmina','estate']) & atlas.quality.isin(['exact','good','fuzzy'])]
    source = pd.concat([pd.read_csv(DATA/'skorowidz1921'/f'{v}_geocoded.csv',
                        usecols=['page','row','bld','pop','powiat','gmina','kind','name','quality'],
                        low_memory=False).assign(vol=v) for v in mapped.vol.unique()],ignore_index=True)
    source = source.rename(columns={'pop':'pop21','powiat':'powiat_1921'})
    adjacent(source,['vol','powiat_1921','kind'],'pop21')
    rows = mapped.drop_duplicates(keys,keep=False).merge(
        source.drop_duplicates(keys,keep=False),on=keys,validate='1:1')
    rows['vk'] = rows.vol.replace({'cieszynskie':'slaskie'})
    rows['section'] = rows.kind.map({'gmina':'rural','estate':'manor'})
    hits = rows.merge(index[index.marks.isna() & index.pop21.gt(0) & index.pop31.gt(0)],
                      on=['vk','pop21','section'],suffixes=('','_index'))
    for side in ['before','after']:
        hits[side] = hits[side].eq(hits[side+'_index'])
    hits['buildings'] = hits.bld.eq(hits.bld21) & hits.bld.gt(0)
    hits = hits[(hits.before & hits.after) | ((hits.before | hits.after) & hits.buildings)].copy()
    hits['edits'] = [Levenshtein.distance(key(x),key(y)) for x,y in zip(hits.name,hits.name_index)]
    hits = hits[hits.edits.le(1) & hits.name.fillna('').map(key).str.len().ge(4)]
    hits = hits[~hits.atlas_row.duplicated(False) & ~hits.index_row.duplicated(False)]
    hits = hits[hits.powiat.map(unit_of).ne(hits.target)].copy()
    anchors = atlas[atlas.quality.eq('exact') & ~atlas.atlas_row.isin(hits.atlas_row)]
    anchors = anchors.drop_duplicates(['x','y'],keep=False).reset_index(drop=True)
    tree = cKDTree(anchors[['x','y']])
    hits['shift_km'] = np.hypot(hits.x-hits.x_index,hits.y-hits.y_index).div(1000).round(2)
    for suffix,label in [('', 'current'),('_index','proposed')]:
        xy = hits[['x'+suffix,'y'+suffix]].dropna()
        distances, idx = tree.query(xy,k=5)
        hits.loc[xy.index,label+'_fifth_km'] = (distances[:,4]/1000).round(2)
        hits.loc[xy.index,label+'_agree'] = [
            ((anchors.iloc[ii].vol==r.vol)&(anchors.iloc[ii].powiat_1921==r.powiat_1921)).sum()
            for ii,r in zip(idx,hits.loc[xy.index].itertuples())]
    shapes = gpd.read_file(DATA/'powiats_1934.gpkg').to_crs(3035)
    shapes['vk'] = shapes.voiv.map(voiv_key)
    shapes['target'] = shapes.powiat.map(unit_of)
    targets = shapes.drop_duplicates(['vk','target'],keep=False).set_index(['vk','target'])
    hits['indexed_district'] = [targets.at[(r.vk,r.target),'powiat'] for r in hits.itertuples()]
    hits['boundary_m'] = [round(targets.at[(r.vk,r.target),'geometry'].distance(Point(r.x,r.y)))
                          for r in hits.itertuples()]
    hits['priority'] = (hits.shift_km.gt(5) & hits.current_agree.le(1)
                        & hits.proposed_agree.ge(4) & hits.proposed_fifth_km.le(12)
                        & hits.section.eq('rural') & hits.buildings)
    fields = ['priority','atlas_row','vol','powiat_1921','page','row','name','quality','section',
              'pop21','bld','before','after','buildings','index_row','part','page_index','name_index',
              'bld21','edits','powiat','target','reference','shift_km','current_agree',
              'proposed_agree','current_fifth_km','proposed_fifth_km','indexed_district','boundary_m']
    return hits[fields].sort_values(['priority','pop21','atlas_row'],ascending=[False,False,True])


if __name__ == '__main__':
    review().to_csv(OUT.with_name('municipal_sequence.csv'),index=False)
