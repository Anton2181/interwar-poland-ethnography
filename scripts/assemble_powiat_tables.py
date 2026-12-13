"""Assemble the per-powiat tables of the 1931 voivodeship volumes:
Tabl. 11 (sex x religion) and Tabl. 12 (sex x mother tongue), each for
all areas, towns, towns over 20 000 and countryside.

Input: OCR blocks in page order (data/interim/census1931/<volume>/*.json).
Each powiat is printed as a run of blocks: all areas (T), towns (U),
optionally towns > 20 000 (U20), countryside (R); a town powiat (miasto
wydzielone) has T only.  Segmentation and identification:
  * T = U + R exactly (r-row total) marks a group; U20 sits between U and R;
  * a T block is identified with a powiat of the district dataset
    (Kiljański, 1934 boundaries) by its total population (exact, else within
    1 %, else by name);
  * one missing or unverified member of a (T, U, R) triple is derived from
    the other two.

Usage: python assemble_powiat_tables.py <volume> [<volume> ...]
Output: data/processed/tabl11/<volume>.csv, data/processed/tabl12/<volume>.csv
(long: powiat, area, sex, category, n, status) and a report on stdout.
"""
import glob, json, os, re, sys, unicodedata
import numpy as np, pandas as pd
from rapidfuzz import fuzz

sys.path.insert(0, os.path.dirname(__file__))
from assemble_tabl10 import VOL_TO_VOIV, CITY_VOLUMES

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
REL12 = ['total', 'rc', 'gc', 'orth', 'ev_aug', 'ev_ref', 'ev_uni', 'ev_unsp', 'ochr', 'jew', 'onchr',
         'undet', 'notgiven']
LANG13 = ['total', 'pl', 'ukr', 'rus', 'bel', 'ru', 'cz', 'lit', 'de', 'yi', 'he', 'other', 'notgiven']
LANG14 = ['total', 'pl', 'ukr', 'rus', 'bel', 'tut', 'ru', 'cz', 'lit', 'de', 'yi', 'he', 'other', 'notgiven']
# Polesie prints 13 columns too, in its own order: no "ruski", "tutejszy" after
# Hebrew (checked on Tabl. 10 p052 and Tabl. 12 p058).  A 14th value from pages
# read with 14 columns is a phantom column and is dropped.
LANG_POLESIE = ['total', 'pl', 'ukr', 'bel', 'ru', 'cz', 'lit', 'de', 'yi', 'he', 'tut', 'other', 'notgiven']
# district-dataset margins each OCR column (or column sum) must reproduce
ANCHOR = {11: {'total': 'pop31', 'rc': 'rel31_rc', 'gc': 'rel31_gc', 'orth': 'rel31_orth', 'jew': 'rel31_jew',
               'ochr': 'rel31_ochr', ('ev_aug', 'ev_ref', 'ev_uni', 'ev_unsp'): 'rel31_ev'},
          12: {'total': 'pop31', 'pl': 'lang31_pl', 'ukr': 'lang31_ukr', 'rus': 'lang31_rus',
               'bel': 'lang31_bel', 'ru': 'lang31_ru', 'de': 'lang31_de', 'yi': 'lang31_yi', 'he': 'lang31_he'}}

def norm(s):
    s = unicodedata.normalize('NFKD', (s or '').lower())   # a block with no name read
    return re.sub(r'[^a-z ]', '', ''.join(c for c in s if not unicodedata.combining(c))).strip()

def is_area_label(name):
    n = norm(name)
    return bool(re.match(r'^(miasta|miast|wies|wie)\b', n)) or n.startswith(('w tym', 'miasto o'))

def load(vol, table):
    out = []
    for f in sorted(glob.glob(os.path.join(ROOT, 'data', 'interim', 'census1931', vol, '*.json'))):
        d = json.load(open(f))
        if d.get('table') != table or 'blocks' not in d:
            continue
        for b in d['blocks']:
            v = np.array([[np.nan if x is None else x for x in b[s]] for s in 'rmk'], float)
            out.append({'page': os.path.basename(f), 'name': b['name'], 'v': v, 'ok': bool(b['verified'])})
    return out

def tot(b):
    return b['v'][0, 0]

def eq(a, b):
    return not np.isnan(a) and not np.isnan(b) and a == b

def segment(blocks):
    """List of groups {T, U, U20, R} (indices or None)."""
    n, i, groups = len(blocks), 0, []
    while i < n:
        g = {'T': i, 'U': None, 'U20': None, 'R': None}
        t = tot(blocks[i])
        if i + 2 < n and eq(t, tot(blocks[i + 1]) + tot(blocks[i + 2])):
            g.update(U=i + 1, R=i + 2); i += 3
        elif i + 3 < n and eq(t, tot(blocks[i + 1]) + tot(blocks[i + 3])) and \
                tot(blocks[i + 2]) <= tot(blocks[i + 1]):
            g.update(U=i + 1, U20=i + 2, R=i + 3); i += 4
        else:
            # arithmetic unavailable: follow the area labels of the next blocks
            j = i + 1
            labs = []
            while j < n and is_area_label(blocks[j]['name']) and len(labs) < 3:
                labs.append(j); j += 1
            if len(labs) == 2:
                g.update(U=labs[0], R=labs[1])
            elif len(labs) == 3:
                g.update(U=labs[0], U20=labs[1], R=labs[2])
            i = j
        groups.append(g)
    return groups

def identify(groups, blocks, base, report):
    """Attach a district-dataset powiat to each group (or 'VOIVODESHIP')."""
    used = set()
    pops = base.set_index('powiat').pop31
    vtot = pops.sum()
    # A page can start with an orphaned rural block (Lwów p. 68).
    # Reserve exact matches before approximate population or name matches.
    def population(g):
        return g['vals']['total'][0][0, 0] if 'total' in g['vals'] else np.nan

    exact = set(pops)
    for g in sorted(groups, key=lambda g: population(g) not in exact):
        b = blocks[g['T']]
        t = population(g)
        g['powiat'], g['how'] = None, ''
        if not np.isnan(t) and abs(t - vtot) <= 0.002 * vtot:
            g['powiat'], g['how'] = 'VOIVODESHIP', 'pop'
            continue
        cand = [(abs(t - p), k) for k, p in pops.items() if k not in used and not np.isnan(t)]
        cand.sort()
        if cand and cand[0][0] == 0:
            g['powiat'], g['how'] = cand[0][1], 'pop_exact'
        elif cand and cand[0][0] <= 0.01 * pops[cand[0][1]] and \
                (len(cand) == 1 or cand[1][0] > 3 * cand[0][0]):
            g['powiat'], g['how'] = cand[0][1], 'pop_1pct'
        else:
            nm = norm(b['name'])
            town = g['U'] is None and g['R'] is None       # no town/countryside split: town powiat
            sc = sorted(((fuzz.partial_ratio(nm[:6], norm(k)[:8]) + (5 if ('MIASTO' in k) == town else 0), k)
                         for k in pops.index if k not in used), reverse=True)
            if sc and sc[0][0] >= 80:
                g['powiat'], g['how'] = sc[0][1], f'name({sc[0][0]:.0f})'
        if g['powiat']:
            used.add(g['powiat'])
    missing = [k for k in pops.index if k not in used]
    if missing:
        report.append(f'not found: {missing}')

def complete(g, blocks):
    """Values per area with derivations; returns {area: (v, status)}."""
    get = lambda k: blocks[g[k]] if g[k] is not None else None
    T, U, U20, R = get('T'), get('U'), get('U20'), get('R')
    out = {}
    for k, b in (('total', T), ('urban', U), ('urban20k', U20), ('rural', R)):
        if b is not None:
            valid = b['ok'] and np.isfinite(b['v']).all() and (b['v'] >= 0).all()
            out[k] = (b['v'], 'ocr' if valid else 'ocr_unverified')
    good = lambda k: k in out and out[k][1] == 'ocr'
    if U is None and R is None and T is not None:
        return out                                  # town powiat or no split printed
    if good('urban') and good('rural') and not good('total'):
        out['total'] = (out['urban'][0] + out['rural'][0], 'derived_u+r')
    elif good('total') and good('urban') and not good('rural'):
        out['rural'] = (out['total'][0] - out['urban'][0], 'derived_t-u')
    elif good('total') and good('rural') and not good('urban'):
        out['urban'] = (out['total'][0] - out['rural'][0], 'derived_t-r')
    elif all(good(k) for k in ('total', 'urban', 'rural')) and \
            not np.array_equal(out['total'][0], out['urban'][0] + out['rural'][0]):
        for k in ('total', 'urban', 'rural'):
            out[k] = (out[k][0], out[k][1] + '|conflict_t!=u+r')
    # A verified parent and child can still imply a negative sibling.
    # Preserve the source readings and flag the whole inconsistent triple.
    if any(st.startswith('derived_') and (v < 0).any() for v, st in out.values()):
        for area, block in (('total', T), ('urban', U), ('rural', R)):
            if block is None:
                out.pop(area, None)
            else:
                out[area] = (block['v'], 'ocr_unverified|conflict_negative')
    return out

def assemble(vol, table):
    voiv = VOL_TO_VOIV.get(vol)
    blocks = load(vol, table)
    if not blocks:
        return None
    ncols = max(b['v'].shape[1] for b in blocks)
    cats = REL12 if table == 11 else (LANG_POLESIE if vol.startswith('Woj_poleskie') else LANG14 if ncols == 14 else LANG13)
    base = pd.read_csv(os.path.join(ROOT, 'data', 'processed', 'powiat_base_1931.csv'))
    base = base[(base.voiv == voiv) & ~base.powiat.isin(CITY_VOLUMES)]
    report = []
    groups = segment(blocks)
    for g in groups:
        g['vals'] = complete(g, blocks)
    identify(groups, blocks, base, report)
    rows, nchk, nbad = [], 0, 0
    B = base.set_index('powiat')
    for g in groups:
        vals = g['vals']
        p = g['powiat'] or f'?{norm(blocks[g["T"]]["name"])[:20]}'
        for area, (v, st) in vals.items():
            for i, sex in enumerate('rmk'):
                for j, c in enumerate(cats[:v.shape[1]]):
                    rows.append({'volume': vol, 'table': table, 'powiat': p, 'ocr_name': blocks[g['T']]['name'],
                                 'match': g['how'], 'area': area, 'sex': sex, 'category': c,
                                 'n': None if np.isnan(v[i, j]) else int(v[i, j]), 'status': st,
                                 'page': blocks[g['T']]['page']})
        if g['powiat'] in B.index and 'total' in vals:
            v = vals['total'][0][0]
            bad = []
            for k, a in ANCHOR[table].items():
                ks = k if isinstance(k, tuple) else (k,)
                idx = [cats.index(x) for x in ks if x in cats]
                if not idx:                 # a column this volume does not print (Polesie: "ruski")
                    if B.at[g['powiat'], a]:
                        bad.append((ks[0], None, int(B.at[g['powiat'], a])))
                    continue
                x = np.nansum(v[idx]) if not np.isnan(v[idx]).all() else np.nan
                nchk += 1
                if np.isnan(x) or abs(x - B.at[g['powiat'], a]) > max(2, 0.003 * B.at[g['powiat'], a]):
                    bad.append((ks[0], None if np.isnan(x) else int(x), int(B.at[g['powiat'], a])))
            nbad += len(bad)
            if bad:
                report.append(f'{g["powiat"]} ({g["how"]}): differs from district data {bad}')
    df = pd.DataFrame(rows)
    od = os.path.join(ROOT, 'data', 'processed', f'tabl{table}')
    os.makedirs(od, exist_ok=True)
    df.to_csv(os.path.join(od, f'{vol}.csv'), index=False)
    found = sum(1 for g in groups if g['powiat'] and g['powiat'] != 'VOIVODESHIP')
    print(f'== {vol} Tabl. {table}: {len(blocks)} blocks, {len(groups)} groups, {found}/{len(base)} powiats '
          f'identified; anchor cells {nchk - nbad}/{nchk} agree')
    for line in report:
        print('   ', line)
    return df

def main():
    for vol in [a for a in sys.argv[1:] if not a.startswith('--')]:
        for t in (11, 12):
            assemble(vol, t)

if __name__ == '__main__':
    main()
