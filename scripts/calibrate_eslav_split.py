"""Bounds for eslav_ukr_share: the Ukrainian share of the local East Slavic
population per powiat, as classified by two censuses that disagree.

  low / high  the 1921 Polish census (nationality) and the 1897 Russian
              census (mother tongue, countryside only), whichever is lower /
              higher
  best        their mean (neither census's classification is preferred;
              see docs/sources_and_parameters.md)

1897 uezds are mapped to 1934 powiats with rough weights (UEZD_WEIGHTS);
the uezd and powiat borders differ, so the 1897 value is approximate.

Output: config/eslav_split.csv
"""
import os
import pandas as pd

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
# demoscope reg of the uezd's rural row -> name
UEZD = {352: 'Brest', 372: 'Kobryn', 781: 'Pinsk', 375: 'Pruzhany', 378: 'Slonim', 366: 'Bielsk',
        246: 'Kovel', 264: 'Rovno', 369: 'Volkovysk', 349: 'Grodno', 778: 'Novogrudok', 788: 'Slutsk'}
# 1934 powiat -> {uezd reg: weight}; rough, from where the powiat's gminas lay in 1897
UEZD_WEIGHTS = {
    'BRZESKI (BRZEŚĆ N.BUG.)': {352: 1.0},
    'KOBRYŃSKI': {372: 1.0},
    'DROHICKI': {372: 0.5, 781: 0.5},          # Drohiczyn from Kobryn uezd; Janów, Motol from Pinsk
    'KOSZYRSKI': {246: 1.0},                    # Kamień Koszyrski: Kovel uezd
    'PIŃSKI': {781: 1.0},
    'STOLIŃSKI': {781: 0.6, 264: 0.4},          # Stolin, Dawidgródek: Pinsk; Wysock area: Rovno uezd
    'ŁUNINIECKI': {781: 0.8, 788: 0.2},         # mostly Pinsk uezd; north-east from Slutsk
    'IWACEWICKI': {378: 0.6, 375: 0.4},         # Kossów: Slonim and Pruzhany uezds
    'PRUŻAŃSKI': {375: 1.0},
    'BIELSKI (BIELSK PODLASKI)': {366: 1.0},
}

def main():
    u = pd.read_csv(os.path.join(ROOT, 'data', 'raw', 'external', 'demoscope1897_agent',
                                 'rural_districts_agent.csv')).set_index('reg')
    s97 = u.Ukrainian / (u.Ukrainian + u.Belarusian)
    b = pd.read_csv(os.path.join(ROOT, 'data', 'processed', 'powiat_base_1931.csv')).set_index('powiat')
    rows = []
    for p, w in UEZD_WEIGHTS.items():
        # weight by each uezd's East Slavic population share in the mix
        es = {r: (u.at[r, 'Ukrainian'] + u.at[r, 'Belarusian']) * x for r, x in w.items()}
        v97 = sum(s97[r] * es[r] for r in w) / sum(es.values())
        v21 = b.at[p, 'nat21_ukr'] / (b.at[p, 'nat21_ukr'] + b.at[p, 'nat21_bel'])
        lo, hi = min(v97, v21), max(v97, v21)
        rows.append({'powiat': p, 'ukr_1921': round(v21, 3), 'ukr_1897': round(v97, 3), 'low': round(lo, 3),
                     'best': round((lo + hi) / 2, 3), 'high': round(hi, 3),
                     'uezds_1897': '+'.join(f'{UEZD[r]}:{x}' for r, x in w.items())})
    df = pd.DataFrame(rows)
    df.to_csv(os.path.join(ROOT, 'config', 'eslav_split.csv'), index=False)
    print(df.to_string(index=False))

if __name__ == '__main__':
    main()
