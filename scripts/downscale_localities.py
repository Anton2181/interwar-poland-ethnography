"""Locality-level identity estimates for 1931: the powiat model (model_v0.py
--v2) downscaled to the 1921 gazetteer's localities.

For each locality passing the population and margin checks in
gazetteer_checks.py with an accepted geocoded point:

1. Its religion x language table is fitted by IPF to its two 1921 margins
   (religion; nationality, mapped onto the model's 1931 language categories),
   starting from its 1934 powiat's 1931 religion x language cells
   (model_v2_cells.csv).  A volume's nationality columns partition the
   language categories (Kielce prints Polish, German, Jewish and "other";
   Polesie also Ruthenian, Belarusian and "tutejszy"); "not stated" is spread
   like the stated ones.
2. Each cell is mapped to identity groups with the model's own rules
   (model_v0.assign) for every scenario.
3. Per 1934 powiat and scenario, the localities x groups table is fitted
   (IPF, `rake`) to the model's 1931 group totals times the share of the
   powiat's 1921 people the located localities hold (coverage), with each
   locality's 1931 total grown by its groups' factors (clipped to 0.5-3),
   or, where its 1932 gmina is found in the 1931 gmina index
   (gmina_growth.py), as that gmina grew from 1921 to 1931 relative to the
   powiat's other matched gminas (clipped to 0.4-2.5): a town that grew
   less than its powiat (Brześć) no longer grows at the powiat's pace.
   The model's corrections and group-specific growth thus reach every
   locality, while the pattern within the powiat is that of the 1921
   villages: religion first, then the 1921 nationality within a religion.
   Where coverage is 5-50 %, the voivodeship's factors are applied instead;
   under 5 %, the located points are taken for geocoding spill and left out.
   A powiat without a 1921 figure in the base table (Silesia; the Wilno land
   outside the 1921 census) gets one from 1931 at the national growth rate.
4. The Wilno land (Wilno-Troki, Oszmiana, Święciany) and Upper Silesia have
   no 1921 localities: their 1931 gminas stand in for them (gmina_points).
   In Upper Silesia the Polish and German people of each powiat are spread
   over its gminas by the 1910 census, the 1921 plebiscite and the 1930
   Silesian Sejm election (plebiscite_index, tilt).

Assumes the unlocated or unverified localities of a powiat have the same
composition as the located ones.

Usage: python downscale_localities.py
Output: data/processed/localities_1931_downscaled.csv (one row per locality,
        columns <scenario>_<group>), localities_1931_powiats.csv (coverage,
        scaling factors).
"""
import glob, os, sys
import numpy as np, pandas as pd, geopandas as gpd, shapely, yaml

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import model_v0 as M
import gmina_growth as GG
import gazetteer_checks as checks
import wikidata_places

REL1921 = {'rel_rc': 'rc', 'rel_gc': 'gc', 'rel_orth': 'orth', 'rel_ev': 'ev', 'rel_jew': 'jew',
           'rel_ochr': 'ochr', 'rel_onchr': 'oth', 'rel_unk': 'oth'}
NAT1921 = {'nat_pl': ['pl'], 'nat_rus': ['ukr', 'rus'], 'nat_bel': ['bel'], 'nat_tut': ['tut'],
           'nat_de': ['de'], 'nat_jew': ['yi', 'he'], 'nat_lit': ['lit'], 'nat_cz': ['cz'], 'nat_ru': ['ru']}
GOODQ = ('ordered village', 'shared relocation', 'PRNG OCR', 'OCR village', 'exact', 'good', 'fuzzy', 'core_name', 'reviewed', 'shifted label', 'index sequence', 'Wikidata village', 'reviewed gazetteer', 'shared place proxy', 'PRNG index', 'PRNG estate proxy', 'PRNG relocation', 'PRNG match', 'PRNG reviewed', 'neighbour match', 'building match', 'estate proxy', 'merged village proxy')
TOL = 0.01           # a margin this close to the population is used, scaled to it
MIN_COVER = 0.5      # below: the voivodeship's factors
DROP_COVER = 0.05    # below: located points taken for geocoding spill
CLIP = (0.5, 3.0)    # bounds of a group's growth factor in a locality's 1931 total
GCLIP = (0.4, 2.5)   # bounds of a gmina's growth over that of the powiat's matched gminas
ESLAV = [M.GROUPS.index(g) for g in ('ukr', 'bel', 'polesian', 'ru')]


def rake(G, tgt, gg=None, iters=300):
    """Localities x groups (1921 fit) -> fitted to the powiat's 1931 group
    totals tgt.  Row totals: each group grown by its powiat factor (clipped
    to CLIP), rescaled to the target total.  Where a locality's 1932 gmina is
    known (gg: the gmina's 1931 / 1921 people in the gmina index, NaN where
    not), its total grows as its gmina did instead, relative to the other
    matched gminas of the powiat (clipped to GCLIP): the matched localities
    keep their joint share, and the gminas' own growth sets how it is spread.  Seed: the 1921 fit, plus the
    powiat's East Slav split over each locality's East Slavs (the labels
    Ukrainian / Belarusian / Polesian / Russian moved between 1921 and 1931:
    Polesie's 1931 "tutejszy" had few 1921 declarants), plus 1 % of every
    group (so that a group can grow where 1921 had none of it)."""
    have = G.sum(0)
    if tgt.sum() <= 0 or G.sum() <= 0:
        return G
    f = np.divide(tgt, have, out=np.ones_like(tgt), where=have > 0)
    rows = (G * np.clip(f, *CLIP)).sum(1)
    if gg is not None:
        m = np.isfinite(gg) & (G.sum(1) > 0)
        if m.any():
            n = G.sum(1)[m]
            rel = np.clip(gg[m] / (n * gg[m]).sum() * n.sum(), *GCLIP)
            new = n * rel
            rows[m] = new * rows[m].sum() / new.sum()
    rows *= tgt.sum() / rows.sum()
    seed = G.copy()
    E, tE = G[:, ESLAV].sum(1), tgt[ESLAV]
    if tE.sum() > 0:
        seed[:, ESLAV] += 0.5 * E[:, None] * tE / tE.sum()
    seed += 0.01 * G.sum(1)[:, None] * tgt / tgt.sum()
    return M.ipf(seed, rows, tgt, iters)


def apply_coordinates(d, fixes):
    """Apply reviewed places only to their original gazetteer records."""
    for f in fixes.itertuples():
        match = ((d.page == f.page) & (d.row == f.row) &
                 (d.powiat == f.powiat) & (d['pop'] == f.pop))
        if hasattr(f, 'source_name'):
            match &= (d.name == f.source_name) & (d.gmina == f.gmina)
            if match.sum() == 1 and d.loc[match, 'geonameid'].iloc[0] == f.geonameid:
                continue
            match &= d.geonameid.isna() if pd.isna(f.old_id) else (d.geonameid == f.old_id)
        elif d.loc[match, 'quality'].isin(GOODQ).any():
            raise ValueError(f'Coordinate already assigned for {f.vol} {f.page} row {f.row}')
        if match.sum() != 1:
            raise ValueError(f'Check settlement correction {f.vol} {f.page} row {f.row}')
        for field in ('name', 'geonameid', 'gn_name', 'x', 'y'):
            d.loc[match, field] = getattr(f, field)
        d.loc[match, 'quality'] = 'reviewed'


def load_localities(audit=None, *, neighbours=True, building_matches=True, prng=True, ocr_villages=True, register_ocr=True):
    """Rows with population supported by sex counts or the municipal index and at least
    one of the two margins adding up to it within TOL (verified rows have
    both exactly; Łuck's religions are 108 over its 21 157 people, Bielsko's
    as printed 36 short of 19 785; Łuck's "other nationality" 16 224 for
    1 022 leaves religion only).  A margin within TOL is scaled to the
    population in the fit.  Returns the rows per volume and the consistent
    population per (volume, 1921 powiat)."""
    out, tot = [], {}
    evidence = checks.index_evidence()
    wiki = pd.read_csv(os.path.join(ROOT, 'config', 'wikidata_coordinates.csv'))
    wiki = pd.concat([wiki, pd.read_csv(os.path.join(ROOT,'config','sequence_coordinates.csv'))],ignore_index=True)
    if building_matches:
        wiki = pd.concat([wiki, pd.read_csv(os.path.join(ROOT, "config", "building_coordinates.csv"))], ignore_index=True)
    if neighbours:
        wiki = pd.concat([wiki, pd.read_csv(os.path.join(ROOT, "config", "neighbour_coordinates.csv"))], ignore_index=True)
    if prng and neighbours and building_matches:
        extra = pd.read_csv(os.path.join(ROOT, 'config', 'prng_coordinates.csv'))
        moves = pd.read_csv(os.path.join(ROOT, 'config', 'prng_relocations.csv'))
        reviewed = pd.read_csv(os.path.join(ROOT, 'config', 'reviewed_gazetteer.csv'))
        shared = pd.read_csv(os.path.join(ROOT, 'config', 'shared_relocations.csv'))
        wiki = pd.concat([wiki, shared, reviewed, extra.assign(qid=''), moves[moves.accepted].assign(qid='')], ignore_index=True)
        if ocr_villages:
            matches = pd.read_csv(os.path.join(ROOT, 'config', 'ocr_villages.csv'))
            ordered = pd.read_csv(os.path.join(ROOT,'config','ordered_villages.csv'))
            wiki = pd.concat([wiki,matches,ordered],ignore_index=True)
            if register_ocr:
                register = pd.read_csv(os.path.join(ROOT, 'config', 'register_ocr.csv'))
                wiki = pd.concat([wiki,register.assign(qid='')],ignore_index=True)
    coords = gpd.GeoSeries(gpd.points_from_xy(wiki.lon, wiki.lat), crs=4326).to_crs(3035)
    wiki['x'], wiki['y'] = coords.x, coords.y
    fixes = pd.read_csv(os.path.join(ROOT, 'config', 'settlement_coordinates.csv'))
    points = gpd.GeoSeries(gpd.points_from_xy(fixes.lon, fixes.lat), crs=4326).to_crs(3035)
    fixes['x'], fixes['y'] = points.x, points.y
    corrections = pd.read_csv(os.path.join(ROOT, 'config', 'district_coordinates.csv'))
    corrections['name'] = corrections.gn_name
    points = gpd.GeoSeries(gpd.points_from_xy(corrections.lon, corrections.lat), crs=4326).to_crs(3035)
    corrections['x'], corrections['y'] = points.x, points.y
    for f in sorted(glob.glob(os.path.join(ROOT, 'data', 'processed', 'skorowidz1921', '*_geocoded.csv'))):
        vol = os.path.basename(f)[:-len('_geocoded.csv')]
        d = pd.read_csv(f, low_memory=False)
        d['vol'] = vol
        checks.reviewed_components(d, vol)
        checks.municipal_components(d, vol, evidence[0])
        checks.classify(d, REL1921, TOL)
        checks.repeated_rows(d, vol)
        if vol in ('pomorskie', 'poznanskie'):
            checks.restore_numbered(d, vol, evidence[0])
        if vol == "lubelskie":
            checks.exclude_piotrowice_total(d, evidence[0])
            checks.align_janow_towns(d, evidence[0])
        residual = checks.reviewed_subtotals(d, vol, evidence[0])
        checks.corroborate(d, *evidence)
        if audit is not None:
            audit.append(d[['vol', 'powiat', 'gmina', 'name', 'page', 'row', 'pop', 'm', 'k',
                            'religion_sum', 'nationality_sum', 'quality', 'check', 'method', 'bld']].copy())
        d = d[d.check.isin(['standard', 'no_margin', 'index_supported'])].copy()
        apply_coordinates(d, fixes[fixes.vol == vol])
        apply_coordinates(d, corrections[corrections.vol == vol])
        d['qid'] = ''
        wikidata_places.apply(d, wiki[wiki.vol == vol])
        # Empty names were fuzzy-matched as the string "nan" (e.g. Nanova).
        missing = d.name.fillna("").str.strip().eq("") & d.quality.eq("fuzzy")
        d.loc[missing, "quality"] = "missing name"
        d.loc[missing, ["x", "y"]] = np.nan
        for p, v in d.groupby('powiat')['pop'].sum().items():
            tot[(vol, p)] = v + residual.get(p, 0)
        out.append(d[d.ok_rel | d.ok_nat])
    return out, tot


def city_counties(d, pw, near=3000):
    """The 1934 city counties are coarse polygons: a town within `near` m of
    the city county of its own name (or GeoNames name) goes into it
    (Gniezno's point lies 235 m outside), and a town inside a city county of
    another voivodeship than most of its volume goes to the nearest powiat of
    that voivodeship (Biała, at the Bielsko-Biała point, inside Bielsko).
    City districts of other names (Kazimierz in Kraków) stay."""
    city = pw[pw.powiat34.str.endswith('(MIASTO)', na=False)].set_index('powiat34')
    ckey = {GG.key(p.replace('(MIASTO)', '')): p for p in city.index}
    sec, _ = GG.section_of(d)
    town = (sec == 'towns') & d.x.notna()
    home = d.voiv34.mode().iloc[0] if d.voiv34.notna().any() else None
    moved = []
    for i in d.index[town]:
        pt = shapely.Point(d.at[i, 'x'], d.at[i, 'y'])
        ks = {GG.key(d.at[i, 'name']), GG.key(d.at[i, 'gn_name']) if isinstance(d.at[i, 'gn_name'], str) else ''}
        own = [ckey[k] for k in ks if k in ckey]
        if own and d.at[i, 'powiat34'] != own[0] and city.geometry[own[0]].distance(pt) <= near:
            d.loc[i, ['powiat34', 'voiv34']] = [own[0], city.voiv34[own[0]]]
            moved.append(f"{d.at[i, 'name']} -> {own[0]}")
        elif not own and d.at[i, 'powiat34'] in city.index and d.at[i, 'voiv34'] != home and home:
            alt = pw[(pw.voiv34 == home) & ~pw.powiat34.isin(city.index)]
            dist = alt.distance(pt)
            if dist.min() <= 5000:
                p = alt.powiat34[dist.idxmin()]
                moved.append(f"{d.at[i, 'name']} {d.at[i, 'powiat34']} -> {p}")
                d.loc[i, ['powiat34', 'voiv34']] = [p, home]
    if moved:
        print(f"{d.vol.iloc[0]}: towns moved between city counties and powiats: {'; '.join(moved)}")
    return d


def partition(cols):
    """Nationality columns of a volume -> list of (column, language indices);
    'nat_oth' takes every language no other column covers."""
    groups, used = [], set()
    for c in cols:
        if c in ('nat_oth', 'nat_unk'):
            continue
        if c not in NAT1921:
            raise SystemExit(f'unknown nationality column {c}')
        idx = [M.LANG.index(l) for l in NAT1921[c]]
        groups.append((c, idx))
        used.update(idx)
    rest = [i for i in range(len(M.LANG)) if i not in used]
    groups.append(('nat_oth', rest))
    return groups


def fit(seed, pop, R, N, member, rel_ok, nat_ok, iters=80):
    """seed (n,7,12); pop (n,); R (n,7) religion; N (n,G) nationality;
    member (G,12) 0/1; a margin is fitted only where it adds up (rel_ok,
    nat_ok); where neither does the row is not used."""
    m = seed / seed.sum((1, 2), keepdims=True) * pop[:, None, None]
    for _ in range(iters):
        rs = m.sum(2)
        f = np.divide(R, rs, out=np.zeros_like(R), where=rs > 0)
        f[~rel_ok] = 1
        m *= f[:, :, None]
        cs = m.sum(1) @ member.T                                  # (n,G)
        f = np.divide(N, cs, out=np.zeros_like(N), where=cs > 0)
        f[~nat_ok] = 1
        m *= (f @ member)[:, None, :]
    return m


# powiats outside the 1921 census, drawn from their 1931 gminas instead:
# 1934 powiat -> (part of the gmina index, its 1932 unit, region of the seat table)
GMINA_LAND = {'WILEŃSKO-TROCKI': (1, 'wilenskotrocki', 'wilno'), 'OSZMIAŃSKI': (1, 'oszmianski', 'wilno'),
              'ŚWIĘCIAŃSKI': (1, 'swiecianski', 'wilno'),
              # Upper Silesia, German until 1922
              'KATOWICKI': (2, 'katowicki', 'silesia'), 'LUBLINIECKI': (2, 'lubliniecki', 'silesia'),
              'PSZCZYŃSKI': (2, 'pszczynski', 'silesia'), 'RYBNICKI': (2, 'rybnicki', 'silesia'),
              'ŚWIĘTOCHŁOWICKI': (2, 'swietochlowicki', 'silesia'), 'TARNOGÓRSKI': (2, 'tarnogorski', 'silesia')}
# gminas merged into a city county by 1934 (Chorzów, 1 April 1934): the city's
# own point carries them
MERGED_1934 = {('katowicki', 'Chorzów'), ('swietochlowicki', 'Hajduki Nowe')}


def plebiscite_index():
    """Upper Silesian gminas: (unit, section, name) -> how German the gmina
    was, as a log-odds: the mean of three log-odds, each with half a person
    added either way:
      - German in the 1910 census (mother tongue, of all people) and
      - the votes for Germany in the plebiscite of 1921, of the votes for
        either side (plebiscite_gminas.py);
      - the German lists in the Silesian Sejm election of 11 May 1930 (the
        Deutsche Wahlgemeinschaft and the German Social Democrats), of the
        valid votes (sejm_slaski1930_gminas.py).
    The census counts language and the votes allegiance: in 1921 swollen by
    out-voters, born there and living in Germany; in 1930 cast after the
    partition, after the emigration of 1922, by the people who stayed.  The
    mean keeps any one's peculiarities from deciding alone; a gmina takes
    the mean of those it has.  A source whose matched people are under a
    quarter of what the gmina's 1931 people would give (1910 people under a
    quarter of the 1931 people; valid votes of 1930 under a quarter of the
    median ratio of valid votes to people) is left out for that gmina
    (in 1910 Wełnowiec, and Świerklaniec, which has only the Neudeck manor;
    none in 1930): what was counted then is too small a part of what it is."""
    key = ['unit', 'section', 'name']
    p = pd.read_csv(os.path.join(ROOT, 'data', 'processed', 'plebiscite1921', 'gminas.csv'))
    base10 = np.maximum(p.tot10, p.pl10 + p.de10)
    thin = p.pop31 > 4 * base10
    p['s10'] = ((p.de10 + 0.5) / (base10 + 1)).where(~thin)
    p['s21'] = ((p.v_de + 0.5) / (p.v_pl + p.v_de + 1)).where(~thin)
    h = pd.read_csv(os.path.join(ROOT, 'data', 'processed', 'sejm_slaski1930', 'gminas_1931.csv'))
    thin = h.valid < 0.25 * (h.valid / h.pop31).median() * h.pop31
    h['s30'] = ((h.de + 0.5) / (h.valid + 1)).where(~thin)
    g = p[key + ['s10', 's21']].merge(h[key + ['s30']], on=key, how='outer', validate='1:1')
    lo = pd.concat([np.log(g[c] / (1 - g[c])) for c in ['s10', 's21', 's30']], axis=1).mean(axis=1, skipna=True)
    return {(u, s, n): v for u, s, n, v in zip(g.unit, g.section, g.name, lo) if pd.notna(v)}


def tilt(G, x, mask, w, i_pl=M.GROUPS.index('pl'), i_de=M.GROUPS.index('de')):
    """Shares the Polish and German people of a powiat's towns (or of its
    countryside) out among its gminas by their log-odds x (plebiscite_index):
    German = (Polish + German) * logistic(x + b), with one b for all, found so
    that the part's German total is kept.  A gmina's row total and the other
    groups stay as they were; a gmina without an index takes the part's mean
    (weighted by people)."""
    rows = np.flatnonzero(mask)
    T = G[rows, i_pl] + G[rows, i_de]
    D = G[rows, i_de].sum()
    if len(rows) < 2 or D <= 0 or D >= T.sum():
        return G
    xr = x[rows].copy()
    have = ~np.isnan(xr)
    if not have.any():
        return G
    xr[~have] = np.average(xr[have], weights=w[rows][have])
    lo, hi = -40.0, 40.0
    for _ in range(100):
        b = (lo + hi) / 2
        if (T / (1 + np.exp(-(xr + b)))).sum() > D:
            hi = b
        else:
            lo = b
    de = T / (1 + np.exp(-(xr + b)))
    G = G.copy()
    G[rows, i_de] = de
    G[rows, i_pl] = T - de
    return G


# Urban pages of the short results. Keep the original index section for
# joining municipal returns, elections and seat coordinates.
CITY_PAGES = {
    'KATOWICKI': {'Mysłowice':586, 'Siemianowice Śląskie':588},
    'RYBNICKI': {'Rybnik':596},
}


def seat_weights(district, gm):
    town = gm.section.eq('towns').to_numpy(copy=True)
    w = gm.pop31.to_numpy(float,copy=True)
    if district in CITY_PAGES:
        source = M.national_returns()[district]
        if set(source.loc[source.stratum.eq('C'),'page']) != set(CITY_PAGES[district].values()):
            raise ValueError(f'Check city pages for {district}')
        separate = np.zeros(len(gm),dtype=bool)
        for name, page in CITY_PAGES[district].items():
            idx, = np.flatnonzero(gm.name.eq(name))
            city, = source[(source.page == page) & source.stratum.eq('C')].itertuples()
            if abs(w[idx]-city.pop) > .02*city.pop:
                raise ValueError(f'Check city population for {name}')
            town[idx] = separate[idx] = True
            w[idx] = city.pop
        others = town & ~separate
        total = source.loc[source.stratum.eq('T'),'pop'].sum()
        if bool(total) != bool(others.any()):
            raise ValueError(f'Check smaller towns for {district}')
        if total:
            w[others] *= total/w[others].sum()
    return town, w


def gmina_points(loc, diag, base, cfg, tensor, scen, target, pw):
    """The localities of the powiats outside the 1921 census: the Wilno land
    (Wilno-Troki, Oszmiana, Święciany) and Upper Silesia.  Their 1931 gminas
    (skorowidz_gmin1931.py) each give one point at the seat
    (config/gmina_seats_<region>.csv, GeoNames), with the gmina's area for the
    map to spread its people over.  A gmina goes to the 1934 powiat of its
    1932 unit, not to the polygon its seat falls in: the 1934 boundaries are
    coarse at this scale (Dziećkowice falls just inside Chrzanów).  The powiat's
    1931 cells (model_v0.fit_cells) are split into towns and countryside:
    fitted apart where Tabl. 11 and 12 allow (Święciany); jointly with Table 11
    religion margins and separate area seeds where Table 12 is missing,
    or with Table 12 languages when Table 11 is missing. Otherwise use
    each religion’s town share when available.
    Within each part, people are shared out by the gminas' 1931 populations,
    so the composition is uniform across a powiat's rural gminas: the 1931
    census has no finer figures here.  In Upper Silesia, the part's Polish
    and German people are then shared out by how German each gmina was in
    the 1910 census, the 1921 plebiscite and the Silesian Sejm election of
    1930 (plebiscite_index, tilt): the powiat's totals are the model's, only
    their spread among the gminas comes from the earlier sources.  The few
    1921 localities of these powiats (parts counted in 1921, and geocoding
    spill) are replaced."""
    seeds, su, sr = M.load_tabl10_seeds(), M.load_tabl10_seeds('urban'), M.load_tabl10_seeds('rural')
    ptab, t11 = M.load_powiat_tables(include_language_only=True, include_totals=True), M.town_shares_t11()
    pleb = plebiscite_index()
    loc = loc[~loc.powiat34.isin(list(GMINA_LAND))].reset_index(drop=True)
    recs = []
    for P, (part, u, region) in GMINA_LAND.items():
        g = pd.read_csv(os.path.join(ROOT, 'data', 'processed', 'gmin1931', f'gminy_cz{part}.csv'))
        seats = pd.read_csv(os.path.join(ROOT, 'config', f'gmina_seats_{region}.csv'))
        g = g[(g.unit == u) & ~pd.Series(list(zip(g.unit, g.name)), index=g.index).isin(MERGED_1934)]
        row = base.loc[P].copy()
        row['powiat'] = P
        m, mu, mr = M.fit_cells(row, cfg, seeds, su, sr, ptab, t11)
        how = 'district proportions' if mu is None else 'towns and countryside fitted apart'
        if mu is None and P in t11:
            mu = m * t11[P][:, None]
            mr = m - mu
            how = "cells split by their religion's town share"
        gm = g.merge(seats, on=['unit', 'section', 'name'], how='left', validate='1:1')
        if gm.lat.isna().any():
            raise ValueError(f'gminas without a seat: {gm[gm.lat.isna()].name.tolist()}')
        xy = gpd.GeoSeries(gpd.points_from_xy(gm.lon, gm.lat), crs=4326).to_crs(3035)
        town, w = seat_weights(P, gm)
        if mu is not None and (not town.any() or town.all()):
            raise ValueError(f'Area split has no matching seats for {P}')
        voiv = pw.loc[pw.powiat34 == P, 'voiv34'].iloc[0]
        # Upper Silesia: how German each gmina was in 1910, 1921 and 1930
        x = np.array([pleb.get((u, r.section, r.name), np.nan) for r in gm.itertuples()]) \
            if region == 'silesia' else None
        pts = [{'vol': '(gmina 1931)', 'powiat': None, 'gmina': r.name, 'kind': 'miasto' if t else 'gmina',
                'name': r.name if t else f'gm. {r.name}', 'x': p.x, 'y': p.y, 'quality': 'gmina seat',
                'pop': np.nan, 'pop31_gmina': r.pop31, 'area_km2': r.area, 'powiat34': P, 'voiv34': voiv,
                'pleb_logodds_de': x[i] if x is not None else np.nan}
               for i, (r, p, t) in enumerate(zip(gm.itertuples(), xy, town))]
        for sc in scen:
            A = tensor(row, sc)
            if mu is None:
                G = np.outer(w / w.sum(), np.einsum('rl,rlg->g', m, A))
            else:
                G = np.zeros((len(gm), len(M.GROUPS)))
                for part, mask in ((mu, town), (mr, ~town)):
                    G[mask] = np.outer(w[mask] / w[mask].sum(), np.einsum('rl,rlg->g', part, A))
            # the model's own totals (the cells are the model's: a check, not a fit)
            tot, want = G.sum(0), target(P, sc)
            G *= np.divide(want, tot, out=np.ones_like(tot), where=tot > 0)
            if x is not None:
                for mask in (town, ~town):
                    G = tilt(G, x, mask, w)
            for rec, gv in zip(pts, G):
                rec.update({f'{sc}_{k}': v for k, v in zip(M.GROUPS, gv)})
        recs += pts
        diag = diag[diag.powiat != P].reset_index(drop=True)
        diag.loc[len(diag)] = {'powiat': P, 'voiv': voiv, 'n_localities': len(gm), 'method': 'gmina points (1931)'}
        if x is not None:
            how += f'; Polish and German shared by the 1910/1921 index, {np.isfinite(x).sum()} of {len(x)} gminas'
        print(f'{P}: {len(gm)} gminas, {int(gm.pop31.sum()):,} people in 1931 ({how})')
    return pd.concat([loc, pd.DataFrame(recs)], ignore_index=True), diag


def main():
    cfg = yaml.safe_load(open(os.path.join(ROOT, 'config', 'scenarios.yaml')))
    split = M.load_split()
    base = pd.read_csv(os.path.join(ROOT, 'data', 'processed', 'powiat_base_1931.csv')).set_index('powiat')
    cells = pd.read_csv(os.path.join(ROOT, 'data', 'processed', 'model_v2_cells.csv'))
    ident = pd.read_csv(os.path.join(ROOT, 'data', 'processed', 'model_v2_identity.csv'))
    scen = list(cfg['scenarios']) + ['best_split_low', 'best_split_high']
    pw = gpd.read_file(os.path.join(ROOT, 'data', 'processed', 'powiats_1934.gpkg')).to_crs(3035)
    pw = pw.rename(columns={'powiat': 'powiat34', 'voiv': 'voiv34'})[['powiat34', 'voiv34', 'geometry']]

    # seeds: the powiat's 1931 cells, with a small plausibility floor so that
    # a locality's margins can always be met
    floor = M.SEED / M.SEED.sum()
    seeds = {}
    for p, g in cells.groupby('powiat'):
        s = np.zeros((len(M.REL), len(M.LANG)))
        for r in g.itertuples():
            s[M.REL.index(r.rel), M.LANG.index(r.lang)] += r.est
        seeds[p] = s / s.sum() + 1e-3 * floor

    # group allocation tensors per powiat and scenario: (7,12,G)
    def tensor(row, sc):
        which = {'best_split_low': 'low', 'best_split_high': 'high'}.get(sc, 'best')
        psc = 'best' if sc.startswith('best') else sc
        ctx = M.context(row, cfg, split, which)
        p = {k: v[psc] for k, v in cfg['params'].items()}
        A = np.zeros((len(M.REL), len(M.LANG), len(M.GROUPS)))
        for i, r in enumerate(M.REL):
            for j, l in enumerate(M.LANG):
                for k, s in M.assign(r, l, p, ctx).items():
                    A[i, j, M.GROUPS.index(k)] += s
        return A

    recs = []
    vols, tot1921 = load_localities()
    for d in vols:
        vol = d.vol.iloc[0]
        d = d[d.quality.isin(GOODQ) & d.x.notna()].copy()
        pts = gpd.GeoDataFrame(d, geometry=gpd.points_from_xy(d.x, d.y), crs=3035)
        j = gpd.sjoin(pts, pw, how='left', predicate='within')
        j = j[~j.index.duplicated()]
        miss = j.powiat34.isna()
        if miss.any():          # on a border line or just outside: nearest powiat within 5 km
            nn = gpd.sjoin_nearest(pts[miss.values], pw, max_distance=5000)
            nn = nn[~nn.index.duplicated()]
            j.loc[nn.index, ['powiat34', 'voiv34']] = nn[['powiat34', 'voiv34']]
        d['powiat34'] = j['powiat34'].values
        d['voiv34'] = j['voiv34'].values
        d = city_counties(d, pw)
        # Grabów, municipal index part 2 p.28. The mapped boundary
        # misses the town by 224 m. Preserve the actual point.
        grabow = (d.geonameid == 3098470) & (d.vol == 'poznanskie') & (d.page == 'p-084') & (d.row == 69)
        if grabow.any():
            d.loc[grabow, ['powiat34', 'voiv34']] = ['KĘPIŃSKI', 'POZNAŃSKIE']
        lost = d.powiat34.isna() | ~d.powiat34.isin(list(seeds))
        if lost.any():
            print(f'{vol}: {lost.sum()} localities ({int(d[lost]["pop"].sum()):,} people) outside the modelled powiats: left out')
        d = d[~lost].copy()
        relc = [c for c in REL1921 if c in d]
        natc = [c for c in d.columns if c.startswith('nat_')]
        parts = partition(natc)
        member = np.zeros((len(parts), len(M.LANG)))
        for gi, (_, idx) in enumerate(parts):
            member[gi, idx] = 1
        R = np.zeros((len(d), len(M.REL)))
        for c in relc:
            R[:, M.REL.index(REL1921[c])] += d[c].fillna(0).to_numpy(float)
        N = np.stack([d[c].fillna(0).to_numpy(float) for c, _ in parts], axis=1)
        pop = d['pop'].to_numpy(float)
        R *= np.divide(pop, R.sum(1), out=np.zeros_like(pop), where=R.sum(1) > 0)[:, None]   # within TOL
        # "not stated" spread like the stated nationalities
        N *= np.divide(pop, N.sum(1), out=np.zeros_like(pop), where=N.sum(1) > 0)[:, None]
        S = np.stack([seeds[p] for p in d.powiat34])
        m = fit(S, pop, R, N, member, d.ok_rel.to_numpy(), d.ok_nat.to_numpy())
        d = d.reset_index(drop=True)
        # people each located row stands for: its 1921 powiat's consistent
        # population over the part of it located and used here
        used = d.groupby('powiat')['pop'].sum()
        d['weight'] = [tot1921[(vol, p)] / used[p] for p in d.powiat]
        for p, idx in d.groupby('powiat34').indices.items():
            row = base.loc[p].copy() if p in base.index else None
            if row is None:
                continue
            row['powiat'] = p
            for sc in scen:
                A = tensor(row, sc)
                g = np.einsum('nrl,rlg->ng', m[idx], A)
                for k, gname in enumerate(M.GROUPS):
                    d.loc[idx, f'{sc}_{gname}'] = g[:, k]
        recs.append(d)
    loc = pd.concat(recs, ignore_index=True).copy()
    # each locality's 1932 gmina and its growth 1921-1931 (gmina_growth.py)
    gm = GG.match(loc)
    use = GG.usable(gm)
    loc['gmina_1932'] = gm.gmina.where(use)
    loc['growth_gmina'] = (gm.g31.astype(float) / gm.g21.astype(float)).where(use)
    print(f'gmina growth: {use.mean():.1%} of localities, {loc.loc[use, "pop"].sum() / loc["pop"].sum():.1%} '
          f'of their 1921 people matched to a 1932 gmina of the index')

    # fitting to the model's 1931 totals per powiat
    cols = {sc: [f'{sc}_{g}' for g in M.GROUPS] for sc in scen}
    T = ident.set_index(['powiat', 'group'])
    # coverage: located people over the powiat's 1921 people, estimated from
    # the gazetteer (each located row standing for its 1921 powiat's unlocated
    # and unread rows too), not from the base table's 1921 figures, which are
    # areal where powiats were split (Sosnowiec 8 083 for ~85 000).  Where
    # that estimate is under 80 % of the powiat's 1931 people over its
    # voivodeship's growth, the 1921 census covered only part of the powiat
    # (or growth was unusually high). Prefer checked district totals here and for
    # reconstructions more than 10% below the indexed 1921 population.
    both = base[(base.pop21 > 0) & (base.pop31 > 0)]
    growth_v = both.groupby('voiv').pop31.sum() / both.groupby('voiv').pop21.sum()
    growth = both.pop31.sum() / both.pop21.sum()
    from1931 = base.pop31 / base.voiv.map(growth_v).fillna(growth)
    located = loc.groupby('powiat34')['pop'].sum()
    est = (loc['pop'] * loc['weight']).groupby(loc.powiat34).sum()
    d31 = from1931.reindex(located.index)
    from coverage_model import district_index, denominators
    pop21, review = denominators(located, est, d31, base, district_index())
    audit_dir = os.path.join(ROOT, 'outputs', 'coverage')
    os.makedirs(audit_dir, exist_ok=True)
    review.round(4).to_csv(os.path.join(audit_dir, 'denominators.csv'), index=False)
    cover = located / pop21
    diag = pd.DataFrame({'powiat': located.index, 'voiv': loc.groupby('powiat34').voiv34.first().values,
                         'n_localities': loc.groupby('powiat34').size().values,
                         'pop21_located': located.values, 'pop21_gazetteer': est.reindex(located.index).values,
                         'pop21_from_1931': d31.values, 'pop21_base_areal': base.pop21.reindex(located.index).values,
                         'coverage': cover.values})
    gshare = loc['pop'].where(loc.growth_gmina.notna(), 0).groupby(loc.powiat34).sum() / located
    diag['gmina_growth_share'] = gshare.reindex(located.index).values
    diag['method'] = np.where(diag.coverage >= MIN_COVER, 'powiat',
                              np.where(diag.coverage >= DROP_COVER, 'voivodeship', 'left out'))
    drop = set(diag[diag.method == 'left out'].powiat)
    if drop:
        dd = loc[loc.powiat34.isin(drop)]
        print(f'left out as geocoding spill (located people < {DROP_COVER:.0%} of the powiat): '
              f'{len(dd)} localities, {int(dd["pop"].sum()):,} people in {", ".join(sorted(drop))}')
        loc = loc[~loc.powiat34.isin(drop)].reset_index(drop=True)
    def target(p, sc):
        return np.array([T.at[(p, k), sc] if (p, k) in T.index else 0 for k in M.GROUPS], float)
    good = diag[diag.method == 'powiat']
    pooled = {}
    for v, gv in good.groupby('voiv'):
        for sc in scen:
            have = loc[loc.powiat34.isin(gv.powiat)][cols[sc]].sum().to_numpy()
            want = sum(min(c, 1.0) * target(p, sc) for p, c in zip(gv.powiat, gv.coverage))
            pooled[(v, sc)] = np.divide(want, have, out=np.ones_like(have), where=have > 0)
    for p, idx in loc.groupby('powiat34').indices.items():
        meth = diag.loc[diag.powiat == p, 'method'].iloc[0]
        c = min(cover[p], 1.0)
        for sc in scen:
            G = loc.loc[idx, cols[sc]].to_numpy()
            if meth == 'powiat':
                out = rake(G, c * target(p, sc), loc.growth_gmina.to_numpy()[idx])
            else:
                v = loc.voiv34.iloc[idx[0]]
                out = G * np.clip(pooled.get((v, sc), np.ones(len(M.GROUPS))), *CLIP)
            loc.loc[idx, cols[sc]] = out
            if sc == 'best':
                have = G.sum(0)
                f = np.divide(out.sum(0), have, out=np.full_like(have, np.nan), where=have > 0)
                for k, gname in enumerate(M.GROUPS):
                    diag.loc[diag.powiat == p, f'f_{gname}'] = f[k]
    # the Wilno land (Wilno-Troki, Oszmiana, Święciany) and Upper Silesia,
    # outside the 1921 census: one point per 1931 gmina at its seat, carrying
    # its share of the model's 1931 powiat estimate by its printed 1931
    # population; towns and rural gminas apart (see gmina_points)
    loc, diag = gmina_points(loc, diag, base, cfg, tensor, scen, target, pw)
    # cities without 1921 locality data: Warsaw (not in the voivodeship
    # volumes; the model holds the whole city in its Śródmieście unit), Wilno
    # (outside the 1921 census) and the Silesian cities (German until 1922).
    # A city is one place anyway: one point at its centre carries the model's
    # own 1931 estimate (no downscaling, so pop21 is left empty)
    have = set(loc.powiat34)
    add = []
    for p in sorted(ident.powiat.unique()):
        city = p == 'ŚRÓDMIEJSKO-WARSZAWSKI' or p.endswith('(MIASTO)') or p == 'CHORZÓW'
        if not city or p in have or target(p, 'best').sum() <= 0:
            continue
        geo = pw[pw.voiv34 == 'M. ST. WARSZAWA'] if p == 'ŚRÓDMIEJSKO-WARSZAWSKI' else pw[pw.powiat34 == p]
        if geo.empty:
            continue
        pt = geo.geometry.union_all().centroid
        name = 'Warszawa' if p == 'ŚRÓDMIEJSKO-WARSZAWSKI' else p.replace(' (MIASTO)', '').title()
        rec = {'vol': '(city: model only)', 'powiat': None, 'gmina': None, 'name': name, 'kind': 'miasto',
               'x': pt.x, 'y': pt.y, 'quality': 'city centre', 'pop': np.nan, 'powiat34': p,
               'voiv34': geo.voiv34.iloc[0]}
        for sc in scen:
            rec.update({f'{sc}_{g}': v for g, v in zip(M.GROUPS, target(p, sc))})
        add.append(rec)
        diag.loc[len(diag)] = {'powiat': p, 'voiv': rec['voiv34'], 'n_localities': 1, 'method': 'city point'}
    if add:
        loc = pd.concat([loc, pd.DataFrame(add)], ignore_index=True)
        print('cities added as one point with the model\'s 1931 estimate: ' +
              ', '.join(f"{r['name']} {sum(r[f'best_{g}'] for g in M.GROUPS):,.0f}" for r in add))
    from city_balance import add_city_balances
    returns = pd.read_csv(os.path.join(ROOT, 'research', 'short1931', 'districts.csv'))
    loc = add_city_balances(loc, pw, returns, cols, target)
    for g in M.GROUPS:
        allsc = loc[[f'{sc}_{g}' for sc in scen]]
        loc[f'low_{g}'] = allsc.min(axis=1)
        loc[f'high_{g}'] = allsc.max(axis=1)
    keep = ['vol', 'powiat', 'gmina', 'name', 'kind', 'x', 'y', 'quality', 'qid', 'pop', 'pop31_gmina', 'area_km2',
            'powiat34', 'voiv34', 'gmina_1932', 'growth_gmina', 'pleb_logodds_de'] + \
           [c for c in loc.columns if c.startswith('nat_') or c.startswith('rel_')] + \
           [c for sc in scen + ['low', 'high'] for c in [f'{sc}_{g}' for g in M.GROUPS]]
    out = loc[keep].rename(columns={'powiat': 'powiat_1921', 'pop': 'pop21', 'powiat34': 'powiat', 'voiv34': 'voiv'})
    od = os.path.join(ROOT, 'data', 'processed')
    # Persist the original row identity before dropping transcription metadata.
    sources = loc[['vol','page','row','method']].copy()
    sources.insert(0, 'record', np.arange(1, len(loc)+1))
    sources = sources[sources.page.notna() & sources.row.notna()].copy()
    sources['row'] = sources.row.astype(int)
    if sources.duplicated(['vol','page','row']).any():
        raise ValueError('Repeated census source in settlement export')
    sources.to_csv(os.path.join(ROOT, 'outputs', 'coverage', 'settlement_sources.csv'), index=False)
    out.round(1).to_csv(os.path.join(od, 'localities_1931_downscaled.csv'), index=False)
    diag.round(3).to_csv(os.path.join(od, 'localities_1931_powiats.csv'), index=False)
    print(f'{len(out):,} localities in {out.powiat.nunique()} powiats; 1921 people {out.pop21.sum():,.0f}; '
          f'1931 best {out[cols["best"]].sum().sum():,.0f}')
    print(f'powiats fitted on voivodeship factors (coverage {DROP_COVER:.0%}-{MIN_COVER:.0%}): '
          f'{", ".join(diag[diag.method == "voivodeship"].powiat)}')
    fb = diag[[f'f_{g}' for g in M.GROUPS]]
    print('best scenario, 1931 group total / 1921 locality fit, quantiles over powiats:')
    print(fb.quantile([0.05, 0.5, 0.95]).round(2).to_string())
    gr = out[cols['best']].sum(axis=1) / out.pop21
    print('locality 1931/1921 ratio, best scenario, quantiles:',
          gr.quantile([0.01, 0.05, 0.5, 0.95, 0.99]).round(2).to_dict())

if __name__ == '__main__':
    main()
