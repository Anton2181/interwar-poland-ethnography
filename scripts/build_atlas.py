"""Build the offline settlement explorer from the rounded v2 export."""
import base64
import gzip
import json
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import yaml

from gmina_growth import voiv_key, unit_of, key
from model_v0 import GROUP_NAMES, GROUPS
from scenario_ranges import ALL
from build_geopackage import districts, register_details, settlement_sources

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'data/processed'


CENSUS = {
    'nationality': {
        'nat_pl':'Polish', 'nat_rus':'Ruthenian', 'nat_bel':'Belarusian',
        'nat_tut':'Local (tutejszy)', 'nat_jew':'Jewish', 'nat_de':'German',
        'nat_oth':'Other', 'nat_unk':'Not stated'},
    'religion': {
        'rel_rc':'Roman Catholic', 'rel_gc':'Greek Catholic', 'rel_orth':'Orthodox',
        'rel_jew':'Jewish', 'rel_ev':'Protestant', 'rel_ochr':'Other Christian',
        'rel_onchr':'Other non-Christian', 'rel_unk':'Not stated'},
}


def census_payload(frame):
    """Keep transcribed counts and preserve categories absent from a volume."""
    result = {}
    for kind, labels in CENSUS.items():
        cells = frame[list(labels)]
        valid = (frame.pop21.gt(0) & cells.sum(axis=1).eq(frame.pop21)
                 & cells.fillna(0).ge(0).all(axis=1))
        values = (cells * 10).round().astype('Int64').to_numpy(dtype=object, na_value=None)
        result[kind] = dict(labels=list(labels.values()),
                            rows=[v if ok else None for v,ok in zip(values.tolist(),valid)])
    trial = pd.read_csv(ROOT/'outputs/validation/town_population_points.csv')
    scores = pd.read_csv(ROOT/'outputs/validation/town_population.csv')
    idx = trial.record.to_numpy() - 1
    if (not trial.record.is_unique or idx.min() < 0 or
            not np.array_equal(frame.powiat.iloc[idx], trial.powiat)):
        raise ValueError('Trial record mismatch')
    rows = [None] * len(frame)
    for i, values in zip(idx, np.rint(trial[GROUPS].to_numpy()*10).astype(int).tolist()):
        rows[i] = values
    result['trial'] = dict(rows=rows, proxy=scores.loc[scores.has_religion,'powiat'].tolist(),
        labels=['Polish','Ukrainian (incl. Ruthenian)','Belarusian','Local (tutejszy)',
                'Yiddish + Hebrew','German','Lithuanian','Russian','Czech','Other'])
    identity = pd.read_csv(ROOT/'outputs/validation/identity_trial_points.csv')
    ids = identity.record.to_numpy()-1
    if (not identity.record.is_unique or ids.min()<0 or
            not np.array_equal(frame.powiat.iloc[ids],identity.powiat)):
        raise ValueError('Identity trial record mismatch')
    rows = [None]*len(frame)
    for i, values in zip(ids, np.rint(identity[GROUPS].to_numpy()*10).astype(int).tolist()):
        rows[i] = values
    result['identity'] = dict(rows=rows,labels=[GROUP_NAMES[g] for g in GROUPS])
    growth = pd.read_csv(ROOT/'outputs/validation/growth_trial_points.csv')
    ids = growth.record.to_numpy()-1
    if (not growth.record.is_unique or ids.min()<0 or ids.max()>=len(frame)
            or not np.array_equal(frame.powiat.iloc[ids],growth.powiat)
            or not np.array_equal(frame.pop21.iloc[ids],growth.pop21)
            or frame.growth_gmina.iloc[ids].notna().any()):
        raise ValueError('Growth trial record mismatch')
    rows = [None]*len(frame)
    factors = {}
    for i, values,r in zip(ids,np.rint(growth[GROUPS].to_numpy()*10).astype(int).tolist(),
                           growth.itertuples()):
        rows[i] = values
        factors[int(i)] = [r.pooled,r.local,r.fifth_km,r.training,r.baseline,r.trial]
    scores = pd.read_csv(ROOT/'outputs/validation/growth_balance.csv').set_index(['vk','unit'])
    stability = pd.read_csv(ROOT/'outputs/validation/growth_stability.csv').set_index(['vk','unit'])
    evidence = {}
    robustness = {}
    for district,region in frame.iloc[ids][['powiat','voiv']].drop_duplicates().itertuples(index=False):
        key = voiv_key(region),unit_of(district)
        if key in stability.index:
            s = stability.loc[key]
            robustness[district] = [int(s.records),int(s.grids),int(s.better),int(s.worse),s.low_pp,s.high_pp]
        if key in scores.index:
            score = scores.loc[key]
            evidence[district] = [int(score.records),int(score.folds),
                                  100*score.uniform_error/score.population,
                                  100*score.spatial_error/score.population]
    result['growth'] = dict(rows=rows,labels=[GROUP_NAMES[g] for g in GROUPS],
                            factors=factors,evidence=evidence,robustness=robustness)
    return result


def language_checks():
    checks = {}
    for filename in ['urban_polish_holdout', 'language_holdout']:
        frame = pd.read_csv(ROOT/'outputs/validation'/f'{filename}.csv')
        for row in frame.to_dict('records'):
            district = checks.setdefault(row['powiat'], {})
            group = row.get('language', 'pl')
            if group in district:
                raise ValueError('Duplicate validation record')
            district[group] = {k:v for k,v in row.items() if pd.notna(v)
                               and (k.endswith('_pct') or k in ('pages','urban_pop'))}
    sensitivity = pd.read_csv(ROOT/'outputs/validation/huber_districts.csv').set_index('powiat')
    if not sensitivity.index.is_unique or set(sensitivity.index) != {k for k,v in checks.items() if 'pl' in v}:
        raise ValueError('Inconsistent Huber sensitivity districts')
    for district, row in sensitivity.iterrows():
        check = checks[district]['pl']
        if row.threshold_1_pct != check['huber_pct']:
            raise ValueError(f'Stale Huber comparison for {district}')
        check['thresholds'] = [[float(k[10:-4]),v] for k,v in row.items() if k.startswith('threshold_')]
    return checks


def source_tables():
    """Retain publication-specific categories and expose discrepancies in the atlas."""
    tables = {}
    wilno = ROOT/'research/wilno'
    other = ROOT/'outputs/validation'
    for folder,files in [(wilno,('table12_reconstruction','table12_changes','table12_sensitivity')),
                         (other,('regional_table12_counts','regional_table12_changes','regional_table12_trial'))]:
        source,changes,trial = [pd.read_csv(folder/(f+'.csv')) for f in files]
        changes = changes.fillna('blank')
        for district,rows in source.groupby('powiat'):
            if district in tables:
                raise ValueError(f'Duplicate district source {district}')
            estimates = trial[trial.powiat.eq(district)].set_index('group')
            fields = ['total','pl','ukr','rus','bel','ru','cz','lit','de','yi','he','tut','other','notgiven']
            counts = rows.set_index('area').reindex(columns=fields).dropna(axis=1,how='all')
            conflicts = []
            for _,r in rows.iterrows():
                for col in rows.filter(like='_delta'):
                    if pd.notna(r[col]) and r[col]:
                        field = col.removesuffix('_delta')
                        value = r.yi+r.he if field=='yi_he' else r[field]
                        conflicts.append([r.area,field,int(value),int(value-r[col])])
            tables[district] = dict(page=str(rows.short_page.iloc[0]).replace('|',', '),
                region='Wilno' if folder==wilno else rows.voiv.iloc[0],
                counts=counts.astype(int).to_dict('index'),
                revisions=changes[changes.powiat.eq(district)].to_dict('records'),
                estimates=None if estimates.empty else estimates.loc[GROUPS,['best','trial']].values.tolist(),
                conflicts=conflicts)
    return tables


def regional_counts(area, prefix, labels):
    """Group the regional publication categories without borrowing missing areas."""
    from model_v0 import T11_REL
    if prefix == 'rel31':
        rows = {r['area']: r for r in area['t11'] or []}
        columns = T11_REL
    else:
        rows = (area['t12'] or {}).get('counts', {})
        columns = {k:[k] for k in labels if k != 'oth'}
        columns['oth'] = ['cz','lit','tut','other','notgiven']
    result = {}
    for scope, row in rows.items():
        counts = [sum(row.get(field,0) for field in columns[k]) for k in labels]
        if sum(counts) != row['total'] or min(counts) < 0:
            raise ValueError(f"Unbalanced {prefix} {scope} for {area['name']}")
        if row['total'] > 0:
            result[scope] = [10*int(v) for v in counts] + [0]
    return result


def district_census(areas):
    base = pd.read_csv(DATA/'powiat_base_1931.csv').query('pop31 > 0').set_index('powiat')
    if set(base.index) != {a['name'] for a in areas}:
        raise ValueError('District census and map disagree')
    sources = {}
    for prefix, labels in {
        'lang31': dict(pl='Polish', ukr='Ukrainian', rus='Ruthenian', bel='Belarusian',
                       ru='Russian', de='German', yi='Yiddish', he='Hebrew', oth='Other languages'),
        'rel31': dict(rc='Roman Catholic', gc='Greek Catholic', orth='Orthodox', ev='Evangelical',
                      jew='Jewish', ochr='Other Christian', oth='Other religions')
    }.items():
        values = base[[prefix+'_'+k for k in labels]]
        gap = base.pop31 - values.sum(axis=1)
        if values.isna().any().any() or (values < 0).any().any() or (gap < -1e-6).any():
            raise ValueError(f'Invalid census totals for {prefix}')
        # Boundary harmonisation produces fractional counts. Keep shares at source precision.
        rows = values.assign(unallocated=gap.clip(lower=0).round(6)) * 10
        regional = {a['name']: regional_counts(a, prefix, labels) for a in areas}
        sources[prefix] = dict(labels=[*labels.values(), 'Unallocated'], districts=rows.T.to_dict('list'),
                               regional={k:v for k,v in regional.items() if v})
    return sources


def attach_location_reviews(municipal, frame):
    """Join review evidence without changing either source's coordinates."""
    lookup = {p['indexRow']:p for p in municipal}
    sequence = pd.read_csv(ROOT/'outputs/coverage/municipal_sequence.csv')
    outlines = []
    for r in sequence[sequence.reference.isna()].itertuples():
        source = frame.iloc[r.atlas_row-1]
        if source['name']!=r.name or source.pop21!=r.pop21 or r.index_row in lookup:
            raise ValueError(f'Stale boundary review for {r.index_row}')
        outlines.append(dict(names=[r.name_index,r.name], district=r.indexed_district,
            kind=r.section, pop21=r.pop21, part=r.part, page=r.page_index, indexRow=r.index_row,
            audit=dict(id=r.atlas_row-1, origin=r.powiat_1921, volume=r.vol, page=r.page,
                       row=r.row, metres=r.boundary_m, buildings=r.buildings,
                       before=r.before, after=r.after)))
    sequence = sequence.dropna(subset=['reference'])
    distances = pd.read_csv(ROOT/'outputs/validation/municipal_gazetteer.csv')
    for kind, rows in [('district',sequence),('within',distances[distances.distance_m.gt(5000)])]:
        for r in rows.itertuples():
            p = lookup[r.index_row]
            source = frame.iloc[r.atlas_row-1]
            if ('audit' in p or p['reference']!=r.reference or source['name']!=r.name
                    or source.pop21!=r.pop21 or p['pop21']!=r.pop21):
                raise ValueError(f'Check location review for index row {r.index_row}')
            audit = dict(kind=kind, id=r.atlas_row-1, priority=False)
            if kind=='district':
                audit.update(priority=r.priority, current=int(r.current_agree),
                             proposed=int(r.proposed_agree), before=r.before,
                             after=r.after, buildings=r.buildings, origin=r.powiat_1921,
                             volume=r.vol, page=r.page, row=r.row)
            p['audit'] = audit
    return outlines


def attach_pending(areas, index):
    """Group unresolved provisional units by index district, without adding points."""
    from municipal_points import INDEX_ALIASES as aliases
    districts = {}
    for area in areas:
        k = (voiv_key(area['region']), unit_of(area['name']))
        districts.setdefault(k, []).append(area)
        area.update(pending=[], pendingPop=0)
    missing = index[index.reference.isna()].sort_values('pop31', ascending=False)
    for r in missing.itertuples():
        vk = voiv_key(r.voiv)
        area, = districts[vk, aliases.get((vk, r.unit), r.unit)]
        count = int(r.pop31) if pd.notna(r.pop31) and r.pop31 > 0 else None
        area['pendingPop'] += count or 0
        area['pending'].append(dict(name=r.name, indexRow=r.index_row, pop31=count,
                                    part=r.part, page=r.page, status=r.status, unit=r.unit,
                                    section=r.section if pd.notna(r.section) else 'unknown'))


def attach_unlocated(areas):
    by_name = {a['name']: a for a in areas}
    rows = pd.read_csv(ROOT/'outputs/coverage/unlocated_returns.csv')
    for r in rows.to_dict('records'):
        counts = {kind: [[label, int(r[col])] for col, label in fields.items()
                         if pd.notna(r.get(col)) and r[col] > 0]
                  for kind, fields in CENSUS.items()}
        by_name[r['district']].setdefault('unlocated', []).append(dict(
            sequence=r['sequence'] if pd.notna(r['sequence']) else '',
            name=r['name'], reviewed=r['reviewed'], labels=r['labels'], source=r['source'], vol=r['vol'],
            powiat=r['powiat_1921'], pop21=int(r['pop21']), bld21=int(r['bld21']),
            pop31=int(r['pop31']), part=int(r['part']), page=int(r['page']),
            indexRow=int(r['index_row']), section=r['section'], counts=counts))


def residual_comparisons(frame, sources, index):
    """Show comparable rural returns alongside reconstructed municipal counts."""
    rural = index[index.section.eq('rural') & index.pop21.gt(0) & index.marks.isna()].copy()
    rural['vk'] = rural.voiv.map(voiv_key)
    rural['nk'] = rural.name.fillna('').map(key)
    keys = ['vk','unit','nk']
    lookup = rural.drop_duplicates(keys, keep=False).set_index(keys)
    checks = {}
    for i in sources.index[sources.method.eq('derived_gmina_total')]:
        row = frame.loc[i]
        if row.kind != 'gmina':
            continue
        k = (row.vol, unit_of(row.powiat), key(row['name']))
        if k in lookup.index:
            ref = lookup.loc[k]
            checks[int(i)] = [int(row.pop21), int(ref.pop21), int(ref.part),
                              int(ref.page), int(ref.index_row)]
    return checks


def payload():
    frame = pd.read_csv(DATA / 'localities_1931_downscaled.csv', low_memory=False)
    cols = [f'{s}_{g}' for s in ALL for g in GROUPS]
    values = frame[cols].to_numpy()
    if not np.isfinite(values).all() or (values < 0).any():
        raise ValueError('Missing or negative estimates')
    frame['name'] = frame.name.fillna('Unnamed record')
    meta = frame[['name', 'powiat', 'voiv', 'quality', 'kind', 'gmina', 'qid']].fillna('').values.tolist()
    # Deciperson units preserve the CSV's precision without floating-point labels.
    counts = np.rint(values * 10).astype(int).tolist()
    shared = {}
    origins = pd.read_csv(ROOT/'outputs/validation/shared_origins.csv',dtype={'records':str})
    for r in origins.itertuples():
        ids = [int(i)-1 for i in r.records.split('|')]
        label = f'{r.label} ({r.vol})' if r.level=='district' else r.label
        shared.setdefault(r.first_record-1,[]).append([r.level,label,ids])
    positions = []
    for (x, y), ids in frame.groupby(['x', 'y'], sort=False).indices.items():
        if len(ids)>1 and frame.quality.iloc[ids].eq('city remainder').any():
            raise ValueError('City remainder overlaps another point')
        if ids[0] in shared:
            members = sorted(i for _,_,subset in shared[ids[0]] for i in subset)
            if members != ids.tolist():
                raise ValueError('Shared location audit is out of date')
        positions.append([x, -y, ids.tolist()])
    boundaries = gpd.read_file(DATA / 'powiats_1934.gpkg').to_crs(3035).dropna(subset=['voiv'])
    paths = []
    for geom in boundaries.dissolve(by='voiv').geometry.simplify(300):
        for poly in getattr(geom, 'geoms', [geom]):
            paths.append([[round(x), -round(y)] for x, y in poly.exterior.coords])
    checks = language_checks()
    religion = pd.read_csv(ROOT/'outputs/validation/regional_table11_counts.csv',dtype={'short_page':str})
    table11 = {district: rows.fillna('').to_dict('records') for district,rows in religion.groupby('powiat')}
    splits = {}
    drivers = {}
    cells = pd.read_csv(ROOT/'outputs/validation/scenario_drivers.csv')
    cells['group'] = cells.group.map({g:i for i,g in enumerate(GROUPS)})
    for district, rows in cells.groupby('powiat'):
        drivers[district] = rows[['rel','lang','group','urban','rural',*ALL]].values.tolist()
    identity = pd.read_csv(ROOT/'outputs/validation/area_identity.csv')
    for (district, scope), rows in identity.groupby(['powiat','area']):
        matrix = rows.set_index('scenario').loc[ALL,GROUPS].to_numpy()
        if matrix.shape != (len(ALL),len(GROUPS)) or not np.isfinite(matrix).all() or (matrix<0).any():
            raise ValueError(f'Invalid scenario split for {district}')
        splits.setdefault(district,{})[scope] = (matrix.ravel()*10).round(5).tolist()
    table12 = source_tables()
    areas = []
    for _, row in districts().sort_values('powiat').iterrows():
        shape = row.geometry.simplify(60)
        rings = [[[round(x), -round(y)] for x, y in ring.coords]
                 for poly in getattr(shape, 'geoms', [shape])
                 for ring in (poly.exterior, *poly.interiors)]
        point = shape.representative_point()
        split = splits.pop(row.powiat,{})
        expected = {'city':{'urban'}, 'rural':{'rural'}}.get(row.area_scope, {'urban','rural'})
        if set(split) != expected:
            raise ValueError(f'Missing or unexpected area fits for {row.powiat}')
        areas.append(dict(name=row.powiat, drivers=drivers.pop(row.powiat), split=split, region=row.voiv, rings=rings, checks=checks.pop(row.powiat, {}),
                          t11=table11.pop(row.powiat,None), t12=table12.pop(row.powiat,None),
                          x=round(point.x), y=-round(point.y),
                          sums=[int(row[c]) * 10 for c in cols],
                          method=row.area_method, scope=row.area_scope, note=row.area_note, language=bool(row.table12_total),
                          seatPop=row.seat_pop, centrePop=row.centre_pop, proxyPop=row.proxy_pop,
                          settlementPop=row.settlement_pop, local=row.settlement_pct, nonproxy=row.nonproxy_pct,
                          gap=max(0,row.difference), coverage=row.mapped_pct, remainder=row.city_remainder, before=row.before_remainder_pct, mapped=row.mapped, best=row.best_pop,
                          settlements=row.settlements, seats=row.gmina_seats, cities=row.city_centres))
    if splits:
        raise ValueError(f'Unmatched model districts {list(splits)}')
    if table11:
        raise ValueError(f'Unmatched Table 11 districts {list(table11)}')
    if table12:
        raise ValueError(f'Unmatched Table 12 districts {list(table12)}')
    if checks:
        raise ValueError(f'Unmatched validation districts {list(checks)}')
    attach_unlocated(areas)
    index = pd.read_csv(ROOT/'outputs/coverage/municipal_points.csv')
    attach_pending(areas, index)
    located = index.dropna(subset=['reference']).sort_values('pop31').fillna('')
    municipal = [dict(names=list(dict.fromkeys([r.name,r.modern])), x=round(r.x), y=-round(r.y),
                      unit=r.unit, district=r.powiat, reference=r.reference, locationNote=r.location_note, qid=r.qid, kind=r.section, pop31=int(r.pop31),
                      pop21=r.pop21, bld31=r.bld31, area=r.area, marks=r.marks,
                      page=int(r.page), part=r.part, status=r.status, indexRow=r.index_row)
                 for r in located.itertuples()]
    matches = pd.read_csv(ROOT/'outputs/coverage/settlement_municipal.csv')
    by_row = {p['indexRow']: p for p in municipal}
    for r in matches.itertuples():
        p = by_row[r.index_row]
        point = frame.iloc[r.record-1]
        if (p['pop21'] != r.pop21 or point.pop21 != r.pop21 or point['name'] != r.name
                or p['names'][0] != r.name_index or 'censusRecord' in p):
            raise ValueError(f'Stale municipal match for {r.index_row}')
        p.update(censusRecord=r.record, censusBuildings=int(r.bld21), censusOffset=r.offset_m,
                 censusGap=r.gap31, growthInput=r.growth_input)
    collisions = pd.read_csv(ROOT/'config/growth_collisions.csv')
    for index_row, claims in collisions.groupby('index_row'):
        marker = by_row[index_row]
        winner, = claims[claims.linked].itertuples()
        marker['recoveredGrowth'] = winner.decision == 'use'
        marker['competing'] = [dict(name=r.name, population=int(r.pop),
                                    key=f'{r.vol}/{r.page}/{r.row}')
                               for r in claims[~claims.linked].itertuples()]
    outlines = attach_location_reviews(municipal,frame)
    references = []
    for layer in ('wilno_reference', 'wilno_1921_review', 'wilno_municipalities'):
        refs = pd.read_csv(ROOT / 'outputs/coverage' / (layer + '.csv')).fillna('')
        for r in refs.itertuples():
            link = {} if layer == 'wilno_reference' else dict(candidate=r.candidate_id,
                   offset=r.offset_m, basis=r.match_basis, status=r.link_status)
            if layer == 'wilno_municipalities':
                references.append(dict(names=list(dict.fromkeys([r.name, r.geonames_name])),
                                       x=r.x, y=-r.y, district=r.powiat, pop31=r.pop31,
                                       kind=r.section, note=r.note, page=r.page, **link))
            elif layer == 'wilno_reference':
                names = list(dict.fromkeys(filter(None, [r.modern, r.primary_name, r.lt, r.be, r.pl])))
                references.append(dict(names=names, x=r.x, y=-r.y, district=r.powiat,
                                       qid=r.qid, kind=r.types, country=r.country.title()))
            else:
                references.append(dict(names=[r.name or 'Unnamed record'], x=r.x, y=-r.y,
                                       district=r.powiat, pop21=r.pop21, quality=r.quality,
                                       source=f'{r.vol} · {r.page} · row {r.row}',
                                       origin=f'{r.powiat_1921} · {r.gmina}', **link))
    review = pd.read_csv(ROOT/'config/reviewed_gazetteer.csv').fillna('')
    details = {r.name+'|'+r.qid+'|'+r.quality:[r.ukrainian,r.page,int(r.row),r.evidence] for r in review.itertuples()}
    for r in pd.read_csv(ROOT/'config/shared_relocations.csv').fillna('').itertuples():
        evidence = (f'Provisional relocation from a shared point. {int(r.agree)} of five nearby exact matches '
                    f'agree on the historical municipality and district. None agreed at the earlier point.')
        if r.register:
            evidence += f' Polish register {r.register} is {r.register_m:.0f} m from the adopted location.'
        details[r.name+'|'+r.qid] = [r.modern,r.page,int(r.row),evidence]
    for r in pd.read_csv(ROOT/'config/ordered_villages.csv').fillna('').itertuples():
        evidence = (f'Provisional match from “{r.source_name}”. Name edits after normalization · {r.edits}. '
                    f'{r.agree} of five nearby reference points agree on municipality and district.')
        if r.ordered:
            evidence += f' The name falls between {r.before} and {r.after} in the village list.'
        details[r.name+'|'+r.qid] = [r.source_name,r.page,int(r.row),evidence]
    for r in pd.read_csv(ROOT/'config/ocr_villages.csv').fillna('').itertuples():
        reason = 'exact normalised match' if not r.edits else 'one letter changed, added or removed'
        evidence = (f'Provisional location from the 1921 label “{r.label_ocr}” ({reason}). '
                    f'{r.agree} of the five nearest reference points agree on municipality and district.')
        details[r.name+'|'+r.qid] = [r.source_name,r.page,int(r.row),evidence]
    register_ocr = {r.record:[r.source_name,r.label_ocr,int(r.edits),int(r.agree)]
                    for r in pd.read_csv(ROOT/'config/register_ocr.csv').fillna('').itertuples()}
    params = yaml.safe_load((ROOT/'config/scenarios.yaml').read_text())['params']
    components = pd.read_csv(ROOT/'outputs/coverage/component_index.csv')
    component_review = {}
    for r in components.itertuples():
        if r.index_row in component_review:
            raise ValueError('Multiple component claims for one municipal entry')
        component_review[r.index_row] = dict(
            label=r.label_ocr, vol=r.vol, page=r.page, row=r.row, population=int(r.pop21),
            totals=[int(r.sex_sum), int(r.religion_sum), int(r.nationality_sum)],
            buildings=int(r.bld21), repeated=r.same_count_elsewhere, supported=r.within_gap,
            offset=round(r.offset_m) if pd.notna(r.offset_m) else None, quality=r.quality,
            record=int(r.record) if pd.notna(r.record) else None)
    sources = settlement_sources(frame)
    provenance = {int(r.Index): [r.vol, r.page, int(r.row), r.method]
                  for r in sources.itertuples()}
    margins = {int(r.Index): [int(r.pop21), r.religion, int(r.religion_sum),
                              r.nationality, int(r.nationality_sum), int(r.unstated_redistributed)]
               for r in sources.itertuples() if r.religion != 'balanced'
               or r.nationality != 'balanced' or r.unstated_redistributed}
    subtraction = pd.read_csv(ROOT/'outputs/coverage/subtraction_review.csv')
    gaps = {}
    for r in subtraction[subtraction.status.eq('mapped')].itertuples():
        i = int(r.record)-1
        if provenance[i] != [r.vol, r.page, r.row, 'derived_gmina_total']:
            raise ValueError(f'Stale subtraction review for record {r.record}')
        if r.missing_rows:
            gaps[i] = r.missing_key.split('|')
    return dict(params=params, gaps=gaps, margins=margins, componentReview=component_review, provenance=provenance, residuals=residual_comparisons(frame, sources, index),
                census={**census_payload(frame), **district_census(areas)}, registerOCR=register_ocr, review=details, register=register_details(frame), references=references, municipal=municipal, outlines=outlines, indexSize=len(index), areas=areas, groups=[GROUP_NAMES[g] for g in GROUPS], scenarios=ALL,
                meta=meta, counts=counts, shared=shared, positions=positions, paths=paths)


if __name__ == '__main__':
    data = json.dumps(payload(), ensure_ascii=False, allow_nan=False, separators=(',', ':'))
    compressed = base64.b64encode(gzip.compress(data.encode(), compresslevel=6, mtime=0))
    template = Path(__file__).with_name('atlas.html').read_text()
    out = ROOT / 'outputs/maps/settlements.html'
    out.write_text(template.replace('__PAYLOAD__', compressed.decode()))
    print(out, out.stat().st_size)
