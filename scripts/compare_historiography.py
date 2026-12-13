"""Keep regional calibration checks and national sensitivity comparisons distinct."""
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'research/historiography'


def main():
    data = pd.read_csv(ROOT/'data/processed/model_v2_identity.csv')
    fields = ['literal','best','polish_max','minority_max','best_split_low','best_split_high']
    rows = []
    for label, subset in [('Poland',data), ('Prussian Silesia',data[data.voiv.eq('ŚLĄSKIE') & ~data.powiat.isin(['BIELSKI (BIELSKO)','BIELSKO (MIASTO)','CIESZYŃSKI'])]),
                          ('Polesie',data[data.voiv.eq('POLESKIE')]),
                          ('Wilno study area',data[data.powiat.isin(
                              ['WILNO (MIASTO)','OSZMIAŃSKI','ŚWIĘCIAŃSKI','WILEŃSKO-TROCKI'])])]:
        if label == 'Wilno study area':
            assert subset.powiat.nunique() == 4
        totals = subset.groupby('group')[fields].sum().astype(int)
        for group, values in totals.iterrows():
            rows.append(dict(area=label, group=group, **values.to_dict(),
                             best_pct=round(100*values.best/totals.best.sum(),4),
                             change_from_literal=values.best-values.literal))
    df = pd.DataFrame(rows)
    df.to_csv(OUT/'scenarios.csv',index=False)
    print(df.query("area == 'Prussian Silesia' and group == 'de'").to_string(index=False))


if __name__ == '__main__':
    main()
