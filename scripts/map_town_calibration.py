"""Show the correction needed to reproduce 1931 town Polish-language shares."""
import geopandas as gpd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap, BoundaryNorm
from matplotlib.patches import Patch
import pandas as pd
from town_calibration import ROOT, OUT


def main():
    data = pd.read_csv(OUT/'town_calibration.csv')
    shape = gpd.read_file(ROOT/'data/processed/powiats_1934.gpkg').to_crs(3035)
    sample = shape.merge(data,on='powiat',validate='m:1')
    if len(sample) != len(data):
        raise ValueError('Check town validation polygons')
    palette = ['#9e4034','#ce7655','#efbd93','#d9d3be','#98c6ba','#3c9287','#175d60']
    bins = [-101,-10,-5,-2,2,5,10,101]
    fig,(ax,bars) = plt.subplots(1,2,figsize=(14,8),gridspec_kw={'width_ratios':[1.45,1]})
    fig.patch.set_facecolor('#fcfbf7')
    fig.text(.055,.923,'Polish mother tongue in towns, 1931',fontsize=23,color='#12393c',weight='bold')
    fig.text(.055,.875,'Published share minus settlement estimate, in percentage points    •    Positive values indicate underestimation.',fontsize=12)
    shape.plot(ax=ax,color='#e4e6e4',edgecolor='white',linewidth=.45)
    sample.plot(ax=ax,column='change_pp',cmap=ListedColormap(palette),
                norm=BoundaryNorm(bins,len(palette)),edgecolor='white',linewidth=.5)
    shape.dissolve(by='voiv').boundary.plot(ax=ax,color='#677d80',linewidth=.4)
    ax.axis('off')
    labels=['<−10','−10 to −5','−5 to −2','±2','2 to 5','5 to 10','≥10']
    ax.legend(handles=[Patch(color=c,label=t) for c,t in zip(palette,labels)],
              loc='upper center',bbox_to_anchor=(.5,.01),ncol=7,frameon=False,
              fontsize=8,handlelength=1,columnspacing=.8,handletextpad=.4)
    extreme = data.loc[data.change_pp.abs().nlargest(12).index].iloc[::-1]
    bars.set_facecolor('none')
    bars.set_xlim(-38,38)
    bars.axvline(0,color='#899895',lw=.8)
    for i,rec in enumerate(extreme.itertuples()):
        v = rec.change_pp
        bars.barh(i,v,color=palette[0 if v<0 else -1],height=.48)
        bars.text(1 if v<0 else -1,i,rec.powiat.title(),ha='left' if v<0 else 'right',va='center',fontsize=10)
        bars.text(v+(1 if v>0 else -1),i,f'{v:+.1f}',ha='left' if v>0 else 'right',va='center',fontsize=10)
    bars.set_title('Largest differences by district',loc='left',fontsize=14,color='#12393c',pad=10)
    bars.set_xticks([])
    bars.set_yticks([])
    bars.spines[:].set_visible(False)
    fig.subplots_adjust(left=.035,right=.97,top=.795,bottom=.18,wspace=.07)
    fig.text(.055,.077,f'{len(data)} districts with {data.towns.sum()} matched towns. Grey districts lack a qualifying comparison. Shading describes towns only.',fontsize=10)
    fig.text(.055,.041,'GUS census and municipal index  •  1934 district boundaries from Kiljański  •  Literal language scenario before calibration',fontsize=9,color='#53666a')
    fig.savefig(ROOT/'outputs/maps/town_calibration.png',dpi=155)
    plt.close(fig)


if __name__ == '__main__':
    main()
