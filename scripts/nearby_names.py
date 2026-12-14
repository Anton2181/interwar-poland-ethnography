"""Review approximate geocodes close to differently named census records."""
import pandas as pd
from scipy.spatial import cKDTree

from gmina_growth import key
from match_settlement_index import OUT, ROOT


def audit(rows, radius=150):
    rows = rows[rows.pop21.notna() & rows.name.notna()].copy()
    rows['record'] = rows.index + 1
    rows['nk'] = rows.name.map(key)
    rows = rows[rows.nk.ne('')]
    weak = rows[rows.quality.isin(['good', 'fuzzy'])]
    anchors = rows[rows.quality.isin(['exact', 'reviewed gazetteer', 'PRNG reviewed'])]
    xy = ['x', 'y']
    tree = cKDTree(anchors[xy])
    pairs = cKDTree(weak[xy]).sparse_distance_matrix(tree, radius, output_type='ndarray')
    fields = ['record','vol','powiat_1921','gmina','name','pop21','quality','nk']
    left = weak.iloc[pairs['i']][fields].reset_index(drop=True)
    right = anchors.iloc[pairs['j']][fields].reset_index(drop=True)
    out = left.join(right.add_prefix('anchor_'))
    out['metres'] = pairs['v'].round(1)
    out['different_volume'] = out.vol.ne(out.anchor_vol)
    # A same-name reference anywhere in the radius supports the approximate match.
    supported = out.loc[out.nk.eq(out.anchor_nk), 'record']
    out = out[~out.record.isin(supported)].drop(columns=['nk','anchor_nk'])
    out = out[out.different_volume | out.anchor_quality.ne("exact")]
    return out.sort_values(['different_volume','pop21','metres','anchor_record'],
                           ascending=[False,False,True,True]).drop_duplicates('record')


if __name__ == '__main__':
    rows = pd.read_csv(ROOT/'data/processed/localities_1931_downscaled.csv', low_memory=False)
    audit(rows).to_csv(OUT/'nearby_names.csv', index=False)
