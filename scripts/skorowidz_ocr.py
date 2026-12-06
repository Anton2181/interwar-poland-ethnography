"""OCR of the 1921 locality gazetteer: Skorowidz miejscowości Rzeczypospolitej
Polskiej (GUS 1923-26), one row per locality.

Columns (Polesie volume, T. 8; 22 printed columns):
   1 name, 2 kind (wieś, folwark, kolonja, osada, okolica, przysiółek, ...),
   3-4 buildings (inhabited houses; other inhabited buildings),
   5 population, 6 men, 7 women,
   8-14 religion: rc, orth, ev, other Christian (incl. Greek Catholic), jew,
        other non-Christian, unknown,
  15-22 nationality: pl, bel, rus (Ruthenian/Ukrainian), tut ("tutejsza"),
        de, jew, other, unknown.
Every row satisfies three equations, used to verify and repair the OCR:
  pop = men + women = sum(religion) = sum(nationality).
Gmina rows ("16. Gm. Turna") carry the gmina totals and head their
localities; town rows head each powiat.

Usage: python skorowidz_ocr.py <volume_tag> <page images...> [--redo | --skew-retry | --below-retry]
Output: data/interim/skorowidz1921/<volume_tag>/<page>.json
"""
import itertools, json, os, re, sys, time
os.environ.setdefault('OMP_THREAD_LIMIT', '1')
for _v in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ.setdefault(_v, '1')
import cv2, numpy as np
sys.path.insert(0, os.path.dirname(__file__))
import table_ocr as T
import page_pipeline as P

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
# Column layouts.  Polesie (t. VIII; also the other former Russian-partition
# volumes): name, kind, 20 numbers.  Galicia (t. XIII-XV): name, 18 numbers
# (Greek Catholic religion, Ruthenian nationality; no kind column; towns,
# rural gminas and manor estates in separate sections).
LAYOUTS = {
    'polesie': dict(
        numcols=['bld', 'bld_oth', 'pop', 'm', 'k',
                 'rel_rc', 'rel_orth', 'rel_ev', 'rel_ochr', 'rel_jew', 'rel_onchr', 'rel_unk',
                 'nat_pl', 'nat_bel', 'nat_rus', 'nat_tut', 'nat_de', 'nat_jew', 'nat_oth', 'nat_unk'],
        rel=range(5, 12), nat=range(12, 20), first_num=2, has_kind=True,
        # column widths of a clean page (p-018), name column first
        template=[411, 115, 99, 75, 123, 107, 107, 91, 75, 75, 74, 91, 75, 73, 88, 91, 91, 108, 74, 75, 75, 122]),
    'galicia': dict(
        numcols=['bld', 'bld_oth', 'pop', 'm', 'k',
                 'rel_rc', 'rel_gc', 'rel_ev', 'rel_ochr', 'rel_jew', 'rel_onchr', 'rel_unk',
                 'nat_pl', 'nat_rus', 'nat_de', 'nat_jew', 'nat_oth', 'nat_unk'],
        rel=range(5, 12), nat=range(12, 18), first_num=1, has_kind=False,
        template=[466, 124, 70, 109, 109, 108, 110, 108, 70, 70, 108, 70, 71, 108, 109, 70, 108, 70, 70]),
    # t. VII cz. 1 (Nowogródek): kind column, Orthodox, six nationalities with
    # Belarusian (no Ruthenian / tutejszy columns)
    'nowogrodek': dict(
        numcols=['bld', 'bld_oth', 'pop', 'm', 'k',
                 'rel_rc', 'rel_orth', 'rel_ev', 'rel_ochr', 'rel_jew', 'rel_onchr', 'rel_unk',
                 'nat_pl', 'nat_bel', 'nat_de', 'nat_jew', 'nat_oth', 'nat_unk'],
        rel=range(5, 12), nat=range(12, 18), first_num=2, has_kind=True,
        template=[391, 114, 96, 73, 117, 106, 106, 105, 107, 74, 74, 107, 76, 76, 109, 109, 75, 107, 73, 57]),
    # t. IX (Wołyń): as Nowogródek with Ruthenian (Ukrainian) in place of
    # Belarusian; Czechs are under "other"
    'wolyn': dict(
        numcols=['bld', 'bld_oth', 'pop', 'm', 'k',
                 'rel_rc', 'rel_orth', 'rel_ev', 'rel_ochr', 'rel_jew', 'rel_onchr', 'rel_unk',
                 'nat_pl', 'nat_rus', 'nat_de', 'nat_jew', 'nat_oth', 'nat_unk'],
        rel=range(5, 12), nat=range(12, 18), first_num=2, has_kind=True,
        template=[417, 120, 103, 77, 124, 113, 111, 113, 112, 77, 77, 111, 78, 76, 113, 110, 77, 110, 78, 60]),
    # t. IV (Lublin): the Wołyń columns, other widths
    'lublin': dict(
        numcols=['bld', 'bld_oth', 'pop', 'm', 'k',
                 'rel_rc', 'rel_orth', 'rel_ev', 'rel_ochr', 'rel_jew', 'rel_onchr', 'rel_unk',
                 'nat_pl', 'nat_rus', 'nat_de', 'nat_jew', 'nat_oth', 'nat_unk'],
        rel=range(5, 12), nat=range(12, 18), first_num=2, has_kind=True,
        template=[396, 119, 103, 73, 100, 106, 103, 104, 104, 72, 72, 104, 72, 56, 104, 104, 72, 104, 72, 59]),
    # t. XII (Kraków voivodeship, western Galicia): the Galician columns, other widths
    'krakow': dict(
        numcols=['bld', 'bld_oth', 'pop', 'm', 'k',
                 'rel_rc', 'rel_gc', 'rel_ev', 'rel_ochr', 'rel_jew', 'rel_onchr', 'rel_unk',
                 'nat_pl', 'nat_rus', 'nat_de', 'nat_jew', 'nat_oth', 'nat_unk'],
        rel=range(5, 12), nat=range(12, 18), first_num=1, has_kind=False,
        template=[466, 135, 75, 119, 119, 118, 119, 109, 76, 75, 109, 68, 75, 120, 110, 75, 110, 67, 72]),
}
# t. I-III (Warsaw, Łódź, Kielce; former Congress Poland): no Orthodox column
# (under other Christian), nationalities Polish, German, Jewish, other, not stated
CENTRAL = ['bld', 'bld_oth', 'pop', 'm', 'k',
           'rel_rc', 'rel_ev', 'rel_ochr', 'rel_jew', 'rel_onchr', 'rel_unk',
           'nat_pl', 'nat_de', 'nat_jew', 'nat_oth', 'nat_unk']
for _k, _t in (('warszawa', [557, 160, 109, 85, 115, 115, 110, 110, 85, 83, 86, 85, 84, 112, 82, 85, 86, 80]),
               ('lodz', [417, 125, 109, 76, 117, 116, 118, 116, 110, 108, 108, 92, 76, 116, 109, 108, 92, 75]),
               ('kielce', [620, 150, 103, 79, 103, 104, 103, 103, 79, 80, 80, 78, 80, 104, 79, 79, 80, 80])):
    LAYOUTS[_k] = dict(numcols=CENTRAL, rel=range(5, 11), nat=range(11, 16), first_num=2, has_kind=True,
                       template=_t)
# t. X (Poznań): no kind column; nationalities Polish, German, other, not stated
LAYOUTS['poznan'] = dict(
    numcols=['bld', 'bld_oth', 'pop', 'm', 'k',
             'rel_rc', 'rel_ev', 'rel_ochr', 'rel_jew', 'rel_onchr', 'rel_unk',
             'nat_pl', 'nat_de', 'nat_oth', 'nat_unk'],
    rel=range(5, 11), nat=range(11, 15), first_num=1, has_kind=False,
    template=[450, 138, 74] + [114] * 13)
# t. XI (Pomorze): the Poznań columns, other widths
LAYOUTS['pomorze'] = dict(LAYOUTS['poznan'], template=[592, 134, 88, 126, 126, 127, 126, 127, 71, 71, 70, 73, 127, 88, 71, 67])
# t. V (Białystok): the Nowogródek columns, other widths (measured on p-050)
LAYOUTS['bialystok'] = dict(LAYOUTS['nowogrodek'], template=[456, 149, 102, 78, 103, 102, 102, 103, 78, 80, 78, 78, 79, 79, 102, 78, 79, 78, 79, 77])
# Cieszyn Silesia (end of t. XII, p-079-081): the central columns without a kind
# column; court districts, then towns / communes, with sub-rows for village parts
LAYOUTS['cieszyn'] = dict(numcols=CENTRAL, rel=range(5, 11), nat=range(11, 16), first_num=1, has_kind=False,
                          template=[467, 136, 75, 122, 116, 120, 118, 110, 110, 110, 110, 94, 118, 118, 110, 110, 87])
VOLUME_LAYOUT = {'poleskie': 'polesie', 'stanislawowskie': 'galicia', 'tarnopolskie': 'galicia',
                 'lwowskie': 'galicia', 'nowogrodzkie': 'nowogrodek', 'bialostockie': 'bialystok', 'wilenskie': 'nowogrodek', 'cieszynskie': 'cieszyn',
                 'wolynskie': 'wolyn', 'lubelskie': 'lublin',
                 'krakowskie': 'krakow', 'warszawskie': 'warszawa', 'lodzkie': 'lodz', 'kieleckie': 'kielce',
                 'poznanskie': 'poznan', 'pomorskie': 'pomorze'}

def set_layout(tag):
    """Select the column layout for a volume tag ('poleskie', 'tarnopolskie', ...)."""
    global NUMCOLS, REL, NAT, FIRST_NUM, HAS_KIND, TEMPLATE, NRULES, LAYOUT
    LAYOUT = VOLUME_LAYOUT.get(tag.split('_')[0], 'polesie')
    L = LAYOUTS[LAYOUT]
    NUMCOLS, REL, NAT = L['numcols'], list(L['rel']), list(L['nat'])
    FIRST_NUM, HAS_KIND = L['first_num'], L['has_kind']
    TEMPLATE = np.array(L['template'])
    NRULES = len(TEMPLATE) + 1
    return LAYOUT

I_POP, I_M, I_K = 2, 3, 4
set_layout('poleskie')
# first pass: whole-column reads instead of one tesseract call per cell (off)
RULE_CONTRAST = int(os.environ.get('SKOROWIDZ_RULE_CONTRAST', '10'))  # grey levels below the local paper
COLUMN_READS = os.environ.get('SKOROWIDZ_COLUMN_READS') == '1'   # tested: more digit errors, no faster
# RapidOCR detector input side for the first reading of a row (0: always the
# full 736); rows that do not verify are read again at 736.  Tested against
# 736 alone on 6 pages of 4 volumes (394 rows): 365 rows verified vs 362, 2.6x
# faster; 5 rows differ: 3 verified only here, 2 verified both ways with
# different values (checked on the scan: each way right once).
FAST_DET = int(os.environ.get('SKOROWIDZ_FAST_DET', '480'))
# a cell with printed digits whose reading is blank is unknown, not 0 (else
# the one computed cell of its identity silently absorbs its value)
INK_UNKNOWN = os.environ.get('SKOROWIDZ_INK_UNKNOWN', '0') == '1'   # off: tested, lets wrong rows through
# a value must have as many digits as the cell's ink shows (ink_digits)
DIGIT_CHECK = os.environ.get('SKOROWIDZ_DIGIT_CHECK', '0') == '1'
KINDS = {'wieś': 'wies', 'wies': 'wies', 'folw': 'folwark', 'kol': 'kolonja', 'osada': 'osada',
         'okol': 'okolica', 'przys': 'przysiolek', 'chut': 'chutor', 'zaśc': 'zascianek', 'zasc': 'zascianek',
         'leśn': 'lesniczowka', 'lesn': 'lesniczowka', 'gaj': 'gajowka', 'młyn': 'mlyn', 'mlyn': 'mlyn',
         'miasto': 'miasto', 'm.': 'miasto', 'mstko': 'miasteczko', 'miasteczko': 'miasteczko',
         'st. kol': 'stacja', 'stac': 'stacja', 'karcz': 'karczma', 'smolar': 'smolarnia', 'dw': 'dwor',
         'majątek': 'majatek', 'maj': 'majatek', 'kolonia': 'kolonja', 'urocz': 'uroczysko', 'ferma': 'ferma',
         'cegiel': 'cegielnia', 'tartak': 'tartak', 'koszary': 'koszary', 'posiadł': 'posiadlosc',
         # abbreviations from the volume's key ("Skróty określające charakter topograficzny")
         'm-to': 'miasto', 'm-ko': 'miasteczko', 'przedm': 'przedmiescie', 'f-lw': 'folwark',
         'os. leś': 'osada_lesna', 'os. ml': 'osada_mlynska', 'os. fab': 'osada_fabryczna',
         'os. woj': 'osada_wojskowa', 'letn': 'letnisko', 'tart': 'tartak', 'ceg': 'cegielnia',
         'przy. k': 'przystanek_kolejowy', 'smol': 'smolarnia'}

def parse(s):
    if s in ('-', '—'):
        return 0
    if s is None or s == '':
        return 0
    return int(s) if re.fullmatch(r'\d+', s) else None

def checks(v):
    """(men+women, religion, nationality) equations; None where unknown."""
    if any(x is None for x in v[2:]):
        return None
    return (v[I_POP] == v[I_M] + v[I_K], v[I_POP] == sum(v[i] for i in REL),
            v[I_POP] == sum(v[i] for i in NAT))

def trusted_cells(v):
    """Cells of a failing row that need no re-reading: the buildings (no
    identity checks them) and, when two identities hold with every one of
    their cells read, the cells of those identities (population included).
    Only the columns of the failing identity are then re-read."""
    groups = [[I_POP, I_M, I_K], [I_POP] + REL, [I_POP] + NAT]
    out = {0, 1} if v[0] is not None and v[1] is not None else set()
    held = [g for g in groups
            if all(v[i] is not None for i in g) and v[I_POP] > 0
            and v[I_POP] == sum(v[i] for i in g if i != I_POP)]
    # one identity can hold by coincidence (a leading 1 lost in two cells:
    # 18 = 10 + 8 read as 8 = 0 + 8); two pin the population down
    if len(held) >= 2:
        for g in held:
            out |= set(g)
    return out

def cell_variants(clean, gray, ya, yb, xa, xb):
    """Readings from several image variants and two engines.  Footnote letters
    (8d, 5b) are dropped: tesseract is run with letters allowed, then
    non-digits are stripped.  Returns (readings, inked): inked is False for
    a blank or dash cell."""
    outs = P.variants(clean, gray, ya, yb, xa, xb)
    inked = len(outs) > 1          # variants() returns [''] / ['-'] for blank / dash
    c = T.denoise(clean[max(0, ya - 4):yb + 4, xa:xb])
    if (c > 0).sum() >= 25:
        b = cv2.copyMakeBorder(255 - c, 12, 12, 12, 12, cv2.BORDER_CONSTANT, value=255)
        t = T.safe_ocr(b, config='--psm 7 -c tessedit_char_whitelist=0123456789abcdefgh').strip()
        outs.append(re.sub(r'[a-h]+$', '', t))
    if sum(1 for o in outs if o) * 2 < len(outs) and (c > 0).sum() >= 25:
        # mostly unread: small one- or two-digit numbers.  Tight crops around the
        # ink, upscaled, read as one word (grey) or one line (binary)
        ys, xs = np.where(c > 0)
        y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
        g = gray[max(0, ya - 4):yb + 4, xa:xb][y0:y1, x0:x1]
        tb = (255 - c)[y0:y1, x0:x1]
        for fx in (2.0, 3.0):
            gi = cv2.resize(cv2.copyMakeBorder(g, 10, 10, 10, 10, cv2.BORDER_CONSTANT, value=255), None,
                            fx=fx, fy=fx, interpolation=cv2.INTER_CUBIC)
            bi = cv2.resize(cv2.copyMakeBorder(tb, 10, 10, 10, 10, cv2.BORDER_CONSTANT, value=255), None,
                            fx=fx, fy=fx, interpolation=cv2.INTER_CUBIC)
            for im, psm in ((gi, 8), (bi, 7), (bi, 10)):
                outs.append(re.sub(r'\D', '', T.safe_ocr(im, config=f'--psm {psm} -c tessedit_char_whitelist=0123456789')))
    return outs, inked

def votes_of(readings):
    """{value: share of readings}; blank readings count as 0."""
    votes, n = {}, 0
    for r in readings:
        v = parse(r)
        if v is None:
            continue
        n += 1
        votes[v] = votes.get(v, 0) + 1
    return {k: c / n for k, c in sorted(votes.items(), key=lambda kv: -kv[1])} if n else {}

def near(a, b):
    """values one digit edit apart (substitution, insertion, deletion)."""
    sa, sb = str(a), str(b)
    if len(sa) == len(sb):
        return sum(x != y for x, y in zip(sa, sb)) <= 1
    if abs(len(sa) - len(sb)) == 1:
        s, l = (sa, sb) if len(sa) < len(sb) else (sb, sa)
        return any(l[:i] + l[i + 1:] == s for i in range(len(l)))
    return False

def support(vt, x):
    """How well the readings of a cell support value x: its vote share, or a
    small credit when x is one digit edit from a non-zero reading."""
    if x in vt:
        return vt[x]
    if any(near(x, c) for c in list(vt)[:3] if c):
        return 0.05
    return None

def ndig(x):
    return len(str(x)) if x else 0

def support_cell(V, unk, i, x, allowed=None):
    """support() for cell i; a cell in unk (ink but no digit read) may take
    any value, with a small credit, but only as the computed cell.  With
    allowed (cell -> digit counts its ink shows), x must have such a count."""
    if allowed and allowed.get(i) is not None and ndig(x) not in allowed[i]:
        return None
    if i in unk:
        return 0.02 if x > 0 else 0.01
    return support(V[i], x)

def ink_scale(clean, lines, rules):
    """Median height and width of digit glyphs in the numeric cells."""
    hs, ws = [], []
    for ya, yb in lines[::3]:
        for i in range(FIRST_NUM, len(rules) - 1):
            c = T.denoise(clean[max(0, ya - 4):yb + 4, rules[i] + 3:rules[i + 1] - 2])
            n, _, st, _ = cv2.connectedComponentsWithStats((c > 0).astype(np.uint8), 8)
            for x, y, w, h, a in st[1:]:
                if 14 <= h <= 45 and w >= 3:
                    hs.append(h); ws.append(w)
    H = float(np.median(hs)) if hs else 25.0
    w1 = [w for w, h in zip(ws, hs) if h >= 0.7 * H and 8 <= w <= 22]
    return H, (float(np.median(w1)) if w1 else 15.0)

def ink_digits(clean, ya, yb, xa, xb, H, w1):
    """Digit counts the cell's ink allows, or None if it shows no digit-high
    ink.  The figures are tabular (fixed advance), so the horizontal extent
    of the ink gives the count; four digits carry a thousands space."""
    c = T.denoise(clean[max(0, ya - 4):yb + 4, xa:xb])
    n, _, st, _ = cv2.connectedComponentsWithStats((c > 0).astype(np.uint8), 8)
    q = [s for s in st[1:] if s[3] >= 0.7 * H and s[2] >= 3]
    if not q:
        return None
    ext = max(s[0] + s[2] for s in q) - min(s[0] for s in q)
    for k, t in ((1, 1.6), (2, 2.73), (3, 3.87), (4, 5.5)):
        if ext < t * w1:
            return {k}
    return {4, 5, 6}

def top(vt, k=3):
    return list(vt)[:k]

def best_group(total, idx, V, unk=frozenset(), allowed=None):
    """Highest-support assignment of the cells idx summing to total; one cell
    may be computed (if its readings support the value at least weakly).  A
    cell in unk has no candidates, so it can only be the computed one."""
    best = (None, -1.0, None)
    live = [i for i in idx if i in unk or any(c != 0 for c in top(V[i]))]
    fixed0 = sum(V[i].get(0, 0.0) for i in idx if i not in live)
    if not live:
        return ({}, fixed0, 'empty') if total == 0 else best
    doms = [top(V[i]) for i in live]
    if np.prod([len(d) for d in doms]) <= 50000:
        for combo in itertools.product(*doms):
            if sum(combo) == total:
                sc = sum(V[i][x] for i, x in zip(live, combo))
                if sc > best[1]:
                    best = (dict(zip(live, combo)), sc, 'cands')
    for f in live:
        others = [i for i in live if i != f]
        doms = [top(V[i], 2) for i in others]
        if np.prod([len(d) for d in doms] or [1]) > 5000:
            continue
        for combo in itertools.product(*doms):
            x = total - sum(combo)
            sp = support_cell(V, unk, f, x, allowed) if x >= 0 else None
            if sp is None:
                continue
            sc = sp + sum(V[i][c] for i, c in zip(others, combo))
            if sc > best[1]:
                out = dict(zip(others, combo)); out[f] = x
                best = (out, sc, f'computed {NUMCOLS[f]}' + (' (unread)' if f in unk else ''))
    return best[0], best[1] + fixed0, best[2]

DASHES = ('-', '—', '–', '_', '--')

def zero_ok(cells):
    """A zero population is accepted only if it was printed: a dash read in
    the population cell (or the m and k cells), never from unread cells."""
    return cells[I_POP] in DASHES or (cells[I_M] in DASHES and cells[I_K] in DASHES)

def repair(V, unk=frozenset(), allowed=None):
    """Best-supported (pop, m, k, religion, nationality) satisfying
    pop = m + k = sum(religion) = sum(nationality)."""
    pops = {x: V[I_POP][x] for x in top(V[I_POP])}
    for a in top(V[I_M], 2):
        for b in top(V[I_K], 2):
            if allowed and allowed.get(I_POP) is not None and ndig(a + b) not in allowed[I_POP]:
                continue
            pops.setdefault(a + b, support(V[I_POP], a + b) or 0.0)
    best = (None, -1.0, None)
    for pop, sp in pops.items():
        mk, smk = None, -1.0
        for a in top(V[I_M]):
            for b in top(V[I_K]):
                if a + b == pop and V[I_M][a] + V[I_K][b] > smk:
                    mk, smk = (a, b, ''), V[I_M][a] + V[I_K][b]
        if mk is None:
            for a in top(V[I_M], 2):
                spb = support_cell(V, unk, I_K, pop - a, allowed) if pop - a >= 0 else None
                if spb is not None and V[I_M][a] + spb > smk:
                    mk, smk = (a, pop - a, 'computed k'), V[I_M][a] + spb
            for b in top(V[I_K], 2):
                spa = support_cell(V, unk, I_M, pop - b, allowed) if pop - b >= 0 else None
                if spa is not None and V[I_K][b] + spa > smk:
                    mk, smk = (pop - b, b, 'computed m'), V[I_K][b] + spa
        if mk is None:
            continue
        if sp == 0.0 and mk[2]:
            continue          # pop needs a reading of its own or m and k both read
        rel, s1, h1 = best_group(pop, REL, V, unk, allowed)
        nat, s2, h2 = best_group(pop, NAT, V, unk, allowed)
        if rel is None or nat is None:
            continue
        sc = sp + smk + s1 + s2
        if sc > best[1]:
            v = [top(V[i], 1)[0] if V[i] else 0 for i in range(len(NUMCOLS))]
            v[I_POP], v[I_M], v[I_K] = pop, mk[0], mk[1]
            for i in REL + NAT:
                v[i] = 0
            for d in (rel, nat):
                for i, x in d.items():
                    v[i] = x
            how = '; '.join(h for h in (mk[2], h1, h2) if h and h not in ('cands', 'empty')) or 'candidates'
            best = (v, sc, how)
    return best[0], best[2]

def ocr_text(gray, ya, yb, x0, x1, pad='white'):
    """Polish text from a grey crop, upscaled 2.2x and Otsu-binarised
    (clearly better than the rule-cleaned binary for the small name font).
    pad='paper': the margin added around the crop has the crop's paper
    colour, not white.  On dark scans (paper ~190 grey) a white margin draws
    Otsu's threshold between the paper and the margin, the paper turns black
    and the name reads 'KENNNNENNNNNNNNNEME' (Warsaw p-080: 2 of 30 names)."""
    crop = gray[max(0, ya - 6):yb + 6, x0:x1]
    if crop.size == 0:
        return ''
    up = cv2.resize(crop, None, fx=2.2, fy=2.2, interpolation=cv2.INTER_CUBIC)
    fill = int(np.percentile(up, 95)) if pad == 'paper' else 255
    up = cv2.copyMakeBorder(up, 20, 20, 20, 20, cv2.BORDER_CONSTANT, value=fill)
    _, bw = cv2.threshold(up, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    return T.safe_ocr(bw, lang='pol', config='--psm 7').strip(' |\n')

def kind_of(txt):
    from rapidfuzz import fuzz
    t = re.sub(r'[^a-ząćęłńóśźż. ]', '', txt.lower()).strip(' .,')
    if not t:
        return ''
    for k, v in KINDS.items():
        if t.startswith(k):
            return v
    sc, best = max((fuzz.ratio(t[:len(k) + 1], k), v) for k, v in KINDS.items())
    return best if sc >= 60 else '?' + t

CAP = 'A-ZĄĆĘŁŃÓŚŹŻ'

def good_label(t):
    """A label read cleanly: entry number, then a capitalised name (or a
    gmina / powiat heading)."""
    t = t.strip(' \'"„”|')
    return bool(re.match(rf'^\d{{1,3}}\s*[.,]\s*[{CAP}][\wąćęłńóśźż]{{2,}}', t) or
                re.search(r'\b(G[mn]|Pow)\s*[.,]', t))

def needs_relabel(lab):
    """Empty name, or the entry number read as a letter ('3. Bołdany' ->
    '-B.Boldany'); other imperfect reads are better left as they are (the
    fallbacks lose diacritics as often as they fix them)."""
    if good_label(lab):
        return False
    n = clean_name(lab)
    if len(re.sub(r'\W', '', n)) >= 4 and not re.search(r'[a-ząćęłńóśźż]', n):
        return True                     # no small letter: 'KENNNNENNNE', 'EEEE' (dark paper)
    return len(re.sub(r'\W', '', n)) < 3 or bool(re.match(rf'^[{CAP}]\s*[.,]\s*[{CAP}]', n))

def name_label(gray, ya, yb, x0, x1):
    """Label OCR with fallbacks: the default read misses some names (an
    empty result, or the entry number read as a letter: '3. B' -> '-B.B').
    Other scalings / page-segmentation modes are tried, keeping the first
    line that reads as 'N. Name'."""
    t = ocr_text(gray, ya, yb, x0, x1)
    if good_label(t):
        return t
    t2 = ocr_text(gray, ya, yb, x0, x1, pad='paper')
    if good_label(t2):
        return t2
    if not needs_relabel(t):
        return t
    if not needs_relabel(t2):
        return t2
    crop = gray[max(0, ya - 6):yb + 6, x0:x1]
    if crop.size == 0:
        return t
    for fx, binar, psm, fill in ((2.2, True, 6, 255), (3.0, True, 6, 255), (3.0, True, 7, 255), (3.0, False, 7, 255),
                                 (2.2, True, 6, None), (3.0, True, 7, None), (3.0, False, 7, None)):
        up = cv2.resize(crop, None, fx=fx, fy=fx, interpolation=cv2.INTER_CUBIC)
        fill = int(np.percentile(up, 95)) if fill is None else fill      # the paper's colour (dark scans)
        up = cv2.copyMakeBorder(up, 20, 20, 20, 20, cv2.BORDER_CONSTANT, value=fill)
        if binar:
            _, up = cv2.threshold(up, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        for line in T.safe_ocr(up, lang='pol', config=f'--psm {psm}').splitlines()[::-1]:
            line = line.strip(' \'"„”|')
            if good_label(line):
                return line
    return t

def clean_name(lab):
    n = re.sub(rf'^[^{CAP}]+', '', lab)                       # row number and OCR junk
    n = re.sub(r'(\s+[a-ząćęłńóśźż.,|]{1,2})+\s*$', '', n)    # stray marks after the name
    n = re.sub(r'(\s*\d+\)?[^\w*]*)+$', '', n)                   # footnote numbers ('1)')
    return re.sub(r'[^\wąćęłńóśźż.*]+$', '', n).strip()

# "Gm." as OCR gives it: Gm. Cm. Om. Gim. Grm. Głm. G m. GGm. rm. GQm. Qm. tm.
# (checked on every stored label: the widening from Gm/Cm/Om/rm only adds
# real gmina rows and gmina footnotes, which keep their footnote type)
GMINA = re.compile(r'(?:^|[\s\d.,\[\]|(\'"])(?:[GCOQ]{1,2}\s?[Qilłrj1|]?|[rłtT])\s?[mn]\s*[.,]\s*(.*[^\W\d_].*)$')

# a plain "Gm." (Gm. Gim. Głm. GGm.): a gmina row even when the empty type
# column was read as a settlement type ("miasto" on 11 of 13 such rows in
# Wilno, Lublin, Łódź, Nowogródek, Polesie and Wołyń: the gmina was then
# counted twice), unless its population is too small for a gmina
GM_PLAIN = re.compile(r'(?:^|[\s\d.,\[\]|(])G[Gilłr1]?m\s*[.,]\s*[^\W\d_]')

def classify_row(lab, kind, pop=None):
    m = GMINA.search(lab) or re.search(r'Gmina\s+(.+)$', lab)
    if m and (not kind or kind.startswith('?')
              or (GM_PLAIN.search(lab) and (not pop or pop >= 1000))):
        return 'gmina', clean_name(m.group(1))
    return 'locality', clean_name(lab)


def header_bottom(gray, horiz):
    """y of the rule under the column headings.  T.header_bottom thresholds
    grey < 200, so faint or broken rules on light scans can be missed (and a
    rule of the neighbouring page's strip taken instead); here also rules
    darker than the paper above and below them by 25 grey levels.  The lower
    of the two answers is the header bottom; on dark paper only the second."""
    hb = T.header_bottom(horiz, gray)
    h, w = gray.shape
    fallback = hb == int(h * 0.25)     # T found no rule: its guess must not win the max
    paper = cv2.dilate(gray, np.ones((31, 1), np.uint8))
    m = ((paper.astype(np.int16) - gray) > 25).astype(np.uint8) * 255
    m = cv2.dilate(m, np.ones((3, 1), np.uint8))
    hz = cv2.morphologyEx(m, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_RECT, (w // 6, 1)))
    frac = hz.sum(axis=1) / 255 / w
    ys = np.where(frac[:int(h * 0.45)] > 0.35)[0]
    ys = ys[ys > 20]
    if not len(ys):
        return hb
    if np.median(gray[int(h * 0.3):int(h * 0.8)]) < 215 or fallback:
        # dark paper: the grey threshold sees paper as ink.  No grey rule
        # (Lwów p-048: the guess h/4 = 837 beat the real rule at 492, losing
        # the page's first ten rows)
        return int(ys.max())
    return max(hb, int(ys.max()))

def rule_candidates(gray, y0, y1, thr=215, height=0.12, prom=0.08, win=12, base=30):
    """Every possible vertical rule in band y0..y1, faint ones included:
    peaks of the share of rows where a vertical stroke 50 px tall passes
    through each x.  Returns (x, strength 0..1) pairs.  Real rules score
    0.3-1; columns of right-aligned digits make broad humps around 0.1-0.2."""
    g = gray[y0:y1]
    # ink darker than the paper beside it (local contrast) finds rules on
    # grey or dark paper, where a fixed threshold takes the paper for ink;
    # on light paper the fixed threshold finds faint rules the contrast
    # misses, so there both masks are used
    paper = cv2.dilate(g, np.ones((1, 31), np.uint8))
    band = (paper.astype(np.int16) - g) > RULE_CONTRAST
    if np.median(g) >= 215:
        band |= g < thr
    band = band.astype(np.uint8) * 255
    band = cv2.dilate(band, np.ones((1, 2), np.uint8))
    op = cv2.morphologyEx(band, cv2.MORPH_OPEN,
                          cv2.getStructuringElement(cv2.MORPH_RECT, (1, 50)))
    p = np.convolve((op > 0).sum(axis=0) / band.shape[0], np.ones(3) / 3, mode='same')
    out = []
    for x in range(len(p)):
        v = p[x]
        if v < height or v < p[max(0, x - win):x + win + 1].max():
            continue
        if out and x - out[-1][0] <= win:           # plateau: keep its first x
            continue
        lo = min(p[max(0, x - base):x + 1].min(), p[x:x + base + 1].min())
        if v - lo >= prom:
            out.append((x, float(v)))
    # a dark band (scan edge, gutter shadow) gives a run of peaks win+1 apart:
    # drop runs of 3+; of two peaks closer than 25 px keep the stronger, or
    # their mean if both are strong (a double rule)
    runs, cur = [], []
    for c in out:
        if cur and c[0] - cur[-1][0] < 25:
            cur.append(c)
        else:
            if cur:
                runs.append(cur)
            cur = [c]
    if cur:
        runs.append(cur)
    keep = []
    for r in runs:
        if len(r) == 1 or (len(r) == 2 and min(v for _, v in r) < 0.5):
            keep.append(max(r, key=lambda c: c[1]))
        elif len(r) == 2:
            keep.append((int(np.mean([x for x, _ in r])), max(v for _, v in r)))
    return keep

def align_template(cands, width, strong=0.25):
    """Assign rule candidates to the layout's column boundaries.

    Column widths change from page to page (the printer sized columns to
    their numbers: the same column can be 0.65 or 1.2 times its template
    width), so a fixed template does not fit.  A dynamic programme picks,
    for each of a grid of overall scales, the ordered subset of candidates
    that best matches the template boundaries: each matched rule scores
    1 + its strength; each span between matched rules costs 2.5 x |log| of
    its width ratio to the template (refused outside 0.55-1.5 for one
    column, 0.65-1.35 for a span of several);
    a boundary with no rule costs 0.5, a strong rule left between matched
    ones costs 0.5.  Unmatched boundaries are then snapped to a weak
    candidate near their interpolated position, or interpolated.  A last
    column cut off by the page edge ends at the edge.
    Returns (rules, number of boundaries matched to a strong rule)."""
    Tm = np.concatenate([[0], np.cumsum(TEMPLATE)]).astype(float)
    n = len(Tm)
    S_ = [(x, s) for x, s in cands if s >= strong]
    if len(S_) < 4:
        return None, 0
    R = np.array([x for x, _ in S_], float)
    St = np.array([s for _, s in S_])
    m = len(R)
    best = None
    for sc in np.arange(0.85, 1.101, 0.025):
        score = np.full((n, m), -np.inf)
        prev = {}
        for i in range(n):
            for j in range(m):
                # start: boundaries before i missing; the table must fit on the page
                if R[j] - sc * Tm[i] < -0.3 * sc * TEMPLATE[0]:
                    continue
                sb, pb = 1 + St[j] - 0.5 * i, None
                for i2 in range(max(0, i - 5), i):
                    for j2 in range(max(0, j - 6), j):
                        if score[i2, j2] == -np.inf:
                            continue
                        r = (R[j] - R[j2]) / (sc * (Tm[i] - Tm[i2]))
                        if not ((0.55 <= r <= 1.5) if i - i2 == 1 else (0.65 <= r <= 1.35)):
                            continue
                        skipped = St[j2 + 1:j]
                        v = (score[i2, j2] + 1 + St[j] - 2.5 * abs(np.log(r))
                             - 0.5 * (i - i2 - 1) - 0.5 * (skipped >= 0.4).sum())
                        if v > sb:
                            sb, pb = v, (i2, j2)
                score[i, j] = sb
                prev[(i, j)] = pb
        for i in range(n):
            for j in range(m):
                if score[i, j] == -np.inf:
                    continue
                v = score[i, j] - 0.5 * (n - 1 - i)
                # the end: the table must not run far off the page
                if R[j] + sc * (Tm[-1] - Tm[i]) > width + 0.6 * sc * TEMPLATE[-1]:
                    continue
                if best is None or v > best[0]:
                    best = (v, sc, (i, j), prev)
    if best is None:
        return None, 0
    _, sc, node, prev = best
    X = np.full(n, np.nan)
    while node is not None:
        X[node[0]] = R[node[1]]
        node = prev[node]
    hits = int(np.isfinite(X).sum())
    weak = [x for x, s in cands]
    for i in range(n):
        if np.isfinite(X[i]):
            continue
        an = np.where(np.isfinite(X))[0]
        left, right = an[an < i], an[an > i]
        if len(left) and len(right):
            l, r = left[-1], right[0]
            e = X[l] + (Tm[i] - Tm[l]) / (Tm[r] - Tm[l]) * (X[r] - X[l])
            lo, hi = X[l] + 25, X[r] - 25
        elif len(left):
            e = X[left[-1]] + sc * (Tm[i] - Tm[left[-1]])
            lo, hi = X[left[-1]] + 25, width
        else:
            e = X[right[0]] - sc * (Tm[right[0]] - Tm[i])
            lo, hi = 0, X[right[0]] - 25
        tol = 0.25 * sc * min(TEMPLATE[max(i - 1, 0)], TEMPLATE[min(i, n - 2)])
        near_ = [x for x in weak if lo <= x <= hi and abs(x - e) <= tol]
        X[i] = min(near_, key=lambda x: abs(x - e)) if near_ else e
    X[-1] = min(X[-1], width - 1)
    X[0] = max(X[0], 0)
    return [int(round(x)) for x in X], hits

def fit_template(rules, tol=10, slack=40):
    """Place the layout's column-width template on the detected rules.

    1. A global fit: scale and offset from the pair of detected rules that
       makes most template rules agree (within tol px).
    2. Column widths vary somewhat between pages (the forme was reset), so
       each template rule is then aligned by dynamic programming to a
       detected rule within `slack` px of its global position, keeping the
       order and every span between matched rules within 0.8-1.25 of the
       template's.
    3. Unmatched rules are interpolated between their matched neighbours in
       proportion to the template widths.
    Returns (rules, number of template rules matched to a detected rule)."""
    P = np.concatenate([[0], np.cumsum(TEMPLATE)]).astype(float)
    R = np.array(sorted(rules), float)
    best = None
    for i in range(len(R)):
        for j in range(i + 1, len(R)):
            for a in range(len(P)):
                for b in range(a + 1, len(P)):
                    sc = (R[j] - R[i]) / (P[b] - P[a])
                    if not 0.85 < sc < 1.15:
                        continue
                    Q = R[i] - sc * P[a] + sc * P
                    d = np.abs(R[:, None] - Q[None, :]).min(axis=0)
                    ok = d <= tol
                    key = (int(ok.sum()), -float(d[ok].sum()))
                    if best is None or key > best[0]:
                        best = (key, Q, sc)
    if best is None:
        return list(rules), 0
    _, Q, sc = best
    n = len(P)
    pairs = [(i, j) for i in range(n) for j in range(len(R)) if abs(R[j] - Q[i]) <= slack]
    score = {}
    for (i, j) in pairs:
        base = 1 - abs(R[j] - Q[i]) / (4 * slack)
        sb, prev = base, None
        for (i2, j2), (s2, _) in score.items():
            if i2 < i and j2 < j and 0.8 <= (R[j] - R[j2]) / ((P[i] - P[i2]) * sc) <= 1.25 \
                    and s2 + base > sb:
                sb, prev = s2 + base, (i2, j2)
        score[(i, j)] = (sb, prev)
    X = np.full(n, np.nan)
    if score:
        node = max(score, key=lambda k: score[k][0])
        while node is not None:
            X[node[0]] = R[node[1]]
            node = score[node][1]
    hits = int(np.isfinite(X).sum())
    anchors = np.where(np.isfinite(X))[0]
    if len(anchors) == 0:
        return [int(round(q)) for q in Q], 0
    for i in range(n):
        if np.isfinite(X[i]):
            continue
        left, right = anchors[anchors < i], anchors[anchors > i]
        if len(left) and len(right):
            l, r = left[-1], right[0]
            X[i] = X[l] + (P[i] - P[l]) / (P[r] - P[l]) * (X[r] - X[l])
        elif len(left):
            X[i] = X[left[-1]] + sc * (P[i] - P[left[-1]])
        else:
            X[i] = X[right[0]] - sc * (P[right[0]] - P[i])
    return [int(round(x)) for x in X], hits

def fit_rules(rules):
    """Repair a rule list with one extra or one missing rule by matching the
    column widths to TEMPLATE (scaled): drop the rule, or insert the one, that
    fits best.  23 rules are returned unchanged."""
    r = list(rules)
    if len(r) not in (NRULES - 1, NRULES + 1):
        return r
    def cost(c):
        w = np.diff(c)
        if len(w) != len(TEMPLATE):
            return np.inf
        sc = w[1:].sum() / TEMPLATE[1:].sum()
        return np.abs(np.log(np.maximum(w, 1) / (TEMPLATE * sc))).sum()
    if len(r) == 24:
        opts = [r[:i] + r[i + 1:] for i in range(len(r))]
    else:
        opts = []
        for i in range(len(r) - 1):
            for j in range(len(TEMPLATE)):      # split gap i as column j of the template
                if j + 1 < len(TEMPLATE):
                    f = TEMPLATE[j] / (TEMPLATE[j] + TEMPLATE[j + 1])
                    opts.append(r[:i + 1] + [int(r[i] + f * (r[i + 1] - r[i]))] + r[i + 1:])
        opts.append(r + [r[-1] + int(TEMPLATE[-1] * (r[-1] - r[1]) / TEMPLATE[1:-1].sum())])
    best = min(opts, key=cost)
    w = np.diff(best)
    sc = w[1:].sum() / TEMPLATE[1:].sum()
    if abs(np.log(w[-1] / (TEMPLATE[-1] * sc))) > 0.25:   # last rule off: extrapolate it
        best[-1] = best[-2] + int(TEMPLATE[-1] * sc)
    return best

def column_reads(clean, lines, rules, first_num, pad=4):
    """Read each numeric column of the page with one tesseract call (psm 6
    over the whole column strip) and assign the words to text lines by their
    vertical centre: {(column, line index): digits}.  About 20 calls a page
    instead of one per cell; cells it misses are read singly."""
    import pytesseract
    out = {}
    if not lines:
        return out
    y0 = max(0, lines[0][0] - pad)
    y1 = lines[-1][1] + pad
    mids = np.array([(a + b) / 2 for a, b in lines])
    B = 20
    for i in range(first_num, len(rules) - 1):
        xa, xb = rules[i] + 3, rules[i + 1] - 2
        if xb - xa < 8:
            continue
        crop = T.denoise(clean[y0:y1, xa:xb])
        img = cv2.copyMakeBorder(255 - crop, B, B, B, B, cv2.BORDER_CONSTANT, value=255)
        try:
            d = pytesseract.image_to_data(img, config='--psm 6 -c tessedit_char_whitelist=0123456789',
                                          output_type=pytesseract.Output.DICT)
        except Exception:
            continue
        words = {}
        for t, top, hh, left in zip(d['text'], d['top'], d['height'], d['left']):
            t = re.sub(r'\D', '', str(t))
            if not t:
                continue
            cy = top + hh / 2 - B + y0
            k = int(np.argmin(np.abs(mids - cy)))
            a, b = lines[k]
            if not a - 6 <= cy <= b + 6:
                continue
            words.setdefault(k, []).append((left, t))
        for k, ws in words.items():
            out[(i - first_num, k)] = ''.join(t for _, t in sorted(ws))
    return out

def read_cells(clean, ya, yb, rules, first_num, colr=None, k=None):
    """The cells of one row: '' (no ink), '-' (a dash), or digits, taken from
    the column reads where available, else from a single-cell read."""
    cells = []
    for i in range(first_num, len(rules) - 1):
        xa, xb = rules[i] + 3, rules[i + 1] - 2
        crop = T.denoise(clean[max(0, ya - 4):yb + 4, xa:xb])
        if (crop > 0).sum() < 25:
            cells.append(''); continue
        ys, xs_ = np.where(crop > 0)
        if ys.max() - ys.min() < 7 and xs_.max() - xs_.min() > 12:
            cells.append('-'); continue
        v = colr.get((i - first_num, k)) if colr is not None else None
        if v is None:
            img = cv2.copyMakeBorder(255 - crop, 12, 12, 12, 12, cv2.BORDER_CONSTANT, value=255)
            v = re.sub(r'\D', '', T.safe_ocr(img, config=T.NUM_CFG).strip())
        cells.append(v)
    return cells

def table_end(gray, y0, frac=0.4, gap=150):
    """Bottom of the ruled table: the page bottom - 200, or, on a short page
    whose table stops early, where rows crossed by at least frac x NRULES
    vertical strokes end (followed by gap rows without them)."""
    h = gray.shape[0]
    band = (gray[y0:h - 200] < 215).astype(np.uint8) * 255
    band = cv2.dilate(band, np.ones((1, 2), np.uint8))
    op = cv2.morphologyEx(band, cv2.MORPH_OPEN,
                          cv2.getStructuringElement(cv2.MORPH_RECT, (1, 50)))
    on = (op > 0).astype(np.int8)
    strokes = (np.diff(on, axis=1, prepend=0) == 1).sum(axis=1)
    ruled = np.where(strokes >= frac * NRULES)[0]
    if len(ruled) == 0:
        return h - 200
    end = int(ruled.max())
    if end + gap < len(strokes) and end > 300:
        return y0 + end
    return h - 200

ENTRY = re.compile(r'^\W{0,2}\d{1,3}\s*[.,]\s*\S')

def rows_below_bottom(rows, bottom, misses=1):
    """y of the rows under the table bottom that are still table rows.  The
    bottom is where most column rules end, often above the last row or rows
    (190 numbered entries in 9 volumes had been dropped as footnotes, e.g.
    Busk, 6,148 people).  Going down from the bottom, a row is kept while it
    looks like an entry: a numbered label ('2. Busk'), or population = men +
    women with population >= 20 (an entry whose number OCR lost).  The first
    `misses` + 1 rows that fail both end the table: footnotes ('1) W tem 7
    budynków', 'Gm. Bargłów: a - ...') fail both."""
    kept, miss = set(), 0
    for r in sorted((r for r in rows if r['y'] > bottom), key=lambda r: r['y']):
        v = [parse(c) for c in r['cells']]
        ident = (len(v) > 4 and bool(v[2]) and v[3] is not None and v[4] is not None
                 and v[2] == v[3] + v[4] and v[2] >= 20)
        if ENTRY.match(r['label'] or '') or ident:
            kept.add(r['y'])
        else:
            miss += 1
            if miss > misses:
                break
    return kept

def geometry(gray0, skew=None):
    """Deskew (or rotate by skew), deshear, find the header and the column
    rules.  Raises ValueError when the rules cannot be placed."""
    if skew is None:
        gray, ang = T.deskew(gray0)
    else:                                   # --skew-retry: a given angle
        gray, ang = T.rotate(gray0, skew), skew
    gray, shear = T.deshear(gray)
    b = T.binarize(gray)
    vert, horiz = T.find_lines(b)
    hb = header_bottom(gray, horiz)
    y1 = table_end(gray, hb + 20)          # short final tables (Lwów p-066)
    found = T.column_rules(gray, hb + 20, y1)
    # Polesie scans: rules are crisp, repair one extra / missing rule.  Other
    # volumes: always place the width template (a page edge or a stain can
    # pass for a rule while a real one is missing, keeping the count right)
    rules = fit_rules(found) if LAYOUT == 'polesie' else []
    if len(rules) != NRULES:
        cands = rule_candidates(gray, hb + 20, y1)
        rules, hits = align_template(cands, gray.shape[1])
        if rules is None or hits < 0.6 * NRULES:
            rules, hits = fit_template(found)
            if hits < 6 or rules[0] < 0 or rules[-1] > gray.shape[1]:
                raise ValueError(f'{len(found)} column rules (expected {NRULES}); template fit {hits} hits')
    return gray, ang, shear, b, vert, horiz, hb, found, rules

def process(path, skew=None):
    gray0 = T.load_gray(path)
    try:
        gray, ang, shear, b, vert, horiz, hb, found, rules = geometry(gray0, skew)
    except ValueError:
        if skew is not None:
            raise
        # a pale page (Lwów p-038): the template fits at another skew estimate
        for a in T.skew_candidates(gray0):
            try:
                gray, ang, shear, b, vert, horiz, hb, found, rules = geometry(gray0, a)
                break
            except ValueError:
                continue
        else:
            raise
    clean, lines = T.text_lines(b, vert, horiz, hb + 8, rules, line_h=(15, 50, 31))
    # table bottom: lowest long horizontal rule, else where the column rules end
    h, w = gray.shape
    long_rows = np.where(horiz.sum(axis=1) / 255 > 0.5 * w)[0]
    long_rows = long_rows[long_rows > h * 0.5]
    ends = []
    for x in rules[1:-1]:
        vr = np.where((vert[:, max(0, x - 4):x + 5] > 0).any(axis=1))[0]
        if len(vr):
            ends.append(vr.max())
    vrows = np.array([int(np.percentile(ends, 75))]) if ends else np.array([], int)
    bottom = int(vrows.max()) if len(vrows) else (int(long_rows.max()) if len(long_rows) else h)
    from concurrent.futures import ThreadPoolExecutor
    colr = column_reads(clean, lines, rules, FIRST_NUM) if COLUMN_READS else None
    scale = ink_scale(clean, lines, rules) if DIGIT_CHECK else None
    def first_pass(item):
        k, (ya, yb) = item
        cells = read_cells(clean, ya, yb, rules, FIRST_NUM, colr, k)
        lab = name_label(gray, ya, yb, rules[0] + 4, rules[1] - 4)
        kind = ocr_text(gray, ya, yb, rules[1] + 4, rules[2] - 4) if HAS_KIND else ''
        return {'y': ya, 'yb': yb, 'label': lab, 'kind_ocr': kind, 'cells': cells}
    with ThreadPoolExecutor(max_workers=4) as ex:
        rows = list(ex.map(first_pass, enumerate(lines)))
    below_kept = rows_below_bottom(rows, bottom)
    def second_pass(r):
        cells = r['cells']
        empty = [c == '' or c in ('-', '—') for c in cells]
        v = [parse(c) for c in cells]
        ch = checks(v)
        r['kind'] = kind_of(r['kind_ocr'])
        r['type'], r['name'] = classify_row(r['label'], r['kind'], v[2] if len(v) > 2 else None)
        if r['y'] > bottom and r['y'] not in below_kept:
            r['type'] = 'footnote'
            r['values'], r['verified'], r['method'] = [None] * len(NUMCOLS), False, 'below_table'
            return r
        if all(c == '' for c in cells):
            r['values'], r['verified'], r['method'] = [None] * len(NUMCOLS), False, 'no_numbers'
            return r
        if ch is not None and all(ch):
            r['values'], r['verified'], r['method'] = v, True, 'direct'
            return r
        trusted = trusted_cells(v)
        def attempt(det_side):
            P.RAPID_MODE.det_side = det_side
            V, unk, allowed = [], set(), {}
            for i in range(len(NUMCOLS)):
                if i in trusted:
                    V.append({v[i]: 1.0}); continue
                xa, xb = rules[i + FIRST_NUM] + 3, rules[i + FIRST_NUM + 1] - 2
                rd, inked = cell_variants(clean, gray, r['y'], r['yb'], xa, xb)
                rd = rd + [cells[i]]
                if DIGIT_CHECK:
                    al = ink_digits(clean, r['y'], r['yb'], xa, xb, *scale)
                    if al is None and not inked:
                        al = {0}                       # blank or dash: the value is 0
                    allowed[i] = al
                    vt = votes_of([x for x in rd if x != '' or not inked])
                    if al is not None:
                        vt = {x: sh for x, sh in vt.items() if ndig(x) in al}
                    if not vt and al is not None and 0 not in al:
                        unk.add(i)                     # digits printed, none read: computed only
                    V.append(vt if (vt or i in unk) else {0: 1.0})
                elif inked and INK_UNKNOWN:
                    # digits printed but a reading found none: no vote for 0
                    vt = votes_of([x for x in rd if x != ''])
                    if not vt:
                        unk.add(i)
                    V.append(vt)
                else:
                    V.append(votes_of(rd) or {0: 1.0})
            fixed, how = repair(V, unk, allowed if DIGIT_CHECK else None)
            if fixed is not None and fixed[I_POP] == 0 and not zero_ok(cells):
                fixed, how = None, 'zero_pop_unread'   # all-zero 'solution' of unread cells
            return V, fixed, how
        # fast detector first; rows it cannot verify are read again with the full one
        V, fixed, how = attempt(FAST_DET or 736)
        if fixed is None and FAST_DET and FAST_DET != 736:
            V, fixed, how = attempt(736)
        cands = [top(vt) for vt in V]
        if fixed is not None:
            r['values'], r['verified'], r['method'] = fixed, True, how
        else:
            r['values'], r['verified'], r['method'] = v, False, how or 'unverified'
            r['cands'] = [c[:3] for c in cands]
        return r
    with ThreadPoolExecutor(max_workers=4) as ex:
        rows = list(ex.map(second_pass, rows))
    return {'rules': rules, 'header_bottom': hb, 'table_bottom': bottom, 'below_kept': len(below_kept), 'skew': ang, 'shear': shear,
            'layout': LAYOUT, 'columns': NUMCOLS, 'rules_found': len(found), 'rows': rows}

def relabel(path):
    """Re-read the labels of an existing page result with name_label (for
    pages processed before it existed); numbers are left as they are."""
    d = json.load(open(path))
    if 'rows' not in d:
        return 0
    gray = None
    r0, r1 = d['rules'][0], d['rules'][1]
    n = 0
    for r in d['rows']:
        if r['type'] == 'footnote' or not needs_relabel(r['label']):
            continue
        if gray is None:                # the page as process() saw it (stored skew: --skew-retry)
            gray = T.load_gray(os.path.join(ROOT, d['source_file']))
            gray = T.rotate(gray, d['skew']) if d.get('skew') is not None else T.deskew(gray)[0]
            gray, _ = T.deshear(gray)
        lab = name_label(gray, r['y'], r['yb'], r0 + 4, r1 - 4)
        if lab != r['label']:
            r['label_first'], r['label'] = r['label'], lab
            r['type'], r['name'] = classify_row(lab, r['kind'], (r.get('values') or [None] * 3)[2])
            n += 1
    for r in d['rows']:                 # classifier changes reach every row
        if r['type'] in ('locality', 'gmina'):
            r['type'], r['name'] = classify_row(r['label'], r['kind'], (r.get('values') or [None] * 3)[2])
    json.dump(d, open(path, 'w'), ensure_ascii=False)
    return n

def label_geometry(od):
    """Volume medians of the name column's width (rules[1] - rules[0]) and of
    the type column's (rules[2] - rules[1]), over pages that found their rules."""
    w, t = [], []
    for f in sorted(os.listdir(od)):
        try:
            r = json.load(open(os.path.join(od, f))).get('rules') or []
        except (ValueError, OSError):
            continue
        if len(r) >= 3:
            w.append(r[1] - r[0]); t.append(r[2] - r[1])
    return (float(np.median(w)), float(np.median(t))) if w else (None, None)

def fix_left(path, W, T2, dry=False):
    """A false left border of the name column: a vertical run of letter strokes
    (names in W- or Z- down the page) taken for the rule, which cuts off the
    entry numbers and the first letter ('51. Wielgie' -> 'Fielgie'; Warsaw,
    27 pages).  The type column's rules are found reliably, so a name column
    narrower than 0.92 of the volume median is re-anchored there: rules[1]
    stays (or, if the type column's width is also off by 15 %, is put back at
    rules[2] - its median width) and rules[0] = rules[1] - the median name
    width.  Every label of the page is then read again (numbers are kept); the
    rules as first found are kept in 'rules_ocr'."""
    from concurrent.futures import ThreadPoolExecutor
    d = json.load(open(path))
    r = d.get('rules') or []
    if 'rows' not in d or len(r) < 3 or 'rules_ocr' in d:
        return None
    r0, r1, r2 = r[:3]
    n1 = r1 if abs((r2 - r1) - T2) <= 0.15 * T2 else int(round(r2 - T2))
    if r1 - r0 >= 0.92 * W and n1 == r1:
        return None
    n0 = max(0, int(round(n1 - W)))
    if r0 - n0 < 20 and n1 == r1:      # at the scan's edge already (Wołyń p-025)
        return None
    if dry:
        return (r0, r1, r2), (n0, n1)
    gray = T.load_gray(os.path.join(ROOT, d['source_file']))
    gray = T.rotate(gray, d['skew']) if d.get('skew') is not None else T.deskew(gray)[0]
    gray, _ = T.deshear(gray)
    d['rules_ocr'] = list(r)
    d['rules'] = [n0, n1] + list(r[2:])
    def read(row):
        if row['type'] == 'footnote':
            return row
        lab = name_label(gray, row['y'], row['yb'], n0 + 4, n1 - 4)
        if lab != row['label']:
            row.setdefault('label_first', row['label'])
            row['label'] = lab
        row['type'], row['name'] = classify_row(row['label'], row['kind'], (row.get('values') or [None] * 3)[2])
        return row
    with ThreadPoolExecutor(max_workers=4) as ex:
        d['rows'] = list(ex.map(read, d['rows']))
    json.dump(d, open(path, 'w'), ensure_ascii=False)
    return (r0, r1, r2), (n0, n1)

def stale(out):
    """--redo-before=<ISO time>: a result written before that time is redone
    (pages processed by older code), later ones are kept, so a run can be
    restarted and resumes where it stopped."""
    from datetime import datetime, timezone
    a = next((x.split('=', 1)[1] for x in sys.argv if x.startswith('--redo-before=')), None)
    if not a:
        return False
    t = datetime.fromisoformat(a)
    t = t if t.tzinfo else t.replace(tzinfo=timezone.utc)
    return os.path.getmtime(out) < t.timestamp()

def failed(out):
    """A page whose stored result is an error is tried again (the code may
    have been improved since)."""
    try:
        return 'error' in json.load(open(out))
    except (ValueError, OSError):
        return True

def data_rows(res):
    return [r for r in res.get('rows', []) if r['type'] in ('locality', 'gmina') and r['method'] != 'no_numbers']

def span(rows):
    return rows[-1]['yb'] - rows[0]['y'] if rows else 0

def numbered(rows):
    return sum(bool(re.match(r'^\W*\d{1,3}\s*[.,]', r.get('label') or '')) for r in rows)

def skew_retry(f, out, tag, stem, below=0.8):
    """Re-read a stored page that verified under `below` of its rows at the
    other skew estimates (T.skew_candidates); keep the reading with the most
    verified rows, provided it covers at least 97 % of the table height and
    keeps 90 % of the numbered rows (Lublin p-021: +0.25° verified 53 of 59
    rows but lost entries 3-12 at the top).  Bound or warped pages fool the
    first estimate."""
    try:
        old = json.load(open(out))
    except (ValueError, OSError):
        return
    rows = data_rows(old)
    nv0 = sum(r['verified'] for r in rows)
    if 'error' in old or len(rows) < 10 or nv0 >= below * len(rows) or 'skew_tried' in old:
        return
    best, nvb, tried = old, nv0, [old.get('skew')]
    for a in T.skew_candidates(T.load_gray(f)):
        if any(x is not None and abs(a - x) < 0.1 for x in tried):
            continue
        tried.append(a)
        t = time.time()
        try:
            res = process(f, skew=a)
        except Exception as e:
            print(f'{tag} {stem}: skew {a}: ERROR {e!r}', flush=True); continue
        nv = sum(r['verified'] for r in data_rows(res))
        dr = data_rows(res)
        print(f'{tag} {stem}: skew {a}: {nv}/{len(dr)} verified (was {nv0}/{len(rows)} at {old.get("skew")}); '
              f'height {span(dr)}/{span(rows)}, numbered {numbered(dr)}/{numbered(rows)}; {time.time() - t:.0f}s', flush=True)
        # more verified rows, but not by losing rows: a wrong angle can drop the
        # top of the table (header found too low), and a bad one splits rows
        # into unnumbered fragments, so compare the height covered and the
        # rows carrying an entry number, not the row count
        # (entry numbers in labels misread differently at each angle: 90 %)
        if nv > nvb and span(data_rows(res)) >= 0.97 * span(rows) and numbered(data_rows(res)) >= 0.9 * numbered(rows):
            res['source_file'] = old.get('source_file')
            best, nvb = res, nv
    best['skew_tried'] = tried
    json.dump(best, open(out, 'w'), ensure_ascii=False)

def below_retry(f, out, tag, stem):
    """Re-read, at its stored skew, a page OCR'd before rows_below_bottom and
    the header fix existed (no 'below_kept' key) whose stored rows show
    entries dropped under the table bottom, or whose header bottom is the
    fallback guess h/4 (its first rows lost).  The new reading replaces the
    old one."""
    try:
        old = json.load(open(out))
    except (ValueError, OSError):
        return
    if 'error' in old or 'below_kept' in old:
        return
    below = [r for r in old.get('rows', []) if r.get('method') == 'below_table']
    guess = old.get('header_bottom') == int(T.load_gray(f).shape[0] * 0.25)
    if not (guess or rows_below_bottom(below, old['table_bottom'])):
        return
    t = time.time()
    try:
        res = process(f, skew=old.get('skew'))
    except Exception as e:
        print(f'{tag} {stem}: below-retry ERROR {e!r}', flush=True); return
    for k in ('source_file', 'skew_tried'):
        if k in old:
            res[k] = old[k]
    a, b = data_rows(old), data_rows(res)
    print(f'{tag} {stem}: rows {len(a)} -> {len(b)}, verified {sum(r["verified"] for r in a)} -> '
          f'{sum(r["verified"] for r in b)} ({res["below_kept"]} under the old bottom); {time.time() - t:.0f}s', flush=True)
    json.dump(res, open(out, 'w'), ensure_ascii=False)

def main():
    tag = sys.argv[1]
    set_layout(tag)
    if '--fix-left' in sys.argv:
        od = os.path.join(ROOT, 'data', 'interim', 'skorowidz1921', tag)
        W, T2 = label_geometry(od)
        dry = '--dry' in sys.argv
        print(tag, f'median name column {W:.0f} px, type column {T2:.0f} px', flush=True)
        for f in sorted(os.listdir(od)):
            if f.endswith('.json'):
                res = fix_left(os.path.join(od, f), W, T2, dry)
                if res:
                    print(tag, f, 'name column', res[0][:2], '->', res[1], '(dry run)' if dry else 're-read', flush=True)
        sys.exit(0)
    if '--relabel' in sys.argv:
        od = os.path.join(ROOT, 'data', 'interim', 'skorowidz1921', tag)
        for f in sorted(os.listdir(od)):
            if f.endswith('.json'):
                print(tag, f, 'labels changed:', relabel(os.path.join(od, f)), flush=True)
        return
    files = [a for a in sys.argv[2:] if not a.startswith('--')]
    od = os.path.join(ROOT, 'data', 'interim', 'skorowidz1921', tag)
    os.makedirs(od, exist_ok=True)
    for f in files:
        stem = os.path.splitext(os.path.basename(f))[0]
        out = os.path.join(od, stem + '.json')
        if '--skew-retry' in sys.argv:
            skew_retry(f, out, tag, stem)
            continue
        if '--below-retry' in sys.argv:
            below_retry(f, out, tag, stem)
            continue
        if os.path.exists(out) and '--redo' not in sys.argv and not stale(out) and not failed(out):
            continue
        t = time.time()
        try:
            res = process(f)
            res['source_file'] = os.path.relpath(f, ROOT)
            data = [r for r in res['rows'] if r['type'] in ('locality', 'gmina') and r['method'] != 'no_numbers']
            nv = sum(r['verified'] for r in data)
            print(f'{tag} {stem}: {nv}/{len(data)} rows verified, {time.time() - t:.0f}s', flush=True)
        except Exception as e:
            res = {'error': repr(e), 'source_file': os.path.relpath(f, ROOT)}
            print(f'{tag} {stem}: ERROR {e!r}', flush=True)
        json.dump(res, open(out, 'w'), ensure_ascii=False)

if __name__ == '__main__':
    main()
