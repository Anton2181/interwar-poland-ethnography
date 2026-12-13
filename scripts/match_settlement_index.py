"""Find unresolved gazetteer records with independent 1931 index evidence.

Optional GeoNames search requires geonamescache 3.0.2. No changes are
applied to the model. Review the historical district before accepting.
"""
import argparse
from pathlib import Path

import geopandas as gpd
import pandas as pd

import gmina_growth as gg

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'outputs/coverage'


def dwelling_leads(queue, index):
    """Match both figures within province and section, retaining collisions."""
    q = queue[queue.gmina.str.match(r'^I{1,3}\.\s', na=False)].copy()
    q['section'] = gg.section_of(q)[0]
    q['vk'] = q.vol.replace({'cieszynskie': 'slaskie'})
    source = ['vol', 'powiat', 'page', 'row', 'pop']
    counts = pd.concat([
        pd.read_csv(ROOT/'data/processed/skorowidz1921'/f'{v}_geocoded.csv',
                    usecols=source[1:]+['bld']).assign(vol=v)
        for v in q.vol.unique()
    ])
    q = q[source+['gmina','section','label_ocr','vk']].merge(counts, on=source, how='left', validate='1:1')
    q = q[q.bld.gt(0)].copy()
    keys = ['vk', 'section', 'pop', 'bld']
    q['queue_rows'] = q.groupby(keys).row.transform('size')
    idx = index.rename(columns={'pop21':'pop','bld21':'bld','page':'page_index','name':'name_index'}).copy()
    idx['index_rows'] = idx.groupby(keys).unit.transform('size')
    fields = ['unit','name_index','part','page_index','pop31','index_rows']
    leads = q.merge(idx[keys+fields], on=keys)
    leads['collision'] = (leads.queue_rows > 1) | (leads.index_rows > 1)
    return leads[source+['gmina','section','label_ocr','bld','queue_rows']+fields+['collision']]


def crosswalk(queue, index):
    q = queue.copy()
    q['section'], _ = gg.section_of(q)
    # A village is not interchangeable with its parent municipality.
    q = q[q.gmina.str.match(r'^I{1,3}\.\s', na=False) | q.section.eq('towns')].copy()
    q['vk'] = q.vol.replace({'cieszynskie': 'slaskie'})
    q['nk'] = q.name.fillna('').map(gg.key)
    q = q[q.nk.ne('') & ~q.nk.isin(gg.GENERIC)]
    q['pop21'] = q['pop']
    keys = ['vk', 'nk', 'pop21', 'section']
    unique = index.drop_duplicates(keys, keep=False)
    return q.drop_duplicates(keys, keep=False).merge(
        unique[keys + ['unit', 'name', 'part', 'page', 'pop31']],
        on=keys, suffixes=('', '_index'), validate='1:1')


def damaged_names(queue, index):
    """Review candidates only. Different districts can have identical counts."""
    q = queue.copy()
    q['section'], _ = gg.section_of(q)
    q = q[q.gmina.str.match(r'^I{1,3}\.\s', na=False) | q.section.eq('towns')].copy()
    q['vk'] = q.vol.replace({'cieszynskie': 'slaskie'})
    q['pop21'] = q['pop']
    keys = ['vk', 'section', 'pop21']
    cols = keys + ['unit', 'name', 'nk', 'part', 'page', 'pop31']
    pairs = q.drop_duplicates(keys, keep=False).merge(
        index.drop_duplicates(keys, keep=False)[cols], on=keys,
        suffixes=('_src', ''), validate='1:1')
    valid = pairs.nk.fillna('').ne('') & ~pairs.nk.isin(gg.GENERIC)
    return pairs[valid & pairs.name_src.fillna('').map(gg.key).ne(pairs.nk)]


def places(matches):
    import geonamescache
    cities = geonamescache.GeonamesCache(min_city_population=500).get_cities()
    wanted = set(matches.nk)
    rows = []
    for c in cities.values():
        if c['countrycode'] not in ('PL', 'BY', 'UA', 'LT'):
            continue
        names = {gg.key(n) for n in [c['name'], *c['alternatenames']]}
        for k in sorted(wanted & names):
            rows.append((k, c['geonameid'], c['name'], c['longitude'], c['latitude']))
    d = pd.DataFrame(rows, columns=['nk', 'geonameid', 'modern', 'lon', 'lat'])
    points = gpd.GeoDataFrame(d, geometry=gpd.points_from_xy(d.lon, d.lat), crs=4326)
    pw = gpd.read_file(ROOT / 'data/processed/powiats_1934.gpkg')
    joined = gpd.sjoin(points.to_crs(pw.crs), pw[['powiat', 'voiv', 'geometry']], predicate='within')
    joined['unit'] = joined.powiat.map(gg.unit_of)
    joined['vk'] = joined.voiv.map(gg.voiv_key)
    keys = ['nk', 'unit', 'vk']
    return matches.merge(joined[keys + ['geonameid', 'modern', 'lon', 'lat']],
                         on=keys, how='left')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--places', action='store_true')
    args = parser.parse_args()
    queue = pd.read_csv(OUT / 'geocoding_queue.csv')
    index = gg.load_index()
    dwelling_leads(queue, index).to_csv(OUT/'dwelling_leads.csv', index=False)
    matches = crosswalk(queue, index)
    matches.to_csv(OUT / 'index_matches.csv', index=False)
    print(len(matches), matches['pop'].sum())
    if args.places:
        candidates = places(matches).dropna(subset=['geonameid'])
        print(candidates[['name', 'modern', 'unit', 'pop']].to_string(index=False))
        leads = places(damaged_names(queue, index)).dropna(subset=['geonameid'])
        print('Damaged name leads requiring source and district review')
        print(leads[['powiat', 'page_src', 'row', 'label_ocr', 'name', 'unit',
                     'pop21', 'modern', 'geonameid']].to_string(index=False))
