"""Seats of the 1931 gminas (skorowidz_gmin1931.py) located with GeoNames.

A gmina is named after its seat village or town, so its point is that
place.  Names are compared through the Polish (or Latin) key of
geocode_localities.py (GeoNames' alternate names include the German ones);
candidates are the populated places in and near the gmina's 1934 powiats.
Where several places share the key, the one inside the gmina's own powiat
and nearest the other seats of that powiat is taken.  A name with no exact
key is matched loosely (rapidfuzz, ratio >= 90 on the key) or on its core
(without Wielkie, Dolne ...); those are flagged in `note` for checking, and
any seat still missing must be added to config/gmina_seats_<region>_manual.csv.

Usage: python geocode_gmina_seats.py silesia
Output: config/gmina_seats_<region>.csv (unit, section, name, geonameid,
geonames_name, lat, lon, note)
"""
import os, sys
import numpy as np, pandas as pd, geopandas as gpd
from rapidfuzz import fuzz, process

sys.path.insert(0, os.path.dirname(__file__))
from geocode_localities import load_places, key_pl, key_lat, core_name

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))

# region -> (part of the gmina index, {1932 unit: 1934 powiats its gminas lie in})
REGIONS = {
    'silesia': (2, {
        'katowicki': ['KATOWICKI', 'KATOWICE (MIASTO)', 'CHORZÓW'],
        'lubliniecki': ['LUBLINIECKI'],
        'pszczynski': ['PSZCZYŃSKI'],
        'rybnicki': ['RYBNICKI'],
        'swietochlowicki': ['ŚWIĘTOCHŁOWICKI', 'CHORZÓW'],
        'tarnogorski': ['TARNOGÓRSKI'],
    }),
}


def main(region):
    part, units = REGIONS[region]
    g = pd.read_csv(os.path.join(ROOT, 'data', 'processed', 'gmin1931', f'gminy_cz{part}.csv'))
    g = g[g.unit.isin(units) & g.section.isin(['towns', 'rural', 'manor'])]
    pw = gpd.read_file(os.path.join(ROOT, 'data', 'processed', 'powiats_1934.gpkg')).to_crs(3035)
    allp = sorted({p for v in units.values() for p in v})
    places = load_places(allp, buffer_km=3)
    places['in'] = ''
    for p in allp:
        poly = pw[pw.powiat == p].geometry.union_all()
        inside = gpd.GeoSeries(gpd.points_from_xy(places.x, places.y), crs=3035).within(poly).to_numpy()
        places.loc[inside, 'in'] = p
    by_key = places.groupby('key')
    keys = list(by_key.groups)
    manual_f = os.path.join(ROOT, 'config', f'gmina_seats_{region}_manual.csv')
    manual = pd.read_csv(manual_f) if os.path.exists(manual_f) else pd.DataFrame(columns=['unit', 'name'])
    out = []
    for u, gu in g.groupby('unit', sort=False):
        own = units[u]
        found = []
        for r in gu.itertuples():
            mrow = manual[(manual.unit == u) & (manual.name == r.name)]
            if len(mrow):
                m = mrow.iloc[0]
                found.append((r, m.geonameid, m.geonames_name, None, None, m.lat, m.lon, 'manual: ' + str(m.note)))
                continue
            # GeoNames names without Polish letters are keyed the Latin way
            # ('Ochojec' -> 'acaiec'): either key may match
            k, note = key_pl(r.name), ''
            if k not in by_key.groups and key_lat(r.name) in by_key.groups:
                k = key_lat(r.name)
            if k not in by_key.groups:
                hit = process.extractOne(k, keys, scorer=fuzz.ratio, score_cutoff=90)
                if hit:
                    k, note = hit[0], f'loose key ({hit[1]:.0f})'
                elif core_name(r.name) and key_pl(core_name(r.name)) in by_key.groups:
                    k, note = key_pl(core_name(r.name)), 'core name'
                else:
                    found.append((r, None, None, None, None, None, None, 'not found'))
                    continue
            c = by_key.get_group(k).drop_duplicates('geonameid')
            if c['in'].isin(own).any():
                c = c[c['in'].isin(own)]
            if len(c) > 1:
                note = (note + '; ' if note else '') + f'{len(c)} candidates'
            found.append((r, None, None, c, k, None, None, note))
        # several candidates: the one nearest the median of the unambiguous seats
        sure = [f[3].iloc[0] for f in found if f[3] is not None and len(f[3]) == 1]
        cx = np.median([s.x for s in sure]) if sure else None
        cy = np.median([s.y for s in sure]) if sure else None
        for r, gid, gname, c, k, lat, lon, note in found:
            if c is not None:
                if len(c) > 1 and cx is not None:
                    c = c.assign(d=np.hypot(c.x - cx, c.y - cy)).sort_values('d')
                best = c.iloc[0]
                pt = gpd.GeoSeries(gpd.points_from_xy([best.x], [best.y]), crs=3035).to_crs(4326).iloc[0]
                gid, gname, lat, lon = best.geonameid, best.gn_name, round(pt.y, 5), round(pt.x, 5)
            out.append({'unit': u, 'section': r.section, 'name': r.name, 'geonameid': gid, 'geonames_name': gname,
                        'lat': lat, 'lon': lon, 'note': note})
    out = pd.DataFrame(out)
    f = os.path.join(ROOT, 'config', f'gmina_seats_{region}.csv')
    out.to_csv(f, index=False)
    miss = out[out.lat.isna()]
    print(f'{len(out)} gminas, {len(out) - len(miss)} located; flagged: {(out.note != "").sum() - len(miss)}')
    if len(miss):
        print('not found:', '; '.join(f'{r.unit}/{r.name}' for r in miss.itertuples()))


if __name__ == '__main__':
    main(sys.argv[1])
