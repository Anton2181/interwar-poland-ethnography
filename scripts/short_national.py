"""Reconcile abridged 1931 returns with the harmonised district base."""
from pathlib import Path
import pandas as pd
import geopandas as gpd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import BoundaryNorm, ListedColormap
from matplotlib.patches import Patch

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'research/short1931'


def split_cities(source, base):
    """Separate city pages only for independently verified city districts."""
    source = source.copy()
    cities = base[base.powiat.str.endswith(' (MIASTO)') | base.powiat.isin(['CHORZÓW','SOSNOWIEC'])]
    for row in source[source.stratum.eq('C')].itertuples():
        matched = cities[cities.pop31.eq(row.pop) & cities.lang31_pl.eq(row.pl)
                         & cities.rel31_rc.eq(row.rc)]
        if len(matched) == 1:
            source.at[row.Index,'county'] = f"{row.county.split('@')[0]}@{int(row.page)}"
    return source


def reconcile(source, base):
    source = split_cities(source, base)
    rows = []
    for county, group in source.groupby('county'):
        row = dict(county=county, pages='|'.join(str(int(x)) for x in group.page.dropna().unique()),
                   residual=group['read'].eq('residual').any(), pop=group['pop'].sum())
        city = len(group) == 1 and group.stratum.iloc[0] == 'C'
        if group.stratum.eq('R').sum() != int(not city) or group.stratum.eq('T').sum() > 1:
            raise ValueError(county)
        for area, part in group.groupby(group.stratum.eq('R').map({True:'rural',False:'urban'})):
            for field in ['pop','pl','rc']:
                row[f'{area}_{field}'] = part[field].sum(min_count=len(part))
        possible = base[base.pop31.eq(row['pop']) & base.lang31_pl.eq(group.pl.sum(min_count=len(group)))
                        & base.rel31_rc.eq(group.rc.sum(min_count=len(group)))]
        if len(possible) != 1:
            row['status'] = 'review'
        else:
            row['powiat'] = possible.iloc[0].powiat
            row['status'] = 'city only' if city else 'paired' if 'urban_pop' in row else 'rural only'
        rows.append(row)
    result = pd.DataFrame(rows)
    if result.powiat.dropna().duplicated().any():
        raise ValueError('Non-unique district link')
    for area in ['urban','rural']:
        result[area+'_pct'] = 100 * result[area+'_pl'] / result[area+'_pop']
    result['difference_pp'] = result.urban_pct - result.rural_pct
    return result


def audit_pooled(margins, result, base):
    pooled = margins.loc[margins.area_method.isin(['pooled','provisional']), ['powiat','voiv']]
    singles = result[result.status.isin(['city only','rural only'])][['powiat','county','status']]
    singles = singles.rename(columns={'status':'reason'})
    review = pd.read_csv(OUT/'review_links.csv')
    links = pd.concat([singles, review], ignore_index=True)
    audit = pooled.merge(links, how='left', validate='1:1')
    audit.loc[audit.voiv.eq('M. ST. WARSZAWA'),'reason'] = 'city only'
    if audit.reason.isna().any():
        raise ValueError('Classify new pooled districts before mapping')
    audit['scope'] = audit.reason.map({'city only':'city','rural only':'rural'}).fillna('review')
    audit = audit.merge(result.drop(columns=['powiat']), on='county',how='left',validate='m:1')
    audit = audit.merge(base[['powiat','pop31','lang31_pl','rel31_rc']],validate='1:1')
    for key, field in [('pop','pop31'),('pl','lang31_pl'),('rc','rel31_rc')]:
        # Source minus harmonised base. Missing strata in single-area units are structural.
        reported = audit[['urban_'+key,'rural_'+key]].sum(axis=1,min_count=1)
        audit[key+'_delta'] = reported - audit[field]
    return audit[['powiat','scope','reason','county','pages','pop31','pop_delta','pl_delta','rc_delta']]


def main():
    source = pd.read_csv(OUT/'strata.csv')
    base = pd.read_csv(ROOT/'data/processed/powiat_base_1931.csv')
    result = reconcile(source, base)
    result.round(5).to_csv(OUT/'districts.csv',index=False)
    paired = result[result.status.eq('paired')]
    margins = pd.read_csv(ROOT/'outputs/validation/district_margins.csv')
    audit_pooled(margins, result, base).round(4).to_csv(OUT/"pooled.csv",index=False)
    print(result.status.value_counts(), paired.merge(margins).area_method.value_counts())
    districts = gpd.read_file(ROOT/'data/processed/powiats_1934.gpkg').to_crs(3035)
    geo = districts.dropna(subset=['voiv']).merge(paired,how='left',on='powiat',validate='1:1')
    assert geo.difference_pp.count() == len(paired)
    fig, axes = plt.subplots(1,2,figsize=(13,7.6))
    colors = ['#e1f3eb','#a3dcc9','#56b3ac','#257e91','#144562']
    bins = [0,20,40,60,80,101]
    for ax, area in zip(axes,['urban','rural']):
        geo.plot(ax=ax,color='#e4e6ea',edgecolor='white',linewidth=.35)
        geo.dropna(subset=['difference_pp']).plot(ax=ax,column=area+'_pct',cmap=ListedColormap(colors),
            norm=BoundaryNorm(bins,5),edgecolor='white',linewidth=.35)
        geo.dissolve(by='voiv').boundary.plot(ax=ax,color='#576977',linewidth=.5)
        ax.set_title('Towns and cities' if area=='urban' else 'Countryside',weight='bold')
        ax.axis('off')
    fig.suptitle('Polish as mother tongue in the 1931 short census results',weight='bold',fontsize=18)
    fig.text(.5,.91,f'{len(paired)} districts matched on population, Polish language and Roman Catholic totals',ha='center')
    fig.legend(handles=[Patch(color=c,label=t) for c,t in zip(colors+['#e4e6ea'],
        ['<20%','20–40%','40–60%','60–80%','80–100%','No matched pair'])],ncol=6,loc='lower center',bbox_to_anchor=(.5,.04),frameon=False)
    fig.text(.5,.018,'GUS short results via politest  •  1934 district boundaries  •  Each panel shows the district-wide share for that stratum.',ha='center',fontsize=9)
    fig.subplots_adjust(left=.01,right=.99,wspace=.02,top=.84,bottom=.12)
    fig.savefig(OUT/'polish_language.png',dpi=180)


def benchmark():
    import model_v0 as model
    import numpy as np
    detailed = model.load_powiat_tables()
    results = []
    for name, rows in model.national_returns().items():
        if name not in detailed:
            continue
        table = detailed[name]
        r, l = table['total']
        observed = table['urban']
        if r is None or observed[0] is None:
            continue
        estimate = model.national_areas(rows, r, l)
        row = dict(powiat=name)
        for key, actual, fitted, total in zip(['religion','language'],observed,estimate,[r,l]):
            for method, values in [('pooled',total*actual.sum()/total.sum()), ('abridged',fitted)]:
                row[key+'_'+method] = 50*np.abs(actual-values).sum()/actual.sum()
        results.append(row)
    result = pd.DataFrame(results)
    result.round(6).to_csv(OUT/'validation.csv',index=False)
    print(len(result), result.mean(numeric_only=True))


if __name__ == '__main__':
    main()
    benchmark()
