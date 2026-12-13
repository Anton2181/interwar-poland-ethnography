"""Reference layers for the Wilno gap. Never add these to model totals."""
from pathlib import Path
import json
import tarfile
import hashlib
import sys
import geopandas as gpd
import pandas as pd
from wikidata_places import SHA256

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'data/processed'
DISTRICTS = ['OSZMIAŃSKI', 'ŚWIĘCIAŃSKI', 'WILEŃSKO-TROCKI', 'WILNO (MIASTO)']
OUT = ROOT / 'outputs/coverage'


def aliases(folder):
    names = []
    for country in ('belarus','lithuania'):
        path = folder / (country + '.tgz')
        if hashlib.sha256(path.read_bytes()).hexdigest() != SHA256[country]:
            raise ValueError(country)
        with tarfile.open(path) as archive:
            cities = json.load(archive.extractfile('package/data.json'))['cities']
        for c in cities:
            names.append([c['wikidataId'], c['name'], *[c['translations'].get(k) for k in ('lt','be','pl')]])
    return pd.DataFrame(names, columns=['qid','primary_name','lt','be','pl'])


def link_places(records, places):
    """Suggest modern name links without changing any record's geometry."""
    from gmina_growth import key
    import numpy as np
    names = places.melt(id_vars=['qid','powiat','x','y'],
                        value_vars=['modern','primary_name','pl','lt','be'],
                        value_name='alias').dropna(subset=['alias'])
    names['token'] = names.alias.map(key)
    names = names.drop_duplicates(['qid','token'])
    records = records.reset_index(drop=True).copy()
    query = records[['name','x','y','powiat']].copy()
    query['token'] = query.name.fillna('').map(key)
    query['idx'] = query.index
    pairs = query[query.token.str.len() >= 4].merge(names,on='token',suffixes=('','_ref'))
    pairs['offset_m'] = np.hypot(pairs.x-pairs.x_ref,pairs.y-pairs.y_ref)
    nearby = pairs[pairs.offset_m <= 5000]
    unique = nearby.drop_duplicates('idx',keep=False)
    links = unique[(unique.offset_m <= 2000) & (unique.powiat == unique.powiat_ref)].set_index('idx')
    records['candidate_id'] = links.qid
    records['match_basis'] = 'historical name'
    records.loc[records.candidate_id.isna(),'match_basis'] = None
    if 'geonames_name' in records:
        # A modern seat alias may bridge a change of spelling but cannot
        # resolve two nearby places with the same historical name.
        alternate = query[~query.idx.isin(nearby.idx)].copy()
        alternate['token'] = records.loc[alternate.index,'geonames_name'].fillna('').map(key)
        other = alternate[alternate.token.str.len() >= 4].merge(names,on='token',suffixes=('','_ref'))
        other['offset_m'] = np.hypot(other.x-other.x_ref,other.y-other.y_ref)
        other = other[other.offset_m <= 5000].drop_duplicates('idx',keep=False)
        extra = other[(other.offset_m <= 1000) & (other.powiat == other.powiat_ref)].set_index('idx')
        records.loc[extra.index,'match_basis'] = 'modern seat name'
        links = pd.concat([links, extra])
        records['candidate_id'] = links.qid
    records['matched_alias'] = links.alias
    records['offset_m'] = links.offset_m.round(1)
    records['link_status'] = 'no nearby name'
    records.loc[nearby.idx.unique(),'link_status'] = 'review distance or district'
    records.loc[nearby.loc[nearby.idx.duplicated(False),'idx'].unique(),'link_status'] = 'ambiguous'
    records.loc[links.index,'link_status'] = 'candidate'
    return records


def build(folder=None):
    from downscale_localities import load_localities, GOODQ
    seats = pd.read_csv(ROOT / 'config/gmina_seats_wilno.csv')
    index = pd.read_csv(DATA / 'gmin1931/gminy_cz1.csv')
    index = index[index.unit.isin(seats.unit)]
    seats = seats.merge(index, on=['unit','section','name'], how='outer', validate='1:1')
    if seats[['lat','lon','pop31']].isna().any().any():
        raise ValueError('Unmatched Wilno municipality')
    seats['powiat'] = seats.unit.map(dict(zip(['oszmianski','swiecianski','wilenskotrocki'], DISTRICTS)))
    pts = gpd.GeoSeries(gpd.points_from_xy(seats.lon, seats.lat), crs=4326).to_crs(3035)
    seats['x'], seats['y'] = pts.x.round(1), pts.y.round(1)
    places = pd.read_csv(DATA / 'wikidata_places.csv')
    places = places[places.powiat.isin(DISTRICTS)].copy()
    file = DATA / 'wilno_names.csv'
    if folder:
        names = aliases(folder)
        names[names.qid.isin(places.qid)].to_csv(file, index=False)
    places = places.merge(pd.read_csv(file), on='qid', how='left', validate='1:1')
    if places.primary_name.isna().any():
        raise ValueError('Missing reference names')
    pts = gpd.GeoSeries(gpd.points_from_xy(places.lon, places.lat), crs=4326).to_crs(3035)
    places['x'], places['y'] = pts.x.round(1), pts.y.round(1)
    places.to_csv(OUT / 'wilno_reference.csv', index=False)
    pw = gpd.read_file(DATA / 'powiats_1934.gpkg').to_crs(3035)
    pw = pw[pw.powiat.isin(DISTRICTS)][['powiat','geometry']]
    rows = pd.concat(load_localities()[0], ignore_index=True)
    rows = rows[rows.quality.isin(GOODQ)].drop(columns='powiat_1921',errors='ignore').rename(columns={'powiat':'powiat_1921','pop':'pop21'})
    pts = gpd.GeoDataFrame(rows, geometry=gpd.points_from_xy(rows.x, rows.y), crs=3035)
    leads = gpd.sjoin(pts, pw, predicate='within')
    columns = ['vol','page','row','powiat_1921','gmina','name','pop21','quality','x','y','powiat']
    seats = link_places(seats, places)
    leads = link_places(leads[columns], places)
    seats.to_csv(OUT / 'wilno_municipalities.csv', index=False)
    leads.to_csv(OUT / 'wilno_1921_review.csv', index=False)
    print(len(places), len(leads))


if __name__ == '__main__':
    build(Path(sys.argv[1]) if len(sys.argv)>1 else None)
