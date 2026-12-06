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
        if d.empty:              # this section's pages not read yet (e.g. Kielce: rural only)
            continue
        ok = d.status.astype(str).apply(lambda st: (st.split('|')[0] in ('ocr', 'anchor_ok', 'replaced_by_sum', 'manual')
                                                    or st.startswith('derived') or 'soft_ok' in st)
                                        and 'conflict' not in st and 'vs_anchor' not in st
                                        and 'exceeds_parent' not in st and 'anchor_mismatch' not in st)
        d = d[ok]
        seed = SEED.copy()
        used = []
        for i, r in enumerate(REL):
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
        out[voiv] = (seed, used, split)
    return out

T11_REL = {'rc': ['rc'], 'gc': ['gc'], 'orth': ['orth'], 'ev': ['ev_aug', 'ev_ref', 'ev_uni', 'ev_unsp'],
           'jew': ['jew'], 'ochr': ['ochr'], 'oth': ['onchr', 'undet', 'notgiven']}

def load_powiat_tables():
    """{powiat: {area: (religion vector, language vector)}} from the OCR'd
    Tabl. 11/12 (data/processed/tabl11|tabl12/*.csv), for powiats whose
    all-areas, towns and countryside rows are all verified or derived."""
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
    for (pw, area) in t11:
        if (pw, area) in t12:
            out.setdefault(pw, {})[area] = (t11[(pw, area)], t12[(pw, area)])
    return {pw: a for pw, a in out.items() if {'total', 'urban', 'rural'} <= set(a)}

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

def margins(row, cfg, split_override=None):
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

def fit_cells(row, cfg, seeds, seeds_u, seeds_r, ptab):
    """A powiat's religion x language table (7 x 12), and its towns and
    countryside parts where Tabl. 11/12 allow fitting them apart (else
    None, None)."""
    sd = seeds.get(row['voiv'])
    rm, lm = margins(row, cfg, sd[2] if sd else None)
    pt = ptab.get(row['powiat'])
    if pt is not None:
        # Tabl. 12 gives the 'other' languages (tutejszy, Lithuanian, Czech) per
        # powiat: re-split the dataset's 'other' with the powiat's own shares
        lt = pt['total'][1]
        o_idx = [LANG.index(k) for k in ('tut', 'lit', 'cz', 'other')]
        if lt[o_idx].sum() > 0:
            lm[o_idx] = lm[o_idx].sum() * lt[o_idx] / lt[o_idx].sum()
    if pt is not None and row['voiv'] in seeds_u and row['voiv'] in seeds_r:
        # towns and countryside fitted separately: each category's town share
        # from Tabl. 11/12, applied to the (1934-harmonised) dataset margins
        (ru_, lu_), (rt_, lt_) = pt['urban'], pt['total']
        fr = np.divide(ru_, rt_, out=np.zeros_like(ru_), where=rt_ > 0)
        fl = np.divide(lu_, lt_, out=np.zeros_like(lu_), where=lt_ > 0)
        rmu, lmu = rm * fr, lm * fl
        lmu *= rmu.sum() / max(lmu.sum(), 1e-9)
        rmr, lmr = rm - rmu, lm - lm * fl
        lmr *= rmr.sum() / max(lmr.sum(), 1e-9)
        mu = ipf(seeds_u[row['voiv']][0].copy(), rmu, lmu)
        mr = ipf(seeds_r[row['voiv']][0].copy(), rmr, lmr)
        return mu + mr, mu, mr
    return ipf((sd[0] if sd else SEED).copy(), rm, lm), None, None


def main():
    import sys
    v2 = '--v2' in sys.argv
    use_t10 = '--tabl10' in sys.argv or v2
    tag = 'v2' if v2 else ('v1' if use_t10 else 'v0')
    seeds = load_tabl10_seeds() if use_t10 else {}
    seeds_u = load_tabl10_seeds('urban') if v2 else {}
    seeds_r = load_tabl10_seeds('rural') if v2 else {}
    ptab = load_powiat_tables() if v2 else {}
    n_split = 0
    for v, (_, used, split) in seeds.items():
        print(f'Tabl. 10 seed for {v}: rows {used}; other-language split {split}')
    cfg = yaml.safe_load(open(os.path.join(ROOT, 'config', 'scenarios.yaml')))
    split = load_split()
    base = pd.read_csv(os.path.join(ROOT, 'data', 'processed', 'powiat_base_1931.csv'))
    base = base[base.pop31.notna()]
    cells_out, ident_out = [], []
    for _, row in base.iterrows():
        m, mu, _ = fit_cells(row, cfg, seeds, seeds_u, seeds_r, ptab)
        n_split += mu is not None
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
        for sc, psc, ctx in runs:
            p = {k: v[psc] for k, v in cfg['params'].items()}
            g = dict.fromkeys(GROUPS, 0.0)
            for i, r in enumerate(REL):
                for j, l in enumerate(LANG):
                    if m[i, j] <= 0:
                        continue
                    for k, s in assign(r, l, p, ctx).items():
                        g[k] += m[i, j] * s
            for k in GROUPS:
                ident_out.append({'powiat': row['powiat'], 'voiv': row['voiv'], 'scenario': sc,
                                  'group': k, 'n': g[k]})
    cells = pd.DataFrame(cells_out)
    ident = pd.DataFrame(ident_out)
    wide = ident.pivot_table(index=['powiat', 'voiv', 'group'], columns='scenario', values='n').reset_index()
    rng = wide[['polish_max', 'best', 'minority_max', 'best_split_low', 'best_split_high']]
    wide['low'] = rng.min(axis=1)
    wide['high'] = rng.max(axis=1)
    out = os.path.join(ROOT, 'data', 'processed')
    cells.to_csv(os.path.join(out, f'model_{tag}_cells.csv'), index=False)
    wide.round(0).to_csv(os.path.join(out, f'model_{tag}_identity.csv'), index=False)
    tot = wide.groupby('group')[['literal', 'polish_max', 'best', 'minority_max', 'low', 'high']].sum()
    tot = tot.loc[GROUPS]
    tot.index = [GROUP_NAMES[g] for g in tot.index]
    print((tot / 1000).round(0).astype(int).to_string())
    print('total', round(wide.groupby('group')['best'].sum().sum()))
    if v2:
        print(f'powiats fitted separately for towns and countryside: {n_split}')

if __name__ == '__main__':
    main()
