"""Recover village names from OCR and nearby settlements. Run before freezing fixes."""
import geopandas as gpd
import numpy as np
import pandas as pd
from rapidfuzz.distance import Levenshtein
from scipy.spatial import cKDTree

from downscale_localities import GOODQ, GMINA_LAND, load_localities
from gmina_growth import key
from neighbour_places import DATA, GROUP, ROOT


def references():
    ref = pd.read_csv(DATA/'wikidata_places.csv').rename(columns={'powiat':'district'})
    ref = ref[ref.types.str.contains('village',na=False) & ref.nk.notna()
              & ~ref.district.isin(GMINA_LAND)].reset_index(drop=True)
    pts = gpd.GeoSeries(gpd.points_from_xy(ref.lon,ref.lat),crs=4326).to_crs(3035)
    ref['x'],ref['y'] = pts.x,pts.y
    return ref


def candidates(targets, known, ref, id_col='qid'):
    anchor = known[known.quality.isin(['exact','good','reviewed'])].drop_duplicates(['x','y'])
    occupied = known.loc[known.kind.eq('wies'),GROUP+['name']].copy()
    occupied['nk'] = occupied.name.fillna('').map(key)
    centre = anchor.groupby(GROUP).agg(cx=('x','median'),cy=('y','median'),n=('x','size'))
    search = targets.merge(centre[centre.n>=4].reset_index(),on=GROUP)
    tree = cKDTree(ref[['x','y']])
    names = ref.nk.to_numpy()
    records = []
    for row in search.itertuples(index=False):
        labels = {key(str(s)) for s in (row.name,row.label_ocr) if pd.notna(s)}
        labels = {s for s in labels if len(s)>=5}
        if not labels:
            continue
        nearby = tree.query_ball_point([row.cx,row.cy],20000)
        hits = [(j,min(Levenshtein.distance(s,names[j],score_cutoff=1) for s in labels))
                for j in nearby]
        hits = [(j,e) for j,e in hits if e<=1]
        if len(hits)!=1:
            continue
        j,edits = hits[0]
        if edits and len(names[j])<6:
            continue
        records.append(dict(**row._asdict(),**ref.iloc[j].to_dict(),edits=edits))
    a = pd.DataFrame(records).drop_duplicates(id_col,keep=False).copy()
    a = a.merge(occupied[GROUP+['nk']].drop_duplicates(),on=GROUP+['nk'],how='left',indicator=True)
    a = a[a._merge.eq('left_only')].drop(columns='_merge')
    a['radius_m'] = np.hypot(a.x-a.cx,a.y-a.cy)
    a['gap_m'] = cKDTree(known[['x','y']]).query(a[['x','y']])[0]
    dist,ix = cKDTree(anchor[['x','y']]).query(a[['x','y']],k=5)
    fields = GROUP+['district']
    a['agree'] = sum((anchor.iloc[ix[:,j]][fields].values==a[fields].values).all(axis=1).astype(int)
                     for j in range(5))
    a['third_m'] = dist[:,2]
    return a[(a.gap_m>350)&(a.radius_m<11000)&(a.agree>=3+a.edits)&(a.third_m<7000)].copy()


def main():
    d = pd.concat(load_localities(ocr_villages=False)[0],ignore_index=True)
    located = d.quality.isin(GOODQ) & d.x.notna() & d.y.notna()
    fields = GROUP+['page','row','name','label_ocr','pop','quality']
    known = d.loc[located, GROUP+['quality','x','y','kind','name']]
    borders = gpd.read_file(DATA/'powiats_1934.gpkg').to_crs(3035).rename(columns={'powiat':'district'})
    points = gpd.GeoDataFrame(known,geometry=gpd.points_from_xy(known.x,known.y),crs=3035)
    known = gpd.sjoin(points,borders[['district','geometry']],how='left',predicate='within')
    village = d.kind.eq('wies') & d.gmina.str.fullmatch(r'[^().0-9]+',na=False)
    ref = references()
    held = d.loc[village & d.quality.eq('exact') & located & (d.index%5==0)]
    masked = held[fields].copy()
    masked['name'] = masked.name.map(key).str.slice(1)
    masked['label_ocr'] = ''
    training = known.drop(index=held.index)
    trial = pd.concat([candidates(held[fields],training,ref).assign(experiment='unchanged'),
                       candidates(masked,training,ref).assign(experiment='first letter removed')])
    trial = trial.merge(held[['vol','page','row','x','y','name']],on=['vol','page','row'],
                        suffixes=('','_actual'),validate='m:1')
    trial['offset_m'] = np.hypot(trial.x-trial.x_actual,trial.y-trial.y_actual)
    print(len(held),len(trial),trial.offset_m.describe(),(trial.offset_m>2000).sum())
    trial.sort_values('offset_m',ascending=False).to_csv(ROOT/'outputs/validation/ocr_village_offsets.csv',index=False)
    result = candidates(d.loc[village & ~located,fields],known,ref)
    result = result.rename(columns={'quality':'previous','name':'source_name'})
    result['quality'] = 'OCR village'
    result['name'] = result.modern
    print(result.groupby('edits')['pop'].agg(['size','sum']))
    result.sort_values(['vol','page','row']).to_csv(ROOT/'config/ocr_villages.csv',index=False)


if __name__ == '__main__':
    main()
