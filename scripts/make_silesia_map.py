"""Upper Silesia, gmina by gmina: how German, before and after the partition.

Three panels on the same scale, one dot per 1931 gmina at its seat (area by
its 1931 people):
  1910  German as mother tongue, share of all people (Prussian census, by
        commune: plebiscite1921.py, plebiscite_gminas.py);
  1921  votes for Germany, share of the votes for either side (plebiscite;
        out-voters, born there and living in Germany, included);
  1931  Germans in the corrected estimate, best scenario
        (downscale_localities.py): the powiat's total is the model's, its
        spread over the gminas follows the mean log-odds of the two panels
        before it.
Katowice and Chorzów (city counties) are one point each in the estimate and
are left out here, as are gminas without a 1910/1921 match (hollow dots).

Usage: python make_silesia_map.py
Output: outputs/maps/silesia_german_1910_1921_1931.png
"""
import os, re
import numpy as np, pandas as pd, geopandas as gpd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
POWIATS = {'KATOWICKI': 'katowicki', 'LUBLINIECKI': 'lubliniecki', 'PSZCZYŃSKI': 'pszczynski',
           'RYBNICKI': 'rybnicki', 'ŚWIĘTOCHŁOWICKI': 'swietochlowicki', 'TARNOGÓRSKI': 'tarnogorski'}
CITIES = ['KATOWICE (MIASTO)', 'CHORZÓW']
BINS = [0, .02, .05, .10, .20, .40, 1.0001]
LABELS = ['under 2 %', '2–5 %', '5–10 %', '10–20 %', '20–40 %', '40 % and over']
RAMP = ['#84b9f3', '#519ced', '#257de0', '#1b64be', '#0f4a96', '#0e3d7e']   # blue 250-700
INK, INK2, RULE = '#1f1f1f', '#5c5c5c', '#c8c8c8'


def main():
    L = pd.read_csv(os.path.join(ROOT, 'data', 'processed', 'localities_1931_downscaled.csv'), low_memory=False)
    L = L[L.powiat.isin(list(POWIATS)) & (L.vol == '(gmina 1931)')].copy()
    L['unit'] = L.powiat.map(POWIATS)
    L['gname'] = L.gmina
    grp = [c for c in L.columns if re.fullmatch(r'best_[a-z]+', c)]
    L['de31'] = L.best_de / L[grp].sum(axis=1)
    g = pd.read_csv(os.path.join(ROOT, 'data', 'processed', 'plebiscite1921', 'gminas.csv'))
    g['de10'] = g.de10 / np.maximum(g.tot10, g.pl10 + g.de10)
    g['de21'] = g.v_de / (g.v_pl + g.v_de)
    L = L.merge(g[['unit', 'name', 'de10', 'de21']].rename(columns={'de10': 's10', 'de21': 's21', 'name': 'gname'}),
                on=['unit', 'gname'], how='left')
    pw = gpd.read_file(os.path.join(ROOT, 'data', 'processed', 'powiats_1934.gpkg')).to_crs(3035)
    area = pw[pw.powiat.isin(list(POWIATS) + CITIES)]
    ctx = pw[pw.voiv.notna()]
    xmin, ymin, xmax, ymax = area.total_bounds
    pad = 6000
    size = 6 + 260 * np.sqrt(L.pop31_gmina / L.pop31_gmina.max())

    fig, axes = plt.subplots(1, 3, figsize=(15, 7.2))
    panels = [('s10', '1910: German mother tongue', 'Prussian census, share of all people'),
              ('s21', '1921: votes for Germany', 'plebiscite, share of the votes cast for either side'),
              ('de31', '1931: Germans, corrected estimate', 'best scenario; powiat totals from the model')]
    for ax, (col, title, sub) in zip(axes, panels):
        ctx.boundary.plot(ax=ax, color=RULE, linewidth=0.5)
        area.boundary.plot(ax=ax, color=INK2, linewidth=0.8)
        have = L[col].notna()
        ax.scatter(L.x[~have], L.y[~have], s=size[~have], facecolors='none', edgecolors=INK2, linewidths=0.6)
        c = pd.cut(L[col], BINS, labels=False, right=False)
        for k in range(len(RAMP)):
            m = have & (c == k)
            ax.scatter(L.x[m], L.y[m], s=size[m], color=RAMP[k], edgecolors='white', linewidths=0.6, zorder=3)
        ax.set_xlim(xmin - pad, xmax + pad); ax.set_ylim(ymin - pad, ymax + pad)
        ax.set_aspect('equal'); ax.set_axis_off()
        ax.set_title(title, loc='left', fontsize=12, color=INK, pad=18)
        ax.text(0, 1.01, sub, transform=ax.transAxes, fontsize=8.5, color=INK2, va='bottom')
    for p, (x, y) in zip(area.powiat, zip(area.representative_point().x, area.representative_point().y)):
        if p in POWIATS:
            axes[0].text(x, y, p.title().replace('Ś', 'Ś'), fontsize=7, color=INK2, ha='center', va='center',
                         zorder=4, alpha=0.9)
    hand = [Line2D([], [], marker='o', linestyle='', markersize=8, markerfacecolor=c, markeredgecolor='white',
                   label=l) for c, l in zip(RAMP, LABELS)]
    hand.append(Line2D([], [], marker='o', linestyle='', markersize=8, markerfacecolor='none',
                       markeredgecolor=INK2, label='no 1910/1921 match'))
    fig.legend(handles=hand, loc='lower center', bbox_to_anchor=(0.5, 0.045), ncol=7, frameon=False, fontsize=9,
               title='German share of the gmina (dot area: people in 1931)', title_fontsize=9)
    fig.suptitle('Polish Upper Silesia by 1931 gmina: how German, 1910, 1921 and 1931', x=0.012, ha='left',
                 fontsize=14, color=INK)
    fig.text(0.012, 0.012, 'Sources: Dziewulski, Les résultats du plébiscite en Haute-Silésie (1921), tableau III '
             '(1910 census by commune, Gemeindelexikon; votes, Bulletin officiel); GUS, Skorowidz gmin 1931, part 2; '
             'corrected estimate of this project. Cities of Katowice and Chorzów not shown.',
             fontsize=7.5, color=INK2)
    fig.subplots_adjust(left=0.01, right=0.99, top=0.86, bottom=0.15, wspace=0.03)
    out = os.path.join(ROOT, 'outputs', 'maps', 'silesia_german_1910_1921_1931.png')
    fig.savefig(out, dpi=150)
    print('written', out, f'{L.s10.notna().sum()} of {len(L)} gminas matched')


if __name__ == '__main__':
    main()
