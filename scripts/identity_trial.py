"""Test urban and rural identity patterns while preserving mapped margins."""
import numpy as np
import pandas as pd

from model_v0 import checked_fit, GROUPS
from town_calibration import ROOT, OUT, town_matches

FIELDS = ['best_'+g for g in GROUPS]


def allocate(values, town, model):
    """Fit two area rows, then each location within the corresponding row."""
    totals = values.sum(axis=1)
    masks = [town, ~town]
    area_totals = np.array([totals[m].sum() for m in masks])
    if min(area_totals) <= 0 or np.any(model < 0) or np.any(values < 0):
        raise ValueError('Need positive area totals and nonnegative group counts')
    targets = checked_fit(model + 1e-6,area_totals,values.sum(axis=0))
    output = np.zeros_like(values,dtype=float)
    for i, mask in enumerate(masks):
        output[mask] = checked_fit(values[mask]+1e-6,totals[mask],targets[i])
    return output


def leaders(values):
    rounded = np.rint(values*10)
    return rounded == rounded.max(axis=1,keepdims=True)


def main():
    source = pd.read_csv(ROOT/'data/processed/localities_1931_downscaled.csv',low_memory=False)
    towns = town_matches(source).set_index('record')
    sample = pd.read_csv(OUT/'town_calibration.csv')
    areas = pd.read_csv(OUT/'area_identity.csv').query("scenario=='best'").set_index(['powiat','area'])
    parts, report = [], []
    for row in sample.itertuples():
        local = source[source.powiat.eq(row.powiat)]
        ids = local.index+1
        mask = ids.isin(towns.index)
        if mask.sum()!=row.towns or towns.loc[ids[mask],'pop31'].sum()!=row.index_pop:
            raise ValueError(f'Stale town set for {row.powiat}')
        model = areas.loc[row.powiat].loc[['urban','rural'],GROUPS].to_numpy()
        before = local[FIELDS].to_numpy()
        after = allocate(before,mask,model)
        parts.append(pd.DataFrame(after,columns=GROUPS).assign(
            record=ids,powiat=row.powiat,town=mask))
        for i, group in enumerate([mask,~mask]):
            target = model[i]/model[i].sum()
            mapped = before[group].sum()
            initial = before[group].sum(axis=0)/mapped
            trial = after[group].sum(axis=0)/mapped
            report.append(dict(powiat=row.powiat,area=['urban','rural'][i],records=group.sum(),
                mapped=mapped,model=model[i].sum(),original_gap_pp=50*np.abs(initial-target).sum(),
                trial_gap_pp=50*np.abs(trial-target).sum(),
                reallocated=.5*np.abs(after[group]-before[group]).sum(),
                changed_leaders=(leaders(after[group])!=leaders(before[group])).any(axis=1).sum()))
    pd.concat(parts).sort_values('record').round(6).to_csv(OUT/'identity_trial_points.csv',index=False)
    pd.DataFrame(report).round(6).to_csv(OUT/'identity_trial.csv',index=False)


if __name__ == '__main__':
    main()
