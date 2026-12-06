"""The 1931 gminas of Polish Upper Silesia with their 1910 languages and 1921
plebiscite votes (plebiscite1921.py): each gmina of the six powiats
(Katowice, Lubliniec, Pszczyna, Rybnik, Świętochłowice, Tarnowskie Góry;
part 2 of the 1931 gmina index) is matched to the plebiscite's communes and
manors.

Matching, within the arrondissements that went to make the powiat (the
powiat's own first, then its neighbours: Rybnik took communes of Racibórz
and Toszek-Gliwice, Świętochłowice of Bytom and Katowice):
  1. the name as printed, spaces and punctuation aside (the OCR splits
     letter-spaced names: 'C zark ó w'), the words in any order ('Stary
     Bieruń' for 'Bieruń Stary');
  2. the same without diacritics;
  3. a close spelling (difflib ratio >= 0.85, same first letter) whose
     qualifiers agree: Dolne, Górne, Wielkie, Małe, Nowe, Stare and the like
     must be in both or neither (Marklowice Dolne is not Marklowice Górne).
The manors of the same name in the same arrondissement go with the commune:
by 1931 they were part of it.  config/plebiscite1921_gminas.csv gives the
rest by hand (renamed gminas: Jastrzębie for Jastrząb, Brzeziny Śląskie;
gminas made of several communes: Rozdzień-Szopienice; colonies and mines
voting apart: Charlotengrube in Rydułtowy); a row there replaces the match.

Output: data/processed/plebiscite1921/gminas.csv: unit, section, name, the
entries matched (arrondissement and number), their summed 1910 figures and
votes, and how they were matched.
"""
import difflib
import itertools
import os
import re
import unicodedata

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLEB = os.path.join(ROOT, 'data', 'processed', 'plebiscite1921')
MANUAL = os.path.join(ROOT, 'config', 'plebiscite1921_gminas.csv')
COLS = ['pl10', 'de10', 'tot10', 'v_pl', 'v_de', 'v_tot']
# 1932 unit -> arrondissements (plebiscite1921.ARRONDISSEMENTS numbering), own first
ARR = {'pszczynski': [14, 6], 'rybnicki': [18, 16, 20, 21], 'lubliniecki': [11, 17, 19],
       'tarnogorski': [19, 2, 20, 11], 'swietochlowicki': [2, 6, 21], 'katowicki': [6, 21, 14, 2]}
QUAL = {'dolne': 'd', 'dolny': 'd', 'dolna': 'd', 'nieder': 'd', 'gorne': 'g', 'gorny': 'g', 'gorna': 'g',
        'ober': 'g', 'wielkie': 'w', 'wielki': 'w', 'wielka': 'w', 'gross': 'w', 'male': 'm', 'maly': 'm',
        'mala': 'm', 'klein': 'm', 'nowe': 'n', 'nowy': 'n', 'nowa': 'n', 'neu': 'n', 'stare': 's',
        'stary': 's', 'stara': 's', 'alt': 's', 'srednie': 'sr', 'mittel': 'sr'}


def strip(s):
    return ''.join(c for c in unicodedata.normalize('NFD', s) if unicodedata.category(c) != 'Mn').replace('ł', 'l')


def polish(name):
    """The Polish name of an entry: before the German one in brackets, OCR
    marks and leaders dropped."""
    n = str(name).replace('AY', 'W')
    n = re.split(r'\(', n)[0] if not n.lstrip().startswith('(') else n
    n = re.sub(r'\*+\s*\)?|[:;,.^|•■\'"]+', ' ', n)
    return re.sub(r'\s+', ' ', n).strip()


def key(s):
    return re.sub(r'[^\w]', '', s.lower())


def keys_1931(name):
    words = re.sub(r'[^\w\s-]', ' ', name.lower()).replace('-', ' ').split()
    if len(words) > 3:
        return {''.join(words)}
    return {''.join(p) for p in itertools.permutations(words)}


def quals(s):
    return {QUAL[w] for w in re.findall(r'\w+', strip(s.lower())) if w in QUAL}


def auto_match(g, d):
    rows = []
    d = d.copy()
    d['pk'] = d.name.map(polish).map(key)
    d['pks'] = d.pk.map(strip)
    d['pq'] = d.name.map(lambda n: quals(str(n)))
    for r in g.itertuples():
        ks = keys_1931(r.name)
        kss = {strip(k) for k in ks}
        q = quals(r.name)
        hit = how = None
        for a in ARR[r.unit]:
            c = d[(d.arr_no == a) & (d.section != 'domains')]
            m = c[c.pk.isin(ks)]
            if len(m) == 0:
                m = c[c.pks.isin(kss)]
            if len(m):
                hit, how = m.iloc[0], 'name'
                break
        if hit is None:
            for a in ARR[r.unit]:
                c = d[(d.arr_no == a) & (d.section != 'domains')]
                best = (0, None)
                for i, x in c.iterrows():
                    if not x.pks or x.pks[0] != strip(r.name.lower())[0] or x.pq != q:
                        continue
                    s = max(difflib.SequenceMatcher(None, x.pks, k).ratio() for k in kss)
                    if s > best[0]:
                        best = (s, i)
                if best[0] >= 0.85:
                    hit, how = c.loc[best[1]], f'close spelling ({best[0]:.2f})'
                    break
        if hit is None:
            rows.append({'unit': r.unit, 'section': r.section, 'name': r.name, 'entries': '', 'how': 'unmatched'})
            continue
        # the commune's manors (same name, same arrondissement)
        dm = d[(d.arr_no == hit.arr_no) & (d.section == 'domains') & ((d.pk == hit.pk) | (d.pks == hit.pks))]
        ent = [f'{int(hit.arr_no)}:{int(hit.no) if pd.notna(hit.no) else "p" + str(hit.page) + "y" + str(hit.y)}']
        ent += [f'{int(x.arr_no)}:{int(x.no)}' for x in dm.itertuples() if pd.notna(x.no)]
        rows.append({'unit': r.unit, 'section': r.section, 'name': r.name, 'entries': ' '.join(ent),
                     'how': how + (f' + {len(dm)} manor(s)' if len(dm) else '')})
    return pd.DataFrame(rows)


def entry_index(d):
    idx = {}
    for i, x in d.iterrows():
        k = f'{int(x.arr_no)}:{int(x.no)}' if pd.notna(x.no) else f'{int(x.arr_no)}:p{x.page}y{x.y}'
        idx.setdefault(k, []).append(i)
    return idx


def main():
    d = pd.read_csv(os.path.join(PLEB, 'communes.csv'))
    g = pd.read_csv(os.path.join(ROOT, 'data', 'processed', 'gmin1931', 'gminy_cz2.csv'))
    g = g[g.unit.isin(list(ARR))][['unit', 'section', 'name', 'pop31', 'area']]
    m = auto_match(g, d)
    if os.path.exists(MANUAL):
        man = pd.read_csv(MANUAL, dtype=str).fillna('')
        for r in man.itertuples():
            sel = (m.unit == r.unit) & (m.name == r.name)
            if not sel.any():
                raise ValueError(f'{r.unit} {r.name}: no such 1931 gmina')
            m.loc[sel, ['entries', 'how']] = [r.entries, 'by hand: ' + r.note]
    idx = entry_index(d)
    out = []
    for r in m.itertuples():
        rec = r._asdict()
        rec.pop('Index')
        ids = r.entries.split()
        rows = []
        for e in ids:
            if e not in idx:
                raise ValueError(f'{r.unit} {r.name}: no entry {e}')
            if len(idx[e]) > 1:
                raise ValueError(f'{r.unit} {r.name}: entry {e} is ambiguous')
            rows.append(idx[e][0])
        sub = d.loc[rows]
        for c in COLS:
            rec[c] = sub[c].sum(min_count=1) if len(sub) else float('nan')
        rec['names_1921'] = ' + '.join(polish(x) for x in sub.name)
        rec['flags'] = '; '.join(f'{polish(x.name)}: {x.flag}' for x in sub.itertuples() if isinstance(x.flag, str))
        out.append(rec)
    o = pd.DataFrame(out).merge(g, on=['unit', 'section', 'name'], how='left')
    # an entry used twice is a matching error, unless shared by hand
    used = pd.Series([e for s in o.entries for e in s.split()])
    twice = used[used.duplicated()].unique()
    if len(twice):
        print('entries matched to more than one gmina:', ', '.join(twice))
        for e in twice:
            print('   ', e, o[o.entries.str.split().map(lambda s: e in s)].name.tolist())
    o.to_csv(os.path.join(PLEB, 'gminas.csv'), index=False)
    s = o.assign(matched=o.entries != '').groupby('unit').apply(
        lambda x: pd.Series({'gminas': len(x), 'matched': x.matched.sum(),
                             'pop31': x.pop31.sum(), 'pop31_matched': x.pop31[x.matched].sum()}),
        include_groups=False)
    print(s.to_string())
    print(o[o.how.str.startswith('close')][['unit', 'name', 'names_1921', 'how']].to_string())
    print(o[o.how == 'unmatched'][['unit', 'section', 'name', 'pop31']].to_string())


if __name__ == '__main__':
    main()
