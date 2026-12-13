"""Find villages among geocoded neighbours without using fitted populations."""
from pathlib import Path
import numpy as np
import pandas as pd
import geopandas as gpd
from scipy.spatial import cKDTree
from gmina_growth import key
from downscale_localities import GOODQ, GMINA_LAND, load_localities

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT/'data/processed'
GROUP = ['vol','powiat','gmina']


def match(targets, known, ref, *, id_col="qid", village_only=True):
    anchor = known[known.quality.isin(['exact','good','reviewed'])].drop_duplicates(['x','y'])
    centre = anchor.groupby(GROUP).agg(cx=('x','median'),cy=('y','median'),n=('x','size'))
    centre = centre[centre.n >= 4]
    cand = targets.merge(centre.reset_index(),on=GROUP).merge(ref,on='nk')
    cand['radius_m'] = np.hypot(cand.x-cand.cx,cand.y-cand.cy)
    cand = cand[cand.radius_m < 25000].drop_duplicates(['vol','page','row'],keep=False)
    cand = cand[cand.radius_m <= 12000]
    if village_only:
        cand = cand[cand.types.str.contains('village',na=False)]
    cand = cand[~cand.district.isin(GMINA_LAND)].drop_duplicates(id_col,keep=False).copy()
    cand['gap_m'] = cKDTree(known[['x','y']]).query(cand[['x','y']])[0]
    cand = cand[cand.gap_m > 350].copy()
    dist, idx = cKDTree(anchor[['x','y']]).query(cand[['x','y']], k=3)
    for i in range(3):
        near = anchor.iloc[idx[:,i]].reset_index(drop=True)
        same = (near[GROUP].values == cand[GROUP].values).all(axis=1)
        same &= near.district.values == cand.district.values
        cand['agree'+str(i)] = same
    cand['third_m'] = dist[:,2]
    return cand[cand.agree0 & cand.agree1 & cand.agree2 & (cand.third_m <= 7000)].copy()


def main():
    allrows = pd.concat(load_localities(neighbours=False, building_matches=False)[0],ignore_index=True)
    allrows['nk'] = allrows.name.fillna('').map(key)
    valid = allrows.quality.isin(GOODQ) & allrows.x.notna() & allrows.y.notna()
    known = allrows.loc[valid,GROUP+['x','y','quality']].copy()
    boundaries = gpd.read_file(DATA/'powiats_1934.gpkg').to_crs(3035).rename(columns={'powiat':'district'})
    points = gpd.GeoDataFrame(known,geometry=gpd.points_from_xy(known.x,known.y),crs=3035)
    known = gpd.sjoin(points,boundaries[['district','geometry']],how='left',predicate='within')
    ref = pd.read_csv(DATA/'wikidata_places.csv').rename(columns={'powiat':'district'})
    pts = gpd.GeoSeries(gpd.points_from_xy(ref.lon,ref.lat),crs=4326).to_crs(3035)
    ref['x'],ref['y'] = pts.x,pts.y
    unique = ~allrows.duplicated(GROUP+['nk'],keep=False)
    villages = allrows[unique & allrows.gmina.str.fullmatch(r'[^().0-9]+',na=False) & allrows.kind.eq('wies') & allrows.nk.str.len().ge(5)]
    cols = GROUP+['page','row','name','pop','quality','nk']
    hold = villages[villages.quality.eq('exact') & (villages.index % 5 == 0)]
    results = match(hold[cols],known.drop(index=hold.index),ref)
    actual = hold[cols+['x','y']].merge(results,on=cols,suffixes=('_actual',''),validate='1:1')
    actual['offset_m'] = np.hypot(actual.x_actual-actual.x,actual.y_actual-actual.y)
    print(actual.offset_m.describe(),(actual.offset_m <= 1000).sum())
    actual[cols+['qid','modern','x_actual','y_actual','x','y','offset_m','third_m']].sort_values('offset_m',ascending=False).round(1).to_csv(ROOT/'outputs/validation/neighbour_offsets.csv',index=False)
    pending = villages[~valid.loc[villages.index]]
    fixes = match(pending[cols],known,ref).rename(columns={'quality':'previous'})
    fixes['source_name'] = fixes.name
    fixes['quality'] = 'neighbour match'
    print(fixes.groupby('vol')['pop'].agg(['count','sum']))
    fields = GROUP+['page','row','source_name','name','pop','previous','quality','unit','district',
                    'qid','modern','lat','lon','radius_m','gap_m','third_m']
    fixes[fields].to_csv(ROOT/'config/neighbour_coordinates.csv',index=False)


if __name__ == '__main__':
    main()
