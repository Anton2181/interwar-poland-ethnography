"""Skorowidz gmin RP 1931, part 1 (central and eastern voivodeships): the
population of every town and rural gmina, 30 Sept 1921 and 9 Dec 1931, in
the administrative division of 1 April 1932.

Source: GUS, Skorowidz gmin Rzeczypospolitej Polskiej ... cz. 1 (1933),
MBC edition 14677 (data/raw/skorowidz1921/mbc_14677_skorowidz_gmin_1931_cz1).
The PDF carries a text layer (the library's OCR); its word boxes are read
with `pdftotext -bbox`, so no OCR of our own is needed.

Tabl. 3 (pages 26-54) lists the gminas, two columns of rows per page:
name, area, farmland, arable land, dwelling buildings 1921 and 1931,
people 1921 and 1931.  The Wilno land (Wilno-Troki, Święciany, most of
Oszmiana), outside the 1921 census, has no 1921 figure; Tabl. 1 gives its
1919 census by powiat in footnotes.  A 1921 figure marked 'a' covers only
the part of a gmina counted in 1921 (Oszmiana, Bieniakonie in Lida).
Tabl. 1 (pages 11-21) gives the powiat totals, towns and rural gminas
apart: the check on every gmina row.

Checks: the gminas of 124 of 125 units add up to the printed 1931 total
(the 125th, Białystok city, lost its Tabl. 1 figure), and those of every
voivodeship to its printed total.  The 1921 sums differ only where there was
no 1921 census and in Lida (Tabl. 1's footnoted 134 672 for 133 696).
Misreads are fixed with the column `fix` saying how: from the scan
(config/gmin1931_fixes.csv, config/gmin1931_t1_fixes.csv; this copy's
Tabl. 1 carries corrections by hand), or by `repair`, where one digit or one
missing figure restores the printed total.

Numbers are right-aligned and thousands are set off by a thin space, which
the text layer gives as separate words ("9 415 10 565": 9,415 and 10,565,
with a gap between 415 and 10 no wider than between 9 and 415).  So the
columns' right edges are found per page half (where 3-digit groups end),
and a number is the run of digit groups between two edges.

Parts 2 (western voivodeships: Poznań, Pomorze, Silesia; MBC 14678) and 3
(southern: Kraków, Lwów, Stanisławów, Tarnopol; MBC 14680) have the same
tables.  Part 2 adds a third section, the manor districts (obszary
dworskie); Upper Silesia, German in 1921, has no 1921 figure ('a').

Usage: python skorowidz_gmin1931.py [part]      (1, 2 or 3; default 1)
Output: data/processed/gmin1931/gminy_cz{part}.csv, powiaty_cz{part}.csv,
check_cz{part}.csv
"""
import html, os, re, subprocess, sys
import numpy as np, pandas as pd

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
OUT = os.path.join(ROOT, 'data', 'processed', 'gmin1931')
# part: (MBC edition, Tabl. 1 pages, Tabl. 3 pages)
PARTS = {1: (14677, range(11, 22), range(26, 55)),
         2: (14678, range(7, 12), range(16, 97)),
         3: (14680, range(7, 12), range(14, 86))}
PART = 1
PDF, T1_PAGES, T3_PAGES = None, None, None
DEC = 1                                             # decimals of an area: 1 in part 1, 2 in parts 2 and 3
SKEW = False                                        # straighten askew pages (parts 2 and 3)


def configure(part):
    """Point the module at part 1, 2 or 3.  Parts 2 and 3 are set about 8 %
    narrower: their own column templates."""
    global PART, PDF, T1_PAGES, T3_PAGES, DEC, OFFSETS, OFFSETS1, SKEW
    ed, T1_PAGES, T3_PAGES = PARTS[part]
    PART, DEC = part, (1 if part == 1 else 2)
    SKEW = part != 1 or os.environ.get('GMIN_SKEW') == '1'
    OFFSETS = OFFSETS_1 if part == 1 else np.array([0, 23, 45, 73, 100, 126, 152])
    OFFSETS1 = OFFSETS1_1 if part == 1 else np.array([0, 40.5, 80, 126.5, 173])
    PDF = os.path.join(ROOT, 'data', 'raw', 'skorowidz1921', f'mbc_{ed}_skorowidz_gmin_1931_cz{part}', 'volume.pdf')

SECTIONS = ('towns', 'rural', 'manor')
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


def digits_of(t):
    """t as digits after the OCR confusions, or None."""
    d = t.translate(TRANS) if t else ''
    return d if re.fullmatch(r'\d+', d) else None


def edges(words, n, lo, hi, min_frac=0.15):
    """Right edges of the number columns in [lo, hi): peaks of the x where
    3-digit groups (or decimals: one in part 1, two in parts 2 and 3) end.  Returns the n rightmost."""
    xs = [w[2] for w in words if lo <= w[2] < hi and (v := numeric(w[4])) and re.fullmatch(r'\d{3}|\d+[,.]\d{%d}' % DEC, v)]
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
    vals, marks, buf, prev = [None] * len(E), '', [], 0
    words = []
    for i, w in enumerate(line):
        t, x0, x1 = w[4], w[0], w[2]
        cw = (x1 - x0) / max(len(t), 1)
        at = lambda k: x0 + cw * k                  # x of the k-th character
        straddle = lambda k: any(abs(at(k) - e) <= 4.5 for e in E) and at(k) - x0 > 3 and x1 - at(k) > 3
        # '224,18' (Polesie p-052, Lenin), '750^32' (Płock p-028), "014'25" (Łomża
        # p-045): the groups of two adjacent columns run together over a junk mark
        # '10244|ll' (Klimontów p-038: 10 244 | 11 578), '19i;i4' (Żółkiewka p-041)
        cand = []
        for j in range(1, len(t) - 1):
            if t[j].isdigit() or not straddle(j):
                continue
            for jj in (j + 1, j + 2):
                le, ri = digits_of(t[:j]), digits_of(t[jj:])
                if le and ri and len(le) <= 5 and len(ri) <= 3 and re.search(r'\d', t[:j]):
                    cand.append((min(abs(at(j) - e) for e in E), j, jj, le, ri))
        if cand:
            _, j, jj, le, ri = min(cand)
            words += [(x0, w[1], at(j), w[3], le), (at(jj), w[1], x1, w[3], ri)]
            continue
        # '63010' (Lipno p-027: 8 630 | 10 415), '76212147' (Augustów p-043):
        # digits of two columns with no gap; cut at the column edge, leaving the
        # thousands group 3 digits long when a leading group stands before it
        if re.fullmatch(r'\d{4,}', t) and any(x0 + 4 < e < x1 - 4 for e in E):
            e = min((e for e in E if x0 + 4 < e < x1 - 4), key=lambda e: abs(e - (x0 + x1) / 2))
            k = int(round((e - x0) / cw))
            lead = i > 0 and re.fullmatch(r'\d{1,2}', line[i - 1][4]) and x0 - line[i - 1][2] < 6
            if lead and 2 <= k <= 4:
                k = 3
            if 1 <= k < len(t):
                words += [(x0, w[1], at(k), w[3], t[:k]), (at(k) + 1, w[1], x1, w[3], t[k:])]
                continue
        words.append(w)
    for w in words:
        if w[0] < x_from - 2:
            continue
        # '1336]' (Ćwiklice, cz. 2 p-093: 1 336): a column rule after the figure,
        # past the edge (pages straightened, parts 2-3)
        if SKEW and re.fullmatch(r'\d{3,4}[\]|!lI]', w[4]) and w[2] - min(E, key=lambda e: abs(e - w[2])) > 1.5:
            w = (w[0], w[1], w[2] - (w[2] - w[0]) / len(w[4]), w[3], w[4][:-1])
        if w[4] in ('1', 'i', 'I', 'l', '|', '!', ']') and w[2] - w[0] < 2.2:
            continue                                # a column rule read as '1'
        v = '1' if w[4] in ('i', 'I', 'l', '|', '!', ']') else numeric(w[4])   # 'I 022,4', 'i 270
        if v is None:
            if re.fullmatch(r'[a-e]', w[4]):
                marks += w[4]
            continue
        if re.search(r'[a-e]$', w[4]):
            marks += w[4][-1]
        v = re.sub(r'(?<=\d)[,.]$', '', v)          # '394,' (Porzecze p-052)
        if re.fullmatch(r'\d{1,3}[.,]\d{3}', v):     # '6.466' (Syrniki p-041): areas have one decimal
            v = re.sub(r'\D', '', v)
        if re.search(r'[,.%]', v):                 # an area or a share
            buf = []; continue
        d = [abs(w[2] - e) for e in E]
        k = int(np.argmin(d))
        # '<2' for 'a' (Kamień nad Odrą, cz. 2 p-095): a stray group far left
        # of the next one is not part of its number (a thin space is ~3 pt)
        if buf and w[0] - prev > 8:
            buf = []
        prev = w[2]
        buf.append(re.sub(r'\D', '', v))
        # a leading group close to the edge of a column already filled ('15'
        # of 15 721 just right of the people-1921 edge) starts the next number
        if d[k] <= tol and vals[k] is None:
            # '2 9641' (Dubienka p-040): a column rule run into the last group
            if len(buf) >= 2 and len(buf[-1]) == 4 and buf[-1].endswith('1') and w[2] > E[k] + 1:
                buf[-1] = buf[-1][:3]
            # '2741' (Harbułtowice, cz. 2 p-093: 274): the same, a lone group a
            # character's width past the edge (pages straightened, parts 2-3)
            elif SKEW and len(buf) == 1 and len(buf[0]) == 4 and buf[0].endswith('1') \
                    and w[2] - E[k] >= 0.75 * (w[2] - w[0]) / max(len(w[4]), 1):
                buf[0] = buf[0][:3]
            if len(buf) == 1 or (all(len(g) == 3 for g in buf[1:]) and len(buf[0]) <= 3):
                vals[k] = int(''.join(buf)) if ''.join(buf) else None
            buf = []
    return vals, marks


def name_of(line, x_to):
    # a word with its dot leader runs past x_to: 'm......' (Bydgoszcz m, cz. 2 p-007)
    t = ' '.join(w[4] if w[2] <= x_to else re.sub(r'[.,]{3,}.*$', '', w[4]) for w in line
                 if w[2] <= x_to or w[0] < x_to and re.match(r'^[^\d\W]+[.,]{3,}', w[4]))
    t = re.sub(r'(\s*[.,]\s*){2,}', ' ', t)
    t = re.sub(r'[|!•»«■^"?;<_]', ' ', t)
    t = ' '.join(t.split()).strip(' .,—-\'’')
    t = re.sub(r'^[Il1]\s+(?=[A-ZŁŚŻĆ(])', '', t)     # 'I Babienica', 'I Gminy wiejskie' (cz. 2 p-093): a rule
    return re.sub(r'(\s+[.\'’])+$', '', t)


POW = re.compile(r'Powiat\s+([^\s—«»]+(?:-\s*[^\s—«»]+)?)', re.I)
CITY = re.compile(r'Miasto\s+(.+?)\s*[—-]+\s*Vil', re.I)
VOIV = re.compile(r'WOJEW[ÓO]DZTWO\s+(\S+)')
# 'Miásta — VU les' (p-040), 'miasta — Villes' (p-031); not a footnote's
# 'miasta Ostrowca dla roku 1921' (p-037)
TOWNS = re.compile(r'^[Mm]i[aáà][s5a][tl]a\b\s*(?:[—-]|V|W|$)|^Miast\*')
RURAL = re.compile(r'^Gminy\s+[wW]iej')             # 'Gminy Wiejskie' (cz. 2 p-051)
MANOR = re.compile(r'^Obszary\s+dwor')


OFFSETS_1 = np.array([0, 25, 50, 80, 109, 139, 166])   # right edges of a half's 7 number columns
OFFSETS1_1 = np.array([0, 44, 87, 134, 184])           # Tabl. 1: area, buildings and people 1921/1931
OFFSETS, OFFSETS1 = OFFSETS_1, OFFSETS1_1               # the part's own (configure)
configure(1)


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


def deskew(ws, E7, lo, hi):
    """Parts 2 and 3 are scanned askew: a column's right edge drifts up to
    12 pt from top to bottom of a page (cz. 2 p-093), so a figure is cut at
    an edge it overruns ('21288' read as 2128 | 8).  The drift is fitted as
    a line in y to the ends of 3-digit groups near an edge; the words are
    shifted back by it and the edges found again."""
    pts = [(w[1], w[2] - min(E7, key=lambda e: abs(e - w[2]))) for w in ws
           if (v := numeric(w[4])) and re.fullmatch(r'\d{3}', v) and min(abs(e - w[2]) for e in E7) < 9]
    if len(pts) < 15:
        return ws, E7
    y, d = np.array(pts).T
    keep = np.ones(len(y), bool)
    for _ in range(3):
        b, a = np.polyfit(y[keep], d[keep], 1)
        keep = np.abs(d - (a + b * y)) < 2.5
        if keep.sum() < 10:
            return ws, E7
    y0 = float(np.median(y))
    out = [(w[0] - b * (w[1] - y0), w[1], w[2] - b * (w[1] - y0), w[3], w[4]) for w in ws]
    peaks = edges(out, 10, lo, hi, min_frac=0.08)
    E = half_edges(peaks, lo, hi)
    return (out, E) if E is not None else (ws, E7)


def snap_counts(ws, E7):
    """The buildings columns of a half page of small manors hold no 3-digit
    group, so the template alone places them, up to 9 pt off (cz. 2 p-035:
    Krotoszyn's 1-2 digit counts end at 204 and 231, the template at 212 and
    239).  A count column's edge moves to where its short figures end, if
    most of them end at one place within 13 pt left or 5 pt right of it."""
    E7 = list(E7)
    for k in (3, 4, 5, 6):
        xs = []
        for L in lines_of(ws):
            for i, w in enumerate(L):
                if not re.fullmatch(r'\d{1,3}', w[4]) or not E7[k] - 13 <= w[2] <= E7[k] + 5 or w[0] < E7[k - 1] + 2:
                    continue
                nxt = L[i + 1] if i + 1 < len(L) else None
                if nxt and re.fullmatch(r'\d{3}', nxt[4]) and nxt[0] - w[2] < 6:
                    continue                                # the thousands of a longer figure
                xs.append(w[2])
        if len(xs) < 8:
            continue
        xs = np.array(xs)
        top = max(np.arange(E7[k] - 13, E7[k] + 5.5, 0.5), key=lambda x: (np.abs(xs - x) <= 1.5).sum())
        if (np.abs(xs - top) <= 1.5).sum() >= 0.6 * len(xs) and abs(top - E7[k]) > 3:
            E7[k] = float(top)
    return E7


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


# a city heading: 'Miasto Gniezno — Ville de Gniezno', also 'Kille de' (cz. 2 p-019)
HEAD = re.compile(r'[PpRr]o[wv][il1]at|rr?ond|Arr|Miasto\s+[A-ZŁŚŻĆ]\w+.*(?:[VK]il|\bde\s+[A-ZŁŚŻĆ])')


def is_head(t):
    """A powiat or city heading, not a footnote that names one ("c Liczba
    ludności powiatu Święciany, nieobjętego spisem 1921", p-048)."""
    t = t.strip()
    if re.match(r'^\W{0,2}([PpRr]o[wv][il1]at\s|A?rr?ond|Miasto\s+[A-ZŁŚŻĆ]\w+.*(?:[VK]il|\bde\s+[A-ZŁŚŻĆ]))', t):
        return True
    return bool(re.search(r'—.*(Arr|rrond)', t)) and len(t.split()) <= 9 and t[:1].isupper()


def table3(pg, units):
    """units: Tabl. 1's powiats and city counties in printed order; Tabl. 3
    takes them in the same order, so a heading OCR garbled ("Powiat pło< jki",
    "rowiat makowski") is matched among the next few units only."""
    from rapidfuzz import fuzz
    rows, powiat, section, ui, seat = [], None, None, 0, None
    for p in T3_PAGES:
        words = [w for w in pg[p - 1] if w[1] > head_bottom(pg[p - 1])]   # below the column heads
        peaks = edges(words, 20, 95, 600, min_frac=0.08)
        EL = half_edges(peaks, 95, 340)
        ER = half_edges(peaks, EL[-1] + 40, 600)
        mid = EL[-1] + 5
        for half, (lo, hi, E7) in enumerate(((0, mid, EL), (mid, 600, ER))):
            ws = [w for w in words if lo <= (w[0] + w[2]) / 2 < hi]
            if SKEW:
                ws, E7 = deskew(ws, E7, lo, hi)
                E7 = snap_counts(ws, E7)
            E = E7[3:]
            x_from = E7[2] + 3.5                                # after the arable-land column
            name_to = E7[0] - 20                                # names end before the area column
            pending = carry = None
            for L in lines_of(ws):
                txt = ' '.join(w[4] for w in L)
                nums, marks = read_numbers(L, E, x_from)
                # a row's 1931 figures set a little higher, on the heading line
                # above it (Gostynin p-026: 702 and 7 783 on "Miasta — Villes")
                last, carry = carry, (nums if any(v is not None for v in nums) else None)
                # the French half alone where 'Miasto Gdynia' is lost (cz. 2 p-074)
                vd = re.match(r'^\W*[VK]ille\s+de\s+([A-ZŁŚŻĆ][^\s.]+)', txt)
                if (is_head(txt) or vd) and not (nums[2] and nums[3]):
                    city = bool(vd or re.search(r'Miasto\s+[A-ZŁŚŻĆ]\w+.*(?:[VK]il|\bde\s+[A-ZŁŚŻĆ])', txt))
                    if vd:
                        own = plain(vd.group(1)) + ' m'
                    elif city:
                        own = plain(re.sub(r'^.*?Miasto\s+', '', txt).split('—')[0].split('Vil')[0]) + ' m'
                    else:
                        mm = re.search(r'[PpRr]o[wv][il1]at\s+(\S+?)(?:-\s*(\S+))?(?:\s|$)', txt)
                        own = plain((mm.group(1) + (mm.group(2) or '')) if mm else '')
                    # the heading's own reading if Tabl. 1 knows it; else among the
                    # next few units in printed order ("Powiat pło< jki": płocki)
                    # two powiats share a name (Szczuczyn, Białystok and Nowogródek
                    # voivodeships): of equal readings the next in printed order
                    best = max(((fuzz.ratio(own, k.split('#')[0]), -abs(i - ui), k) for i, k in enumerate(units)
                                if k.endswith(' m') == city), default=(0, 0, None))
                    best = (best[0], best[2])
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
                    ms = re.search(r'\b(?:de|d)\s+([A-ZŁŚŻĆ][^\s.]+)\.?\s*$', txt)
                    seat = ms.group(1) if ms else None
                    section, pending = ('city' if city else None), None
                    continue
                m = VOIV.search(txt)
                if m:
                    continue
                name = name_of([w for w in L if w[0] < name_to and numeric(w[4]) is None], 1e9)
                # (a heading may carry the next row's figures: Płock p-028)
                # 'Miasto — Ville', not the village 'Miasto wice' (Miastowice, cz. 2 p-067)
                if (TOWNS.match(name) or re.match(r'^Miasto\b\s*(?:[—-]|V|$)', name)) and len(name) < 30:
                    section, pending = 'towns', None; continue
                if RURAL.match(name) and len(name) < 30:
                    section, pending = 'rural', None; continue
                if MANOR.match(name) and len(name) < 30:
                    section, pending = 'manor', None; continue
                if re.match(r'^(Villes|Communes|Commune|Ville|Terrains)', name) and not (nums[2] and nums[3]):
                    # the French line names the section too, where the Polish one
                    # is lost (Działdowo, cz. 2 p-073: only 'Communes rurales')
                    sec = {'V': 'towns', 'C': 'rural', 'T': 'manor'}[name[0]]
                    if section != 'city' and len(name) < 30 and not re.match(r'^Ville\s+de', name):
                        section, pending = sec, None
                    continue
                if last and len(last) == len(nums):
                    nums = [v if v is not None else c for v, c in zip(nums, last)]
                # area, km²: the decimal ending at the first column's edge ('1 022,4': two words)
                aw = [w for w in L if name_to - 10 < w[0] and w[2] < E7[0] + 6]
                at = ''.join(re.sub(r'[^\d,.]', '', numeric(w[4]) or '') for w in aw)
                ma = re.search(r'(\d{1,4})[,.](\d{%d})$' % DEC, at)   # '23,8|' (p-034, a rule after it): none
                area = float(f'{ma.group(1)}.{ma.group(2)}') if ma else None
                # a row whose people figure the text layer lost ('m' for 717,
                # Jarząbkowice cz. 2 p-094) keeps its place: `repair` fills it in
                lost = SKEW and area is not None and nums[1] is not None and name[:1].isupper()
                # (a manor district of a few people, 'Kąty 2 2 11 9': kept in parts 2-3)
                # 'Rabe ad Bali- 688' / 'gród . . . 23,14 ... 456' (cz. 3 p-044): the
                # first line of a two-line name carries a raised figure only
                nw = [w[4] for w in L if w[0] < name_to and numeric(w[4]) is None]
                raised = SKEW and area is None and nums[0] is None and nums[1] is None and bool(nw) \
                    and nw[-1].endswith(('-', '\u00ad')) and name[:1].isupper()
                if (not (nums[2] or nums[3]) or raised) and not lost:
                    # 'Skarżysko - Ka-' / 'mienna' (p-036): the end of the row above's name
                    if name and name[:1].islower() and len(name.split()) == 1 and rows and rows[-1]['page'] == p \
                            and rows[-1]['half'] == half and L[0][1] - rows[-1]['y'] < 13 and rows[-1].get('hy'):
                        rows[-1]['name'] = re.sub(r'\s*-\s*', '-', rows[-1]['name'] + name)
                        continue
                    if name and not re.match(r'^(Tabl|Superf|Podział|Division|Miasto\s)', name):
                        pending, pending_x = name, L[0][0]  # a name wrapped onto the next line
                        nw = [w[4] for w in L if w[0] < name_to and numeric(w[4]) is None]
                        hyph = bool(nw) and nw[-1].endswith(('-', '\u00ad'))
                    continue
                # 'Brzostowica' / 'Mała' (p-044)
                adj = re.match(r'^(Mał[aey]|Wielk(?:a|i|ie)|Star[aey]|Now[aey]|Doln[aey]|Górn[aey]|Duż[aey])$', name)
                # 'Siemianowice' / 'Śląskie', 'Rozdzień-' / 'Szopienice' (cz. 2 p-093):
                # the second line of a name is indented
                ind = pending and L[0][0] > pending_x + 4
                if pending and (not name or name[:1].islower() or adj or ind):
                    # 'Nowo - Świę-' + 'ciany t' (p-048), 'Michów Lubar-' + 'towski' (p-041)
                    name = pending.rstrip('\u00ad') + ('' if hyph and not adj else ' ') + re.sub(r'\s+[a-z]$', '', name)
                    name = re.sub(r'\s*-\s*', '-', name)
                pending = carry = None
                # Olkusz (p-036): the seat's row has no name in the text layer
                if not name and all(v is not None for v in nums):
                    named = {r['name'] for r in rows if r['unit'] == powiat}
                    name = seat if section == 'towns' and seat and seat not in named else '?'
                # footnotes at the foot of the page read as rows
                # ("fłecka Dąbrowa", Kutno p-027, is a gmina: its row is complete)
                full = nums[1] is not None and nums[3] is not None
                # a small manor with both people figures and its area, its counts
                # lost (Podborowo 17 / 21, cz. 2 p-050)
                small = area is not None and name[:1].isupper() and nums[2] is not None and nums[3] is not None
                # (a row keeps a figure the text layer lost: Kamieniec Litewski p-051, 1931)
                name = re.sub(r'(\s+[a-e])+$', '', name)  # 'Terło Rustykalne a a a a' (cz. 3 p-055): footnote marks
                # ('Wola Wielka vel Wola Dalsza', cz. 3 p-047: five words)
                if not name or (name[:1].islower() and not full) \
                        or len([t for t in name.split() if t not in ('vel', 'ad')]) > 4 \
                        or (max(nums[2] or 0, nums[3] or 0) < 50 and not (lost or SKEW and (full or small))):
                    continue
                if sum(v is not None for v in nums) < 2 and not lost:
                    continue                        # 'En vertu ... 1923' (p-034): a footnote
                name = re.sub(r'^[a-z|!1]\s+(?=[A-ZŁŚŻĆ])', '', name)     # 'i Hoduciszki' (p-048)
                nw = [w[4] for w in L if w[0] < name_to and numeric(w[4]) is None]
                if SKEW:
                    # manor districts of a few dozen people are common in part 2
                    # (Stopka, cz. 2 p-017: 41 and 49); only a figure below its
                    # buildings is impossible
                    for y, bl in ((2, 0), (3, 1)):
                        if nums[y] is not None and nums[bl] is not None and nums[y] < nums[bl]:
                            nums[y] = None
                elif nums[2] is not None and nums[2] < 50:
                    nums[2] = None                  # Miadzioł (p-048): 1921 given jointly with Kobylnik
                rows.append({'page': p, 'half': half, 'y': round(L[0][1], 1), 'unit': powiat,
                             'section': section, 'name': name, 'area': area, **dict(zip(NUM, nums)), 'marks': marks,
                             'hy': bool(nw) and nw[-1].endswith(('-', '\u00ad'))})
    return pd.DataFrame(rows).drop(columns='hy')


def apply_fixes(g):
    """Figures read off the scan where the text layer is wrong
    (config/gmin1931_fixes.csv), and whole rows it lost
    (config/gmin1931_rows.csv: Komarno, cz. 3 p-052, whose figures are
    printed on Rudki's line, Rudki's on the heading line)."""
    f = pd.read_csv(os.path.join(ROOT, 'config', 'gmin1931_fixes.csv'), dtype=str)
    f = f[f.part.astype(int) == PART]
    g = g.copy()
    g['fix'] = ''
    a = pd.read_csv(os.path.join(ROOT, 'config', 'gmin1931_rows.csv'))
    a = a[a.part == PART]
    for r in a.itertuples():
        if ((g.unit == r.unit) & (g.section == r.section) & (g.name == r.name)).any():
            print(f'gmin1931 row not added, it is there: {tuple(r)}', file=sys.stderr)
            continue
        g = pd.concat([g, pd.DataFrame([{'page': r.page, 'half': r.half, 'y': np.nan, 'unit': r.unit,
                                         'section': r.section, 'name': r.name, 'area': r.area,
                                         **{k: float(getattr(r, k)) for k in NUM}, 'marks': '',
                                         'fix': 'row from the scan; '}])], ignore_index=True)
    for r in f.itertuples():
        m = (g.page == int(r.page)) & (g.section == r.section) & (g.name == r.name)
        if pd.notna(r.unit):                        # two 'Góra' on cz. 2 p-093
            m &= g.unit == r.unit
        if m.sum() != 1:
            print(f'gmin1931 fix not applied, {m.sum()} rows: {tuple(r)}', file=sys.stderr)
            continue
        i = g.index[m][0]
        old = g.at[i, r.field]
        g.at[i, r.field] = r.value if r.field == 'name' else float(r.value)
        g.at[i, 'fix'] += f'{r.field} {old}->{r.value} (scan); '
    return g


def apply_t1_rows(t1):
    """Whole Tabl. 1 rows read off the scan where a page's text layer is past
    repair (cz. 3 p-008: Kolbuszowa, Krosno and Lesko, whose line lost its
    name), from config/gmin1931_t1_rows.csv: they take the place of the
    unit's rows, or follow the unit named in `after`."""
    f = pd.read_csv(os.path.join(ROOT, 'config', 'gmin1931_t1_rows.csv'), dtype={'after': str})
    f = f[f.part == PART]
    for u, fu in f.groupby('unit', sort=False):
        own = t1.index[(t1.level == 'powiat') & (t1.unit == u)]
        if len(own):
            at = own[0]
        else:
            prev = t1.index[(t1.level == 'powiat') & (t1.unit == fu.after.iloc[0])]
            at = (prev[-1] if len(prev) else t1.index[-1]) + 0.5
        ref = t1.loc[t1.index[t1.index <= at][-1]]
        add = pd.DataFrame({'page': ref.page, 'level': 'powiat', 'voiv': ref.voiv, 'unit': u, 'section': fu.section,
                            'name': fu.name, 'n_gm': fu.n_gm.astype(float), **{k: fu[k].astype(float) for k in NUM}})
        add.index = at + np.arange(len(add)) * 1e-3
        t1 = pd.concat([t1.drop(own), add]).sort_index()
    return t1.reset_index(drop=True)


def apply_t1_fixes(t1):
    """Tabl. 1 figures the text layer lost or misread, and printed figures
    corrected by hand in this copy (config/gmin1931_t1_fixes.csv)."""
    f = pd.read_csv(os.path.join(ROOT, 'config', 'gmin1931_t1_fixes.csv'), dtype=str)
    f = f[f.part.astype(int) == PART]
    t1 = t1.copy()
    for r in f.itertuples():
        m = (t1.level == 'powiat') & (t1.unit == r.unit) & (t1.section == r.section)
        if m.sum() != 1:
            print(f'Tabl. 1 fix not applied, {m.sum()} rows: {tuple(r)}', file=sys.stderr)
            continue
        t1.loc[m, r.field] = float(r.value)
    return t1


def city_rows(g, t1):
    """City counties: their figures from Tabl. 1 (the Tabl. 3 lines of the
    big cities are often garbled: '186 497' for Sosnowiec's 86 497)."""
    cities = t1[(t1.level == 'powiat') & (t1.section == 'all') & (t1.unit.str.endswith(' m') | (t1.unit == 'mstwarszawa'))]
    own = g[g.unit.isin(cities.unit)].drop_duplicates('unit').set_index('unit')
    g = g[~(g.unit.isin(cities.unit) | g.unit.isna())]
    add = pd.DataFrame({'page': cities.page, 'unit': cities.unit, 'section': 'city', 'name': cities.name,
                        **{k: cities[k] for k in NUM}, 'fix': 'from Tabl. 1'})
    for k in NUM:                                   # Białystok 1931 (Tabl. 1 line lost it)
        miss = add[k].isna() & add.unit.isin(own.index)
        if miss.any():
            add.loc[miss, k] = add.loc[miss, 'unit'].map(own[k]).astype(float)
            add.loc[miss, 'fix'] += f'; {k} from Tabl. 3'
    return pd.concat([g, add], ignore_index=True)


def loose_section(name):
    """A section line the OCR garbled, matched loosely on its start."""
    from rapidfuzz import fuzz
    k = plain(name)
    for sec, ref, cut in (('towns', 'miasta', 72), ('rural', 'gminywiejskie', 80), ('manor', 'obszarydworskie', 80)):
        if fuzz.ratio(k[:len(ref)], ref) >= cut:
            return sec
    return None


def table1(pg):
    rows, voiv = [], None
    for p in T1_PAGES:
        words = [w for w in pg[p - 1] if w[1] > head_bottom(pg[p - 1], 250)]
        peaks = edges(words, 20, 215, 470, min_frac=0.08)
        E = half_edges(peaks, 215, 470, OFFSETS1) if len(peaks) >= 4 else None
        if E is None:
            print(f'Tabl. 1 page {p}: no column fit {peaks}', file=sys.stderr)
            continue
        E5, E = E, E[-4:]
        cur = None
        for L in lines_of(words):
            nums, _ = read_numbers(L, E, E[0] - 45)
            # the number of gminas, right-aligned about 46 pt left of the area's edge
            cnt = [int(v) for w in L if E5[0] - 56 <= w[2] <= E5[0] - 38 and w[0] > 170
                   and (v := numeric(w[4])) and re.fullmatch(r'\d{1,3}', v)]
            n_gm = cnt[-1] if cnt else None
            name = name_of(L, 175)
            if not any(nums) or not name or name[:1].islower() or re.search(r'ludno|chiffre|Bez ', name):
                continue
            if name.startswith('Woj'):
                voiv, cur = name, None
                rows.append({'page': p, 'level': 'voiv', 'voiv': voiv, 'unit': None, 'section': 'all', 'name': name,
                             'n_gm': n_gm, **dict(zip(NUM, nums))})
                continue
            if name.startswith(('Uwaga', 'Note')):
                continue                            # 'Uwaga. Liczba budynków ... 1921' (cz. 2 p-011)
            if re.match(r'^[Mm]i[aáà][s5a][tl]a\b|^Miast\*', name) or name.startswith('Miaata'):
                sec = 'towns'
            elif RURAL.match(name):
                sec = 'rural'
            elif MANOR.match(name):
                sec = 'manor'
            elif name.startswith(('Powiaty', 'Arrond')):
                continue
            elif loose_section(name):
                sec = loose_section(name)           # 'Misst', 'Gminy wiajskie', 'Obazary dworskie' (cz. 2)
            else:
                sec, cur = 'all', unit_key(name)
                if any(r['unit'] == cur and r['voiv'] != voiv for r in rows):
                    cur += '#2'                     # Szczuczyński of Nowogródek
            rows.append({'page': p, 'level': 'powiat' if cur else 'voiv', 'voiv': voiv, 'unit': cur,
                         'section': sec, 'name': name, 'n_gm': n_gm, **dict(zip(NUM, nums))})
    return pd.DataFrame(rows)


def digit_shifts(v, D):
    """Values v - D that differ from v in one digit (the OCR swapped a digit),
    or lose a leading digit ('114 314' for 14 314)."""
    s, out = str(int(v)), []
    if D <= 0 or v - D <= 0:
        return out if D >= 0 or v - D <= 0 else [v - D] if len(str(int(v - D))) == len(s) and \
            sum(a != b for a, b in zip(s, str(int(v - D)))) == 1 else out
    t = str(int(v - D))
    if len(t) == len(s) and sum(a != b for a, b in zip(s, t)) == 1:
        out.append(v - D)
    if len(t) == len(s) - 1 and (s[1:] == t or s[:-1] == t and s.endswith('1')):
        out.append(v - D)                           # or a rule read as a last '1' (2741 for 274)
    return out


def repair(g, t1):
    """Misreads that the printed totals give away, fixed and logged in `fix`:
    (1) a footnote mark read as a last digit ('4 102a' as 41020, Krewo p-047)
    or a rule as one (Mosty 6511 for 651), seen as a 1921 figure ten times
    too large beside its 1931 one; (2) one wrong digit or a leading digit too
    many, when a section's sum is off by exactly that and only one row can
    take the change; (3) one missing figure in a section, as the printed total
    less the rest."""
    g = g.copy()
    for a, b in (('pop21', 'pop31'), ('bld21', 'bld31')):
        r = g[b] / g[a]
        bad = (r < 0.3) & g[a].notna() & g[b].notna()
        for i in g.index[bad]:
            v = int(g.at[i, a]) // 10
            if 0.6 <= g.at[i, b] / v <= 3:
                g.loc[i, 'fix'] += f'{a} {int(g.at[i, a])}->{v}; '
                g.at[i, a] = v
    tot = t1[t1.level == 'powiat'].pivot_table(index='unit', columns='section', values=['pop21', 'pop31'],
                                                aggfunc='first')
    for (u, sec), sub in g[g.section.isin(SECTIONS)].groupby(['unit', 'section']):
        for y, o in (('pop21', 'pop31'), ('pop31', 'pop21')):
            if u not in tot.index:
                continue
            row = tot.loc[u]
            targets = {row.get((y, sec))}
            if pd.notna(row.get((y, 'all'))):
                targets.add(row.get((y, 'all')) - sum(row.get((y, o_)) for o_ in SECTIONS
                                                      if o_ != sec and pd.notna(row.get((y, o_)))))
            targets = {t for t in targets if pd.notna(t)}
            ssum = sub[y].sum()
            if not targets or ssum in targets:
                continue
            done = False
            for t in sorted(targets):
                D = ssum - t
                cand = [(i, nv) for i in sub.index if pd.notna(sub.at[i, y]) for nv in digit_shifts(sub.at[i, y], D)
                        if pd.isna(sub.at[i, o]) or 0.5 <= (nv / sub.at[i, o]) ** (1 if y == 'pop31' else -1) <= 3]
                if len(cand) == 1:
                    i, nv = cand[0]
                    g.loc[i, 'fix'] += f'{y} {int(g.at[i, y])}->{int(nv)} (sum); '
                    g.at[i, y] = nv
                    done = True
                    break
                miss = sub.index[sub[y].isna() & (sub[o].notna() | (y == 'pop31') & sub.bld31.notna())]
                if len(miss) == 1 and D < 0:
                    i = miss[0]
                    # Upper Silesia has no 1921 figure: people per building instead
                    ok = 0.3 <= ((-D) / sub.at[i, o]) ** (1 if y == 'pop21' else -1) <= 3 if pd.notna(sub.at[i, o]) \
                        else 3 <= (-D) / sub.at[i, 'bld31'] <= 40
                    if ok:
                        g.at[i, y] = -D
                        g.loc[i, 'fix'] += f'{y} from the printed total; '
                        done = True
                        break
            if done:
                sub = g.loc[sub.index]
    return g


def check(g, t1):
    """Sum of the gminas of each unit and section against Tabl. 1."""
    out = []
    for r in t1[t1.level == 'powiat'].itertuples():
        sub = g[g.unit == r.unit]
        if r.section != 'all':
            sub = sub[sub.section == r.section]
        out.append({'unit': r.unit, 'section': r.section, 'n': len(sub), 'n_t1': r.n_gm, 'pop21_t1': r.pop21,
                    'pop21_sum': sub.pop21.sum(min_count=1), 'pop31_t1': r.pop31, 'pop31_sum': sub.pop31.sum()})
    c = pd.DataFrame(out)
    # Tabl. 1's own misreads ("6 273" for 61 273): a sum also checks against
    # the other two printed figures of its powiat (all = towns + rural)
    for y in ('21', '31'):
        w = c.pivot_table(index='unit', columns='section', values='pop%s_t1' % y, aggfunc='first')
        for sec in ('all',) + SECTIONS:
            if sec not in w:
                w[sec] = np.nan
        parts = w[list(SECTIONS)].fillna(0)
        alt = {'all': parts.sum(axis=1), **{sec: w['all'] - parts.drop(columns=sec).sum(axis=1) for sec in SECTIONS}}
        c['alt%s' % y] = [alt[r.section].get(r.unit, np.nan) for r in c.itertuples()]
        s_, t_ = c['pop%s_sum' % y], c['pop%s_t1' % y]
        # or towns and rural sums together make the printed powiat total
        ss = c[c.section != 'all'].groupby('unit')['pop%s_sum' % y].sum()
        both = c.unit.map(ss) == c.unit.map(w['all'])
        c['ok%s' % y] = (s_ == t_) | (s_ == c['alt%s' % y]) | ((c.section != 'all') & both)
    return c


def main(part=1):
    configure(part)
    pg = pages()
    t1 = apply_t1_fixes(apply_t1_rows(table1(pg)))
    units = list(dict.fromkeys(t1[(t1.level == 'powiat') & (t1.section == 'all')].unit))
    g = table3(pg, units)
    t1['voiv'] = t1.voiv.ffill()
    g = city_rows(repair(apply_fixes(g), t1), t1)
    g['voiv'] = g.unit.map(t1.drop_duplicates('unit').set_index('unit').voiv)
    g.loc[g.unit == 'mstwarszawa', 'voiv'] = 'M. st. Warszawa'
    c = check(g, t1)
    os.makedirs(OUT, exist_ok=True)
    g.to_csv(os.path.join(OUT, f'gminy_cz{part}.csv'), index=False)
    t1.to_csv(os.path.join(OUT, f'powiaty_cz{part}.csv'), index=False)
    c.to_csv(os.path.join(OUT, f'check_cz{part}.csv'), index=False)
    print(f'Tabl. 1: {len(units)} units; Tabl. 3: {len(g)} rows in {g.unit.nunique()} units')
    a = c[c.section == 'all']
    print(f'units whose gminas add up to the printed total: 1931 {a.ok31.sum()} of {len(a)}, '
          f'1921 {a.ok21.sum()} of {len(a)}')
    v = t1[(t1.level == 'voiv') & (t1.section == 'all') & t1.n_gm.notna()].set_index('voiv')
    s = g.groupby('voiv')[['pop21', 'pop31']].sum()
    print('voivodeships whose gminas add up to the printed total: 1931',
          int((s.pop31 == v.pop31.reindex(s.index)).sum()), 'of', len(s), '; 1921',
          int((s.pop21 == v.pop21.reindex(s.index)).sum()), '(Wilno land: no 1921 census; Lida: a footnoted figure)')
    print(f'{len(g)} rows, {(g.fix.fillna('') != '').sum()} with a logged fix; 1931 total {int(g.pop31.sum()):,}')


if __name__ == '__main__':
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 1)
