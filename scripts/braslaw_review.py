"""Reconcile Dzisna municipalities with the later Brasław district and modern names."""
import geopandas as gpd
import numpy as np
import pandas as pd
from pyproj import Transformer
from scipy.spatial import cKDTree

from downscale_localities import REL1921, TOL
from gazetteer_checks import classify
from gmina_growth import key, load_index
from ordered_villages import ROOT, DATA

SEATS = {'Bohiń':'Q20189069', 'Druja':'Q2621918', 'Leonpol':'Q3924843',
         'Miory':'Q266841', 'PFrzebrodzie':'Q3920743', 'Nowy Pohost':'Q11700512',
         'Jody':'Q6459003'}
TEST = {'Brasław':'Q628623','Widze':'Q934318','Słobólka':'Q2616827','Opsa':'Q3646949',
        'Dryświaty':'Q2510855','Plusy':'Q12669708','Rymszany':'Q2068196','Smołwy':'Q8145639'}


def candidates():
    src = pd.read_csv(DATA/'skorowidz1921/wilenskie_geocoded.csv')
    classify(src,REL1921,TOL)
    src = src[src.check.eq('standard') & src.kind.isin(['wies','miasteczko'])].copy()
    src['seat'] = src.gmina.map(SEATS).where(src.powiat.eq('Dzisna'),src.gmina.map(TEST).where(src.powiat.eq('Brasław')))
    src.loc[src.powiat.eq('Dzisna') & src.gmina.eq('(towns)') & src.name.eq('Druja'),'seat'] = SEATS['Druja']
    src['nk'] = src.name.fillna('').map(key)
    src = src[src.seat.notna() & src.nk.str.len().ge(4)]
    w = pd.read_csv(DATA/'wikidata_places.csv').query("unit=='braslawski' and vk=='wilenskie'").copy()
    w['east'],w['north'] = Transformer.from_crs(4326,3035,always_xy=True).transform(w.lon,w.lat)
    fields = ['nk','qid','modern','lat','lon','east','north']
    places = w[fields].drop_duplicates('nk',keep=False)
    seats = w.set_index('qid')
    valid = load_index().query("unit=='braslawski' and vk=='wilenskie' and section=='rural'")
    if set(valid.nk) != set(seats.loc[list(SEATS.values())+list(TEST.values()),'nk']):
        raise ValueError('Check the Brasław municipal list')
    d = src.merge(places,on='nk')
    # The town and village of Koziany are separate returns at a common place.
    d = d[~d.qid.duplicated(keep=False) | (d.qid.eq('Q2626927') & d.gmina.eq('Bohiń'))].copy()
    d['radius_m'] = np.hypot(d.east-d.seat.map(seats.east),d.north-d.seat.map(seats.north))
    d['offset_m'] = np.hypot(d.east-d.x,d.north-d.y)
    d = d[d.radius_m.le(16000)].copy()
    unique = d.drop_duplicates('qid')
    dist,ix = cKDTree(unique[['east','north']]).query(d[['east','north']],k=6)
    d['agree'] = ((unique.seat.to_numpy()[ix[:,1:]]==d.seat.to_numpy()[:,None]) & (dist[:,1:]<=7000)).sum(axis=1)
    d['selected'] = d.qid.eq(d.seat) | ((d.agree>=3)&(d.radius_m<=12000)) | ((d.agree>=4)&(d.radius_m<=15000))
    fixes = pd.read_csv(ROOT/'config/reviewed_gazetteer.csv')
    fixes = fixes[fixes.evidence.str.startswith('Provisional Brasław review.')]
    keys = ['page','row','qid']
    d['adopted'] = d.set_index(keys).index.isin(fixes.set_index(keys).index)
    if d.adopted.sum() != len(fixes):
        raise ValueError('A reviewed Brasław row no longer matches the source')
    old = d[d.quality.isin(['exact','good','fuzzy'])]
    points = gpd.GeoDataFrame(old[keys],geometry=gpd.points_from_xy(old.x,old.y),crs=3035)
    borders = gpd.read_file(DATA/'powiats_1934.gpkg').to_crs(3035)
    districts = gpd.sjoin(points,borders[['powiat','geometry']],predicate='within')
    d['previous_district'] = districts.loc[~districts.index.duplicated(keep=False),'powiat']
    return d[['powiat','gmina','page','row','kind','name','pop','quality','gn_name','qid','modern',
              'lat','lon','seat','radius_m','agree','offset_m','selected','adopted','previous_district']].sort_values(['page','row'])


def balances():
    """Track 1921 source groups without assuming that municipal boundaries stayed fixed."""
    cols = ['vol','powiat_1921','powiat','gmina','pop21','name']
    loc = pd.read_csv(DATA/'localities_1931_downscaled.csv',usecols=cols)
    queue = pd.read_csv(ROOT/'outputs/coverage/geocoding_queue.csv')
    review = pd.read_csv(ROOT/'outputs/coverage/ocr_review.csv')
    sets = []
    for frame, county in [(loc,'powiat_1921'),(queue,'powiat'),(review,'powiat')]:
        f = frame[frame.vol.eq('wilenskie')].copy()
        f['origin'] = f[county]
        f['source'] = f.gmina
        f.loc[f.origin.eq('Dzisna') & f.gmina.eq('(towns)') & f.name.eq('Druja'),'source'] = 'Druja'
        sets.append(f.groupby(['origin','source']))
    mapped, pending, rejected = sets
    seats = pd.read_csv(DATA/'wikidata_places.csv').set_index('qid')
    index = load_index().query("unit=='braslawski' and vk=='wilenskie' and section=='rural'").set_index('nk')
    rows = []
    for county, group in [('Dzisna',SEATS),('Brasław',TEST)]:
        for label,qid in group.items():
            r = index.loc[seats.at[qid,'nk']]
            pair = county,label
            points = mapped.get_group(pair)
            inside = points.powiat.eq('BRASŁAWSKI')
            missing = pending['pop'].sum().get(pair,0)
            rows.append(dict(origin=county,source=label,municipality=r['name'],index_page=r.page,
                index21=r.pop21,index31=r.pop31,inside21=points.loc[inside,'pop21'].sum(),
                elsewhere21=points.loc[~inside,'pop21'].sum(),pending21=missing,
                pending_rows=pending.size().get(pair,0),review_rows=rejected.size().get(pair,0),
                residual21=r.pop21-points.pop21.sum()-missing))
    return pd.DataFrame(rows)


if __name__ == '__main__':
    candidates().round({'radius_m':1,'offset_m':1}).to_csv(ROOT/'outputs/coverage/braslaw_review.csv',index=False)
    balances().to_csv(ROOT/'outputs/coverage/braslaw_municipalities.csv',index=False)
