"""Static maps for a model version (powiat level, 1931).

  outputs/maps/<tag>_group_shares_best.png    share of each group, best estimate
  outputs/maps/<tag>_group_shares_literal.png same, census as published (for comparison)
  outputs/maps/<tag>_uncertainty.png          low-high range (percentage points)

Usage: python make_maps_v0.py [v0|v1|v2]   (reads data/processed/model_<tag>_identity.csv)
"""
import os, sys
import numpy as np, pandas as pd, geopandas as gpd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import BoundaryNorm, ListedColormap
from matplotlib.patches import Patch

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, os.path.dirname(__file__))
from model_v0 import GROUP_NAMES
from scenario_ranges import national_totals

INK, INK2, GRID = '#191919', '#666666', '#c2c2c2'
BLUE = ['#e9f2fd', '#b6d5f8', '#84b9f3', '#519ced', '#2370cd', '#1757ac', '#0e3d7e']
BINS = [0, 1, 5, 10, 25, 50, 75, 100]
ORANGE = ['#fde6d8', '#f9c3a3', '#f5a072', '#f47230', '#c95413', '#8f3a0c']
UBINS = [0, 1, 2.5, 5, 10, 20, 100]
PANELS = ['pl', 'ukr', 'bel', 'polesian', 'jew', 'de', 'lit', 'ru']
plt.rcParams.update({'font.family': 'DejaVu Sans', 'text.color': INK, 'axes.edgecolor': 'none'})

def load(tag):
    g = gpd.read_file(os.path.join(ROOT, 'data', 'processed', 'powiats_1934.gpkg')).to_crs(3035)
    regions = os.path.join(ROOT, 'data', 'raw', 'external', 'kiljanski_interwar_db',
                           'geo', 'regions.geojson')
    reg = (gpd.read_file(regions).to_crs(3035) if os.path.exists(regions)
           else g.dropna(subset=['voiv']).dissolve(by='voiv'))
    ident = pd.read_csv(os.path.join(ROOT, 'data', 'processed', f'model_{tag}_identity.csv'))
    return g, reg, ident

def panel_grid(title, subtitle):
    fig, axes = plt.subplots(2, 4, figsize=(16, 9.8))
    fig.patch.set_facecolor('white')
    fig.text(0.012, 0.985, title, fontsize=16, fontweight='bold', va='top')
    fig.text(0.012, 0.952, subtitle, fontsize=10.5, color=INK2, va='top')
    return fig, axes.ravel()

def draw(ax, g, reg, col, cmap, norm, label):
    g.plot(column=col, ax=ax, cmap=cmap, norm=norm, edgecolor='white', linewidth=0.15)
    reg.boundary.plot(ax=ax, color=INK2, linewidth=0.45)
    ax.set_axis_off()
    ax.set_title(label, fontsize=10.5, loc='left', color=INK)

def legend(fig, colors, bins, unit, y=0.075):
    handles = [Patch(facecolor=c, edgecolor='none',
                     label=f'{bins[i]:g}–{bins[i+1]:g}{unit}') for i, c in enumerate(colors)]
    fig.legend(handles=handles, loc='lower center', ncol=len(handles), frameon=False,
               fontsize=9.5, bbox_to_anchor=(0.5, y - 0.03), handlelength=1.6, labelcolor=INK2)

def shares_map(g, reg, ident, scen, out, title, subtitle, tag):
    w = ident.pivot_table(index='powiat', columns='group', values=scen)
    tot = w.sum(axis=1)
    sh = w.div(tot, axis=0) * 100
    gg = g.merge(sh, left_on='powiat', right_index=True, how='left')
    cmap, norm = ListedColormap(BLUE), BoundaryNorm(BINS, len(BLUE))
    nat = national_totals(ident)
    fig, axes = panel_grid(title, subtitle)
    for ax, k in zip(axes, PANELS):
        n = nat.loc[k]
        lab = f'{GROUP_NAMES[k]}\n{n[scen]/1e6:.2f} M'
        if scen != 'literal':
            lab += f'   (range {n.low/1e6:.2f}–{n.high/1e6:.2f} M)'
        draw(ax, gg, reg, k, cmap, norm, lab)
    legend(fig, BLUE, BINS, ' %')
    fig.text(0.012, 0.012, 'Powiats, administrative state 1 Oct 1934. Boundaries & 1931 margins: Kiljański '
             f'Interwar Poland DB (MIT). Model {tag}, provisional.', fontsize=8, color=INK2, ha='left')
    fig.subplots_adjust(left=0.01, right=0.99, top=0.86, bottom=0.09, wspace=0.02, hspace=0.22)
    fig.savefig(out, dpi=170)
    plt.close(fig)

def uncertainty_map(g, reg, ident, out, tag):
    tot = ident.pivot_table(index='powiat', columns='group', values='best').sum(axis=1)
    rng = ident.assign(r=ident.high - ident.low).pivot_table(index='powiat', columns='group', values='r')
    pp = rng.div(tot, axis=0) * 100
    gg = g.merge(pp, left_on='powiat', right_index=True, how='left')
    cmap, norm = ListedColormap(ORANGE), BoundaryNorm(UBINS, len(ORANGE))
    fig, axes = panel_grid(f'How uncertain is each group\'s share? (model {tag}, 1931)',
                           'Width of the range across the three scenarios and both Ukrainian–Belarusian split '
                           'variants, in percentage points of the powiat population.')
    for ax, k in zip(axes, PANELS):
        draw(ax, gg, reg, k, cmap, norm, GROUP_NAMES[k])
    legend(fig, ORANGE, UBINS, ' pp')
    fig.subplots_adjust(left=0.01, right=0.99, top=0.86, bottom=0.09, wspace=0.02, hspace=0.22)
    fig.savefig(out, dpi=170)
    plt.close(fig)

def main():
    tag = sys.argv[1] if len(sys.argv) > 1 else 'v0'
    g, reg, ident = load(tag)
    od = os.path.join(ROOT, 'outputs', 'maps'); os.makedirs(od, exist_ok=True)
    shares_map(g, reg, ident, 'best', os.path.join(od, f'{tag}_group_shares_best.png'),
               f'Interwar Poland, 1931: population share by group, best estimate (model {tag})',
               'Religion-anchored reallocation of the 1931 census (mother tongue × religion). '
               'Ranges include the three scenarios and both Ukrainian–Belarusian split variants.', tag)
    shares_map(g, reg, ident, 'literal', os.path.join(od, f'{tag}_group_shares_literal.png'),
               'Interwar Poland, 1931: population share by mother tongue, census as published',
               'Jews = Yiddish + Hebrew speakers; "Polesians" = język tutejszy. Baseline for comparison with the model.', tag)
    uncertainty_map(g, reg, ident, os.path.join(od, f'{tag}_uncertainty.png'), tag)
    print('written', os.listdir(od))

if __name__ == '__main__':
    main()
