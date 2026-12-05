"""Fetch the 1897 Russian census mother-tongue tables per uezd (district) from
Demoscope Weekly's census annex, for the governorates that became interwar
north-eastern Poland: Vilna, Grodno, Minsk, Volhynia.

Each district has three rows on the site (total, its town, the district
without its town).  Pages are saved raw (cp1251 HTML) to
data/raw/external/demoscope1897/ and parsed by parse_demoscope1897.py.

Usage: python fetch_demoscope1897.py
"""
import os, re, time, urllib.request

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
URL = 'https://www.demoscope.ru/weekly/ssp/rus_lan_97_uezd_eng.php?reg={}'
# option-list id ranges of the governorates (first id = governorate total)
RANGES = {'Vilna': range(87, 113), 'Volhynia': range(229, 268), 'Grodno': range(344, 390),
          'Minsk': range(757, 789)}

def main():
    out = os.path.join(ROOT, 'data', 'raw', 'external', 'demoscope1897')
    os.makedirs(out, exist_ok=True)
    for gov, ids in RANGES.items():
        for i in ids:
            f = os.path.join(out, f'reg{i:04d}.html')
            if os.path.exists(f) and os.path.getsize(f) > 10000:
                continue
            for attempt in range(12):
                try:
                    req = urllib.request.Request(URL.format(i), headers={'User-Agent': 'Mozilla/5.0 (research)'})
                    data = urllib.request.urlopen(req, timeout=60).read()
                    open(f, 'wb').write(data)
                    break
                except Exception as e:
                    print(f'{gov} {i}: {e!r}, retry', flush=True)
                    time.sleep(120)                # the site resets bursts: back off
            time.sleep(8.0)
        print(f'{gov}: done', flush=True)
    with open(os.path.join(out, 'SOURCE.txt'), 'w') as fh:
        fh.write('Demoscope Weekly, "The First General Census of the Russian Empire of 1897. Breakdown of '
                 'population by mother tongue and districts in 50 Governorates of the European Russia", '
                 f'{URL.format("<id>")}; compiled from Pervaya vseobshchaya perepis naseleniya Rossiiskoi '
                 'Imperii 1897 g., table XIII.  Fetched by scripts/fetch_demoscope1897.py.\n')

if __name__ == '__main__':
    main()
