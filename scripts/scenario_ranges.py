"""Aggregate within each scenario before taking the range."""
import pandas as pd

ESTIMATES = ['polish_max', 'best', 'minority_max', 'best_split_low', 'best_split_high']
ALL = ['literal', *ESTIMATES]


def national_totals(districts):
    # The archived v0 export predates both split variants.
    estimates = ESTIMATES if any(k in districts for k in ESTIMATES[3:]) else ESTIMATES[:3]
    totals = districts.groupby('group')[['literal', *estimates]].sum()
    totals['low'] = totals[estimates].min(axis=1)
    totals['high'] = totals[estimates].max(axis=1)
    return totals


def panel_counts(localities, groups):
    """Settlement panels include the literal baseline by design."""
    return pd.DataFrame({
        sc: localities[[f'{sc}_{group}' for group in groups]].sum(axis=1)
        for sc in ALL
    })
