"""Locate provisional 1931 municipal returns without imputing village populations."""
from pathlib import Path
import geopandas as gpd
import pandas as pd
from pyproj import Transformer
from gmina_growth import key, voiv_key, GENERIC
from audit_district_matches import ALIASES

INDEX_ALIASES = {
    **ALIASES,
    ('wilenskie', 'molodecki'): 'molodeczanski',
    ('poleskie', 'kosowski'): 'iwacewicki',
    ('nowogrodzkie', 'szczuczynski#2'): 'szczuczynski',
    ('warszawskie', 'przasnyski'): 'przasnycki',
}

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT/'data/processed'
OUT = ROOT/'outputs/coverage/municipal_points.csv'
# Printed/OCR variants and homonyms in Wilejski. Check the index section and label.
REVIEW = {'Ilja':'Q5213666','Kołowiczc':'Q16702114','Kurzenlec':'Q13029781',
          'Budsław':'Q2993992','Wojstom':'Q4122736'}


def add_seats(points):
    """Reuse regional reference points only within the indexed district."""
    seats = pd.concat([pd.read_csv(ROOT/f'config/gmina_seats_{region}.csv').assign(voiv=voiv)
                       for region,voiv in [('silesia','Woj. śląskie'),('wilno','Woj. wileńskie')]])
    seats = seats[seats.section.eq('rural')]
    keys = ['voiv','unit','section','name']
    missing = points[points.reference.isna() & points.pop31.gt(0)]
    candidates = missing.drop_duplicates(keys,keep=False)[keys+['index_row']].merge(
        seats,on=keys,validate='1:1')
    districts = gpd.read_file(DATA/'powiats_1934.gpkg').to_crs(4326)
    geo = gpd.GeoDataFrame(candidates,geometry=gpd.points_from_xy(
        candidates.lon,candidates.lat),crs=4326)
    matches = gpd.sjoin(geo,districts[['powiat','geometry']],predicate='within')
    matches = matches.drop_duplicates('index_row',keep=False)
    points['location_note'] = ''
    for seat in matches[matches.powiat.map(key).eq(matches.unit)].itertuples():
        i = seat.index_row-1
        points.loc[i,['reference','modern','lat','lon','powiat']] = [
            f'geonames:{seat.geonameid}',seat.geonames_name,seat.lat,seat.lon,seat.powiat]
        points.loc[i,'status'] = 'GeoNames'
        if pd.notna(seat.note):
            points.loc[i,'location_note'] = seat.note.replace('manual: nan','Manual placement')


def add_register(points):
    links = pd.read_csv(ROOT/'config/municipal_prng.csv')
    if links.record.duplicated().any() or links.index_row.duplicated().any():
        raise ValueError('Duplicate rural register claim')
    for link in links.itertuples():
        i = link.index_row-1
        row = points.loc[i]
        if (row.section != 'rural' or row.status != 'no unique place'
                or row.unit != link.unit or row['name'] != link.name
                or key(link.modern) != row.nk or len(row.nk)<5
                or key(link.district.split(' (')[0]) != link.unit):
            raise ValueError(f'Check rural register link {link.index_row}')
        points.loc[i,['reference','modern','lat','lon','powiat','status']] = [
            link.record,link.modern,link.lat,link.lon,link.district,'PRNG']
        points.loc[i,'location_note'] = 'Unique register name in the district. Historical seat unverified.'


def apply_offsets(points):
    for link in pd.read_csv(ROOT/'config/municipal_offsets.csv').itertuples():
        i = link.index_row-1
        row = points.loc[i]
        if (row.status!='unique name' or row.qid!=link.qid or row['name']!=link.name
                or row.powiat!=link.district or row.nk!=key(link.modern)):
            raise ValueError(f'Check offset for {link.name}')
        points.loc[i,['reference','modern','lat','lon','status','qid']] = [
            link.record,link.modern,link.lat,link.lon,'PRNG',None]
        points.loc[i,'location_note'] = (
            f'Register point {int(link.gazetteer_m)} m from the mapped 1921 namesake. '
            f'Previous Wikidata match {link.qid} was {link.distance_m/1000:.1f} km from this point.')


def gazetteer_links(points):
    """Compare the municipal index with independent mapped 1921 counts."""
    fields = ['name','kind','powiat','voiv','quality','pop21','x','y']
    records = pd.read_csv(DATA/'localities_1931_downscaled.csv',usecols=fields)
    records['atlas_row'] = records.index+1
    d = records[records.kind.isin(['gmina','estate']) & records.pop21.gt(0)].copy()
    d['section'] = d.kind.map({'gmina':'rural','estate':'manor'})
    d['unit_key'] = d.powiat.str.split(' (',regex=False).str[0].map(key)
    d['vk'] = d.voiv.map(voiv_key)
    d['nk'] = d.name.fillna('').map(key)
    keys = ['unit_key','vk','section','nk','pop21']
    d = d.drop_duplicates(keys,keep=False)
    d = d[d.quality.eq('exact') & d.nk.str.len().ge(4) & ~d.nk.isin(GENERIC)]
    eligible = points[points.pop31.gt(0) & points.pop21.gt(0) & points.marks.isna()
                      & ~points.duplicates]
    pairs = eligible.merge(d[keys+['atlas_row','name','powiat','x','y']],on=keys,
                           suffixes=('_index',''),validate='1:1')
    return pairs


def add_gazetteer(points, pairs):
    new = pairs[pairs.status.eq('no unique place')].copy()
    new.index = new.index_row-1
    new['lon'],new['lat'] = Transformer.from_crs(3035,4326,always_xy=True).transform(new.x,new.y)
    new['reference'] = 'settlement:'+new.atlas_row.astype(str)
    new['modern'] = new.name
    cols = ['reference','modern','powiat','lat','lon','x','y']
    points.loc[new.index,cols] = new[cols]
    points.loc[new.index,'status'] = '1921 gazetteer'
    points.loc[new.index,'location_note'] = (
        'Mapped 1921 record with matching name, unit type, district, province and population. '
        'The municipal boundary may have changed.')


def apply_matches(points, units, refs, keys, note):
    matches = units[keys + ['index_row']].merge(refs, on=keys, validate='1:1')
    for r in matches.itertuples():
        i = r.index_row - 1
        points.loc[i, ['qid','reference','modern','powiat','lat','lon']] = [
            r.qid, r.qid, r.modern, r.powiat, r.lat, r.lon]
        points.loc[i, 'status'] = 'reviewed'
        points.loc[i, 'location_note'] = note.format(district=r.powiat)
    return matches.index_row - 1


def add_district_variants(points, places):
    """Retry unused rural names within the corresponding 1934 district."""
    keys = ['vk', 'unit_key', 'nk']
    units = points[points.section.eq('rural')].copy()
    units['unit_key'] = [INDEX_ALIASES.get((v,u),u) for v,u in zip(units.vk,units.unit)]
    units = units.drop_duplicates(keys, keep=False)
    units = units[units.unit_key.ne(units.unit) & units.status.eq('no unique place')
                  & units.reference.isna()]
    refs = places.drop_duplicates(keys, keep=False)
    refs = refs[~refs.qid.isin(points.qid.dropna())]
    return apply_matches(points, units, refs, keys,
                         'Unique name after matching the index district to {district}. '
                         'Approximate municipal location. Historical seat unverified.')


def add_qualified(points, places):
    """Match unclaimed villages with geographic qualifiers in their Polish labels."""
    keys = ['vk', 'unit_key', 'base']
    refs = places.assign(base=places.modern.str.split(' (', regex=False).str[0].map(key))
    refs = refs.drop_duplicates(keys, keep=False)
    refs = refs[refs.modern.str.contains(' (', regex=False) & refs.types.str.contains('village')
                & ~refs.qid.isin(points.qid.dropna())]
    units = points.assign(base=points.name.fillna('').str.split(' ad ').str[0]
                          .str.split(' (', regex=False).str[0].map(key))
    units = units.drop_duplicates(keys, keep=False)
    units = units[units.section.eq('rural') & units.reference.isna() & units.pop31.gt(0)
                  & units.base.eq(units.nk) & units.base.str.len().ge(5)]
    return apply_matches(points, units, refs, keys,
                         'Unique village name in the index district after removing the modern '
                         'geographic qualifier. Historical seat unverified.')


def locate(include_register=True, audit=False):
    index = pd.concat([pd.read_csv(DATA/f'gmin1931/gminy_cz{i}.csv').assign(part=i)
                       for i in (1,2,3)],ignore_index=True)
    index.rename(columns={'y':'source_y'},inplace=True)
    index['index_row'] = index.index+1
    index['vk'] = index.voiv.map(voiv_key)
    index['nk'] = index.name.fillna('').map(key)
    index['unit_key'] = index.unit.replace({'nodwornianski':'nadwornianski','radziecbowski':'radziechowski'})
    city = index.section.eq('city')
    index.loc[city,'nk'] = index.loc[city,'name'].str.removesuffix(' m').map(key)
    places = pd.read_csv(DATA/'wikidata_places.csv').rename(columns={'unit':'unit_key'})
    keys = ['vk','unit_key','nk']
    fields = ['qid','modern','powiat','lat','lon']
    index['duplicates'] = index.duplicated(keys+['section'],keep=False)
    points = index.merge(places[keys+fields].drop_duplicates(keys,keep=False),on=keys,how='left',validate='m:1')
    points['status'] = 'unique name'
    points.loc[points.qid.isna(),'status'] = 'no unique place'
    points.loc[points.duplicates,'status'] = 'repeated index label'
    points.loc[points.nk.isin(GENERIC)|points.nk.str.len().lt(3),'status'] = 'short or generic'
    points.loc[points.section.isna(),'status'] = 'missing section'
    points.loc[~points.pop31.gt(0),'status'] = 'no population'
    points.loc[points.status.ne('unique name'),fields] = None
    for name,qid in REVIEW.items():
        mask = points.unit.eq('wilejski') & points.section.eq('rural') & points.name.eq(name)
        ref = places[places.qid.eq(qid) & places.unit_key.eq('wilejski')]
        if mask.sum()!=1 or len(ref)!=1:
            raise ValueError(f'Check Wilejski label {name}')
        points.loc[mask,fields] = ref.iloc[0][fields].tolist()
        points.loc[mask,'status'] = 'reviewed'
    # Capital, district key variant and renamed or merged cities.
    for unit,qid in [('mstwarszawa','Q270'),('sosnowiec m','Q105060'),
                     ('bielsko m','Q106583'),('krolewskahuta m','Q104302')]:
        mask = points.unit.eq(unit) & points.section.eq('city')
        ref = places[places.qid.eq(qid)]
        if mask.sum()!=1 or len(ref)!=1:
            raise ValueError(f'Check city {unit}')
        points.loc[mask,fields] = ref.iloc[0][fields].tolist()
        points.loc[mask,'status'] = 'reviewed'
    towns = pd.read_csv(ROOT/'config/municipal_towns.csv')
    if towns.index_row.duplicated().any() or towns.qid.duplicated().any():
        raise ValueError('Duplicate town review')
    for town in towns.itertuples():
        i = town.index_row-1
        row = points.loc[i]
        ref = places[places.qid.eq(town.qid)]
        if (row.section != 'towns' or pd.notna(row.qid)
                or (row.unit,row['name'],row.pop31) != (town.unit,town.name,town.pop31)
                or len(ref)!=1 or ref.modern.item()!=town.modern
                or ref.unit_key.item()!=town.reference_unit):
            raise ValueError(f'Check town review {town.name}')
        points.loc[i,fields] = ref.iloc[0][fields].tolist()
        points.loc[i,'status'] = 'reviewed'
    points['reference'] = points.qid
    for place in pd.read_csv(ROOT/'config/municipal_register.csv').itertuples():
        i = place.index_row-1
        row = points.loc[i]
        if (row.section != 'towns' or pd.notna(row.reference)
                or row['name'] != place.name or not row.pop31 > 0):
            raise ValueError(f'Check register link {place.name}')
        points.loc[i,['reference','modern','lat','lon','powiat']] = [
            place.reference,place.modern,place.lat,place.lon,place.powiat]
        points.loc[i,'status'] = 'GeoNames' if place.reference.startswith('geonames:') else 'PRNG'
    add_seats(points)
    if include_register:
        add_register(points)
        apply_offsets(points)
    points['x'],points['y'] = Transformer.from_crs(4326,3035,always_xy=True).transform(points.lon,points.lat)
    if include_register:
        pairs = gazetteer_links(points)
        if audit:
            checks = pairs[pairs.reference.notna()].copy()
            checks['distance_m'] = ((checks.x-checks.x_index)**2+(checks.y-checks.y_index)**2).pow(.5).round()
            checks[['index_row','name_index','section','reference','atlas_row','name','pop21','distance_m']].sort_values(
                ['distance_m','index_row'],ascending=[False,True]).to_csv(
                ROOT/'outputs/validation/municipal_gazetteer.csv',index=False)
        add_gazetteer(points,pairs)
        ids = pd.concat([add_qualified(points, places), add_district_variants(points, places)])
        points.loc[ids,'x'], points.loc[ids,'y'] = Transformer.from_crs(
            4326,3035,always_xy=True).transform(points.loc[ids,'lon'],points.loc[ids,'lat'])
    return points.drop(columns=['duplicates','unit_key','nk','vk']).round({'x':1,'y':1})


if __name__ == '__main__':
    rows = locate(audit=True)
    rows.to_csv(OUT,index=False)
    print(rows.groupby('status').pop31.agg(['size','sum']))
