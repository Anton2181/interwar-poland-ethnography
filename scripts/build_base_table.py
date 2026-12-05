"""Build the powiat-level base table (1931 and 1921 census margins) from the
Kiljański Interwar Poland database (MIT), administrative state 1934-10-01.

Output: data/processed/powiat_base_1931.csv  and  data/processed/powiats.gpkg
"""
import os
import pandas as pd, geopandas as gpd

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
SRC = os.path.join(ROOT, 'data', 'raw', 'external', 'kiljanski_interwar_db')
OUT = os.path.join(ROOT, 'data', 'processed')

TABLES = ['1931-ethnicity', '1931-religion', '1931-total_population',
          '1921-ethnicity_ready_clean', '1921-religion_ready_clean',
          '1921-total_population_ready_clean', 'dist_area_baseline_adm_state']

RENAME = {
    'Census 1931/Population/Total': 'pop31',
    'Census 1931/Religion/Roman Catholic': 'rel31_rc',
    'Census 1931/Religion/Greek Catholic': 'rel31_gc',
    'Census 1931/Religion/Orthodox': 'rel31_orth',
    'Census 1931/Religion/Evangelical': 'rel31_ev',
    'Census 1931/Religion/Mosaic (Jewish)': 'rel31_jew',
    'Census 1931/Religion/Other Christian denominations': 'rel31_ochr',
    'Census 1931/Religion/Other': 'rel31_oth',
    'Census 1931/Mother Tongue/Polish': 'lang31_pl',
    'Census 1931/Mother Tongue/Ukrainian': 'lang31_ukr',
    'Census 1931/Mother Tongue/Ruthenian': 'lang31_rus',
    'Census 1931/Mother Tongue/Belarusian': 'lang31_bel',
    'Census 1931/Mother Tongue/Russian': 'lang31_ru',
    'Census 1931/Mother Tongue/German': 'lang31_de',
    'Census 1931/Mother Tongue/Jewish': 'lang31_yi',
    'Census 1931/Mother Tongue/Hebrew': 'lang31_he',
    'Census 1931/Mother Tongue/Other': 'lang31_oth',
    'Census 1921/Population/Total': 'pop21',
    'Census 1921/Ethnicity/Polish': 'nat21_pl',
    'Census 1921/Ethnicity/Ruthenian': 'nat21_ukr',
    'Census 1921/Ethnicity/Belarusian': 'nat21_bel',
    'Census 1921/Ethnicity/German': 'nat21_de',
    'Census 1921/Ethnicity/Jewish': 'nat21_jew',
    'Census 1921/Ethnicity/Local (Tutejszy)': 'nat21_tut',
    'Census 1921/Ethnicity/Other and unknown: total': 'nat21_oth',
    'Census 1921/Religion/Roman Catholic': 'rel21_rc',
    'Census 1921/Religion/Greek Catholic': 'rel21_gc',
    'Census 1921/Religion/Orthodox': 'rel21_orth',
    'Census 1921/Religion/Evangelical': 'rel21_ev',
    'Census 1921/Religion/Mosaic (Jewish)': 'rel21_jew',
    'Census 1921/Religion/Other Christian Denominations': 'rel21_ochr',
    'Census 1921/Religion/Other or Unknown': 'rel21_oth',
    'Area': 'area_km2',
}

def main():
    os.makedirs(OUT, exist_ok=True)
    d = pd.read_parquet(os.path.join(SRC, 'District_datasets.parquet'))
    d = d[d.data_table_id.isin(TABLES)]
    w = d.pivot_table(index='District', columns='variable_name', values='value', aggfunc='first')
    w = w[[c for c in w.columns if c in RENAME]].rename(columns=RENAME)
    geo = gpd.read_file(os.path.join(SRC, 'geo', 'districts.geojson'))
    reg = gpd.read_file(os.path.join(SRC, 'geo', 'regions.geojson'))
    # voivodeship of each powiat: region containing a point inside the powiat
    pts = geo.copy()
    pts['geometry'] = geo.geometry.representative_point()
    j = gpd.sjoin(pts, reg[['Region', 'geometry']], how='left', predicate='within')
    geo['voiv'] = j.drop_duplicates('District').set_index('District').loc[geo.District, 'Region'].values
    base = geo.drop(columns='geometry').merge(w, left_on='District', right_index=True, how='left')
    base = base.rename(columns={'District': 'powiat'})
    # consistency checks
    rel = [c for c in base.columns if c.startswith('rel31_')]
    lang = [c for c in base.columns if c.startswith('lang31_')]
    base['chk_rel31'] = base[rel].sum(axis=1) - base['pop31']
    base['chk_lang31'] = base[lang].sum(axis=1) - base['pop31']
    base.to_csv(os.path.join(OUT, 'powiat_base_1931.csv'), index=False)
    g = geo.rename(columns={'District': 'powiat'})
    g.to_file(os.path.join(OUT, 'powiats_1934.gpkg'), driver='GPKG')
    print(base.groupby('voiv')[['pop31', 'rel31_jew', 'lang31_pl', 'lang31_oth']].sum().astype(int))
    print('max |rel sum - pop|:', base['chk_rel31'].abs().max(), ' max |lang sum - pop|:', base['chk_lang31'].abs().max())
    print('powiats without voivodeship:', base[base.voiv.isna()].powiat.tolist())

if __name__ == '__main__':
    main()
