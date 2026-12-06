"""Silesian Sejm election of 11 May 1930 by gmina: votes for each list in
every gmina and town of the voivodeship, from the official results in the
Gazeta Urzędowa Województwa Śląskiego 1930 nr 22, pp. 3-14
(data/raw/external/sejm_slaski1930/SOURCE.txt), read from the library's
text layer (pdftotext -bbox-layout).

Layout: one section per powiat (and one for the city of Królewska Huta),
headed "Okręg wyborczy Nr. N - powiat X"; per gmina: ordinal number,
registered voters, votes cast, votes invalidated by the local commission and
by the main commission, valid votes, then the votes for lists Nr. 1-15 (the
numbering is the district's own: list 3 is the German socialists (DSAP) in
all three districts, the German Wahlgemeinschaft is list 10 in district 1
and list 11 in districts 2 and 3).  A powiat ends with its "Ogółem" row.

The scan's rows come out of the text layer as two lines a few points apart
(the name with some figures, the rest of the figures): every line of
figures belongs to the nearest name line.  Figures go to columns by their
right edge: the list columns from the numbered header (1 ... 15) on each
page, the first six at fixed offsets from list 1, both refined by the
medians of the page's own figures.

Checks per row: the lists add up to the valid votes; the votes cast less
those invalidated by the main commission are the valid votes; no figure
garbled.  Per powiat: the rows add up to its Ogółem row.  A row whose lists
do not add up is read again from the scan, cell by cell (tesseract, several
renderings), and a reading is kept when exactly one combination of the
readings adds up (reread).  What is left was looked at on the scan:
config/sejm_slaski1930_fixes.csv holds the corrections, and the rows found
to be printed so (checked).

The rows are then matched to the 320 gminas of the six powiats of the 1931
gmina index (part 2): by name, within the powiat's own section and then the
Katowice district's (which holds gminas of four powiats); by a close
spelling within the powiat; by hand (config/sejm_slaski1930_gminas.csv).
Lubliniec powiat is printed by its 15 polling districts: a gmina that is
not a district's seat takes the district of the nearest seat.

Output: data/processed/sejm_slaski1930/gminas_may1930.csv (every row, with
its flags) and gminas_1931.csv (each 1931 gmina: its rows, valid votes and
German votes, DSAP and Wahlgemeinschaft, and their share).
"""
import html
import os
import re
import subprocess
import sys

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PDF = os.path.join(ROOT, 'data', 'raw', 'external', 'sejm_slaski1930', 'iv4408-1930-22-0001.pdf')
OUT = os.path.join(ROOT, 'data', 'processed', 'sejm_slaski1930')
FIXES = os.path.join(ROOT, 'config', 'sejm_slaski1930_fixes.csv')
LEFT = ['no', 'registered', 'cast', 'inv_local', 'inv_main', 'valid']
LISTS = [f'l{k}' for k in range(1, 16)]
COLS = LEFT + LISTS
LEFT_OFFSET = np.array([-168., -138., -111., -87., -59., -27.])   # right edges relative to list 1's
WG = {1: 'l10', 2: 'l11', 3: 'l11'}
OCR_DIGIT = str.maketrans({'l': '1', 'i': '1', 'I': '1', '!': '1', '|': '1', 'O': '0', 'o': '0', 'S': '5',
                           's': '5', 'B': '8', 'Z': '2', 'z': '2', 'G': '6', 'b': '6', 'D': '0', 'Q': '0'})
DASH = re.compile(r'^[—\-_–~•■*\'"“”‘’.,]*[—\-_–]+[—\-_–~•■*\'"“”‘’.,]*$')


def words_by_page():
    xml = subprocess.run(['pdftotext', '-bbox-layout', PDF, '-'], capture_output=True, text=True, check=True).stdout
    pages = []
    for p in xml.split('<page ')[1:]:
        ws = [(float(a), float(b), float(c), float(d), html.unescape(w)) for a, b, c, d, w in
              re.findall(r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">(.*?)</word>', p)]
        pages.append(ws)
    return pages


def lines_of(ws, tol=2.5):
    ws = sorted(ws, key=lambda w: ((w[1] + w[3]) / 2, w[0]))
    rows = []
    for w in ws:
        yc = (w[1] + w[3]) / 2
        if rows and abs(rows[-1][0] - yc) < tol:
            rows[-1][1].append(w)
            rows[-1][0] = (rows[-1][0] + yc) / 2
        else:
            rows.append([yc, [w]])
    for r in rows:
        r[1].sort()
    return rows


def value(tok):
    """A figure: a dash is 0; None if it does not read as a number."""
    t = tok.strip('\'"“”‘’*•■.,:;')
    if t == '' or DASH.match(tok):
        return 0
    t = t.translate(OCR_DIGIT)
    return int(t) if t.isdigit() else None


def is_figure(tok):
    return DASH.match(tok) is not None or re.fullmatch(r'[\'"“”‘’*•■]*[\dlIiOoSBZbGDQ!|]+[\'"“”‘’*•■.,]*', tok) is not None \
        and any(c.isdigit() for c in tok)


def header_columns(lines):
    """Right edges of the 21 columns from the numbered list header (1 ... 15)."""
    for yc, ws in lines:
        nums = [w for w in ws if w[0] > 280 and w[4].strip('.') in [str(k) for k in range(1, 16)]]
        seq = [int(w[4].strip('.')) for w in nums]
        if len(nums) >= 12 and seq == sorted(seq) and seq[0] == 1:
            centre = {int(w[4].strip('.')): (w[0] + w[2]) / 2 for w in nums}
            ks = np.array(sorted(centre))
            cs = np.array([centre[k] for k in ks])
            slope, icpt = np.polyfit(ks, cs, 1)      # fill any digit the OCR lost
            lists = icpt + slope * np.arange(1, 16) + 6.0
            return np.concatenate([lists[0] + LEFT_OFFSET, lists]), yc
    return None, None


def assign(xmaxs, edges):
    d = np.abs(np.asarray(xmaxs)[:, None] - edges[None, :])
    return d.argmin(axis=1), d.min(axis=1)


SECTIONS = ['powiat bielski', 'miasto Bielsko', 'powiat cieszyński', 'powiat pszczyński', 'powiat rybnicki',
            'powiat katowicki', 'miasto Królewska Huta', 'powiat świętochłowicki', 'powiat tarnogórski',
            'powiat lubliniecki']


def canonical(kind, word):
    import difflib
    s = f'{kind.lower()} {word.rstrip(".").lower()}'
    best = max(SECTIONS, key=lambda c: difflib.SequenceMatcher(None, s, c.lower()).ratio())
    return best


SECTION = re.compile(r'Okr[eęą]g\s+wyborczy\s+Nr\.?\s*(\d)\s*[—\-–]+\s*(powiat|miasto)\s+([\w\-]+)', re.I)


def parse():
    rows = []
    pages = words_by_page()
    district, section = None, None
    prev_edges = None
    for pno, ws in enumerate(pages, 1):
        if pno < 3:
            continue
        ws = [w for w in ws if w[0] < 760]            # the running title in the margin
        lines = lines_of(ws)
        edges, yh = header_columns(lines)
        if edges is None:
            # a continuation page: the previous page's columns, shifted to fit
            if prev_edges is None:
                print(f'page {pno}: no column header', file=sys.stderr)
                continue
            yh = -1
            figs = [w for yc, l in lines for w in l if w[0] > 135 and is_figure(w[4]) and value(w[4]) is not None]
            xm = np.array([w[2] for w in figs])
            shifts = np.arange(-24, 24.01, 0.5)
            score = [(np.abs(xm[:, None] - (prev_edges + s)[None, :]).min(axis=1) < 3).sum() for s in shifts]
            edges = prev_edges + shifts[int(np.argmax(score))]
            print(f'page {pno}: columns of the page before, shifted {shifts[int(np.argmax(score))]:+.1f}',
                  file=sys.stderr)
        # refine the edges by the medians of the page's figures
        figs = [w for yc, l in lines if yc > yh for w in l if w[0] > 135 and is_figure(w[4]) and value(w[4]) is not None]
        for _ in range(2):
            k, dist = assign([w[2] for w in figs], edges)
            for j in range(len(edges)):
                m = (k == j) & (dist < 8)
                if m.sum() >= 5:
                    edges[j] = np.median(np.array([w[2] for w in figs])[m])
        prev_edges = edges.copy()
        # sections and name lines
        heads = []
        for yc, l in lines:
            m = SECTION.search(' '.join(w[4] for w in l))
            if m:
                heads.append((yc, int(m.group(1)), canonical(m.group(2), m.group(3))))
        names = []
        for i, (yc, l) in enumerate(lines):
            if yc <= yh:
                continue
            lw = [w for w in l if w[0] < 135 and not is_figure(w[4])]
            text = ' '.join(w[4] for w in lw)
            text = re.sub(r'[.\s…]+$', '', re.sub(r'\.{2,}', ' ', text)).strip(' .')
            if re.search(r'[A-Za-zĄĆĘŁŃÓŚŹŻąćęłńóśźż]{2}', text) and not SECTION.search(' '.join(w[4] for w in l)):
                names.append((yc, text, i))
        if not names:
            continue
        ny = np.array([n[0] for n in names])
        cells = [dict() for _ in names]
        conflicts = [[] for _ in names]
        pos = [[] for _ in names]
        for yc, l in lines:
            if yc <= yh:
                continue
            f = [w for w in l if w[0] > 135 and is_figure(w[4])]
            if not f:
                continue
            j = int(np.abs(ny - yc).argmin())
            if abs(ny[j] - yc) > 7.5:
                continue
            k, dist = assign([w[2] for w in f], edges)
            for w, kk, dd in zip(f, k, dist):
                if dd > 9:
                    conflicts[j].append(f'{w[4]}@{w[2]:.0f}?')
                    continue
                c = COLS[kk]
                v = value(w[4])
                pos[j].append((w[2], (w[1] + w[3]) / 2))
                if c in cells[j]:
                    old = cells[j][c]
                    if old == 0 and v != 0:
                        cells[j][c] = v
                    elif v != 0 and v != old:
                        conflicts[j].append(f'{c}:{old}/{w[4]}')
                else:
                    cells[j][c] = v
        for (yc, text, _), c, cf, ps in zip(names, cells, conflicts, pos):
            hs = [h for h in heads if h[0] < yc]
            if hs:
                district, section = hs[-1][1], hs[-1][2]
            rec = {'page': pno, 'y': round(yc, 1), 'district': district, 'section': section, 'name': text}
            for col in COLS:
                rec[col] = c.get(col, 0 if col in LISTS + ['inv_local', 'inv_main'] else np.nan)
                if c.get(col, 0) is None:
                    rec[col] = np.nan
            rec['garbled'] = ' '.join(col for col in COLS if c.get(col, 0) is None)
            rec['conflicts'] = ' '.join(cf)
            rec['_pos'] = sorted(ps) if ps else [(130.0, yc)]
            rec['_edges'] = edges.copy()
            rows.append(rec)
    return pd.DataFrame(rows)


def render(pno, dpi, cache={}):
    if (pno, dpi) not in cache:
        import tempfile
        from PIL import Image
        with tempfile.TemporaryDirectory() as t:
            subprocess.run(['pdftoppm', '-f', str(pno), '-l', str(pno), '-r', str(dpi), '-gray', '-png', PDF,
                            os.path.join(t, 'p')], check=True)
            f = [x for x in os.listdir(t) if x.endswith('.png')][0]
            cache[(pno, dpi)] = np.array(Image.open(os.path.join(t, f)).convert('L'))
    return cache[(pno, dpi)]


def ocr_cell(img, x0, x1, yc, dpi=300, half=5.5):
    """Readings of one cell: a set of numbers (0 for a dash or nothing), one
    per OCR variant that gives digits or nothing."""
    import tess_capi
    from PIL import Image
    s = dpi / 72
    # centre the crop on the darkest band of a digit's height near yc
    top = max(0, int((yc - 8) * s))
    win = img[top:int((yc + 8) * s), max(0, int(x0 * s)):int(x1 * s)]
    if win.size == 0:
        return set()
    ink = (255 - win.astype(float)).sum(axis=1)
    h = int(7 * s)
    c = int(np.convolve(ink, np.ones(h), 'valid').argmax()) + h // 2 if len(ink) > h else len(ink) // 2
    crop = win[max(0, c - int(half * s)):c + int(half * s)]
    out = set()
    for scale, thr in ((1, 160), (2, 160), (1, None)):
        im = Image.fromarray(crop)
        a = np.array(im.resize((im.width * scale, im.height * scale), Image.LANCZOS)) if scale > 1 else crop
        b = a if thr is None else np.where(a < thr, 0, 255).astype(np.uint8)
        b = np.pad(b, 20 * scale, constant_values=255)
        t = (tess_capi.image_to_string(b, config='--psm 7 -c tessedit_char_whitelist=0123456789') or '').strip()
        if t == '' or t.isdigit():
            out.add(int(t) if t else 0)
    return out


def reread(d, dpi=300):
    """Rows whose lists do not add up to the valid votes: read the list cells
    from the scan (the text layer of some pages lost whole columns), and keep
    a reading when exactly one combination of the readings adds up.  First
    only the cells the text layer gives as empty or 0 get alternatives, then
    all of them."""
    import itertools
    d = d.copy()
    d['reread'] = ''
    for i, r in d.iterrows():
        if pd.isna(r.valid) or d.loc[i, LISTS].sum() == r.valid:
            continue
        img = render(int(r.page), dpi)
        xs, ys = zip(*r._pos)
        e = r._edges
        read = {}
        for k, c in enumerate(LISTS):
            j = len(LEFT) + k
            x0, x1 = e[j - 1] + 4.5, e[j] + 2.0
            read[c] = ocr_cell(img, x0, x1, float(np.interp((x0 + x1) / 2, xs, ys)), dpi)
        done = False
        for scope in ('empty', 'all'):
            cand = []
            for c in LISTS:
                alt = {int(r[c])} | (read[c] if scope == 'all' or r[c] == 0 else set())
                cand.append(sorted(alt))
            if np.prod([len(x) for x in cand]) > 200000:
                continue
            fits = {combo for combo in itertools.product(*cand) if sum(combo) == r.valid}
            if len(fits) == 1:
                new = dict(zip(LISTS, fits.pop()))
                d.loc[i, 'reread'] = ', '.join(f'{c} {int(r[c])}->{new[c]}' for c in LISTS if new[c] != r[c])
                for c in LISTS:
                    d.loc[i, c] = new[c]
                done = True
                break
        if not done:
            d.loc[i, 'reread'] = 'no fit: ' + ' '.join(
                f'{c}={"/".join(map(str, sorted(read[c])))}' for c in LISTS if read[c] != {int(r[c])})
    return d


def apply_fixes(d):
    if not os.path.exists(FIXES):
        return d
    fx = pd.read_csv(FIXES, keep_default_na=False)
    d['fix'] = ''
    for r in fx.itertuples():
        m = (d.page == int(r.page)) & ((d.y - float(r.y)).abs() < 0.6)
        if m.sum() != 1:
            raise ValueError(f'fix {r.page},{r.y}: {m.sum()} rows')
        if r.field == 'checked':
            pass
        elif r.field == 'name':
            d.loc[m, 'name'] = r.value
        elif r.field == 'drop':
            d.loc[m, 'name'] = ''
        else:
            d.loc[m, r.field] = float(r.value)
            d.loc[m, 'garbled'] = d.loc[m, 'garbled'].str.replace(r.field, '').str.strip()
        d.loc[m, 'fix'] = (d.loc[m, 'fix'] + '; ' + r.note).str.strip('; ')
    return d[d.name != '']


def is_total(name):
    k = re.sub(r'[^a-ząćęłńóśźż]', '', str(name).lower())
    return k == 'razem' or re.fullmatch(r'o?g[oó][lł]e?m?', k) is not None or k in ('gółem', 'ółem')


def check(d):
    d['total_row'] = d.name.map(is_total)
    s = d[LISTS].sum(axis=1)
    flags = []
    for i, r in d.iterrows():
        f = []
        if r.garbled:
            f.append('garbled ' + r.garbled)
        if r.conflicts:
            f.append('conflict ' + r.conflicts)
        if pd.notna(r.valid) and s[i] != r.valid:
            f.append(f'lists {int(s[i])} != valid {int(r.valid)}')
        if pd.notna(r.valid) and pd.notna(r.cast) and r.cast - r.inv_main != r.valid:
            f.append(f'cast-invalid {int(r.cast - r.inv_main)} != valid {int(r.valid)}')
        if pd.notna(r.cast) and pd.notna(r.registered) and r.cast > r.registered:
            f.append('cast > registered')
        flags.append('; '.join(f))
    d['flag'] = flags
    return d


def section_sums(d):
    out = []
    for sec, g in d.groupby('section', sort=False):
        t = g[g.total_row]
        body = g[~g.total_row]
        rec = {'section': sec, 'rows': len(body)}
        for c in ['registered', 'cast', 'valid', 'l3', 'l10', 'l11']:
            rec['sum_' + c] = body[c].sum()
            rec['printed_' + c] = t[c].iloc[-1] if len(t) else np.nan
        out.append(rec)
    return pd.DataFrame(out)


UNIT = {'powiat pszczyński': 'pszczynski', 'powiat rybnicki': 'rybnicki', 'powiat katowicki': 'katowicki',
        'powiat świętochłowicki': 'swietochlowicki', 'powiat tarnogórski': 'tarnogorski',
        'powiat lubliniecki': 'lubliniecki'}
ABBR = {'w': ('wielkie', 'wielka', 'wielki'), 'm': ('mała', 'małe', 'mały'), 'n': ('nowe', 'nowy', 'nowa'),
        'st': ('stare', 'stary', 'stara'), 'śl': ('śląskie', 'śląska', 'śląski'), 'tarn': ('tarnowskie',),
        'król': ('królewska',), 'rybn': ('rybnickie',), 'rz': ('rzeką',)}
MANUAL = os.path.join(ROOT, 'config', 'sejm_slaski1930_gminas.csv')


def words(name):
    n = re.sub(r'\(.*?\)', ' ', str(name)).replace('-', ' ')
    return [w for w in re.findall(r'[^\W\d_]+\.?', n.lower()) if len(w.strip('.')) > 0]


def strip(s):
    import unicodedata
    return ''.join(c for c in unicodedata.normalize('NFD', s) if unicodedata.category(c) != 'Mn').replace('ł', 'l')


def same(w30, w31):
    a, b = w30.rstrip('.'), w31
    if strip(a) == strip(b) or strip(a).replace('v', 'y') == strip(b):
        return True
    return a in ABBR and b in ABBR[a] or (w30.endswith('.') and b.startswith(a))


def name_match(n30, n31):
    import itertools
    a, b = words(n30), words(n31)
    a = [w for w in a if len(w.rstrip('.')) > 1 or w.endswith('.')]
    if len(a) != len(b) or len(a) > 4:
        return False
    return any(all(same(x, y) for x, y in zip(a, perm)) for perm in itertools.permutations(b))


def close(n30, n31):
    import difflib
    a = strip(' '.join(w.rstrip('.') for w in words(n30))).replace('v', 'y')
    b = strip(' '.join(words(n31)))
    if not a or not b or a[0] != b[0]:
        return 0
    return difflib.SequenceMatcher(None, a.replace(' ', ''), b.replace(' ', '')).ratio()


def match_1931(d):
    """Each 1931 gmina of the six powiats with its 1930 rows (by name; within the
    powiat's section first, then the Katowice district's section, which holds
    gminas of four powiats), and its German share of the valid votes."""
    g = pd.read_csv(os.path.join(ROOT, 'data', 'processed', 'gmin1931', 'gminy_cz2.csv'))
    g = g[g.unit.isin(list(UNIT.values()))][['unit', 'section', 'name', 'pop31']]
    rows = d[~d.total_row & d.section.isin(list(UNIT))].copy()
    rows['unit30'] = rows.section.map(UNIT)
    rows['rid'] = [f'p{p}y{y}' for p, y in zip(rows.page, rows.y)]
    man = pd.read_csv(MANUAL, dtype=str, keep_default_na=False) if os.path.exists(MANUAL) else pd.DataFrame(
        columns=['unit', 'name', 'rows', 'note'])
    out = []
    for r in g.itertuples():
        mm = man[(man.unit == r.unit) & (man.name == r.name)]
        if len(mm):
            ids, how = mm.rows.iloc[0].split(), 'by hand: ' + mm.note.iloc[0]
        else:
            ids, how = [], 'unmatched'
            pools = [rows[rows.unit30 == r.unit], rows[(rows.unit30 == 'katowicki') & (r.unit != 'katowicki')]]
            for pool in pools:
                hit = pool[[name_match(n, r.name) for n in pool.name]]
                if len(hit) == 1:
                    ids, how = [hit.rid.iloc[0]], 'name'
                    break
            if not ids:
                for pool in pools[:1]:             # close spellings only within the powiat's own section
                    sc = np.array([close(n, r.name) for n in pool.name])
                    if len(sc) and sc.max() >= 0.8 and (sc == sc.max()).sum() == 1:
                        ids, how = [pool.rid.iloc[int(sc.argmax())]], f'close spelling ({sc.max():.2f})'
                        break
        sub = rows[rows.rid.isin(ids)]
        out.append({'unit': r.unit, 'section': r.section, 'name': r.name, 'pop31': r.pop31,
                    'rows_1930': ' '.join(ids), 'names_1930': ' + '.join(sub.name), 'how': how,
                    'valid': sub.valid.sum() if len(sub) else np.nan, 'de': sub.de.sum() if len(sub) else np.nan,
                    'flags': '; '.join(f'{n}: {f}' for n, f in zip(sub.name, sub.flag) if isinstance(f, str) and f)})
    o = pd.DataFrame(out)
    # Lubliniec was counted by polling district (15 rows for 44 gminas): a
    # gmina without a row of its own takes the district of the nearest seat
    seats = pd.concat([pd.read_csv(os.path.join(ROOT, 'config', f))[['unit', 'name', 'lat', 'lon']]
                       for f in ('gmina_seats_silesia.csv', 'gmina_seats_silesia_manual.csv')])
    seats = seats.drop_duplicates(['unit', 'name'], keep='last').set_index(['unit', 'name'])
    lub = o[(o.unit == 'lubliniecki')]
    have = lub[lub.how != 'unmatched']
    for i in lub.index[lub.how == 'unmatched']:
        if ('lubliniecki', o.name[i]) not in seats.index:
            continue
        la, lo = seats.loc[('lubliniecki', o.name[i])]
        dist = [np.hypot(la - seats.loc[('lubliniecki', n)].lat, (lo - seats.loc[('lubliniecki', n)].lon) * 0.64)
                if ('lubliniecki', n) in seats.index else np.inf for n in have.name]
        j = have.index[int(np.argmin(dist))]
        for c in ('rows_1930', 'names_1930', 'valid', 'de', 'flags'):
            o.loc[i, c] = o.loc[j, c]
        o.loc[i, 'how'] = f'polling district of {o.name[j]} (nearest seat)'
    o['de_share'] = o.de / o.valid
    used = pd.Series([i for s, h in zip(o.rows_1930.fillna(''), o.how) for i in s.split()
                      if not h.startswith('polling district')])
    twice = used[used.duplicated()].unique()
    if len(twice):
        print('1930 rows matched to more than one gmina:', list(twice))
    left = rows[~rows.rid.isin(set(used))]
    print('1930 rows not matched:', ', '.join(f'{n} ({u})' for n, u in zip(left.name, left.unit30)))
    print('1931 gminas not matched:', ', '.join(f'{n} ({u})' for n, u in zip(o.name[o.how == 'unmatched'],
                                                                            o.unit[o.how == 'unmatched'])))
    print(o.how.str.extract(r'^(\w+)')[0].value_counts().to_string())
    print(o[o.how.str.startswith('close')][['unit', 'name', 'names_1930', 'how']].to_string())
    o.to_csv(os.path.join(OUT, 'gminas_1931.csv'), index=False)
    return o


def main():
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    d = check(apply_fixes(reread(parse())))
    d = d.drop(columns=['_pos', '_edges'])
    d['de'] = [r.l3 + r[WG[r.district]] if pd.notna(r.district) else np.nan for _, r in d.iterrows()]
    os.makedirs(OUT, exist_ok=True)
    d.to_csv(os.path.join(OUT, 'gminas_may1930.csv'), index=False)
    body = d[~d.total_row]
    print(f'{len(body)} rows, {(body.flag != "").sum()} flagged')
    print(section_sums(d).to_string())
    match_1931(d)


if __name__ == '__main__':
    main()
