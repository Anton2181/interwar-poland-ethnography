"""Reconcile eligible gazetteer rows and 1931 model outputs independently."""
from pathlib import Path

import numpy as np
import pandas as pd

from downscale_localities import GOODQ, load_localities
from model_v0 import GROUPS

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'data/processed'
OUT = ROOT / 'outputs/coverage'


def residuals(records, pending):
    """Report subtraction results alongside other gaps in the same source group."""
    key = ['vol', 'page', 'row']
    group = ['vol', 'powiat', 'gmina']
    rows = records[records.check.isin(['standard', 'no_margin', 'index_supported', 'missing_population'])].copy()
    rows['missing'] = rows.check.eq('missing_population')
    rows['missing_key'] = (rows.page + '/' + rows.row.astype(str)).where(rows.missing)
    totals = rows.groupby(group, dropna=False).agg(
        group_pop=('pop', 'sum'), group_buildings=('bld', 'sum'),
        missing_rows=('missing', 'sum'))
    gaps = rows[rows.missing].groupby(group, dropna=False).missing_key.agg('|'.join)
    sources = pd.read_csv(OUT/'settlement_sources.csv')
    derived = records[records.method.eq('derived_gmina_total')].copy()
    derived = derived.join(totals.join(gaps), on=group)
    derived = derived.merge(sources[key+['record']], on=key, how='left', validate='1:1')
    derived = derived.merge(pending[key], on=key, how='left', indicator=True, validate='1:1')
    derived['status'] = np.select([derived.record.notna(), derived._merge.eq('both')],
                                  ['mapped', 'pending'], default='outside')
    derived['record'] = derived.record.astype('Int64')
    return derived[group + ['page','row','name','pop','bld','check','status','record',
                            'group_pop','group_buildings','missing_rows','missing_key']
                   ].sort_values('pop', ascending=False, kind='stable')


def component_totals(records):
    """Report each numbered parent and all populated rows inside its block."""
    ledger = pd.read_csv(ROOT/'config/growth_collisions.csv')
    groups = ledger[ledger.decision.isin(['parent','component'])]
    evidence = []
    for index_row, pair in groups.groupby('index_row'):
        parent, = pair[pair.linked].itertuples()
        last, = pair[~pair.linked].itertuples()
        block = records[records.vol.eq(parent.vol) & records.page.eq(parent.page)
                        & records.row.between(parent.row,last.row) & records['pop'].notna()].copy()
        children = block.iloc[1:]
        if (not children.check.eq('component').all() or block.iloc[0]['check'] != 'standard'
                or children['pop'].sum() != parent.pop21):
            raise ValueError(f'Check settlement count for {parent.index_name}')
        block['index_row'] = index_row
        block['parent_row'] = parent.row
        evidence.append(block)
    return pd.concat(evidence, ignore_index=True)


def gazetteer():
    audit = []
    rows = pd.concat(load_localities(audit)[0], ignore_index=True)
    records = pd.concat(audit, ignore_index=True)
    component_totals(records).to_csv(OUT/"municipal_components.csv", index=False)
    details = records
    records = records.drop(columns=["method", "bld"])
    counts = pd.crosstab(records.vol, records.check)
    counts.to_csv(OUT / 'source_checks.csv')
    records[records.check == 'index_supported'].to_csv(OUT / 'index_supported.csv', index=False)
    records[records.check.isin(['page_subtotal','municipal_total','probable_municipal_total','unsupported_residual','pooled_residual'])].to_csv(
        OUT / 'excluded_totals.csv',index=False)
    rejected = records[records.check.isin(['missing_population', 'sex_mismatch', 'no_margin'])]
    rejected.sort_values(['vol', 'page', 'row']).to_csv(OUT / 'ocr_review.csv', index=False)
    print(counts.sum())
    located = rows.quality.isin(GOODQ) & np.isfinite(rows[['x', 'y']]).all(axis=1)
    pending = rows.loc[~located, ['vol', 'powiat', 'gmina', 'page', 'row', 'name',
                                  'label_ocr', 'kind', 'pop', 'quality', 'gn_name',
                                  'dist_gmina_km']].copy()
    pending.sort_values('pop', ascending=False, kind='stable', inplace=True)
    pending.to_csv(OUT / 'geocoding_queue.csv', index=False)
    residuals(details, pending).to_csv(OUT/'subtraction_review.csv', index=False)
    rows['located'] = located
    rows['pending_pop'] = rows['pop'].where(~located, 0)
    by_vol = rows.groupby('vol').agg(eligible=('pop', 'size'), located=('located', 'sum'),
                                      population=('pop', 'sum'), pending_pop=('pending_pop', 'sum'))
    by_vol['pending'] = by_vol.eligible - by_vol.located
    by_vol['located_pct'] = 100 * (1 - by_vol.pending_pop / by_vol.population)
    by_vol.sort_values('pending_pop', ascending=False).round(2).to_csv(OUT / 'gazetteer.csv')
    print(f'{len(rows):,} eligible rows, {len(pending):,} pending, {pending["pop"].sum():,.0f} people')


def model():
    loc = pd.read_csv(DATA / 'localities_1931_downscaled.csv', low_memory=False)
    ident = pd.read_csv(DATA / 'model_v2_identity.csv')
    counts = pd.crosstab(loc.powiat, loc.quality)
    counts['settlements'] = counts[list(GOODQ)].sum(axis=1)
    totals = ident.groupby(['powiat', 'voiv']).best.sum().reset_index().set_index('powiat')
    if set(totals.index) != set(counts.index):
        raise ValueError('District lists differ between model and locality estimates')
    result = totals.join(counts[['settlements', 'gmina seat', 'city centre']])
    cols = ['best_' + group for group in GROUPS]
    if not np.isfinite(loc[cols + ['x', 'y']]).all().all() or (loc[cols] < 0).any().any():
        raise ValueError('Invalid coordinates or estimates')
    result['mapped'] = loc.groupby('powiat')[cols].sum().sum(axis=1)
    result['city_remainder'] = loc[loc.quality.eq('city remainder')].groupby('powiat')[cols].sum().sum(axis=1).reindex(result.index,fill_value=0)
    population = loc[cols].sum(axis=1)
    def by_district(mask):
        return population.where(mask, 0).groupby(loc.powiat).sum()
    result['seat_pop'] = by_district(loc.quality.eq('gmina seat'))
    result['centre_pop'] = by_district(loc.quality.eq('city centre'))
    result['proxy_pop'] = by_district(loc.quality.str.endswith('proxy'))
    result['settlement_pop'] = by_district(loc.quality.isin(GOODQ))
    components = result[['seat_pop','centre_pop','city_remainder','settlement_pop']]
    if not np.allclose(components.sum(axis=1), result.mapped):
        raise ValueError('Unclassified point population')
    result['settlement_pct'] = 100 * result.settlement_pop / result.best
    result['nonproxy_pct'] = 100 * (result.settlement_pop-result.proxy_pop) / result.best
    result['before_remainder_pct'] = 100 * (result.mapped-result.city_remainder) / result.best
    result['difference'] = result.best - result.mapped
    result['mapped_pct'] = 100 * result.mapped / result.best
    result.sort_values('difference', ascending=False).round(2).to_csv(OUT / 'districts.csv')
    print(result.sum(numeric_only=True).drop('mapped_pct'))


if __name__ == '__main__':
    OUT.mkdir(parents=True, exist_ok=True)
    gazetteer()
    model()
