"""Reconcile each provisional urban estimate with two distinct GUS tables."""
import pandas as pd
from gmina_growth import unit_of, voiv_key
from model_v0 import PROVISIONAL
from short_national import OUT, ROOT


def audit():
    data = ROOT / 'data/processed'
    g = pd.concat([pd.read_csv(data/f'gmin1931/gminy_cz{i}.csv') for i in (1,2,3)])
    g = g[g.section.eq('towns')].copy()
    g['vk'] = g.voiv.map(voiv_key)
    source = pd.read_csv(OUT/'strata.csv')
    areas = pd.read_csv(ROOT/'outputs/validation/area_estimates.csv')
    rows = []
    for district, county in PROVISIONAL.items():
        area = areas[areas.powiat.eq(district)].set_index('area')
        if set(area.area_method) != {'provisional'} or len(area) != 2:
            raise ValueError(district)
        town = area.loc['urban']
        raw = source[source.county.eq(county)].set_index('stratum')
        index = g[g.vk.eq(voiv_key(town.voiv)) & g.unit.eq(unit_of(district))]
        if index.empty or index.pop31.isna().any():
            raise ValueError('Check municipal index for '+district)
        # Compare with keeping the reported urban stratum unchanged and
        # assigning the entire district discrepancy to the rural stratum.
        missing_city = district == 'PŁOCKI'
        export = dict(powiat=district,county=county,
                      towns=' | '.join(index.name), municipal_urban=index.pop31.sum(),
                      short_urban=raw.at['T','pop'],short_rural=raw.at['R','pop'],
                      source_minus_base=raw['pop'].sum()-area.population.sum(),
                      source_type='missing city' if missing_city else raw.at['T','read'],
                      model_urban=town.population, model_minus_index=town.population-index.pop31.sum(),
                      model_polish_pct=100*town.lang_pl/town.population,
                      model_rc_pct=100*town.rel_rc/town.population)
        if missing_city:
            export['estimated_missing_city'] = town.population-raw.at['T','pop']
            export['indexed_city'] = index.loc[index.name.eq('Płock'),'pop31'].item()
        else:
            export['unchanged_town_polish_pct'] = 100*raw.at['T','pl']/raw.at['T','pop']
            export['unchanged_town_rc_pct'] = 100*raw.at['T','rc']/raw.at['T','pop']
        rows.append(export)
    return pd.DataFrame(rows)


if __name__ == '__main__':
    report = audit()
    report.round(5).to_csv(OUT/'provisional_audit.csv',index=False)
    print(report[['powiat','model_urban','model_minus_index']].to_string(index=False))
