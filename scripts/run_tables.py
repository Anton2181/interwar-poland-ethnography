"""Run the table pipeline over the Tabl. 11/12 pages of one or more volumes.

Sources: DjVu page files (kpbc.umk.pl downloads) or JPEG page renderings
(Wikimedia Commons thumbnails).  Each page is classified by its heading
(Tabl. 10/11/12), and Tabl. 11 and 12 pages are processed; results go to
data/interim/census1931/<volume>/<page>.json.

Usage: python run_tables.py <volume_name> <page files or dir> ... [--table=N]
  --table=N  take every page given as Tabl. N (a page whose heading the OCR
             could not read, e.g. Stanisławów p054, a Tabl. 10 page)
"""
import json, os, re, subprocess, sys, tempfile, time
os.environ.setdefault('OMP_THREAD_LIMIT', '1')
for _v in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ.setdefault(_v, '1')
import cv2, pytesseract
sys.path.insert(0, os.path.dirname(__file__))
import table_ocr as T
import page_pipeline as P

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))

def to_image(path, tmpdir):
    if path.endswith('.djvu'):
        out = os.path.join(tmpdir, os.path.basename(path) + '.tif')
        subprocess.run(['ddjvu', '-format=tiff', path, out], check=True)
        return out
    return path

def classify(txt):
    """Table number from the heading text; keywords win over the (often
    misread) number.  Tabl. 10: wyznania i płci oraz języka; 11: płci i
    wyznania; 12: płci i języka ojczystego; 13: roku urodzenia."""
    t = txt.lower()
    m = re.search(r'tab\S{0,2}\s*[.,]?\s*[.,]?\s*([0-9il!]{1,2})\s*(?:[-–]\s*[0-9il]{1,2})?\s*[.,]', t)
    num = int(re.sub('[il!]', '1', m.group(1))) if m else None
    if re.search(r'wyznania\s+i\s+p[łl]c[il1]\s+oraz', t):
        return 10
    if re.search(r'p[łl]c[il1]\s+i\s+wyznania', t):
        return 11
    if re.search(r'p[łl]c[il1]\s+i\s+j[ęe]zyka', t):
        return 12
    if re.search(r'roku\s+urodzenia', t):
        return 13
    return num

def table_id(img_path):
    g = T.load_gray(img_path)
    h, w = g.shape
    top = g[: int(h * 0.16)]
    txt = pytesseract.image_to_string(top, lang='pol')
    return classify(txt), ' '.join(txt.split())[:200]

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
    """a stored result that is an error (unreadable page, crash) is redone."""
    try:
        return 'error' in json.load(open(out))
    except Exception:
        return True

def main():
    vol = sys.argv[1]
    files = []
    for a in [x for x in sys.argv[2:] if not x.startswith('--')]:
        if os.path.isdir(a):
            files += sorted(os.path.join(a, f) for f in os.listdir(a) if f.endswith(('.jpg', '.djvu', '.tif')))
        else:
            files.append(a)
    outdir = os.path.join(ROOT, 'data', 'interim', 'census1931', vol)
    os.makedirs(outdir, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        for f in files:
            stem = os.path.splitext(os.path.basename(f))[0]
            out = os.path.join(outdir, stem + '.json')
            if os.path.exists(out) and '--redo' not in sys.argv and not stale(out) and not failed(out):
                continue
            try:
                img = to_image(f, tmp)
                num, head = table_id(img)
                forced = next((int(x.split('=', 1)[1]) for x in sys.argv if x.startswith('--table=')), None)
                if forced is not None and num != forced:
                    head = f'[taken as Tabl. {forced}; heading read as {num}] ' + head
                    num = forced
            except Exception as e:   # unreadable file (e.g. a saved HTTP error page): record, go on
                print(f'{vol} {stem}: ERROR unreadable page {e!r}', flush=True)
                json.dump({'volume': vol, 'source_file': os.path.relpath(f, ROOT), 'error': repr(e)},
                          open(out, 'w'), ensure_ascii=False)
                continue
            rec = {'volume': vol, 'source_file': os.path.relpath(f, ROOT), 'table': num, 'heading': head}
            if num in (10, 11, 12):
                t = time.time()
                try:
                    nc = 13   # Polesie too: "tutejszy" replaces "ruski" (no extra column)
                    res = P.process_page(img, sections=(num == 10), ncols=nc)
                    rec.update(res)
                    rec['path'] = os.path.relpath(f, ROOT)
                    nb = len(res['blocks']); nv = sum(b['verified'] for b in res['blocks'])
                    print(f'{vol} {stem}: Tabl.{num} blocks {nv}/{nb} verified, {time.time()-t:.0f}s', flush=True)
                except Exception as e:
                    rec['error'] = repr(e)
                    print(f'{vol} {stem}: Tabl.{num} ERROR {e!r}', flush=True)
            else:
                print(f'{vol} {stem}: Tabl.{num} skipped', flush=True)
            json.dump(rec, open(out, 'w'), ensure_ascii=False)

if __name__ == '__main__':
    main()
