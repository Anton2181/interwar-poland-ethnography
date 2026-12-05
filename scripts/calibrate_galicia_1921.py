"""Religion x nationality crossover in eastern Galicia, 1921, from the
locality gazetteer (Skorowidz miejscowości, t. XIII-XV).

The census published religion and nationality per locality, never their
cross-table.  Inside one village the crossover is bounded:

  Greek Catholics declaring Polish nationality (gc_pl)
      >= Polish - Roman Catholics - Jews not declaring Jewish nationality
         - every other religion                                    (lower)
      <= min(Greek Catholics, Polish)                               (upper)
  Roman Catholics declaring Ruthenian nationality (latynnyky, rc_rus)
      >= Ruthenian - Greek Catholics - Jews not declaring Jewish
         - every other religion                                    (lower)
      <= min(Roman Catholics, Ruthenian)                            (upper)
  Jews (by religion) not declaring Jewish nationality: Jewish religion -
      Jewish nationality, where positive (almost all declared Polish).

Summing village lower bounds gives far tighter limits than powiat totals,
because crossovers in opposite directions in different villages no longer
cancel.  The lower bound is also the "least mixing" estimate: it assumes each
village's Poles are its Roman Catholics as far as the numbers allow.

Usage: python calibrate_galicia_1921.py [tag ...]   (default: the three volumes)
Output: data/processed/skorowidz1921/galicia_1921_crossover_powiat.csv
        data/processed/skorowidz1921/galicia_1921_crossover_localities.csv
"""
import os, sys
import numpy as np, pandas as pd

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
TAGS = ['lwowskie', 'stanislawowskie', 'tarnopolskie', 'krakowskie']   # Kraków: the Lemko powiats
OTHER_REL = ['rel_ev', 'rel_ochr', 'rel_onchr', 'rel_unk']

def bounds(d):
    d = d.copy()
    f = lambda c: d[c].fillna(0)
    jew_out = (f('rel_jew') - f('nat_jew')).clip(lower=0)
    other = sum(f(c) for c in OTHER_REL)
    d['jew_not_jewish'] = jew_out
    d['gc_pl_min'] = (f('nat_pl') - f('rel_rc') - jew_out - other).clip(lower=0)
    d['gc_pl_max'] = np.minimum(f('rel_gc'), f('nat_pl'))
    d['rc_rus_min'] = (f('nat_rus') - f('rel_gc') - jew_out - other).clip(lower=0)
    d['rc_rus_max'] = np.minimum(f('rel_rc'), f('nat_rus'))
    return d

def main():
    tags = sys.argv[1:] or TAGS
    frames = []
    for t in tags:
        p = os.path.join(ROOT, 'data', 'processed', 'skorowidz1921', f'{t}_localities.csv')
        if os.path.exists(p):
            d = pd.read_csv(p)
            d['volume'] = t
            frames.append(d)
    if not frames:
        sys.exit('no assembled Galician volume yet')
    L = pd.concat(frames, ignore_index=True)
    L = L[L['pop'].notna() & (L['pop'] > 0) & L.verified.astype(bool)]
    if 'part_of' in L:
        L = L[L.part_of.isna()]
    L = bounds(L)
    cols = ['pop', 'rel_rc', 'rel_gc', 'rel_jew', 'nat_pl', 'nat_rus', 'nat_jew',
            'jew_not_jewish', 'gc_pl_min', 'gc_pl_max', 'rc_rus_min', 'rc_rus_max']
    P = L.groupby(['volume', 'powiat'])[cols].sum()
    P['n_localities'] = L.groupby(['volume', 'powiat']).size()
    # the same bounds from powiat totals only (all the census tables allow)
    base = ['rel_rc', 'rel_gc', 'rel_jew', 'nat_pl', 'nat_rus', 'nat_jew'] + OTHER_REL
    Pt = bounds(L.groupby(['volume', 'powiat'])[base].sum())
    P['gc_pl_min_from_powiat_totals'] = Pt['gc_pl_min']
    P['rc_rus_min_from_powiat_totals'] = Pt['rc_rus_min']
    P['gc_pl_min_share_of_gc'] = P.gc_pl_min / P.rel_gc
    P['rc_rus_min_share_of_rc'] = P.rc_rus_min / P.rel_rc
    P['jew_not_jewish_share'] = P.jew_not_jewish / P.rel_jew
    od = os.path.join(ROOT, 'data', 'processed', 'skorowidz1921')
    P.round(4).to_csv(os.path.join(od, 'galicia_1921_crossover_powiat.csv'))
    keep = ['volume', 'powiat', 'gmina', 'name', 'kind'] + cols
    L[keep].to_csv(os.path.join(od, 'galicia_1921_crossover_localities.csv'), index=False)
    V = P.groupby(level=0)[cols].sum()
    V['gc_pl_min_share_of_gc'] = V.gc_pl_min / V.rel_gc
    V['rc_rus_min_share_of_rc'] = V.rc_rus_min / V.rel_rc
    V['jew_not_jewish_share'] = V.jew_not_jewish / V.rel_jew
    pd.set_option('display.width', 250); pd.set_option('display.max_columns', 40)
    print(V[['pop', 'rel_rc', 'rel_gc', 'nat_pl', 'nat_rus', 'gc_pl_min', 'gc_pl_max', 'rc_rus_min',
             'rc_rus_max', 'gc_pl_min_share_of_gc', 'rc_rus_min_share_of_rc', 'jew_not_jewish_share']].round(3))
    print(P[['n_localities', 'pop', 'rel_gc', 'gc_pl_min', 'gc_pl_min_from_powiat_totals', 'rc_rus_min',
             'rc_rus_min_from_powiat_totals', 'gc_pl_min_share_of_gc', 'rc_rus_min_share_of_rc']].round(3).to_string())

if __name__ == '__main__':
    main()
