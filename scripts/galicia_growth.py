"""Compare spatial growth estimates over two periods. Research only, CC BY-NC 4.0."""
import pandas as pd
from pyproj import Transformer

from growth_holdout import ROOT, predict, score

OUT = ROOT/'research/galicia1939'
PERIODS = [('1921-1931','pop21','pop31'),('1931-1939','pop31','pop_total')]
BANDS = ['1-499','500-999','1000-1999','2000+']


def panel():
    rows = pd.read_csv(OUT/'rural_index.csv').dropna(subset=['qid'])
    coords = pd.read_csv(ROOT/'data/processed/wikidata_places.csv',usecols=['qid','lat','lon','voiv'])
    rows = rows.merge(coords[coords.qid.isin(rows.qid)],on='qid',how='left',validate='1:1')
    if rows[['lat','lon','voiv']].isna().any().any():
        raise ValueError('Missing community coordinates')
    rows['x'],rows['y'] = Transformer.from_crs(4326,3035,always_xy=True).transform(rows.lon,rows.lat)
    rows['block'] = (rows.x//10000).astype(int).astype(str)+'_'+(rows.y//10000).astype(int).astype(str)
    return rows


def estimate(rows, period, start, end):
    d = rows[['povit_id','hromada_id','name','qid','voiv','powiat','marks','block','x','y',start,end]]
    d = d.rename(columns={start:'pop21',end:'pop31','powiat':'unit'}).copy()
    d['index_row'] = range(len(d))
    result = predict(d)
    result['size_band'] = pd.cut(result.pop21,[0,500,1000,2000,float('inf')],right=False,labels=BANDS)
    result['period'] = period
    return result.drop(columns=['index_row','x','y']).rename(
        columns={'pop21':'start_population','pop31':'observed','unit':'powiat'})


def summarize(rows):
    parts = []
    for period, group in rows.groupby('period'):
        for label,subset in [('All',group),('Unmarked',group[group.marks.isna()]),
                             *group.groupby('size_band',observed=True)]:
            summary = score(subset.rename(columns={'observed':'pop31'}))
            parts.append(summary[summary.region.eq('All')].drop(columns='region').assign(
                period=period,sample=label,districts=subset.powiat.nunique()))
    return pd.concat(parts,ignore_index=True)


def regularity(rows):
    """Describe how nearly a common growth factor reproduces the reported totals."""
    results = []
    for period, group in rows.groupby('period'):
        for label,subset in [('All',group),*group.groupby('powiat')]:
            err = (subset.observed-subset['median']).abs()
            results.append(dict(period=period,district=label,records=len(subset),
                multiples_of_ten=int(subset.observed.mod(10).eq(0).sum()),
                within_five=int(err.le(5).sum()),within_ten=int(err.le(10).sum()),
                median_absolute_error=err.median(),
                above_five_pct=100*(err-5).clip(lower=0).sum()/subset.observed.sum()))
    return pd.DataFrame(results)


if __name__=='__main__':
    data = panel()
    rows = pd.concat([estimate(data,*period) for period in PERIODS],ignore_index=True)
    scores = summarize(rows)
    regularity(rows).round(4).to_csv(OUT/'growth_regularity.csv',index=False)
    rows.round(4).to_csv(OUT/'growth_predictions.csv',index=False)
    scores.round(4).to_csv(OUT/'growth_scores.csv',index=False)
    print(scores[scores.method.isin(['pooled','pooled_local'])][
        ['period','sample','method','records','districts','wape','bias']].round(2).to_string(index=False))
