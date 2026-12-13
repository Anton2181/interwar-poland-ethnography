"""Flag consecutive 1921 town labels and counts that align one row apart."""
from pathlib import Path
import pandas as pd
from gmina_growth import key, load_index

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'outputs/coverage'


def audit(towns=True):
    idx = load_index()
    sections = ['towns','city'] if towns else ['rural','manor']
    pattern = r'^I\. |^\(towns\)$' if towns else r'^I{2,3}\. '
    idx = idx[idx.section.isin(sections)].drop_duplicates(['vk','nk'],keep=False)
    tables = []
    for path in sorted((ROOT/'data/processed/skorowidz1921').glob('*_geocoded.csv')):
        d = pd.read_csv(path,low_memory=False)
        d = d[d.gmina.str.match(pattern,na=False)].copy()
        d['vk'] = path.name.split('_geocoded')[0]
        d['nk'] = d.name.fillna('').map(key)
        d = d.merge(idx[['vk','nk','unit','pop21']],how='left',on=['vk','nk'],validate='m:1')
        for shift in (-1,1):
            other = d.groupby(['powiat','page','gmina'])[['row','name','pop']].shift(shift)
            mask = (d.pop21.ge(500) & d.pop21.ne(d['pop']) & d.pop21.eq(other['pop']) &
                    (d.row-other.row).eq(shift))
            rows = d.loc[mask,['vk','powiat','page','row','name','pop','unit','pop21']].copy()
            rows[['count_row','count_label','count_pop']] = other.loc[mask].values
            tables.append(rows)
    return pd.concat(tables,ignore_index=True)


if __name__ == '__main__':
    records = audit()
    records.to_csv(OUT/'town_row_review.csv',index=False)
    others = audit(towns=False)
    others.to_csv(OUT/'other_row_review.csv',index=False)
    print(len(records),'town and',len(others),'other adjacent population matches')
