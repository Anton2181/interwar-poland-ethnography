"""Show held-out urban Polish-language predictions and their signed errors."""
import geopandas as gpd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import BoundaryNorm, ListedColormap
from matplotlib.patches import Patch
import pandas as pd

from validate_urban import ROOT, OUT


def main():
    scores = pd.read_csv(OUT/'urban_polish_holdout.csv')
    districts = gpd.read_file(ROOT/'data/processed/powiats_1934.gpkg').to_crs(3035)
    geo = districts.dropna(subset=['voiv']).merge(scores, how='left', on=['powiat','voiv'], validate='1:1')
    valid = geo.dropna(subset=['regional_cv_pct'])
    if len(valid) != len(scores):
        raise ValueError('Unmatched validation geography')
    borders = geo.dissolve(by='voiv').boundary
    fig, axes = plt.subplots(1, 3, figsize=(16, 7.3), facecolor='#faf9f5')
    fig.suptitle('Polish mother tongue among urban residents in 1931', fontsize=21,
                 fontweight='bold', color='#173b43', y=.96)
    fig.text(.5,.885, f'{len(scores)} districts   •   Each prediction uses training data from other provinces only',
             ha='center', color='#455960', fontsize=13)
    for ax, col, title in zip(axes, ['observed_pct','regional_cv_pct','regional_cv_error_pp'],
                               ['Published share','Predicted share','Prediction minus published share']):
        error = col.endswith('_pp')
        if error:
            edges = [-101,-5,-1,1,5,101]
            labels = ['<−5','−5 to −1','±1','1 to 5','≥5']
            colors = ['#9b3429','#e89764','#f4e4b7','#78bcc7','#24538b']
        else:
            edges = [0,20,40,60,80,101]
            labels = ['0–20','20–40','40–60','60–80','80–100']
            colors = ['#d3e6dc','#94c8b7','#47a496','#196f71','#103e50']
        geo.plot(ax=ax, color='#dadbde', edgecolor='white', linewidth=.4)
        valid.plot(ax=ax, column=col, cmap=ListedColormap(colors), norm=BoundaryNorm(edges,5),
                   edgecolor='white', linewidth=.45)
        borders.plot(ax=ax, color='#556572', linewidth=.55)
        ax.axis('off')
        ax.set_title(title, fontsize=14, color='#173b43')
        ax.legend(handles=[Patch(color=c,label=t) for c,t in zip(colors,labels)], ncol=5,
                  title='Percentage points' if error else 'Percent', frameon=False,
                  fontsize=9, handlelength=1, columnspacing=.8, loc='upper center',
                  bbox_to_anchor=(.5,.015))
    fig.subplots_adjust(left=.01,right=.99,top=.81,bottom=.18,wspace=.015)
    fig.text(.5,.035,'Grey districts lack a matched pair of returns. Shading describes towns within each district.   •   GUS 1931 abridged census   •   Kiljański 1934 boundaries',
             ha='center', color='#455960', fontsize=10)
    fig.savefig(ROOT/'outputs/maps/urban_polish_holdout.png',dpi=150)
    plt.close(fig)


if __name__ == '__main__':
    main()
