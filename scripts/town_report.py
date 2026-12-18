"""Refresh the validation tables and sample sizes in the town guide."""
from pathlib import Path
import re
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'outputs/validation'
GUIDE = ROOT/'docs/TOWN_CALIBRATION.md'
LANGUAGES = {'de':'German', 'ukr':'Ukrainian and Ruthenian', 'jew':'Yiddish and Hebrew'}


def render(text):
    calibration = pd.read_csv(OUT/'town_calibration.csv')
    population = pd.read_csv(OUT/'town_population.csv')
    identity = pd.read_csv(OUT/'identity_trial.csv')
    gaps = calibration.change_pp.abs()
    sizes = identity.groupby('area').records.sum()

    def replace(pattern, value):
        nonlocal text
        text, count = re.subn(pattern, value, text, flags=re.M)
        if count != 1:
            raise ValueError(f'Expected one report match for {pattern}, found {count}')

    replace(r'average absolute difference in Polish share is [\d.]+ percentage\npoints, with a median of [\d.]+\.',
            f'average absolute difference in Polish share is {gaps.mean():.2f} percentage\n'
            f'points, with a median of {gaps.median():.2f}.')
    replace(r'cover [\d,]+ matched towns and [\d,]+ other records in the same \d+ districts',
            f'cover {sizes.urban:,} matched towns and {sizes.rural:,} other records in the same {len(gaps)} districts')
    for group, label in LANGUAGES.items():
        def errors(frame, methods):
            return frame[[m+'_'+group for m in methods]].sub(frame['observed_'+group], axis=0).abs().round(6).dropna()

        original, revised = errors(calibration, ['original','revised']).T.values
        better = (revised < original).sum()
        replace(r'^\| '+label+r' \| .*? \| \d+ of \d+ \|$',
                f'| {label} | {original.mean():.2f} | {revised.mean():.2f} | {better} of {len(original)} |')
        means = errors(population, ['original','revised','population','trial']).mean()
        replace(r'^\| '+label+r' (?:\| [\d.]+ ){4}\|$',
                f'| {label} | ' + ' | '.join(f'{v:.3f}' for v in means) + ' |')

    for area, label in [('urban','Matched towns'),('rural','Remaining records')]:
        rows = identity[identity.area.eq(area)]
        improved = (rows.trial_gap_pp < rows.original_gap_pp).sum()
        replace(r'^\| '+label+r' \|.*$',
                f'| {label} | {rows.original_gap_pp.mean():.2f} | {rows.trial_gap_pp.mean():.2f} | '
                f'{improved} of {len(rows)} | {rows.changed_leaders.sum()} |')
    return text


if __name__ == '__main__':
    GUIDE.write_text(render(GUIDE.read_text()))
