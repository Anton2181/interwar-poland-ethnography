"""District differences in estimated Polish mother tongue by settlement type."""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import BoundaryNorm, ListedColormap
from matplotlib.patches import Patch
import geopandas as gpd
import pandas as pd
from validate_urban import ROOT, OUT


def main():
    data = pd.read_csv(OUT/'area_estimates.csv')
    data['pct'] = 100 * data.lang_pl / data.population
    table = data.pivot(index='powiat', columns='area', values='pct')
    table['gap'] = table.urban - table.rural
    table['method'] = data[data.area.eq('urban')].set_index('powiat').area_method
    districts = gpd.read_file(ROOT/'data/processed/powiats_1934.gpkg').to_crs(3035)
    geo = districts.dropna(subset=['voiv']).merge(table, how='left', on='powiat',validate='1:1')
    if geo.gap.count() != len(table):
        raise ValueError('Missing district on area map')
    colors = ['#903b22','#cc7544','#f2bf89','#f5f2df','#a4d5cc','#419891','#09555e']
    bins = [-101,-30,-15,-5,5,15,30,101]
    fig,ax = plt.subplots(figsize=(9,10))
    geo.plot(ax=ax,color='#d9dee4',edgecolor='white',linewidth=.45)
    geo.dropna(subset=['gap']).plot(ax=ax,column='gap',cmap=ListedColormap(colors),
        norm=BoundaryNorm(bins,7),edgecolor='white',linewidth=.45)
    geo.dissolve(by='voiv').boundary.plot(ax=ax,color='#435764',linewidth=.6)
    marks = geo[geo.method.isin(['partial','provisional'])].representative_point()
    marks.plot(ax=ax,markersize=13,color='#192c43',edgecolor='white',linewidth=.5)
    ax.axis('off')
    fig.suptitle('Polish mother tongue in towns and countryside',weight='bold',y=.975,fontsize=18)
    fig.text(.5,.925,'Estimated town share minus rural share in percentage points, 1931',ha='center',fontsize=12)
    fig.text(.5,.89,'Brown indicates a higher rural share. Teal indicates a higher town share.',ha='center',fontsize=10)
    labels = ['< −30','−30 to −15','−15 to −5','−5 to +5','+5 to +15','+15 to +30','≥ +30','No split']
    fig.legend(handles=[Patch(color=c,label=t) for c,t in zip(colors+['#d9dee4'],labels)],
               loc='lower center',bbox_to_anchor=(.5,.045),ncol=4,frameon=False)
    fig.text(.5,.026,'Dots mark partial or provisional splits. GUS census and model v2 on 1934 district boundaries (Kiljański).',
             ha='center',fontsize=9)
    fig.subplots_adjust(left=.01,right=.99,top=.87,bottom=.115)
    fig.savefig(ROOT/'outputs/maps/area_language_gap.png',dpi=180)


if __name__ == '__main__':
    main()
