"""Flag district name disagreements without assuming a coordinate error."""
import pandas as pd
import geopandas as gpd
from shapely.geometry import Point

import gmina_growth as gg
from match_settlement_index import OUT, ROOT, crosswalk


# Index labels that have no exact district key in their own region.
ALIASES = {
    ('pomorskie', 'rrodnicki'): 'brodnicki',
    ('stanislawowskie', 'nodwornianski'): 'nadwornianski',
    ('tarnopolskie', 'radziecbowski'): 'radziechowski',
    ('lubelskie', 'krasnystawski'): 'krasnostawski',
}


def classify(row, polygons):
    """Distance to the indexed district polygon, zero for points within it."""
    unit = ALIASES.get((row.vk, row.unit), row.unit)
    target = polygons.get((row.vk, unit))
    if target is None:
        return 'unresolved_unit', None
    distance = target.distance(Point(row.x, row.y)) / 1000
    if row.mapped_unit == unit and gg.voiv_key(row.voiv) == row.vk:
        return 'label_variant', distance
    if row.district.endswith('(MIASTO)') and row.section == 'towns':
        return 'city_boundary', distance
    return ('near_boundary' if distance <= 3 else 'check_location'), distance


def audit(rows, index):
    source = rows[rows.pop21.notna()].rename(columns={
        'pop21': 'pop', 'powiat': 'district', 'powiat_1921': 'powiat'})
    source['record'] = source.index + 1
    matches = crosswalk(source, index)
    matches['mapped_unit'] = matches.district.map(gg.unit_of)
    different = (matches.mapped_unit != matches.unit) | (matches.voiv.map(gg.voiv_key) != matches.vk)
    pw = gpd.read_file(ROOT / 'data/processed/powiats_1934.gpkg').to_crs(3035)
    keys = list(zip(pw.voiv.map(gg.voiv_key), pw.powiat.map(gg.unit_of)))
    polygons = {k: geom for k, geom in zip(keys, pw.geometry) if keys.count(k) == 1}
    flags = matches.loc[different].copy()
    results = [classify(r, polygons) for r in flags.itertuples()]
    flags['reason'] = [reason for reason, _ in results]
    flags['distance_km'] = pd.Series([distance for _, distance in results],
                                     index=flags.index, dtype=float).round(2)
    review = flags[['reason', 'distance_km', 'vol', 'powiat', 'name', 'pop', 'section', 'quality',
                                     'district', 'mapped_unit', 'unit', 'part', 'page', 'record']]
    return len(matches), review.sort_values('pop', ascending=False, kind='stable')


if __name__ == '__main__':
    rows = pd.read_csv(ROOT / 'data/processed/localities_1931_downscaled.csv', low_memory=False)
    n, review = audit(rows, gg.load_index())
    OUT.mkdir(parents=True, exist_ok=True)
    review.rename(columns={'page': 'index_page', 'unit': 'index_unit'}).to_csv(
        OUT / 'district_review.csv', index=False)
    print(f'{len(review)} district labels differ among {n} matched records')
