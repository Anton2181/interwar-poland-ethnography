"""Measure how the index shortfall threshold affects the 1921 coverage ratio."""
import pandas as pd

from coverage_model import DATA, denominators, district_index


def compare():
    index = district_index()
    base = pd.read_csv(DATA.parent/'powiat_base_1931.csv').set_index('powiat')
    rows = pd.read_csv(DATA.parent/'localities_1931_powiats.csv').set_index('powiat')
    rows = rows[rows.method.isin(['powiat','voivodeship'])]
    result = rows[['pop21_located','pop21_gazetteer','pop21_from_1931']].copy()
    for floor in (0,80,85,90,95,100):
        den, _ = denominators(rows.pop21_located,rows.pop21_gazetteer,rows.pop21_from_1931,
                              base,index,index_floor=floor/100)
        result[f'coverage_{floor}'] = 100*rows.pop21_located/den
    return result[result.coverage_0.ne(result.coverage_100)].sort_index()


if __name__ == '__main__':
    compare().round(4).to_csv(DATA.parents[2]/'outputs/coverage/thresholds.csv')
