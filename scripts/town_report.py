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
    by_district = calibration.set_index('powiat')
    for district in ('Horochowski','Krzemieniecki','Lubomelski','Rówieński'):
        gap = by_district.loc[district.upper(),'change_pp']
        replace(district+r' \([+-][\d.]+\)', f'{district} ({gap:+.2f})')
    town = by_district.loc['KOBRYŃSKI']
    trial = population.set_index('powiat').loc['KOBRYŃSKI']
    replace(r'The original prediction is .*? and the trial gives\n.*? people to Kobryń',
            f'The original prediction is {town.original_jew:.2f}% and the trial gives\n'
            f'{town.revised_jew:.2f}%. The model assigns {town.mapped_town_pop:,.0f} people to Kobryń')
    replace(r'In Kobryń the original mapped urban population was .*? published\. Correcting .*? published\.',
            f'In Kobryń the original mapped urban population was {trial.original_population:,.0f} against '
            f'{trial.town_population:,.0f} published. Correcting population and Polish gave '
            f'{trial.population_jew:.2f}% Yiddish and Hebrew. The proxy gave {trial.trial_jew:.2f}% '
            f'against {trial.observed_jew:.2f}% published.')
    local = identity[identity.powiat.eq('KOBRYŃSKI')].set_index('area')
    urban, rural = local.loc['urban'], local.loc['rural']
    replace(r'In Kobryński, .*? against the district model.s [\d,]+\.',
            f'In Kobryński, the urban gap changes from {urban.original_gap_pp:.2f} to '
            f'{urban.trial_gap_pp:.2f} points and the rural gap from {rural.original_gap_pp:.2f} '
            f'to {rural.trial_gap_pp:.2f}. The mapped town population remains {urban.mapped:,.1f} '
            f"against the district model's {urban.model:,.0f}.")
    return text


if __name__ == '__main__':
    GUIDE.write_text(render(GUIDE.read_text()))
