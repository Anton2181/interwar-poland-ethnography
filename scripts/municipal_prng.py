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
    checks[['index_row','name','district','qid','record','distance_m']].sort_values(
        'distance_m',ascending=False).to_csv(ROOT/'outputs/validation/municipal_prng.csv',index=False)
    new = pairs[pairs.status.eq('no unique place')]
    new[['index_row','unit','name','record','modern','lat','lon','district']].sort_values(
        'index_row').to_csv(ROOT/'config/municipal_prng.csv',index=False)
    print(len(new),new.pop31.sum(),len(checks),checks.distance_m.median(),(checks.distance_m>5000).sum())


if __name__ == '__main__':
    generate(Path(sys.argv[1]))
