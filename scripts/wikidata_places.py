"""Reproduce the historical district gazetteer from pinned Geomelon archives.

Pass a folder containing poland.tgz, ukraine.tgz, belarus.tgz and lithuania.tgz
from https://registry.npmjs.org/@geomelon/COUNTRY/-/COUNTRY-1.0.0.tgz.
Reads JSON only. The package source is Wikidata, CC0.
"""
import hashlib
import json
from pathlib import Path
import sys
import tarfile

import geopandas as gpd
import pandas as pd

import gmina_growth as gg

ROOT = Path(__file__).resolve().parents[1]
SHA256 = {
    'poland': '825f597aa0a826a36b756e5bc960223596fbf4611010e2d7ca9079ff45aebf69',
    'belarus': '20e20717e957f11a08969b549fb37396ae87a7f432a2aaaef1216307f985b384',
    'ukraine': '219808a91cd05e22fd71d2811ac4f74cdf302ff34c403b96dccefcaf4e449a3e',
    'lithuania': '00fcf5d5270cf6ef3e86c74c345cf8c300ad4426af8ffc3afc8875dc146b8275',
}


def gazetteer(folder):
    rows = []
    for country, digest in SHA256.items():
        path = folder / (country + '.tgz')
        if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError(f'Unexpected archive for {country}')
        with tarfile.open(path) as archive:
            cities = json.load(archive.extractfile('package/data.json'))['cities']
        for c in cities:
            name = c['translations'].get('pl') or c['name']
            if name and c['latitude'] and c['longitude']:
                rows.append([country, c['wikidataId'], name, c['latitude'], c['longitude'],
                             ','.join(c['settlementTypes'])])
    d = pd.DataFrame(rows, columns=['country','qid','modern','lat','lon','types'])
    d['nk'] = d.modern.map(gg.key)
    p = gpd.read_file(ROOT / 'data/processed/powiats_1934.gpkg').to_crs(3035)
    pts = gpd.GeoDataFrame(d, geometry=gpd.points_from_xy(d.lon,d.lat), crs=4326)
    a = gpd.sjoin(pts.to_crs(3035), p[['powiat','voiv','geometry']], predicate='within')
    a['unit'] = a.powiat.map(gg.unit_of)
    a['vk'] = a.voiv.map(gg.voiv_key)
    return a.drop(columns=['geometry','index_right'])


def apply(d, matches):
    """Keep estate and merged-unit proxies distinct from village matches."""
    for r in matches.itertuples():
        # Older geocoded volumes sometimes matched a blank name to "nan".
        previous = [r.previous]
        if pd.isna(r.source_name) and r.previous == 'fuzzy':
            previous.append('none')
        mask = ((d.page == r.page) & (d.row == r.row) & (d.powiat == r.powiat) &
                (d['pop'] == r.pop) & (d.name.fillna('') == (r.source_name if pd.notna(r.source_name) else '')) & d.quality.isin(previous))
        if r.quality in ('PRNG relocation','shared relocation'):
            mask &= (d.gmina == r.gmina) & ((d.x-r.x_actual).abs() < 0.1) & ((d.y-r.y_actual).abs() < 0.1)
        if mask.sum() != 1:
            raise ValueError(f'Check coordinate source {r.vol} {r.page} {r.row}')
        d.loc[mask, ['x','y']] = [r.x, r.y]
        d.loc[mask, 'geonameid'] = None
        d.loc[mask, 'gn_name'] = None
        d.loc[mask, 'quality'] = r.quality
        d.loc[mask, 'qid'] = r.qid
        d.loc[mask, 'name'] = r.name


if __name__ == '__main__':
    gazetteer(Path(sys.argv[1])).to_csv(sys.argv[2], index=False)
