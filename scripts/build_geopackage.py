"""Build and validate a self-contained GeoPackage of model and source layers."""
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory

import geopandas as gpd
import numpy as np
import pandas as pd
import pyogrio

from model_v0 import GROUPS, GROUP_NAMES
from scenario_ranges import ALL

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'data/processed'
OUT = ROOT / 'outputs'
FILE = OUT / 'interwar_poland.gpkg'
CRS = 3035
WARSAW = 'ŚRÓDMIEJSKO-WARSZAWSKI'


def register_details(frame):
    """Attach the printed row and the modern type to each PRNG point."""
    fixes = pd.read_csv(ROOT/'config/prng_coordinates.csv')
    moves = pd.read_csv(ROOT/'config/prng_relocations.csv')
    ocr = pd.read_csv(ROOT/'config/register_ocr.csv')
    source = pd.concat([fixes,moves[moves.accepted],ocr],ignore_index=True)
    points = gpd.GeoSeries(gpd.points_from_xy(source.lon,source.lat),crs=4326).to_crs(3035)
    source['x'],source['y'] = points.x.round(1),points.y.round(1)
    source['pop21'] = source['pop']
    keys = ['vol','name','quality','pop21','x','y']
    subset = frame.loc[frame.quality.str.startswith('PRNG',na=False),keys].reset_index()
    joined = subset.merge(source,on=keys,validate='1:1')
    if len(joined) != len(source) or len(joined) != len(subset):
        raise ValueError('Register and settlement export disagree')
    return {int(r['index']):[r['record'],r['type'],r['modern'],r['vol'],r['page'],int(r['row'])]
            for r in joined.to_dict('records')}


def settlement_sources(frame):
    """Align the census transcription with the one-based settlement record IDs."""
    sources = pd.read_csv(OUT/'coverage/settlement_sources.csv').set_index('record', verify_integrity=True)
    sources.index -= 1
    expected = frame.index[~frame.quality.isin(['gmina seat', 'city centre', 'city remainder'])]
    if not sources.index.equals(expected) or not frame.loc[expected, 'vol'].eq(sources.vol).all():
        raise ValueError('Settlement source ledger is out of sync')
    margins = pd.read_csv(OUT/'coverage/settlement_margins.csv').set_index('record', verify_integrity=True)
    margins.index -= 1
    if not margins[sources.columns].equals(sources) or not margins.pop21.eq(frame.loc[expected,'pop21']).all():
        raise ValueError('Settlement margin ledger is out of sync')
    return margins


def settlements():
    rows = pd.read_csv(DATA / 'localities_1931_downscaled.csv', low_memory=False)
    register = register_details(rows)
    sources = settlement_sources(rows)
    rows['source_page'] = sources.page
    rows['source_row'] = sources.row.astype('Int64')
    rows['source_method'] = sources.method
    rows['religion_fit'] = sources.religion
    rows['nationality_fit'] = sources.nationality
    rows['unstated_redistributed'] = sources.unstated_redistributed.astype('Int64')
    rows['prng_record'] = rows.index.map({i:entry[0] for i,entry in register.items()})
    rows.insert(0, 'record', rows.index + 1)
    rows.insert(1, 'point_type', rows.quality.where(
        rows.quality.isin(['gmina seat', 'city centre', 'city remainder']), 'settlement'))
    rows.insert(2, 'best_pop', rows[[f'best_{g}' for g in GROUPS]].sum(axis=1).round(1))
    rows.insert(3, 'records_here', rows.groupby(['x', 'y']).record.transform('size'))
    return gpd.GeoDataFrame(rows, geometry=gpd.points_from_xy(rows.x, rows.y), crs=CRS)


def districts():
    boundaries = gpd.read_file(DATA / 'powiats_1934.gpkg').dropna(subset=['voiv'])
    boundaries.loc[boundaries.voiv == 'M. ST. WARSZAWA', 'powiat'] = WARSAW
    geometry = boundaries.dissolve(by=['powiat', 'voiv'], as_index=False).to_crs(CRS)
    identity = pd.read_csv(DATA / 'model_v2_identity.csv')
    wide = identity.pivot(index=['powiat', 'voiv'], columns='group', values=ALL + ['low', 'high'])
    wide.columns = [f'{s}_{g}' for s, g in wide.columns]
    coverage = pd.read_csv(OUT / 'coverage/districts.csv').rename(columns={
        'best': 'best_pop', 'gmina seat': 'gmina_seats', 'city centre': 'city_centres'})
    for table in (coverage, wide.reset_index()):
        geometry = geometry.merge(table, on=['powiat', 'voiv'], how='outer', validate='1:1')
    if geometry.isna().any().any():
        raise ValueError('District geometry, coverage and model keys must match exactly')
    methods = pd.read_csv(OUT / 'validation/district_margins.csv',
                          usecols=['powiat', 'voiv', 'area_method', 'table12_total'])
    geometry = geometry.merge(methods, on=['powiat', 'voiv'], how='left', validate='1:1')
    if geometry.area_method.isna().any():
        raise ValueError('Missing district fit method')
    pooled = pd.read_csv(ROOT / 'research/short1931/pooled.csv').set_index('powiat')
    geometry['area_scope'] = geometry.powiat.map(pooled.scope).fillna('paired')
    geometry['area_note'] = geometry.powiat.map(pooled.reason).fillna('')
    if not geometry.area_method.eq('pooled').equals(geometry.area_scope.isin(['city','rural'])):
        raise ValueError('Rebuild short results audit')
    errors = pd.read_csv(OUT / 'validation/urban_errors.csv')
    return geometry.merge(errors, on=['powiat', 'voiv'], how='left', validate='1:1')


def silesia():
    keys = ['unit', 'section', 'name']
    seats = pd.read_csv(ROOT / 'config/gmina_seats_silesia.csv')
    votes = pd.read_csv(DATA / 'plebiscite1921/gminas.csv')
    election = pd.read_csv(DATA / 'sejm_slaski1930/gminas_1931.csv')
    joined = votes.merge(election, on=keys + ['pop31'], suffixes=('_1921', '_1930'),
                         validate='1:1')
    joined = joined.merge(seats, on=keys, validate='1:1')
    if not len(joined) == len(seats) == len(votes) == len(election):
        raise ValueError('Unmatched Silesian municipality or inconsistent 1931 population')
    return gpd.GeoDataFrame(joined, geometry=gpd.points_from_xy(joined.lon, joined.lat),
                            crs=4326).to_crs(CRS)


def tables():
    for layer in ('wilno_reference', 'wilno_1921_review', 'wilno_municipalities'):
        d = pd.read_csv(OUT / 'coverage' / (layer + '.csv'))
        yield layer, gpd.GeoDataFrame(d, geometry=gpd.points_from_xy(d.x, d.y), crs=CRS)

    for layer, path in {
        'language_1897': DATA / 'census1897_language_uezd.csv',
        'district_base': DATA / 'powiat_base_1931.csv',
        'east_slavic_split': ROOT / 'config/eslav_split.csv',
        'national_estimates': DATA / 'model_v2_national.csv',
        'regional_table11': OUT / 'validation/regional_table11_counts.csv',
        'regional_table12': OUT / 'validation/regional_table12_counts.csv',
        'regional_table12_changes': OUT / 'validation/regional_table12_changes.csv',
        'regional_table12_trial': OUT / 'validation/regional_table12_trial.csv',
        'wilno_table12': ROOT / 'research/wilno/table12_reconstruction.csv',
        'wilno_table12_changes': ROOT / 'research/wilno/table12_changes.csv',
        'wilno_table12_trial': ROOT / 'research/wilno/table12_sensitivity.csv',
        'language_holdout': OUT / 'validation/language_holdout.csv',
        'urban_polish_holdout': OUT / 'validation/urban_polish_holdout.csv',
        'area_identity': OUT / 'validation/area_identity.csv',
        'area_estimates': OUT / 'validation/area_estimates.csv',
        'seat_allocations': OUT / 'coverage/seat_allocations.csv',
        'geocoding_queue': OUT / 'coverage/geocoding_queue.csv',
        'estate_neighbours': OUT / 'coverage/estate_neighbours.csv',
        'growth_collisions': ROOT / 'config/growth_collisions.csv',
        'settlement_municipal': OUT / 'coverage/settlement_municipal.csv',
        'subtraction_review': OUT / 'coverage/subtraction_review.csv',
        'ocr_review': OUT / 'coverage/ocr_review.csv',
        'district_review': OUT / 'coverage/district_review.csv',
        'wikidata_coordinates': ROOT / 'config/wikidata_coordinates.csv',
        'shared_relocations': ROOT / 'config/shared_relocations.csv',
        'prng_relocations': ROOT / 'config/prng_relocations.csv',
        'prng_coordinates': ROOT / 'config/prng_coordinates.csv',
        'neighbour_coordinates': ROOT / 'config/neighbour_coordinates.csv',
        'building_coordinates': ROOT / 'config/building_coordinates.csv',
        'register_ocr': ROOT / 'config/register_ocr.csv',
        'ordered_villages': ROOT / 'config/ordered_villages.csv',
        'ocr_villages': ROOT / 'config/ocr_villages.csv',
        'reviewed_gazetteer': ROOT / 'config/reviewed_gazetteer.csv',
        'combined_matches': ROOT / 'config/combined_matches.csv',
        'repeated_rows': ROOT / 'config/repeated_rows.csv',
        'sequence_coordinates': ROOT / 'config/sequence_coordinates.csv',
        'town_row_review': OUT / 'coverage/town_row_review.csv',
        'unlocated_returns': OUT / 'coverage/unlocated_returns.csv',
    }.items():
        yield layer, pd.read_csv(path, low_memory=False)
    index = pd.read_csv(OUT/'coverage/municipal_points.csv')
    yield 'municipal_index', index.drop(columns=['x','y']).rename(columns={'source_y':'y'})
    d = index.dropna(subset=['reference'])
    yield 'municipal_points', gpd.GeoDataFrame(d,geometry=gpd.points_from_xy(d.x,d.y),crs=CRS)
    for number in (10, 11, 12):
        yield f'census_table_{number}', pd.concat([
            pd.read_csv(f) for f in sorted((DATA / f'tabl{number}').glob('*.csv'))])
    yield 'group_codes', pd.DataFrame({'code': GROUPS, 'label': [GROUP_NAMES[g] for g in GROUPS]})
    yield 'source_notes', pd.DataFrame([
        ('unlocated_returns', '1921 GUS returns linked by name, unit type, population and residential buildings to the provisional municipal index. Join by index_row. Do not add to estimates.'),
        ('municipal_points', 'Provisional GUS aggregates on 1932 boundaries. Approximate locations from mapped 1921 gazetteer rows, Wikidata via Geomelon (CC0), GeoNames and PRNG via Atlas Nazw Miejscowości (CC BY 4.0). Do not add to settlement estimates.'),
        ('wilno_municipalities', 'GUS municipal index part 1, printed populations. GeoNames seats (CC BY 4.0). Overlaps settlement estimates.'),
        ('wilno_reference', 'Modern Wikidata places via Geomelon 1.0.0, CC0. No historical population inferred.'),
        ('wilno_1921_review', 'GUS 1921 gazetteer locations inside four 1934 district polygons. Border assignments unverified. Do not add to estimates.'),
        ('settlements', 'GUS 1921 and 1931 censuses, model v2. Point locations include GeoNames (CC BY 4.0, geonames.org) and Wikidata via Geomelon 1.0.0 (CC0). Selected GUGiK PRNG 2026 coordinates via mbroton/polish-geonames and github.com/rkarwacki/atlasnazw (CC BY 4.0, creativecommons.org/licenses/by/4.0/). Shared points and proxy seats are approximate.'),
        ('districts', 'Kiljański Interwar Poland database (MIT), 1934 boundaries. Warsaw combined. Model v2 estimates, urban errors in percentage points.'),
        ('silesia', '1910 census and 1921 plebiscite from Dziewulski, tableau III. Silesian Sejm election from Gazeta Urzędowa Województwa Śląskiego 1930 nr 22. GeoNames CC BY 4.0.'),
        ('language_1897', 'Demoscope Weekly, 1897 Russian Empire census table XIII. Includes overlapping geographic levels.'),
        ('census tables', 'GUS, 1931 census. Partial OCR. Check status and page before using any counts.'),
        ('ranges', 'Settlement bounds include literal. District bounds exclude literal. Sum each scenario before taking regional ranges.'),
    ], columns=['topic', 'description'])


def build(path):
    points, areas = settlements(), districts()
    sums = points.groupby('powiat').best_pop.sum().sort_index()
    expected = areas.set_index('powiat').mapped.sort_index()
    pd.testing.assert_series_equal(sums, expected, check_names=False, atol=.01, rtol=0)
    for layer, frame in [('districts', areas), ('settlements', points), ('silesia', silesia()), *tables()]:
        if isinstance(frame, gpd.GeoDataFrame):
            if frame.geometry.is_empty.any() or not frame.is_valid.all():
                raise ValueError(f'Invalid geometries in {layer}')
        pyogrio.write_dataframe(frame, path, layer=layer, driver='GPKG')
        if pyogrio.read_info(path, layer=layer)['features'] != len(frame):
            raise ValueError(f'Row count mismatch for {layer}')
        print(layer, len(frame))
    with sqlite3.connect(path) as db:
        db.execute('CREATE UNIQUE INDEX settlement_record ON settlements(record)')
        db.execute('CREATE INDEX settlement_district ON settlements(powiat)')
        if db.execute('PRAGMA integrity_check').fetchone() != ('ok',):
            raise ValueError('SQLite integrity check failed')
        if db.execute('PRAGMA foreign_key_check').fetchall():
            raise ValueError('Invalid GeoPackage references')


if __name__ == '__main__':
    with TemporaryDirectory(dir=OUT) as tmp:
        target = Path(tmp) / FILE.name
        build(target)
        target.replace(FILE)
