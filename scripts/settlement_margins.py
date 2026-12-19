"""Trace the actual religion and nationality constraints used by the local fit."""
import numpy as np
import pandas as pd

from downscale_localities import load_localities
from gazetteer_checks import DATA

OUT = DATA.parents[1]/'outputs/coverage'
KEY = ['vol','page','row']


def report():
    sources = pd.read_csv(OUT/'settlement_sources.csv')
    fields = ['pop','ok_rel','ok_nat','religion_sum','nationality_sum','verified','check']
    rows = pd.concat([frame[KEY+fields] for frame in load_localities()[0]], ignore_index=True)
    links = sources.merge(rows, on=KEY, how='left', validate='1:1')
    if links['pop'].isna().any() or not (links.ok_rel | links.ok_nat).all():
        raise ValueError('Missing model input for a mapped settlement')
    for col, flag in [('religion','ok_rel'), ('nationality','ok_nat')]:
        links[col] = np.select([~links[flag], links[col+'_sum'].eq(links['pop'])],
                               ['unused','balanced'],default='rescaled')
    frame = pd.read_csv(DATA/'localities_1931_downscaled.csv', usecols=['pop21','nat_unk'])
    model = frame.iloc[links.record.to_numpy()-1].reset_index(drop=True)
    if not model.pop21.eq(links['pop']).all():
        raise ValueError('Settlement source populations disagree')
    links['unstated_redistributed'] = model.nat_unk.fillna(0).where(links.ok_nat,0).astype(int)
    return links.drop(columns=['ok_rel','ok_nat']).rename(columns={'pop':'pop21'})


if __name__ == '__main__':
    data = report()
    data.to_csv(OUT/'settlement_margins.csv', index=False)
    print(data.groupby(['religion','nationality']).pop21.agg(['size','sum']))
