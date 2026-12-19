"""Growth of each 1921 locality's gmina, 1921 to 1931, from the 1931 gmina
index (skorowidz_gmin1931.py), for downscale_localities.py.

The index gives every 1932 gmina's people in 1921 and 1931 on the same
(1932) boundaries, so their ratio is the gmina's own growth.  A 1921 locality
is matched to its gmina within the index unit of its 1934 powiat:

  - former Congress Poland and the eastern voivodeships: the 1921 gazetteer
    names the rural gmina a village belongs to (column `gmina`); towns are
    matched by their own name;
  - Galicia, Poznań and Pomorze: every gazetteer row is a gmina, manor
    district or town itself ("II. Gminy", "III. Obszary dworskie",
    "I. Miasta"), matched by its own name.  Galicia's index has no manor
    section: a manor goes to the gmina of its name.

Names are compared on a key without diacritics, spaces and suffixes such as
"m-to" or "(m-ko)" (and their OCR forms, "in-to"); where no key matches, see
`pick` (one name inside the other; a close one, rapidfuzz ratio >= 80; a
town's first word).  A town whose printed name the OCR garbled is tried again
under the GeoNames name the geocoder gave it ("Tarnopai" -> Tarnopol), and a
town that the index lists as a city of its own (Gniezno, Inowrocław) is
matched to that city.  A match is used only where the gazetteer's 1921
people of the gmina (each located row weighted for the unlocated rows of its
1921 powiat) are 50-160 % of the index's 1921 figure: outside that range the
gmina was redrawn between 1921 and 1932 (Borysław's 35,761 of 1921 on the
1932 boundary take in Tustanowice, a village of 13,240 apart in 1921), or
the match is wrong, and its growth does not describe the 1921
villages.

Usage (diagnostics): python gmina_growth.py
"""
import os, re, sys, unicodedata
import numpy as np, pandas as pd

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
RATIO_OK = (0.5, 1.6)


def key(name):
    """'I. Brzozów, m-to' -> 'brzozow'; 'Baligród (m-ko)' -> 'baligrod'."""
    n = str(name)
    n = re.sub(r'^[IV]+\.\s*', '', n)
    n = re.sub(r'^\S{0,2}m\.?\s+', '', n)                  # 'Gm. Środziec', 'Óm. Gałkówek' (OCR)
    # 'm-to', 'm-ko', '(m-ko)', '(m.—o.)', 'miasto', and their OCR forms 'in-to',
    # 'm -ko', 'rn-ko', 'in-lo', '(m-koj': not 'Mościska', 'Morski'
    n = re.sub(r'\(?(?<![^\W\d_])(?:(?:m|in|1n|rn)\s?[-—_:]\s?(?:to|ko|tn|lo|koj)\b|m\.?[-—]\s?o\b\.?'
               r')\)?', ' ', n, flags=re.I)
    # 'Miasto Łódź', 'Gdynia (osada)': not 'Nowe Miasto'
    n = re.sub(r'^\s*miasto\s+|[,(]\s*(?:miasto|osada)\b\)?', ' ', n, flags=re.I)
    n = n.replace('ł', 'l').replace('Ł', 'L')
    n = unicodedata.normalize('NFKD', n)
    n = ''.join(c for c in n if not unicodedata.combining(c))
    return re.sub(r'[^a-z]', '', n.lower())


def unit_of(powiat34):
    """'BIALSKI (BIAŁA KRAKOWSKA)' -> 'bialski'; 'BIAŁYSTOK (MIASTO)' -> 'bialystok m'."""
    p = str(powiat34)
    if p.endswith('(MIASTO)'):
        return key(p.replace('(MIASTO)', '')) + ' m'
    return key(p.split(' (')[0])


def voiv_key(v):
    v = re.sub(r'^Woj\.\s*', '', str(v))
    return 'wilenskie' if key(v) in ('ziemiawilenska', 'wilenskie') else key(v)


def load_index():
    g = pd.concat([pd.read_csv(os.path.join(ROOT, 'data', 'processed', 'gmin1931', f'gminy_cz{p}.csv')).assign(part=p)
                   for p in (1, 2, 3)], ignore_index=True)
    g = g[g.section.isin(['towns', 'rural', 'manor', 'city']) & (g.pop21 > 0) & (g.pop31 > 0)].copy()
    g = g[g.marks.fillna('').str.len() == 0] if 'marks' in g else g     # footnoted figures: not like for like
    g['vk'] = g.voiv.map(voiv_key)
    g['nk'] = g.name.str.replace(r'\s+m$', '', regex=True).map(key)    # cities: 'Gniezno m'
    return g


def section_of(loc):
    """The index section and the name to match for each locality."""
    gm = loc.gmina.fillna('').astype(str)
    own = gm.str.match(r'^(I|II|III)\.\s')                     # Galicia, Poznań, Pomorze: rows are gminas
    town = gm.str.match(r'^I\.\s') | (gm == '(towns)') | loc.kind.isin(['miasto', 'town', 'm-to', 'miasteczko'])
    manor = gm.str.match(r'^III\.\s')
    sec = np.where(town, 'towns', np.where(manor, 'manor', 'rural'))
    name = np.where(own | town, loc.name, gm)
    return pd.Series(sec, index=loc.index), pd.Series(name, index=loc.index)


GENERIC = {'wola', 'nowa', 'nowy', 'nowe', 'stara', 'stary', 'stare', 'wielka', 'wielki', 'mala', 'maly',
           'gora', 'dabrowa', 'wies', 'kolonja', 'osada', 'swiety', 'swieta'}


def pick(nk, keys, first, section, raw):
    """The index key a gazetteer key stands for, and how: exact; contained
    (one name inside the other, 5 letters at least, one candidate only:
    'Kamień' / 'Kamień Koszyrski'); loose (rapidfuzz ratio >= 80, 6 clear of
    the next candidate: OCR noise on either side, 'Wysock' / 'Wyspck');
    first word (towns only, one candidate: 'Tomaszów Rawski' / 'Tomaszów Maz.',
    renamed 1927)."""
    from rapidfuzz import process, fuzz
    if nk in keys:
        return nk, ''
    if len(nk) >= 5:
        c = [k for k in keys if len(k) >= 5 and (nk in k or k in nk)]
        if len(c) == 1:
            return c[0], 'contained'
    top = process.extract(nk, keys, scorer=fuzz.ratio, limit=2)
    if top and top[0][1] >= 80 and (len(top) == 1 or top[1][1] < top[0][1] - 6):
        return top[0][0], f'loose ({top[0][1]:.0f})'
    if section == 'towns':
        w = key(str(raw).split()[0]) if str(raw).split() else ''
        c = [k for k, f in first.items() if f == w] if len(w) >= 5 and w not in GENERIC else []
        if len(c) == 1:
            return c[0], 'first word'
    return None, None


def apply_combined(loc, q, out):
    """Use one growth rate for the complete, reviewed 1921 components of a later unit."""
    if not {'vol', 'page', 'row'} <= set(loc):
        return
    ledger = pd.read_csv(os.path.join(ROOT, 'config', 'combined_matches.csv'))
    rows = loc.loc[loc.vol.isin(ledger.vol), ['vol', 'page', 'row']]
    by_source = rows.groupby(['vol', 'page', 'row']).groups
    assigned = out.groupby(['part', 'unit', 'section', 'gmina']).groups
    # Resolve town estates first. A fuzzy rural match can otherwise claim a
    # different village (Kozowa estate and Kozówka village in Brzeżany).
    for r in ledger.sort_values('section', ascending=False).itertuples():
        ids = []
        for source in r.source.split('|'):
            page, row = source.split('/')
            hits = by_source.get((r.vol, page, int(row)), [])
            if len(hits) != 1:
                break
            ids.append(hits[0])
        else:
            target = (3, r.index_unit, r.section, r.index_name)
            if set(assigned.get(target, [])) - set(ids):
                continue
            if not (q.loc[ids, 'uk'].eq(r.index_unit) & q.loc[ids, 'vk'].eq(r.vol)).all():
                continue
            if loc.loc[ids, 'pop'].tolist() != list(map(int, r.population.split('|'))):
                continue
            for i in ids:
                previous = tuple(out.loc[i, ['part', 'unit', 'section', 'gmina']])
                if previous in assigned:
                    assigned[previous] = assigned[previous].drop(i)
            assigned[target] = pd.Index(ids)
            out.loc[ids, :] = [*target, r.pop21, r.pop31, 'combined index']


def resolve_collisions(loc, out):
    """Retain a reviewed exact municipal return when weaker claims fail together."""
    if not {'vol','page','row','bld','verified'} <= set(loc):
        return
    ledger = pd.read_csv(os.path.join(ROOT, 'config', 'growth_collisions.csv'))
    by_target = out.groupby(['part','unit','section','gmina']).groups
    for _, group in ledger.groupby('index_row'):
        if group.decision.eq('review').all() or group.decision.eq('parent').any():
            continue
        winner, = group[group.decision.eq('use')].itertuples()
        target = (winner.part,winner.unit,winner.section,winner.index_name)
        ids = by_target.get(target, [])
        if not len(ids):
            continue
        sources = {(loc.at[i,'vol'],loc.at[i,'page'],loc.at[i,'row']):i for i in ids}
        if set(sources) != set(zip(group.vol,group.page,group.row)) or len(ids) != len(group):
            raise ValueError(f'Check competing returns for {target}')
        for r in group.itertuples():
            i = sources[r.vol,r.page,r.row]
            if (loc.at[i,'pop'] != r.pop or loc.at[i,'name'] != r.name
                    or out.at[i,'g21'] != r.pop21 or out.at[i,'g31'] != r.pop31
                    or out.at[i,'how'] != r.match+'; 1921 differs: not used'):
                raise ValueError(f'Changed municipal claim for {target}')
            if r.decision == 'use':
                if (r.match != 'unit' or not loc.at[i,'verified'] or r.pop != r.pop21
                        or loc.at[i,'bld'] != r.bld21 or not RATIO_OK[0] <= loc.at[i,'weight'] <= RATIO_OK[1]):
                    raise ValueError(f'Check exact 1921 return for {target}')
                out.at[i,'ratio21'] = loc.at[i,'weight']
                out.at[i,'how'] = 'reviewed exact return'
            elif r.decision != 'exclude' or not r.match.startswith(('unit, loose','unit, contained')):
                raise ValueError(f'Check weaker claim for {target}')


def match(loc):
    """loc: localities with columns vol, gmina, name, kind, pop, weight,
    powiat34, voiv34.  Returns a frame on loc's index: part, unit, section,
    gmina (index name), g21, g31 (the index gmina's people), how; NaN where
    not matched or not used."""
    idx = load_index()
    sec, nm = section_of(loc)
    q = pd.DataFrame({'uk': loc.powiat34.map(unit_of), 'vk': loc.voiv34.map(voiv_key), 'sec': sec, 'nk': nm.map(key)},
                     index=loc.index)
    # the index's unit keys carry OCR noise ('nodwornianski', 'radziecbowski') and
    # a mark for a second powiat of a name ('szczuczynski#2'): a 1934 powiat
    # takes the closest unit of its voivodeship
    from rapidfuzz import process, fuzz
    idx['uk'] = idx.unit.str.replace(r'#\d$', '', regex=True)
    for (vk, uk) in set(zip(q.vk, q.uk)) - set(zip(idx.vk, idx.uk)):
        units = sorted(set(idx[(idx.vk == vk) & (idx.section != 'city')].uk))
        hit = process.extractOne(uk, units, scorer=fuzz.ratio, score_cutoff=85)
        if hit:
            q.loc[(q.vk == vk) & (q.uk == uk), 'uk'] = hit[0]
    # Galicia: no manor section; Poznań / Pomorze manors in their own
    has_manor = set(idx[idx.section == 'manor'].uk)
    q.loc[(q.sec == 'manor') & ~q.uk.isin(has_manor), 'sec'] = 'rural'
    by = {k: v for k, v in idx.groupby(['vk', 'uk', 'section'])}
    # cities of their own in the index (Gniezno, Inowrocław: towns of a powiat by 1934)
    city = {k: v for k, v in idx[idx.section == 'city'].groupby(['vk', 'nk']) if len(v) == 1}
    # the geocoder's GeoNames name for a town whose own name is OCR-garbled ('Tarnopai')
    gn = loc.gn_name.where(loc.quality.isin(['exact', 'good', 'fuzzy'])) if 'gn_name' in loc else \
        pd.Series(np.nan, index=loc.index)
    out = pd.DataFrame(index=loc.index, columns=['part', 'unit', 'section', 'gmina', 'g21', 'g31', 'how'], dtype=object)
    for (vk, uk, s), qq in q.groupby(['vk', 'uk', 'sec']):
        cand = by.get((vk, uk, s))
        if cand is None:                                        # a unit renamed or split by 1934: the voivodeship
            cand = idx[(idx.vk == vk) & (idx.section == s)]
            how0 = 'voivodeship'
        else:
            how0 = 'unit'
        if cand.empty:
            continue
        ks = cand.drop_duplicates('nk', keep=False).set_index('nk')   # a name twice in a unit: ambiguous
        keys = list(ks.index)
        first = ks.name.str.split().str[0].map(key)
        for nk, ix in qq.groupby('nk').groups.items():
            if not nk:
                continue
            hit, how = pick(nk, keys, first, s, loc.loc[ix[0], 'gmina'] if s == 'rural' else loc.loc[ix[0], 'name'])
            r = ks.loc[hit] if hit is not None else None
            g0 = gn.loc[ix].dropna()
            gk = key(g0.iloc[0]) if s == 'towns' and len(g0) else ''
            if r is None and gk and gk != nk:
                hit, how = pick(gk, keys, first, s, g0.iloc[0])
                if hit is not None:
                    r, how = ks.loc[hit], 'GeoNames name' + (', ' + how if how else '')
            if r is None and s == 'towns':
                c = city.get((vk, nk), city.get((vk, gk)))
                if c is not None:
                    r, how = c.iloc[0], 'city'
            if r is None:
                continue
            out.loc[ix, ['part', 'unit', 'section', 'gmina', 'g21', 'g31', 'how']] = \
                [r.part, r.unit, r.section, r['name'], r.pop21, r.pop31, how0 + (', ' + how if how else '')]
    apply_combined(loc, q, out)
    # Służewo in Nieszawa and Skłudzewo in Toruń are distinct municipalities.
    if {'vol','page','row'} <= set(loc):
        unrelated = (loc.vol.eq('warszawskie') & loc.page.eq('p-115') & loc.row.eq(48)
                     & loc.gmina.eq('Służewo') & out.gmina.eq('Skłudzewo'))
        out.loc[unrelated,['g21','g31']] = np.nan
        out.loc[unrelated,'how'] = 'different municipality, not used'
    # the gazetteer's 1921 people of each matched gmina against the index's
    m = out.g21.notna()
    est = (loc.loc[m, 'pop'] * loc.loc[m, 'weight']).groupby([out.loc[m, 'part'], out.loc[m, 'unit'],
                                                              out.loc[m, 'section'], out.loc[m, 'gmina']]).transform('sum')
    ratio = est / out.loc[m, 'g21'].astype(float)
    out['ratio21'] = np.nan
    out.loc[m, 'ratio21'] = ratio
    bad = m & ~out.ratio21.between(*RATIO_OK)
    out.loc[bad, 'how'] = out.loc[bad, 'how'] + '; 1921 differs: not used'
    resolve_collisions(loc, out)
    return out


def usable(out):
    return out.g21.notna() & ~out.how.fillna('').str.contains('not used')


if __name__ == '__main__':
    L = pd.read_csv(os.path.join(ROOT, 'data', 'processed', 'localities_1931_downscaled.csv'), low_memory=False)
    L = L[L.pop21 > 0].rename(columns={'pop21': 'pop', 'powiat': 'powiat34', 'voiv': 'voiv34'})
    L['weight'] = 1.0
    o = match(L)
    u = usable(o)
    print(f'{len(L):,} localities, {L["pop"].sum():,.0f} people in 1921: matched {o.g21.notna().mean():.1%} '
          f'of rows; used {u.mean():.1%} of rows, {L.loc[u, "pop"].sum() / L["pop"].sum():.1%} of people')
    s = pd.DataFrame({'vol': L.vol, 'm': o.g21.notna(), 'u': u, 'p': L['pop']})
    print(s.groupby('vol').apply(lambda d: pd.Series({'rows': len(d), 'matched': d.m.mean(), 'used': d.u.mean(),
                                                      'people used': d.p[d.u].sum() / d.p.sum()}),
                                 include_groups=False).round(3).to_string())
