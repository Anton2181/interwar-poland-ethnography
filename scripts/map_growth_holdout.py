"""Map point errors for the rural growth experiment."""
import geopandas as gpd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import BoundaryNorm, ListedColormap
from matplotlib.patches import Patch
import pandas as pd

from growth_holdout import ROOT, OUT


def main():
    data = pd.read_csv(OUT/'growth_holdout.csv')
    districts = gpd.read_file(ROOT/'data/processed/powiats_1934.gpkg').to_crs(3035)
    colors = ['#9d3621','#d87a4a','#c5c6bf','#409696','#075a6a']
    cmap = ListedColormap(colors)
    norm = BoundaryNorm([-float('inf'),-15,-5,5,15,float('inf')],5)
    fig,axes = plt.subplots(1,2,figsize=(14,9),facecolor='#faf9f5')
    fig.subplots_adjust(left=.025,right=.975,bottom=.15,top=.81,wspace=.02)
    fig.text(.045,.925,'Predicting rural population in 1931',weight='bold',fontsize=23,color='#173148')
    fig.text(.045,.877,'Each dot is a municipality held out with its 10 km square. Colour shows prediction error as a percentage of the published count.',fontsize=12)
    for ax,method,label in zip(axes,['pooled','pooled_local'],['District growth','District growth and nearby median']):
        districts.plot(ax=ax,color='#f2efe6',edgecolor='#d4cfc5',linewidth=.45)
        errors=data[method]-data.pop31
        order=errors.abs().div(data.pop31).sort_values().index
        ax.scatter(data.x.loc[order],data.y.loc[order],c=(100*errors/data.pop31).loc[order],
                   s=5,cmap=cmap,norm=norm,linewidths=0)
        ax.set_axis_off()
        ax.set_title(label,fontsize=15,weight='bold',color='#173148')
        ax.text(.5,-.015,f'Absolute error {100*errors.abs().sum()/data.pop31.sum():.2f}%   ·   Bias {100*errors.sum()/data.pop31.sum():+.2f}%',
                ha='center',transform=ax.transAxes,fontsize=11)
    labels=['Under by >15%','Under by 5–15%','Within 5%','Over by 5–15%','Over by ≥15%']
    fig.legend(handles=[Patch(color=c,label=t) for c,t in zip(colors,labels)],loc='lower center',
               ncol=5,bbox_to_anchor=(.5,.063),frameon=False,fontsize=11)
    fig.text(.5,.034,f'{len(data):,} GUS rural returns on 1932 boundaries. Errors below maps use total observed population as denominator. Blank areas lack eligible observations.',
             ha='center',fontsize=10,color='#465865')
    fig.savefig(ROOT/'outputs/maps/growth_holdout.png',dpi=180)
    plt.close(fig)


if __name__=='__main__':
    main()
