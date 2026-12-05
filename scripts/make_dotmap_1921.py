"""Dot-density small multiples from the 1921 locality gazetteer: one panel
per nationality (or religion) declared in 1921, one dot per DOT people.

Dots are placed around each locality's geocoded point, spread over a disc
whose area grows with the locality's population (a display device: the
gazetteer gives a point per locality, not where in it people lived).
Localities that could not be located are left out; the share of each
group's people they hold is printed in its panel title.

Usage: python make_dotmap_1921.py <volume_tag> [nat|rel]
Output: outputs/maps/skorowidz1921_<tag>_<nat|rel>.png
"""
import os, sys
import numpy as np, pandas as pd, geopandas as gpd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
INK, INK2, DOTC = '#191919', '#666666', '#1757ac'
DOT = 50
PANELS = {
    'nat': [('nat_pl', 'Polish'), ('nat_rus', 'Ruthenian (Ukrainian)'), ('nat_bel', 'Belarusian'),
            ('nat_tut', '"Tutejszy" (local)'), ('nat_jew', 'Jewish'), ('nat_oth', 'Russian and other'),
            ('nat_de', 'German'), ('nat_unk', 'Not stated')],
    'rel': [('rel_rc', 'Roman Catholic'), ('rel_gc', 'Greek Catholic'), ('rel_orth', 'Orthodox'),
            ('rel_jew', 'Jewish (Mosaic)'),
            ('rel_ev', 'Protestant'), ('rel_ochr', 'Other Christian'), ('rel_onchr', 'Other non-Christian'),
            ('rel_unk', 'Not stated')],
}
TITLES = {'nat': 'nationality', 'rel': 'religion'}
# volume tag -> (title, 1934 voivodeship drawn, volume of the Skorowidz[, 1934 powiats drawn])
VOLUMES = {'poleskie': ('Polesie', 'POLESKIE', 't. VIII (1924)'),
           'stanislawowskie': ('Stanisławów voivodeship', 'STANISŁAWOWSKIE', 't. XIV (1923)'),
           'tarnopolskie': ('Tarnopol voivodeship', 'TARNOPOLSKIE', 't. XV (1923)'),
           'lwowskie': ('Lwów voivodeship', 'LWOWSKIE', 't. XIII (1924)'),
           'wolynskie': ('Wołyń voivodeship', 'WOŁYŃSKIE', 't. IX (1923)'),
           'nowogrodzkie': ('Nowogródek voivodeship', 'NOWOGRÓDZKIE', 't. VII, cz. 1'),
           'wilenskie': ('Wilno land: powiats Brasław, Duniłowicze, Dzisna, Wilejka', 'ZIEMIA WILEŃSKA',
                         't. VII, cz. 2', ['BRASŁAWSKI', 'DZIŚNIEŃSKI', 'POSTAWSKI', 'WILEJSKI', 'MOŁODECZAŃSKI']),
           'bialostockie': ('Białystok voivodeship', 'BIAŁOSTOCKIE', 't. V'),
           'cieszynskie': ('Cieszyn Silesia', 'ŚLĄSKIE', 't. XII (appendix)',
                           ['BIELSKI (BIELSKO)', 'BIELSKO (MIASTO)', 'CIESZYŃSKI'])}
OK = ('exact', 'good', 'fuzzy', 'core_name')
plt.rcParams.update({'font.family': 'DejaVu Sans', 'text.color': INK})

def dots(x, y, n, pop, rng):
    """n dots spread uniformly over a disc of radius ~ sqrt(pop) around (x, y)."""
    r = 250 + 22 * np.sqrt(max(pop, 1))           # metres: 100 people -> ~470 m, 5000 -> ~1.8 km
    a = rng.uniform(0, 2 * np.pi, n)
    d = r * np.sqrt(rng.uniform(0, 1, n))
    return x + d * np.cos(a), y + d * np.sin(a)

def main():
    tag = sys.argv[1]
    kind = sys.argv[2] if len(sys.argv) > 2 else 'nat'
    G = pd.read_csv(os.path.join(ROOT, 'data', 'processed', 'skorowidz1921', f'{tag}_geocoded.csv'))
    G = G[G['pop'].fillna(0) > 0]
    if 'part_of' in G:
        G = G[G.part_of.isna()]          # parts printed under a locality are in its numbers
    loc = G[G.quality.isin(OK)]
    pw = gpd.read_file(os.path.join(ROOT, 'data', 'processed', 'powiats_1934.gpkg')).to_crs(3035)
    vname, voiv, vol, *only = VOLUMES[tag.split('_')[0]]
    area = pw[pw.voiv == voiv]
    if only:
        area = area[area.powiat.isin(only[0])]
    xmin, ymin, xmax, ymax = area.total_bounds
    panels = [p for p in PANELS[kind] if p[0] in G and G[p[0]].fillna(0).sum() > 0]
    nc = 4
    nr = int(np.ceil(len(panels) / nc))
    asp = (ymax - ymin) / (xmax - xmin)
    ph = 16 / nc * asp + 0.55                       # panel height incl. its two-line title
    H = ph * nr + 1.3                               # + figure title and footer
    fig, axes = plt.subplots(nr, nc, figsize=(16, H))
    axes = np.atleast_1d(axes).ravel()
    rng = np.random.default_rng(1921)
    tot_all = G['pop'].sum()
    for ax, (col, lab) in zip(axes, panels):
        area.boundary.plot(ax=ax, color='#c2c2c2', linewidth=0.5)
        xs, ys = [], []
        for r in loc.itertuples():
            v = getattr(r, col)
            if not v or np.isnan(v):
                continue
            n = int(v // DOT + (rng.uniform() < (v % DOT) / DOT))   # unbiased rounding
            if n:
                a, b = dots(r.x, r.y, n, r.pop, rng)
                xs.append(a); ys.append(b)
        if xs:
            ax.scatter(np.concatenate(xs), np.concatenate(ys), s=1.0, color=DOTC, linewidths=0, alpha=0.75)
        n_all = G[col].fillna(0).sum()
        n_loc = loc[col].fillna(0).sum()
        ax.set_title(f'{lab}\n{n_all:,.0f} people ({100 * n_all / tot_all:.1f} %); '
                     f'{100 * (1 - n_loc / max(n_all, 1)):.0f} % not located',
                     fontsize=10, loc='left', color=INK)
        ax.set_xlim(xmin - 5000, xmax + 5000); ax.set_ylim(ymin - 5000, ymax + 5000)
        ax.set_aspect('equal'); ax.set_axis_off()
    for ax in axes[len(panels):]:
        ax.set_axis_off()
    fig.text(0.01, 1 - 0.15 / H, f'{vname}, 1921 census by locality: {TITLES[kind]} declared',
             fontsize=16, fontweight='bold', va='top')
    fig.text(0.01, 1 - 0.5 / H, f'One dot = {DOT} people, spread around the locality\'s position (dot positions within '
             'a locality are illustrative). Lines: powiats, 1934 boundaries.',
             fontsize=10.5, color=INK2, va='top')
    fig.text(0.01, 0.12 / H, f'Source: GUS, Skorowidz miejscowości RP, {vol}, OCR verified row by row '
             '(population = men + women = Σ religion = Σ nationality); places located with GeoNames (CC BY). '
             'Provisional.', fontsize=8, color=INK2)
    fig.subplots_adjust(left=0.01, right=0.99, top=1 - 1.25 / H, bottom=0.4 / H, wspace=0.03,
                        hspace=0.55 / (ph - 0.55))
    od = os.path.join(ROOT, 'outputs', 'maps'); os.makedirs(od, exist_ok=True)
    out = os.path.join(od, f'skorowidz1921_{tag}_{kind}.png')
    fig.savefig(out, dpi=170)
    print('written', out, f'; located population {loc["pop"].sum() / tot_all:.1%}')

if __name__ == '__main__':
    main()
