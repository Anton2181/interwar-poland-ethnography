"""Static companion to the atlas's Central Lithuania reference layer."""
import geopandas as gpd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import pandas as pd
from wilno import DATA, DISTRICTS, OUT


def main():
    pw = gpd.read_file(DATA / 'powiats_1934.gpkg').to_crs(3035)
    pw = pw[pw.powiat.isin(DISTRICTS)]
    fig, ax = plt.subplots(figsize=(8, 10), facecolor='#fffdf8')
    pw.plot(ax=ax, color='#f4f1e7', edgecolor='#516363', linewidth=.8)
    for layer, label, color, size, marker in [
        ('reference', 'Modern places', '#227974', 4, 'o'),
        ('1921_review', '1921 leads', '#bc491f', 13, 's'),
        ('municipalities', '1931 municipal seats', '#ffce53', 45, 'o')]:
        d = pd.read_csv(OUT / f'wilno_{layer}.csv')
        ax.scatter(d.x,d.y,c=color,s=size,marker=marker,label=f'{label} ({len(d):,})',
                   edgecolors='#503819' if size==45 else 'none', linewidths=.9)
    refs = pd.read_csv(OUT / 'wilno_reference.csv')
    for name in ['Wilno','Troki','Oszmiana','Święciany','Smorgonie']:
        point = refs[refs.modern==name].iloc[0]
        ax.annotate(name, (point.x,point.y), xytext=(6,6),textcoords='offset points',
                    fontsize=10,weight='bold',color='#173739',
                    bbox=dict(facecolor='white',alpha=.9,edgecolor='none',pad=2))
    ax.set_axis_off()
    fig.suptitle('Central Lithuania and the Wilno region',y=.97,fontsize=19,weight='bold',color='#183e41')
    fig.text(.5,.925,'Four 1934 districts  •  Reference locations only',ha='center',fontsize=12)
    fig.legend(loc='lower center',bbox_to_anchor=(.5,.053),ncol=3,frameon=False,markerscale=1.6)
    fig.text(.5,.03,'GUS census records  ·  Kiljański boundaries  ·  GeoNames  ·  Wikidata via Geomelon',ha='center',fontsize=9)
    fig.subplots_adjust(left=.02,right=.98,top=.91,bottom=.1)
    fig.savefig(OUT.parent / 'maps/wilno_reference.png',dpi=180)
    plt.close(fig)


if __name__ == '__main__':
    main()
