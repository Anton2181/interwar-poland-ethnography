"""Skorowidz gmin RP 1931, part 1 (central and eastern voivodeships): the
population of every town and rural gmina, 30 Sept 1921 and 9 Dec 1931, in
the administrative division of 1 April 1932.

Source: GUS, Skorowidz gmin Rzeczypospolitej Polskiej ... cz. 1 (1933),
MBC edition 14677 (data/raw/skorowidz1921/mbc_14677_skorowidz_gmin_1931_cz1).
The PDF carries a text layer (the library's OCR); its word boxes are read
with `pdftotext -bbox`, so no OCR of our own is needed.

Tabl. 3 (pages 26-54) lists the gminas, two columns of rows per page:
name, area, farmland, arable land, dwelling buildings 1921 and 1931,
people 1921 and 1931.  In the Wilno land (Wilno city, Wilno-Troki,
Oszmiana, Święciany), outside the 1921 census, the '1921' column holds the
1919 census (footnotes b-e of the table).
Tabl. 1 (pages 11-21) gives the powiat totals, towns and rural gminas
apart: the check on every gmina row.

Numbers are right-aligned and thousands are set off by a thin space, which
the text layer gives as separate words ("9 415 10 565": 9,415 and 10,565,
with a gap between 415 and 10 no wider than between 9 and 415).  So the
columns' right edges are found per page half (where 3-digit groups end),
and a number is the run of digit groups between two edges.

Usage: python skorowidz_gmin1931.py
Output: data/processed/gmin1931/gminy_cz1.csv, powiaty_cz1.csv
"""
import html, os, re, subprocess, sys
import numpy as np, pandas as pd

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
PDF = os.path.join(ROOT, 'data', 'raw', 'skorowidz1921', 'mbc_14677_skorowidz_gmin_1931_cz1', 'volume.pdf')
OUT = os.path.join(ROOT, 'data', 'processed', 'gmin1931')
T1_PAGES, T3_PAGES = range(11, 22), range(26, 55)
NUM = ['bld21', 'bld31', 'pop21', 'pop31']
TRANS = str.maketrans({'i': '1', 'I': '1', 'l': '1', '|': '1', '!': '1', ']': '1', 'O': '0', 'o': '0',
                       '°': '0', 'Q': '0', 'D': '0', 'S': '5', 'B': '8'})
STRAY = set("ij!|'\"`.,:;•*»«-—_/\\")


def pages():
    out = subprocess.run(['pdftotext', '-bbox', PDF, '-'], capture_output=True, text=True).stdout
    res = []
    for p in out.split('<page ')[1:]:
        res.append([(float(a), float(b), float(c), float(d), html.unescape(e)) for a, b, c, d, e in
                    re.findall(r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">(.*?)</word>', p)])
    return res


def lines_of(words, tol=3.2):
    """Words grouped into printed lines by their vertical centre."""
    ws = sorted(words, key=lambda w: (w[1] + w[3]) / 2)
    out, cur, yc = [], [], None
    for w in ws:
        c = (w[1] + w[3]) / 2
        if cur and c - yc > tol:
            out.append(sorted(cur)); cur = []
        cur.append(w)
        yc = c if len(cur) == 1 else (yc * (len(cur) - 1) + c) / len(cur)
    if cur:
        out.append(sorted(cur))
    return out


CONF = set('iIl|!]OoQD°SB')


def numeric(t):
    """Digits of a number token after the usual OCR confusions; None if it is
    not one.  A token is a number if it holds a real digit, or only letters
    that pass for digits ('IOI', 'i8'); 'Błonie' is not, though B, l, o, i
    pass for digits."""
    if len(t) == 1 and t in STRAY:
        return None
    s = re.sub(r'[a-e»«*\'"]+$', '', t) or t        # footnote marks: '729a', '954»' (not 'i': '4294i' is 42941)
    if not re.search(r'\d', s) and not (len(s) >= 2 and all(c in CONF or not c.isalpha() for c in s)):
        return None
    if re.search(r'[A-Za-zżźćńółęąśŻŹĆŃÓŁĘĄŚ]{2,}', re.sub(r'[iIlOoSBDQ]', '0', s)):
        return None
    s = s.translate(TRANS)
    if not re.search(r'\d', s):
        return None
    return re.sub(r'[^\d,.%]', '', s)


def edges(words, n, lo, hi, min_frac=0.15):
    """Right edges of the number columns in [lo, hi): peaks of the x where
    3-digit groups (or decimals) end.  Returns the n rightmost."""
    xs = [w[2] for w in words if lo <= w[2] < hi and (v := numeric(w[4])) and re.fullmatch(r'\d{3}|\d+[,.]\d', v)]
    if not xs:
        return []
    h, b = np.histogram(xs, bins=np.arange(lo, hi + 1, 1.0))
    h = np.convolve(h, [1, 2, 3, 2, 1], 'same')
    peaks = []
    for i in np.argsort(-h):
        if h[i] < min_frac * h.max():
            break
        if all(abs(b[i] - p) > 9 for p in peaks):
            peaks.append(b[i] + 0.5)
    return sorted(peaks)[-n:]


def read_numbers(line, E, x_from, tol=7.5):
    """Numbers of a line in the columns with right edges E (sorted), from the
    words right of x_from.  A word ending within `tol` of an edge closes that
    column's number; the digit groups before it (thousands set off by a thin
    space) belong to it.  Groups after the first must have 3 digits."""
    vals, marks, buf = [None] * len(E), '', []
    words = []
    for w in line:
        # '224,18' (Polesie p-052, Lenin): two groups of adjacent columns run together
        m = re.fullmatch(r'(\d{1,3}),(\d{1,3})', w[4])
        if m and any(w[0] + 4 < e + 2 < w[2] - 4 for e in E):
            cut = w[0] + (w[2] - w[0]) * len(m.group(1)) / (len(w[4]))
            words += [(w[0], w[1], cut, w[3], m.group(1)), (cut + 2, w[1], w[2], w[3], m.group(2))]
        else:
            words.append(w)
    for w in words:
        if w[0] < x_from - 2:
            continue
        if w[4] in ('1', 'i', 'I', 'l', '|', '!', ']') and w[2] - w[0] < 2.2:
            continue                                # a column rule read as '1'
        v = '1' if w[4] in ('i', 'I', 'l', '|', '!', ']') else numeric(w[4])   # 'I 022,4', 'i 270
        if v is None:
            if re.fullmatch(r'[a-e]', w[4]):
                marks += w[4]
            continue
        if re.search(r'[a-e]$', w[4]):
            marks += w[4][-1]
        if re.search(r'[,.%]', v):                 # an area or a share
            buf = []; continue
        d = [abs(w[2] - e) for e in E]
        k = int(np.argmin(d))
        buf.append(re.sub(r'\D', '', v))
        # a leading group close to the edge of a column already filled ('15'
        # of 15 721 just right of the people-1921 edge) starts the next number
        if d[k] <= tol and vals[k] is None:
            if len(buf) == 1 or (all(len(g) == 3 for g in buf[1:]) and len(buf[0]) <= 3):
                vals[k] = int(''.join(buf)) if ''.join(buf) else None
            buf = []
    return vals, marks


def name_of(line, x_to):
    t = ' '.join(w[4] for w in line if w[2] <= x_to)
    t = re.sub(r'(\s*[.,]\s*){2,}', ' ', t)
    t = re.sub(r'[|!•»«]', ' ', t)
    return ' '.join(t.split()).strip(' .,—-')


POW = re.compile(r'Powiat\s+([^\s—«»]+(?:-\s*[^\s—«»]+)?)', re.I)
CITY = re.compile(r'Miasto\s+(.+?)\s*[—-]+\s*Vil', re.I)
VOIV = re.compile(r'WOJEW[ÓO]DZTWO\s+(\S+)')
TOWNS = re.compile(r'^Mia[s5a][tl]a\b|^Miast\*')
RURAL = re.compile(r'^Gminy\s+wiej')


OFFSETS = np.array([0, 25, 50, 80, 109, 139, 166])     # right edges of a half's 7 number columns


OFFSETS1 = np.array([0, 44, 87, 134, 184])             # Tabl. 1: area, buildings and people 1921/1931


def half_edges(peaks, lo, hi, offsets=None):
    """The 7 column edges of one page half: the template OFFSETS, stretched
    (pages differ by up to 8 %) and placed where it meets most peaks; a
    column whose peak is missing (Wilno p-049: its buildings-1921 column)
    takes the template position.  A spurious peak (p-054: 400) is ignored."""
    O = OFFSETS if offsets is None else offsets
    P = np.array([q for q in peaks if lo <= q < hi])
    best = None
    for i in range(len(P)):
        for j in range(i + 1, len(P)):
            sc = (P[j] - P[i]) / O[-1]
            if not 0.9 <= sc <= 1.1:
                continue
            pred = P[i] + sc * O
            d = np.array([np.min(np.abs(P - x)) for x in pred])
            score = np.minimum(d, 8).sum()
            if best is None or score < best[0]:
                best = (score, pred)
    if best is None:
        return None
    pred = best[1]
    out = []
    for x in pred:
        d = np.abs(P - x)
        out.append(float(P[d.argmin()]) if d.min() <= 6 else float(x))
    return out


def head_bottom(words, default=255):
    """Bottom of the column heads: the lowest '1921'/'1931' near the top."""
    hy = [w[3] for w in words if w[4] in ('1921', '1931') and w[1] < 330]
    return max(hy) + 2 if hy else default


def plain(n):
    import unicodedata
    n = unicodedata.normalize('NFKD', str(n).lower().replace('ł', 'l'))
    return ''.join(c for c in n if c.isalpha())


def unit_key(name):
    """'Błoński' -> 'bloński'-like key; 'Łódź m' -> city key 'lodz m'."""
    n = str(name).strip()
    m = re.match(r'^(.*?)\s*\(?m\b\.?\)?\s*(\(.*\))?$', n) if re.search(r'\bm\b\.?\)?$|\(miasto\)|m\.\s*st', n) else None
    if m:
        return plain(re.sub(r'M\.\s*st\.\s*', '', m.group(1))) + ' m'
    return plain(n)


HEAD = re.compile(r'[PpRr]o[wv][il1]at|rr?ond|Arr|Miasto\s+[A-ZŁŚŻĆ]\w+.*Vil')


def table3(pg, units):
    """units: Tabl. 1's powiats and city counties in printed order; Tabl. 3
    takes them in the same order, so a heading OCR garbled ("Powiat pło< jki",
    "rowiat makowski") is matched among the next few units only."""
    from rapidfuzz import fuzz
    rows, powiat, section, ui = [], None, None, 0
    for p in T3_PAGES:
        words = [w for w in pg[p - 1] if w[1] > head_bottom(pg[p - 1])]   # below the column heads
        peaks = edges(words, 20, 95, 600, min_frac=0.08)
        EL = half_edges(peaks, 95, 340)
        ER = half_edges(peaks, EL[-1] + 40, 600)
        mid = EL[-1] + 5
        for half, (lo, hi, E7) in enumerate(((0, mid, EL), (mid, 600, ER))):
            ws = [w for w in words if lo <= (w[0] + w[2]) / 2 < hi]
            E = E7[3:]
            x_from = E7[2] + 3.5                                # after the arable-land column
            name_to = E7[0] - 20                                # names end before the area column
            pending = None
            for L in lines_of(ws):
                txt = ' '.join(w[4] for w in L)
                nums, marks = read_numbers(L, E, x_from)
                if HEAD.search(txt) and not (nums[2] and nums[3]):
                    city = bool(re.search(r'Miasto\s+[A-ZŁŚŻĆ]\w+.*Vil', txt))
                    if city:
                        own = plain(re.sub(r'^.*?Miasto\s+', '', txt).split('—')[0].split('Vil')[0]) + ' m'
                    else:
                        mm = re.search(r'[PpRr]o[wv][il1]at\s+(\S+?)(?:-\s*(\S+))?(?:\s|$)', txt)
                        own = plain((mm.group(1) + (mm.group(2) or '')) if mm else '')
                    # the heading's own reading if Tabl. 1 knows it; else among the
                    # next few units in printed order ("Powiat pło< jki": płocki)
                    best = max(((fuzz.ratio(own, k), k) for k in units if k.endswith(' m') == city), default=(0, None))
                    if best[0] >= 80:
                        powiat = best[1]
                    else:
                        t = plain(re.sub(r'(Arr|rr?ond).*$', '', txt) if not city else txt.split('Vil')[0])
                        cand = [(fuzz.partial_ratio(units[j].replace(' m', '')[:7], t), -j, j)
                                for j in range(ui, min(ui + 3, len(units))) if units[j].endswith(' m') == city]
                        sc, _, j = max(cand) if cand else (0, 0, None)
                        powiat = units[j] if sc >= 60 else (own or None)
                    if powiat in units:
                        ui = units.index(powiat) + 1
                    section, pending = ('city' if city else None), None
                    continue
                m = VOIV.search(txt)
                if m:
                    continue
                name = name_of([w for w in L if w[0] < name_to and numeric(w[4]) is None], 1e9)
                if (TOWNS.match(name) or re.match(r'^Miasto\b(?!\s+[A-ZŁŚŻĆ]\w)', name)) and len(name) < 30 \
                        and not (nums[2] and nums[3]):
                    section, pending = 'towns', None; continue
                if RURAL.match(name) and not (nums[2] and nums[3]):
                    section, pending = 'rural', None; continue
                if re.match(r'^(Villes|Communes|Commune|Ville)', name) and not (nums[2] and nums[3]):
                    continue
                if not (nums[2] or nums[3]):
                    if name and not re.match(r'^(Tabl|Superf|Podział|Division|Miasto\s)', name):
                        pending = name                      # a name wrapped onto the next line
                    continue
                if pending and (not name or name[:1].islower()):
                    pend = pending.rstrip('\u00ad')
                    name = (pend[:-1] if pend.endswith('-') else pend + ('' if pend != pending else ' ')) + name
                pending = None
                # footnotes at the foot of the page read as rows
                # ("fłecka Dąbrowa", Kutno p-027, is a gmina: its row is complete)
                full = all(v is not None for v in nums)
                if not name or (name[:1].islower() and not full) or len(name.split()) > 4 or (nums[3] or 0) < 50:
                    continue
                rows.append({'page': p, 'half': half, 'y': round(L[0][1], 1), 'unit': powiat,
                             'section': section, 'name': name, **dict(zip(NUM, nums)), 'marks': marks})
    return pd.DataFrame(rows)


def table1(pg):
    rows, voiv = [], None
    for p in T1_PAGES:
        words = [w for w in pg[p - 1] if w[1] > head_bottom(pg[p - 1], 250)]
        peaks = edges(words, 20, 215, 470, min_frac=0.08)
        E = half_edges(peaks, 215, 470, OFFSETS1) if len(peaks) >= 4 else None
        if E is None:
            print(f'Tabl. 1 page {p}: no column fit {peaks}', file=sys.stderr)
            continue
        E = E[-4:]
        cur = None
        for L in lines_of(words):
            nums, _ = read_numbers(L, E, E[0] - 45)
            name = name_of(L, 175)
            if not any(nums) or not name or name[:1].islower() or re.search(r'ludno|chiffre|Bez ', name):
                continue
            if name.startswith('Woj'):
                voiv, cur = name, None
                rows.append({'page': p, 'level': 'voiv', 'voiv': voiv, 'unit': None, 'section': 'all', 'name': name,
                             **dict(zip(NUM, nums))})
                continue
            if TOWNS.match(name) or name.startswith('Miaata'):
                sec = 'towns'
            elif RURAL.match(name):
                sec = 'rural'
            elif name.startswith(('Powiaty', 'Arrond')):
                continue
            else:
                sec, cur = 'all', unit_key(name)
            rows.append({'page': p, 'level': 'powiat' if cur else 'voiv', 'voiv': voiv, 'unit': cur,
                         'section': sec, 'name': name, **dict(zip(NUM, nums))})
    return pd.DataFrame(rows)


def check(g, t1):
    """Sum of the gminas of each unit and section against Tabl. 1."""
    out = []
    for r in t1[t1.level == 'powiat'].itertuples():
        sub = g[g.unit == r.unit]
        if r.section != 'all':
            sub = sub[sub.section == r.section]
        out.append({'unit': r.unit, 'section': r.section, 'n': len(sub), 'pop21_t1': r.pop21,
                    'pop21_sum': sub.pop21.sum(min_count=1), 'pop31_t1': r.pop31, 'pop31_sum': sub.pop31.sum()})
    c = pd.DataFrame(out)
    c['ok21'] = c.pop21_t1 == c.pop21_sum
    c['ok31'] = c.pop31_t1 == c.pop31_sum
    return c


def main():
    pg = pages()
    t1 = table1(pg)
    units = list(dict.fromkeys(t1[(t1.level == 'powiat') & (t1.section == 'all')].unit))
    g = table3(pg, units)
    t1['voiv'] = t1.voiv.ffill()
    g['voiv'] = g.unit.map(t1.drop_duplicates('unit').set_index('unit').voiv)
    c = check(g, t1)
    os.makedirs(OUT, exist_ok=True)
    g.to_csv(os.path.join(OUT, 'gminy_cz1.csv'), index=False)
    t1.to_csv(os.path.join(OUT, 'powiaty_cz1.csv'), index=False)
    c.to_csv(os.path.join(OUT, 'check_cz1.csv'), index=False)
    print(f'Tabl. 1: {len(units)} units; Tabl. 3: {len(g)} rows in {g.unit.nunique()} units')
    a = c[c.section == 'all']
    print(f'units whose gminas add up to the printed total: 1931 {a.ok31.sum()} of {len(a)}, '
          f'1921 {a.ok21.sum()} of {len(a)}')


if __name__ == '__main__':
    main()
