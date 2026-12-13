"""Assemble the voivodeship religion x mother-tongue cross-tables (Tabl. 10)
from per-page OCR output and check them against the table's own structure.

Tabl. 10 has up to four sections: all areas ("Miasta i wieś razem"), towns
("Miasta razem"), towns over 20 000, and countryside ("Wieś").  Each section
holds an "Ogółem" block plus one block per religion; each block is r/m/k rows
over the language columns.

Checks and repairs, in order:
  * religion names are canonicalised by fuzzy match;
  * sections come from the OCR'd section headings; where none were read they
    are inferred (a religion repeating starts a new section; a block equal to
    total - towns is countryside);
  * all areas = towns + countryside, cell by cell, fills one missing or
    unverified member of each (total, urban, rural) triple;
  * a sub-section cell may not exceed its parent section's cell; a
    phantom leading 1 (rule fragment read as a digit) is dropped when that
    restores the bound and the block's arithmetic;
  * Ogółem = sum of religion blocks; an Ogółem that disagrees is replaced by
    the sum when all its religion blocks are verified, otherwise flagged.

Blocks the OCR could not read are taken from config/tabl10_manual.csv (the
"razem" row read from the scan; m and k are left empty), after checking that
each row adds up; they replace the OCR's blocks and count as verified.

Usage: python assemble_tabl10.py <volume> [--cols N]
Output: data/processed/tabl10/<volume>.csv (long format) and a report on stdout.
"""
import glob, json, os, re, sys
import numpy as np, pandas as pd
from rapidfuzz import fuzz

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
REL_NAMES = {
    'total': ['ogółem', 'ogolem', 'total'],
    'rc': ['rzymskokatolickie i ormiańskokatolickie', 'rzymskokatolickie'],
    'gc': ['greckokatolickie i obrządek wschodni kościoła katolickiego', 'greckokatolickie'],
    'orth': ['prawosławne'],
    'ev_aug': ['ewangelickoaugsburskie', 'ewangelickoaugsbur'],
    'ev_ref': ['ewangelickoreformowane', 'ewangelickoreformo'],
    'ev_uni': ['ewangelickounijne'],
    'ev_unsp': ['ewangelickie bez bliższego określenia', 'ewangelickie bez bliż'],
    'ochr': ['inne chrześcijańskie', 'autres confessions chrétiennes'],
    'jew': ['mojżeszowe', 'mojzeszowe'],
    'onchr': ['inne niechrześcijańskie', 'inne niechrześcijań'],
    'undet': ['nie określone oraz bezwyznaniowi', 'nie określone oraz'],
    'notgiven': ['nie podane'],
}
LANG13 = ['total', 'pl', 'ukr', 'rus', 'bel', 'ru', 'cz', 'lit', 'de', 'yi', 'he', 'other', 'notgiven']
LANG14 = ['total', 'pl', 'ukr', 'rus', 'bel', 'ru', 'cz', 'lit', 'de', 'yi', 'he', 'tut', 'other', 'notgiven']
# Polesie prints 13 columns too, in its own order: no "ruski", "tutejszy" after
# Hebrew (checked on Tabl. 10 p052 and Tabl. 12 p058).  A 14th value from pages
# read with 14 columns is a phantom column and is dropped.
LANG_POLESIE = ['total', 'pl', 'ukr', 'bel', 'ru', 'cz', 'lit', 'de', 'yi', 'he', 'tut', 'other', 'notgiven']
SECTIONS = ['total', 'urban', 'urban20k', 'rural']

def canon(name):
    t = (name or '').lower()
    t = re.sub(r'[^a-ząćęłńóśźż ]', '', t).strip()
    t = t.replace('kalol', 'katol').replace('fwang', 'ewang').replace('kkwang', 'ewang')
    t = re.sub(r'^[jJ]nne', 'inne', t).replace('jane ', 'inne ')
    best, score = None, 0
    for k, alts in REL_NAMES.items():
        for a in alts:
            s = fuzz.partial_ratio(t, a) if len(t) >= 6 else fuzz.ratio(t, a)
            if s > score:
                best, score = k, s
    if 'niechrz' in t:
        return 'onchr'
    if t.startswith('ewangelickie bez') or 'bez bli' in t:
        return 'ev_unsp'
    return best if score >= 70 else None

def load_blocks(vol):
    files = sorted(glob.glob(os.path.join(ROOT, 'data', 'interim', 'census1931', vol, '*.json')))
    out = []
    for f in files:
        with open(f, encoding='utf-8') as source:
            d = json.load(source)
        if d.get('table') != 10 or 'blocks' not in d:
            continue
        for i, b in enumerate(d['blocks']):
            section, rel = b.get('section'), canon(b['name'])
            # Kielce p. 58 reads 'Mlasta i wieś'. The total and district
            # population agree exactly. Do not propagate 'rural' to p. 60.
            if (section == 'rural' and len(d.get('section_heads', [])) == 1
                    and re.search(r'\bm[iIl1]asta\s+i\s+wieś\b', d['section_heads'][0][2], re.I)):
                section = 'total'
            # The first block under the large-town heading precedes Roman
            # Catholics and has a blank label, but the total is legible.
            if (vol == 'Woj_kieleckie' and os.path.basename(f) == 'p060.json'
                    and i == 0 and not b['name'] and section == 'urban20k'
                    and b['r'][0] == 526598):
                rel = 'total'
            out.append({'page': os.path.basename(f), 'name': b['name'], 'rel': rel,
                        'section_ocr': section, 'r': b['r'], 'm': b['m'], 'k': b['k'],
                        'verified': b['verified'], 'method': b['method']})
    return out

def assign_sections(blocks):
    sec_i, seen = 0, set()
    for b in blocks:
        ocr_i = SECTIONS.index(b['section_ocr']) if b['section_ocr'] in SECTIONS else -1
        if ocr_i > sec_i:
            sec_i, seen = ocr_i, set()
        elif b['rel'] in seen or (b['rel'] == 'total' and seen):
            # a religion (or Ogółem) repeating starts the next section, whatever
            # the OCR'd heading says (headings are often missed)
            sec_i, seen = min(sec_i + 1, 3), set()
        b['section'] = SECTIONS[sec_i]
        seen.add(b['rel'])
    return blocks

def arr(b):
    return np.array([b['r'], b['m'], b['k']], dtype=float)

CITY_VOLUMES = {'WILNO (MIASTO)', 'POZNAŃ (MIASTO)', 'LWÓW (MIASTO)', 'KRAKÓW (MIASTO)', 'ŁÓDŹ (MIASTO)'}
VOL_TO_VOIV = {'Woj_białostockie': 'BIAŁOSTOCKIE', 'Woj_kieleckie': 'KIELECKIE', 'Woj_krakowskie': 'KRAKOWSKIE',
               'Woj_lubelskie': 'LUBELSKIE', 'Woj_lwowskie': 'LWOWSKIE', 'Woj_nowogródzkie': 'NOWOGRÓDZKIE',
               'Woj_nowogrodzkie': 'NOWOGRÓDZKIE', 'Woj_poleskie': 'POLESKIE', 'Woj_pomorskie': 'POMORSKIE',
               'Woj_poznańskie': 'POZNAŃSKIE', 'Woj_stanisławowskie': 'STANISŁAWOWSKIE',
               'Woj_tarnopolskie': 'TARNOPOLSKIE', 'Woj_warszawskie': 'WARSZAWSKIE',
               'Woj_wileńskie': 'ZIEMIA WILEŃSKA', 'Woj_wołyńskie': 'WOŁYŃSKIE', 'Woj_łódzkie': 'ŁÓDZKIE',
               'Woj_śląskie': 'ŚLĄSKIE'}

def anchor_totals(vol):
    """Voivodeship margins from the independent district dataset (excluding
    cities that have their own volume)."""
    voiv = VOL_TO_VOIV.get(vol)
    if voiv is None:
        return None
    b = pd.read_csv(os.path.join(ROOT, 'data', 'processed', 'powiat_base_1931.csv'))
    b = b[(b.voiv == voiv) & ~b.powiat.isin(CITY_VOLUMES)]
    return b.sum(numeric_only=True)

def close(a, b, tol=0.003):
    return abs(a - b) <= tol * max(abs(b), 50)

def anchor_check(vol, tab, lang, report):
    A = anchor_totals(vol)
    if A is None:
        return
    O = tab.get(('total', 'total'))
    if O is not None:
        r = dict(zip(lang, O['v'][0]))
        pairs = [('total', 'pop31'), ('pl', 'lang31_pl'), ('ukr', 'lang31_ukr'), ('rus', 'lang31_rus'),
                 ('bel', 'lang31_bel'), ('ru', 'lang31_ru'), ('de', 'lang31_de'), ('yi', 'lang31_yi'),
                 ('he', 'lang31_he')]
        bad = [(k, int(r[k]), int(A[a])) for k, a in pairs if k in r and not close(r[k], A[a])]
        report.append(f'anchor: Ogółem (all areas) vs district dataset: '
                      f'{"all match" if not bad else "MISMATCH " + str(bad)}')
        if not bad:
            O['verified'] = True; O['status'] = 'anchor_ok'
        else:
            # compensating digit errors pass every arithmetic check; the
            # external anchor is the only witness, so distrust the block
            O['verified'] = False; O['status'] += '|anchor_mismatch'
    rel_pairs = [('rc', 'rel31_rc'), ('gc', 'rel31_gc'), ('orth', 'rel31_orth'), ('jew', 'rel31_jew'),
                 ('ochr', 'rel31_ochr')]
    for rel, a in rel_pairs:
        e = tab.get(('total', rel))
        if e is None:
            continue
        if close(e['v'][0, 0], A[a]):
            if not e['verified']:
                e['status'] += '|total_col_anchor_ok'
        else:
            e['status'] += f'|total_col_vs_anchor {int(e["v"][0, 0])}!={int(A[a])}'
            e['verified'] = False

def sum_checks(tab, report):
    rels_all = [r for r in REL_NAMES if r != 'total']
    for s in SECTIONS:
        present = [r for r in rels_all if (s, r) in tab]
        if not present:
            continue
        ssum = sum(tab[(s, r)]['v'] for r in present)
        allv = all(tab[(s, r)]['verified'] for r in present)
        missing = [r for r in rels_all if (s, r) not in tab]
        O = tab.get((s, 'total'))
        if O is None:
            if allv and not missing:
                tab[(s, 'total')] = {'v': ssum, 'verified': True, 'status': 'derived_sum', 'page': ''}
            continue
        diff = O['v'] - ssum
        if np.nanmax(np.abs(diff)) == 0:     # NaN: rows a hand-read block lacks
            if not O['verified']:
                O['verified'] = True; O['status'] += '|sum_ok'
            continue
        if O['verified'] and allv and len(missing) == 1 and (diff >= 0).all() and \
                np.all(diff[0] == diff[1] + diff[2]):
            tab[(s, missing[0])] = {'v': diff, 'verified': True, 'status': 'derived_total-others', 'page': ''}
            report.append(f'{s}: recovered {missing[0]} = Ogółem - other religions')
        elif allv and not missing and 'anchor_ok' not in O['status']:
            O.update({'v': ssum, 'status': 'replaced_by_sum', 'verified': True})
            report.append(f'{s}: Ogółem replaced by the sum of its (complete, verified) religion blocks')
        elif 'sum_mismatch' not in O['status']:
            O['status'] += '|sum_mismatch'
            if O['verified'] and 'anchor_ok' not in O['status'] and not allv:
                pass
            elif O['verified'] and 'anchor_ok' not in O['status']:
                O['verified'] = False
            report.append(f'{s}: Ogółem - sum(religions) r-row = {[int(x) if np.isfinite(x) else None for x in diff[0]]} missing {missing}')

def area_checks(tab):
    rels = dict.fromkeys(r for _, r in tab)
    good = lambda e: e is not None and e['verified']
    for r in rels:
        T, U, R = (tab.get((s, r)) for s in ('total', 'urban', 'rural'))
        if good(U) and good(R) and not good(T):
            tab[('total', r)] = {'v': U['v'] + R['v'], 'verified': True, 'status': 'derived_u+r', 'page': ''}
        elif good(T) and good(U) and not good(R):
            d = T['v'] - U['v']
            if not (d < 0).any():          # NaN (sexes of hand-read rows) is not negative
                tab[('rural', r)] = {'v': d, 'verified': True, 'status': 'derived_t-u', 'page': ''}
        elif good(T) and good(R) and not good(U):
            d = T['v'] - R['v']
            if not (d < 0).any():
                tab[('urban', r)] = {'v': d, 'verified': True, 'status': 'derived_t-r', 'page': ''}
        elif good(T) and good(U) and good(R) and not np.allclose(T['v'], U['v'] + R['v'], equal_nan=True):
            for e in (T, U, R):
                if 'conflict' not in e['status']:
                    e['status'] += '|conflict_t!=u+r'

def arith_ok(v):
    """Row sums (total column = sum of languages) and r = m + k, exactly."""
    return bool(np.all(v[:, 1:].sum(axis=1) == v[:, 0]) and np.all(v[0] == v[1] + v[2]))

def strip_one(x):
    s = str(int(x))
    return int(s[1:]) if len(s) > 1 and s[0] == '1' else None

PARENT = {'urban': 'total', 'rural': 'total', 'urban20k': 'urban'}

def parent_bounds(tab, report):
    """A sub-section cell can never exceed the same cell of its parent
    section.  The commonest way to break that is a 'phantom' leading 1 read
    from a rule fragment; when it hits a consistent set of cells (r and m or
    k, total and one language) all arithmetic still holds, so only this
    check catches it.  Drop the leading 1 from every offending cell; keep the
    fix if the block's arithmetic still holds, else flag the block."""
    for (s, r), e in list(tab.items()):
        if s not in PARENT:
            continue
        P = tab.get((PARENT[s], r))
        if (P is None or not P['verified']) and s == 'urban20k':
            P = tab.get(('total', r))
        if P is None or not P['verified'] or P['v'].shape != e['v'].shape:
            continue
        v, pv = e['v'], P['v']
        over = v > pv
        if not over.any():
            continue
        fixed, ok = v.copy(), True
        for i, j in zip(*np.where(over)):
            x = strip_one(v[i, j])
            if x is None or x > pv[i, j]:
                ok = False
                break
            fixed[i, j] = x
        if ok and arith_ok(fixed):
            e['v'] = fixed
            e['status'] += '|fixed_leading1'
            report.append(f'{s}/{r}: dropped a phantom leading 1 in {int(over.sum())} cells')
        else:
            e['verified'] = False
            e['status'] += '|exceeds_parent'
            report.append(f'{s}/{r}: {int(over.sum())} cells exceed the {PARENT[s]} section, block flagged')

def recover_volhynia_combined(vol, tab, lang, report):
    """Check the p. 53 combined row separately from its damaged male counts."""
    if vol != 'Woj_wołyńskie' or lang != LANG13:
        return
    urban = tab.get(('urban', 'jew'))
    rural = tab.get(('rural', 'jew'))
    if not urban or urban['status'] != 'ocr_unverified' or urban['page'] != 'p053.json':
        return
    if not rural or not rural['verified'] or ('total', 'jew') in tab:
        return
    r, male, female = urban['v']
    if not np.isfinite(urban['v']).all() or (urban['v'] < 0).any():
        return
    if r.sum() != 2*r[0] or female.sum() != 2*female[0] or (r < female).any():
        return
    # The only discrepancies are the total and Polish columns of the male row.
    if not np.array_equal(r - male - female, [-100, 20] + [0]*(len(lang)-2)):
        return
    for area, entry in [('urban', urban), ('rural', rural)]:
        total = tab.get((area, 'total'))
        if not total or not total['verified'] or not (entry['v'][0] <= total['v'][0]).all():
            return
    combined = r + rural['v'][0]
    anchor = anchor_totals(vol)
    if not np.isclose(combined[0], anchor.rel31_jew, rtol=0, atol=.01):
        return
    for k in ('pl', 'ukr', 'rus', 'bel', 'ru', 'de', 'yi', 'he'):
        if combined[lang.index(k)] > anchor['lang31_' + k] + .01:
            return
    urban['v'][1:] = np.nan
    urban.update(verified=True, status='anchor_ok|combined_only')
    report.append('urban/jew: accepted combined row only against rural and district totals')


def manual_blocks(vol, lang):
    """Blocks read from the scan by hand (config/tabl10_manual.csv): the r row
    only, checked to add up; m and k rows are NaN."""
    f = os.path.join(ROOT, 'config', 'tabl10_manual.csv')
    if not os.path.exists(f):
        return {}
    m = pd.read_csv(f)
    m = m[m.volume == vol]
    out = {}
    for r in m.itertuples():
        row = np.array([getattr(r, c) for c in lang], dtype=float)
        if row[0] != row[1:].sum():
            raise ValueError(f'tabl10_manual: {vol} {r.section} {r.religion}: {row[1:].sum():.0f} != {row[0]:.0f}')
        v = np.full((3, len(lang)), np.nan)
        v[0] = row
        out[(r.section, r.religion)] = {'v': v, 'verified': True, 'status': 'manual', 'page': r.page}
    return out

def main():
    vol = sys.argv[1]
    blocks = assign_sections([b for b in load_blocks(vol) if b['rel']])
    ncols = max(len(b['r']) for b in blocks)
    lang = LANG_POLESIE if vol.startswith('Woj_poleskie') else LANG14 if ncols == 14 else LANG13
    tab = {}
    for b in blocks:
        key = (b['section'], b['rel'])
        if key in tab and tab[key]['verified'] and not b['verified']:
            continue
        tab[key] = {'v': arr(b), 'verified': bool(b['verified']), 'status': 'ocr' if b['verified'] else 'ocr_unverified',
                    'page': b['page']}
    tab.update(manual_blocks(vol, lang))
    secs = sorted({s for s, _ in tab}, key=SECTIONS.index)
    # countryside vs towns > 20k: if a section labelled urban20k equals total - urban it is rural
    if 'urban20k' in secs and 'rural' not in secs:
        def matches(sec):
            hits = 0
            for (s, r), e in tab.items():
                if s == sec and ('total', r) in tab and ('urban', r) in tab:
                    hits += np.allclose(e['v'], tab[('total', r)]['v'] - tab[('urban', r)]['v'])
            return hits
        if matches('urban20k') > 0:
            for (s, r) in list(tab):
                if s == 'urban20k':
                    tab[('rural', r)] = tab.pop((s, r))
    report = []
    anchor_check(vol, tab, lang, report)
    parent_bounds(tab, report)
    recover_volhynia_combined(vol, tab, lang, report)
    for _ in range(3):
        sum_checks(tab, report)
        area_checks(tab)
    for e in tab.values():                 # soft acceptance of unverified blocks
        if not e['verified']:
            v = e['v']
            rs_ok = np.all(np.abs(v[:, 1:].sum(axis=1) - v[:, 0]) <= 0.01 * np.maximum(v[:, 0], 1))
            rmk_ok = np.all(np.abs(v[0] - v[1] - v[2]) <= 0.01 * np.maximum(v[0], 1))
            if rs_ok and rmk_ok:
                e['status'] += '|soft_ok'
    rows = []
    for (s, r), e in tab.items():
        for i, sex in enumerate('rmk'):
            for j, l in enumerate(lang[:e['v'].shape[1]]):
                rows.append({'volume': vol, 'section': s, 'religion': r, 'sex': sex, 'language': l,
                             'n': (None if np.isnan(e['v'][i, j]) else int(e['v'][i, j])), 'status': e['status'], 'page': e['page']})
    df = pd.DataFrame(rows)
    od = os.path.join(ROOT, 'data', 'processed', 'tabl10'); os.makedirs(od, exist_ok=True)
    df.to_csv(os.path.join(od, f'{vol}.csv'), index=False)
    print(f'== {vol}: {len(tab)} blocks, columns={lang[:ncols]}')
    for line in report:
        print('  ', line)
    piv = df[(df.sex == 'r')].pivot_table(index=['section', 'religion'], columns='language', values='n', aggfunc='first')
    st = df[(df.sex == 'r') & (df.language == 'total')].set_index(['section', 'religion'])['status']
    piv['status'] = st
    print(piv[[c for c in lang if c in piv.columns] + ['status']].to_string())

if __name__ == '__main__':
    main()
