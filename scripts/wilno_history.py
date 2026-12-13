"""Audit 1897 mother tongues independently of the 1931 identity model."""
from pathlib import Path
import geopandas as gpd
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.cm import ScalarMappable
from matplotlib.colors import Normalize

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'research/wilno'
LABELS = {'Vilensky':'Vilna','Disnensky':'Disna','Lidsky':'Lida','Oshmyansky':'Oshmyany',
          'Sventsiany':'Švenčionys','Troksky':'Trakai','Vileysky':'Vileyka'}


def historical():
    facts = pd.read_csv(OUT/'language1897.csv')
    if not facts.loc[:,'lt':'other'].sum(axis=1).eq(facts['pop']).all():
        raise ValueError('Check historical totals')
    facts['district'] = facts.source.str.split('/VIL/').str[-1].str.split('/').str[0]
    areas = facts[facts.level=='district'].set_index('district')
    governorate = pd.read_csv(ROOT/'data/processed/census1897_language_uezd.csv')
    checks = governorate[governorate.reg.eq(87)].set_index('language').both
    for field,label in zip(['pop','lt','be','pl','jewish','ru'],
                           ['TOTAL','Lithuanian','Belarusian','Polish','Jewish','Great Russian']):
        if areas[field].sum() != checks[label]:
            raise ValueError(label)
    remainder = areas.loc[:,'pop':'other'] - facts[facts.level=='town'].groupby('district').sum(numeric_only=True)
    if remainder.isna().any().any() or (remainder<0).any().any():
        raise ValueError('Check town membership')
    remainder.to_csv(OUT/'outside_listed_towns.csv')
    pw = gpd.read_file(OUT/'districts1897.geojson').to_crs(3035)
    pw['unit'] = pw.Name_RU + ' уезд'
    merged = pw.merge(areas.reset_index(),on='unit',validate='1:1')
    if len(merged)!=len(areas):
        raise ValueError('Unmatched boundaries')
    return merged


def main():
    areas = historical()
    fig,axes = plt.subplots(2,2,figsize=(11,11))
    for ax,col,title in zip(axes.flat,['lt','be','pl','jewish'],['Lithuanian','Belarusian','Polish','Jewish (census label)']):
        pct = areas[col]/areas['pop']*100
        areas.plot(ax=ax,column=pct,cmap='YlGnBu',vmin=0,vmax=100,edgecolor='#687989',linewidth=.75)
        for i,row in areas.iterrows():
            pt=row.geometry.representative_point()
            ax.text(pt.x,pt.y,LABELS[row.district]+'\n'+f'{pct[i]:.1f}%',ha='center',va='center',
                    fontsize=9,color='white' if pct[i]>52 else '#18344a')
        ax.axis('off')
        ax.set_title(title,fontsize=15,weight='bold')
    fig.subplots_adjust(left=.03,right=.97,bottom=.14,top=.89,hspace=.16,wspace=.02)
    fig.suptitle('Vilna governorate  •  Mother tongue in 1897',fontsize=20,y=.975)
    fig.text(.5,.925,'District shares include towns. These boundaries predate Central Lithuania.',ha='center',fontsize=12)
    fig.colorbar(ScalarMappable(norm=Normalize(0,100),cmap='YlGnBu'),cax=fig.add_axes([.24,.088,.52,.014]),orientation='horizontal')
    fig.text(.5,.03,'1897 Russian census via K. Konopatov and history_stats  ·  RISTAT historical GIS  ·  Shares in percent',ha='center',fontsize=10)
    fig.savefig(OUT/'language1897.png',dpi=150)
    plt.close(fig)


if __name__ == '__main__':
    main()
