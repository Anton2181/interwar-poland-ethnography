"""Show where changing the test geography changes the growth comparison."""
import geopandas as gpd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
import pandas as pd

from growth_stability import ROOT, OUT, KEYS, GRIDS
from gmina_growth import unit_of, voiv_key


def main():
    shapes = gpd.read_file(ROOT/'data/processed/powiats_1934.gpkg').to_crs(3035)
    shapes['vk'] = shapes.voiv.map(voiv_key)
    shapes['unit'] = shapes.powiat.map(unit_of)
    stats = pd.read_csv(OUT/'growth_stability.csv')
    stats['label'] = 'Mixed or tied'
    stats.loc[stats.better.eq(len(GRIDS)),'label'] = 'Nearby growth always better'
    stats.loc[stats.worse.eq(len(GRIDS)),'label'] = 'Uniform growth always better'
    shapes = shapes.merge(stats,on=KEYS,how='left',validate='m:1')
    shapes['label'] = shapes.label.fillna('No common test records')
    colors = {'Nearby growth always better':'#00796f','Uniform growth always better':'#b14b28',
              'Mixed or tied':'#d7c8a9','No common test records':'#edf0ef'}
    fig,ax = plt.subplots(figsize=(9,11),facecolor='#fffdfa')
    fig.subplots_adjust(left=.03,right=.97,top=.88,bottom=.15)
    shapes.plot(ax=ax,color=shapes.label.map(colors),edgecolor='white',linewidth=.65)
    shapes.dissolve().boundary.plot(ax=ax,color='#47585a',linewidth=.8)
    ax.set_axis_off()
    fig.text(.5,.947,'How stable is the rural growth comparison?',ha='center',
             fontsize=21,weight='bold',color='#173148')
    fig.text(.5,.907,'1931 population allocation · eight test grids · same municipalities in every comparison',
             ha='center',fontsize=12)
    fig.legend(handles=[Patch(color=c,label=f'{k} ({shapes.label.eq(k).sum()})') for k,c in colors.items()],
               loc='lower center',bbox_to_anchor=(.5,.075),ncol=2,frameon=False,fontsize=11)
    fig.text(.5,.034,'Better means lower summed absolute error at fixed test totals. Small differences count.\nGUS municipal returns on 1932 boundaries, displayed by 1934 district.',
             ha='center',fontsize=10,color='#47585a')
    fig.savefig(ROOT/'outputs/maps/growth_stability.png',dpi=180)
    plt.close(fig)


if __name__=='__main__':
    main()
