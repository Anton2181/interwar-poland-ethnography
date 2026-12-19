"""Regenerate the rural register crosswalk from pinned PRNG files (docs/PRNG.md)."""
from pathlib import Path
import sys
import geopandas as gpd
import numpy as np
import pandas as pd
from prng_places import register
from municipal_points import locate, DATA, ROOT
from gmina_growth import key, voiv_key

KEYS = ['vk','unit','nk']


def review(checks):
    """Check selected outliers against mapped gazetteer names and original counts."""
    approved = {10235,1133,10737,4818,11211,7149,108,11716,3865,9066}
    selected = checks[checks.index_row.isin(approved)].copy()
    if set(selected.index_row)!=approved or not selected.distance_m.gt(5000).all():
        raise ValueError('Recheck approved municipal offsets')
    d = pd.read_csv(DATA/'localities_1931_downscaled.csv',
                    usecols=['name','powiat','gmina','pop21','quality','x','y'])
    exact = d[d.quality.eq('exact')].copy()
    exact['nk'] = exact.name.fillna('').map(key)
    evidence = []
    for r in selected.itertuples():
        district = exact[exact.powiat.eq(r.district)]
        match = district[district.nk.eq(r.nk)]
        population = match[match.pop21.eq(r.pop21)]
        counts = []
        if r.index_row in (108,1133):
            nearby = district[district.nk.ne(r.nk)].drop_duplicates(['x','y'])
            for x,y in [(r.x,r.y),(r.x_old,r.y_old)]:
                nearest = nearby.assign(dist=np.hypot(nearby.x-x,nearby.y-y)).nsmallest(5,'dist')
                counts.append(int(nearest.gmina.fillna('').map(key).eq(r.nk).sum()))
            if counts[0]<4 or counts[1]>=counts[0]:
                raise ValueError(r.name)
        elif len(population)==1:
            match = population
        else:
            raise ValueError(r.name)
        coords = match[['x','y']].drop_duplicates()
        if len(coords)!=1:
            raise ValueError(r.name)
        x,y = coords.iloc[0]
        offset = np.hypot(x-r.x,y-r.y)
        if offset>1000 or np.hypot(x-r.x_old,y-r.y_old)<5000:
            raise ValueError(r.name)
        evidence.append((round(offset),*counts) if counts else (round(offset),None,None))
    selected[['gazetteer_m','near_register','near_wikidata']] = evidence
    selected[['index_row','name','district','qid','record','modern','lat','lon','distance_m',
              'gazetteer_m','near_register','near_wikidata']].sort_values('index_row').to_csv(
        ROOT/'config/municipal_offsets.csv',index=False)


def generate(directory):
    boundaries = gpd.read_file(DATA/'powiats_1934.gpkg').to_crs(3035).rename(columns={'powiat':'district'})
    ref = register(directory,boundaries).dropna(subset=['district'])
    ref = ref.merge(boundaries[['district','voiv']].drop_duplicates('district',keep=False),on='district')
    ref['vk'] = ref.voiv.map(voiv_key)
    ref['unit'] = ref.district.str.split(' (',regex=False).str[0].map(key)
    ref['nk'] = ref.modern.map(key)
    unique = ref.drop_duplicates(KEYS,keep=False)
    unique = unique[unique.record.str.startswith('places-poland:') & unique['type'].isin(['village','city'])]
    rows = locate(include_register=False)
    rural = rows[rows.section.eq('rural') & rows.pop31.gt(0)].copy()
    rural['vk'] = rural.voiv.map(voiv_key)
    rural['nk'] = rural.name.fillna('').map(key)
    rural = rural[rural.nk.str.len().ge(5)].drop_duplicates(KEYS,keep=False)
    pairs = rural.merge(unique[KEYS+['record','modern','lat','lon','district','x','y']],
                        on=KEYS,suffixes=('_old',''),validate='1:1')
    checks = pairs[pairs.status.eq('unique name')].copy()
    checks['distance_m'] = np.hypot(checks.x-checks.x_old,checks.y-checks.y_old).round()
    review(checks)
    checks[['index_row','name','district','qid','record','distance_m']].sort_values(
        'distance_m',ascending=False).to_csv(ROOT/'outputs/validation/municipal_prng.csv',index=False)
    new = pairs[pairs.status.eq('no unique place')]
    new[['index_row','unit','name','record','modern','lat','lon','district']].sort_values(
        'index_row').to_csv(ROOT/'config/municipal_prng.csv',index=False)
    print(len(new),new.pop31.sum(),len(checks),checks.distance_m.median(),(checks.distance_m>5000).sum())


if __name__ == '__main__':
    generate(Path(sys.argv[1]))
