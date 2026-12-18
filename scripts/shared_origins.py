"""Compare grouped 1921 source labels at a single mapped coordinate."""
import numpy as np
import pandas as pd

from gmina_growth import key
from settlement_plurality import ALL, COLS, GROUPS, OUT, ROOT, classify

FIELDS = ['vol','powiat_1921','gmina','pop21','x','y',*COLS]


def origins(frame):
    rows = frame[frame.duplicated(['x','y'],keep=False) & frame.pop21.notna()].copy()
    rows['record'] = rows.index+1
    rows['district'] = rows.vol+'|'+rows.powiat_1921.map(key)
    names = rows.gmina.fillna('').str.strip()
    rows['municipality'] = names.mask(names.str.match(r'^I{1,3}\.\s|^\(towns\)$'),'').map(key)
    points = rows.groupby(['x','y'],sort=False)
    districts = points.district.transform('nunique').gt(1)
    municipalities = (points.municipality.transform('nunique').gt(1) &
                      points.municipality.transform('min').ne(''))
    # Compare districts first. Compare municipalities only when every label is usable.
    rows['level'] = np.where(districts,'district','municipality')
    rows['origin'] = rows.district.where(districts,rows.municipality)
    rows['first_record'] = points.record.transform('min')
    rows = rows[districts | municipalities].copy()
    rows['label'] = rows.powiat_1921.where(districts,names)
    groups = rows.groupby(['first_record','origin'],sort=False)
    result = groups.agg(level=('level','first'),vol=('vol','first'),powiat_1921=('powiat_1921','first'),
                        label=('label','first'),pop21=('pop21','sum'),
                        records=('record',lambda ids:'|'.join(map(str,ids)))).reset_index()
    values = np.rint(rows[COLS].to_numpy()*10).astype(np.int64)
    combined = np.zeros((len(result),len(COLS)),dtype=np.int64)
    np.add.at(combined,groups.ngroup().to_numpy(),values)
    codes,_ = classify(combined)
    labels = {code:'|'.join(g for j,g in enumerate(GROUPS) if code & (1<<j)) for code in np.unique(codes)}
    for j,s in enumerate(ALL):
        result[s] = pd.Series(codes[:,j]).map(labels)
    result['best_population'] = combined.reshape(len(result),len(ALL),len(GROUPS))[:,ALL.index('best')].sum(axis=1)/10
    leaders = result.groupby('first_record')[ALL].transform('nunique')
    result['best_differs'] = leaders.best.gt(1)
    result['any_differs'] = leaders.gt(1).any(axis=1)
    return result.drop(columns='origin').sort_values('first_record',kind='stable').reset_index(drop=True)


def audit():
    return origins(pd.read_csv(ROOT/'data/processed/localities_1931_downscaled.csv',usecols=FIELDS))


if __name__ == '__main__':
    report = audit()
    report.to_csv(OUT/'shared_origins.csv',index=False)
    print(report.drop_duplicates('first_record').groupby('level').agg(
        locations=('first_record','size'), best=('best_differs','sum'), any_scenario=('any_differs','sum')))
