"""Map the scope and district errors of the urban language benchmark."""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import BoundaryNorm, ListedColormap
from matplotlib.patches import Patch
import geopandas as gpd
import pandas as pd

from validate_urban import ROOT, OUT


def main():
    districts = gpd.read_file(ROOT / 'data/processed/powiats_1934.gpkg').to_crs(3035)
    scores = pd.read_csv(OUT / 'urban_errors.csv')
    g = districts.dropna(subset=['voiv']).merge(scores[['powiat', 'pooled', 'separate']],
                                                how='left', on='powiat', validate='1:1')
    if g.separate.count() != len(scores):
        raise ValueError('Missing district geometry')
    g['gain'] = g.pooled - g.separate
    borders = g.dissolve(by='voiv').boundary
    fig, axes = plt.subplots(1, 2, figsize=(13, 8))
    fig.suptitle('How well can district totals predict urban language shares?',
                 fontsize=18, y=.96, weight='bold')
    fig.text(.5, .895, f'{len(scores)} districts with verified town and countryside data   •   '
             'Grey districts lack a complete comparison', ha='center', color='#425265')
    panels = [
        ('separate', 'Error with separate town and rural estimates',
         [0, 1, 3, 5, 10, 100], ['#bee3dc','#74beb4','#348d91','#1c5878','#182959'],
         ['<1','1–3','3–5','5–10','≥10']),
        ('gain', 'Improvement over the pooled estimate',
         [-101,-2,-.25,.25,2,101], ['#ac4027','#f19b69','#efe3b6','#68b9ae','#12685f'],
         ['<−2','−2 to −0.25','±0.25','0.25 to 2','≥2'])]
    for ax, (col, title, bins, colors, labels) in zip(axes, panels):
        g.plot(ax=ax, color='#e5e9ec', edgecolor='white', linewidth=.35)
        g.dropna(subset=[col]).plot(column=col, ax=ax, cmap=ListedColormap(colors),
                                    norm=BoundaryNorm(bins, len(colors)), edgecolor='white', linewidth=.4)
        borders.plot(ax=ax, linewidth=.45, color='#627180')
        ax.set_title(title, fontsize=13)
        ax.axis('off')
        ax.legend(handles=[Patch(color=c, label=l) for c,l in zip(colors, labels)],
                  ncol=5, frameon=False, loc='upper center', bbox_to_anchor=(.5,.015),
                  fontsize=9, handlelength=1, columnspacing=1.1, title='Percentage points')
    fig.subplots_adjust(left=.025, right=.975, wspace=.04, top=.83, bottom=.16)
    fig.text(.5,.04,'1931 census  •  1934 district boundaries (Kiljański)  •  '
             'Error is half the sum of absolute differences in language shares.', ha='center', fontsize=10)
    fig.savefig(ROOT / 'outputs/maps/urban_validation.png', dpi=160)
    plt.close(fig)
    methods = pd.read_csv(OUT / 'district_margins.csv')
    scope = pd.read_csv(ROOT / 'research/short1931/pooled.csv').set_index('powiat').scope
    methods.loc[methods.powiat.isin(scope[scope != 'review'].index), 'area_method'] = 'single'
    from build_geopackage import WARSAW
    districts.loc[districts.voiv == 'M. ST. WARSZAWA', 'powiat'] = WARSAW
    areas = districts.merge(methods[['powiat', 'area_method']], on='powiat', how='left')
    fig, ax = plt.subplots(figsize=(9, 9.6))
    areas.plot(ax=ax, color='white', edgecolor='#aab4bf', linewidth=.35)
    legend = []
    for code, label, color in [('observed', 'Religion and language', '#164664'),
                                ('joint', 'Religion only', '#c66722'),
                                ('abridged', 'Matched short returns', '#a84852'),
                                ('partial', 'Selected short-return fields', '#716a22'),
                                ('short', 'Religion and grouped languages', '#7b5294'),
                                ('language', 'Language only', '#318879'),
                                ('single', 'City or rural only', '#a8bbc8'),
                                ('provisional', 'Provisional split', '#e7bf47')]:
        subset = areas[areas.area_method == code]
        subset.plot(ax=ax, color=color, edgecolor='white', linewidth=.45)
        count = methods.area_method.eq(code).sum()
        legend.append(Patch(color=color, label=f'{label}  ({count})'))
    borders.plot(ax=ax, color='#475967', linewidth=.55)
    ax.axis('off')
    fig.suptitle('Town and countryside evidence in the 1931 model',
                 fontsize=17, weight='bold', y=.96)
    fig.text(.5, .91, 'Area margins used to fit district language and religion tables',
             ha='center', color='#425265')
    fig.legend(handles=legend, loc="lower center", ncol=2, frameon=False,
               bbox_to_anchor=(.5,.048))
    fig.text(.5,.035,'1934 boundaries (Kiljański)   •   Warsaw counted once   •   White indicates no estimate',
             ha='center', fontsize=9)
    fig.subplots_adjust(left=.03, right=.97, top=.88, bottom=.16)
    fig.savefig(ROOT / 'outputs/maps/area_methods.png', dpi=160)
    plt.close(fig)


if __name__ == '__main__':
    main()
