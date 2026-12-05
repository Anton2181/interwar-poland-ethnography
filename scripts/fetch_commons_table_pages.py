"""Fetch page images of the 1931 census volumes from Wikimedia Commons.

Wikimedia refuses full-PDF downloads from this network (HTTP 429) and asks
clients to use standard thumbnail sizes instead, so this fetches 1280px page
renderings, politely spaced, and keeps only pages from Tabl. 10 through the
end of Tabl. 12 (religion x language for the voivodeship; religion by powiat;
language by powiat).

Usage: python fetch_commons_table_pages.py <urls.tsv> <out_dir> [slug ...]
"""
import os, re, sys, time, subprocess, urllib.parse
from PIL import Image
import pytesseract
os.environ['OMP_THREAD_LIMIT'] = '1'

UA = 'InterwarEthnographyResearch/0.1 (non-commercial historical research)'
GAP = 8          # seconds between requests
START = 50       # first PDF page to probe
MAXPAGE = 90

def slug_of(title):
    name = title.replace('File:', '')
    for s in ['-Polska spis powszechny 1931.pdf', '-spis powszechny 1931.pdf', '.pdf']:
        name = name.replace(s, '')
    return re.sub(r'[^A-Za-z0-9ąćęłńóśźżĄĆĘŁŃÓŚŹŻ]+', '_', name).strip('_')

def thumb_url(orig_url, page):
    path = urllib.parse.urlparse(orig_url).path  # /wikipedia/commons/1/17/File.pdf
    parts = path.split('/')
    fname = parts[-1]
    return ('https://upload.wikimedia.org/wikipedia/commons/thumb/' + parts[-3] + '/' + parts[-2] +
            '/' + fname + f'/page{page}-1280px-' + fname + '.jpg')

def valid_image(path):
    try:
        with Image.open(path) as im:
            im.verify()
        return True
    except Exception:
        return False

def fetch(url, out):
    delay = 30
    for attempt in range(7):
        r = subprocess.run(['curl', '-s', '-A', UA, '--max-time', '120', '-o', out, '-w', '%{http_code}', url],
                           capture_output=True, text=True)
        code = r.stdout.strip()
        if code == '200' and os.path.getsize(out) > 20000 and valid_image(out):
            return True
        if code in ('400', '404'):
            if os.path.exists(out): os.remove(out)
            return None   # page does not exist
        print(f'    {code} retry in {delay}s', flush=True)
        time.sleep(delay); delay = min(delay * 2, 600)
    if os.path.exists(out) and not valid_image(out):
        os.remove(out)   # an error page (e.g. HTTP 429) is not kept as the image
    return False

def heading(img_path):
    im = Image.open(img_path)
    w, h = im.size
    top = im.crop((0, 0, w, int(h * 0.16))).resize((w * 2, int(h * 0.16) * 2))
    txt = pytesseract.image_to_string(top, lang='pol')
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from run_tables import classify          # keyword-based (number OCR is unreliable)
    return classify(txt), ' '.join(txt.split())[:160]

def main():
    tsv, outdir = sys.argv[1], sys.argv[2]
    order = sys.argv[3:]
    rows = {}
    for line in open(tsv):
        title, url, size, sha1 = line.rstrip('\n').split('\t')
        rows[slug_of(title)] = (title, url)
    slugs = [s for s in order if s in rows] if order else list(rows)
    for slug in slugs:
        title, url = rows[slug]
        if slug.startswith('Formularze'): continue
        d = os.path.join(outdir, slug); os.makedirs(d, exist_ok=True)
        log = open(os.path.join(d, 'pages.log'), 'a')
        print('==', slug, flush=True)
        seen12 = False
        for page in range(START, MAXPAGE):
            out = os.path.join(d, f'p{page:03d}.jpg')
            if os.path.exists(out) and not valid_image(out):
                os.remove(out)
            if not os.path.exists(out):
                ok = fetch(thumb_url(url, page), out)
                time.sleep(GAP)
                if ok is None: break
                if not ok: print('   give up page', page, flush=True); continue
            num, head = heading(out)
            print(f'  p{page}: tabl={num} | {head[:100]}', flush=True)
            log.write(f'{page}\t{num}\t{head}\n'); log.flush()
            if num == 12: seen12 = True
            if num is not None and num >= 13 and (seen12 or num > 13):
                break
        log.close()

if __name__ == '__main__':
    main()
