"""Test a town Polish-language constraint while preserving mapped district counts."""
from pathlib import Path
import numpy as np
import pandas as pd

from gmina_growth import key, load_index, section_of, unit_of, voiv_key
from model_v0 import checked_fit, GROUPS

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'outputs/validation'
FIELDS = ['literal_'+k for k in GROUPS]


def calibrate(values, town, share):
    """Preserve every settlement total and each district group total."""
    if GROUPS[0] != 'pl' or not 0 <= share <= 1:
        raise ValueError('Invalid share or column order')
    initial = np.stack([values[town].sum(axis=0),values[~town].sum(axis=0)])
    totals = initial.sum(axis=1)
    pl = totals[0]*share
    remaining = totals - np.array([pl,initial[:,0].sum()-pl])
    if remaining.min() < 0 or remaining[1] > totals[1]:
        raise ValueError('Infeasible town constraint')
    # Preserve the urban/rural odds ratios among non-Polish groups.
    other = checked_fit(initial[:,1:]+1e-6,remaining,initial[:,1:].sum(axis=0))
    result = np.zeros_like(values,dtype=float)
    for i, mask in enumerate([town,~town]):
        targets = np.r_[totals[i]-remaining[i],other[i]]
        result[mask] = checked_fit(values[mask]+1e-6,values[mask].sum(axis=1),targets)
    return result


def town_matches(frame):
    records = frame[frame.pop21.gt(0)].copy()
    records['record'] = records.index+1
    records['nk'] = records.name.map(key)
    records['unit'] = records.powiat.map(unit_of)
    records['vk'] = records.voiv.map(voiv_key)
    towns = records[section_of(records)[0].eq('towns')]
    ref = load_index().query("section=='towns'")
    keys = ['unit','vk','nk','pop21']
    return towns.drop_duplicates(keys,keep=False).merge(
        ref.drop_duplicates(keys,keep=False)[keys+['pop31']],on=keys,validate='1:1')


def main():
    frame = pd.read_csv(ROOT/'data/processed/localities_1931_downscaled.csv',low_memory=False)
    towns = town_matches(frame)
    short = pd.read_csv(ROOT/'research/short1931/districts.csv').query("status=='paired'").set_index('powiat')
    observed = pd.read_csv(OUT/'urban_languages.csv').pivot(index='powiat',columns='language',values='observed')
    rows, points = [], []
    for district, matched in towns.groupby('powiat'):
        if district not in short.index:
            continue
        target = short.loc[district]
        ratio = matched.pop31.sum()/target.urban_pop
        if not .98 <= ratio <= 1.02:
            continue
        local = frame[frame.powiat.eq(district)]
        mask = (local.index+1).isin(matched.record)
        values = local[FIELDS].to_numpy(dtype=float)
        share = target.urban_pl/target.urban_pop
        fitted = calibrate(values,mask,share)
        pop = values[mask].sum()
        original = values[mask].sum(axis=0)/pop
        revised = fitted[mask].sum(axis=0)/pop
        row = dict(powiat=district,voiv=local.voiv.iloc[0],towns=int(mask.sum()),
                   index_pop=matched.pop31.sum(),urban_pop=target.urban_pop,mapped_town_pop=pop,
                   original_pl_pct=100*original[0],target_pl_pct=100*share,
                   revised_pl_pct=100*revised[0],change_pp=100*(share-original[0]))
        if district in observed.index:
            truth = observed.loc[district]
            for group,columns in [('jew',['yi','he']),('de',['de']),('ukr',['ukr','rus'])]:
                j = GROUPS.index(group)
                row['observed_'+group] = 100*truth[columns].sum()/truth.sum()
                row['original_'+group] = 100*original[j]
                row['revised_'+group] = 100*revised[j]
        rows.append(row)
        part = pd.DataFrame(fitted,columns=GROUPS)
        part.insert(0,'town',mask)
        part.insert(0,'record',local.index+1)
        part.insert(0,'powiat',district)
        points.append(part)
    scores = pd.DataFrame(rows)
    scores = scores.round(6)
    scores.to_csv(OUT/'town_calibration.csv',index=False)
    pd.concat(points).round(7).to_csv(OUT/'town_sensitivity.csv',index=False)
    print(len(scores),scores.change_pp.abs().mean())
    for group in ['jew','de','ukr']:
        diff = scores[['original_'+group,'revised_'+group]].sub(scores['observed_'+group],axis=0).abs().round(6)
        print(group, diff.mean().to_dict(), (diff.iloc[:,1]<diff.iloc[:,0]).sum())


if __name__ == '__main__':
    main()
