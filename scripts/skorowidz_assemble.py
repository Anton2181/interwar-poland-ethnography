"""Assemble the OCR'd 1921 gazetteer pages into a locality table and check it.

Each page's running head names the powiat ("1. Powiat Brześć n/B") and the
gminas on the page.  In the table, a gmina row ("16. Gm. Turna") gives the
gmina totals and is followed by its localities; the towns of a powiat come
first.  The check: the localities under a gmina row must sum to it, column
by column (a strong test of both the OCR and the row assignment).

Usage: python skorowidz_assemble.py <volume_tag>
Output: data/processed/skorowidz1921/<tag>_localities.csv and
        <tag>_gminas.csv (gmina totals as printed, sum of localities, check).
"""
import glob, json, os, re, sys, unicodedata
import cv2, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(__file__))
import table_ocr as T
import skorowidz_ocr as S
from skorowidz_ocr import ocr_text, clean_name, zero_ok
NUMCOLS = S.NUMCOLS            # re-bound to the volume's layout in main()

# Section headings.  Polesie: "I. Miasta" / "II. Gminy" without numbers (skipped).
# Galicia: "I. Miasta:", "II. Gminy:", "III. Obszary dworskie:" with the
# section totals of the powiat; a Galician gmina is a single village, so the
# sections are the groups checked against their printed totals.
# OCR mangles the numeral ("Ii Gminy:", "NI. Obszary", "jj Miasta:", ". Miasta:"); the
# plural word decides ("Stare Miasto" is a town).  Missing a Galician heading
# counted the section total as a town: Stanisławów summed to 1.70 million
# (Przemyśl: "I. Miasla", 49,823 people counted twice; Kraków volume:
# "IL. Gminv:", "l Il. Gminy:", "HI  Giminw>", 127,000 in three powiats).
SECTION = re.compile(r'^[\W\d_]*(?:[A-Za-złŁ|!\[\]]{0,4}[\s.,]+){0,2}'
                     r'(Mias[tlł1i](?=a(?![a-ząćęłńóśźż]))|G[il1]?m[il1]n(?=[yvw](?![a-ząćęłńóśźż]))|Obsz(?=ary\s+\S))')
POW_HEAD = re.compile(r'\bPow(iat)?\b\s*[.,]?')
CITY = re.compile(r'^\W{0,3}(?:\d{1,3}\s*[.,]\s*)?(?:M-?\s?to|Miasto)\s+\w')   # 'M-to Lwów'; Poznań, Pomorze: '6. Miasto Grudziądz'
CITY_PREFIX = re.compile(r'^\W*(?:\d{1,3}\W*)?(?:M-?\s?to|Miasto)\s+')
COURT = re.compile(r'Okr[aąę][gz]\s*s[aą]d', re.I)
SECTION_NAME = {'M': 'I. Miasta', 'G': 'II. Gminy', 'O': 'III. Obszary dworskie'}
# "III. Obszary dworskie:" with "Obszary" lost ('m Qhezaru dworSkie:', Pomorze
# p-068: Tczew's estates total, 6,010, was counted as a commune); the closing
# colon of a heading is required, so that 'Nowe Pole dworskie' is not taken
DWOR_HEAD = re.compile(r'^[\W\d_]*[A-Za-zł|!\[\]]{0,4}[\s.,]+\S{2,10}\s+dwor\s?[sś]kie\s*:[\s\W]*$', re.I)
SECTION_KIND = {'M': 'town', 'G': 'gmina', 'O': 'estate'}
GALICIAN = ('galicia', 'krakow', 'poznan', 'pomorze', 'cieszyn')   # towns / communes / manor estates with printed totals

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))

def running_head(img_path, hb):
    """OCR of the strip above the table: (powiat, text)."""
    g = T.load_gray(img_path)
    g, _ = T.deskew(g)
    top = max(80, min(hb - 120, 240))
    crop = g[0:top]
    up = cv2.resize(crop, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)
    _, bw = cv2.threshold(up, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    txt = T.safe_ocr(bw, lang='pol', config='--psm 6')
    names = [m.strip(' .|,') for m in
             re.findall(r'Powiat\s+([A-ZŁŚŻŹĆ][\wąćęłńóśźż]+(?:[ \t]+[A-ZŁŚŻŹĆ][\wąćęłńóśźż]+)?)', txt)]   # one line: not 'Przemyśl\nNE'
    return (names[0] if names else None), names, ' '.join(txt.split())[:160]

HEAD_NO = re.compile(r'(?<!\d)(\d{1,2})\s*[.,]?\s*Pow(?:iat|\.)')

CONFUSABLE = {frozenset(p) for p in ('38', '56', '68', '08', '06', '17', '89', '35', '14', '27', '09', '69')}

def one_digit_fix(v, target):
    """True if `target` differs from `v` by one digit at one position, the
    pair being a usual OCR confusion (3/8, 5/6, 1/7, ...)."""
    a, b = str(int(v)), str(int(target))
    if len(a) != len(b) or target < 0:
        return False
    d = [(x, y) for x, y in zip(a, b) if x != y]
    return len(d) == 1 and frozenset(d[0]) in CONFUSABLE

def reconcile(loc, gi, diffs):
    """Find the single locality of gmina `gi` whose values, each changed by one
    confusable digit, remove all the differences against the printed gmina
    total.  Returns the row index, or None if there is no unique such row."""
    sub = loc[(loc.gidx == gi) & loc['pop'].notna()]
    hits = []
    for idx, r in sub.iterrows():
        if all(pd.notna(r[c]) and one_digit_fix(r[c], r[c] - d) for c, d in diffs.items()):
            hits.append(idx)
    return hits[0] if len(hits) == 1 else None

def pkey(name):
    """Comparable form of a powiat name read from a running head: OCR adds
    stray leading strokes ('IBrześć') and drops diacritics."""
    import unicodedata
    t = unicodedata.normalize('NFKD', name or '').lower()
    t = ''.join(c for c in t if c.isalpha())
    return t.lstrip('il')

def manual_fixes(loc, tag):
    """config/skorowidz1921_fixes.csv: corrections checked against the scans,
    for large places only (names OCR garbled, or read one row off; gmina total
    rows read as towns; misread powiat names).  action 'name' sets the name,
    'total' marks the row as a total whose parts are listed (part_of = -1),
    'powiat' renames a powiat everywhere ('old=new'; page and row empty),
    'gmina' renames a gmina in the powiat of the page given ('old=new'; row
    empty: the gmina's heading was misread, and its villages carry the name),
    'values' sets the row's numbers as read on the scan ('pop=3164;m=1449;...';
    the numeric columns not named are 0) and marks the row verified."""
    f = os.path.join(ROOT, 'config', 'skorowidz1921_fixes.csv')
    if not os.path.exists(f):
        return loc, {}, {}
    fx = pd.read_csv(f, dtype=str, keep_default_na=False)
    fx = fx[fx.volume == tag]
    n, ren, gren = 0, {}, {}
    for r in fx.itertuples():
        m = (loc.page == r.page) & (loc.row == int(r.row or -1))
        if r.action == 'gmina':                   # a misread gmina heading: its villages
            old, new = r.value.split('=')
            pw = loc.loc[loc.page == r.page, 'powiat'].dropna().unique()
            k = (loc.gmina == old) & loc.powiat.isin(pw)
            if len(pw) != 1 or not k.any():
                print(f'{tag}: gmina fix {r.value!r} on {r.page}: {k.sum()} rows in {list(pw)}: skipped')
                continue
            loc.loc[k, 'gmina'] = new
            loc.loc[k, 'fix'] = (loc.loc[k, 'fix'].astype(str) + ' manual gmina').str.strip()
            gren[(pw[0], old)] = new
            print(f'{tag}: gmina {old!r} -> {new!r} ({k.sum()} rows)')
            n += 1
            continue
        if r.action != 'powiat' and m.sum() != 1:
            print(f'{tag}: fix {r.page} row {r.row} matches {m.sum()} rows: skipped')
            continue
        if r.action == 'powiat':                  # a misread powiat name: every row
            old, new = r.value.split('=')
            k = (loc.powiat == old).sum()
            loc.loc[loc.powiat == old, 'powiat'] = new
            ren[old] = new
            print(f'{tag}: powiat {old!r} -> {new!r} ({k} rows)')
            n += 1
            continue
        if r.action == 'name':
            loc.loc[m, 'name'] = r.value
        elif r.action == 'total':
            loc.loc[m, 'part_of'] = -1
        elif r.action == 'values':
            vals = dict(kv.split('=') for kv in r.value.split(';'))
            bad = set(vals) - set(NUMCOLS)
            if bad:
                print(f'{tag}: fix {r.page} row {r.row}: unknown columns {sorted(bad)}: skipped')
                continue
            for c in NUMCOLS:
                loc.loc[m, c] = int(vals.get(c, 0))
            loc.loc[m, 'verified'], loc.loc[m, 'method'] = True, 'manual values'
        loc.loc[m, 'fix'] = (loc.loc[m, 'fix'].astype(str) + ' manual').str.strip()
        n += 1
    if n:
        print(f'{tag}: {n} manual fixes (config/skorowidz1921_fixes.csv)')
    return loc, ren, gren


def misread_powiats(loc, heads, tag=''):
    """A powiat heading OCR garbled ("4. Pow. Kamień Koszyrski" read as
    "iśamiezi", "Sarny" as "Suify": Polesie p-028, p-068) names the rows up to
    the next page, where the running head gives the right name.  A run of
    rows under a powiat name that matches neither a running head on another page of the
    volume nor a powiat of the volume's voivodeship in the base table, on one
    page only, is renamed after the run that follows it, if that starts on
    the same or the next page.  City units ("Lwów (miasto)") are left alone.
    Returns {old: new}."""
    base = base_powiat_names(tag)
    pw = loc.powiat.tolist()
    runs = []                                   # [name, first row, last row]
    for i, p in enumerate(pw):
        if runs and runs[-1][0] == p:
            runs[-1][2] = i
        else:
            runs.append([p, i, i])
    pages = loc.page.tolist()
    ren = {}
    for k, (p, i0, i1) in enumerate(runs[:-1]):
        if not isinstance(p, str) or '(miasto)' in p or p in ren:
            continue
        # a running head on the run's own page does not vouch for it: Kielce
        # p-015 reads "Rodzin" (Będzin) in its running head and in its rows
        own = set(pages[i0:i1 + 1])
        known = [h for pg, h in heads if h and pg not in own] + base
        if any(same_powiat(h, p) for h in known):
            continue
        # one page only: Rzeszów (p-052-053, 140,068 people), whose running
        # heads OCR missed, had been renamed Sambor
        if len(set(pages[i0:i1 + 1])) != 1 or (loc.powiat == p).sum() != i1 - i0 + 1:
            continue
        nxt, j0 = runs[k + 1][0], runs[k + 1][1]
        if isinstance(nxt, str) and int(pages[j0][2:]) - int(pages[i1][2:]) <= 1:
            ren[p] = nxt
    return ren

def _ascii(s):
    s = unicodedata.normalize('NFKD', s.lower().replace('ł', 'l'))
    return ''.join(c for c in s if not unicodedata.combining(c))

def base_powiat_names(tag=''):
    """Powiat names of the 1934 base table, without the adjectival ending
    ('RZESZOWSKI' -> 'RZESZOW'), for `same_powiat`'s prefix test; those of
    the volume's voivodeship when it can be told from the tag (a name of
    another voivodeship can look alike: "Rodzin", a misread Będzin, matched
    Grodzień)."""
    try:
        b = pd.read_csv(os.path.join(ROOT, 'data', 'processed', 'powiat_base_1931.csv'), usecols=['voiv', 'powiat'])
    except (OSError, ValueError):
        return []
    key = _ascii(tag)[:5]
    sel = b[b.voiv.fillna('').map(_ascii).str.contains(key)] if key else b
    if sel.empty:
        sel = b
    out = []
    for n in sel.powiat.dropna():
        out.append(re.sub(r'(SKI|CKI|ZKI)$', '', re.sub(r'\s*\(.*\)', '', n)))
        # the nominative in brackets ('BIALSKI (BIAŁA KRAKOWSKA)'): "Biafa", a
        # misread Biała, matches neither 'BIAL' nor the running heads, and had
        # been renamed after the next powiat, Bochnia (77,000 people)
        m = re.search(r'\((.+)\)', n)
        if m:
            out += [m.group(1), m.group(1).split()[0]]
    # the 1921 powiats the geocoder knows for the volume, including those
    # abolished by 1934 and so absent from the base table: Bohorodczany and
    # Peczeniżyn (Stanisławów volume, about a page each) had been renamed
    # after the next powiat once a running head stopped vouching for its own page
    try:
        sys.path.insert(0, os.path.join(ROOT, 'scripts'))
        from geocode_localities import POWIATS_1921
        out += list((POWIATS_1921.get(tag) or {}).keys())
    except Exception:
        pass
    return out

def same_powiat(a, b):
    from rapidfuzz import fuzz
    ka, kb = pkey(a), pkey(b)
    return bool(ka and kb) and (fuzz.ratio(ka[:8], kb[:8]) >= 75 or ka.startswith(kb[:5]) or kb.startswith(ka[:5]))

NUMBERED = re.compile(r'^\W{0,3}[A-Za-z]?\W{0,2}\d{1,3}(\s*[.,:]|\s+[A-ZĄĆĘŁŃÓŚŹŻ])')   # tolerates a pencil mark ('X68.', '*69 Name')

PART_TYPE = re.compile(r'[,.;:]\s*(wie[śsćc]|wio[śs]|osada|przys|kol|folw|leśn|młyn|gaj)\w*\W*$', re.I)

SIZE_PARTS = ('poznan', 'pomorze')     # parts printed in smaller type (skorowidz_digits.py)

def size_classes(loc, ratio=1.12):
    """'big' or 'small' for each row from the height of its digits.  The
    threshold is set per page, halfway between the two centres of a two-way
    split of the page's heights, if those differ by at least `ratio` (a page
    of communes only has one size); otherwise the volume's median threshold."""
    th = {}
    for page, g in loc.groupby('page'):
        h = g.digit_h.dropna().astype(float).values
        h = h[h >= 10]
        if len(h) < 4:
            continue
        lo, hi = np.percentile(h, 10), np.percentile(h, 90)
        for _ in range(20):
            t = (lo + hi) / 2
            a, b = h[h < t], h[h >= t]
            if not len(a) or not len(b):
                break
            lo, hi = a.mean(), b.mean()
        if len(h[h < t]) and len(h[h >= t]) and hi >= ratio * lo:
            th[page] = (lo + hi) / 2
    vol = float(np.median(list(th.values()))) if th else None
    cls = pd.Series(None, index=loc.index, dtype=object)
    for i in loc.index:
        hgt, t = loc.at[i, 'digit_h'], th.get(loc.at[i, 'page'], vol)
        if pd.notna(hgt) and t is not None and hgt >= 10:
            cls[i] = 'small' if hgt < t else 'big'
    return cls

def mark_parts_by_size(loc):
    """Poznań and Pomorze: a commune is printed in large type, its parts in
    small type under it, and the commune row is their sum.  Every small-type
    row is marked `part_of` the large-type row above it in the same section
    (rows without digits, i.e. without numbers, only if their label ends in a
    settlement type).  Where the commune row fails the population checks and
    all its parts with numbers pass them, the parts are counted instead and
    the commune row is left out (`part_of` = -1)."""
    loc['part_of'] = np.nan
    cls = size_classes(loc)
    lab = loc.label_ocr.fillna('')
    parent, sec, kids = None, None, {}
    for i in loc.index:
        if loc.at[i, 'gmina'] != sec:
            parent, sec = None, loc.at[i, 'gmina']
        c = cls[i]
        if c == 'big':
            parent = i if pd.notna(loc.at[i, 'pop']) else None
        elif parent is not None and (c == 'small' or (c is None and PART_TYPE.search(lab[i]))):
            kids.setdefault(parent, []).append(i)
    for r, parts in kids.items():
        P = loc.loc[parts]
        withnum = P[P['pop'].notna() & (P['pop'] > 0)]
        if not loc.at[r, 'verified'] and len(withnum) and withnum.verified.all():
            loc.at[r, 'part_of'], loc.at[r, 'gidx'] = -1, np.nan
        else:
            loc.loc[parts, 'part_of'] = r
            loc.loc[parts, 'gidx'] = np.nan
    return loc

def big_type_threshold(docs):
    """Digit height between the volume's two type sizes (two-way split)."""
    h = np.array([r['digit_h'] for _, d in docs for r in d.get('rows', [])
                  if r.get('digit_h') and r['digit_h'] >= 10], float)
    if len(h) < 20:
        return None
    lo, hi = np.percentile(h, 10), np.percentile(h, 90)
    for _ in range(20):
        t = (lo + hi) / 2
        lo, hi = h[h < t].mean(), h[h >= t].mean()
    return (lo + hi) / 2 if hi >= 1.12 * lo else None

def infer_section_rows(docs, lo=0.85, hi=1.02):
    """Poznań, Pomorze: a section total row whose heading OCR lost
    (Grudziądz, t. XI p-033: '' with 27,270, the "II. Gminy" total) left the
    communes in the towns section.  An unlabelled row of 1,000 or more people
    in the towns or communes section is the next section's heading if the
    large-type rows after it (communes, not their parts), up to the next
    heading, add up to between `lo` and `hi` of it.  Relabels it in place;
    returns the new labels."""
    thr = big_type_threshold(docs)
    if thr is None:
        return []
    seq = [r for _, d in docs for r in d.get('rows', []) if r['type'] != 'footnote']
    nxt = {'M': 'II. Gminy:', 'G': 'III. Obszary dworskie:'}
    cur, found = None, []
    for i, r in enumerate(seq):
        lab = r.get('label') or ''
        sec = SECTION.match(lab)
        if sec:
            cur = sec.group(1)[0]
            continue
        if POW_HEAD.search(lab) or CITY.match(lab):
            cur = None
            continue
        v = r.get('values') or []
        P = v[2] if len(v) > 2 else None
        if cur not in nxt or clean_name(lab) or not P or P < 1000:
            continue
        tot = n = 0
        for q in seq[i + 1:]:
            ql = q.get('label') or ''
            if SECTION.match(ql) or POW_HEAD.search(ql) or CITY.match(ql):
                break
            qv = q.get('values') or []
            if q.get('digit_h') and q['digit_h'] >= thr and len(qv) > 2 and qv[2]:
                tot += qv[2]; n += 1
        if n >= 2 and lo * P <= tot <= hi * P:
            r['label'], r['section_inferred'] = nxt[cur], True
            cur = nxt[cur][:-1].split('. ')[1][0]
            found.append(f"{r['label']} {P}")
    return found

def mark_parts(loc):
    """Parts of a locality printed under it without an entry number (Poznań,
    Cieszyn: 'Januszew, osada' under '45. Sośniczyn').  They either repeat the
    parent's numbers (listed jointly) or break them down.  Only when the
    numbers show it (a part equal to the parent, or the first two or more
    parts summing to its population) are they marked `part_of` the parent
    row and kept out of every sum; anything else (e.g. an entry number lost
    by OCR) is left.  A label ending in a settlement type (', wieś',
    ', osada', ', przys.') or starting with a stray '0' ('0 Blatnia, wieś')
    is a part even if OCR put a number in front of it."""
    loc['part_of'] = np.nan
    if loc.empty:
        return loc
    lab = loc.label_ocr.fillna('')
    numbered = lab.str.match(NUMBERED) & ~lab.str.contains(PART_TYPE) & ~lab.str.match(r'^\W{0,3}0\s')
    idx = list(loc.index)
    people = NUMCOLS[2:]
    i = 0
    while i < len(idx):
        r = idx[i]
        if not (numbered[r] and pd.notna(loc.at[r, 'pop'])):
            i += 1; continue
        j, parts = i + 1, []
        while j < len(idx) and not numbered[idx[j]] and loc.at[idx[j], 'gmina'] == loc.at[r, 'gmina']:
            parts.append(idx[j]); j += 1
        if parts:
            P = loc.loc[parts]
            withnum = P[P['pop'].notna()]
            same = any((loc.loc[q, people].fillna(-1) == loc.loc[r, people].fillna(-1)).all() for q in withnum.index)
            if same:
                loc.loc[parts, 'part_of'] = r
                loc.loc[parts, 'gidx'] = np.nan
            else:
                # the shortest run of parts (two or more with numbers) adding up to the
                # parent, to within 0.5 % (a misread part: Sól 2,479, parts 2,469); a
                # part printed without numbers (counted with another) is passed over
                tot, nread, Pp = 0, 0, int(loc.at[r, 'pop'])
                for k, q in enumerate(parts):
                    if pd.isna(loc.at[q, 'pop']):
                        if loc.at[q, 'method'] == 'no_numbers':
                            continue
                        break
                    tot += int(loc.at[q, 'pop']); nread += 1
                    if nread >= 2 and abs(tot - Pp) <= 0.005 * Pp:
                        loc.loc[parts[:k + 1], 'part_of'] = r
                        loc.loc[parts[:k + 1], 'gidx'] = np.nan
                        break
                    if tot > 1.005 * Pp:
                        break
        i = j
    return loc

def mark_city_districts(loc, big=20000, tol=1.02):
    """A city printed with its districts (Lwów: 'M-to Lwów' 219,388, then
    Halickie, Krakowskie, Łyczakowskie, Śródmieście, Żółkiewskie) ahead of
    the powiat's sections.  Rows that follow a town of `big` or more people
    in the same pre-section group, each smaller than it and together at most
    `tol` times it (some district rows are misread, so an exact sum is not
    required), are marked `part_of` the city: counted once, not twice.
    Districts carry no entry number; Galician layouts only (elsewhere the
    towns ahead of a powiat's gminas are separate towns: Łuck, then Ołyka...),
    except in a city unit, where every later row is a district."""
    numbered = loc.label_ocr.fillna('').str.match(NUMBERED)
    for (pw, gm), g in loc[loc.gmina == '(towns)'].groupby(['powiat', 'gmina'], sort=False):
        idx = list(g.index)
        for i, r in enumerate(idx):
            P = loc.at[r, 'pop']
            if not (pd.notna(P) and P >= big) or pd.notna(loc.at[r, 'part_of']):
                continue
            if str(pw).endswith('(miasto)'):
                # a city unit holds the city and its districts only: Poznań's are
                # numbered ('1. Stare Miasto (na prawym brzegu Warty)' ... '7.
                # Sołacz', the first with its numbers on a wrapped second line)
                # and add up to the city's 169,422 exactly
                rest = [q for q in idx[i + 1:] if pd.notna(loc.at[q, 'pop']) and pd.isna(loc.at[q, 'part_of'])]
                tot = sum(loc.at[q, 'pop'] for q in rest)
                if len(rest) >= 2 and 0.97 * P <= tot <= tol * P:
                    loc.loc[rest, 'part_of'] = r
                    continue
            parts, tot = [], 0
            for q in idx[i + 1:]:
                p = loc.at[q, 'pop']
                if pd.isna(p) or p >= P or tot + p > tol * P or numbered[q]:
                    break
                parts.append(q); tot += p
            if len(parts) >= 2 and tot >= 0.3 * P:
                loc.loc[parts, 'part_of'] = r
    return loc

# table pages of each volume (first, last); pages outside are front matter or
# the alphabetical index (Polesie p-076 on), which would OCR as phantom rows
TABLE_PAGES = {
    'poleskie': (13, 75), 'wolynskie': (15, 81), 'nowogrodzkie': (15, 110), 'bialostockie': (16, 130),
    'wilenskie': (11, 104), 'stanislawowskie': (15, 37), 'tarnopolskie': (14, 42), 'lwowskie': (16, 66),
    'krakowskie': (19, 57), 'cieszynskie': (79, 81), 'lubelskie': (20, 147), 'kieleckie': (14, 154),
    'lodzkie': (15, 148), 'warszawskie': (19, 217), 'poznanskie': (22, 151), 'pomorskie': (16, 83),
}

def in_range(tag, f):
    a, b = TABLE_PAGES.get(tag, (0, 10 ** 6))
    m = re.match(r'p-(\d+)\.json$', os.path.basename(f))
    return bool(m) and a <= int(m.group(1)) <= b

def infer_court_rows(docs, tol=0.003):
    """Kraków volume: powiats are divided into court districts, each printed
    as a total row ("1. Okrąg sądowy Biała") ahead of its two sections (I.
    Miasta, II. Gminy).  When the district's name wraps onto the next line,
    the numbers stand on a row reading "Bochnia" (45,976) that would count as
    a town.  Such a row is a district total if it directly follows an "Okrąg
    sądowy" row without a population, or if it is directly followed by a
    section heading and its population equals the printed totals of two or
    more consecutive sections after it (within `tol`, or one digit misread;
    one section is not enough: Stanisławów's village Żywaczów, 1,690, matched
    the manor-estate section after it, 1,685).  Marks them `court_total`;
    returns their labels."""
    seq = []
    for f, d in docs:
        for r in d.get('rows', []):
            if r['type'] == 'footnote':
                continue
            lab = r.get('label') or ''
            v = r.get('values') or []
            pop = v[2] if len(v) > 2 else None
            if SECTION.match(lab):
                seq.append(('section', r))
            elif COURT.search(lab):
                seq.append(('court' if not pop else 'boundary', r))
            elif POW_HEAD.search(lab):
                seq.append(('boundary', r))
            elif r['method'] != 'no_numbers' and pop:
                seq.append(('row', r))
    found = []
    for i, (k, r) in enumerate(seq):
        if k != 'row' or i + 1 >= len(seq):
            continue
        P = r['values'][2]
        hit = i > 0 and seq[i - 1][0] == 'court'
        if not hit and seq[i + 1][0] == 'section' and P >= 1000:
            tot = nsec = 0
            for kj, rj in seq[i + 1:]:
                if kj in ('boundary', 'court') or nsec >= 3:
                    break
                if kj == 'section':
                    tot += (rj.get('values') or [0, 0, 0])[2] or 0
                    nsec += 1
                    if nsec >= 2 and (abs(P - tot) <= tol * P or one_digit_fix(P, tot)):
                        hit = True
                        break
        if hit:
            r['court_total'] = True
            found.append(r.get('label'))
    return found

# "Gm." mangled past GMINA: 'qm. Połaniec', '(im, Chomsk', 'Gm Środziec',
# 'fm Tatar', and the heavy face of Warsaw's headings: '0. UM. UZĄSCKOW',
# 'o. UI. MLKOI', '1U. UIN. NOWOE£TOU', '1. Mm Tala', '0 fim IVTanhelin',
# 'Ą fim Rarlrawa', '10. UM. £MUSUIOW' (an entry number or one stray letter,
# a short token ending in m or read as UI/UIN, then a capitalised name)
LOOSE_GM = re.compile(r'^\W*(?:\d{1,3}[A-Za-z]?|[^\W\d_])?\s*[.,%]{0,2}\s*'
                      r'(?:[GgQqCcOfdl(|]{0,2}[il1|tq]?[mM]|U[l1|I]?[mM][I1|]?|U[IN1|]{1,2}|Mm)\s*[.,]?\s+[A-ZĄĆĘŁŃÓŚŹŻ£$&€]')

def infer_gmina_rows(docs):
    """A gmina total row whose "Gm." OCR mangled beyond GMINA ("fiam
    flawazna" for "Gm. Złazno", Wołyń p-063) would be counted as a village,
    doubling its gmina.  Structural test: a row without a settlement type
    whose population equals the sum of the rows after it (up to the next
    gmina, powiat or section row; exactly for a prefix of two or more rows,
    or within -15/+2 % for the whole block when rows are unread), and is at
    least twice the largest of them, is a gmina row.  Marks the rows in place;
    returns their labels."""
    seq, heading = [], {}
    for f, d in docs:
        for r in d.get('rows', []):
            if r['type'] == 'footnote':
                continue
            lab = r.get('label') or ''
            if r['type'] == 'gmina' or re.search(r'\bPow(iat)?\b', lab) or SECTION.match(lab):
                if r['type'] == 'gmina':
                    heading[len(seq)] = r
                seq.append(None)                      # a group boundary
            elif r['type'] == 'locality' and r['method'] != 'no_numbers':
                seq.append(r)
    found = []
    # a gmina's numbers line split from its heading line, the heading (without
    # numbers) coming next: Warsaw p-051 '0 fim IVTanhelin' 6,048 / 'Y. tm.
    # KoDYLN', p-175 '1. Mm Tala' 3,975 / '15. Gm. Załe'
    for i, r in enumerate(seq):
        if r is None or not r.get('values') or i + 1 >= len(seq) or seq[i + 1] is not None:
            continue
        g = heading.get(i + 1)
        P, kd = r['values'][2], (r.get('kind') or '')
        if (g is not None and not (g.get('values') or [None] * 3)[2] and P and P >= 1000
                and (not kd or kd.startswith('?')) and LOOSE_GM.match(r.get('label') or '')):
            r['type'], r['name'], r['inferred_gmina'] = 'gmina', clean_name(r.get('label') or ''), True
            found.append(r.get('label'))
    for i, r in enumerate(seq):
        if r is None or not r.get('values'):
            continue
        P, kd = r['values'][2], (r.get('kind') or '')
        if not P or P < 300 or (kd and not kd.startswith('?')):
            continue
        s = cnt = mx = 0
        match = ended = False
        for q in seq[i + 1:]:
            if q is None:
                ended = True
                break
            v = (q.get('values') or [None] * 3)[2] or 0
            s += v; cnt += 1; mx = max(mx, v)
            if cnt >= 2 and abs(s - P) <= max(2, 0.003 * P):
                match = True
                break
            if s > 1.02 * P:
                break
        else:
            ended = True
        if not match and ended and cnt >= 3 and 0.85 * P <= s <= 1.02 * P:
            match = True
        # localities are numbered from 1 again after a gmina row (the next row
        # with an entry number: a broken label line of the gmina itself may
        # come first, and the first entries may be unread, Łódź p-140).  A
        # label with a mangled "Gm." ('9. qm. Połaniec', '3. (im, Chomsk',
        # '3. Gm Środziec') is not held to it (its '1.' was read '4.' or
        # '15.'), and its seat village may hold up to 80 % of the gmina
        loose = bool(LOOSE_GM.match(r.get('label') or ''))
        nxt, seen = None, 0
        for q in seq[i + 1:]:
            if q is None or seen >= 3:
                break       # up to the third row with people (lists without numbers: Wilno p-083)
            lq = q.get('label') or ''
            seen += ((q.get('values') or [None] * 3)[2] or 0) > 0
            if re.match(r'^\W*\d{1,3}\s*[.,\s]', lq) and not LOOSE_GM.match(lq):
                nxt = q         # not the gmina's own label line ('fiam flawazna' / '3. Ulm. Ierazne', Wołyń p-063)
                break
        m = re.match(r'^\W*(\d{1,3})\s*[.,\s]', (nxt or {}).get('label') or '')
        # or, as before, the next row with people, if it has no number or 1-2
        # (Lublin p-035: 'jLAljów', then '4. MIULA' for '2.')
        first = next((q for q in seq[i + 1:] if q is None or ((q.get('values') or [None] * 3)[2] or 0) > 0), None)
        m0 = re.match(r'^\W*(\d{1,3})\s*[.,]', (first or {}).get('label') or '')
        old_ok = not (m0 and int(m0.group(1)) > 2)
        if m and int(m.group(1)) > 2 and not loose and not old_ok:
            continue
        if (loose and not match and P >= 1000 and m and int(m.group(1)) <= 2):
            match = True        # the "Gm." token and the numbering restarting at 1 (its villages partly unread)
        if match and P >= (1.25 if loose else 2) * mx:
            r['type'], r['name'], r['inferred_gmina'] = 'gmina', clean_name(r.get('label') or ''), True
            found.append(r.get('label'))
    return found

def repeated_pages(docs, min_rows=5, share=0.4):
    """Pages scanned twice: the Wilno volume repeats the spread p-042/043 as
    p-044/045 (the numbering runs on from p-045 to p-046, so nothing is
    missing).  A page sharing at least min_rows rows of 20+ people with
    identical numbers in every column, and at least `share` of its rows,
    with an earlier page is a repeat and is left out."""
    seen, out = [], set()
    for f, d in docs:
        vals = {tuple(r['values']) for r in d.get('rows', []) if r['type'] != 'footnote'
                and r.get('values') and (r['values'][2] or 0) >= 20}
        for g, v in seen:
            k = len(vals & v)
            if k >= min_rows and k >= share * len(vals):
                out.add(f)
                print(f'{os.path.basename(f)} repeats {os.path.basename(g)} '
                      f'({k} of {len(vals)} rows): left out')
                break
        else:
            seen.append((f, vals))
    return out

# a footnote typed as a row ("Gminy: a — przypada ...", "Gm. Holoby: d-",
# "Miasto Buk: c — Ż"): 8 rows in all volumes, all footnotes; as rows they
# opened sections or gminas (Grodzisk's communes split in two)
FOOTNOTE_LIKE = re.compile(r':\s*[a-ząćęłńóśźż]\s?[—–-]')

HEADWORD = re.compile(r'^\W{0,3}(M[il1]asta|Gm[il1]ny|Obszary\s+dworsk\w*|Miejscowo\w*)\W{0,3}$', re.I)

def column_number_row(v):
    """The row of column numbers under the headings (2, 3, 4, 5, ...)."""
    v = [x for x in (v or []) if x is not None]
    run = best = 1
    for a, b in zip(v, v[1:]):
        run = run + 1 if b == a + 1 and a > 0 else 1
        best = max(best, run)
    return best >= 4

def head_block(rows, scan=15):
    """Where the header rule was found too high, the column headings ("Miasta,
    Gminy, Obszary dworskie, Miejscowości") and the row of column numbers are
    read as table rows, and the heading words open sections (Wilno p-030: a
    towns section in the middle of Duniłowicze gmina; 14 pages in all).
    Returns how many rows at the top of the page belong to that block: up to
    the column-number row or the last heading word without numbers, never
    past a numbered row with verified numbers."""
    end = 0
    for k, r in enumerate(rows[:scan]):
        lab = (r.get('label') or '').strip()
        v = r.get('values') or []
        pop = v[2] if len(v) > 2 else None
        if NUMBERED.match(lab) and pop and r.get('verified'):
            break
        if column_number_row(v) or (HEADWORD.match(lab) and not pop):
            end = k + 1
    return end

def keep_raw_triples(docs):
    """Rows whose own cell reads agree (population = men + women) but whose
    stored numbers come from another reading that changed the population by
    more than half: the alternative made the religion and nationality sums
    work by computing a cell, from digits of two printed lines run together
    (Pomorze p-037: '14. Czeczewo' 258 = 136 + 122 stored as 25 929 = 13 663
    + 12 266, the whole 2.8 % excess of the volume; Bielsk 4 759 -> 14 759,
    Gm. Busk 3 549 -> 8 549).  Three cells read alike outweigh a sum closed
    by a computed cell: population, men and women go back to the cells.  A
    religion or nationality group is taken from the cells too when they add
    up to that population; otherwise it is left, and no longer adds up (the
    downscaling then uses the row's population only)."""
    def num(c):
        c = (c or '').strip()
        if c in ('', '-', '—', '–'):
            return 0
        d = re.sub(r'\D', '', c)
        return int(d) if d else None
    n = 0
    for f, d in docs:
        for r in d.get('rows', []):
            v, c = r.get('values'), r.get('cells')
            if r.get('type') == 'footnote' or not v or not c or len(c) != len(NUMCOLS) or v[2] is None:
                continue
            raw = [num(x) for x in c]
            p, m, k = raw[2:5]
            if not p or p < 10 or m is None or k is None or p != m + k or v[2] == p:
                continue
            if p / 1.5 <= v[2] <= 1.5 * p:
                continue
            old = list(v)
            v[2:5] = [p, m, k]
            for pre in ('rel_', 'nat_'):
                ix = [j for j, col in enumerate(NUMCOLS) if col.startswith(pre)]
                if all(raw[j] is not None for j in ix) and sum(raw[j] for j in ix) == p:
                    for j in ix:
                        v[j] = raw[j]
            r['values_alt'], r['method'] = old, (r.get('method') or '') + '; raw pop/m/k kept'
            n += 1
            print(f"  {os.path.basename(f)[:-5]} {r.get('label', '')[:28]!r}: population {old[2]} -> {p} (cells agree)")
    return n

def main():
    global NUMCOLS
    tag = sys.argv[1]
    layout = S.set_layout(tag)
    NUMCOLS = S.NUMCOLS
    kind = None
    files = sorted(f for f in glob.glob(os.path.join(ROOT, 'data', 'interim', 'skorowidz1921', tag, '*.json'))
                   if in_range(tag, f))
    recs, gminas, powiat_rows, all_heads = [], [], [], []
    powiat, gmina, gidx = None, None, -1
    docs = [(f, json.load(open(f))) for f in files]
    rep = repeated_pages(docs)
    docs = [(f, d) for f, d in docs if f not in rep]
    for f, d in docs:
        for r in d.get('rows', []):
            lab = r.get('label') or ''
            if r['type'] != 'footnote' and not SECTION.match(lab) and DWOR_HEAD.match(lab):
                print(f'{tag}: {os.path.basename(f)[:-5]} {lab!r} read as the estates heading')
                r['label_first'], r['label'] = lab, 'III. Obszary dworskie:'
    nk = keep_raw_triples(docs)
    if nk:
        print(f'{tag}: {nk} rows keep their own population, men and women reads')
    if layout in SIZE_PARTS:            # before rows are set aside: the cache is keyed by the page's row bands
        import skorowidz_digits as DG
        nd = 0
        for f, d in docs:
            hs = DG.load(tag, os.path.basename(f)[:-5], d) or {}
            nd += bool(hs)
            for r in d.get('rows', []):
                r['digit_h'] = hs.get((r['y'], r['yb']))
        print(f'{tag}: digit heights for {nd} of {len(docs)} pages')
    nh = 0
    for f, d in docs:
        rows = [r for r in d.get('rows', []) if r['type'] != 'footnote']
        for r in rows[:head_block(rows)]:
            r['type'], r['head_block'] = 'footnote', True     # set aside like a footnote
            nh += 1
        for r in rows:
            if r['type'] != 'footnote' and FOOTNOTE_LIKE.search(r.get('label') or ''):
                r['type'], r['footnote_like'] = 'footnote', True
                nh += 1
    if nh:
        print(f'{tag}: {nh} rows of column headings or footnotes read as table rows set aside')
    if layout in SIZE_PARTS:
        sec = infer_section_rows(docs)
        if sec:
            print(f'{tag}: {len(sec)} section headings found by their sums: {sec}')
    if layout in GALICIAN:
        crt = infer_court_rows(docs)
        if crt:
            print(f'{tag}: {len(crt)} court-district total rows found by their sums: {crt[:12]}')
    if layout not in GALICIAN:          # Galicia: a gmina is one village, grouped by sections
        inf = infer_gmina_rows(docs)
        if inf:
            print(f'{tag}: {len(inf)} gmina rows found by their sums: {inf[:12]}')
    prev_gmina_empty = False
    prev_no = prev_pw = None
    known = base_powiat_names(tag)
    known_powiat = lambda n: any(same_powiat(n, k) for k in known)
    for f, d in docs:
        if 'rows' not in d:
            continue
        page = os.path.splitext(os.path.basename(f))[0]
        pw, heads, head = running_head(os.path.join(ROOT, d['source_file']), d['header_bottom'])
        all_heads.extend((page, h) for h in heads)
        # the powiat's number in the running head ("16. Powiat Mogilno") reads
        # better than its name: Poznań p-069 has "16, Powiat Moszgllno", which
        # had started a new powiat and cut Mogilno's communes in two.  Only
        # against the previous page's running head: where a garbled heading row
        # set the powiat ("Suify" for "5. Pow. Sarny", Polesie p-068), the
        # next page's running head still renames it
        # When the two names differ, the one the volume's powiat list knows
        # wins: Nowogródek p-041 reads "2. Powiat Tida" between two pages of
        # "2. Powiat Lida", and its rows are renamed, keeping their gmina
        m = HEAD_NO.search(head or '')
        no = m.group(1) if m else None
        raw_pw = pw
        if (pw and no and no == prev_no and prev_pw and not same_powiat(pw, prev_pw)
                and powiat and not same_powiat(pw, powiat)):
            if known_powiat(pw) and not known_powiat(powiat):
                old = powiat
                for r in recs + gminas + powiat_rows:
                    if r.get('powiat') == old:
                        r['powiat'] = pw
                powiat = pw
            pw = None
        prev_no, prev_pw = no, raw_pw
        # a new powiat starts with its towns.  When the page prints the powiat's
        # own heading ("18. Pow. Przeworsk"), switch there: the rows above it
        # end the previous powiat (Lwów p-047: 36 manor estates of Przemyśl)
        own_head = any(POW_HEAD.search(r.get('label') or '') for r in d['rows'] if r['type'] != 'footnote')
        if pw and not same_powiat(pw, powiat) and not own_head:
            powiat, gmina = pw, '(towns)'
            kind = 'town' if layout in GALICIAN else None
        hts = [r['yb'] - r['y'] for r in d['rows'] if r['type'] != 'footnote']
        thin = 0.6 * float(np.median(hts)) if hts else 0
        for i, r in enumerate(d['rows']):
            if r['type'] == 'footnote':
                continue
            if r['yb'] - r['y'] < thin and not r['verified']:
                continue          # a sliver of a neighbouring row cut off by line segmentation
            v = r['values']
            if COURT.search(r['label']) or r.get('court_total'):
                continue          # Cieszyn Silesia, Kraków: court-district total = its sections
            sec = SECTION.match(r['label'])
            if sec:
                if layout not in GALICIAN:
                    continue                              # "I. Miasta", "II. Gminy" headings
                gmina, kind = SECTION_NAME[sec.group(1)[0]], SECTION_KIND[sec.group(1)[0]]
                gidx = len(gminas)
                gminas.append({'powiat': powiat, 'gmina': gmina, 'page': page,
                               'verified': r['verified'], 'printed': v})
                continue
            if r['method'] == 'no_numbers' and not clean_name(r['label']):
                continue                                  # wrapped heading ("czany"), stray marks
            if r['type'] == 'locality' and v and v[2] == 0 and r.get('cells') and not zero_ok(r['cells']):
                # pages OCR'd before zero_ok existed: an all-zero repair of unread cells
                v = r['values'] = [None] * len(NUMCOLS)
                r['verified'], r['method'] = False, 'zero_pop_unread'
            if (CITY.match(r['label']) and v and (v[2] or 0) >= 10000
                    and ((layout in GALICIAN and (gmina in ('II. Gminy', 'III. Obszary dworskie') or powiat is None))
                         or (layout not in GALICIAN and gmina != '(towns)'))):
                # a city county printed between two powiats ('M-to Lwów', then its
                # districts, then '13. Pow. Lwów'; Łódź p-073 'Miasto Łódź' after the
                # last gmina of Łęczyca): its own unit, not the last section
                city = CITY_PREFIX.sub('', clean_name(r['label']) or r['name'])
                powiat, gmina, kind = f"{city} (miasto)", '(towns)', 'town'
            if POW_HEAD.search(r['label']):
                m = re.search(r'Pow(?:iat)?\s*[.,]?\s*(.+)', r['label'])
                name = m.group(1).split('\n')[0].strip(' .-') if m else powiat
                # a wrapped heading ("Bohorod-") gets the running head's full name
                name = next((h for h in heads if same_powiat(h, name)), name)
                powiat, gmina = name, '(towns)'
                kind = 'town' if layout in GALICIAN else None
                if v and v[2] is not None:
                    powiat_rows.append({'powiat': powiat, 'page': page, 'verified': r['verified'], 'printed': v})
                continue
            if r['type'] == 'gmina':
                if (prev_gmina_empty and gminas and gminas[-1]['powiat'] == powiat
                        and v and v[2] is not None):
                    # "4. Gm. Kamienica" / "Żyrowicka": one gmina, numbers on its second line
                    gmina = f"{gminas[-1]['gmina']} {r['name']}".strip()
                    gminas[-1].update(gmina=gmina, verified=r['verified'], printed=v)
                    prev_gmina_empty = False
                    continue
                gmina = r['name']
                gidx = len(gminas)
                gminas.append({'powiat': powiat, 'gmina': gmina, 'page': page,
                               'verified': r['verified'], 'printed': v})
                prev_gmina_empty = not (v and v[2] is not None)
                continue
            prev_gmina_empty = False
            recs.append({'powiat': powiat, 'gmina': gmina, 'gidx': gidx if gmina != '(towns)' else None,
                         'page': page, 'row': i, 'name': clean_name(r['label']) or r['name'], 'label_ocr': r['label'],
                         # Polesie: '*' = destroyed in the war; Galicia: '*)' is a footnote
                         # (an estate counted with the gmina of the same name)
                         'kind': kind or r['kind'], 'destroyed': '*' in r['name'] and layout == 'polesie',
                         **{c: (v[j] if v else None) for j, c in enumerate(NUMCOLS)},
                         'verified': r['verified'], 'method': r['method'], 'digit_h': r.get('digit_h')})
    loc = pd.DataFrame(recs)
    loc['fix'] = ''
    ren = misread_powiats(loc, all_heads, tag)
    if ren:
        print(f'{tag}: powiat headings misread, named after the next powiat: {ren}')
        loc['powiat'] = loc.powiat.replace(ren)
        for g in gminas + powiat_rows:
            g['powiat'] = ren.get(g['powiat'], g['powiat'])
    if layout in SIZE_PARTS and loc.digit_h.notna().mean() > 0.5:
        loc = mark_parts_by_size(loc)
    else:
        loc = mark_parts(loc)
    loc = loc.drop(columns='digit_h')
    if layout in GALICIAN:
        loc = mark_city_districts(loc)
    loc, ren, gren = manual_fixes(loc, tag)
    for g in gminas + powiat_rows:
        g['powiat'] = ren.get(g['powiat'], g['powiat'])
    for g in gminas:
        g['gmina'] = gren.get((g['powiat'], g['gmina']), g['gmina'])
    out = []
    for gi, g in enumerate(gminas):
        pv = g['printed']
        sumd = lambda: (lambda s: {c: int(s[c] - pv[j]) for j, c in enumerate(NUMCOLS)
                                   if pv and pv[j] is not None and s[c] != pv[j]})(
            loc[loc.gidx == gi][NUMCOLS].fillna(0).sum())
        diffs = sumd()
        # a misread that keeps its row consistent (3 read as 8 in pop, k and one
        # religion and one nationality column) shows only against the gmina total
        for part in (('bld', 'bld_oth'), tuple(NUMCOLS[2:])):     # buildings, people
            pd_ = {c: d for c, d in diffs.items() if c in part}
            if not pd_ or not g['verified']:
                continue
            idx = reconcile(loc, gi, pd_)
            if idx is not None:
                old = {c: int(loc.at[idx, c]) for c in pd_}
                for c, d in pd_.items():
                    loc.at[idx, c] = loc.at[idx, c] - d
                loc.at[idx, 'fix'] = (loc.at[idx, 'fix'] + ' ' if loc.at[idx, 'fix'] else '') + \
                    'gmina_total: ' + json.dumps(old)
        # one locality left unread in a complete gmina whose total row is verified:
        # its numbers are the printed total minus the other localities (exact)
        sub = loc[loc.gidx == gi]
        unread = sub[sub.method.isin(['zero_pop_unread', 'unverified'])]
        complete = gi < len(gminas) - 1
        if (len(unread) == 1 and complete and g['verified'] and pv and all(x is not None for x in pv)
                and sub.drop(unread.index).verified[sub.drop(unread.index)['pop'].notna()].all()):
            rest = sub.drop(unread.index)[NUMCOLS].fillna(0).sum()
            der = {c: int(pv[j] - rest[c]) for j, c in enumerate(NUMCOLS)}
            # people columns must come out non-negative; the building columns are
            # often misread elsewhere in the gmina, so a negative one is left blank
            if min(der[c] for c in NUMCOLS[2:]) >= 0:
                idx = unread.index[0]
                for c, x in der.items():
                    loc.at[idx, c] = x if x >= 0 else np.nan
                loc.at[idx, 'method'] = 'derived_gmina_total'
                loc.at[idx, 'verified'] = True
        diffs = sumd()
        sub = loc[loc.gidx == gi]
        s = sub[NUMCOLS].fillna(0).sum()
        out.append({'powiat': g['powiat'], 'gmina': g['gmina'], 'page': g['page'],
                    'printed_verified': g['verified'], 'n_localities': len(sub),
                    'n_unread': int(sub.method.isin(['zero_pop_unread', 'unverified']).sum()),
                    'n_derived': int((sub.method == 'derived_gmina_total').sum()),
                    'printed_pop': pv[2] if pv else None, 'sum_pop': int(s['pop']),
                    'match': (not diffs) if pv and pv[2] is not None else None,
                    # people only (buildings are often misread and do not enter the maps)
                    'match_people': (not any(c in diffs for c in NUMCOLS[2:])) if pv and pv[2] is not None else None, 'fixed': int((sub.fix != '').sum()), 'diffs': json.dumps(diffs)})
    gm = pd.DataFrame(out)
    # powiat check: towns + gmina totals (as printed) = powiat total row
    pchk = []
    for pr in powiat_rows:
        key = pr['powiat'][:5].lower()
        towns = loc[(loc.gmina == '(towns)') & loc.powiat.fillna('').str.lower().str.startswith(key)]
        gs = [g for g in gminas if (g['powiat'] or '').lower().startswith(key) and g['printed']]
        tot = towns['pop'].fillna(0).sum() + sum(g['printed'][2] or 0 for g in gs)
        pchk.append({'powiat': pr['powiat'], 'printed_pop': pr['printed'][2], 'towns_plus_gminas': int(tot),
                     'n_gminas': len(gs), 'match': int(tot) == pr['printed'][2]})
    if pchk:
        print(pd.DataFrame(pchk).to_string())
    od = os.path.join(ROOT, 'data', 'processed', 'skorowidz1921')
    os.makedirs(od, exist_ok=True)
    loc.drop(columns=['gidx']).to_csv(os.path.join(od, f'{tag}_localities.csv'), index=False)
    gm.to_csv(os.path.join(od, f'{tag}_gminas.csv'), index=False)
    data = loc[loc['pop'].notna()]
    print(f'{tag}: {len(loc)} locality rows ({len(data)} with numbers, {int(data.verified.sum())} verified), '
          f'{len(gm)} groups (gminas / sections); {int((gm.match_people == True).sum()) if len(gm) else 0} '
          f'match their printed totals in every population column, '
          f'{int((gm.match == True).sum()) if len(gm) else 0} also in buildings')
    if len(gm):
        print(gm[['powiat', 'gmina', 'n_localities', 'n_unread', 'n_derived', 'fixed', 'printed_pop', 'sum_pop',
                  'match_people', 'match']].to_string())

if __name__ == '__main__':
    main()
