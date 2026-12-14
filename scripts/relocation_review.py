"""Find misplaced municipal records using independent dwelling and population pairs."""
from collections import Counter

import geopandas as gpd
import pandas as pd
from scipy.spatial import cKDTree

from audit_district_matches import ALIASES, classify
from gmina_growth import key, load_index, unit_of, voiv_key
from match_settlement_index import dwelling_leads, OUT, ROOT

DATA = ROOT/'data/processed'


def review():
    mapped = pd.read_csv(DATA/'localities_1931_downscaled.csv',
                         usecols=['vol','powiat_1921','powiat','gmina','name','kind','pop21','quality','x','y'])
    mapped['record'] = mapped.index + 1
    positions = cKDTree(mapped[["x","y"]])
    anchors = mapped[mapped.quality.eq("exact")].drop_duplicates(["x","y"]).reset_index(drop=True)
    mapped = mapped[mapped.quality.isin(['good','fuzzy','exact']) &
                    mapped.gmina.str.match(r'^I{1,3}\.\s', na=False)].rename(
        columns={'powiat':'district','powiat_1921':'powiat','pop21':'pop'})
    keys = ['vol','powiat','gmina','name','pop','quality']
    source = pd.concat([pd.read_csv(DATA/'skorowidz1921'/f'{v}_geocoded.csv',
                        usecols=keys[1:]+['page','row','label_ocr']).assign(vol=v)
                        for v in mapped.vol.unique()])
    rows = mapped.drop_duplicates(keys,keep=False).merge(
        source.drop_duplicates(keys,keep=False), on=keys, validate='1:1')
    leads = dwelling_leads(rows,load_index()).query('not collision')
    hits = leads.merge(rows[['vol','page','row','name','quality','record','district','x','y']],
                       on=['vol','page','row'], validate='1:1')
    hits['vk'] = hits.vol.replace({'cieszynskie':'slaskie'})
    hits['target'] = [ALIASES.get((v,u),u) for v,u in zip(hits.vk,hits.unit)]
    hits = hits[hits.target.ne(hits.district.map(unit_of))].copy()
    districts = gpd.read_file(DATA/'powiats_1934.gpkg').to_crs(3035)
    keys = list(zip(districts.voiv.map(voiv_key), districts.powiat.map(unit_of)))
    counts = Counter(keys)
    polygons = {k: geom for k, geom in zip(keys, districts.geometry) if counts[k] == 1}
    hits['mapped_unit'] = hits.district.map(unit_of)
    hits['voiv'] = hits.district.map(districts.set_index('powiat').voiv)
    checks = [classify(r, polygons) for r in hits.itertuples()]
    hits['boundary_check'] = [reason for reason, _ in checks]
    hits['boundary_km'] = pd.Series([distance for _,distance in checks],
                                    index=hits.index,dtype=float).round(2)
    hits['nk'] = hits.name_index.map(key)
    hits['name_agrees'] = hits.nk.eq(hits.name.map(key))
    places = pd.read_csv(DATA/'wikidata_places.csv').rename(columns={'unit':'target'})
    places = places[places.types.str.contains('village|town|city|human settlement',na=False)]
    join = ['vk','target','nk']
    ref = places.drop_duplicates(join,keep=False)
    hits = hits.merge(ref[join+['qid','modern','lat','lon']],on=join,how='left',validate='m:1')
    coords = gpd.GeoSeries(gpd.points_from_xy(hits.lon,hits.lat),crs=4326).to_crs(3035)
    hits['shift_km'] = (((coords.x-hits.x)**2+(coords.y-hits.y)**2)**.5/1000).round(2)
    available = hits.qid.notna()
    xy = list(zip(coords.x[available],coords.y[available]))
    if xy:
        hits.loc[available,"gap_m"] = positions.query(xy)[0].round(1)
        distance, neighbours = cKDTree(anchors[['x','y']]).query(xy,k=5)
        hits.loc[available,'nearest_m'] = distance[:,0].round(1)
        hits.loc[available,'fifth_m'] = distance[:,4].round(1)
        hits.loc[available,'agree'] = [
            ((anchors.iloc[idx].powiat_1921 == r.powiat) & (anchors.iloc[idx].vol == r.vol)).sum()
            for r,idx in zip(hits[available].itertuples(),neighbours)]
    return hits.drop(columns=['collision','queue_rows','index_rows','x','y','vk','nk','voiv','mapped_unit']).sort_values(
        ['pop','record'],ascending=[False,True])


if __name__ == '__main__':
    review().to_csv(OUT/'relocation_review.csv',index=False)
