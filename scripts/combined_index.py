"""Find unresolved 1921 rows that reconcile with a larger municipality in the 1931 index."""
from itertools import combinations
import pandas as pd
from rapidfuzz.distance import Levenshtein

from gmina_growth import key, load_index
from match_settlement_index import ROOT, OUT

VOLUMES = ('lwowskie','stanislawowskie','tarnopolskie','krakowskie')
FIELDS = ['powiat','gmina','page','row','name','label_ocr','kind','pop','bld']


def audit():
    queue = pd.read_csv(OUT/'geocoding_queue.csv')
    index = load_index()
    index = index[index.vk.isin(VOLUMES) & index.section.isin(['towns','rural'])]
    lookup = {(v,p,b):d for (v,p,b),d in index.groupby(['vk','pop21','bld21'])}
    records = []
    for vol in VOLUMES:
        raw = pd.read_csv(ROOT/f'data/processed/skorowidz1921/{vol}_geocoded.csv',usecols=FIELDS)
        missing = set(queue.loc[queue.vol.eq(vol),['page','row']].itertuples(index=False,name=None))
        for district,rows in raw[raw['pop'].gt(0)&raw.bld.notna()].groupby('powiat'):
            entries = list(rows.itertuples())
            pending = [r for r in entries if (r.page,r.row) in missing]
            towns = [r for r in entries if r.kind=='town']
            for r in pending:
                if r.kind not in ('estate','gmina','town'):
                    continue
                for other in entries:
                    if {r.kind,other.kind}!={'estate','gmina'}:
                        continue
                    if (other.page,other.row) in missing and other.Index<r.Index:
                        continue
                    check(records,lookup,vol,district,[r,other],'rural')
                if r.kind=='gmina':
                    for town in towns:
                        check(records,lookup,vol,district,[r,town],'towns')
                    for pair in combinations(towns,2):
                        check(records,lookup,vol,district,[r,*pair],'towns')
    return pd.DataFrame(records).sort_values(['first_pending_pop','vol','powiat'],ascending=[False,True,True])


def check(records,lookup,vol,district,parts,section):
    population = sum(r.pop for r in parts)
    buildings = sum(r.bld for r in parts)
    matches = lookup.get((vol,population,buildings))
    if matches is None:
        return
    for hit in matches.itertuples():
        if hit.section!=section:
            continue
        names = [str(r.name) if pd.notna(r.name) else '' for r in parts]
        edits = min(Levenshtein.distance(key(name),hit.nk) for name in names)
        if edits>2:
            continue
        records.append(dict(vol=vol,powiat=district,section=section,first_pending_pop=parts[0].pop,
            source='|'.join(f'{r.page}/{r.row}' for r in parts),names='|'.join(names),
            population='|'.join(str(int(r.pop)) for r in parts),buildings='|'.join(str(int(r.bld)) for r in parts),
            index_name=hit.name,index_unit=hit.unit,index_page=hit.page,pop21=population,
            bld21=buildings,pop31=hit.pop31,edits=edits))


if __name__ == '__main__':
    audit().to_csv(OUT/'combined_index.csv',index=False)
