"""Compare leaders after combining all records at each atlas position."""
import numpy as np
import pandas as pd

from plurality_changes import ROOT, OUT, ALL, ESTIMATES, GROUPS

COLS = [s+'_'+g for s in ALL for g in GROUPS]


def classify(counts):
    cube = counts.reshape(len(counts),len(ALL),len(GROUPS))
    if (cube.sum(axis=2)<=0).any():
        raise ValueError('Missing population for a plurality comparison')
    leaders = cube == cube.max(axis=2,keepdims=True)
    # One bit per group preserves exact ties at the atlas's displayed precision.
    codes = leaders @ (1 << np.arange(len(GROUPS)))
    estimates = codes[:,[ALL.index(s) for s in ESTIMATES]]
    status = np.where(np.ptp(estimates,axis=1)>0,'varies',
                      np.where(codes[:,ALL.index('literal')]!=estimates[:,0],'baseline_only','same'))
    return codes, status


def compare_points(frame):
    values = np.rint(frame[COLS].to_numpy()*10).astype(np.int64)
    positions = frame.groupby(['x','y'],sort=False)
    ids = positions.ngroup().to_numpy()
    combined = np.zeros((positions.ngroups,len(COLS)),dtype=np.int64)
    np.add.at(combined,ids,values)
    codes, status = classify(combined)
    individual, single_status = classify(values)
    result = positions.size().rename('records').reset_index()
    result['first_record'] = positions.head(1).index.to_numpy()+1
    result['status'] = status
    result['varying_records'] = np.bincount(ids[single_status=='varies'],minlength=len(result))
    result['different_leader_records'] = np.bincount(
        ids[(individual!=codes[ids]).any(axis=1)],minlength=len(result))
    labels = {code:'|'.join(g for j,g in enumerate(GROUPS) if code & (1<<j)) for code in np.unique(codes)}
    for j,s in enumerate(ALL):
        result[s] = pd.Series(codes[:,j]).map(labels)
    return result


if __name__ == '__main__':
    source = pd.read_csv(ROOT/'data/processed/localities_1931_downscaled.csv',usecols=['x','y',*COLS])
    report = compare_points(source)
    report.to_csv(OUT/'settlement_plurality.csv',index=False)
    print(pd.crosstab(report.status,report.records.gt(1)))
