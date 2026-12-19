"""Show provincial variation in the effect of using building counts."""
import geopandas as gpd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import pandas as pd

from gmina_growth import voiv_key
from growth_holdout import ROOT, OUT


def main():
    scores = pd.read_csv(OUT/'index_growth_scores.csv')
    wide = scores[scores.section.eq('all')].pivot(index='region', columns='method', values='wape')
    gain = (wide.pooled - wide.blend).drop('All').sort_values()
    gain.index = gain.index.str.removeprefix('Woj. ').str.capitalize()
    shapes = gpd.read_file(ROOT/'data/processed/powiats_1934.gpkg').to_crs(3035)
    shapes['key'] = shapes.voiv.map(voiv_key)
    provinces = shapes.dissolve('key')
    provinces['gain'] = gain.rename(index=voiv_key)
    assert provinces.gain.count() == len(gain)
    fig, (ax, bars) = plt.subplots(1, 2, figsize=(14, 8), width_ratios=[1.35, 1],
                                   facecolor='#faf9f5')
    fig.subplots_adjust(left=.025, right=.94, bottom=.14, top=.81, wspace=.32)
    fig.text(.04,.91,'Where do building counts improve population estimates?', size=21,
             weight='bold', color='#173148')
    fig.text(.04,.855,'1931 rural municipalities and manor districts   /   Change in weighted absolute error, percentage points', size=13)
    colors = {voiv_key(key): '#11746e' if val > 0 else '#b84a2a' for key,val in gain.items()}
    provinces.plot(ax=ax, color=[colors.get(key,'#dad8cf') for key in provinces.index],
                   edgecolor='white', linewidth=1)
    ax.set_axis_off()
    bars.set_facecolor('none')
    bars.barh(gain.index, gain, color=list(colors.values()), height=.65)
    bars.axvline(0, color='#173148', linewidth=.8)
    for i, val in enumerate(gain):
        bars.text(val + (.12 if val > 0 else -.12), i, f'{val:+.2f}', va='center',
                  ha='left' if val > 0 else 'right', size=10)
    bars.set_xlim(-4.3,7.5)
    bars.spines[:].set_visible(False)
    bars.set_xticks([])
    bars.tick_params(axis='y', length=0, labelsize=11)
    fig.text(.04,.085,'Teal means lower error with the blend. Orange means lower error with district growth alone. Grey areas lack provincial scores.', size=11)
    fig.text(.04,.045,'GUS provisional municipal index  •  Five folds within each district and unit type  •  Province outlines from the 1934 district map', color='#465865', size=10)
    fig.savefig(ROOT/'outputs/maps/index_growth.png', dpi=160)
    plt.close(fig)


if __name__ == '__main__':
    main()
