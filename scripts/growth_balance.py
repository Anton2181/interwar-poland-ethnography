"""Can spatial growth improve allocation of a known total across withheld units?"""
import pandas as pd

from growth_trial import ROOT, OUT, reference_pool, factors
from gmina_growth import voiv_key, unit_of


def allocate(train, test):
    """Only the sum of held-out counts enters the allocation."""
    total = test.pop31.sum()
    result = factors(train,test.drop(columns='pop31'))
    result['uniform'] = total*result.pop21/result.pop21.sum()
    weights = result.pop21*(result.pooled+result.local)/2
    result['spatial'] = total*weights/weights.sum()
    return result.assign(pop31=test.pop31,held_out=len(test),squares=test.block.nunique())


def evaluate(refs, east=0, north=0, slope=2):
    ix = ((refs.x-east)//10000).astype(int)
    iy = ((refs.y-north)//10000).astype(int)
    refs = refs.assign(block=ix.astype(str)+'_'+iy.astype(str),fold=(ix+slope*iy)%5)
    parts = []
    for _,district in refs.groupby(['vk','unit']):
        # Assign intact squares to five folds independently of the census returns.
        folds = district.fold
        for fold,test in district.groupby(folds):
            train = district[folds.ne(fold) & ~district.nk.isin(test.nk)]
            if len(test)>=2 and len(train)>=5:
                parts.append(allocate(train,test).assign(fold=fold))
    return pd.concat(parts).sort_values('index_row').drop(columns='nk')


def summarize(rows):
    results = []
    for (vk,unit),group in rows.groupby(['vk','unit']):
        uniform = (group.uniform-group.pop31).abs().sum()
        spatial = (group.spatial-group.pop31).abs().sum()
        total = group.pop31.sum()
        results.append(dict(vk=vk,unit=unit,records=len(group),folds=group.fold.nunique(),
                            population=total,uniform_error=uniform,spatial_error=spatial,
                            improvement_pp=100*(uniform-spatial)/total))
    return pd.DataFrame(results)


if __name__=='__main__':
    refs,_ = reference_pool(pd.read_csv(ROOT/'outputs/coverage/municipal_points.csv'))
    rows = evaluate(refs)
    trial = pd.read_csv(OUT/'growth_trial.csv')
    districts = set(trial.powiat)
    keys = {(voiv_key(r.voiv),unit_of(r.powiat)) for r in pd.read_csv(
        ROOT/'data/processed/localities_1931_downscaled.csv',usecols=['voiv','powiat']).drop_duplicates().itertuples()
        if r.powiat in districts}
    rows['trial_district'] = [(v,u) in keys for v,u in zip(rows.vk,rows.unit)]
    summary = summarize(rows)
    rows.round(6).to_csv(OUT/'growth_balance_points.csv',index=False)
    summary.round(6).to_csv(OUT/'growth_balance.csv',index=False)
    for label,subset in [('all',rows),('trial districts',rows[rows.trial_district])]:
        scores = summarize(subset)
        print(label,len(subset),len(scores),scores.population.sum(),
              (scores.improvement_pp>1e-6).sum(),(scores.improvement_pp< -1e-6).sum(),
              100*scores[['uniform_error','spatial_error']].sum()/scores.population.sum())
