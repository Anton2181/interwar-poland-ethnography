"""Inventory stored OCR, parsed sections and district fits by regional volume."""
import json
from pathlib import Path

import pandas as pd

from assemble_tabl10 import VOL_TO_VOIV
from model_v0 import load_tabl10_seeds

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'outputs/coverage'


def inventory():
    sections = ('total', 'urban', 'rural')
    seeds = {s: load_tabl10_seeds(s) for s in sections}
    fits = pd.read_csv(ROOT / 'outputs/validation/district_margins.csv')
    records = []
    for region in sorted(set(VOL_TO_VOIV.values())):
        volumes = [v for v, name in VOL_TO_VOIV.items() if name == region]
        pages = [json.loads(p.read_text()) for v in volumes
                 for p in (ROOT / 'data/interim/census1931' / v).glob('*.json')]
        districts = fits[fits.voiv == region]
        row = dict(voiv=region, volume=volumes[0], model_districts=len(districts),
                   separate_fits=int(districts.separate.sum()))
        for t in (10, 11, 12):
            selected = [p for p in pages if p.get('table') == t]
            row[f't{t}_pages'] = len(selected)
            row[f't{t}_with_blocks'] = sum(bool(p.get('blocks')) for p in selected)
        for s in sections:
            row[f'{s}_seed_rows'] = ' '.join(seeds[s][region][1]) if region in seeds[s] else ''
        records.append(row)
    return pd.DataFrame(records)


if __name__ == '__main__':
    OUT.mkdir(exist_ok=True, parents=True)
    inventory().to_csv(OUT / 'census1931_sources.csv', index=False)
