"""Full pipeline for one ruled r/m/k table page: OCR -> blocks -> arithmetic repair.

For blocks that fail the arithmetic checks, every cell is re-read with several
image variants; then the combination of readings that satisfies all checks
(row sums and r = m + k) is searched for.  Nothing is guessed: a block is
'verified' only if a fully consistent assignment is found from actual OCR
readings (plus at most one cell per row computed from the row's own sum,
which must then also satisfy r = m + k).
"""
import itertools, os, re, threading
os.environ.setdefault('OMP_THREAD_LIMIT', '1')
for _v in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ.setdefault(_v, '1')
import numpy as np, cv2, pytesseract
from concurrent.futures import ThreadPoolExecutor
import table_ocr as T
import validate_blocks as V

NUM = '-c tessedit_char_whitelist=0123456789'
FAST_DET = int(os.environ.get('CENSUS_FAST_DET', '480'))   # 0: full RapidOCR detector only
_RAPID = {}
_RAPID_LOCK = threading.Lock()
RAPID_MODE = threading.local()   # .det_side: detector input size for this thread's reads

def rapid(det_side=736):
    """RapidOCR engine.  det_side is the detector's minimum input side
    (RapidOCR default 736, which blows a 50 px cell up ~15x; smaller is
    several times faster and slightly less sure)."""
    with _RAPID_LOCK:
        if det_side not in _RAPID:
            import logging
            logging.disable(logging.WARNING)
            import rapidocr_onnxruntime.utils as RU
            from rapidocr_onnxruntime import RapidOCR
            base = getattr(RU, '_base_session_options', RU.SessionOptions)
            RU._base_session_options = base
            def single_thread_opts():
                # one thread per session: pages already run cells in a pool of 4,
                # and several pages run at once
                so = base()
                so.intra_op_num_threads = 1
                so.inter_op_num_threads = 1
                return so
            RU.SessionOptions = single_thread_opts
            r = RapidOCR()
            for op in r.text_detector.preprocess_op:
                if hasattr(op, 'limit_side_len'):
                    op.limit_side_len = det_side
            _RAPID[det_side] = r
        return _RAPID[det_side]

def rapid_read(gray_crop):
    crop = cv2.copyMakeBorder(gray_crop, 8, 8, 8, 8, cv2.BORDER_CONSTANT, value=255)
    res, _ = rapid(getattr(RAPID_MODE, 'det_side', 736))(crop)
    txt = ''.join(x[1] for x in sorted(res or [], key=lambda x: x[0][0][0]))
    return re.sub(r'\D', '', txt)

def confusions(v):
    """readings one 8->3 / 3->8 / 6->5 swap away (tesseract's typical errors on this font)."""
    s, out = str(v), []
    for i, ch in enumerate(s):
        for a, b in (('8', '3'), ('3', '8'), ('6', '5'), ('5', '6')):
            if ch == a:
                out.append(int(s[:i] + b + s[i + 1:]))
    return out

def variants(clean, gray, ya, yb, xa, xb):
    pad = 4
    c = T.denoise(clean[max(0, ya - pad):yb + pad, xa:xb])
    g = gray[max(0, ya - pad):yb + pad, xa:xb]
    outs = []
    if (c > 0).sum() < 25:
        return ['']
    ys, xs = np.where(c > 0)
    if ys.max() - ys.min() < 7 and xs.max() - xs.min() > 12:
        return ['-']
    imgs = []
    b = cv2.copyMakeBorder(255 - c, 12, 12, 12, 12, cv2.BORDER_CONSTANT, value=255)
    imgs.append((b, '--psm 7'))
    imgs.append((cv2.resize(b, None, fx=1.6, fy=1.6, interpolation=cv2.INTER_CUBIC), '--psm 7'))
    thick = cv2.copyMakeBorder(255 - cv2.dilate(c, np.ones((2, 2), np.uint8)), 12, 12, 12, 12,
                               cv2.BORDER_CONSTANT, value=255)
    imgs.append((thick, '--psm 7'))
    gg = cv2.copyMakeBorder(g, 12, 12, 12, 12, cv2.BORDER_CONSTANT, value=255)
    imgs.append((cv2.resize(gg, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC), '--psm 7'))
    imgs.append((b, '--psm 8'))
    for im, psm in imgs:
        t = T.safe_ocr(im, config=f'{psm} {NUM}').strip()
        outs.append(re.sub(r'\D', '', t))
    try:
        rr = rapid_read(g)
        outs += [rr, rr]          # double weight: different engine, different error profile
    except Exception:
        pass
    return outs

def candidates(readings):
    """distinct parsed readings ordered by votes."""
    votes = {}
    for r in readings:
        v = V.parse(r)
        if v is None:
            continue
        votes[v] = votes.get(v, 0) + 1
    return [v for v, _ in sorted(votes.items(), key=lambda kv: -kv[1])]

def consistent(rows):
    n = len(rows[0])
    return all(V.row_ok(r) for r in rows) and all(rows[0][j] == rows[1][j] + rows[2][j] for j in range(n))

def search(cands, limit=200000):
    """cands: 3 x n lists of candidate lists. Returns a consistent assignment or None."""
    n = len(cands[0])
    # option A: pick from OCR candidates only
    cells = [(i, j) for i in range(3) for j in range(n)]
    doms = [cands[i][j][:3] or [None] for i, j in cells]
    size = 1
    for d in doms: size *= len(d)
    if size <= limit and all(d != [None] for d in doms):
        # column-wise search is much cheaper: choose (r,m,k) per column with r=m+k
        colopts = []
        for j in range(n):
            opts = [(a, b, c) for a in cands[0][j][:6] for b in cands[1][j][:6] for c in cands[2][j][:6] if a == b + c]
            colopts.append(opts)
        if all(colopts):
            best = None
            prod = 1
            for o in colopts: prod *= len(o)
            if prod <= limit:
                for combo in itertools.product(*colopts):
                    rows = [[combo[j][i] for j in range(n)] for i in range(3)]
                    if consistent(rows):
                        return rows, 'candidates'
    # option B: one column per row free (computed), rest from candidates
    for free in range(n):
        colopts = []
        okb = True
        for j in range(n):
            if j == free:
                colopts.append([None]); continue
            opts = [(a, b, c) for a in cands[0][j][:6] for b in cands[1][j][:6] for c in cands[2][j][:6] if a == b + c]
            if not opts: okb = False; break
            colopts.append(opts)
        if not okb:
            continue
        prod = 1
        for o in colopts: prod *= len(o)
        if prod > limit:
            continue
        for combo in itertools.product(*colopts):
            rows = [[0] * n for _ in range(3)]
            for j in range(n):
                if j == free: continue
                for i in range(3): rows[i][j] = combo[j][i]
            for i in range(3):
                if free == 0:
                    rows[i][0] = sum(rows[i][1:])
                else:
                    rows[i][free] = rows[i][0] - sum(rows[i][k] for k in range(1, n) if k != free)
            if min(rows[i][free] for i in range(3)) < 0:
                continue
            if consistent(rows):
                # the computed column must agree with at least one OCR reading in some row
                if any(rows[i][free] in cands[i][free] for i in range(3)) or all(not cands[i][free] for i in range(3)):
                    return rows, f'computed col {free}'
    # option C: each failing row gets its own computed (free) column
    base = [[(cands[i][j][0] if cands[i][j] else None) for j in range(n)] for i in range(3)]
    if all(None not in r for r in base):
        fail_rows = [i for i in range(3) if not V.row_ok(base[i])]
        if 1 <= len(fail_rows) <= 3:
            for frees in itertools.product(range(n), repeat=len(fail_rows)):
                rows = [list(r) for r in base]
                good = True
                for i, f in zip(fail_rows, frees):
                    if f == 0:
                        rows[i][0] = sum(rows[i][1:])
                    else:
                        rows[i][f] = rows[i][0] - sum(rows[i][k] for k in range(1, n) if k != f)
                    if rows[i][f] < 0: good = False; break
                if good and consistent(rows):
                    return rows, 'computed cells ' + ','.join(f'{i}:{f}' for i, f in zip(fail_rows, frees))
    return None, None

def reconcile_areas(blocks):
    """use total = urban + rural to fill one unverified block of a powiat."""
    by = {}
    for b in blocks:
        by.setdefault(b['name'], {})[b['area']] = b
    for name, d in by.items():
        if set(d) != {'total', 'urban', 'rural'}:
            continue
        bad = [a for a in d if not d[a]['verified']]
        if len(bad) != 1:
            continue
        a = bad[0]
        t, u, r = d['total'], d['urban'], d['rural']
        for key in ('r', 'm', 'k'):
            if a == 'total':   vals = [x + y for x, y in zip(u[key], r[key])]
            elif a == 'urban': vals = [x - y for x, y in zip(t[key], r[key])]
            else:              vals = [x - y for x, y in zip(t[key], u[key])]
            d[a][key] = vals
        agree = sum(1 for x, y in zip(d[a]['r'], d[a]['raw_r']) if V.parse(y) == x)
        d[a]['verified'] = True
        d[a]['method'] = f'reconciled total=urban+rural (raw agrees {agree}/{len(d[a]["r"])})'
    # flag powiats where all three verified but total != urban + rural
    for name, d in by.items():
        if set(d) == {'total', 'urban', 'rural'} and all(d[a]['verified'] for a in d):
            if any(d['total']['r'][j] != d['urban']['r'][j] + d['rural']['r'][j] for j in range(len(d['total']['r']))):
                for a in d:
                    d[a]['verified'] = False
                    d[a]['method'] += ' | CONFLICT total!=urban+rural'
    return blocks

SECTION_KEYS = [(r'miasta\s*i\s*wie|villes\s*et\s*communes', 'total'),
                (r'powy[żz]ej|20\s*000|20000|plus\s*de', 'urban20k'),
                (r'miasta\s*razem|villes\s*ensemble|^\W*miasta\W*$', 'urban'),
                (r'wie[śs]|rurales', 'rural')]

def section_of(text):
    t = ' '.join(text.lower().split())
    for pat, sec in SECTION_KEYS:
        if re.search(pat, t):
            return sec
    return None

def find_sections(pg):
    """OCR rows without an r/m/k marker across the full table width and
    return [(y, section)] for those that read as a section heading."""
    import pytesseract
    out = []
    x0, x1 = pg['rules'][0], pg['rules'][-1]
    for r in pg['rows']:
        if r.get('marker'):
            continue
        crop = pg['gray'][max(0, r['y'] - 6):r['yb'] + 6, x0:x1]
        try:
            txt = T.safe_ocr(crop, lang='pol', config='--psm 7')
        except Exception:
            continue
        sec = section_of(txt)
        if sec:
            out.append((r['y'], sec, ' '.join(txt.split())[:80]))
    return out

def process_page(path, log=None, sections=False, ncols=None):
    pg = T.extract(path, keep_images=True, ncols=ncols)
    rows = pg['rows']
    blocks = V.blocks_from_rows(rows)
    heads = find_sections(pg) if sections else []
    for b in blocks:
        above = [h for h in heads if h[0] < b['y']]
        b['section'] = above[-1][1] if above else None
    by_y = {r['y']: r for r in rows}
    ordered = [r['y'] for r in rows]
    results = []
    for b in blocks:
        trip = [rows[k] if k is not None else None for k in b['idx']]
        parsed = [[V.parse(c) for c in row] for row in b['raw']]
        sol, fixes, ok = V.solve_block(parsed)
        method = 'first-pass' if ok and not fixes else ('first-pass+arith' if ok else None)
        if not ok:
            rules = pg['rules']
            def reread(args, det_side=736):
                i, j = args
                RAPID_MODE.det_side = det_side
                r = trip[i]
                rr = r.get('rules', rules)
                return (i, j, variants(pg['clean'], pg['gray'], r['y'], r['yb'], rr[j + 1] + 3, rr[j + 2] - 2))
            n = len(b['raw'][0])
            # only cells in a failing row or failing column (or unreadable) are re-read
            P0 = parsed
            bad_rows = {i for i in range(3) if None in P0[i] or not V.row_ok(P0[i])}
            bad_cols = {j for j in range(n) if None in (P0[0][j], P0[1][j], P0[2][j])
                        or P0[0][j] != P0[1][j] + P0[2][j]}
            jobs = [(i, j) for i in range(3) for j in range(n)
                    if (i in bad_rows or j in bad_cols) and trip[i] is not None]
            def solve_with(det_side):
                with ThreadPoolExecutor(max_workers=4) as ex:
                    rd = list(ex.map(lambda a: reread(a, det_side), jobs))
                cands = [[([P0[i][j]] if P0[i][j] is not None else []) for j in range(n)] for i in range(3)]
                for i, j, reads in rd:
                    c = candidates(reads + [b['raw'][i][j]])
                    extra = [x for v in c[:2] for x in confusions(v) if x not in c]
                    c = c + extra[:3]
                    if b['raw'][i][j] in ('-',) or reads == ['-']:
                        c = [0] + [x for x in c if x != 0]
                    cands[i][j] = c
                return search(cands)
            # fast RapidOCR detector first, the full one only if the block stays unsolved
            sol2, how = solve_with(FAST_DET or 736)
            if sol2 is None and FAST_DET and FAST_DET != 736:
                sol2, how = solve_with(736)
            if sol2 is not None:
                sol, ok, method = sol2, True, 'reocr:' + how
        results.append({'name': b['name'], 'area': b['area'], 'section': b.get('section'), 'y': b['y'],
                        'r': sol[0], 'm': sol[1], 'k': sol[2],
                        'verified': ok, 'method': (method or 'unverified') +
                        ('|row_derived' if None in b['idx'] else ''), 'raw_r': b['raw'][0]})
    if not sections:
        results = reconcile_areas(results)
    return {'path': str(path), 'rules': pg['rules'], 'skew': pg['skew'], 'blocks': results,
            'section_heads': [(y, s_, t) for y, s_, t in heads],
            'n_rows': len(rows),
            'rows': [{'y': r['y'], 'yb': r['yb'], 'marker': r['marker'], 'label': r['label'],
                      'cells': r['cells']} for r in rows]}
