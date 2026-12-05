"""Parse the Demoscope 1897 mother-tongue pages (fetch_demoscope1897.py) into
a long table: unit, unit type (governorate / district total / town /
district without town), language, males, females, both sexes.

The page's table HTML is malformed (rows are not closed), so cells are read
as one stream: a label followed by numeric-or-empty cells up to the next
label; the last three of those are males, females, both sexes.  A label
with no numbers is a group heading ("Russian" before "Great Russian").
Check: the language rows (excluding group subtotals) sum to TOTAL.

Usage: python parse_demoscope1897.py
Output: data/processed/census1897_language_uezd.csv
"""
import glob, os, re
import pandas as pd

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))

def cells(table_html):
    out = []
    for c in re.findall(r'<t[dh][^>]*>(.*?)(?=<t[dh]|</tr|</table)', table_html, re.S | re.I):
        t = re.sub(r'<[^>]+>', '', c).replace('&nbsp;', ' ')
        out.append(re.sub(r'\s+', ' ', t).strip())
    return out

def is_num(s):
    return s == '' or re.fullmatch(r'[\d ]+', s) is not None

def parse_page(path):
    h = open(path, encoding='cp1251', errors='replace').read()
    sel = re.search(r'<option[^>]*selected[^>]*>([^<]*)', h, re.I)
    title = sel.group(1).strip(' -') if sel else None
    tabs = [t for t in re.findall(r'<table.*?</table>', h, re.S | re.I) if 'Belarusian' in t and 'TOTAL' in t]
    if not tabs:
        return title, []
    cs = cells(tabs[-1])
    i = cs.index('TOTAL') if 'TOTAL' in cs else 0
    recs, group = [], None
    while i < len(cs):
        lab = cs[i]
        j = i + 1
        nums = []
        while j < len(cs) and is_num(cs[j]):
            nums.append(cs[j]); j += 1
        if is_num(lab):
            i = j; continue
        if len(nums) < 3:
            group = lab                        # heading of a language group
        else:
            m, f, b = [int(x.replace(' ', '')) if x else 0 for x in nums[-3:]]
            name = f'{group} subtotal' if lab == 'Total' else lab
            recs.append({'language': name, 'group': group, 'males': m, 'females': f, 'both': b})
        i = j
    return title, recs

def unit_type(title):
    t = title.lower()
    if 'governorate' in t and 'urban population' in t:
        return 'governorate_towns'
    if 'governorate' in t and 'without urban' in t:
        return 'governorate_rural'
    if 'governorate' in t:
        return 'governorate'
    if 'without urban' in t:
        return 'district_rural'
    if 'total population' in t:
        return 'district'
    return 'town'

def main():
    rows, bad = [], []
    for f in sorted(glob.glob(os.path.join(ROOT, 'data', 'raw', 'external', 'demoscope1897', 'reg*.html'))):
        title, recs = parse_page(f)
        if not recs:
            bad.append((f, title)); continue
        reg = int(re.search(r'reg(\d+)', f).group(1))
        tot = next(r['both'] for r in recs if r['language'] == 'TOTAL')
        s = sum(r['both'] for r in recs if r['language'] != 'TOTAL' and not r['language'].endswith('subtotal'))
        for r in recs:
            rows.append({'reg': reg, 'unit': title, 'unit_type': unit_type(title), 'check_ok': s == tot, **r})
    df = pd.DataFrame(rows)
    out = os.path.join(ROOT, 'data', 'processed', 'census1897_language_uezd.csv')
    df.to_csv(out, index=False)
    u = df.drop_duplicates('reg')
    print(f'{u.shape[0]} units parsed, {int(u.check_ok.sum())} with languages summing to TOTAL; unparsed: {bad}')

if __name__ == '__main__':
    main()
