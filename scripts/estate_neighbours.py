"""Check whether adjoining Galician returns reconcile after adding an estate."""
import pandas as pd

from combined_index import VOLUMES
from dwelling_sequence import DATA, OUT
from gmina_growth import key, load_index
from match_settlement_index import dwelling_leads


def audit(leads):
    index = pd.read_csv(DATA/'gmin1931/gminy_cz3.csv')
    index = index[index.section.eq('rural')].sort_values(['page','half','y'])
    records = []
    for vol in VOLUMES:
        raw = pd.read_csv(DATA/f'skorowidz1921/{vol}_geocoded.csv', low_memory=False)
        raw = raw.sort_values(['page','row'])
        candidates = leads[leads.vol.eq(vol) & leads.section.eq('rural')]
        for r in candidates.itertuples():
            src = raw[raw.powiat.eq(r.powiat) & raw.gmina.eq(r.gmina)].reset_index(drop=True)
            dest = index[index.unit.eq(r.unit)].reset_index(drop=True)
            origin = src.index[src.page.eq(r.page) & src.row.eq(r.row)]
            target = dest.index[dest.page.eq(r.page_index) & dest.name.eq(r.name_index)
                                & dest.pop21.eq(r.pop) & dest.bld21.eq(r.bld)]
            if len(origin) != 1 or len(target) != 1:
                continue
            for side, delta in [('before',-1),('after',1)]:
                i, j = origin[0]+delta, target[0]+delta
                if i not in src.index or j not in dest.index:
                    continue
                village, unit = src.loc[i], dest.loc[j]
                if (village.kind != 'gmina' or pd.isna(village['name']) or pd.isna(unit['name'])
                        or not (village['pop'] > 0 and village.bld > 0)):
                    continue
                name = key(village['name'])
                if len(name) < 4 or name != key(unit['name']):
                    continue
                estates = raw[raw.powiat.eq(r.powiat) & raw.kind.eq('estate')
                              & raw.part_of.isna() & raw.name.notna()]
                estates = estates[estates.name.map(key).eq(name)]
                if len(estates) != 1:
                    continue
                estate = estates.iloc[0]
                if not (estate['pop'] > 0 and estate.bld >= 0
                        and estate['pop']+village['pop'] == unit.pop21
                        and estate.bld+village.bld == unit.bld21):
                    continue
                records.append(dict(vol=vol, powiat=r.powiat, page=r.page, row=r.row,
                    candidate=r.name_index, unit=r.unit, collision=r.collision, side=side,
                    neighbour=unit['name'], index_page=unit.page,
                    village=f'{village.page}/{village.row}', estate=f'{estate.page}/{estate.row}',
                    village_pop=village['pop'], estate_pop=estate['pop'], index_pop=unit.pop21,
                    village_bld=village.bld, estate_bld=estate.bld, index_bld=unit.bld21))
    return pd.DataFrame(records)


if __name__ == '__main__':
    pending = audit(pd.read_csv(OUT/'dwelling_sequence.csv'))
    fixes = pd.read_csv(DATA.parents[1]/'config/reviewed_gazetteer.csv')
    reviewed = fixes[fixes.evidence.str.startswith('Estate neighbour check.')].copy()
    reviewed['kind'] = 'gmina'
    reviewed['label_ocr'] = reviewed.source_name
    recovered = audit(dwelling_leads(reviewed, load_index()))
    rows = pd.concat([recovered.assign(status='mapped'), pending.assign(status='pending')])
    rows.to_csv(OUT/'estate_neighbours.csv',index=False)
    print(len(rows), 'adjacent matches including estates')
