"""Town-set comparison for noncommercial research. See research/galicia1939."""
import pandas as pd

from galicia1939 import ROOT, DATA, OUT, gg
from galicia_scenarios import compare, CATEGORIES
from model_v0 import GROUPS
from scenario_ranges import ALL

# Reviewed municipal index keys mapped to the book's Polish transcription.
VARIANTS = {('BÓBRECKI','chodorowi'):'chodorow',
            ('DROHOBYCKI','boryslawwies'):'boryslaw',
            ('ZŁOCZOWSKI','sassow'):'sasow',
            ('ŻYDACZOWSKI','mikolajow'):'mikalajow'}


def town_sets():
    towns = pd.read_csv(OUT/'communities.csv').query("scope=='within' and hromada_type=='town'")
    index = pd.read_csv(DATA/'gmin1931/gminy_cz3.csv').query("section in ('city','towns')")
    areas = pd.read_csv(ROOT/'outputs/validation/area_identity.csv').query("area=='urban'")
    records = []
    for district, group in towns.groupby('powiat'):
        local = index[index.unit.eq(gg.unit_of(district))]
        models = areas[areas.powiat.eq(district)].set_index('scenario')
        keys = local.name.str.replace(r' m$', '', regex=True).map(gg.key)
        translated = [VARIANTS.get((district,k),k) for k in keys]
        expected = sorted(group.nk)
        pop = models.loc['best',GROUPS].sum() if len(models) else None
        row = dict(powiat=district,towns=len(group),names='|'.join(group.hromada_pl),
                   index_names='|'.join(local.name.fillna('')),index_towns=len(local),
                   pages='|'.join(map(str,sorted(group.page.unique()))),
                   marked=int(group.marks.notna().sum()),index_pop=local.pop31.sum(min_count=1),
                   model_pop=pop,pop_total=group.pop_total.sum(),variant=sorted(keys)!=sorted(translated))
        reason = 'included'
        if group.flag.any() or group.nk.duplicated().any():
            reason = 'community check'
        elif pop is None:
            reason = 'no urban estimate'
        elif sorted(translated)!=expected:
            reason = 'different town lists'
        elif local.pop31.isna().any() or local.marks.notna().any():
            reason = 'index check'
        elif abs(row['index_pop']/pop-1)>.02:
            reason = 'population difference'
        row['status'] = reason
        if reason == 'included':
            row['method'] = models.at['best','area_method']
            row['ref_pl'] = 100*(group.pop_pl+group.pop_pl_kol).sum()/row['pop_total']
            row['ref_ukr'] = 100*(group.pop_ua+group.pop_ua_lang_pl).sum()/row['pop_total']
            row['ref_jew'] = 100*group.pop_jews.sum()/row['pop_total']
            row['latyn'] = 100*group.pop_latyn.sum()/row['pop_total']
            for scenario in ALL:
                values = models.loc[scenario,GROUPS]
                for key in CATEGORIES:
                    row[scenario+'_'+key] = 100*values[key]/values.sum()
        records.append(row)
    return pd.DataFrame(records)


def results(rows):
    valid = rows[rows.status.eq('included')]
    parts = []
    for key,group in [('all',valid),('no_lwow',valid[valid.powiat.ne('LWÓW (MIASTO)')]),
                      ('exact_names',valid[~valid.variant]),
                      ('exact_no_lwow',valid[~valid.variant & valid.powiat.ne('LWÓW (MIASTO)')])]:
        metrics = compare(group,overall_only=True).drop(columns='communities')
        parts.append(metrics.assign(sample=key,towns=group.towns.sum()))
    return pd.concat(parts,ignore_index=True)


if __name__ == '__main__':
    rows = town_sets()
    rows.round(6).to_csv(OUT/'town_sets.csv',index=False)
    results(rows).round(6).to_csv(OUT/'town_comparison.csv',index=False)
    print(rows.groupby('status')[['towns','pop_total']].sum())
