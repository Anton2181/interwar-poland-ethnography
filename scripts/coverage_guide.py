"""Refresh the marked coverage figures in the project guide from exported records."""
from pathlib import Path
import re
import pandas as pd
from build_atlas import CENSUS

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'outputs/coverage'
GUIDE = ROOT / 'docs/PROJECT.md'


def figures():
    gaz = pd.read_csv(OUT/'gazetteer.csv')
    districts = pd.read_csv(OUT/'districts.csv')
    index = pd.read_csv(OUT/'index_matches.csv')
    cols = ['x', 'y', 'quality', 'pop21'] + [col for fields in CENSUS.values() for col in fields]
    frame = pd.read_csv(ROOT/'data/processed/localities_1931_downscaled.csv', usecols=cols)
    total = districts.best.sum()
    mapped = districts.mapped.sum()
    balance = districts.city_remainder.sum()
    counts = frame.quality.value_counts()
    points = frame[['x','y']].drop_duplicates()
    comparison = pd.read_csv(ROOT/'outputs/validation/settlement_plurality.csv')
    if len(comparison) != len(points) or comparison.records.sum() != len(frame):
        raise ValueError('Plurality comparison does not match settlement export')
    origins = pd.read_csv(ROOT/'outputs/validation/shared_origins.csv').drop_duplicates('first_record')
    varies = comparison.status.eq('varies')
    margins = pd.read_csv(OUT/'settlement_margins.csv')
    balanced = margins[['religion','nationality']].eq('balanced').all(axis=1)
    numbers = {
        'both_balanced': balanced.sum(),
        'district_labels': origins.level.eq('district').sum(),
        'municipal_labels': origins.level.eq('municipality').sum(),
        'origin_best': origins.best_differs.sum(),
        'origin_any': origins.any_differs.sum(),
        'varying_points': varies.sum(),
        'varying_shared': (varies & comparison.records.gt(1)).sum(),
        'varying_combined_only': (varies & comparison.varying_records.eq(0)).sum(),
        'varying_hidden': (~varies & comparison.varying_records.gt(0)).sum(),
        'baseline_only': comparison.status.eq('baseline_only').sum(),
        'located': gaz.located.sum(), 'pending': gaz.pending.sum(),
        'unplaced': gaz.pending_pop.sum(), 'mapped': mapped, 'total': total,
        'records': len(frame), 'points': len(points), 'settlements': districts.settlements.sum(),
        'seats': counts['gmina seat'], 'cities': counts['city centre'],
        'balances': counts['city remainder'], 'districts': len(districts),
        'index': len(index), 'index_pop': index['pop'].sum(),
    }
    if numbers['settlements'] + sum(numbers[k] for k in ('seats','cities','balances')) != len(frame):
        raise ValueError('District and point counts disagree')
    values = {k: f'{v:,.0f}' for k,v in numbers.items()}
    values['coverage'] = f'{mapped / total:.2%}'
    local = districts.settlement_pop.sum()
    values['local_pct'] = f'{local / total:.2%}'
    values['nonproxy_pct'] = f'{(local - districts.proxy_pop.sum()) / total:.2%}'
    values['before'] = f'{(mapped - balance) / total:.2%}'
    values['balance_pop'] = f'{round(balance, 1):,.0f}'
    offsets = pd.read_csv(ROOT/'outputs/validation/ordered_village_offsets.csv')
    for removed, sample in offsets.groupby('removed'):
        values[f'order{removed}'] = (f'{len(sample):,} | {sample.offset_m.median():,.0f} m | '
                                    f'{sample.offset_m.gt(2000).sum():,}')
    for kind, fields in CENSUS.items():
        cells = frame[list(fields)]
        valid = frame.pop21.gt(0) & cells.sum(axis=1).eq(frame.pop21) & cells.fillna(0).ge(0).all(axis=1)
        subset = frame.loc[valid]
        values[kind] = ' | '.join(f'{v:,.0f}' for v in (
            len(subset), len(subset[['x','y']].drop_duplicates()), subset.pop21.sum()))
    return values


def refresh(text):
    for key, value in figures().items():
        marker = f'<!--coverage:{key}-->'
        text, count = re.subn(re.escape(marker) + r'.*?<!--/-->', marker + value + '<!--/-->', text)
        if not count:
            raise ValueError(f'Missing guide marker {key}')
    return text


if __name__ == '__main__':
    GUIDE.write_text(refresh(GUIDE.read_text()))
