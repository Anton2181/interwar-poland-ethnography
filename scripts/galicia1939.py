"""Noncommercial research comparison only. See research/galicia1939/README.md."""
from pathlib import Path
import hashlib

import pandas as pd
import geopandas as gpd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import gmina_growth as gg

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'research/galicia1939'
DATA = ROOT / 'data/processed'
BLOBS = {'within':'302b126250ccff554bec0a1d5d58f21e841dcba3',
         'beyond':'d117f13844b8d2a724bca9cc676fbf72294c15f2'}
# District names keyed by the book's povit_id, including partial districts.
UNITS = """
BRZOZOWSKI BRZEŻAŃSKI BÓBRECKI BORSZCZOWSKI BRODZKI BUCZACKI CZORTKOWSKI DOBROMILSKI DOLIŃSKI DROHOBYCKI
GORLICKI HORODEŃSKI GRÓDECKI JAROSŁAWSKI JASIELSKI JAWOROWSKI KAŁUSKI KAMIONECKI KOŁOMYJSKI KOPYCZYNIECKI
KROŚNIEŃSKI KOSOWSKI ŁAŃCUCKI LESKI LUBACZOWSKI LWÓW LWOWSKI MOŚCISKI NADWÓRNIAŃSKI NOWOSĄDECKI
NOWOTARSKI PRZEMYSKI PRZEMYŚLAŃSKI PODHAJECKI RADZIECHOWSKI RAWSKI ROHATYŃSKI RUDECKI SAMBORSKI SANOCKI
SKAŁACKI ŚNIATYŃSKI SOKALSKI STANISŁAWOWSKI STRYJSKI TREMBOWELSKI TARNOPOLSKI TŁUMACKI TURCZAŃSKI ZALESZCZYCKI
ZBARASKI ZBOROWSKI ZŁOCZOWSKI ŻÓŁKIEWSKI ŻYDACZOWSKI NIŻAŃSKI PRZEWORSKI RZESZOWSKI
""".split()


def read_source(scope):
    path = OUT / (scope + '.csv')
    raw = path.read_bytes()
    if hashlib.sha1(f'blob {len(raw)}\0'.encode() + raw).hexdigest() != BLOBS[scope]:
        raise ValueError(f'Check upstream version for {scope}')
    return pd.read_csv(path).assign(scope=scope)


def check(d):
    cols = list(d.filter(regex='^pop_'))
    errors = []
    for _, g in d.groupby('scope'):
        for i, row in g.iterrows():
            def compare(kind, col, expected):
                if row[col] != expected:
                    errors.append([row.scope,kind,row.level,row.povit_id,row.hromada_id,
                                   row.part_id,i+2,col,row[col],expected,row[col]-expected,row.page])
            compare('ROW_TOTAL_MISMATCH','pop_total',row[cols[1:]].sum())
        for level, child, keys in [('povit','hromada',['povit_id']),
                                   ('hromada','part',['povit_id','hromada_id'])]:
            sums = g[g.level==child].groupby(keys)[cols].sum()
            for i, row in g[g.level==level].iterrows():
                key = row.povit_id if level=='povit' else (row.povit_id,row.hromada_id)
                if key in sums.index:
                    for col in cols:
                        compare(level.upper()+'_AGG_MISMATCH',col,sums.loc[key,col])
    return pd.DataFrame(errors,columns=['scope','errorType','level','povit_id','hromada_id','part_id',
                                        'error_row','error_col','value','expected','diff','page'])


def main():
    d = pd.concat([read_source(s) for s in BLOBS])
    errors = check(d)
    errors.to_csv(OUT/'checks.csv',index=False)
    print(errors.groupby(['scope','errorType']).size())
    boundaries = gpd.read_file(DATA/'powiats_1934.gpkg').to_crs(3035)
    boundaries = boundaries[boundaries.voiv.isin(['KRAKOWSKIE','LWOWSKIE','STANISŁAWOWSKIE','TARNOPOLSKIE'])]
    names = {p.split(' (')[0]:p for p in boundaries.powiat}
    d['powiat'] = d.povit_id.map({i:names[u] for i,u in enumerate(UNITS,1)})
    if d.powiat.isna().any():
        raise ValueError('Missing district')
    d['nr'] = d.index + 2
    d['flag'] = d.scope.eq('within') & d.nr.isin(errors.error_row)
    totals = d[d.level=='povit'].copy()
    totals.to_csv(OUT/'districts.csv',index=False)
    h = d[d.level=='hromada'].copy()
    h['nk'] = h.hromada_pl.map(gg.key)
    keys = ['powiat','nk']
    ref = pd.read_csv(DATA/'wikidata_places.csv')
    ref = ref[ref.powiat.isin(boundaries.powiat)]
    h['ambiguous'] = h.duplicated(keys,keep=False) | h.nk.isin(gg.GENERIC) | h.nk.eq('')
    h = h.merge(ref.drop_duplicates(keys,keep=False)[keys+['qid','lat','lon','modern']],on=keys,how='left',validate='m:1')
    h.loc[h.ambiguous,['qid','lat','lon','modern']] = None
    h.to_csv(OUT/'communities.csv',index=False)
    pts = h[h.qid.notna() & ~h.flag].copy()
    print(h.groupby('scope').qid.count(),len(pts))
    pts = gpd.GeoDataFrame(pts,geometry=gpd.points_from_xy(pts.lon,pts.lat),crs=4326).to_crs(3035)
    fig,axes = plt.subplots(2,1,figsize=(11,10))
    for ax,col,title in zip(axes,['pop_ua','pop_latyn'],['Ukrainians (pop_ua only)','Latynnyky']):
        boundaries[boundaries.powiat.isin(totals.powiat)].plot(ax=ax,facecolor='#f4f3ef',edgecolor='#a1acae',linewidth=.45)
        points = ax.scatter(pts.geometry.x,pts.geometry.y,c=100*pts[col]/pts.pop_total,
                            cmap='viridis',s=8,vmin=0,vmax=100)
        ax.axis('off')
        ax.set_title(title,loc='left',fontsize=13)
        fig.colorbar(points,ax=ax,shrink=.75,label='Community share (%)')
    fig.suptitle('Galicia  •  Kubijovyč’s estimates for 1 January 1939',fontsize=18,y=.975)
    fig.text(.5,.925,f'{len(pts):,} candidate locations   ·   Both source sections   ·   Blank areas have no mapped estimate',ha='center')
    fig.subplots_adjust(top=.87,bottom=.09,hspace=.19,left=.04,right=.98)
    fig.text(.5,.035,'Kubijovyč (1983), transcribed by kavryn (CC BY-NC 4.0)   ·   Wikidata via Geomelon   ·   Kiljański 1934 districts',ha='center',fontsize=9)
    fig.savefig(OUT/'comparison.png',dpi=150)
    plt.close(fig)


if __name__ == '__main__':
    main()
