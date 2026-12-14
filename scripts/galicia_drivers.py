"""Decompose the urban Ukrainian share change at fixed fitted 1931 margins."""
import pandas as pd
import yaml

import model_v0 as model
from galicia1939 import DATA, OUT, ROOT


def drivers():
    eligible = pd.read_csv(OUT/'town_sets.csv').query("status=='included'").set_index('powiat')
    base = pd.read_csv(DATA/'powiat_base_1931.csv')
    cfg = yaml.safe_load((ROOT/'config/scenarios.yaml').read_text())
    params = [{k: v[s] for k, v in cfg['params'].items()} for s in ('best', 'minority_max')]
    inputs = (model.load_tabl10_seeds(), model.load_tabl10_seeds('urban'),
              model.load_tabl10_seeds('rural'),
              model.load_powiat_tables(include_language_only=True, include_totals=True),
              model.town_shares_t11())
    split = model.load_split()
    records = []
    for _, row in base[base.powiat.isin(eligible.index)].iterrows():
        full, urban, _ = model.fit_cells(row, cfg, *inputs)
        cells = full if urban is None else urban
        total = cells.sum()
        if abs(total - eligible.loc[row.powiat, 'model_pop']) > .001:
            raise ValueError(f'Urban population mismatch in {row.powiat}')
        ctx = model.context(row, cfg, split)
        for i, rel in enumerate(model.REL):
            for j, lang in enumerate(model.LANG):
                a, b = [model.assign(rel, lang, p, ctx).get('ukr', 0) for p in params]
                count = cells[i, j]
                if a != b and count > 0:
                    records.append(dict(powiat=row.powiat, rel=rel, lang=lang, fitted=count,
                                        urban=total, best_weight=a, minority_max_weight=b,
                                        change_pp=100 * count * (b-a) / total))
    result = pd.DataFrame(records)
    change = result.groupby('powiat').change_pp.sum().reindex(eligible.index)
    if not ((change - (eligible.minority_max_ukr - eligible.best_ukr)).abs() < .00001).all():
        raise ValueError('Contributions do not reproduce the urban scenario changes')
    return result.sort_values(['powiat', 'rel', 'lang'])


if __name__ == '__main__':
    data = drivers()
    data.to_csv(OUT/'town_drivers.csv', index=False, float_format='%.10f')
    print(data.groupby(['rel', 'lang']).change_pp.sum() / data.powiat.nunique())
