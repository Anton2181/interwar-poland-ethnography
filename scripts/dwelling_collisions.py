"""Separate repeated population and building pairs using neighbouring rows."""
import pandas as pd

from dwelling_geography import screen, OUT, DATA
from gmina_growth import unit_of, voiv_key

SOURCE = ['vol','page','row']
TARGET = ['part','page_index','unit','section','name_index','pop','bld']


def classify(pairs):
    rows = pairs[pairs.collision].copy()
    rows['sides'] = rows.before_match.astype(int) + rows.after_match.astype(int)
    supported = rows.sides.gt(0)
    rows['supported'] = supported
    rows['source_options'] = rows.groupby(SOURCE).supported.transform('sum')
    rows['index_options'] = rows.groupby(TARGET).supported.transform('sum')
    rows['isolated'] = supported & rows.source_options.eq(1) & rows.index_options.eq(1)
    return rows.drop(columns='supported')


def geography(pairs):
    """Count independent exact-match positions in the proposed destination district."""
    mapped = pd.read_csv(DATA/'localities_1931_downscaled.csv',low_memory=False)
    anchors = mapped[mapped.quality.eq('exact')].drop_duplicates(['vol','powiat_1921','x','y']).copy()
    anchors['district_key'] = anchors.powiat.map(unit_of)
    anchors['vk'] = anchors.voiv.map(voiv_key)
    anchors['powiat'] = anchors.powiat_1921
    origin = ['vol','powiat']
    keys = origin+['vk','district_key']
    counts = anchors.groupby(keys).size().rename('anchors').reset_index()
    counts['total_anchors'] = counts.groupby(origin).anchors.transform('sum')
    audit = screen(pairs)
    audit['vk'] = audit.vol.replace({'cieszynskie':'slaskie'})
    audit = audit.merge(counts[keys+['anchors']],on=keys,how='left',validate='m:1')
    totals = counts[origin+['total_anchors']].drop_duplicates()
    audit = audit.merge(totals,on=origin,how='left',validate='m:1')
    for col in ['anchors','total_anchors']:
        audit[col] = audit[col].fillna(0).astype(int)
    audit['district_majority'] = (audit.anchors >= 5) & (2*audit.anchors > audit.total_anchors)
    return audit.drop(columns='vk')


if __name__ == '__main__':
    pairs = classify(pd.read_csv(OUT/'dwelling_sequence.csv'))
    audit = geography(pairs)
    audit.to_csv(OUT/'dwelling_collisions.csv',index=False)
    print(audit[audit.isolated].groupby(['sides','status']).size())
