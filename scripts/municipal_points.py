"""Locate provisional 1931 municipal returns without imputing village populations."""
from pathlib import Path
import pandas as pd
from pyproj import Transformer
from gmina_growth import key, voiv_key, GENERIC

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT/'data/processed'
OUT = ROOT/'outputs/coverage/municipal_points.csv'
# Printed/OCR variants and homonyms in Wilejski. Check the index section and label.
REVIEW = {'Ilja':'Q5213666','Kołowiczc':'Q16702114','Kurzenlec':'Q13029781',
          'Budsław':'Q2993992','Wojstom':'Q4122736'}


def locate():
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
    points['x'],points['y'] = Transformer.from_crs(4326,3035,always_xy=True).transform(points.lon,points.lat)
    return points.drop(columns=['duplicates','unit_key','nk','vk']).round({'x':1,'y':1})


if __name__ == '__main__':
    rows = locate()
    rows.to_csv(OUT,index=False)
    print(rows.groupby('status').pop31.agg(['size','sum']))
