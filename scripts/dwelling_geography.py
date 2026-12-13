"""Screen unique dwelling pairs against modern names and historical geography."""
import geopandas as gpd
import pandas as pd
from scipy.spatial import cKDTree

from audit_district_matches import ALIASES
from gmina_growth import key, unit_of, voiv_key
from match_settlement_index import ROOT, OUT

DATA = ROOT/'data/processed'


def screen(leads=None):
    if leads is None:
        leads = pd.read_csv(OUT/'dwelling_leads.csv').query('not collision')
    leads = leads.copy()
    leads['nk'] = leads.name_index.map(key)
    leads['vk'] = leads.vol.replace({'cieszynskie':'slaskie'})
    leads['district_key'] = [ALIASES.get((v,u),u) for v,u in zip(leads.vk,leads.unit)]
    places = pd.read_csv(DATA/'wikidata_places.csv')
    places = places[places.types.str.contains('village|town|city|human settlement', na=False)]
    places = places.rename(columns={'unit':'district_key'})
    keys = ['vk','district_key','nk']
    places['namesakes'] = places.groupby(keys).qid.transform('size')
    audit = leads.merge(places[keys+['namesakes','qid','modern','lon','lat']], on=keys, how='left')
    candidates = audit.dropna(subset=['qid']).copy()
    pts = gpd.GeoDataFrame(candidates[['qid']], geometry=gpd.points_from_xy(
        candidates.lon,candidates.lat), crs=4326).to_crs(3035)
    borders = gpd.read_file(DATA/'powiats_1934.gpkg').to_crs(3035)
    joined = gpd.sjoin(pts, borders[['powiat','voiv','geometry']], how='left',predicate='within')
    if not joined.index.is_unique:
        raise ValueError('Overlapping district boundaries')
    candidates['district'] = joined.powiat
    candidates['inside'] = (joined.powiat.map(unit_of).eq(candidates.district_key) &
                            joined.voiv.map(voiv_key).eq(candidates.vk))
    mapped = pd.read_csv(DATA/'localities_1931_downscaled.csv',low_memory=False)
    anchors = mapped[mapped.quality.eq('exact')].drop_duplicates(['x','y'])
    xy = list(zip(pts.geometry.x,pts.geometry.y))
    dist, idx = cKDTree(mapped[['x','y']]).query(xy)
    candidates['gap_m'] = dist.round(1)
    candidates['nearest'] = mapped.name.to_numpy()[idx]
    distances, neighbors = cKDTree(anchors[['x','y']]).query(xy,k=5)
    candidates['fifth_m'] = distances[:,-1].round(1)
    candidates['agree'] = ((anchors.powiat_1921.to_numpy()[neighbors] == candidates.powiat.to_numpy()[:,None]) &
                           (anchors.vol.to_numpy()[neighbors] == candidates.vol.to_numpy()[:,None])).sum(axis=1)
    for col in ['district','inside','gap_m','nearest','fifth_m','agree']:
        audit[col] = candidates[col]
    audit['status'] = 'no exact place'
    for i,r in candidates.iterrows():
        if not r.inside:
            status = 'boundary conflict'
        elif r.namesakes > 1:
            status = 'multiple places'
        elif r.gap_m <= 350:
            status = 'near mapped record'
        elif r.agree < 3 or r.fifth_m > 12000:
            status = 'weak neighbourhood'
        else:
            status = 'review location'
        audit.at[i,'status'] = status
    return audit.drop(columns=['vk','nk'])


if __name__ == '__main__':
    result = screen()
    result.to_csv(OUT/'dwelling_geography.csv',index=False)
    print(result.status.value_counts())
