"""Religion-anchored reallocation model, v0 (powiat level, 1931).

1. For each powiat, estimate the religion x mother-tongue table from the two
   published margins by iterative proportional fitting (IPF), starting from a
   plausibility seed.  (v1 will seed with the voivodeship Tabl. 10 cross-tabs,
   separately for towns and countryside.)
2. Map every religion x language cell to identity groups with the scenario
   shares in config/scenarios.yaml.
3. Write per-powiat estimates for each scenario plus low/high ranges.

Outputs (data/processed/):
  model_v0_cells.csv     estimated religion x language cells per powiat
  model_v0_identity.csv  identity groups per powiat and scenario, with ranges
"""
import os
import numpy as np, pandas as pd, yaml

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
REL = ['rc', 'gc', 'orth', 'ev', 'jew', 'ochr', 'oth']
LANG = ['pl', 'ukr', 'rus', 'bel', 'ru', 'de', 'yi', 'he', 'tut', 'lit', 'cz', 'other']
GROUPS = ['pl', 'ukr', 'bel', 'polesian', 'jew', 'de', 'lit', 'ru', 'cz', 'other']
GROUP_NAMES = {'pl': 'Poles', 'ukr': 'Ukrainians (incl. Ruthenians)', 'bel': 'Belarusians',
               'polesian': 'Polesians (tutejsi)', 'jew': 'Jews', 'de': 'Germans',
               'lit': 'Lithuanians', 'ru': 'Russians', 'cz': 'Czechs', 'other': 'Others'}

# plausibility seed: rows = religion, cols = language (order of LANG)
_e = 1e-4
SEED = np.array([
    #  pl    ukr   rus   bel   ru    de    yi    he    tut   lit   cz    other
    [1.0,  0.2,  0.2,  0.5,  0.02, 0.3,  _e,   _e,   0.05, 1.0,  0.3,  0.3],   # rc
    [0.3,  1.0,  1.0,  0.02, 0.02, 0.02, _e,   _e,   0.05, 1e-3, 0.02, 0.1],   # gc
    [0.1,  1.0,  1.0,  1.0,  1.0,  1e-3, _e,   _e,   1.0,  1e-3, 0.3,  0.3],   # orth
    [0.5,  0.05, 0.02, 0.02, 0.05, 1.0,  _e,   _e,   0.01, 0.05, 0.5,  0.3],   # ev
    [0.15, 3e-3, 3e-3, 3e-3, 0.02, 0.02, 1.0,  1.0,  _e,   _e,   _e,   0.02],  # jew
    [0.5,  0.3,  0.2,  0.2,  1.0,  0.5,  _e,   _e,   0.1,  0.05, 0.5,  0.5],   # other Christian
    [0.3,  0.3,  0.3,  0.3,  0.3,  0.3,  0.05, 0.05, 0.3,  0.3,  0.3,  1.0],   # other / none
])

T10_REL = {'rc': ['rc'], 'gc': ['gc'], 'orth': ['orth'], 'ev': ['ev_aug', 'ev_ref', 'ev_uni', 'ev_unsp'],
           'jew': ['jew'], 'ochr': ['ochr'], 'oth': ['onchr', 'undet', 'notgiven']}
T10_LANG = {'pl': ['pl'], 'ukr': ['ukr'], 'rus': ['rus'], 'bel': ['bel'], 'ru': ['ru'], 'de': ['de'],
            'yi': ['yi'], 'he': ['he'], 'tut': ['tut'], 'lit': ['lit'], 'cz': ['cz'], 'other': ['other', 'notgiven']}
GOOD = ('ocr', 'derived', 'anchor_ok', 'soft_ok', 'replaced_by_sum')

def load_tabl10_seeds(section='total'):
    """{voivodeship: (seed matrix, rows_from_tabl10, other_split)} from
    data/processed/tabl10/*.csv.  A religion row is used only if every one of
    its Tabl. 10 blocks passed a check; otherwise the default row is kept."""
    import glob
    sys_path = os.path.join(ROOT, 'scripts')
    import sys; sys.path.insert(0, sys_path)
    from assemble_tabl10 import VOL_TO_VOIV
    out = {}
    for f in glob.glob(os.path.join(ROOT, 'data', 'processed', 'tabl10', '*.csv')):
        d = pd.read_csv(f)
        vol = d.volume.iloc[0]
        voiv = VOL_TO_VOIV.get(vol)
        if voiv is None:
            continue
        d = d[(d.section == section) & (d.sex == 'r') & (d.language != 'total')]
        if d.empty:              # no rows for this section
            continue
        ok = d.status.astype(str).apply(lambda st: (st.split('|')[0] in ('ocr', 'anchor_ok', 'replaced_by_sum', 'manual')
                                                    or st.startswith('derived') or 'soft_ok' in st)
                                        and 'conflict' not in st and 'vs_anchor' not in st
                                        and 'exceeds_parent' not in st and 'anchor_mismatch' not in st)
        d = d[ok]
        # Kielce p. 58 lacks the dominant RC row and most Protestant
        # denominators. Do not extrapolate its small surviving subgroups.
        partial_kielce = (vol == 'Woj_kieleckie' and section == 'total'
                          and 'rc' not in set(d.religion))
        seed = SEED.copy()
        used = []
        for i, r in enumerate(REL):
            if partial_kielce and r in ('ev', 'oth'):
                continue
            parts = d[d.religion.isin(T10_REL[r])]
            if parts.religion.nunique() < len(T10_REL[r]) and r not in ('ev', 'oth'):
                continue
            if parts.empty:
                continue
            row = np.array([parts[parts.language.isin(T10_LANG[l])].n.sum() for l in LANG], float)
            if row.sum() <= 0:
                continue
            row = row / row.sum()
            seed[i] = row + 1e-4 * SEED[i] / SEED[i].sum()
            used.append(r)
        tot = d[d.religion != 'total'].groupby('language').n.sum()
        oth = {k: float(tot.get(k, 0)) for k in ('tut', 'lit', 'cz', 'other')}
        so = sum(oth.values())
        split = {k: v / so for k, v in oth.items()} if so > 0 else None
        out[voiv] = (seed, used, None if partial_kielce else split)
    return out

T11_REL = {'rc': ['rc'], 'gc': ['gc'], 'orth': ['orth'], 'ev': ['ev_aug', 'ev_ref', 'ev_uni', 'ev_unsp'],
           'jew': ['jew'], 'ochr': ['ochr'], 'oth': ['onchr', 'undet', 'notgiven']}

def load_powiat_tables(include_language_only=False, include_totals=False):
    """{powiat: {area: (religion vector, language vector)}} from the OCR'd
    Tables 11/12. By default require verified or derived totals and both
    areas in both tables. include_language_only allows absent religion
    vectors. include_totals also keeps standalone Table 12 totals."""
    import glob
    out = {}
    ok = lambda st: str(st).split('|')[0] in ('ocr', 'derived_u+r', 'derived_t-u', 'derived_t-r') \
        and 'conflict' not in str(st)
    t11 = {}
    for f in glob.glob(os.path.join(ROOT, 'data', 'processed', 'tabl11', '*.csv')):
        d = pd.read_csv(f)
        d = d[(d.sex == 'r') & ~d.powiat.str.startswith('?') & (d.powiat != 'VOIVODESHIP')]
        for (pw, area), g in d.groupby(['powiat', 'area']):
            if not g.status.map(ok).all() or g.n.isna().any():
                continue
            v = g.set_index('category').n
            t11[(pw, area)] = np.array([sum(v.get(c, 0) for c in T11_REL[r]) for r in REL], float)
    t12 = {}
    for f in glob.glob(os.path.join(ROOT, 'data', 'processed', 'tabl12', '*.csv')):
        d = pd.read_csv(f)
        d = d[(d.sex == 'r') & ~d.powiat.str.startswith('?') & (d.powiat != 'VOIVODESHIP')]
        for (pw, area), g in d.groupby(['powiat', 'area']):
            if not g.status.map(ok).all() or g.n.isna().any():
                continue
            v = g.set_index('category').n
            t12[(pw, area)] = np.array([sum(v.get(c, 0) for c in T10_LANG[l]) for l in LANG], float)
    for key, counts in t12.items():
        pw, area = key
        if key in t11 or include_language_only or (include_totals and area == 'total'):
            out.setdefault(pw, {})[area] = (t11.get(key), counts)
    return {pw: a for pw, a in out.items() if {'total', 'urban', 'rural'} <= set(a)
            or (include_totals and 'total' in a)}

def town_shares_t11():
    """{powiat: share of each religion (REL) living in towns}, from Tabl. 11
    where its all-areas and towns rows are verified or derived."""
    import glob
    ok = lambda st: str(st).split('|')[0] in ('ocr', 'derived_u+r', 'derived_t-u', 'derived_t-r') \
        and 'conflict' not in str(st)
    out = {}
    for f in glob.glob(os.path.join(ROOT, 'data', 'processed', 'tabl11', '*.csv')):
        d = pd.read_csv(f)
        d = d[(d.sex == 'r') & ~d.powiat.str.startswith('?') & (d.powiat != 'VOIVODESHIP')]
        for pw, g in d.groupby('powiat'):
            v = {}
            for area, ga in g.groupby('area'):
                if ga.status.map(ok).all() and not ga.n.isna().any():
                    n = ga.set_index('category').n
                    v[area] = np.array([sum(n.get(c, 0) for c in T11_REL[r]) for r in REL], float)
            if 'total' in v and 'urban' in v:
                out[pw] = np.divide(v['urban'], v['total'], out=np.zeros(len(REL)), where=v['total'] > 0)
    return out

def ipf(seed, rows, cols, iters=500, tol=1e-7):
    m = seed.copy()
    for _ in range(iters):
        rs = m.sum(axis=1)
        m *= np.divide(rows, rs, out=np.zeros_like(rows), where=rs > 0)[:, None]
        cs = m.sum(axis=0)
        m *= np.divide(cols, cs, out=np.zeros_like(cols), where=cs > 0)[None, :]
        if np.abs(m.sum(axis=1) - rows).max() < tol * max(1, rows.sum()):
            break
    return m

def margins(row, cfg, split_override=None, *, short_results=False):
    pop = float(row['pop31'])
    r = np.array([row['rel31_' + k] for k in REL], float)
    r = np.nan_to_num(r)
    split = split_override or cfg['other_language_split'].get(row['voiv'], cfg['other_language_split']['default'])
    oth = float(row['lang31_oth'])
    l = np.array([row['lang31_pl'], row['lang31_ukr'], row['lang31_rus'], row['lang31_bel'],
                  row['lang31_ru'], row['lang31_de'], row['lang31_yi'], row['lang31_he'],
                  oth * split.get('tut', 0), oth * split.get('lit', 0),
                  oth * split.get('cz', 0), oth * split.get('other', 0)], float)
    l = np.nan_to_num(l)
    if short_results and row['powiat'] == 'WILNO (MIASTO)':
        # The base omits 1,964 people. GUS short results p.346 separately
        # reports Lithuanian. Retain the remaining gap as unspecified.
        source = pd.read_csv(os.path.join(ROOT, 'research/wilno/wilno1931.csv'))
        city, = source[(source.county == 'WIL.wilno') & (source.stratum == 'C')].itertuples()
        if (city.pop != pop or city.page != 346 or city.lt != 1579 or
                pop - l.sum() != 1964 or city.pl != l[0] or city.be != l[3] or
                city.ru != l[4] or city.yi != l[6] + l[7]):
            raise ValueError('Reconcile Wilno city languages before fitting')
        l[LANG.index('lit')] = city.lt
        l[LANG.index('other')] = pop - l.sum()
    # both margins rescaled to the published total (differences are < 1 %)
    return r * pop / r.sum(), l * pop / l.sum()

def assign(rel, lang, p, ctx):
    """Identity shares {group: share} for one religion x language cell."""
    def eslav(x):
        u = ctx['ukr_share']
        return {'ukr': x * u, 'bel': x * (1 - u)}
    def add(d, e):
        for k, v in e.items():
            d[k] = d.get(k, 0) + v
        return d
    east_ev = ctx['german_colonist'] and rel == 'ev'
    if lang in ('yi', 'he'):
        return {'jew': 1.0}
    if rel == 'jew':
        if lang == 'pl':
            return {'jew': p['jew_polish_to_jew'], 'pl': 1 - p['jew_polish_to_jew']}
        return {'jew': 1.0} if p['jew_polish_to_jew'] > 0 else {lang if lang in GROUPS else 'other': 1.0}
    if lang == 'de':
        return {'de': 1.0}
    if lang in ('lit', 'cz', 'other'):
        return {lang: 1.0}
    if lang == 'tut':
        s = p['tutejszy_to_eslav']
        return add({'polesian': 1 - s}, eslav(s))
    if east_ev and lang in ('pl', 'ukr', 'rus', 'bel', 'ru'):
        s = p['ev_nonde_to_de_east']
        base = assign('rc' if lang == 'pl' else 'orth', lang, {**p, 'rc_polish_to_bel': 0,
                      'rc_polish_to_lit': 0, 'silesia_rc_polish_to_de': 0,
                      'orth_polish_to_eslav': 0, 'orth_russian_to_eslav': 0}, {**ctx, 'german_colonist': False})
        return add({'de': s}, {k: v * (1 - s) for k, v in base.items()})
    if lang in ('ukr', 'rus'):
        if rel == 'rc':
            s = p['rc_ukr_to_ukr']
            return {'ukr': s, 'pl': 1 - s}
        return {'ukr': 1.0}
    if lang == 'bel':
        if rel == 'rc':
            s = p['rc_bel_to_bel']
            return {'bel': s, 'pl': 1 - s}
        return {'bel': 1.0}
    if lang == 'ru':
        if rel == 'orth':
            s = p['orth_russian_to_eslav']
            return add({'ru': 1 - s}, eslav(s))
        return {'ru': 1.0}
    # lang == 'pl'
    if rel == 'gc':
        s = p['gc_polish_to_ukr']
        return {'ukr': s, 'pl': 1 - s}
    if rel == 'orth':
        s = p['orth_polish_to_eslav']
        return add({'pl': 1 - s}, eslav(s))
    if rel == 'rc':
        b = p['rc_polish_to_bel'] * ctx['w_bel']
        t = p['rc_polish_to_lit'] * ctx['w_lit']
        g = p['silesia_rc_polish_to_de'] * ctx['w_sil']
        return {'bel': b, 'lit': t, 'de': g, 'pl': 1 - b - t - g}
    return {'pl': 1.0}

def load_split():
    """Per-powiat bounds of the Ukrainian share of local East Slavs
    (config/eslav_split.csv, from calibrate_eslav_split.py)."""
    f = os.path.join(ROOT, 'config', 'eslav_split.csv')
    return pd.read_csv(f).set_index('powiat') if os.path.exists(f) else pd.DataFrame()

def context(row, cfg, split, which='best'):
    z = cfg['zones']
    es = cfg['eslav_ukr_share']
    name, voiv = row['powiat'], row['voiv']
    if name in split.index:
        u = split.at[name, which]
    else:
        u = es.get('powiat', {}).get(name, es['default_by_voiv'].get(voiv, 1.0))
    return {'ukr_share': float(u),
            'w_bel': float(z['belarusian_catholic'].get(name, 0)),
            'w_lit': float(z['lithuanian'].get(name, 0)),
            'w_sil': float(z['silesia_prussian'].get(name, 0)),
            'german_colonist': voiv in z['german_colonist_east_voivs']}

def checked_fit(seed, rows, cols):
    """Fit district margins to within one thousandth of a person."""
    fitted = ipf(seed, rows, cols, iters=20000, tol=1e-10)
    if (not np.isfinite(fitted).all() or (fitted < 0).any()
            or np.max(np.abs(fitted.sum(axis=1) - rows)) > .001
            or np.max(np.abs(fitted.sum(axis=0) - cols)) > .001):
        raise ArithmeticError('District fit did not reproduce both margins')
    return fitted


def area_languages(languages, town_share, urban_total):
    """Balance the area totals while retaining each district language count."""
    urban = languages * town_share
    rural = languages - urban
    if abs(urban.sum() - urban_total) < 1e-7:
        return urban, rural
    # Joint raking preserves the odds ratios of the area by language table.
    return checked_fit(np.stack([urban, rural]),
                       np.array([urban_total, languages.sum() - urban_total]), languages)


def joint_fit(urban, rural, languages, town_seed, country_seed):
    """Preserve both area religion margins and one district language margin."""
    rows = np.concatenate([urban, rural]).astype(float)
    if (rows < 0).any() or not np.isclose(rows.sum(), languages.sum(), atol=1e-6, rtol=0):
        raise ValueError('Inconsistent area and district populations')
    cells = checked_fit(np.vstack([town_seed, country_seed]), rows, languages)
    return cells[:len(urban)], cells[len(urban):]


def language_fit(urban, rural, religions, common, town, country):
    """Fit available language splits to district religion totals."""
    u, r = joint_fit(urban, rural, religions, np.sqrt(common * town).T,
                     np.sqrt(common * country).T)
    return u.T, r.T


SHORT_AREAS = {'OSZMIAŃSKI': ('WIL.oszmiana', 334),
               'WILEŃSKO-TROCKI': ('WIL.wilno', 358)}
# The abridged volume reports combined Yiddish/Hebrew and a residual.
SHORT_GROUPS = [('pl',), ('bel',), ('ru',), ('lit',), ('yi','he'),
                ('ukr','rus','de','tut','cz','other')]


def short_counts(district):
    county, page = SHORT_AREAS[district]
    raw = pd.read_csv(os.path.join(ROOT, 'research/wilno/wilno1931.csv'))
    rows = raw[(raw.county == county) & (raw.page == page)].set_index('stratum').loc[['T','R']]
    totals = rows['pop'].to_numpy()
    detail = pd.read_csv(os.path.join(ROOT, 'data/processed/tabl11/Woj_wileńskie.csv'))
    verified = detail[(detail.powiat == district) & (detail.sex == 'r') &
                      (detail.category == 'total') & (detail.status == 'ocr')]
    if not np.array_equal(verified.set_index('area').loc[['urban','rural'],'n'], totals):
        raise ValueError(f'Check religion and short results totals for {district}')
    counts = rows[['pl','be','ru','lt','yi']].to_numpy(float)
    counts = np.column_stack([counts, totals - counts.sum(axis=1)])
    if not np.isfinite(counts).all() or (counts < 0).any() or (counts[:,-1] < rows.oth).any():
        raise ValueError(f'Check abridged language counts for {district}')
    return counts


def short_fit(urban, rural, languages, town_seed, country_seed, counts):
    """Fit grouped area totals while preserving all district languages."""
    languages = np.asarray(languages, dtype=float)
    counts = np.asarray(counts, dtype=float)
    urban, rural = np.asarray([urban, rural], dtype=float)
    for margin in (languages, counts, urban, rural):
        if not np.isfinite(margin).all() or (margin < 0).any():
            raise ValueError("Invalid abridged margin")
    if not np.isclose(urban.sum() + rural.sum(), languages.sum(), rtol=0, atol=.001):
        raise ValueError("Area and language populations disagree")
    groups = [[LANG.index(k) for k in group] for group in SHORT_GROUPS]
    totals = np.array([languages[g].sum() for g in groups])
    share = np.divide(counts[0], counts.sum(axis=0), out=np.zeros_like(totals),
                      where=counts.sum(axis=0)>0)
    targets = np.stack(area_languages(totals, share, urban.sum()))
    areas = np.stack([urban, rural])
    cells = np.stack([town_seed, country_seed]).astype(float)
    membership = np.zeros((len(LANG), len(groups)))
    for i, g in enumerate(groups):
        membership[g,i] = 1
    # Alternate area religion, district language and grouped area language constraints.
    for _ in range(20000):
        for axis, goal in [(2, areas), ((0,1), languages)]:
            observed = cells.sum(axis=axis)
            ratio = np.divide(goal, observed, out=np.zeros_like(goal), where=observed>0)
            cells *= ratio[...,None] if axis == 2 else ratio
        observed = cells.sum(axis=1) @ membership
        ratio = np.divide(targets, observed, out=np.zeros_like(targets), where=observed>0)
        cells *= (ratio @ membership.T)[:,None,:]
        if (np.max(abs(cells.sum(axis=2)-areas)) < .0005 and
                np.max(abs(cells.sum(axis=(0,1))-languages)) < .0005 and
                np.max(abs(cells.sum(axis=1) @ membership-targets)) < .0005):
            return cells[0], cells[1]
    raise ArithmeticError('Could not reconcile abridged language margins')


from functools import lru_cache


@lru_cache(maxsize=1)
def national_returns():
    from short_national import reconcile, split_cities, OUT
    source = pd.read_csv(OUT/'strata.csv')
    base = pd.read_csv(os.path.join(ROOT, 'data/processed/powiat_base_1931.csv'))
    source = split_cities(source, base)
    links = reconcile(source, base)
    return {r.powiat: source[source.county == r.county] for r in links.itertuples()
            if r.status == 'paired' and not r.residual}


def abridged_urban(rows, total, groups):
    """Use only fully printed categories that balance against the district."""
    town = rows.stratum.ne('R')
    population = rows.loc[town, 'pop'].sum()
    urban = np.zeros_like(total, dtype=float)
    remaining = np.ones(len(total), dtype=bool)
    for field, indices in groups.items():
        values = rows[field]
        size = total[indices].sum()
        if values.isna().any() or size == 0 or abs(values.sum()-size) > .0001:
            continue
        if not remaining[indices].all():
            raise ValueError('Overlapping short results groups')
        remaining[indices] = False
        urban[indices] = total[indices] * (values[town].sum() / size)
    rest = population - urban.sum()
    available = total[remaining].sum()
    if rest < -.0001 or rest > available + .0001:
        raise ValueError('Impossible residual in short results')
    if available:
        urban[remaining] = total[remaining] * np.clip(rest/available, 0, 1)
    return urban


def national_areas(rows, rm, lm):
    rel = abridged_urban(rows, rm, {'rc':[0], 'gc':[1], 'or':[2], 'ev':[3],
                                     'jw':[4], 'xc':[5]})
    lang = abridged_urban(rows, lm, {'pl':[0], 'uk':[1], 'rue':[2], 'be':[3],
                                      'ru':[4], 'de':[5], 'yi':[6,7], 'pls':[8],
                                      'lt':[9], 'cs':[10]})
    return rel, lang


# Only the listed categories are used. Missing or contradictory fields
# stay in the residual, and the original district margins remain binding.
PARTIAL_FIELDS = {
    'KOPYCZYNIECKI': ('TAR.kopyczynce', ('gc','jw','pl','uk','rue','yi')),
    'KOWELSKI': ('WOL.kowel', ('jw','pl','uk','yi')),
    'NIESZAWSKI': ('WAR.nieszawa', ('rc','jw','de','yi')),
    'PUŁAWSKI': ('LUB.pulawy', ('pl','yi')),
    'SKIERNIEWICKI': ('WAR.skierniewice', ('pl',)),
}


@lru_cache(maxsize=1)
def partial_returns():
    source = pd.read_csv(os.path.join(ROOT,'research/short1931/strata.csv'))
    base = pd.read_csv(os.path.join(ROOT,'data/processed/powiat_base_1931.csv')).set_index('powiat')
    out = {}
    for district, (county, fields) in PARTIAL_FIELDS.items():
        rows = source[source.county == county]
        if (rows['pop'].sum() != base.at[district,'pop31'] or
                rows.stratum.eq('R').sum() != 1 or len(rows) < 2):
            raise ValueError(f'Check partial short returns for {district}')
        out[district] = rows[['stratum','pop','page',*fields]].copy()
    return out


def partial_fit(rows, rm, lm, common, town, country):
    rel = {'gc':[1], 'jw':[4], 'rc':[0]}
    lang = {'pl':[0], 'uk':[1], 'rue':[2], 'yi':[6,7], 'de':[5]}
    def checked(total, groups):
        used = {k:v for k,v in groups.items() if k in rows}
        for field, ix in used.items():
            if rows[field].isna().any() or abs(rows[field].sum()-total[ix].sum()) > .0001:
                raise ValueError(f'Unbalanced short results field {field}')
        return abridged_urban(rows, total, used) if used else None
    ru, lu = checked(rm, rel), checked(lm, lang)
    if lu is None:
        raise ValueError('Missing language evidence')
    if ru is None:
        return language_fit(lu, lm-lu, rm, common, town, country)
    return checked_fit(town, ru, lu), checked_fit(country, rm-ru, lm-lu)


# These cases lack an exact pair. Keep their source discrepancies visible.
PROVISIONAL = {
    'BIALSKI (BIAŁA PODLASKA)': 'LUB.bialapodlaska',
    'RADZYŃSKI': 'LUB.radzynpodlaski',
    'JĘDRZEJOWSKI': 'KIE.jedrzejow',
    'MIECHOWSKI': 'KIE.miechow',
    'NOWOTARSKI': 'KRA.nowytarg',
    'BÓBRECKI': 'LWO.bobrka',
    'PŁOCKI': 'WAR.plock',
}


def provisional_areas(district, rm, lm):
    """Estimate broad area groups, preserving all harmonised district margins."""
    source = pd.read_csv(os.path.join(ROOT,'research/short1931/strata.csv'))
    rows = source[source.county.eq(PROVISIONAL[district])].set_index('stratum')
    if sorted(rows.index) != ['R','T']:
        raise ValueError(f'Check source strata for {district}')
    rows = rows.loc[['T','R']]
    population = rows['pop'].to_numpy(float)
    if district == 'PŁOCKI':
        # The city page is missing. Infer all towns together from the rural row.
        target = rm.sum() - population[1]
    else:
        target = population[0] * rm.sum() / population.sum()

    def grouped(total, first, second, ix):
        broad = np.array([total[0], total[ix].sum(), total.sum()-total[0]-total[ix].sum()])
        printed = rows[[first,second]].to_numpy(float)
        printed = np.column_stack([printed, population-printed.sum(axis=1)])
        if not np.isfinite(printed).all() or (printed < 0).any() or (broad <= 0).any():
            raise ValueError(f'Invalid abridged groups for {district}')
        if district == 'PŁOCKI':
            urban = broad - printed[1]
            if (urban < printed[0] - .001).any():
                raise ValueError('Missing city would require negative counts')
        else:
            urban = checked_fit(printed, np.array([target, total.sum()-target]), broad)[0]
        shares = urban / broad
        split = np.full_like(total, shares[2])
        split[0], split[ix] = shares[0], shares[1]
        return total * split

    return grouped(rm,'rc','jw',[4]), grouped(lm,'pl','yi',[6,7])


def fit_cells(row, cfg, seeds, seeds_u, seeds_r, ptab, town_shares=None):
    """A powiat's religion x language table (7 x 12), and its towns and
    countryside parts where area religion counts and seeds exist (else
    None, None)."""
    sd = seeds.get(row['voiv'])
    rm, lm = margins(row, cfg, sd[2] if sd else None, short_results=town_shares is not None)
    pt = ptab.get(row['powiat'])
    if pt is not None:
        # Tabl. 12 gives the 'other' languages (tutejszy, Lithuanian, Czech) per
        # powiat: re-split the dataset's 'other' with the powiat's own shares
        lt = pt['total'][1]
        o_idx = [LANG.index(k) for k in ('tut', 'lit', 'cz', 'other')]
        if lt[o_idx].sum() > 0:
            lm[o_idx] = lm[o_idx].sum() * lt[o_idx] / lt[o_idx].sum()
        if not {'urban', 'rural'} <= pt.keys():
            if (lt.sum() != row.pop31 or lt[8:].sum() != row.lang31_oth or
                    any(lt[i] != row['lang31_' + lang] for i, lang in enumerate(LANG[:8]))):
                raise ValueError(f'Unmatched Table 12 totals for {row.powiat}')
            pt = None
    if pt is not None and row['voiv'] in seeds_u and row['voiv'] in seeds_r:
        # towns and countryside fitted separately: each category's town share
        # from Tabl. 11/12, applied to the (1934-harmonised) dataset margins
        (ru_, lu_), (rt_, lt_) = pt['urban'], pt['total']
        if any(pt[a][0] is None for a in ('total', 'urban', 'rural')):
            if not np.array_equal(lu_ + pt['rural'][1], lt_) or (lu_ < 0).any() or (lu_ > lt_).any():
                raise ValueError(f'Inconsistent language margins for {row.powiat}')
            shares = np.divide(lu_, lt_, out=np.full_like(lu_, lu_.sum() / lt_.sum()),
                               where=lt_ > 0)
            urban = lm * shares
            mu, mr = language_fit(urban, lm - urban, rm, sd[0] if sd else SEED,
                                  seeds_u[row.voiv][0], seeds_r[row.voiv][0])
            return mu + mr, mu, mr
        fr = np.divide(ru_, rt_, out=np.zeros_like(ru_), where=rt_ > 0)
        fl = np.divide(lu_, lt_, out=np.zeros_like(lu_), where=lt_ > 0)
        rmu = rm * fr
        lmu, lmr = area_languages(lm, fl, rmu.sum())
        mu = checked_fit(seeds_u[row['voiv']][0], rmu, lmu)
        mr = checked_fit(seeds_r[row['voiv']][0], rm - rmu, lmr)
        return mu + mr, mu, mr
    if (pt is None and town_shares is not None and row['powiat'] in town_shares
            and row['voiv'] in seeds_u and row['voiv'] in seeds_r):
        urban = rm * town_shares[row['powiat']]
        if row.powiat in SHORT_AREAS:
            counts = short_counts(row.powiat)
            # Scale the short result to the harmonised district population.
            lit = counts[:,3].sum() * lm.sum() / counts.sum()
            if lit > lm[8:].sum():
                raise ValueError('Lithuanian exceeds residual language total')
            remaining = lm[8:].sum() - lit
            rest = [LANG.index(k) for k in ('tut','cz','other')]
            lm[rest] = remaining * lm[rest] / lm[rest].sum()
            lm[LANG.index('lit')] = lit
            mu, mr = short_fit(urban, rm - urban, lm, seeds_u[row.voiv][0],
                               seeds_r[row.voiv][0], counts)
            return mu + mr, mu, mr
        mu, mr = joint_fit(urban, rm - urban, lm, seeds_u[row['voiv']][0],
                           seeds_r[row['voiv']][0])
        return mu + mr, mu, mr
    if town_shares is not None and row.powiat in national_returns():
        raw = national_returns()[row.powiat]
        ru, lu = national_areas(raw, rm, lm)
        mu = checked_fit(seeds_u.get(row.voiv, (SEED,))[0], ru, lu)
        mr = checked_fit(seeds_r.get(row.voiv, (SEED,))[0], rm-ru, lm-lu)
        return mu + mr, mu, mr
    if town_shares is not None and row.powiat in PARTIAL_FIELDS:
        mu, mr = partial_fit(partial_returns()[row.powiat], rm, lm, sd[0] if sd else SEED,
                             seeds_u.get(row.voiv,(SEED,))[0], seeds_r.get(row.voiv,(SEED,))[0])
        return mu + mr, mu, mr
    if town_shares is not None and row.powiat in PROVISIONAL:
        ru, lu = provisional_areas(row.powiat, rm, lm)
        mu = checked_fit(seeds_u.get(row.voiv, (SEED,))[0], ru, lu)
        mr = checked_fit(seeds_r.get(row.voiv, (SEED,))[0], rm-ru, lm-lu)
        return mu + mr, mu, mr
    return checked_fit(sd[0] if sd else SEED, rm, lm), None, None


def main():
    import sys
    v2 = '--v2' in sys.argv
    use_t10 = '--tabl10' in sys.argv or v2
    tag = 'v2' if v2 else ('v1' if use_t10 else 'v0')
    seeds = load_tabl10_seeds() if use_t10 else {}
    seeds_u = load_tabl10_seeds('urban') if v2 else {}
    seeds_r = load_tabl10_seeds('rural') if v2 else {}
    ptab = load_powiat_tables(include_language_only=True, include_totals=True) if v2 else {}
    town_shares = town_shares_t11() if v2 else {}
    n_split = 0
    for v, (_, used, split) in seeds.items():
        print(f'Tabl. 10 seed for {v}: rows {used}; other-language split {split}')
    cfg = yaml.safe_load(open(os.path.join(ROOT, 'config', 'scenarios.yaml')))
    split = load_split()
    base = pd.read_csv(os.path.join(ROOT, 'data', 'processed', 'powiat_base_1931.csv'))
    # Three Warsaw subdivisions have zero population and no margins.
    base = base[base.pop31 > 0]
    cells_out, ident_out, diagnostics, area_rows, area_groups = [], [], [], [], []
    drivers = []
    for _, row in base.iterrows():
        m, mu, mr = fit_cells(row, cfg, seeds, seeds_u, seeds_r, ptab, town_shares)
        n_split += mu is not None
        if v2:
            sd = seeds.get(row.voiv)
            rm, lm = margins(row, cfg, sd[2] if sd else None, short_results=True)
            # The district source reports the final four languages together.
            delta = m.sum(axis=0) - lm
            diagnostics.append(dict(powiat=row.powiat, voiv=row.voiv, separate=mu is not None,
                                    table12_total=row.powiat in ptab,
                                    area_method=('pooled' if mu is None else
                                                 'provisional' if row.powiat in PROVISIONAL else
                                                 'partial' if row.powiat in PARTIAL_FIELDS else
                                                 'short' if row.powiat in SHORT_AREAS else
                                                 'abridged' if row.powiat in national_returns() and
                                                 not (row.voiv in seeds_u and row.voiv in seeds_r and
                                                      (row.powiat in town_shares or
                                                       {'urban','rural'} <= ptab.get(row.powiat, {}).keys())) else
                                                 'joint' if not {'urban', 'rural'} <= ptab.get(row.powiat, {}).keys() else
                                                 'language' if any(ptab[row.powiat][a][0] is None
                                                                   for a in ('total', 'urban', 'rural'))
                                                 else 'observed'),
                                    religion_error=np.abs(m.sum(axis=1) - rm).max(),
                                    language_error=max(np.abs(delta[:8]).max(), abs(delta[8:].sum())),
                                    population_error=abs(m.sum() - row.pop31)))
            if mu is not None:
                for area, cells in [('urban',mu),('rural',mr)]:
                    item = dict(powiat=row.powiat,voiv=row.voiv,area=area,
                                area_method=diagnostics[-1]['area_method'],population=cells.sum())
                    item.update(zip(['rel_'+k for k in REL],cells.sum(axis=1)))
                    item.update(zip(['lang_'+k for k in LANG],cells.sum(axis=0)))
                    area_rows.append(item)
        ctx = context(row, cfg, split)
        for i, r in enumerate(REL):
            for j, l in enumerate(LANG):
                if m[i, j] >= 0.5:
                    cells_out.append({'powiat': row['powiat'], 'voiv': row['voiv'], 'rel': r, 'lang': l,
                                      'est': round(m[i, j], 1)})
        # the scenarios, plus 'best' with the low / high Ukrainian-Belarusian
        # split (two censuses' classifications of the same dialects)
        runs = [(sc, sc, ctx) for sc in cfg['scenarios']] + \
               [(f'best_split_{w}', 'best', context(row, cfg, split, w)) for w in ('low', 'high')]
        weights = {}
        for sc, psc, ctx in runs:
            p = {k: v[psc] for k, v in cfg['params'].items()}
            g = dict.fromkeys(GROUPS, 0.0)
            separate = v2 and mu is not None
            if separate:
                town = dict.fromkeys(GROUPS, 0.0)
                rural = dict.fromkeys(GROUPS, 0.0)
            for i, r in enumerate(REL):
                for j, l in enumerate(LANG):
                    if m[i, j] <= 0:
                        continue
                    for k, s in assign(r, l, p, ctx).items():
                        if v2:
                            weights.setdefault((i,j,k), {})[sc] = s
                        g[k] += m[i, j] * s
                        if separate:
                            town[k] += mu[i,j] * s
                            rural[k] += mr[i,j] * s
            if separate:
                if any(abs(town[k]+rural[k]-g[k]) > .001 for k in GROUPS):
                    raise ArithmeticError(f'Area group mismatch in {row.powiat} {sc}')
                for area, values in [('urban',town),('rural',rural)]:
                    area_groups.append(dict(powiat=row.powiat, voiv=row.voiv, area=area,
                                            area_method=diagnostics[-1]['area_method'],
                                            scenario=sc, **values))
            for k in GROUPS:
                ident_out.append({'powiat': row['powiat'], 'voiv': row['voiv'], 'scenario': sc,
                                  'group': k, 'n': g[k]})
        if v2:
            for (i,j,k), assigned in weights.items():
                shares = {sc: assigned.get(sc, 0.) for sc, _, _ in runs}
                if max(shares.values()) == min(shares.values()):
                    continue
                drivers.append(dict(powiat=row.powiat, rel=REL[i], lang=LANG[j], group=k,
                                    total=m[i,j], urban=mu[i,j] if mu is not None else None,
                                    rural=mr[i,j] if mr is not None else None, **shares))
    if v2:
        report = pd.DataFrame(diagnostics)
        if report.filter(like='_error').max().max() > .001:
            raise ArithmeticError('District census margins changed during reconstruction')
        # A single-area district contributes its full unrounded fit exactly once.
        from short_national import OUT, reconcile, audit_pooled
        links = reconcile(pd.read_csv(OUT/'strata.csv'), base)
        scope = audit_pooled(report, links, base).set_index('powiat').scope
        single = report[report.area_method.eq('pooled')].set_index('powiat')
        scope = scope.loc[single.index].map({'city':'urban','rural':'rural'})
        if scope.isna().any():
            raise ValueError('Unclassified single-area district')
        full = pd.DataFrame(ident_out)
        full = full[full.powiat.isin(scope.index)].pivot(
            index=['powiat','voiv','scenario'],columns='group',values='n').reset_index()
        full['area'] = full.powiat.map(scope)
        full['area_method'] = 'pooled'
        area_groups.extend(full.to_dict('records'))
        validation = os.path.join(ROOT, 'outputs', 'validation')
        os.makedirs(validation, exist_ok=True)
        area_identity = pd.DataFrame(area_groups).round(6)
        area_identity.to_csv(os.path.join(validation,'area_identity.csv'),index=False)
        changes = pd.DataFrame(drivers)
        pooled = changes.powiat.map(scope)
        for area in ('urban','rural'):
            changes[area] = changes[area].fillna(changes.total.where(pooled.eq(area), 0.))
        changes.round(10).to_csv(os.path.join(validation,'scenario_drivers.csv'),index=False)
        national = area_identity.groupby(['scenario','area'])[GROUPS].sum()
        national['population'] = national.sum(axis=1)
        if not np.allclose(national.groupby(level='scenario').population.sum(),base.pop31.sum(),
                           atol=.01,rtol=0):
            raise ArithmeticError('Incomplete national area estimates')
        national.round(4).to_csv(os.path.join(validation,'area_national.csv'))
        pd.DataFrame(area_rows).round(6).to_csv(os.path.join(validation,'area_estimates.csv'),index=False)
        report.to_csv(os.path.join(validation, 'district_margins.csv'), index=False)
    cells = pd.DataFrame(cells_out)
    ident = pd.DataFrame(ident_out)
    wide = ident.pivot_table(index=['powiat', 'voiv', 'group'], columns='scenario', values='n').reset_index()
    from scenario_ranges import ESTIMATES, national_totals
    rng = wide[ESTIMATES]
    wide['low'] = rng.min(axis=1)
    wide['high'] = rng.max(axis=1)
    out = os.path.join(ROOT, 'data', 'processed')
    cells.to_csv(os.path.join(out, f'model_{tag}_cells.csv'), index=False)
    wide.round(0).to_csv(os.path.join(out, f'model_{tag}_identity.csv'), index=False)
    tot = national_totals(wide.round(0))
    tot.to_csv(os.path.join(out, f'model_{tag}_national.csv'))
    tot = tot[['literal', 'polish_max', 'best', 'minority_max', 'low', 'high']]
    tot = tot.loc[GROUPS]
    tot.index = [GROUP_NAMES[g] for g in tot.index]
    print((tot / 1000).round(0).astype(int).to_string())
    print('total', round(wide.groupby('group')['best'].sum().sum()))
    if v2:
        print(f'powiats fitted separately for towns and countryside: {n_split}')

if __name__ == '__main__':
    main()
