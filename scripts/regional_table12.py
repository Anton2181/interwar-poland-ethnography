"""Cross-check all-sex Table 12 counts across the five volumes outside Wilno."""
import json
import pandas as pd

from wilno_table12 import ROOT, DATA, FIELDS, sensitivity
from short_national import split_cities

OUT = ROOT/'outputs/validation'
OSTROW = 'OSTROWSKI (OSTRÓW MAZOWIECKA)'
# Corrections relative to processed Table 12, with original values retained.
FIXES = {
    OSTROW: {
        'rural':{'bel':(0,10,'Male and female rows give 7 plus 3.')},
        'urban':{'bel':(None,11,'21 district minus 10 rural.'), 'lit':(None,0,'One district and one rural.'),
                 'ru':(43,13,'39 district minus 26 rural. Sex rows give 7 plus 6.'),
                 'he':(712,1712,'7491 combined minus 5779 Yiddish on page 305.')}},
    'SOKÓLSKI':{
        'urban':{'bel':(8,81,'Abridged page 307.'),'he':(51,851,'5757 combined minus 4906 Yiddish.')},
        'rural':{'bel':(525,1525,'Abridged page 307.'),'he':(7,701,'2376 combined minus 1675 Yiddish.'),
                 'lit':(1695,1,'One district speaker and none in towns. Check original column alignment.')}},
    'ŁUNINIECKI':{'rural':{'cz':(51,1,'Two district minus one urban.'),
                           'notgiven':(4,54,'27 male plus 27 female. None in towns.')}},
    'PIŃSKI':{'rural':{'ukr':(98,981,'1063 district minus 82 urban.'),
                        'ru':(1483,1481,'Abridged page 401.'),
                        'de':(2,82,'127 district minus 45 urban.'),
                        'he':(237,287,'4591 combined minus 4304 Yiddish.'),
                        'tut':(187933,117933,'Abridged page 401 and the district balance.')}},
    'KOŚCIERSKI':{'urban':{'pl':(860,9860,'Abridged page 545.'),'notgiven':(1,11,'59 district minus 48 rural.')}},
    'LUBAWSKI':{'urban':{'pl':(9872,9572,'Abridged page 547.')},
                'rural':{'ru':(None,8,'Eight district and none urban.'),'yi':(None,1,'62 district minus 61 urban.')}},
    'MORSKI':{'total':{'ru':(4,7,'District base and both area rows.'),'notgiven':(987,287,'281 rural plus 6 urban.')},
              'rural':{'de':(37904,3794,'Abridged page 549.'),'other':(None,4,'Nine district minus five urban.')}},
    'WĄBRZESKI':{'urban':{'bel':(700,0,'All three district speakers are rural.'),
                           'de':(417,1117,'Abridged page 567 and 7051 district minus 5934 rural.')}},
    'NOWOTOMYSKI':{'urban':{'total':(23521,24521,'Abridged page 480 and 87331 district minus 62810 rural.'),
                            'de':(708,1708,'Abridged page 480 and 16289 district minus 14581 rural.')}},
    'OSTROŁĘCKI':{},
}


def extra_areas(source):
    """Relink two sets of detached rows by page, counts and neighbouring rows."""
    detached = source[source.powiat.eq('?nowy tomysl')].copy()
    if detached[detached.category.eq('total')].n.tolist()!=[23521,62810]:
        raise ValueError('Check Nowy Tomyśl row order')
    detached['area'] = ['urban']*13+['rural']*13
    detached['powiat'] = 'NOWOTOMYSKI'
    urban = source[source.powiat.eq('?ostroeka')].copy()
    urban['area'],urban['powiat'] = 'urban','OSTROŁĘCKI'
    page = ROOT/'data/interim/census1931/Woj_białostockie/p060.json'
    cells = json.loads(page.read_text())['rows'][50]['cells']
    rural = urban.copy()
    rural['area'] = 'rural'
    rural['status'] = 'page OCR row 50'
    rural['n'] = rural.category.map(dict(zip(FIELDS,[int(c) if c!='-' else 0 for c in cells],strict=True)))
    return pd.concat([source[~source.powiat.str.startswith('?')],detached,urban,rural])


def reconstruct():
    base = pd.read_csv(DATA/'powiat_base_1931.csv').set_index('powiat')
    short = pd.read_csv(ROOT/'research/short1931/districts.csv').dropna(subset=['powiat']).set_index('powiat')
    abridged = split_cities(pd.read_csv(ROOT/'research/short1931/strata.csv'),base.reset_index())
    source = pd.concat([pd.read_csv(f) for f in sorted((DATA/'tabl12').glob('*.csv'))
                        if f.stem!='Woj_wileńskie'])
    source = extra_areas(source.query("sex=='r' and area in ['total','urban','rural']"))
    records,changes = [],[]
    for district,part in source.groupby('powiat'):
        if district=='NOWOGRÓDZKI':
            # 1934 harmonisation changed the district population.
            continue
        b = base.loc[district]
        table = part.pivot(index='area',columns='category',values='n')
        for area,edits in FIXES.get(district,{}).items():
            for field,(old,new,why) in edits.items():
                value = table.at[area,field]
                if not (pd.isna(value) if old is None else old==value):
                    raise ValueError(f'Check {district} {area} {field}')
                changes.append(dict(powiat=district,area=area,field=field,ocr=old,proposed=new,evidence=why))
                table.at[area,field] = new
        if table.isna().any().any() or (table<0).any().any() or not (table.sum(axis=1)==2*table.total).all():
            raise ValueError(f'Check row sums {district}')
        if len(table)>1 and not (table.loc['urban']+table.loc['rural']).equals(table.loc['total']):
            raise ValueError(f'Check area sums {district}')
        total = table.loc['total']
        for k in ['pl','ukr','rus','bel','ru','yi','he','de']:
            if total.get(k,0)!=b['lang31_'+k]:
                raise ValueError(f'Check {district} {k}')
        if total.total!=b.pop31 or total.reindex(['other','notgiven','cz','lit','tut']).sum()!=b.lang31_oth:
            raise ValueError(f'Check base for {district}')
        for area in ['total','urban','rural']:
            if area not in table.index:
                continue
            meta = part[part.area.eq(area)]
            record = dict(powiat=district,voiv=b.voiv,area=area,page=meta.page.iloc[0],
                          status=meta.status.iloc[0],provisional=district in FIXES,
                          **table.loc[area].astype(int).to_dict())
            s = short.loc[district]
            record['short_page'] = s.pages
            if area!='total':
                printed = abridged[abridged.county.eq(s.county) & abridged.stratum.eq('R').eq(area=='rural')]
                if printed['pop'].sum()!=record['total']:
                    raise ValueError(f'Check abridged population for {district} {area}')
                for field,cols in [('pl',['pl']),('de',['de']),('bel',['be']),('ru',['ru']),
                                   ('tut',['pls']),('lit',['lt']),('yi_he',['yi','he'])]:
                    counts = printed[cols].sum(axis=1,min_count=1)
                    if counts.isna().any() or (field!='yi_he' and field not in record):
                        continue
                    detail = record['yi']+record['he'] if field=='yi_he' else record[field]
                    record[field+'_delta'] = detail-counts.sum()
            records.append(record)
    return pd.DataFrame(records),pd.DataFrame(changes)


if __name__=='__main__':
    source,changes = reconstruct()
    trial = sensitivity(source[source.provisional].fillna({'rus':0,'tut':0}))
    for suffix,data in [('counts',source),('changes',changes),('trial',trial.round(6))]:
        data.to_csv(OUT/f'regional_table12_{suffix}.csv',index=False)
    print(source.powiat.nunique(),len(source),len(changes))
