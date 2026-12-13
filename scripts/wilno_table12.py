"""Reconcile Wilno Table 12 all-sex OCR rows without altering the transcription."""
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'research/wilno'
DATA = ROOT/'data/processed'
FIELDS = 'total pl ukr rus bel ru cz lit de yi he other notgiven'.split()
# Abridged return page and zero-based total, town, rural rows in s021R.json.
ROWS = {
    'BRASŁAWSKI': (328,0,None,None),
    'DZIŚNIEŃSKI': (330,3,5,8),
    'MOŁODECZAŃSKI': (332,11,14,17),
    'OSZMIAŃSKI': (334,19,21,24),
    'POSTAWSKI': (336,27,None,None),
    'ŚWIĘCIAŃSKI': (338,30,33,36),
    'WILEJSKI': (340,39,42,44),
    'WILEŃSKO-TROCKI': (358,46,48,50),
}
# Original reading, proposed value, arithmetic evidence. All changes remain provisional.
CHANGES = {
    (5,'he'):(448,445,'807 district minus 362 rural. Town Jewish languages sum to 8406.'),
    (17,'he'):(42,426,'967 district minus 541 town. Rural Jewish languages sum to 2727.'),
    (17,'other'):(755,55,'57 district minus 2 town.'),
    (19,'he'):(1271,1277,'6721 combined Jewish languages minus 5444 Yiddish. District row balances.'),
    (21,'he'):(80,806,'4175 combined minus 3369 Yiddish. Also 1277 district minus 471 rural.'),
    (27,'he'):(48,488,'2683 combined minus 2195 Yiddish. Sex rows give 241 plus 247.'),
    (30,'he'):(106,1060,'519 town plus 541 rural. District base confirms.'),
    (36,'ru'):(7926,7920,'8752 district minus 832 town. Abridged page 338 agrees.'),
    (39,'ru'):(882,883,'283 town plus 600 rural. District base confirms.'),
    (42,'ru'):(28,283,'883 district minus 600 rural. Abridged page 340 agrees.'),
    (48,'cz'):(None,0,'Blank OCR field. One district Czech speaker minus one rural.'),
    (48,'ru'):(23,230,'3714 district minus 3484 rural. Abridged page 358 agrees.'),
    (50,'ru'):(348,3484,'3714 district minus 230 town. Abridged page 358 agrees.'),
}


def reconstruct():
    page = json.loads((ROOT/'data/interim/census1931/Woj_wileńskie/s021R.json').read_text())
    short = pd.read_csv(OUT/'wilno1931.csv').set_index(['page','stratum'])
    t11 = pd.read_csv(DATA/'tabl11/Woj_wileńskie.csv')
    populations = t11.query("sex=='r' and category=='total'").set_index(['powiat','area']).n
    records,changes = [],[]
    for district,(number,*ids) in ROWS.items():
        for area,i in zip(['total','urban','rural'],ids):
            if i is None:
                continue
            raw = page['rows'][i]
            cells = dict(zip(FIELDS,[None if x=='' else int(x) if x!='-' else 0 for x in raw['cells']],strict=True))
            for field in FIELDS:
                if (i,field) in CHANGES:
                    old,new,reason = CHANGES[i,field]
                    if cells[field]!=old:
                        raise ValueError(f'Check original value at {i} {field}')
                    changes.append(dict(powiat=district,area=area,ocr_row=i,field=field,ocr=old,
                                        proposed=new,evidence=reason))
                    cells[field] = new
            if (cells['total'] != populations[district,area] or
                    sum(cells.values())!=2*cells['total'] or min(cells.values())<0):
                raise ValueError(f'Unbalanced {district} {area}')
            record = dict(powiat=district,area=area,short_page=number,ocr_row=i,y=raw['y'],**cells)
            if area!='total' or ids[1] is None:
                abr = short.loc[number,'T' if area=='urban' else 'R']
                for field,k in [('total','pop'),('pl','pl'),('bel','be'),('ru','ru'),('lit','lt')]:
                    if pd.notna(abr[k]):
                        delta = cells[field]-abr[k]
                        record[field+'_delta'] = delta
                        if delta and (i,field,delta)!=(50,'lit',-1):
                            raise ValueError(f'Check short return at row {i} {field}')
                if cells['yi']+cells['he'] != abr.yi:
                    raise ValueError(f'Check Yiddish and Hebrew at row {i}')
            records.append(record)
    result = pd.DataFrame(records)
    for district,group in result.groupby('powiat'):
        if len(group)==1:
            continue
        totals = group.set_index('area')[FIELDS]
        if not (totals.loc['urban']+totals.loc['rural']).equals(totals.loc['total']):
            raise ValueError(f'Area mismatch in {district}')
    return result,pd.DataFrame(changes)


def sensitivity(rows):
    """Refit at fixed v2 religion margins and harmonised district language totals."""
    import numpy as np
    import yaml
    import model_v0 as m

    cfg = yaml.safe_load((ROOT/'config/scenarios.yaml').read_text())
    base = pd.read_csv(DATA/'powiat_base_1931.csv').set_index('powiat',drop=False)
    seeds = [m.load_tabl10_seeds(area) for area in ('total','urban','rural')]
    ptab = m.load_powiat_tables(include_language_only=True,include_totals=True)
    shares = m.town_shares_t11()
    split = m.load_split()
    params = {k:v['best'] for k,v in cfg['params'].items()}
    output = []
    for district,group in rows.groupby('powiat'):
        row = base.loc[district]
        baseline,town,country = m.fit_cells(row,cfg,*seeds,ptab,shares)
        raw = group.set_index('area')[FIELDS].copy()
        raw['tut'] = group.set_index('area')['tut'] if 'tut' in group else 0
        raw['other'] += raw.notgiven
        raw = raw[m.LANG]
        lm = baseline.sum(axis=0)
        lm[8:] = lm[8:].sum()*raw.loc['total'].values[8:]/raw.loc['total'].values[8:].sum()
        def fit(area, cells, target):
            seed = seeds[{'total':0,'urban':1,'rural':2}[area]][row.voiv][0]
            return m.checked_fit(seed,cells.sum(axis=1),target)
        if town is None:
            proposed = fit('total',baseline,lm)
        else:
            fraction = raw.loc['urban'].div(raw.loc['total'].replace(0,np.nan)).fillna(0).to_numpy()
            u,r = m.area_languages(lm,fraction,town.sum())
            proposed = fit('urban',town,u)+fit('rural',country,r)
        context = m.context(row,cfg,split)
        def identity(cells):
            result = dict.fromkeys(m.GROUPS,0.)
            for i,rel in enumerate(m.REL):
                for j,lang in enumerate(m.LANG):
                    for key,fraction in m.assign(rel,lang,params,context).items():
                        result[key] += cells[i,j]*fraction
            return result
        old,new = identity(baseline),identity(proposed)
        for key in m.GROUPS:
            output.append(dict(powiat=district,group=key,best=old[key],trial=new[key],
                               change=new[key]-old[key]))
    return pd.DataFrame(output)


if __name__ == '__main__':
    rows,changes = reconstruct()
    rows.to_csv(OUT/'table12_reconstruction.csv',index=False)
    changes.to_csv(OUT/'table12_changes.csv',index=False)
    sensitivity(rows).round(6).to_csv(OUT/'table12_sensitivity.csv',index=False)
    print(len(rows),'all-sex rows,',len(changes),'proposed changes')
