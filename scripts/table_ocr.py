"""OCR of ruled statistical tables from the 1931 census volumes.

Finds the table's vertical rules to fix column boundaries, splits the body
into text lines, OCRs the label column (Polish) and the numeric part of each
line, and assigns numbers to columns by position.  Returns one record per
text line: label text, r/m/k marker and a list of cell strings.
"""
import re
import numpy as np
import cv2
import os
os.environ.setdefault("OMP_THREAD_LIMIT", "1")
for _v in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ.setdefault(_v, '1')
import pytesseract
from PIL import Image
cv2.setNumThreads(1)   # callers parallelise over cells; avoid nested thread pools

def load_gray(path, target_width=2470):
    im = cv2.imread(str(path), cv2.IMREAD_GRAYSCALE)
    if im is None:
        im = np.array(Image.open(path).convert('L'))
    h, w = im.shape
    if w < target_width * 0.9:   # upscale low-res pages (Commons 1280 px)
        f = target_width / w
        im = cv2.resize(im, (int(w * f), int(h * f)), interpolation=cv2.INTER_CUBIC)
    return im

def skew_angle(gray):
    """angle (degrees) of the long horizontal rules; positive = clockwise."""
    _, b = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    h, w = b.shape
    hk = cv2.getStructuringElement(cv2.MORPH_RECT, (max(40, w // 6), 1))
    horiz = cv2.morphologyEx(b, cv2.MORPH_OPEN, hk)
    n, lab, stats, _ = cv2.connectedComponentsWithStats(horiz, 8)
    slopes, weights = [], []
    for i in range(1, n):
        x, y, cw, ch, a = stats[i]
        if cw < w * 0.4 or ch > 40:
            continue
        ys, xs = np.where(lab == i)
        k, _ = np.polyfit(xs, ys, 1)
        slopes.append(k); weights.append(cw)
    if not slopes:
        return projection_angle(b)
    return float(np.degrees(np.arctan(np.average(slopes, weights=weights))))

def projection_angle(b, span=1.5, step=0.05):
    """Fallback when no rule is long enough to measure (tilted faint rules
    break into short pieces): the rotation, in the convention of deskew(),
    that makes the row profile of ink sharpest."""
    small = cv2.resize(b, None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA)
    h, w = small.shape
    best, best_s = 0.0, -1.0
    for ang in np.arange(-span, span + 1e-9, step):
        M = cv2.getRotationMatrix2D((w / 2, h / 2), ang, 1.0)
        r = cv2.warpAffine(small, M, (w, h), flags=cv2.INTER_NEAREST, borderValue=0)
        prof = r.sum(axis=1, dtype=np.float64)
        sc = float(np.sum(np.diff(prof) ** 2))
        if sc > best_s:
            best, best_s = float(ang), sc
    return round(best, 3)

def piece_angle(gray, frac=0.15):
    """Skew from shorter rule pieces (>= frac of the width): on warped pages
    the long rules break up and skew_angle falls back to projection_angle,
    which can pin at its limit."""
    _, b = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    h, w = b.shape
    horiz = cv2.morphologyEx(b, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_RECT, (max(40, w // 10), 1)))
    n, lab, st, _ = cv2.connectedComponentsWithStats(horiz, 8)
    sl, wt = [], []
    for i in range(1, n):
        x, y, cw, ch, a = st[i]
        if cw < w * frac or ch > 40:
            continue
        ys, xs = np.where(lab[y:y + ch, x:x + cw] == i)
        sl.append(np.polyfit(xs + x, ys + y, 1)[0]); wt.append(cw)
    if not sl:
        return None
    return float(np.degrees(np.arctan(np.average(sl, weights=wt))))

def skew_candidates(gray):
    """Alternative skew angles for a page whose first reading verified badly."""
    _, b = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    h = b.shape[0]
    c = [piece_angle(gray, 0.15), piece_angle(gray, 0.1),
         projection_angle(b[int(h * .2):int(h * .9)], span=3)]
    return [round(a, 2) for a in c if a is not None]

def rotate(gray, ang):
    if abs(ang) < 0.02:
        return gray
    h, w = gray.shape
    M = cv2.getRotationMatrix2D((w / 2, h / 2), ang, 1.0)
    return cv2.warpAffine(gray, M, (w, h), flags=cv2.INTER_CUBIC, borderValue=255)

def deskew(gray):
    ang = skew_angle(gray)
    if abs(ang) < 0.02:
        return gray, ang
    h, w = gray.shape
    M = cv2.getRotationMatrix2D((w / 2, h / 2), ang, 1.0)
    return cv2.warpAffine(gray, M, (w, h), flags=cv2.INTER_CUBIC, borderValue=255), ang

def shear_slope(gray):
    """dx/dy of the long vertical rules (bound-volume scans are often sheared:
    the verticals lean even after the horizontals are levelled)."""
    d = (gray < 200).astype(np.uint8) * 255
    h, w = gray.shape
    v = cv2.morphologyEx(d, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_RECT, (1, 60)))
    n, lab, st, _ = cv2.connectedComponentsWithStats(v)
    ks, ws = [], []
    for i in range(1, n):
        x, y, cw, ch, a = st[i]
        if ch < h * 0.15 or x < 15 or x + cw > w - 15:
            continue
        ys, xs = np.where(lab[y:y + ch, x:x + cw] == i)
        k = np.polyfit(ys + y, xs + x, 1)[0]
        if abs(k) < 0.02:
            ks.append(k); ws.append(ch)
    if len(ks) < 3:
        return 0.0
    return float(np.median(ks))

def deshear(gray):
    k = shear_slope(gray)
    if abs(k) < 0.0015:
        return gray, k
    h, w = gray.shape
    M = np.float32([[1, -k, k * h / 2], [0, 1, 0]])
    return cv2.warpAffine(gray, M, (w, h), flags=cv2.INTER_CUBIC, borderValue=255), k

def binarize(gray):
    _, b = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    return b

def find_lines(b):
    h, w = b.shape
    vk = cv2.getStructuringElement(cv2.MORPH_RECT, (1, max(25, h // 60)))
    vert = cv2.morphologyEx(b, cv2.MORPH_OPEN, vk)
    hk = cv2.getStructuringElement(cv2.MORPH_RECT, (max(40, w // 4), 1))
    horiz = cv2.morphologyEx(b, cv2.MORPH_OPEN, hk)
    return vert, horiz

def header_bottom(horiz, gray=None):
    """y of the rule under the column headings: the lowest long horizontal rule
    in the upper 45% of the page.  Long = >35% of the width, measured on a grey
    threshold too, since thin rules on grey scans break up after Otsu."""
    h, w = horiz.shape
    frac = horiz.sum(axis=1) / 255 / w
    if gray is not None:
        d = (gray < 200).astype(np.uint8) * 255
        hz = cv2.morphologyEx(d, cv2.MORPH_OPEN,
                              cv2.getStructuringElement(cv2.MORPH_RECT, (w // 6, 1)))
        frac = np.maximum(frac, hz.sum(axis=1) / 255 / w)
    rows = np.where(frac > 0.35)[0]
    rows = rows[(rows < h * 0.45) & (rows > 20)]
    return int(rows.max()) if len(rows) else int(h * 0.25)

def table_top(horiz, hb):
    h, w = horiz.shape
    rows = np.where(horiz.sum(axis=1) / 255 > w * 0.55)[0]
    rows = rows[rows < hb - 20]
    return int(rows.min()) if len(rows) else 0

def column_rules(gray, y0, y1, thr=215):
    """x positions of (thin, often grey) vertical rules within band y0..y1."""
    band = (gray[y0:y1] < thr).astype(np.uint8) * 255
    band = cv2.dilate(band, np.ones((1, 2), np.uint8))
    op = cv2.morphologyEx(band, cv2.MORPH_OPEN,
                          cv2.getStructuringElement(cv2.MORPH_RECT, (1, 50)))
    prof = (op > 0).sum(axis=0)
    xs = np.where(prof > band.shape[0] * 0.5)[0]
    groups = []
    for x in xs:
        if groups and x - groups[-1][-1] <= 6:
            groups[-1].append(x)
        else:
            groups.append([x])
    w = gray.shape[1]
    xs = [int(np.mean(g)) for g in groups]
    xs = [x for x in xs if 40 < x < w - 15]
    merged = []
    for x in xs:                      # merge double rules
        if merged and x - merged[-1] < 25:
            merged[-1] = (merged[-1] + x) // 2
        else:
            merged.append(x)
    while len(merged) > 2 and merged[-1] - merged[-2] < 60:   # scan edge
        merged.pop()
    while len(merged) > 2 and merged[1] - merged[0] < 60:
        merged.pop(0)
    return merged

def gap_profile(gray, horiz, hb, thr=225, y0=None, y1=None):
    """Fraction of blank (inter-block) rows that are dark at each x.

    In rows without text the only ink is the column rules, so even dashed or
    faint rules give a clear peak while digits contribute nothing.
    """
    h, w = gray.shape
    y0 = hb + 15 if y0 is None else y0
    y1 = h - 40 if y1 is None else y1
    g = gray[y0:y1]
    # ink relative to the local background (horizontal max filter), so that a
    # slowly darkening page edge or gutter shadow does not count as ink
    bg = cv2.dilate(g, np.ones((1, 41), np.uint8))
    d = (g < thr) & (bg.astype(np.int16) - g > 18)
    hz = cv2.dilate((horiz[y0:y1] > 0).astype(np.uint8), np.ones((5, 1), np.uint8)).astype(bool)
    d &= ~hz
    cnt = d.sum(axis=1)
    gap = cnt <= max(np.percentile(cnt, 25), 5)
    P = d[gap].mean(axis=0) if gap.any() else np.zeros(w)
    return np.convolve(P, np.ones(5) / 5, mode='same')

def _peaks(P, lo):
    xs = np.where(P > lo)[0]
    groups = []
    for x in xs:
        if groups and x - groups[-1][-1] <= 4:
            groups[-1].append(x)
        else:
            groups.append([x])
    pk = [(int(np.average(g, weights=P[g])), float(P[g].max())) for g in groups]
    merged = []
    for x, v in pk:                       # double rules / ragged strokes
        if merged and x - merged[-1][0] < 25:
            if v > merged[-1][1]:
                merged[-1] = (x, v)
        else:
            merged.append((x, v))
    return merged

def fit_grid(pk, K, w):
    """Choose the K+1 numeric-column rules from candidate peaks [(x, strength)].

    Dynamic programme over the peaks, left to right: maximise the summed
    strength of the chosen peaks, with a soft penalty for column widths that
    differ from the typical width W (columns legitimately vary: the total
    and Polish columns are wider, "other" narrower), and hard limits
    0.72-1.75 W.  A gap of about 2 W may hold one interpolated rule (a faint
    rule that left no peak), and the outermost rule may be extrapolated, both
    at a cost.  Weak bleed-through peaks lose to the real rules, and the wide
    label column can never be taken for a numeric one."""
    if len(pk) < 4:
        return None
    xs = np.array([x for x, _ in pk], float)
    vs = np.array([v for _, v in pk], float)
    vn = vs / vs.max()
    st = xs[vn >= 0.25]
    gaps = np.diff(st)
    gaps = gaps[(gaps >= 0.03 * w) & (gaps <= 0.08 * w)]
    if len(gaps) < 3:
        return None
    W = float(np.median(gaps))
    n, NEG = len(xs), -1e9
    S = np.full((K + 1, n), NEG)
    B = np.full((K + 1, n, 2), -1, int)
    S[0] = vn
    for j in range(1, K + 1):
        for i in range(n):
            for i2 in range(i):
                g = xs[i] - xs[i2]
                if 0.72 * W <= g <= 1.75 * W and S[j - 1, i2] > NEG:
                    c = S[j - 1, i2] + vn[i] - abs(np.log(g / W))
                    if c > S[j, i]:
                        S[j, i], B[j, i] = c, (i2, 0)
                elif j >= 2 and 1.75 * W < g <= 2.6 * W and S[j - 2, i2] > NEG:
                    c = S[j - 2, i2] + vn[i] - 0.5 - abs(np.log(g / (2 * W)))
                    if c > S[j, i]:
                        S[j, i], B[j, i] = c, (i2, 1)
    def trace(j, i):
        out = [xs[i]]
        while j > 0:
            i2, virt = B[j, i]
            if virt:
                out.append((xs[i] + xs[i2]) / 2)
                j -= 2
            else:
                j -= 1
            out.append(xs[i2])
            i = i2
        return out[::-1]
    opts = []
    if S[K].max() > NEG:
        opts.append((S[K].max(), trace(K, int(S[K].argmax()))))
    if S[K - 1].max() > NEG:                  # right border extrapolated
        i = int(S[K - 1].argmax())
        r = trace(K - 1, i)
        if r[-1] + W < w - 5:
            opts.append((S[K - 1, i] - 0.6, r + [r[-1] + W]))
        # left (total) rule extrapolated
        if r[0] - W > 0:
            opts.append((S[K - 1, i] - 0.6, [r[0] - W] + r))
    if not opts:
        return None
    rules = [int(round(x)) for x in max(opts, key=lambda t: t[0])[1]]
    left = [(v, int(x)) for x, v in zip(xs, vs) if rules[0] - x >= 2.5 * W]
    head = max(left)[1] if left else max(0, int(rules[0] - 3.9 * W))
    return [head] + rules

def robust_rules(gray, horiz, hb, data_y1=None, y0=None, y1=None, ncols=None):
    """Column rules from the blank-row profile, with regular-spacing gap fill.

    The table's outer edges are taken from the header rule when the print has
    no left/right border.
    """
    h, w = gray.shape
    P = gap_profile(gray, horiz, hb, y0=y0, y1=y1)
    band = horiz[max(0, hb - 4):hb + 5]
    cols = np.where(band.max(axis=0) > 0)[0]
    xmin, xmax = (int(cols.min()), int(cols.max())) if len(cols) else (0, w - 1)
    def width(x, v):                     # scan edges / gutter shadows are wide bands
        lo = hi = x
        while lo > 0 and P[lo - 1] > 0.5 * v: lo -= 1
        while hi < len(P) - 1 and P[hi + 1] > 0.5 * v: hi += 1
        return hi - lo + 1
    pk = [(x, v) for x, v in _peaks(P, 0.06)
          if 30 < x < w - 30 and width(x, v) <= 25]
    if ncols:
        r = fit_grid(pk, ncols, w)
        if r is not None:
            return r
    if len(pk) < 4:
        return [x for x, _ in pk]
    top = sorted(v for _, v in pk)[-14:]
    strong_thr = max(0.12, 0.65 * float(np.median(top)))
    rules = [x for x, v in pk if v >= strong_thr]
    weak = [x for x, v in pk if v < strong_thr]
    if len(rules) < 4:
        return rules
    typ = float(np.median(np.diff(rules)))
    # the label (Powiaty) column is the first very wide gap
    lab = next((i for i, d in enumerate(np.diff(rules)) if d > 2.8 * typ), None)
    if lab is None or lab > 2:
        num = rules
        left = xmin if rules[0] - xmin > 2.8 * typ else max(0, rules[0] - 480)
        head = [left]
    else:
        num = rules[lab + 1:]
        head = [rules[lab]]
    typ = float(np.median(np.diff(num)))
    out = [num[0]]
    for a, b in zip(num[:-1], num[1:]):
        n = int(round((b - a) / typ))
        if n >= 2 and abs((b - a) - n * typ) < 0.12 * typ * n:
            for k in range(1, n):
                x = a + k * (b - a) / n
                near = [v for v in weak if abs(v - x) < 0.15 * typ]
                out.append(int(near[0]) if near else int(round(x)))
        out.append(b)
    if xmax - out[-1] > 0.6 * typ:      # faint / missing right border
        out.append(min(w - 1, xmax))
    # drop outer "columns" that hold no text (scan edge / page border)
    dk = (gray[(hb + 15 if y0 is None else y0):(h - 40 if y1 is None else y1)] < 160).astype(np.uint8)
    vlines = cv2.morphologyEx(dk, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_RECT, (1, 40)))
    ink = (dk - cv2.dilate(vlines, np.ones((1, 7), np.uint8)).clip(0, 1)) > 0   # text, not edges/rules
    def col_ink(a, b):
        return float(ink[:, a + 6:b - 6].mean()) if b - a > 14 else 0.0  # noqa
    inks = [col_ink(a, b) for a, b in zip(out[:-1], out[1:])]
    med = float(np.median(inks)) if inks else 0.0
    while len(out) > 3 and inks and inks[-1] < 0.25 * med:
        out.pop(); inks.pop()
    while len(out) > 3 and inks and inks[0] < 0.25 * med:
        out.pop(0); inks.pop(0)
    return head + out

def band_rules(gray, horiz, hb, band_h=550, ncols=None):
    """Column rules per horizontal band, for scans whose rules curve.

    Returns (ys, X): band centre y's and an array X[band, rule] of x positions.
    Each band is detected on its own; the most common rule count defines the
    template, and bands that disagree are matched to it rule by rule
    (falling back to interpolation between neighbouring bands).
    """
    h, w = gray.shape
    y0, y1 = hb + 15, h - 40
    n = max(1, int(round((y1 - y0) / band_h)))
    edges = np.linspace(y0, y1, n + 1).astype(int)
    per = []
    for a, b_ in zip(edges[:-1], edges[1:]):
        try:
            r = robust_rules(gray, horiz, hb, y0=a, y1=b_, ncols=ncols)
        except Exception:
            r = []
        P = gap_profile(gray, horiz, hb, y0=a, y1=b_)
        per.append(((a + b_) // 2, r, P))
    glob = robust_rules(gray, horiz, hb, ncols=ncols)
    counts = [len(r) for _, r, _ in per if len(r) >= 4]
    if not counts:
        return np.array([(y0 + y1) / 2]), np.array([glob], float), glob
    L = max(set(counts), key=lambda c: (counts.count(c), c))
    good = [i for i, (_, r, _) in enumerate(per) if len(r) == L]
    if len(glob) == L:
        tmpl = np.array(glob, float)
    else:
        tmpl = np.median(np.array([per[i][1] for i in good], float), axis=0)
    gaps = np.diff(tmpl)
    win = max(12, min(45, 0.35 * gaps[1:].min() if len(gaps) > 1 else 45))
    X = np.full((len(per), L), np.nan)
    gmed = float(np.median(gaps[1:])) if len(gaps) > 1 else 100.0
    for bi, (yc, r, P) in enumerate(per):
        if len(r) == L:
            dev = np.abs(np.array(r[1:], float) - tmpl[1:])
            # accept the band's own grid only if it is the same grid (a band
            # below the table or full of text can fit a different one)
            if np.median(dev) <= max(30, 0.25 * gmed) and dev.max() <= 0.6 * gmed:
                X[bi] = r
                continue
        for j, x in enumerate(tmpl):
            a, b_ = int(max(0, x - win)), int(min(w, x + win + 1))
            k = a + int(np.argmax(P[a:b_]))
            if P[k] >= 0.25:
                X[bi, j] = k
    ys = np.array([yc for yc, _, _ in per], float)
    for j in range(L):                     # fill and smooth along y
        col = X[:, j]
        ok = ~np.isnan(col)
        if ok.sum() == 0:
            X[:, j] = tmpl[j]
        elif ok.sum() < len(col):
            X[:, j] = np.interp(ys, ys[ok], col[ok])
    if len(per) >= 3:
        Xs = X.copy()
        for bi in range(len(per)):
            lo, hi = max(0, bi - 1), min(len(per), bi + 2)
            Xs[bi] = np.median(X[lo:hi], axis=0)
        X = Xs
    return ys, X, [int(v) for v in tmpl]

def rules_at(ys, X, y):
    return [int(round(np.interp(y, ys, X[:, j]))) for j in range(X.shape[1])]

def text_lines(b, vert, horiz, y0, rules, min_h=12, local=None, line_h=None):
    clean = cv2.subtract(b, cv2.dilate(vert, np.ones((3, 3), np.uint8)))
    clean = cv2.subtract(clean, cv2.dilate(horiz, np.ones((3, 3), np.uint8)))
    seg = clean.copy()
    h = b.shape[0]
    step = 40
    for ya in range(0, h, step):
        rr = local(ya + step // 2) if local else rules
        for x in rr:
            clean[ya:ya + step, max(0, x - 2):x + 3] = 0   # light blanking: keeps digits that touch rules
            seg[ya:ya + step, max(0, x - 6):x + 7] = 0     # heavy blanking: only for finding text lines
    region = seg[y0:, rules[0]:rules[-1]]
    prof = (region > 0).sum(axis=1)
    on = prof > 4
    lines, start = [], None
    for i, v in enumerate(on):
        if v and start is None: start = i
        if not v and start is not None:
            if i - start >= min_h: lines.append((y0 + start, y0 + i))
            start = None
    if start is not None and len(on) - start >= min_h: lines.append((y0 + start, y0 + len(on)))
    return clean, split_tall(lines, prof, y0, line_h)

def split_tall(lines, prof, y0, line_h=None):
    """Split segments that hold two or more text lines (touching rows) at the
    deepest valleys of the ink profile."""
    if len(lines) < 5:
        return lines
    hs = np.array([b - a for a, b in lines])
    med = float(np.median(hs))
    if line_h:
        # (lo, hi, default): the line height is taken from single lines only,
        # so a page where most lines touch is still split
        single = hs[(hs >= line_h[0]) & (hs <= line_h[1])]
        med = float(np.median(single)) if len(single) >= max(3, len(hs) / 2) else line_h[2]
    sm = np.convolve(prof, np.ones(3) / 3, mode='same')
    out = []
    def cut(a, b, k):
        cuts = []
        for i in range(1, k):
            c = a + (b - a) * i / k
            lo, hi = int(c - 0.3 * med) - y0, int(c + 0.3 * med) - y0
            lo, hi = max(lo, a - y0 + 3), min(hi, b - y0 - 3)
            if hi <= lo:
                continue
            cuts.append(y0 + lo + int(np.argmin(sm[lo:hi])))
        return [a] + cuts + [b]
    for a, b in lines:
        k = int(round((b - a) / med))
        if (b - a) < 1.6 * med or k < 2:
            out.append((a, b)); continue
        if line_h:
            # of the two nearest numbers of lines, the split whose cuts fall
            # in the emptiest valleys and give the most even heights
            best = None
            for kk in {max(2, int(np.floor((b - a) / med))), max(2, int(np.ceil((b - a) / med)))}:
                ys = cut(a, b, kk)
                hgt = np.diff(ys)
                cost = (sum(sm[y - y0] for y in ys[1:-1]) / max(sm.max(), 1)
                        + float(np.abs(hgt - med).sum()) / med)
                if best is None or cost < best[0]:
                    best = (cost, ys)
            ys = best[1]
        else:
            ys = cut(a, b, k)
        out += [(p, q) for p, q in zip(ys[:-1], ys[1:]) if q - p >= 8]
    return out

NUM_CFG = '--psm 7 -c tessedit_char_whitelist=0123456789'

def denoise(crop, min_area=12):
    """drop specks and thin vertical slivers left over from rules."""
    n, lab, stats, _ = cv2.connectedComponentsWithStats((crop > 0).astype(np.uint8), 8)
    out = np.zeros_like(crop)
    for i in range(1, n):
        x, y, w, h, a = stats[i]
        if a < min_area or (w <= 3 and h > 15):
            continue
        out[lab == i] = 255
    return out

try:
    import tess_capi as _CAPI          # in-process engine: same text, ~25x faster
    INPROCESS = os.environ.get('OCR_INPROCESS', '1') == '1' and _CAPI.available()
except ImportError:
    _CAPI, INPROCESS = None, False

def safe_ocr(img, **kw):
    if INPROCESS:
        t = _CAPI.image_to_string(img, **kw)
        if t is not None:
            return t                   # None: tiny image or engine failure -> CLI below
    try:
        return pytesseract.image_to_string(img, **kw)
    except pytesseract.TesseractError:
        try:
            big = cv2.resize(img, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)
            return pytesseract.image_to_string(big, **kw)
        except pytesseract.TesseractError:
            return '?'


def ocr_cells(clean, ya, yb, rules, first_num_col):
    """OCR each numeric cell between consecutive rules separately."""
    cells = []
    pad = 4
    for i in range(first_num_col, len(rules) - 1):
        xa, xb = rules[i] + 3, rules[i + 1] - 2
        crop = denoise(clean[max(0, ya - pad):yb + pad, xa:xb])
        ink = (crop > 0).sum()
        if ink < 25:
            cells.append(''); continue
        # dash = mostly one horizontal stroke
        ys, xs_ = np.where(crop > 0)
        if ys.max() - ys.min() < 7 and xs_.max() - xs_.min() > 12:
            cells.append('-'); continue
        img = 255 - crop
        img = cv2.copyMakeBorder(img, 12, 12, 12, 12, cv2.BORDER_CONSTANT, value=255)
        txt = safe_ocr(img, config=NUM_CFG).strip()
        cells.append(re.sub(r'\D', '', txt))
    return cells

def ocr_marker(clean, ya, yb, x1):
    crop = denoise(clean[max(0, ya - 3):yb + 3, max(0, x1 - 60):x1])
    cols = np.where(crop.max(axis=0) > 0)[0]
    if len(cols) == 0:
        return ''
    crop = crop[:, cols.min():cols.max() + 1]
    img = cv2.copyMakeBorder(255 - crop, 15, 15, 15, 15, cv2.BORDER_CONSTANT, value=255)
    t = safe_ocr(img, config='--psm 10 -c tessedit_char_whitelist=rmkRMK').strip().lower()
    return t[:1]

def ocr_label(clean, ya, yb, x0, x1):
    crop = 255 - denoise(clean[max(0, ya - 3):yb + 3, x0:x1])
    crop = cv2.copyMakeBorder(crop, 10, 10, 10, 10, cv2.BORDER_CONSTANT, value=255)
    return safe_ocr(crop, lang='pol', config='--psm 7').strip()

def extract(path, debug=False, keep_images=False, ncols=None):
    gray = load_gray(path)
    gray, ang = deskew(gray)
    gray, shear = deshear(gray)
    b = binarize(gray)
    vert, horiz = find_lines(b)
    hb = header_bottom(horiz, gray)
    tt = table_top(horiz, hb)
    ys, X, rules = band_rules(gray, horiz, hb, ncols=ncols)
    if len(rules) < 4:
        raise ValueError(f'only {len(rules)} column rules found')
    local = lambda y: rules_at(ys, X, y)
    clean, lines = text_lines(b, vert, horiz, hb + 8, rules, local=local)
    from concurrent.futures import ThreadPoolExecutor
    def work(line):
        ya, yb = line
        rr = local((ya + yb) / 2)
        return {'y': ya, 'yb': yb, 'rules': rr,
                'label': ocr_label(clean, ya, yb, rr[0] + 2, rr[1] - 2),
                'marker': ocr_marker(clean, ya, yb, rr[1] - 4),
                'cells': ocr_cells(clean, ya, yb, rr, 1)}
    with ThreadPoolExecutor(max_workers=4) as ex:
        out = list(ex.map(work, lines))
    res = {'rules': rules, 'header_bottom': hb, 'skew': ang, 'shear': shear, 'rows': out,
           'band_ys': ys.tolist(), 'band_rules': X.round().astype(int).tolist()}
    if keep_images:
        res['gray'] = gray; res['clean'] = clean
    return res
