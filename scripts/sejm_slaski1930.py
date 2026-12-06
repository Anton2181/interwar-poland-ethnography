"""Silesian Sejm election of 11 May 1930 by powiat: the German lists' vote in
the former Prussian part, and the weights it gives the Silesian parameter.

Source: Gazeta Urzędowa Województwa Śląskiego 1930 nr 22 (official results by
powiat and town; data/raw/external/sejm_slaski1930/SOURCE.txt).  The powiat
rows (registered, votes cast, valid votes, and the two German lists: the
Deutsche Sozialistische Arbeitspartei and the Wahlgemeinschaft of the German
Catholic People's Party and the German Party) are in
data/processed/sejm_slaski1930/powiats_may1930.csv; they are checked here
against the printed totals for the voivodeship.

The weights: in each powiat of the former Prussian part, the share of the
voters not of German mother tongue (by the 1931 census) who voted for a
German list,
    h = (German vote share - German mother-tongue share) / (1 - the latter),
divided by its mean over the zone, weighted by the powiat's Roman Catholic
Polish speakers (model_v2_cells.csv).  config/scenarios.yaml takes them as
zones.silesia_prussian, so a powiat whose Polish speakers voted German more
often gets more of silesia_rc_polish_to_de, and the zone's total at a given
value of the parameter stays the same.

Usage: python sejm_slaski1930.py      (prints the check and the weights)
"""
import os
import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PRINTED = {'registered': 665974, 'cast': 605499, 'valid': 601672, 'dsap': 25513, 'wahlgemeinschaft': 180246}
POWIAT = {'Pszczyna': 'PSZCZYŃSKI', 'Rybnik': 'RYBNICKI', 'Katowice (miasto)': 'KATOWICE (MIASTO)',
          'Katowice (powiat)': 'KATOWICKI', 'Królewska Huta': 'CHORZÓW', 'Świętochłowice': 'ŚWIĘTOCHŁOWICKI',
          'Tarnowskie Góry': 'TARNOGÓRSKI', 'Lubliniec': 'LUBLINIECKI'}


def main():
    v = pd.read_csv(os.path.join(ROOT, 'data', 'processed', 'sejm_slaski1930', 'powiats_may1930.csv'))
    for c, t in PRINTED.items():
        s = int(v[c].sum())
        print(f'{c:18s} sum {s:8d}  printed {t:8d}  {"ok" if s == t else "DIFFERS"}')
    v['de_vote'] = (v.dsap + v.wahlgemeinschaft) / v.valid
    v['powiat'] = v.unit.map(POWIAT)
    p = v.dropna(subset=['powiat']).copy()
    b = pd.read_csv(os.path.join(ROOT, 'data', 'processed', 'powiat_base_1931.csv')).set_index('powiat')
    c = pd.read_csv(os.path.join(ROOT, 'data', 'processed', 'model_v2_cells.csv'))
    rc_pl = c[(c.rel == 'rc') & (c.lang == 'pl')].groupby('powiat').est.sum()
    p['de_mt31'] = p.powiat.map(b.lang31_de / b.pop31)
    p['h'] = (p.de_vote - p.de_mt31) / (1 - p.de_mt31)
    p['rc_pl'] = p.powiat.map(rc_pl)
    p['weight'] = p.h / np.average(p.h, weights=p.rc_pl)
    t = p[['valid', 'dsap', 'wahlgemeinschaft']].sum()
    print(f'former Prussian part: German lists {(t.dsap + t.wahlgemeinschaft) / t.valid:.3f} of valid votes')
    print(p[['powiat', 'valid', 'de_vote', 'de_mt31', 'h', 'rc_pl', 'weight']].round(3).to_string(index=False))
    print('\nzones.silesia_prussian:')
    for r in p.sort_values('powiat').itertuples():
        print(f'    {r.powiat}: {r.weight:.2f}')


if __name__ == '__main__':
    main()
