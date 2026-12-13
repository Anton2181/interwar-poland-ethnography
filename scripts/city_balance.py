"""Reconcile city-only returns at the export's precision of one tenth."""
import numpy as np
import pandas as pd


def balance(values, target):
    """Cap overallocated groups proportionally, then preserve exact column totals."""
    units = np.rint(values * 10).astype(int)
    limits = np.rint(target * 10).astype(int)
    for k in np.flatnonzero(units.sum(axis=0) > limits):
        shares = units[:, k] * limits[k] / units[:, k].sum()
        floor = np.floor(shares).astype(int)
        order = np.argsort(floor - shares, kind='stable')
        floor[order[:limits[k] - floor.sum()]] += 1
        units[:, k] = floor
    return units / 10, (limits - units.sum(axis=0)) / 10


def add_city_balances(loc, boundaries, returns, cols, target):
    rows = []
    cities = returns.loc[returns.status.eq('city only'), 'powiat']
    for city in sorted(set(cities) & set(loc.powiat34)):
        subset = loc.powiat34.eq(city)
        if loc.loc[subset, 'quality'].isin(['city centre','gmina seat']).any():
            continue
        have = loc.loc[subset, cols['best']].to_numpy()
        gap = target(city, 'best').sum() - have.sum()
        if gap <= .05 * have.size:
            continue  # gap can be explained by rounding the exported cells
        polygon = boundaries.loc[boundaries.powiat34.eq(city), 'geometry'].union_all()
        point = polygon.representative_point()
        row = dict(vol='(city balance)', powiat34=city,
                   voiv34=loc.loc[subset,'voiv34'].iloc[0], quality='city remainder',
                   name=city.removesuffix(' (MIASTO)').title() + ' · city remainder',
                   kind='city aggregate', x=point.x, y=point.y)
        for scenario, fields in cols.items():
            adjusted, rest = balance(loc.loc[subset, fields].to_numpy(), target(city, scenario))
            loc.loc[subset, fields] = adjusted
            row.update(zip(fields, rest))
        rows.append(row)
    return pd.concat([loc, pd.DataFrame(rows)], ignore_index=True)
