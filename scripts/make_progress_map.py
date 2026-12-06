"""Progress map of the 1921 locality gazetteer work.

Panel 1: each volume's area (1934 boundaries) shaded by the share of its
table pages OCR'd, darkest where the volume is also assembled and geocoded.
Panels 2-8: dot density of the nationality declared in 1921, for every
located locality of the volumes mapped so far (one panel per group, one hue,
so the groups never compete for colour), over the whole country, so the
areas still to come stay visible.

Usage: python make_progress_map.py
Output: outputs/maps/progress_1921_gazetteer.png
"""
import json, os, glob, datetime
import numpy as np, pandas as pd, geopandas as gpd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Patch

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
INK, INK2, RULE = '#191919', '#666666', '#c2c2c2'
DOTC = '#1757ac'
DOT = 100
# ordinal status: one blue ramp, light -> dark (reference palette, sequential steps 100/250/400/550/700)
STATUS = [('not started', '#cce3fd'), ('under half of the pages', '#84b9f3'),
          ('half or more of the pages', '#338ced'), ('all pages OCR\'d', '#1b64be'),
          ('all pages OCR\'d, mapped', '#0e3d7e')]
DARK = {'#338ced', '#1b64be', '#0e3d7e'}
# tag: (label, 1934 voivodeship, first page, last page[, powiats])
VOLUMES = {
    'poleskie': ('Polesie', 'POLESKIE', 13, 75),       # p-076 on: alphabetical index
    'wolynskie': ('Wołyń', 'WOŁYŃSKIE', 15, 81),
    'nowogrodzkie': ('Nowogródek', 'NOWOGRÓDZKIE', 15, 110),
    'bialostockie': ('Białystok', 'BIAŁOSTOCKIE', 16, 130),
    'wilenskie': ('Wilno', 'ZIEMIA WILEŃSKA', 11, 104,
                  ['BRASŁAWSKI', 'DZIŚNIEŃSKI', 'POSTAWSKI', 'WILEJSKI', 'MOŁODECZAŃSKI']),
    'stanislawowskie': ('Stanisławów', 'STANISŁAWOWSKIE', 15, 37),
    'tarnopolskie': ('Tarnopol', 'TARNOPOLSKIE', 14, 42),
    'lwowskie': ('Lwów', 'LWOWSKIE', 16, 66),
    'krakowskie': ('Kraków', 'KRAKOWSKIE', 19, 57),
    'cieszynskie': ('Cieszyn', 'ŚLĄSKIE', 79, 81, ['BIELSKI (BIELSKO)', 'BIELSKO (MIASTO)', 'CIESZYŃSKI']),
    'lubelskie': ('Lublin', 'LUBELSKIE', 20, 147),
    'kieleckie': ('Kielce', 'KIELECKIE', 14, 154),
    'lodzkie': ('Łódź', 'ŁÓDZKIE', 15, 148),
    'warszawskie': ('Warsaw', 'WARSZAWSKIE', 19, 217),
    'poznanskie': ('Poznań', 'POZNAŃSKIE', 22, 151),
    'pomorskie': ('Pomorze', 'POMORSKIE', 16, 83),
}
GROUPS = [('nat_pl', 'Polish'), ('nat_rus', 'Ruthenian (Ukrainian)'), ('nat_bel', 'Belarusian'),
          ('nat_jew', 'Jewish'), ('nat_tut', '"Tutejszy" (local; Polesie only)'), ('nat_de', 'German'),
          ('nat_oth', 'Russian, Lithuanian, other, not stated')]
OK = ('exact', 'good', 'fuzzy', 'core_name')
plt.rcParams.update({'font.family': 'DejaVu Sans', 'text.color': INK})

# scans that are not table pages inside a volume's page range
NOT_TABLE = {'poznanskie': {105}}      # the cover, scanned between book pages 83 and 84

def n_pages(tag, a, b):
    return b - a + 1 - len(NOT_TABLE.get(tag, ()))

def pages_done(tag, a, b):
    n = 0
    for i in range(a, b + 1):
        if i in NOT_TABLE.get(tag, ()):
            continue
        f = os.path.join(ROOT, 'data', 'interim', 'skorowidz1921', tag, f'p-{i:03d}.json')
        if os.path.exists(f):
            try:
                if 'error' not in json.load(open(f)):
                    n += 1
            except Exception:
                pass
    return n

def dots(x, y, n, pop, rng):
    r = min(250 + 22 * np.sqrt(max(pop, 1)), 12000)     # a big city: spread over its own area, not the county
    a = rng.uniform(0, 2 * np.pi, n)
    d = r * np.sqrt(rng.uniform(0, 1, n))
    return x + d * np.cos(a), y + d * np.sin(a)

def check_totals(loc, pw):
    """Overcount check: located people per 1934 powiat against its 1921
    population (pop21).  Not everyone is located, so the ratio should stay at
    or under 1; well over 1 means rows counted twice (a missed gmina or
    section heading, index pages).  Printed, not drawn."""
    base = pd.read_csv(os.path.join(ROOT, 'data', 'processed', 'powiat_base_1931.csv'))[['voiv', 'powiat', 'pop21']]
    pw = pw.merge(base, on=['voiv', 'powiat'], how='left')
    pts = gpd.GeoDataFrame(loc[['pop']], geometry=gpd.points_from_xy(loc.x, loc.y), crs=3035)
    j = gpd.sjoin(pts, pw[['powiat', 'voiv', 'pop21', 'geometry']], predicate='within')
    by = j.groupby(['voiv', 'powiat']).agg(located=('pop', 'sum'), pop21=('pop21', 'first'))
    nobase = by[by.pop21.fillna(0) == 0]
    if len(nobase):    # Silesia: no 1921 figure in the base table (Cieszyn is in the gazetteer)
        print(f'located in powiats without a 1921 figure in the base table: '
              f'{", ".join(f"{p} {int(n):,}" for (v, p), n in nobase.located.items())}')
    by = by[by.pop21.fillna(0) > 0]
    by['ratio'] = by.located / by.pop21
    hi = by[(by.ratio > 1.1) & (by.located > 5000)].sort_values('ratio', ascending=False)
    # the base table's 1921 figures at 1934 boundaries are shared out by area:
    # a powiat split later (Równe / Kostopol, 1925) or a city county carved out
    # (Białystok) gets the wrong share, so a flag there is not necessarily an overcount
    print(f'powiats with located people > 110 % of their 1921 population (areal base): {len(hi)}')
    if len(hi):
        print(hi.round(2).head(15).to_string())
    return by

def main():
    pw = gpd.read_file(os.path.join(ROOT, 'data', 'processed', 'powiats_1934.gpkg')).to_crs(3035)
    pw = pw[pw.voiv.notna()]
    country = pw.dissolve().boundary
    voivs = pw.dissolve(by='voiv').boundary
    # status of each volume's area
    areas, rows = [], []
    for tag, (lab, voiv, a, b, *only) in VOLUMES.items():
        ar = pw[pw.voiv == voiv]
        if only:
            ar = ar[ar.powiat.isin(only[0])]
        done = pages_done(tag, a, b)
        frac = done / n_pages(tag, a, b)
        mapped = os.path.exists(os.path.join(ROOT, 'data', 'processed', 'skorowidz1921', f'{tag}_geocoded.csv'))
        k = 0 if done == 0 else 1 if frac < 0.5 else 2 if frac < 1 else (4 if mapped else 3)
        areas.append(gpd.GeoDataFrame({'tag': [tag], 'k': [k]}, geometry=[ar.union_all()], crs=pw.crs))
        rows.append((tag, lab, done, n_pages(tag, a, b), k))
    A = pd.concat(areas)
    covered = A.union_all()
    outside = pw[~pw.geometry.representative_point().within(covered)]   # not in the 1921 census volumes
    # localities of mapped volumes
    frames = []
    for tag, lab, done, tot, k in rows:
        if k == 4:
            G = pd.read_csv(os.path.join(ROOT, 'data', 'processed', 'skorowidz1921', f'{tag}_geocoded.csv'))
            G = G[G['pop'].fillna(0) > 0]
            if 'part_of' in G:
                G = G[G.part_of.isna()]
            G['vol'] = tag
            frames.append(G)
    G = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()
    for c, _ in GROUPS:
        if c not in G:
            G[c] = 0.0
    G['nat_oth'] = G['nat_oth'].fillna(0) + (G['nat_unk'].fillna(0) if 'nat_unk' in G else 0)
    # an unverified row keeps its first readings; it is drawn only if its
    # nationality columns at least add up to its population
    nat = G[[c for c, _ in GROUPS]].fillna(0).sum(axis=1)
    G['usable'] = G.verified.astype(bool) | (nat == G['pop'])
    bad = G[~G.usable]
    G = G[G.usable]
    loc = G[G.quality.isin(OK)]
    tot_all = G['pop'].sum()
    check_totals(loc, pw)

    xmin, ymin, xmax, ymax = pw.total_bounds
    pad = 15000
    asp = (ymax - ymin + 2 * pad) / (xmax - xmin + 2 * pad)
    nc, nr = 4, 2
    W = 18
    ph = W / nc * asp + 0.62
    H = ph * nr + 1.9
    fig, axes = plt.subplots(nr, nc, figsize=(W, H))
    axes = axes.ravel()
    rng = np.random.default_rng(1921)

    # panel 1: status
    ax = axes[0]
    for k, (lab, col) in enumerate(STATUS):
        sub = A[A.k == k]
        if len(sub):
            sub.plot(ax=ax, color=col, edgecolor='white', linewidth=0.8)
    if len(outside):
        outside.plot(ax=ax, facecolor='white', edgecolor='#9c9c9c', hatch='////', linewidth=0.3)
    country.plot(ax=ax, color=INK2, linewidth=0.6)
    for tag, lab, done, tot, k in rows:
        p = A[A.tag == tag].geometry.iloc[0].representative_point()
        txt = f'{lab}\n{100 * done / tot:.0f} %' if k < 3 else lab
        g = A[A.tag == tag].geometry.iloc[0]
        if g.area < 0.01 * A.geometry.area.sum():   # a small unit (Cieszyn): dark label beside it
            ax.annotate(txt, (g.bounds[0], p.y), xytext=(-3, 0), textcoords='offset points', ha='right',
                        va='center', fontsize=7.2, linespacing=1.0, color=INK)
            continue
        ax.annotate(txt, (p.x, p.y), ha='center', va='center', fontsize=7.2, linespacing=1.0,
                    color='white' if STATUS[k][1] in DARK else INK)
    hand = [Patch(facecolor=c, edgecolor='none', label=l) for l, c in STATUS[::-1]]
    hand.append(Patch(facecolor='white', edgecolor='#9c9c9c', hatch='////', label='not in the 1921 census'))
    ax.legend(handles=hand, loc='upper left', fontsize=7.2, frameon=False, handlelength=1.4,
              borderaxespad=0.1, labelcolor=INK)
    n_done = sum(d for _, _, d, _, _ in rows); n_tot = sum(t for _, _, _, t, _ in rows)
    ax.set_title(f'Table pages OCR\'d: {n_done:,} of {n_tot:,}\n'
                 f'{len(G):,} localities mapped so far ({tot_all / 1e6:.2f} million people)',
                 fontsize=10, loc='left', color=INK)
    print(f'left out (unverified, columns do not add up): {len(bad)} rows, {bad["pop"].sum():,.0f} people')

    # panels 2-8: groups
    mapped_area = A[A.k == 4]
    for ax, (col, lab) in zip(axes[1:], GROUPS):
        pw.plot(ax=ax, color='#ececec', edgecolor='none')          # not mapped yet, or not in the census
        A[A.k == 4].plot(ax=ax, color='white', edgecolor='none')
        voivs.plot(ax=ax, color=RULE, linewidth=0.4)
        country.plot(ax=ax, color=INK2, linewidth=0.5)
        xs, ys = [], []
        for r in loc[['x', 'y', 'pop', col]].itertuples(index=False):
            v = r[3]
            if not v or np.isnan(v):
                continue
            n = int(v // DOT + (rng.uniform() < (v % DOT) / DOT))
            if n:
                a, b = dots(r[0], r[1], n, r[2], rng)
                xs.append(a); ys.append(b)
        if xs:
            ax.scatter(np.concatenate(xs), np.concatenate(ys), s=0.35, color=DOTC, linewidths=0, alpha=0.8)
        n_all = G[col].fillna(0).sum(); n_loc = loc[col].fillna(0).sum()
        sub = (f'{n_all:,.0f} people ({100 * n_all / max(tot_all, 1):.1f} %); '
               f'{100 * (1 - n_loc / max(n_all, 1)):.0f} % not located') if n_all else 'not in the volumes mapped so far'
        ax.set_title(f'{lab}\n{sub}', fontsize=10, loc='left', color=INK)
    for ax in axes:
        ax.set_xlim(xmin - pad, xmax + pad); ax.set_ylim(ymin - pad, ymax + pad)
        ax.set_aspect('equal'); ax.set_axis_off()

    stamp = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%d %H:%M UTC')
    fig.text(0.01, 1 - 0.12 / H, 'Interwar Poland, 1921 census by locality: progress so far',
             fontsize=16, fontweight='bold', va='top')
    fig.text(0.01, 1 - 0.52 / H, f'First panel: OCR of the 1921 locality gazetteer, by volume. Other panels: '
             f'nationality declared in 1921 in the volumes mapped so far, one dot = {DOT} people, spread around '
             'each locality (positions within a locality are illustrative). Grey: not mapped yet, or outside '
             'the 1921 census. Lines: voivodeships, 1934. Unverified rows are drawn only if their nationality '
             'columns add up to their population.', fontsize=10, color=INK2, va='top', wrap=True)
    fig.text(0.01, 0.12 / H, f'Source: GUS, Skorowidz miejscowości Rzeczypospolitej Polskiej (1923-1926), OCR verified '
             'row by row (population = men + women = Σ religion = Σ nationality); places located with GeoNames '
             f'(CC BY). Declared nationality as recorded in 1921, not yet corrected. Provisional; {stamp}.',
             fontsize=8, color=INK2)
    fig.subplots_adjust(left=0.005, right=0.995, top=1 - 1.5 / H, bottom=0.35 / H, wspace=0.02,
                        hspace=0.62 / (ph - 0.62))
    od = os.path.join(ROOT, 'outputs', 'maps'); os.makedirs(od, exist_ok=True)
    out = os.path.join(od, 'progress_1921_gazetteer.png')
    fig.savefig(out, dpi=150)
    print('written', out)
    for r in rows:
        print(*r)

if __name__ == '__main__':
    main()
