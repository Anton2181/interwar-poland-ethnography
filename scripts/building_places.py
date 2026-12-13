"""Recover damaged village labels from two 1921 counts and nearby geography."""
from pathlib import Path
import pandas as pd
import geopandas as gpd
from scipy.spatial import cKDTree
from rapidfuzz.fuzz import ratio
from gmina_growth import load_index, section_of, key
from downscale_localities import load_localities, GOODQ, GMINA_LAND

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT/'data/processed'


def matches(holdout=False):
    d = pd.concat(load_localities(building_matches=False)[0],ignore_index=True)
    good = d.quality.isin(GOODQ) & d.x.notna() & d.y.notna()
    target = (d.quality.eq('exact') & good & (d.index % 5 == 0)) if holdout else ~good
    known = d[good & ~target]
    pts = gpd.GeoDataFrame(known[['vol','powiat']],geometry=gpd.points_from_xy(known.x,known.y),crs=3035)
    borders = gpd.read_file(DATA/'powiats_1934.gpkg').to_crs(3035)
    labels = gpd.sjoin(pts,borders[['powiat','geometry']].rename(columns={'powiat':'district'}),predicate='within')
    counts = labels.groupby(['vol','powiat','district']).size().rename('n').reset_index()
    home = counts[(counts.n>=5) & (counts.n > counts.groupby(['vol','powiat']).n.transform('sum')*.5)]
    a = d[d.gmina.str.match(r'^I{1,3}\. ',na=False) & (d.bld>=10) & (d['pop']>=100)].copy()
    a['section'] = section_of(a)[0]
    keys = ['vol','pop','bld']
    a = a.drop_duplicates(keys,keep=False)
    a = a[target.loc[a.index]].merge(home,on=['vol','powiat'])
    idx = load_index().rename(columns={'vk':'vol','bld21':'bld','pop21':'pop','name':'index_name'})
    idx = idx.drop_duplicates(keys,keep=False)
    a = a.merge(idx[keys+['section','unit','index_name','nk','page','part']],on=keys+['section'],suffixes=('','_index'))
    ref = pd.read_csv(DATA/'wikidata_places.csv').rename(columns={'vk':'vol','powiat':'district'})
    match = ['vol','unit','nk']
    a = a.drop(columns='qid').merge(ref.drop_duplicates(match,keep=False)[match+['district','qid','modern','lon','lat','types']],on=match+['district'])
    a = a[~a.district.isin(GMINA_LAND) & ~a.qid.isin(known.qid)].drop_duplicates('qid',keep=False).copy()
    xy = gpd.GeoSeries(gpd.points_from_xy(a.lon,a.lat),crs=4326).to_crs(3035)
    a['gap_m'] = cKDTree(known[['x','y']]).query(list(zip(xy.x,xy.y)))[0]
    if holdout:
        a['offset_m'] = ((a.x-xy.x.to_numpy())**2+(a.y-xy.y.to_numpy())**2)**.5
    a['similarity'] = [max(ratio(key(s),r.nk) for s in (r.name,r.label_ocr)) for r in a.itertuples()]
    a = a[(a.similarity>=60) & (a.gap_m>300) & a.types.str.contains('village|town|city|human settlement')].copy()
    a = a.rename(columns={'quality':'previous','name':'source_name'})
    a['quality'] = a.section.map({'manor':'estate proxy','towns':'building match','rural':'building match'})
    a['name'] = a.index_name
    fields = ['vol','powiat','page','row','source_name','label_ocr','name','pop','bld','previous','quality',
              'section','part','page_index','unit','district','qid','modern','lat','lon','gap_m','similarity']
    if holdout:
        fields.append('offset_m')
    return a[fields].sort_values(['vol','page','row'])


if __name__ == '__main__':
    a = matches()
    print(a.groupby('quality')['pop'].agg(['sum','size']))
    a.to_csv(ROOT/'config/building_coordinates.csv',index=False)
    test = matches(holdout=True)
    test.sort_values('offset_m',ascending=False).to_csv(ROOT/'outputs/validation/building_offsets.csv',index=False)
