"""Find additional villages and colonies in the Polish national place register."""
from pathlib import Path
import sys

import geopandas as gpd
import numpy as np
import pandas as pd

from downscale_localities import GOODQ, load_localities
from neighbour_places import DATA, GROUP, ROOT
from ocr_villages import candidates
from prng_places import register


def screen(rows, known, ref):
    found = candidates(rows,known,ref,id_col='record')
    # Colonies can share a name with their parent village. Require exact text
    # and four agreeing anchors for these records.
    return found[found.kind.eq('wies') | (found.edits.eq(0) & found.agree.ge(4))].copy()


def main(directory):
    d = pd.concat(load_localities(register_ocr=False)[0],ignore_index=True)
    valid = d.quality.isin(GOODQ) & d.x.notna() & d.y.notna()
    fields = GROUP+['page','row','name','label_ocr','kind','pop','quality']
    known = d.loc[valid,GROUP+['quality','x','y','kind','name']]
    borders = gpd.read_file(DATA/'powiats_1934.gpkg').to_crs(3035).rename(columns={'powiat':'district'})
    points = gpd.GeoDataFrame(known,geometry=gpd.points_from_xy(known.x,known.y),crs=3035)
    known = gpd.sjoin(points,borders[['district','geometry']],how='left',predicate='within')
    columns = ['record','type','modern','nk','district','lon','lat','x','y']
    ref = register(directory,borders)[columns].dropna(subset=['district']).reset_index(drop=True)
    eligible = d.kind.isin(['wies','kolonja']) & d.gmina.str.fullmatch(r'[^().0-9]+',na=False)
    held = d.loc[eligible & valid & d.quality.eq('exact') & (d.index%5==0)]
    trial = screen(held[fields],known.drop(index=held.index),ref)
    trial = trial.merge(held[['vol','page','row','x','y']],on=['vol','page','row'],
                        suffixes=('','_actual'),validate='1:1')
    trial['offset_m'] = np.hypot(trial.x-trial.x_actual,trial.y-trial.y_actual)
    print(held.kind.value_counts(), trial.groupby(['kind','edits']).offset_m.describe())
    trial.sort_values('offset_m',ascending=False).to_csv(ROOT/'outputs/validation/register_ocr_offsets.csv',index=False)
    result = screen(d.loc[eligible & ~valid,fields],known,ref)
    result = result.rename(columns={'quality':'previous','name':'source_name'})
    result['quality'] = 'PRNG OCR'
    result['name'] = result.modern
    print(result.groupby(['kind','edits'])['pop'].agg(['size','sum']))
    result.sort_values(['vol','page','row']).to_csv(ROOT/'config/register_ocr.csv',index=False)


if __name__ == '__main__':
    main(Path(sys.argv[1]))
