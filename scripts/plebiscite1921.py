"""Upper Silesia by commune: the Prussian census of 1910 (mother tongue) and
the plebiscite of 20 March 1921, side by side.

Source: J. Dziewulski [ed.], Les résultats du plébiscite en Haute-Silésie
(Warsaw 1921), tableau III, "Tableau comparatif du recensement de la
population en 1910, avec les résultats du plébiscite du 20 mars 1921"
(Opole Digital Library, obc.opole.pl/Content/12913; saved in
data/raw/external/plebiscite1921/dziewulski_fr/11100s.pdf).  The census
figures are the Gemeindelexikon's (Polish, German, total population: the
rest are the bilingual and other languages); the votes are the Allied
commission's Bulletin officiel (for Poland, for Germany, total with the
void votes).  Names are polonised after Prus's 1920 list, with the German
name in brackets.

The PDF has a text layer (the library's FineReader OCR); its word boxes are
read with `pdftotext -bbox-layout`.  Six numeric columns, right-aligned.
An entry may take two or three lines: the commune's 1910 figures, the votes,
and the 1910 figures of a second unit (a manor, part of a commune) whose
votes were counted with it; its figures are added in.  A line belongs to
the entry whose numbered name line it is nearest above (a second unit's
line is printed just below, the main line up to a few points above).

Each entry is checked: Polish + German <= total in 1910 (the rest being
bilingual and other languages), votes for Poland + for Germany <= total
votes, and the void votes few.  Section and arrondissement totals printed
in the headers are the check on the sums.  Misreads are put right from the
scans in config/plebiscite1921_fixes.csv (arrondissement, section, number,
field, value).

Usage: python plebiscite1921.py
Output: data/processed/plebiscite1921/communes.csv (one row per entry),
        data/processed/plebiscite1921/arrondissements.csv (printed totals and
        the sums of the entries).
"""
import html
import os
import re
import subprocess
import sys

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PDF = os.path.join(ROOT, 'data', 'raw', 'external', 'plebiscite1921', 'dziewulski_fr', '11100s.pdf')
OUT = os.path.join(ROOT, 'data', 'processed', 'plebiscite1921')
FIXES = os.path.join(ROOT, 'config', 'plebiscite1921_fixes.csv')
COLS = ['pl10', 'de10', 'tot10', 'v_pl', 'v_de', 'v_tot']
# right edges of the six columns on a typical page; each page is shifted
TEMPLATE = np.array([206., 236., 266., 296., 325., 356.])
# the plebiscite's 21 arrondissements in the book's order (I-XXI); a header
# is counted in sequence, as the OCR misreads the numerals (XVIII as XVII)
ARRONDISSEMENTS = ['Bytom-Ville', 'Bytom', 'Gliwice-Ville', 'Wielkie Strzelce', 'Katowice-Ville', 'Katowice',
                   'Królewska Huta-Ville', 'Koźle', 'Kluczbork', 'Głubczyce', 'Lubliniec', 'Opole-Ville', 'Opole',
                   'Pszczyna', 'Racibórz-Ville', 'Racibórz', 'Olesno', 'Rybnik', 'Tarnowskie Góry',
                   'Toszek-Gliwice', 'Zabrze']
OCR_DIGIT = str.maketrans({'o': '0', 'O': '0', 'l': '1', 'I': '1', 'i': '1', 'S': '5', 'B': '8'})


def words_by_page(pdf):
    t = subprocess.run(['pdftotext', '-bbox-layout', pdf, '-'], capture_output=True, text=True,
                       check=True).stdout
    out = []
    for p in t.split('<page ')[1:]:
        out.append([(float(a), float(b), float(c), float(d), html.unescape(w)) for a, b, c, d, w in
                    re.findall(r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" '
                               r'yMax="([\d.]+)">(.*?)</word>', p)])
    return out


def lines_of(words, tol=3.0):
    """Words grouped into printed lines by their vertical centre."""
    ws = sorted(words, key=lambda w: ((w[1] + w[3]) / 2, w[0]))
    rows = []
    for w in ws:
        yc = (w[1] + w[3]) / 2
        if rows and abs(rows[-1][0] - yc) < tol:
            rows[-1][1].append(w)
        else:
            rows.append([yc, [w]])
    return [(yc, sorted(ws)) for yc, ws in rows]


NUMLIKE = re.compile(r'^[\d.,oOlIiSB*Y]*\d[\d.,oOlIiSB*Y]*[,;:|!]?$')
DASH = re.compile(r'^[—_\-–]+$')


def value(tok):
    """A printed number (thousands set off by a point), a dash for nothing,
    or None for a token the OCR garbled."""
    if DASH.match(tok):
        return 0
    s = tok.rstrip(',;:|!').translate(OCR_DIGIT).replace('.', '').replace(',', '')
    return int(s) if s.isdigit() else None


def numeric_tokens(ws, left=176):
    """The figures of a line: words right of the names, numbers merged where
    the thousands were set off by a space ('29 890')."""
    toks = [w for w in ws if w[0] >= left and (NUMLIKE.match(w[4]) or DASH.match(w[4]))]
    out = []
    for w in toks:
        if (out and re.fullmatch(r'\d{3}', w[4]) and re.fullmatch(r'\d{1,3}', out[-1][4])
                and w[0] - out[-1][2] < 4.5):
            a = out.pop()
            out.append((a[0], a[1], w[2], w[3], a[4] + w[4]))
        else:
            out.append(w)
    return out


def entry_number(ws):
    """The number opening an entry's name line ('13.', '46*).', '5:', 'k.' for
    '4.'), as (number, starred), or None."""
    left = [w for w in ws if w[0] < 50]
    if not left or not re.search(r'[^\W\d_]{2}', ''.join(w[4] for w in ws if 36 <= w[0] < 120)):
        return None
    s = ''.join(w[4] for w in left).replace(' ', '').lstrip('.')
    m = re.match(r'^(\d{1,3})(\*{0,2}\)?)?[.,:]?', s)
    if m:
        return (int(m.group(1)), bool(m.group(2) and '*' in m.group(2)))
    if re.match(r'^[kK]\.$', s):
        return (-1, False)
    return None


def figures(ws, edges):
    """(column, value, token) for the figures of a line.  A token running
    past its column's edge and ending in 1 is a number with the bracket
    beside it read as a digit ('2331' for '233|')."""
    out = []
    for w in numeric_tokens(ws):
        d = np.abs(edges - w[2])
        k = int(d.argmin())
        if d[k] > 11:
            continue
        tok = w[4]
        if w[2] - edges[k] > 2.0 and re.fullmatch(r'\d{2,}1', tok.replace('.', '')):
            tok = tok[:-1]
        out.append((k, value(tok), w[4]))
    return out


def parse():
    """Entries in book order: arrondissement, section, number (None for the
    unnumbered: mine colonies and the like), name, and the figures of every
    line that belongs to it."""
    pages = words_by_page(PDF)
    recs, heads = [], []
    arr = sec = None
    for pno, words in enumerate(pages, 1):
        lines = lines_of(words)
        txt = ' '.join(w[4] for _, ws in lines for w in ws)
        if 'Communes' not in txt or 'arrondissements' not in txt or 'votants' not in txt.replace(' ', ''):
            if arr is not None and 'Carte' in txt:
                break
            continue
        # the table starts below the column headings
        hy = max((yc for yc, ws in lines if yc < 160 and any(re.search(r'agne|mands|Pologne', w[4])
                                                             for w in ws)), default=None)
        if hy is None:
            hy = max(yc for yc, ws in lines if yc < 160 and any('votants' in w[4] or w[4] == 'ta' for w in ws))
        body = [(yc, ws) for yc, ws in lines if yc > hy + 4]
        # footnotes: a line of prose across the page ends the table
        for yc, ws in body:
            alpha = [w for w in ws if re.fullmatch(r'[^\W\d_][\w’\'.,-]*', w[4])]
            if (len(alpha) >= 5 and ws[-1][2] > 300 and not numeric_tokens(ws)
                    or ws[0][4] in ('*)', '**)', ':i:)', '*:)') and len(ws) > 4):
                body = [(y, w) for y, w in body if y < yc - 1]
                break
        # page footer: the page number alone
        body = [(yc, ws) for yc, ws in body if not (len(ws) == 1 and re.fullmatch(r'\d{1,2}', ws[0][4]))]
        xs = np.array([w[2] for _, ws in body for w in numeric_tokens(ws)])
        if len(xs) == 0:
            continue
        near = TEMPLATE[np.abs(xs[:, None] - TEMPLATE[None, :]).argmin(1)]
        edges = TEMPLATE + np.median(xs - near)
        # where names start on this page: an unnumbered line starting there is
        # an entry of its own (a colony, a mine), one indented further the
        # second line of a long name
        firsts = [next(w[0] for w in ws if w[0] >= 40) for _, ws in body
                  if entry_number(ws) is not None and any(w[0] >= 40 for w in ws)]
        name_x = float(np.median(firsts)) if firsts else 45.0
        items = []   # (yc, kind, payload)
        for yc, ws in body:
            wt = ' '.join(w[4] for w in ws)
            nums = figures(ws, edges)
            rm = re.match(r'^\s*([XVI](?:\s?[XVI])*)\s*\.\s+(.*)$', wt)
            if rm and ('Arrondissement' in wt or 'Ville' in wt.replace(' ', '')):
                items.append((yc, 'arr', (rm.group(1).replace(' ', ''), rm.group(2), nums)))
                continue
            if items and items[-1][1] == 'arr' and re.match(r"^\s*d[e’']", wt):
                items[-1][2][2].extend(nums)          # 'XIX. Arrondissement / de Tarnowskie Góry.'
                continue
            if re.match(r'^\s*[abc]\)\s', wt):
                low = re.sub(r'\s+', '', wt.lower())
                kind = ('towns' if 'ville' in low else 'communes' if 'commune' in low
                        else 'domains' if 'domain' in low else None)
                if kind:
                    items.append((yc, 'sec', kind))
                    continue
            named = [w for w in ws if 36 <= w[0] < 176 and re.search(r'[^\W\d_]', w[4])]
            if not re.search(r'[^\W\d_]{2}', ''.join(w[4] for w in named)):
                named = []
            see = re.search(r'voir\s.*?\((\d+)\)', wt)
            en = entry_number(ws)
            # the name: the words between the entry's number and the figures
            num_end = max((w[2] for w in ws if w[0] < 50 and re.fullmatch(r'[.]?(\d{1,3}[a-z]?[*:).,\s]*|[kK]\.)',
                                                                          w[4])), default=0)
            name = ' '.join(w[4] for w in ws if max(36, num_end + 0.5) <= w[0] < 176
                            and not NUMLIKE.match(w[4]))
            if en is not None:
                items.append((yc, 'entry', [en, name, nums, see]))
            elif named and named[0][0] < name_x + 4 and (nums or see):
                prev = next((it for it in reversed(items) if it[1] in ('entry', 'sub')), None)
                wrapped = prev is not None and (prev[2][1].rstrip(' .').endswith('-')
                                                or prev[2][1].count('(') > prev[2][1].count(')'))
                if wrapped and not see:
                    items.append((yc, 'cont', name))
                    if nums:
                        items.append((yc, 'nums', nums))
                else:
                    items.append((yc, 'sub', [(None, False), name, nums, see]))
            elif nums:
                items.append((yc, 'nums', nums))
            elif named:
                items.append((yc, 'cont', name))
        # a figure line goes to the entry whose name line is at most 6 pt
        # below it, else to the entry above; a name's second line to the
        # entry above
        anchors = [i for i, it in enumerate(items) if it[1] in ('entry', 'sub', 'arr')]
        page_recs = {}
        for i, (yc, kind, pay) in enumerate(items):
            if kind == 'arr':
                roman, title, nums = pay
                if len(heads) >= len(ARRONDISSEMENTS):
                    raise ValueError(f'more arrondissement headers than expected: p. {pno} {title}')
                arr = ARRONDISSEMENTS[len(heads)]
                sec = 'towns' if 'Ville' in title.replace(' ', '') else None
                heads.append({'arr_no': len(heads) + 1, 'roman_read': roman, 'arr': arr, 'title_read': title,
                              'page': pno, 'y': round(yc, 1), '_nums': list(nums)})
                page_recs[i] = heads[-1]
            elif kind == 'sec':
                sec = pay
            elif kind in ('entry', 'sub'):
                (num, star), name, nums, see = pay
                recs.append({'arr_no': len(heads), 'arr': arr, 'section': sec, 'no': num if num else None,
                             'star': star, 'name': name, 'see': int(see.group(1)) if see else None,
                             'page': pno, 'y': round(yc, 1), '_nums': list(nums)})
                page_recs[i] = recs[-1]
        for i, (yc, kind, pay) in enumerate(items):
            if kind not in ('nums', 'cont'):
                continue
            below = [j for j in anchors if j > i and 0 < items[j][0] - yc <= 6.0]
            above = [j for j in anchors if j < i]
            if kind == 'nums' and below and items[below[0]][1] != 'arr':
                tgt = page_recs[below[0]]
            elif above:
                tgt = page_recs[above[-1]]
            elif recs and kind == 'nums':
                # continues the last entry of the page before
                tgt = next(r for r in reversed(recs) if r['page'] < pno)
            else:
                continue
            if kind == 'nums':
                tgt['_nums'] += pay
            elif 'name' in tgt:
                tgt['name'] += ' ' + pay
    for h in heads:
        for k, v, _ in h.pop('_nums'):
            h.setdefault(COLS[k], v)
    return recs, heads


def tidy(recs):
    rows = []
    for r in recs:
        by = {c: [] for c in range(6)}
        bad = []
        for k, v, tok in r['_nums']:
            by[k].append(v)
            if v is None:
                bad.append(f'{COLS[k]}:{tok}')
        row = {k: v for k, v in r.items() if not k.startswith('_')}
        for k, c in enumerate(COLS):
            vals = by[k]
            row[c] = np.nan if (not vals or any(v is None for v in vals)) else sum(vals)
            row[f'n_{c}'] = len(vals)
        row['garbled'] = ';'.join(bad)
        name = re.sub(r'[\s.]*\.{2,}.*$', '', row['name'])
        name = re.sub(r'(\s*\.)+\s*$', '', name).strip(' |.')
        row['name'] = re.sub(r'\s+', ' ', name)
        rows.append(row)
    return pd.DataFrame(rows)


def check(d):
    rest = d.tot10 - d.pl10 - d.de10
    void = d.v_tot - d.v_pl - d.v_de
    flags = []
    for i, r in d.iterrows():
        f = []
        if r.garbled:
            f.append('garbled')
        if r.n_pl10 != r.n_tot10:
            f.append('lines')
        if max(r.n_v_pl, r.n_v_de, r.n_v_tot) > 1:
            f.append('two vote lines')      # votes take one line: another entry's are here
        if rest[i] < 0:
            f.append('1910 parts exceed total')
        elif r.tot10 > 0 and rest[i] > max(0.2 * r.tot10, 20):
            f.append('1910 rest large')
        if void[i] < 0:
            f.append('votes exceed total')
        elif r.v_tot > 0 and void[i] > max(0.05 * r.v_tot, 5):
            f.append('void large')
        flags.append('; '.join(f))
    d['rest10'] = rest
    d['void'] = void
    d['flag'] = flags
    return d


def apply_fixes(d):
    """Readings from the scans (config/plebiscite1921_fixes.csv): the entry
    by its page and the height of its name line, the field and the value;
    field 'checked' records an entry looked at and found as printed (the
    book's own sums do not always add up)."""
    if not os.path.exists(FIXES):
        return d
    d['fix'] = ''
    for f in pd.read_csv(FIXES, dtype={'value': str}, keep_default_na=False).itertuples():
        sel = (d.page == f.page) & ((d.y - f.y).abs() < 0.6)
        if sel.sum() != 1:
            raise ValueError(f'fix p. {f.page} y {f.y}: {sel.sum()} entries')
        if f.field == 'checked':
            pass                                    # looked at on the scan: as printed
        elif f.field == 'name':
            d.loc[sel, 'name'] = f.value
        elif f.field in COLS + ['no', 'see']:
            d.loc[sel, f.field] = float(f.value)
            if f.field in COLS:
                d.loc[sel, f'n_{f.field}'] = 1         # read off the scan: one figure
            d.loc[sel, 'garbled'] = d.loc[sel, 'garbled'].fillna('').str.replace(
                rf'(^|;){f.field}:[^;]*', '', regex=True)
        else:
            raise ValueError(f'fix p. {f.page} y {f.y}: unknown field {f.field}')
        d.loc[sel, 'fix'] = (d.loc[sel, 'fix'] + f'; {f.field}: {f.note}').str.lstrip('; ')
    return d


def main():
    recs, heads = parse()
    d = check(apply_fixes(tidy(recs)))
    os.makedirs(OUT, exist_ok=True)
    d.to_csv(os.path.join(OUT, 'communes.csv'), index=False)
    h = pd.DataFrame(heads)
    if len(h) != len(ARRONDISSEMENTS):
        print(f'warning: {len(h)} arrondissement headers found, {len(ARRONDISSEMENTS)} expected')
    s = d.groupby('arr_no', sort=False)[COLS].sum(min_count=1).add_prefix('sum_')
    h = h.merge(s, left_on='arr_no', right_index=True, how='left')
    h.to_csv(os.path.join(OUT, 'arrondissements.csv'), index=False)
    print(f'{len(d)} entries in {len(h)} arrondissements; flagged {(d.flag != "").sum()}')
    print(h.to_string())


if __name__ == '__main__':
    main()
