"""Locate historical villages using the 2026 Polish register. See docs/PRNG.md."""
import hashlib
import json
from pathlib import Path
import sys
import geopandas as gpd
import numpy as np
import pandas as pd
from downscale_localities import GMINA_LAND
from neighbour_places import GROUP, ROOT, DATA, GOODQ, key, load_localities, match

FILES = {
    'places-poland': 'c9c2ece1c88e48def9a2364ad3164b0740485acef67832a47b44e2105a9badcd',
    'places-poland-parts': 'fa4de8a586435b2272dcdd7c4104da5738a485977cde77cdcf3cce339c0518c3',
}


def register(directory, boundaries):
    frames = []
    for stem, digest in FILES.items():
        raw = (directory / (stem + '.js')).read_bytes()
        if hashlib.sha256(raw).hexdigest() != digest:
            raise ValueError(f'Unexpected snapshot {stem}')
        frame = pd.DataFrame(json.loads('[' + raw.decode().split(' = [', 1)[1].strip().rstrip(';')))
        frame['record'] = stem + ':' + frame.index.astype(str)
        frames.append(frame)
    ref = pd.concat(frames, ignore_index=True).rename(columns={'name':'modern'})
    ref['nk'] = ref.modern.map(key)
    points = gpd.GeoDataFrame(ref, geometry=gpd.points_from_xy(ref.lon, ref.lat), crs=4326).to_crs(3035)
    joined = gpd.sjoin(points, boundaries[['district','geometry']], how='left', predicate='within')
    # Preserve geometry alignment even when overlapping polygons expand the join.
    joined = joined.drop_duplicates('record', keep=False).copy()
    joined['x'], joined['y'] = joined.geometry.x, joined.geometry.y
    return joined


def relocations(villages, known, ref, cols, reserved):
    """Recheck distant namesakes using the pre-PRNG coordinate baseline."""
    centre = known[known.quality.isin(['exact','good','reviewed'])].drop_duplicates(['x','y']).groupby(GROUP)[['x','y']].median().reset_index()
    centre = villages[GROUP].merge(centre,on=GROUP,how='left').set_axis(villages.index)
    dist = np.hypot(villages.x-centre.x,villages.y-centre.y)
    hold = villages[villages.quality.isin(['exact','good','fuzzy','core_name'])].loc[dist>15000]
    results = match(hold[cols],known.drop(index=hold.index,errors="ignore"),ref,id_col="record",village_only=False)
    actual = hold[cols+['x','y','gn_name']].merge(results,on=cols,suffixes=('_actual',''),validate='1:1')
    actual['offset_m'] = np.hypot(actual.x_actual-actual.x,actual.y_actual-actual.y)
    wiki=pd.read_csv(DATA/'wikidata_places.csv')
    pts=gpd.GeoSeries(gpd.points_from_xy(wiki.lon,wiki.lat),crs=4326).to_crs(3035)
    wiki['wx'],wiki['wy']=pts.x,pts.y
    joined=actual.merge(wiki[['nk','wx','wy','qid']],on='nk',how='left')
    joined['wiki_m']=np.hypot(joined.x-joined.wx,joined.y-joined.wy)
    review = joined.sort_values('wiki_m').drop_duplicates('record').copy()
    review['old_radius_m'] = np.hypot(review.x_actual-review.cx,review.y_actual-review.cy)
    review['accepted'] = (
        (review.offset_m > 15000) & (review.old_radius_m > 15000)
        & (review.wiki_m <= 500) & (review.radius_m <= 7000)
        & (review.n >= 8) & ~review.record.isin(reserved)
    )
    review = review.rename(columns={'quality':'previous','qid':'support_qid'})
    review['source_name'] = review.name
    review['quality'] = 'PRNG relocation'
    fields = GROUP + ['page','row','source_name','name','kind','pop','previous','quality',
                      'district','record','type','modern','lat','lon','radius_m','gap_m',
                      'third_m','gn_name','x_actual','y_actual','old_radius_m','n',
                      'offset_m','support_qid','wiki_m','accepted']
    review[fields].sort_values('offset_m',ascending=False).to_csv(
        ROOT/'config/prng_relocations.csv',index=False)


def index_places(rows, valid, known, ref, reserved, holdout=False):
    """Match independent municipalities, estates and towns by the historical index."""
    from gmina_growth import load_index, section_of, unit_of
    from rapidfuzz.fuzz import ratio
    from scipy.spatial import cKDTree

    target = valid & rows.quality.eq('exact') & (rows.index % 5 == 0) if holdout else ~valid
    anchor = known[~known.index.isin(rows.index[target])].drop_duplicates(['x','y'])
    eligible = rows.gmina.str.match(r'^I{1,3}\. |^\(towns\)',na=False)
    cols = GROUP+['page','row','name','kind','pop','bld','quality','x','y']
    src = rows.loc[eligible,cols].rename(columns={'name':'source_name','quality':'previous',
                                                 'x':'old_x','y':'old_y'}).copy()
    src['section'] = section_of(rows.loc[eligible])[0]
    idx = load_index().rename(columns={'vk':'vol','pop21':'pop','name':'index_name','page':'index_page'})
    idx = idx[['vol','pop','section','index_name','nk','part','index_page','bld21','unit']]
    geo = ref[ref.district.notna()].copy()
    geo['unit'] = geo.district.map(unit_of)
    # Dobrzyń nad Drwęcą and Golub were separate towns on opposite banks.
    geo.loc[geo.record.eq('places-poland-parts:31504'),'nk'] = key('Dobrzyń nad Drwęcą')
    geo = geo[~geo.district.isin(GMINA_LAND)]
    keys = ['vol','section','pop']
    candidates = src.loc[target.loc[src.index]].merge(idx,on=keys)
    candidates['similarity'] = [ratio(key(s),k) for s,k in zip(candidates.source_name,candidates.nk)]
    a = candidates[(candidates.similarity.eq(100) |
                    (candidates.bld.eq(candidates.bld21) & candidates.bld.ge(5) &
                     candidates.similarity.ge(60))) & candidates.nk.str.len().ge(4)]
    a = a.drop_duplicates(['vol','page','row'],keep=False)
    a = a.merge(geo.drop_duplicates(['unit','nk'],keep=False),on=['unit','nk'])
    a = a.drop_duplicates('record',keep=False)
    a = a[~a.record.isin(reserved)].copy()
    distances, neighbours = cKDTree(anchor[['x','y']]).query(a[['x','y']],k=5)
    a['agree'] = 0
    for i in range(5):
        nearby = anchor.iloc[neighbours[:,i]]
        a['agree'] += (nearby[['vol','powiat','district']].values ==
                       a[['vol','powiat','district']].values).all(axis=1).astype(int)
    a['gap_m'], a['fifth_m'] = distances[:,0], distances[:,4]
    # The town sits on a former boundary. Both national returns agree on its identity.
    exception = (a.record.eq('places-poland-parts:31504') & a.section.eq('towns') &
                 a['pop'].eq(4085) & a.bld.eq(360) & a.bld21.eq(360) & a.district.eq('RYPIŃSKI'))
    a = a[exception | (a.agree.ge(3) & a.fifth_m.le(14000) & a.gap_m.gt(300))].copy()
    a['name'] = a.modern
    a.loc[a.section.eq('towns'),'name'] = a.index_name
    a['quality'] = np.where(a.section.eq('manor'),'PRNG estate proxy','PRNG index')
    if holdout:
        a['offset_m'] = np.hypot(a.x-a.old_x,a.y-a.old_y)
    return a


def main():
    allrows = pd.concat(load_localities(prng=False)[0],ignore_index=True)
    allrows['nk'] = allrows.name.fillna('').map(key)
    valid = allrows.quality.isin(GOODQ) & allrows.x.notna() & allrows.y.notna()
    known = allrows.loc[valid,GROUP+['x','y','quality']].copy()
    boundaries = gpd.read_file(DATA/'powiats_1934.gpkg').to_crs(3035).rename(columns={'powiat':'district'})
    points = gpd.GeoDataFrame(known,geometry=gpd.points_from_xy(known.x,known.y),crs=3035)
    known = gpd.sjoin(points,boundaries[['district','geometry']],how='left',predicate='within')
    known = known[~known.index.duplicated(keep=False)]
    ref = register(Path(sys.argv[1]), boundaries)
    ref = ref.drop(columns=['geometry','index_right'])
    unique = ~allrows.duplicated(GROUP+['nk'],keep=False)
    villages = allrows[unique & allrows.gmina.str.fullmatch(r'[^().0-9]+',na=False) & allrows.kind.isin(['wies','kolonja','osada']) & allrows.nk.str.len().ge(5)]
    cols = GROUP+['page','row','name','pop','quality','nk','kind']
    hold = villages[villages.quality.eq('exact') & (villages.index % 5 == 0)]
    results = match(hold[cols],known.drop(index=hold.index,errors="ignore"),ref,id_col="record",village_only=False)
    actual = hold[cols+['x','y']].merge(results,on=cols,suffixes=('_actual',''),validate='1:1')
    actual['offset_m'] = np.hypot(actual.x_actual-actual.x,actual.y_actual-actual.y)
    print(actual.offset_m.describe(),(actual.offset_m <= 1000).sum())
    actual[cols+['record','type','modern','x_actual','y_actual','x','y','offset_m','third_m']].sort_values('offset_m',ascending=False).round(1).to_csv(ROOT/'outputs/validation/prng_offsets.csv',index=False)
    pending = villages[~valid.loc[villages.index]]
    fixes = match(pending[cols],known,ref,id_col="record",village_only=False).rename(columns={'quality':'previous'})
    # Incorporated places selected by hand. Keep the original OCR in source_name.
    reviewed = []
    for page, row, idx, label in [
        ('p-015',76,19653,'Kromołów'),
        ('p-016',13,38362,'Łagisza-Glinice'),
        ('p-018',10,49910,'Gołonóg-Laski'),
        ('p-018',9,43663,'Gołonóg-Krasowa'),
    ]:
        source, = allrows.loc[(~valid) & allrows.powiat.eq('Będzin') &
                              allrows.page.eq(page) & allrows.row.eq(row),cols].to_dict('records')
        place, = ref.loc[ref.record.eq(f'places-poland-parts:{idx}')].to_dict('records')
        assert label.endswith(place['modern'])
        reviewed.append(dict(source, previous=source['quality'], corrected=label,
                             **{k:place[k] for k in ['district','record','type','modern','lat','lon']}))
    # Former settlement of Irena, now part of Dęblin, and Solec on the Vistula.
    for county, page, row, record, label, district in [
        ('Puławy','p-100',5,'places-poland-parts:3912','Irena','PUŁAWSKI'),
        ('Iłża','p-037',12,'places-poland:32664','Solec nad Wisłą','IŁŻECKI'),
    ]:
        source, = allrows.loc[(~valid) & allrows.powiat.eq(county) &
                              allrows.page.eq(page) & allrows.row.eq(row),cols].to_dict('records')
        place, = ref.loc[ref.record.eq(record)].to_dict('records')
        if place['modern'] != label or place['district'] != district:
            raise ValueError(f'Check {record} for {label}')
        reviewed.append(dict(source, previous=source['quality'], corrected=label,
                             **{k:place[k] for k in ['district','record','type','modern','lat','lon']}))
    # Warsaw county. Pin each source row and confirm its modern administrative footprint.
    for page, row, record, label in [
        ('p-199',20,'places-poland-parts:35772','Łapigrosz'),
        ('p-201',7,'places-poland-parts:41448','Łomianki Górne'),
        ('p-201',53,'places-poland-parts:50106','Ruskowy Bród'),
        ('p-203',21,'places-poland-parts:24408','Brody'),
        ('p-203',33,'places-poland:4113','Cegielnia-Kosewo'),
        ('p-205',3,'places-poland:17808','Kąck'),
        ('p-205',29,'places-poland:37887','Wielgolas Duchnowski'),
        ('p-206',51,'places-poland-parts:28317','Borków'),
        ('p-207',7,'places-poland-parts:47277','Radość'),
    ]:
        source, = allrows.loc[(~valid) & allrows.powiat.eq('Warszawa') &
                              allrows.page.eq(page) & allrows.row.eq(row),cols].to_dict('records')
        place, = ref.loc[ref.record.eq(record)].to_dict('records')
        if place['modern'] != label or place['district'] != 'WARSZAWSKI':
            raise ValueError(f'Check {record} for {label}')
        reviewed.append(dict(source, previous=source['quality'], corrected=label,
                             **{k:place[k] for k in ['district','record','type','modern','lat','lon']}))
    fixes = pd.concat([fixes, pd.DataFrame(reviewed)], ignore_index=True)
    fixes['source_name'] = fixes.name
    fixes['quality'] = 'PRNG match'
    fixes.loc[fixes.corrected.notna(), 'quality'] = 'PRNG reviewed'
    fixes['name'] = fixes.corrected.fillna(fixes.name)
    relocations(villages, known, ref, cols, fixes.record)
    moves = pd.read_csv(ROOT/'config/prng_relocations.csv')
    reserved = set(fixes.record) | set(moves.loc[moves.accepted,'record'])
    matched = index_places(allrows, valid, known, ref, reserved)
    checks = index_places(allrows, valid, known, ref, reserved, holdout=True)
    evidence = ['section','index_name','index_page','part','bld','bld21','similarity','unit','agree','fifth_m']
    checks[GROUP+['page','row','source_name','pop','record','modern','offset_m']+evidence].sort_values(
        'offset_m',ascending=False).to_csv(ROOT/'outputs/validation/prng_index_offsets.csv',index=False)
    fixes = pd.concat([fixes, matched],ignore_index=True)
    print(fixes.groupby('vol')['pop'].agg(['count','sum']))
    fields = GROUP+['page','row','source_name','name','kind','pop','previous','quality','district',
                    'record','type','modern','lat','lon','radius_m','gap_m','third_m']+evidence
    fixes[fields].to_csv(ROOT/'config/prng_coordinates.csv',index=False)


if __name__ == '__main__':
    main()
