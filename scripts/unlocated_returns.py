"""Reconcile unplaced 1921 municipalities with the index without assigning points."""
import geopandas as gpd
import pandas as pd

from audit_district_matches import ALIASES
from combined_index import VOLUMES
from gmina_growth import key, unit_of, voiv_key, GENERIC
from municipal_points import DATA, OUT

VOLS = (*VOLUMES,'poznanskie','pomorskie')


def sequence_evidence(folder):
    """Keep the adjoining rows separate from the population of each return."""
    notes = {}
    singles = pd.read_csv(folder/'dwelling_sequence.csv')
    for r in singles[~singles.collision].itertuples():
        ref = (r.vol, f'{r.page}/{r.row}', r.name_index)
        for side in ['before','after']:
            if getattr(r, side+'_match'):
                people = int(getattr(r, side+'_pop_source'))
                buildings = int(getattr(r, side+'_bld_source'))
                notes.setdefault(ref, []).append(
                    f'The row {side} this entry matches in both books '
                    f'({people:,} people and {buildings:,} residential buildings).')
    estates = pd.read_csv(folder/'estate_neighbours.csv')
    for r in estates[~estates.collision & estates.status.eq('pending')].itertuples():
        ref = (r.vol, f'{r.page}/{r.row}', r.candidate)
        notes.setdefault(ref, []).append(
            f'The row {r.side} this entry matches after combining {r.neighbour} '
            f'({r.village}) with its estate ({r.estate}), giving '
            f'{int(r.index_pop):,} people and {int(r.index_bld):,} residential buildings.')
    return notes


def reconcile():
    folder = OUT.parent
    queue = pd.read_csv(folder/'geocoding_queue.csv')
    volumes = {v: pd.read_csv(DATA/f'skorowidz1921/{v}_geocoded.csv', low_memory=False)
               for v in VOLS}
    raw = pd.concat([frame.assign(vol=v) for v, frame in volumes.items()], ignore_index=True)
    keys = ['vol','page','row']
    records = raw.merge(queue[keys],on=keys,validate='1:1')
    records = records[records.kind.isin(['gmina','estate']) & records.bld.gt(0) &
                      records['pop'].gt(0)].copy()
    records['source'] = records.page+'/'+records.row.astype(str)
    labels = pd.read_csv(DATA.parents[1]/'config/unlocated_labels.csv')
    records = records.merge(labels, on=keys, how='left', validate='1:1')
    records['name'] = records.name.fillna(records.label_ocr)
    records['nk'] = records.index_label.fillna(records.name).fillna('').map(key)
    records = records[records.nk.str.len().ge(4) & ~records.nk.isin(GENERIC)]
    index = pd.read_csv(OUT)
    index['vol'] = index.voiv.map(voiv_key)
    index['nk'] = index.name.fillna('').map(key)
    index = index[index.section.isin(['rural','manor']) & index.marks.isna() &
                  index.pop31.gt(0) & index.vol.isin(VOLS)]
    join = ['vol','section','nk','pop21','bld21']
    index = index.drop_duplicates(join,keep=False)
    index = index[~index.name.str.fullmatch(r'\(.*\)',na=False)].set_index(join)
    shapes = gpd.read_file(DATA/'powiats_1934.gpkg')
    shapes['vol'] = shapes.voiv.map(voiv_key)
    shapes['unit'] = shapes.powiat.map(unit_of)
    lookup = shapes.drop_duplicates(['vol','unit'],keep=False).set_index(['vol','unit']).powiat
    rows = []
    for (vol,powiat,nk),group in records.groupby(['vol','powiat','nk']):
        options = [group.loc[[i]] for i in group.index]
        if len(group)==2 and set(group.kind)=={'gmina','estate'} and vol in VOLUMES:
            options.append(group)
        for part in options:
            section = 'rural' if 'gmina' in part.kind.values else 'manor'
            pop = part['pop'].sum()
            match = (vol,section,nk,pop,part.bld.sum())
            if match not in index.index:
                continue
            entry = index.loc[match]
            unit = ALIASES.get((vol,entry.unit),entry.unit)
            if (vol,unit) not in lookup.index:
                continue
            row = dict(vol=vol,powiat_1921=powiat,source='|'.join(part.source),
                       labels=' + '.join(part.name),reviewed=part.index_label.notna().any(),
                       section=section,index_row=entry.index_row,
                       district=lookup.loc[vol,unit],name=entry['name'],part=entry.part,
                       page=entry.page,pop21=pop,bld21=part.bld.sum(),pop31=entry.pop31)
            for prefix in ('rel_','nat_'):
                cols = [c for c in volumes[vol] if c.startswith(prefix)]
                values = part[cols].fillna(0)
                if values.ge(0).all().all() and values.sum(axis=1).eq(part['pop']).all():
                    row.update(values.sum().to_dict())
            rows.append(row)
    result = pd.DataFrame(rows)
    claims = result.assign(source=result.source.str.split('|')).explode('source')
    ambiguous = claims[claims.duplicated(['vol','source'],keep=False)].index
    result = result[~result.index.isin(ambiguous) & ~result.index_row.duplicated(False)]
    evidence = sequence_evidence(folder)
    result = result.copy()
    result['sequence'] = [' '.join(evidence.get((r.vol, r.source, r.name), []))
                          for r in result.itertuples()]
    unsupported = result.reviewed & ~result.source.str.contains('|', regex=False) & result.sequence.eq('')
    if unsupported.any():
        raise ValueError(f'Check adjoining rows for {result.loc[unsupported, "source"].tolist()}')
    return result.sort_values(['pop21','index_row'],ascending=[False,True])


if __name__=='__main__':
    rows = reconcile()
    rows.to_csv(OUT.with_name('unlocated_returns.csv'),index=False)
    print(rows.groupby('vol').pop21.agg(['size','sum']))
