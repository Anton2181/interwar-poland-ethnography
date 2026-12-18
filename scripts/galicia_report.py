"""Refresh the Galicia community comparison tables from the research CSVs."""
from pathlib import Path
import re
import pandas as pd

OUT = Path(__file__).resolve().parents[1]/'research/galicia1939'
GUIDE = OUT/'README.md'


def render(text):
    def table(label, *values):
        nonlocal text
        line = '| ' + ' | '.join(map(str, (label, *values))) + ' |'
        text, count = re.subn(r'^\| ' + re.escape(label) + r' \|.*$', line, text, flags=re.M)
        if count != 1:
            raise ValueError(f'Expected one report row for {label}, found {count}')

    trial = pd.read_csv(OUT/'identity_comparison.csv').set_index(['sample','group','include_latyn'])
    for sample, label in [('all','All'),('strict','Stricter'),('strict_exact','Stricter with exact location match')]:
        values = [trial.loc[(sample,g,False), :] for g in ('jew','pl','ukr')]
        table(label, int(values[0].records),
              *(f'{r.original_gap_pp:.2f} → {r.trial_gap_pp:.2f}' for r in values))

    scores = pd.concat([pd.read_csv(OUT/f'{kind}_comparison.csv')
                        for kind in ('scenario','estate')]).set_index(['sample','scenario','group'])
    def gaps(sample, scenario):
        return [f'{scores.loc[(sample,scenario,g), "outside_pp"]:.2f}' for g in ('pl','ukr','jew')]

    labels = {'literal':'Census baseline','polish_max':'Polish maximum','best':'Central',
              'minority_max':'Minority maximum','best_split_low':'Low Ukrainian split',
              'best_split_high':'High Ukrainian split'}
    for scenario, label in labels.items():
        table(label, *gaps('all',scenario))
    for sample, label in [('all','Original pairs'),('estate','Village and estate pairs'),('expanded','Expanded')]:
        table(label, *gaps(sample,'best'))
    def replace(pattern, value):
        nonlocal text
        text, count = re.subn(pattern, value, text)
        if count != 1:
            raise ValueError(f'Expected one report figure for {pattern}, found {count}')

    rows = pd.read_csv(OUT/'coverage.csv')
    coverage = pd.read_csv(OUT/'coverage_summary.csv').query("scope=='all'").set_index('matched')
    yes, no = coverage.loc[True], coverage.loc[False]
    estate = pd.read_csv(OUT/'estate_pairs.csv')
    combined = yes.population + estate.pop_total.sum()
    pairs = int(yes.communities)
    signed = [scores.loc[('all','best',g),'signed_outside_pp'] for g in ('pl','ukr')]
    alt = trial.loc[('all','pl',True), :]
    replace(r'The [\d,]+ pairs cover Brzozowski', f'The {int(alt.records):,} pairs cover Brzozowski')
    replace(r'all-community gap to [\d.]+ → [\d.]+ points',
            f'all-community gap to {alt.original_gap_pp:.3f} → {alt.trial_gap_pp:.3f} points')
    replace(r'It includes [\d,]+ candidate pairs in \d+ districts, of which \d+ are towns',
            f'It includes {pairs:,} candidate pairs in {scores.loc[("all","best","pl"),"districts"]} districts, '
            f'of which {scores.loc[("town","best","pl"),"communities"]} are towns')
    replace(r'stricter sample has [\d,]+ records, including [\d,]+ with exact location matches',
            f'stricter sample has {scores.loc[("strict","best","pl"),"communities"]:,} records, '
            f'including {scores.loc[("strict_exact","best","pl"),"communities"]:,} with exact location matches')
    replace(r'signed gaps are .*? for Ukrainian\.',
            f'signed gaps are {signed[0]:+.2f} for Polish and {signed[1]:+.2f} for Ukrainian.'.replace('-', '−'))
    strict = gaps('strict','best')
    high = gaps('strict','minority_max')
    replace(r'On the stricter sample its mean absolute gaps are .*? for minority maximum\.',
            f'On the stricter sample its mean absolute gaps are {strict[0]} and {strict[1]}, '
            f'versus {high[0]} and {high[1]} for minority maximum.')
    replace(r'The original [\d,]+ pairs cover .*? community rows\.',
            f'The original {pairs:,} pairs cover {yes.population:,.0f} people, or {yes.population_pct:.2f}% '
            f'of the population in the {len(rows):,} community rows.')
    replace(r'(?:The matched communities have|The Ukrainian share in the 1939 source is) .*?\. These population-weighted',
            f'The Ukrainian share in the 1939 source is {yes.ukr_pct:.2f}% among matched communities '
            f'and {no.ukr_pct:.2f}% among unmatched ones. The corresponding Polish shares are '
            f'{yes.pl_pct:.2f}% and {no.pl_pct:.2f}%. These population-weighted')
    replace(r'Of [\d,]+ cases with multiple mapped records .*? districts\.',
            f'Of {rows.reason.eq("multiple mapped records").sum():,} cases with multiple mapped records sharing '
            f'a name, {len(estate):,} qualify for a separate aggregation across {estate.powiat.nunique()} districts.')
    replace(r'The expanded [\d,]+ communities cover .*? additions are rural\.',
            f'The expanded {pairs+len(estate):,} communities cover {combined:,.0f} people, or '
            f'{100*combined/rows.pop_total.sum():.2f}% of the community population. All {len(estate):,} additions are rural.')
    expanded = gaps('expanded','minority_max')
    replace(r'Minority maximum still has smaller mean gaps for Polish .*?\)\.',
            f'Minority maximum still has smaller mean gaps for Polish ({expanded[0]}) and Ukrainian ({expanded[1]}).')
    rural = pd.read_csv(OUT/'rural_selection.csv')
    for sample, label in [('all','All'), ('unmarked','Unmarked')]:
        paired = rural[rural['sample'].eq(sample)]
        table(label+' rural links in paired districts', len(paired), f'{paired.index_only.sum():,}',
              f'{paired.compared.sum():,}', *(f'{paired[c].mean():+.2f}' for c in
              ['pl_pct_gap_pp','ukr_pct_gap_pp','latyn_pct_gap_pp','change_31_39_pct_gap_pp']))
    weighted = pd.read_csv(OUT/'rural_weights.csv').set_index(['method','group','scenario'])
    for method, label in [('pop31','Paired population'), ('district','District population'),
                          ('district_size','District and size')]:
        pop = weighted.loc[(method,'pl','best'),'population']
        table(label, f'{pop:,.0f}', *(f'{weighted.loc[(method,g,s), "outside_pp"]:.2f}'
              for g in ('pl','ukr') for s in ('best','minority_max')))
    return text


if __name__ == '__main__':
    GUIDE.write_text(render(GUIDE.read_text()))
