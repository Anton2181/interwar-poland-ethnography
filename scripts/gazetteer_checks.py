"""Conservative population checks for 1921 gazetteer records."""
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd

import gmina_growth as gg

DATA = Path(__file__).resolve().parents[1] / 'data/processed'


def classify(d, rel_columns, tolerance):
    pop = d['pop']
    nat = [c for c in d if c.startswith('nat_')]
    d['religion_sum'] = d[[c for c in rel_columns if c in d]].sum(axis=1)
    d['nationality_sum'] = d[nat].sum(axis=1)
    known = d[[c for c in nat if c != 'nat_unk']].sum(axis=1) > 0
    tol = np.maximum(0.5, tolerance * pop)
    d['ok_rel'] = (d.religion_sum - pop).abs() <= tol
    d['ok_nat'] = ((d.nationality_sum - pop).abs() <= tol) & known
    d['check'] = np.select(
        [d.part_of.notna(), pop.isna(), pop <= 0, pop != d.m + d.k,
         ~(d.ok_rel | d.ok_nat)],
        ['component', 'missing_population', 'nonpositive', 'sex_mismatch', 'no_margin'],
        default='standard')


def index_evidence():
    index = gg.load_index()
    districts = gpd.read_file(DATA / 'powiats_1934.gpkg').to_crs(3035)
    return index, districts[['geometry', 'powiat', 'voiv']]


def corroborate(d, index, districts):
    """Where sex counts fail, require another population source and exact margins."""
    sel = ((d.check == 'sex_mismatch') & (d.quality == 'exact') &
           ((d.religion_sum == d['pop']) | ((d.nationality_sum == d['pop']) & d.ok_nat)) &
           d.gmina.str.match(r'^I{1,2}\.\s', na=False))
    q = d[sel].copy()
    if q.empty:
        return
    q['source_row'] = q.index
    q['section'], _ = gg.section_of(q)
    q['nk'] = q.name.map(gg.key)
    q = q[q.nk.ne('') & (q.nk == q.gn_name.map(gg.key))]
    pts = gpd.GeoDataFrame(q, geometry=gpd.points_from_xy(q.x, q.y), crs=3035)
    j = gpd.sjoin(pts, districts, predicate='within')
    j['unit'] = j.powiat_right.map(gg.unit_of)
    j['vk'] = j.voiv.map(gg.voiv_key)
    j = j[j.vk == j.vol].copy()
    j['pop21'] = j['pop']
    keys = ['unit', 'vk', 'nk', 'pop21', 'section']
    matched = j.drop_duplicates(keys, keep=False).merge(
        index.drop_duplicates(keys, keep=False)[keys], on=keys)
    ids = matched.source_row.drop_duplicates(keep=False)
    d.loc[ids, 'check'] = 'index_supported'
    for ok, total in [('ok_rel', 'religion_sum'), ('ok_nat', 'nationality_sum')]:
        d.loc[ids, ok] &= d.loc[ids, total] == d.loc[ids, 'pop']


def reviewed_components(d, volume):
    """Suppress only reviewed component rows, leaving the source CSV intact."""
    groups = pd.read_csv(DATA.parents[1] / 'config/settlement_components.csv')
    fields = ['pop', 'm', 'k'] + [c for c in d if c.startswith(('rel_', 'nat_'))]
    for g in groups[groups.vol == volume].itertuples():
        parent, = d.index[(d.page == g.page) & (d.row == g.row) & (d['pop'] == g.pop)]
        rows = d.loc[parent:parent + g.children]
        parts = rows.iloc[1:]
        valid = (len(parts) == g.children and pd.isna(rows.part_of.iloc[0])
                 and rows.powiat.nunique() == rows.gmina.nunique() == 1
                 and rows['pop'].gt(0).all())
        if g.evidence == 'exact':
            valid &= (rows[fields].notna().all().all() and
                      parts[fields].sum().eq(rows.iloc[0][fields]).all())
        elif g.evidence == 'Brusy':
            valid &= parts['pop'].tolist() == [2248] and parts.name.iloc[0] == 'Brusy, wieś'
        elif g.evidence == 'Drogomyśl':
            valid &= (parts['pop'].tolist() == [1104, 170] and
                      parts.nat_pl.sum() == rows.nat_pl.iloc[0] and rows.bld.iloc[0] == 152)
        else:
            valid = False
        if not valid:
            raise ValueError(f'Check components for {volume} {g.page} row {g.row}')
        d.loc[parts.index[parts.part_of.isna()], 'part_of'] = parent


def municipal_components(d, volume, index):
    """Keep the indexed parent when adjacent population and religion totals agree."""
    ledger = pd.read_csv(DATA.parents[1]/'config/growth_collisions.csv')
    rows = ledger[ledger.vol.eq(volume) & ledger.decision.isin(['parent','component'])]
    for _, pair in rows.groupby('index_row'):
        parent, = pair[pair.linked].itertuples()
        last, = pair[~pair.linked].itertuples()
        block = d[d.page.eq(parent.page) & d.row.between(parent.row,last.row)]
        parts = block.iloc[1:].dropna(subset=['pop'])
        target = index[index.part.eq(parent.part) & index.unit.eq(parent.unit)
                       & index.section.eq(parent.section) & index.name.eq(parent.index_name)]
        fields = ['pop'] + list(d.filter(regex='^rel_'))
        if (len(block) != last.row-parent.row+1 or block.powiat.nunique() != 1
                or block.gmina.nunique() != 1 or block.iloc[0]['name'] != parent.name
                or block.iloc[-1]['name'] != last.name or block.iloc[-1]['pop'] != last.pop
                or not block.iloc[0].verified or pd.notna(block.iloc[0].part_of)
                or target[['pop21','bld21']].values.tolist() != [[parent.pop21,parent.bld21]]
                or block.iloc[0][['pop','bld']].tolist() != [parent.pop21,parent.bld21]
                or not parts[fields].sum().eq(block.iloc[0][fields]).all()):
            raise ValueError(f'Check component totals for {volume} {parent.page}/{parent.row}')
        d.loc[parts.index,'part_of'] = block.index[0]


def exclude_piotrowice_total(d, index):
    """The municipal header precedes individually enumerated settlements."""
    parent = (d.page.eq('p-086') & d.row.eq(17) & d.powiat.eq('Lublin') &
              d.gmina.eq('Piotrawi-a') & d['pop'].eq(9415) & d.bld.eq(1117))
    matches = index[(index.unit == 'lubelski') & index.name.eq('Piotrowice') &
                    index.pop21.eq(9415) & index.bld21.eq(1117)]
    if parent.sum() != 1 or len(matches) != 1:
        raise ValueError('Recheck Piotrowice municipal header')
    d.loc[parent,'check'] = 'municipal_total'


def align_janow_towns(d, index):
    """Align the two town counts with their preceding labels on Lublin p. 054."""
    towns = d[d.page.eq('p-054') & d.powiat.eq('Janów') & d.gmina.eq('(towns)')].copy()
    indexed = index[index.unit.eq('janowski') & index.section.eq('towns') & index.vk.eq('lubelskie')]
    if (towns.row.tolist() != [11,12,13] or towns.name.fillna('').tolist() != ['Janów','Kraśnik','']
            or not pd.isna(towns['pop'].iloc[0]) or towns['pop'].iloc[1:].tolist() != [6426,8289]
            or towns.geonameid.iloc[:2].tolist() != [770425,767623]
            or towns.check.iloc[1:].tolist() != ['standard','standard']
            or dict(zip(indexed.name,indexed.pop21)) != {'Janów':6426,'Kraśnik':8903}):
        raise ValueError('Check Lublin p-054 town labels and index before shifting')
    for i in [0,1]:
        for field in ('name','gn_name','geonameid','x','y'):
            d.at[towns.index[i+1],field] = towns[field].iloc[i]
        d.at[towns.index[i+1],'kind'] = 'miasto'
        d.at[towns.index[i+1],'quality'] = 'shifted label'


def restore_numbered(d, volume, index):
    """Release reviewed, independently numbered returns misclassified as components."""
    review = pd.read_csv(DATA.parents[1]/'config/restored_components.csv')
    review = review[review.vol.eq(volume)]
    if review.empty:
        return
    totals = pd.read_csv(DATA/f'skorowidz1921/{volume}_gminas.csv')
    for (district, section), group in review.groupby(['powiat', 'gmina']):
        subtotal = totals[totals.powiat.eq(district) & totals.gmina.eq(section)]
        if (len(subtotal) != 1 or not subtotal.printed_verified.item() or subtotal.n_derived.item()
                or group.pop21.sum() > subtotal.printed_pop.item() - subtotal.sum_pop.item()):
            raise ValueError(f'Check printed subtotal for {district} {section}')
    for r in review.itertuples():
        block = d[d.powiat.eq(r.powiat) & d.gmina.eq(r.gmina)]
        row = block[block.page.eq(r.page) & block.row.eq(r.row)]
        ref = index.loc[index.index == r.index_row-1]
        duplicate = block[block.part_of.isna() & block['pop'].eq(r.pop21) & block.bld.eq(r.bld21)]
        if (len(row) != 1 or len(ref) != 1 or not duplicate.empty
                or row.check.item() != 'component' or row.label_ocr.item() != r.label_ocr
                or row.quality.item() != 'exact' or not row.verified.item()
                or gg.key(row.name.item()) != gg.key(r.name_index)
                or row['pop'].item() != r.pop21 or row.bld.item() != r.bld21
                or row.m.item()+row.k.item() != r.pop21
                or row.religion_sum.item() != r.pop21 or row.nationality_sum.item() != r.pop21
                or ref[['vk','unit','section','name','pop21','bld21']].values.tolist() !=
                   [[volume,r.unit,r.section,r.name_index,r.pop21,r.bld21]]):
            raise ValueError(f'Check restored component {volume} {r.page} row {r.row}')
        d.loc[row.index, 'part_of'] = np.nan
        d.loc[row.index, 'check'] = 'standard'


def reviewed_subtotals(d, volume, index):
    """Return missing population to retain in county denominators, by county."""
    if volume == 'poznanskie':
        page = d[d.powiat.eq('Czarnków') & d.gmina.eq('II. Gminy') & d.page.eq('p-030')]
        names = ['Miłkówka', 'Nowina', 'Romanowo Dolne', 'Romanowo Górne', 'Sokołowo', 'Stajkowo']
        ref = index[index.vk.eq(volume) & index.section.eq('rural') &
                    index.unit.eq('czarnkowski') & index.name.isin(names)].set_index('name')
        restored = page[page.row.isin([71,79,80])]
        pooled = page[page.row.eq(72)]
        if (len(ref) != 6 or not ref.index.is_unique or set(ref.index) != set(names)
                or ref.loc[names,'pop21'].tolist() != [87,305,910,736,465,498]
                or restored.name.tolist() != ['Romanowo Dolne','Sokołowo','Stajkowo']
                or not restored.check.eq('component').all()
                or not restored.ok_rel.all() or not restored.ok_nat.all()
                or not restored['pop'].eq(restored.m+restored.k).all()
                or restored[['pop','bld']].values.tolist() != ref.loc[restored.name,['pop21','bld21']].values.tolist()
                or len(pooled) != 1 or pooled.method.item() != 'derived_gmina_total'
                or pooled.name.item() != 'Romanowo Górne' or pooled['pop'].item() != ref.pop21.sum()
                or page[page.row.isin([64,65])].check.tolist() != ['component','component']):
            raise ValueError('Recheck Czarnków rural returns against index part 2 page 19')
        d.loc[restored.index,'part_of'] = np.nan
        d.loc[restored.index,'check'] = 'standard'
        d.loc[pooled.index,'check'] = 'pooled_residual'
        return {'Czarnków': pooled['pop'].item() - restored['pop'].sum()}
    if volume == 'warszawskie':
        group = d[d.powiat.eq('Ciechanów') & d.gmina.eq('Ojrzeń') & d.part_of.isna()]
        row = group[group.page.eq('p-032') & group.row.eq(21)]
        ref = index[index.vk.eq(volume) & index.section.eq('rural') &
                    index.unit.eq('ciechanowski') & index.name.eq('Ojrzeń')]
        if (len(group) != 40 or len(row) != 1 or row.name.item() != 'Halinin'
                or row.method.item() != 'derived_gmina_total'
                or row[['pop','m','k']].values.tolist() != [[5000,5000,0]]
                or len(ref) != 1 or ref.pop21.item() != 3680
                or group.drop(row.index)['pop'].sum() != ref.pop21.item()):
            raise ValueError('Recheck Ojrzeń residual against the municipal index')
        d.loc[row.index,'check'] = 'unsupported_residual'
    if volume == 'kieleckie':
        page = d[d.powiat.eq('Będzin') & d.page.eq('p-015')]
        ref = index[index.vk.eq(volume) & index.section.eq('rural')]
        grodziec = ref[ref.unit.eq('bedzinski') & ref.name.eq('Grodziec')]
        copies = page[page.row.isin([14,16])]
        if (len(grodziec) != 1 or grodziec.pop21.item() != 8192 or grodziec.bld21.item() != 502
                or copies.name.tolist() != ['Grodziec','NIMA']
                or copies[['pop','bld','m','k','rel_rc','rel_ev','rel_ochr','rel_jew']].values.tolist()
                != [[8192,502,4127,4065,7994,15,20,162]]*2
                or copies.nationality_sum.tolist() != [8192,19]):
            raise ValueError('Recheck Grodziec returns on Kielce p-015')
        # Retain the complete return under its own municipal name.
        d.loc[copies.index[0],'gmina'] = 'Grodziec'
        d.loc[copies.index[1],'check'] = 'municipal_total'
        header = page[page.row.eq(18)]
        koz = ref[ref.unit.eq('zawiercianski') & ref.name.eq('Koziegłowy')]
        detail = page[page.gmina.eq('Koziegłowy') & page.check.eq('standard')]
        if (len(koz) != 1 or koz.pop21.item() != 2830 or len(header) != 1
                or header['pop'].item() != 2830 or header.bld.item() != 0
                or detail.row.tolist() != [21,22,23,26,27]
                or detail['pop'].sum() != 2700 or detail.rel_jew.sum() != header.rel_jew.item()):
            raise ValueError('Recheck Koziegłowy municipal heading on Kielce p-015')
        d.loc[header.index,'check'] = 'probable_municipal_total'
        return {'Będzin': 130}
    if volume == 'lodzkie':
        block = d[d.powiat.eq('Łask') & d.gmina.eq('Lutomiersk')]
        first = block[block.page.eq('p-056')]
        remaining = block[block.page.eq('p-057')]
        subtotal = first[first.row.eq(71)]
        ref = index[index.unit.eq('laski') & index.name.eq('Lutomiersk') & index.vk.eq(volume)]
        if (len(ref) != 1 or len(subtotal) != 1 or subtotal['pop'].iloc[0] != 4690
                or first['pop'].sum() != ref.pop21.iloc[0] or first.bld.sum() != ref.bld21.iloc[0]
                or remaining[['pop','m','k','rel_rc','nat_pl']].sum().tolist() != [4679,2284,2395,3730,3935]):
            raise ValueError('Recheck Lutomiersk page subtotal')
        d.loc[subtotal.index,'check'] = 'page_subtotal'
        return {'Łask': subtotal['pop'].iloc[0] - remaining['pop'].sum()}
    if volume == 'bialostockie':
        heading = d[d.page.eq('p-046') & d.row.eq(64) & d.powiat.eq('Grodno')]
        following = d[d.powiat.eq('Grodno') & d.gmina.eq('Brzostowica Mała')]
        ref = index[index.unit.eq('grodzienski') & index.name.eq('Brzostowica Mała') & index.vk.eq(volume)]
        if (len(heading) != 1 or heading['pop'].iloc[0] != 4020 or heading.bld.iloc[0] != 0
                or len(ref) != 1 or ref.pop21.iloc[0] != 4021 or following['pop'].sum() != 4067
                or following.index.min() != heading.index[0]+1):
            raise ValueError('Recheck probable Brzostowica Mała header')
        d.loc[heading.index,'check'] = 'probable_municipal_total'
    return {}


def repeated_rows(d, volume):
    """Exclude an explicitly reviewed copy only if all demographic cells agree."""
    pairs = pd.read_csv(DATA.parents[1]/'config/repeated_rows.csv')
    fields = ['pop','m','k'] + list(d.filter(regex='^(rel|nat)_'))
    for pair in pairs[pairs.vol.eq(volume)].itertuples():
        block = d[d.powiat.eq(pair.powiat) & d.page.eq(pair.page) & d['pop'].eq(pair.pop)]
        omit, = block.index[block.row.eq(pair.omit)]
        keep, = block.index[block.row.eq(pair.keep)]
        if (abs(omit-keep) != 1 or d.at[omit,'gmina'] != d.at[keep,'gmina']
                or not d.loc[omit,fields].equals(d.loc[keep,fields])
                or not d.loc[[omit,keep],'check'].eq('standard').all()):
            raise ValueError(f'Check demographic repetition at {volume} {pair.page} {pair.omit}')
        d.at[omit,'check'] = 'repeated_row'
