"""Choose district population denominators when gazetteer coverage is low."""
from pathlib import Path

import pandas as pd

from gmina_growth import unit_of, voiv_key

DATA = Path(__file__).resolve().parents[1] / 'data/processed/gmin1931'


def district_index():
    frames = []
    for part in (1, 2, 3):
        checks = pd.read_csv(DATA / f'check_cz{part}.csv')
        totals = pd.read_csv(DATA / f'powiaty_cz{part}.csv')
        units = totals[(totals.level == 'powiat') & (totals.section == 'all')]
        # City counties may be printed separately from the district table.
        municipalities = pd.read_csv(DATA / f'gminy_cz{part}.csv')
        regions = pd.concat([units, municipalities])[['unit', 'voiv']].drop_duplicates()
        rows = checks[checks.section == 'all'].merge(regions, on='unit')
        rows['vk'] = rows.voiv.map(voiv_key)
        rows['part'] = part
        frames.append(rows)
    return pd.concat(frames).drop_duplicates(['vk', 'unit'], keep=False).set_index(['vk', 'unit'])


def denominators(located, gazetteer, regional, base, index, tolerance=.01, index_floor=.90):
    """Check incomplete reconstructions against regional growth and the municipal index."""
    fallback = gazetteer < .8 * regional
    result = gazetteer.where(~fallback, regional).copy()
    reports = []
    for district in located.index:
        row = base.loc[district]
        key = voiv_key(row.voiv), unit_of(district)
        regional_fallback = fallback[district]
        if not regional_fallback:
            if key not in index.index or not gazetteer[district] < index_floor * index.loc[key].pop21_sum:
                continue
        reason = 'regional_shortfall' if regional_fallback else 'index_shortfall'
        report = dict(powiat=district, trigger=reason, located=located[district], gazetteer=gazetteer[district],
                      regional=regional[district], model31=row.pop31, decision='no_unique_index')
        reports.append(report)
        if key not in index.index:
            continue
        x = index.loc[key]
        diff = abs(x.pop31_sum / row.pop31 - 1)
        report.update(part=x.part, index21=x.pop21_sum, index31=x.pop31_sum,
                      difference31_pct=100 * diff)
        if not (x.ok21 and x.ok31 and x.pop21_t1 == x.pop21_sum and x.n == x.n_t1):
            report['decision'] = 'incomplete_index'
        elif not (diff <= tolerance):
            report['decision'] = 'different_1931_population'
        elif not (x.pop21_sum >= located[district] > 0):
            report['decision'] = 'located_exceeds_index'
        else:
            report['decision'] = 'use_index'
            result.at[district] = x.pop21_sum
    for report in reports:
        report['denominator'] = result[report['powiat']]
    return result, pd.DataFrame(reports)
