"""Render two-page-spread PDF scans (Podlaska Biblioteka Cyfrowa) and split
each spread into left/right page images at the gutter.

Usage: python split_spreads.py volume.pdf out_dir first_pdf_page last_pdf_page
(pdf pages 0-based).  Writes out_dir/s<NNN>L.png and s<NNN>R.png.
"""
import os, sys
import numpy as np, cv2
import pymupdf as fitz

def gutter(gray):
    h, w = gray.shape
    band = gray[int(h * 0.1):int(h * 0.9), int(w * 0.4):int(w * 0.6)].astype(float)
    # the gutter is the darkest (shadow) or emptiest column near the middle
    col = band.mean(axis=0)
    col = np.convolve(col, np.ones(15) / 15, mode='same')
    ink = (band < 150).mean(axis=0)
    ink = np.convolve(ink, np.ones(25) / 25, mode='same')
    # prefer low ink (no text) closest to the centre
    score = ink + 0.002 * np.abs(np.arange(len(ink)) - len(ink) / 2) / 10
    return int(w * 0.4) + int(np.argmin(score[20:-20])) + 20

def main():
    pdf, out, a, b = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
    os.makedirs(out, exist_ok=True)
    d = fitz.open(pdf)
    for i in range(a, min(b + 1, d.page_count)):
        p = d[i]
        imgs = p.get_images()
        scale = 1.0
        if imgs:
            iw, ih = imgs[0][2], imgs[0][3]
            scale = max(iw, ih) / max(p.rect.width, p.rect.height)
        pix = p.get_pixmap(matrix=fitz.Matrix(scale, scale), colorspace=fitz.csGRAY)
        g = np.frombuffer(pix.samples, np.uint8).reshape(pix.height, pix.width)
        x = gutter(g)
        cv2.imwrite(os.path.join(out, f's{i:03d}L.png'), g[:, :x])
        cv2.imwrite(os.path.join(out, f's{i:03d}R.png'), g[:, x:])
        print(i, g.shape, 'gutter', x, flush=True)

if __name__ == '__main__':
    main()
