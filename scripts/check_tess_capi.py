"""Check that tess_capi gives the same text as pytesseract (the CLI) on the
images the gazetteer OCR really sends, and time both.

    python -I scripts/check_tess_capi.py <tag> <page image> [n calls]

Runs skorowidz_ocr.process on the page, records the first n calls to
table_ocr.safe_ocr, stops, then reads each recorded image both ways.
"""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pytesseract
import table_ocr as T
import skorowidz_ocr as S
import tess_capi as C

class Enough(Exception):
    pass

def main():
    tag, page = sys.argv[1], sys.argv[2]
    n = int(sys.argv[3]) if len(sys.argv) > 3 else 400
    S.set_layout(tag)
    calls = []
    orig = T.safe_ocr
    def rec(img, **kw):
        calls.append((img.copy(), kw))
        if len(calls) >= n:
            raise Enough
        return orig(img, **kw)
    T.safe_ocr = rec
    try:
        S.process(page)
    except Enough:
        pass
    T.safe_ocr = orig
    t0 = time.time()
    cli = []
    for img, kw in calls:
        try:
            cli.append(pytesseract.image_to_string(img, **kw))
        except pytesseract.TesseractError as e:
            cli.append(('error', str(e)))
    t1 = time.time()
    api = [C.image_to_string(img, **kw) for img, kw in calls]
    t2 = time.time()
    same = sum(a == b for a, b in zip(cli, api))
    same_strip = sum(isinstance(a, str) and b is not None and a.strip() == b.strip() for a, b in zip(cli, api))
    print(f'{len(calls)} calls: identical {same}, identical after strip {same_strip}; '
          f'CLI {t1 - t0:.1f}s, in-process {t2 - t1:.1f}s')
    shown = 0
    for (img, kw), a, b in zip(calls, cli, api):
        if not (isinstance(a, str) and b is not None and a.strip() == b.strip()) and shown < 15:
            print('DIFF', kw, img.shape, repr(a), repr(b)); shown += 1

if __name__ == '__main__':
    main()
