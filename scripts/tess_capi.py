"""In-process tesseract through the system libtesseract's C API (ctypes).

pytesseract starts a tesseract process per call, which loads the language
model each time; the gazetteer OCR makes thousands of calls per page.  This
module keeps one initialised engine per (language, -c variables) in the
process (an engine is used by one thread at a time) and gives the same text as pytesseract.image_to_string for the
configs the pipeline uses ("--psm N", "-c name=value"): same engine, same
defaults (page segmentation 3 when none is given, as the CLI), same pixels.
scripts/check_tess_capi.py compares the two on real cells.

Use: text = image_to_string(img, lang='eng', config='--psm 7 -c ...')
img is a numpy uint8 array (H x W gray or H x W x 3, read as RGB like PIL
would) or a PIL image.  Returns None if the library is unavailable.
"""
import ctypes, ctypes.util, os, shlex, threading
import numpy as np

_lib = None
_free = {}                 # (lang, vars) -> idle engines; one engine serves one thread at a time
_lock = threading.Lock()

def _load():
    global _lib
    if _lib is not None:
        return _lib or None
    name = ctypes.util.find_library('tesseract') or 'libtesseract.so.5'
    try:
        lib = ctypes.CDLL(name)
    except OSError:
        _lib = False
        return None
    P = ctypes.c_void_p
    lib.TessBaseAPICreate.restype = P
    lib.TessBaseAPIInit3.argtypes = [P, ctypes.c_char_p, ctypes.c_char_p]
    lib.TessBaseAPIInit3.restype = ctypes.c_int
    lib.TessBaseAPISetVariable.argtypes = [P, ctypes.c_char_p, ctypes.c_char_p]
    lib.TessBaseAPISetVariable.restype = ctypes.c_int
    lib.TessBaseAPISetPageSegMode.argtypes = [P, ctypes.c_int]
    lib.TessBaseAPISetImage.argtypes = [P, ctypes.c_void_p, ctypes.c_int, ctypes.c_int,
                                        ctypes.c_int, ctypes.c_int]
    lib.TessBaseAPIGetUTF8Text.argtypes = [P]
    lib.TessBaseAPIGetUTF8Text.restype = ctypes.c_void_p      # freed with TessDeleteText
    lib.TessDeleteText.argtypes = [ctypes.c_void_p]
    lib.TessBaseAPIClear.argtypes = [P]
    lib.TessBaseAPIDelete.argtypes = [P]
    _lib = lib
    return lib

def parse_config(config):
    """'--psm 7 -c a=b' -> (7, (('a', 'b'),)).  Other options are refused."""
    psm, var = 3, []
    toks = shlex.split(config or '')
    i = 0
    while i < len(toks):
        t = toks[i]
        if t == '--psm':
            psm = int(toks[i + 1]); i += 2
        elif t == '-c':
            k, v = toks[i + 1].split('=', 1); var.append((k, v)); i += 2
        else:
            raise ValueError(f'unsupported tesseract option {t!r}')
    return psm, tuple(sorted(var))

def _acquire(lang, var):
    key = (lang, var)
    with _lock:
        idle = _free.get(key)
        if idle:
            return idle.pop()
    lib = _load()
    h = lib.TessBaseAPICreate()
    if lib.TessBaseAPIInit3(h, None, lang.encode()) != 0:
        lib.TessBaseAPIDelete(h)
        raise RuntimeError(f'tesseract init failed for {lang}')
    lib.TessBaseAPISetVariable(h, b'debug_file', os.devnull.encode())   # no stderr chatter
    for k, v in var:
        if not lib.TessBaseAPISetVariable(h, k.encode(), v.encode()):
            raise ValueError(f'unknown tesseract variable {k}')
    return h

def _release(lang, var, h):
    with _lock:
        _free.setdefault((lang, var), []).append(h)

def available():
    return _load() is not None

def image_to_string(img, lang='eng', config=''):
    lib = _load()
    if lib is None:
        return None
    a = np.asarray(img.convert('RGB') if getattr(img, 'mode', None) not in (None, 'L', 'RGB') else img)
    if a.dtype != np.uint8:
        a = a.astype(np.uint8)
    if a.ndim == 3 and a.shape[2] == 4:
        a = a[:, :, :3]
    if a.ndim not in (2, 3) or a.shape[0] < 3 or a.shape[1] < 3:
        return None                                  # let the caller use the CLI
    a = np.ascontiguousarray(a)
    psm, var = parse_config(config)
    lang = lang or 'eng'
    h = _acquire(lang, var)
    try:
        bpp = 1 if a.ndim == 2 else 3
        lib.TessBaseAPISetPageSegMode(h, psm)
        lib.TessBaseAPISetImage(h, a.ctypes.data, a.shape[1], a.shape[0], bpp, a.strides[0])
        p = lib.TessBaseAPIGetUTF8Text(h)
        lib.TessBaseAPIClear(h)
    finally:
        _release(lang, var, h)
    if not p:
        return None
    try:
        return ctypes.string_at(p).decode('utf-8', 'replace')
    finally:
        lib.TessDeleteText(p)
