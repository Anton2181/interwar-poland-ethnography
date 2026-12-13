"""Locality map of the corrected 1931 estimate (downscale_localities.py).

One panel per group, one hue (as the progress map, so the two can be read
side by side).  Within a panel:
  Dark dots represent the minimum count across six scenarios, including
  the literal baseline. Light dots represent the maximum minus the minimum.
  Combined groups are added within each scenario first.
The title gives the group's total in the mapped area: best estimate and the
range over the scenarios.  Cities carried by the model alone (Warsaw, Wilno,
Katowice, Chorzów) are single points.  The Wilno land and Upper Silesia
(Polish only from 1922), both outside the 1921 census, are drawn from their
1931 gminas: each gmina's dots spread over a disc of its own area around its
seat, kept within its powiat; the composition is the powiat's (towns and
countryside apart), except that in Upper Silesia the Polish and German people
are shared out by the gmina's 1910 census and 1921 plebiscite figures
(docs/plebiscite1921.md).  Grey: powiats with no data, if any.

Usage: python make_locality_map_1931.py
Output: outputs/maps/localities_1931_estimate.png
"""
import datetime, os, sys
import numpy as np, pandas as pd, geopandas as gpd, shapely
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
from make_progress_map import dots, INK, INK2, RULE

DOT = 100
FIRM, SOFT = '#1757ac', '#84b9f3'       # reference blue ramp, steps 650 / 250
PANELS = [(['pl'], 'Poles'), (['ukr'], 'Ukrainians (incl. Ruthenians)'), (['bel'], 'Belarusians'),
          (['polesian'], 'Polesians ("tutejsi")'), (['jew'], 'Jews'), (['de'], 'Germans'),
          (['lit'], 'Lithuanians'), (['ru', 'cz', 'other'], 'Russians, Czechs and others')]
from scenario_ranges import panel_counts


def disc_in(x, y, n, r, poly, rng):
    """n points uniform on the disc of radius r around (x, y), within poly."""
    xs, ys = np.empty(0), np.empty(0)
    for _ in range(30):
        a = rng.uniform(0, 2 * np.pi, 2 * n + 10)
        d = r * np.sqrt(rng.uniform(0, 1, 2 * n + 10))
        px, py = x + d * np.cos(a), y + d * np.sin(a)
        k = shapely.contains_xy(poly, px, py)
        xs, ys = np.concatenate([xs, px[k]]), np.concatenate([ys, py[k]])
        if len(xs) >= n:
            break
    if len(xs) < n:                     # a seat at the powiat's edge: the rest at the seat's own radius
        a, b = dots(x, y, n - len(xs), 1e4, rng)
        xs, ys = np.concatenate([xs, a]), np.concatenate([ys, b])
    return xs[:n], ys[:n]


def main():
    L = pd.read_csv(os.path.join(ROOT, 'data', 'processed', 'localities_1931_downscaled.csv'), low_memory=False)
    P = pd.read_csv(os.path.join(ROOT, 'data', 'processed', 'localities_1931_powiats.csv'))
    pw = gpd.read_file(os.path.join(ROOT, 'data', 'processed', 'powiats_1934.gpkg')).to_crs(3035)
    pw = pw[pw.voiv.notna()]
    country = pw.dissolve().boundary
    voivs = pw.dissolve(by='voiv').boundary
    cov = set(P[P.method != 'left out'].powiat)
    if 'ŚRÓDMIEJSKO-WARSZAWSKI' in cov:             # one point carries the whole city
        cov |= set(pw[pw.voiv == 'M. ST. WARSZAWA'].powiat)
    covered = pw[pw.powiat.isin(cov)]
    uncovered = sorted(set(pw.powiat) - cov)
    total31 = L[[f'best_{g}' for gs, _ in PANELS for g in gs]].sum().sum()

    xmin, ymin, xmax, ymax = pw.total_bounds
    pad = 15000
    asp = (ymax - ymin + 2 * pad) / (xmax - xmin + 2 * pad)
    nc, nr = 4, 2
    W = 18
    ph = W / nc * asp + 0.62
    H = ph * nr + 2.1
    fig, axes = plt.subplots(nr, nc, figsize=(W, H))
    axes = axes.ravel()
    rng = np.random.default_rng(1931)
    # cities carried by the model alone have no 1921 figure: their 1931 total sets the spread
    R = L.pop21.fillna(L[[f'best_{g}' for gs, _ in PANELS for g in gs]].sum(axis=1)).to_numpy()
    X, Y = L.x.to_numpy(), L.y.to_numpy()
    # gmina points (Wilno land, Upper Silesia): spread over the gmina's area, within the powiat
    AREA = L.area_km2.to_numpy() if 'area_km2' in L else np.full(len(L), np.nan)
    shape = pw.dissolve(by='powiat').geometry
    POLY = [shape.get(p) if a > 0 else None for p, a in zip(L.powiat, AREA)]

    for ax, (gs, lab) in zip(axes, PANELS):
        pw.plot(ax=ax, color='#ececec', edgecolor='none')
        covered.plot(ax=ax, color='white', edgecolor='none')
        voivs.plot(ax=ax, color=RULE, linewidth=0.4)
        country.plot(ax=ax, color=INK2, linewidth=0.5)
        counts = panel_counts(L, gs)
        lo = counts.min(axis=1).to_numpy()
        hi = counts.max(axis=1).to_numpy()
        for vals, col, s in ((hi - lo, SOFT, 0.45), (lo, FIRM, 0.35)):
            xs, ys = [], []
            for x, y, r, v, ar, poly in zip(X, Y, R, vals, AREA, POLY):
                if not v > 0:
                    continue
                n = int(v // DOT + (rng.uniform() < (v % DOT) / DOT))
                if n:
                    if poly is not None:
                        a, b = disc_in(x, y, n, np.sqrt(ar * 1e6 / np.pi), poly, rng)
                    else:
                        a, b = dots(x, y, n, r, rng)
                    xs.append(a); ys.append(b)
            if xs:
                ax.scatter(np.concatenate(xs), np.concatenate(ys), s=s, color=col, linewidths=0, alpha=0.85)
        tots = counts.sum().to_dict()
        best, a, b = tots['best'], min(tots.values()), max(tots.values())
        def k(v):
            return f'{v / 1e6:.2f} M' if v >= 1e6 else f'{v / 1e3:,.0f} k'
        ax.set_title(f'{lab}\nbest {k(best)} ({100 * best / total31:.1f} %), range {k(a)}–{k(b)}',
                     fontsize=10, loc='left', color=INK)
    for ax in axes:
        ax.set_xlim(xmin - pad, xmax + pad); ax.set_ylim(ymin - pad, ymax + pad)
        ax.set_aspect('equal'); ax.set_axis_off()
    hand = [Line2D([], [], marker='o', linestyle='', markersize=4, color=FIRM,
                   label='minimum count across scenarios'),
            Line2D([], [], marker='o', linestyle='', markersize=4, color=SOFT,
                   label='difference between maximum and minimum')]
    if uncovered:
        hand.append(Line2D([], [], marker='s', linestyle='', markersize=7, color='#ececec',
                           label='no data: ' + ', '.join(p.title() for p in uncovered)))
    axes[0].legend(handles=hand, loc='upper left', fontsize=7.4, frameon=False, borderaxespad=0.1,
                   handletextpad=0.3, labelcolor=INK)

    stamp = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%d %H:%M UTC')
    seats = (L.quality == 'gmina seat').sum()
    cities = (L.quality == 'city centre').sum()
    balances = (L.quality == 'city remainder').sum()
    n_loc = len(L) - seats - cities - balances
    national = pd.read_csv(os.path.join(ROOT, 'data', 'processed', 'model_v2_identity.csv')).best.sum()
    fig.text(0.01, 1 - 0.12 / H, 'Interwar Poland around 1931 • Estimated population by locality',
             fontsize=16, fontweight='bold', va='top')
    fig.text(0.01, 1 - 0.52 / H,
             f'{n_loc:,} settlements, {seats} gmina seats, {cities} city centres and {balances} city remainders in {L.powiat.nunique()} powiats. '
             f'The map covers {total31 / 1e6:.2f} million people ({100 * total31 / national:.2f}% of the national estimate). '
             'Panel percentages refer to the mapped population.\n'
             f'Each dot represents {DOT} people. Dark dots show the minimum across scenarios. Light dots show '
             'the additional population in the highest estimate. Dot positions are illustrative.\n'
             'Estimates combine 1921 religion and nationality with 1931 district estimates and local growth where available. '
             'Parts of Wilno and Upper Silesia use 1931 gmina totals. Lines show 1934 voivodeships.',
             fontsize=10, color=INK2, va='top')
    fig.text(0.01, 0.06 / H, 'Sources: GUS, Skorowidz miejscowości RP (1921, by locality, OCR checked row by row); '
             'GUS, Skorowidz gmin RP 1931 (gmina growth; Wilno land, Upper Silesia); GUS, 1931 census (powiat religion, '
             'mother tongue);\nKiljański, Interwar Poland database (boundaries); GeoNames (CC BY). '
             f'Model: config/scenarios.yaml. Provisional; {stamp}.',
             fontsize=8, color=INK2, va='bottom')
    fig.subplots_adjust(left=0.005, right=0.995, top=1 - 1.7 / H, bottom=0.35 / H, wspace=0.02,
                        hspace=0.62 / (ph - 0.62))
    od = os.path.join(ROOT, 'outputs', 'maps'); os.makedirs(od, exist_ok=True)
    out = os.path.join(od, 'localities_1931_estimate.png')
    fig.savefig(out, dpi=150)
    print('written', out)


if __name__ == '__main__':
    main()
