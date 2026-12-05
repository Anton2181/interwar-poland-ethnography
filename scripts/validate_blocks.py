"""Group OCR rows into r/m/k blocks and repair them with the tables' arithmetic.

Constraints used:
  * within a row:   column 0 (total) = sum of the other columns
  * within a block: r = m + k for every column
A cell that breaks exactly one failing row and one failing column is solved
from both directions; the fix is accepted only if both estimates agree.
"""
import re

def parse(cell):
    if cell in ('-', '—'):
        return 0
    if cell is None or cell == '' or not re.fullmatch(r'\d+', cell):
        return None
    return int(cell)

def row_ok(row):
    return None not in row and row[0] == sum(row[1:])

def solve_block(rows):
    """rows: [r, m, k] lists of ints/None (same length). Returns (rows, fixes, ok)."""
    rows = [list(r) for r in rows]
    n = len(rows[0])
    fixes = []
    for _ in range(6):
        changed = False
        # fill single unknowns by row sums
        for i, row in enumerate(rows):
            miss = [j for j, v in enumerate(row) if v is None]
            if len(miss) == 1:
                j = miss[0]
                v = row[0] - sum(x for x in row[1:] if x is not None) if j else sum(row[1:])
                if v >= 0:
                    row[j] = v; fixes.append((i, j, None, v, 'rowsum')); changed = True
        # fill single unknowns by r = m + k
        for j in range(n):
            col = [rows[0][j], rows[1][j], rows[2][j]]
            if col.count(None) == 1:
                if col[0] is None: v, i = col[1] + col[2], 0
                elif col[1] is None: v, i = col[0] - col[2], 1
                else: v, i = col[0] - col[1], 2
                if v >= 0:
                    rows[i][j] = v; fixes.append((i, j, None, v, 'r=m+k')); changed = True
        # single wrong cell at the crossing of a failing row and failing column
        if all(None not in r for r in rows):
            bad_rows = [i for i in range(3) if not row_ok(rows[i])]
            bad_cols = [j for j in range(n) if rows[0][j] != rows[1][j] + rows[2][j]]
            for i in bad_rows:
                cands = []
                for j in bad_cols:
                    # value implied by the column constraint
                    if i == 0: vc = rows[1][j] + rows[2][j]
                    elif i == 1: vc = rows[0][j] - rows[2][j]
                    else: vc = rows[0][j] - rows[1][j]
                    # value implied by the row constraint
                    row = rows[i]
                    vr = sum(row[1:]) if j == 0 else row[0] - (sum(row[1:]) - row[j])
                    if vc == vr and vc >= 0:
                        cands.append((j, vc))
                if len(cands) == 1:
                    j, v = cands[0]
                    fixes.append((i, j, rows[i][j], v, 'cross')); rows[i][j] = v; changed = True
        if not changed:
            break
    ok = all(None not in r for r in rows) and all(row_ok(r) for r in rows) and \
         all(rows[0][j] == rows[1][j] + rows[2][j] for j in range(n))
    return rows, fixes, ok

AREA = [('Miast', 'urban'), ('Wie', 'rural'), ('Villes', 'urban')]

def classify_label(label):
    t = label.strip()
    t = re.sub(r'[.\s„"\'*!|,:;]+[rtTY]?\s*$', '', t)
    t = re.sub(r'[\s.„"\'*!|,:;]+$', '', t)
    for key, area in AREA:
        if t.startswith(key) or re.match(r'^[NM]h?[ai]a?st', t):
            return 'area', 'urban' if 'Wie' not in t else 'rural'
    if t.startswith('Wie') or t.startswith('Wieś'):
        return 'area', 'rural'
    return 'name', t

def is_label_row(row):
    """A row whose label holds a word (powiat name, 'Miasta', 'Wieś'), not
    only a marker letter."""
    return bool(re.search(r'[A-Za-zĄĆĘŁŃÓŚŹŻąćęłńóśźż]{3,}', row.get('label') or ''))

def blocks_from_rows(rows):
    """Group rows into r/m/k triples using the OCR'd marker letters.

    Line segmentation sometimes loses one row of a block (usually m); a block
    of two rows (r + k or r + m) is then kept with the missing row as blanks,
    which solve_block fills from r = m + k (the row sums still check r and k).
    'idx' gives the rows used (None for the missing one)."""
    out, i = [], 0
    current_name = None
    n = len(rows)
    mk = lambda k: rows[k].get('marker') if k < n else None
    while i < n - 1:
        row = rows[i]
        has_num = any(re.fullmatch(r'\d+', c or '') for c in row['cells'])
        m1, m2 = mk(i + 1), mk(i + 2)
        # the 'r' marker is often lost (read as nothing, 'T', 't'); a numeric
        # row followed by m and k rows starts a block too
        start = row.get('marker') == 'r' or (has_num and (
            (m1 == 'm' and m2 == 'k') or
            (is_label_row(row) and m1 in ('m', '') and m2 == 'k') or
            (is_label_row(row) and m1 in ('m', 'k') and m2 not in ('m', 'k'))))
        if not start:
            i += 1; continue
        if m1 in ('m', '') and m2 in ('k', '') and not (m1 == '' and m2 == '' and is_label_row(rows[i + 1])):
            idx = [i, i + 1, i + 2]
        elif m1 == 'k':
            idx = [i, None, i + 1]
        elif m1 == 'm' and m2 not in ('k', ''):
            idx = [i, i + 1, None]
        else:
            i += 1; continue
        kind, val = classify_label(row['label'])
        if kind == 'name':
            current_name = val; area = 'total'
        else:
            area = val
        w = len(row['cells'])
        trip = [rows[k]['cells'] if k is not None else [''] * w for k in idx]
        out.append({'name': current_name, 'area': area, 'y': row['y'], 'raw': trip, 'idx': idx})
        i = max(k for k in idx if k is not None) + 1
    return out
