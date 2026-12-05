"""Type size of each gazetteer row's figures (Poznań, Pomorze).

In t. X and XI a commune ("1. Aleksandrowo") is printed in large type and its
parts ("Białebłota, wieś", "Czajki, osada") in small type, indented, under it.
The commune row is the sum of its parts.  OCR loses or garbles the entry
numbers that tell the two apart ("7% Dobrcz", "pp Dąbrówczyn"), and the
parts' figures rarely add up exactly once read, so the assembler needs
another signal: the height of the digits in the row's number cells (on
p-022 of t. X: 22-26 px for communes, 17-21 px for parts).  Row bands are
cut from the number columns, so the digits always lie in their own band
(the name column can be half a line off on a tilted scan).

Heights go to a cache, data/interim/skorowidz1921/<tag>/digits/<page>.json,
not into the page files, which the OCR lanes may be rewriting.  A cached page
whose row bands changed (re-read at another skew) is measured again.

Usage: python scripts/skorowidz_digits.py <tag> [p-022 ...]
"""
import glob, json, os, sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import table_ocr as T
import skorowidz_ocr as S

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CELLS = (0, 2, 3, 4)          # bld, pop, m, k: the columns most often filled


def digit_height(cell):
    """Height of the tallest digits in a number cell: the median of the three
    tallest ink components of digit size (dashes, dots and rule fragments
    are too flat, too small or as tall as the cell)."""
    ink = (cell < 150).astype(np.uint8)
    n, _, st, _ = cv2.connectedComponentsWithStats(ink, connectivity=8)
    hs = [h for x, y, w, h, a in st[1:]
          if 2 <= w <= 40 and 6 <= h < cell.shape[0] - 1 and a >= 15]
    return int(np.median(sorted(hs)[-3:])) if hs else None


def bands(d):
    return [[r['y'], r['yb']] for r in d.get('rows', []) if r['type'] != 'footnote']


def measure(path):
    d = json.load(open(path))
    if 'rows' not in d:
        return None
    g = T.load_gray(os.path.join(ROOT, d['source_file']))
    g = T.rotate(g, d['skew']) if d.get('skew') is not None else T.deskew(g)[0]
    g, _ = T.deshear(g)
    rules, out = d['rules'], []
    for y, yb in bands(d):
        hs = []
        for c in CELLS:
            i = S.FIRST_NUM + c
            if i + 1 < len(rules):
                h = digit_height(g[y:yb, rules[i] + 3:rules[i + 1] - 3])
                if h:
                    hs.append(h)
        out.append([y, yb, max(hs) if hs else None])
    return {'rows': out}


def cache_path(tag, page):
    return os.path.join(ROOT, 'data', 'interim', 'skorowidz1921', tag, 'digits', page + '.json')


def load(tag, page, d):
    """{(y, yb): height} for a page, if the cache matches its row bands."""
    p = cache_path(tag, page)
    if not os.path.exists(p):
        return None
    c = json.load(open(p))
    if [r[:2] for r in c['rows']] != bands(d):
        return None
    return {(y, yb): h for y, yb, h in c['rows']}


def main():
    tag = sys.argv[1]
    S.set_layout(tag)
    want = set(sys.argv[2:])
    files = sorted(glob.glob(os.path.join(ROOT, 'data', 'interim', 'skorowidz1921', tag, 'p-*.json')))
    os.makedirs(os.path.dirname(cache_path(tag, 'x')), exist_ok=True)
    n = 0
    for f in files:
        page = os.path.basename(f)[:-5]
        if want and page not in want:
            continue
        try:
            d = json.load(open(f))
        except ValueError:            # being written by an OCR lane
            continue
        if 'rows' not in d or load(tag, page, d) is not None:
            continue
        res = measure(f)
        if res is None:
            continue
        tmp = cache_path(tag, page) + '.tmp'
        json.dump(res, open(tmp, 'w'))
        os.replace(tmp, cache_path(tag, page))
        n += 1
    print(f'{tag}: digit heights measured on {n} pages')


if __name__ == '__main__':
    main()
