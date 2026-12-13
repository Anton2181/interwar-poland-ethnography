"""Noncommercial research only. See research/galicia1939/README.md."""
import numpy as np
import pandas as pd

from galicia_trial import crosswalk, OUT, GROUPS
from scenario_ranges import ALL

CATEGORIES = ['pl','ukr','jew']


def pairs():
    data = crosswalk(False)
    fields = ['powiat','record','name','town','quality','hromada_pl','povit_id','hromada_id',
              'page','marks','qid_ref','lat','lon','distance_m','model_pop','pop_total',
              'pop_ratio','strict','latyn','ref_pl','ref_ukr','ref_jew']
    result = data[fields].copy()
    for scenario in ALL:
        total = data[[scenario+'_'+g for g in GROUPS]].sum(axis=1)
        if total.le(0).any():
            raise ValueError('Missing scenario population')
        for group in CATEGORIES:
            field = scenario+'_'+group
            result[field] = 100*data[field]/total
    return result.sort_values(['powiat','record'])


def compare(data, overall_only=False):
    samples = [('all',data)] if overall_only else [('all',data),('strict',data[data.strict]),
               ('strict_exact',data[data.strict & data.quality.eq('exact')]),
               ('town',data[data.town]),('rural',data[~data.town])]
    results = []
    for sample,rows in samples:
        if rows.empty:
            continue
        for group in CATEGORIES:
            low = rows['ref_'+group]
            high = low if group=='jew' else low+rows.latyn
            for scenario in ALL:
                share = rows[scenario+'_'+group]
                outside = share-share.clip(lower=low,upper=high)
                results.append(dict(sample=sample,group=group,scenario=scenario,
                    communities=len(rows),districts=rows.powiat.nunique(),
                    gap_excluding_pp=(share-low).abs().mean(),gap_including_pp=(share-high).abs().mean(),
                    outside_pp=outside.abs().mean(),signed_outside_pp=outside.mean(),
                    district_mean_pp=outside.abs().groupby(rows.powiat).mean().mean(),
                    weighted_pp=np.average(outside.abs(),weights=rows.pop_total)))
    return pd.DataFrame(results)


def map_gaps(data, filename='scenario_gaps.png'):
    import geopandas as gpd
    import matplotlib.pyplot as plt
    from matplotlib.colors import LinearSegmentedColormap
    from galicia1939 import DATA
    boundaries = gpd.read_file(DATA/'powiats_1934.gpkg').to_crs(3035)
    boundaries = boundaries[boundaries.powiat.isin(data.powiat)]
    pts = gpd.GeoDataFrame(data,geometry=gpd.points_from_xy(data.lon,data.lat),crs=4326).to_crs(3035)
    cmap = LinearSegmentedColormap.from_list('gap',['#862a20','#e88854','#e1e3da','#50a7b8','#064668'])
    fig, axes = plt.subplots(2,2,figsize=(14,9),facecolor='#faf9f4')
    fig.subplots_adjust(left=.04,right=.96,bottom=.22,top=.84,wspace=.06,hspace=.25)
    fig.text(.045,.938,'Galicia   /   1931 model and 1939 community estimates',size=22,weight='bold',color='#153743')
    fig.text(.045,.898,f'{len(data):,} matched communities   ·   {data.powiat.nunique()} district outlines   ·   Each dot represents one candidate match',size=12)
    for col,(scenario,title) in enumerate([('best','Central scenario'),('minority_max','Minority maximum')]):
        for i,(group,label) in enumerate([('pl','Polish'),('ukr','Ukrainian')]):
            ax = axes[i,col]
            low = data['ref_'+group]
            share = data[scenario+'_'+group]
            gap = share-share.clip(lower=low,upper=low+data.latyn)
            boundaries.plot(ax=ax,facecolor='#eeeee8',edgecolor='#b5bdbb',linewidth=.45)
            dots = ax.scatter(pts.geometry.x,pts.geometry.y,s=9,c=gap,cmap=cmap,vmin=-20,vmax=20)
            ax.set_title(f'{title}   /   {label}',loc='left',color='#153743',weight='bold')
            ax.text(0,.06,f'Mean absolute gap\n{gap.abs().mean():.2f} pp',transform=ax.transAxes,size=10)
            ax.axis('off')
    bar = fig.colorbar(dots,cax=fig.add_axes([.28,.157,.44,.018]),orientation='horizontal',extend='both')
    bar.set_ticks([-20,-10,0,10,20])
    fig.text(.26,.16,'Lower in model',ha='right')
    fig.text(.74,.16,'Higher in model')
    fig.text(.5,.088,'Gap in percentage points from the nearest edge of the 1939 range. Zero includes shares inside the range.',ha='center')
    fig.text(.5,.063,'Each range allows none to all Latynnyky in the named group. Empty areas have no matched point.',ha='center')
    fig.text(.5,.021,'Kubijovyč (1983) via kavryn  ·  CC BY-NC 4.0   /   Wikidata via Geomelon   /   Kiljański 1934 boundaries',ha='center',size=9)
    fig.savefig(OUT/filename,dpi=150)
    plt.close(fig)


if __name__ == '__main__':
    data = pairs()
    data.round(6).to_csv(OUT/'scenario_pairs.csv',index=False)
    compare(data).round(6).to_csv(OUT/'scenario_comparison.csv',index=False)
    map_gaps(data)
