"""Measure changes in the leading group using the same precision as the atlas."""
from pathlib import Path
import pandas as pd

from model_v0 import GROUPS
from scenario_ranges import ALL, ESTIMATES

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'outputs/validation'


def compare(counts):
    result = {}
    for scenario in ALL:
        values = counts.loc[scenario,GROUPS].sort_values(ascending=False,kind='stable')
        if values.sum() <= 0 or values.isna().any():
            raise ValueError('Missing district counts')
        result[scenario] = '|'.join(values.index[values.eq(values.iloc[0])])
        result[scenario+'_margin_pp'] = 100*(values.iloc[0]-values.iloc[1])/values.sum()
    winners = {result[s] for s in ESTIMATES}
    result['status'] = ('varies' if len(winners)>1 else
                        'baseline_only' if result['literal'] not in winners else 'same')
    return result


def audit():
    full = pd.read_csv(ROOT/'data/processed/model_v2_identity.csv')
    rows = []
    for district, data in full.groupby('powiat'):
        counts = data.set_index('group')[ALL].T
        rows.append(dict(powiat=district,area='base',**compare(counts)))
    areas = pd.read_csv(OUT/'area_identity.csv')
    for (district, area), data in areas.groupby(['powiat','area']):
        rows.append(dict(powiat=district,area=area,**compare(data.set_index('scenario'))))
    return pd.DataFrame(rows)


if __name__ == '__main__':
    report = audit()
    report.round(6).to_csv(OUT/'plurality_changes.csv',index=False)
    print(pd.crosstab(report.area,report.status))
