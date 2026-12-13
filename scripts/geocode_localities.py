"""Geocode the 1921 gazetteer localities against GeoNames.

Names are compared through a phonetic key shared by Polish spelling and
Belarusian/Ukrainian/Russian Cyrillic (sz/ш -> s, cz/ч -> c, ch/х -> h, w/в -> v,
y/ы/и/і -> i, ...; vowels a/o merged because Belarusian writes unstressed o
as a: Chotynicze ~ Хатынічы).  Candidates are restricted to populated places
inside the powiats the 1921 powiat overlaps (1934 boundaries, plus a buffer).
Ambiguous matches are resolved by distance to the median position of the
gmina's confident matches.

Usage: python geocode_localities.py <volume_tag>
Output: data/processed/skorowidz1921/<tag>_geocoded.csv (+ match quality)
"""
import os, re, sys, unicodedata
import numpy as np, pandas as pd, geopandas as gpd
from rapidfuzz import fuzz, process
from shapely.geometry import Point

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
GN_COLS = ['geonameid', 'name', 'asciiname', 'alternatenames', 'lat', 'lon', 'fclass', 'fcode', 'cc', 'cc2',
           'admin1', 'admin2', 'admin3', 'admin4', 'population', 'elevation', 'dem', 'tz', 'moddate']

# 1921 powiats of the volume -> 1934 powiats (district dataset names) they overlap
POWIATS_1921 = {
    'poleskie_test': None,
    'poleskie': {
        'Brześć': ['BRZESKI (BRZEŚĆ N.BUG.)'], 'Drohiczyn': ['DROHICKI'],
        'Kamień Koszyrski': ['KOSZYRSKI'], 'Kobryń': ['KOBRYŃSKI'], 'Kossów': ['IWACEWICKI', 'PRUŻAŃSKI'],
        'Łuniniec': ['ŁUNINIECKI', 'STOLIŃSKI'], 'Pińsk': ['PIŃSKI', 'STOLIŃSKI'], 'Prużana': ['PRUŻAŃSKI'],
        'Sarny': ['SARNEŃSKI', 'STOLIŃSKI'],
    },
    # 1921 powiats abolished by 1934: Bohorodczany (1932: Stanisławów, Nadwórna),
    # Peczeniżyn (1925: Kołomyja), Skole (1932: Stryj); Husiatyn = Kopyczyńce (seat moved 1925);
    # Turka (in this voivodeship in 1921, moved to Lwów voivodeship 1931)
    'stanislawowskie': {
        'Bohorodczany': ['STANISŁAWOWSKI', 'NADWÓRNIAŃSKI', 'KAŁUSKI'], 'Dolina': ['DOLIŃSKI', 'STRYJSKI'],
        'Horodenka': ['HORODEŃSKI'], 'Kałusz': ['KAŁUSKI'], 'Kołomyja': ['KOŁOMYJSKI'],
        'Kosów': ['KOSOWSKI (KOSÓW HUCULSKI)'], 'Nadwórna': ['NADWÓRNIAŃSKI'], 'Peczeniżyn': ['KOŁOMYJSKI'],
        'Rohatyn': ['ROHATYŃSKI'], 'Śniatyn': ['ŚNIATYŃSKI'], 'Stanisławów': ['STANISŁAWOWSKI'],
        'Stryj': ['STRYJSKI'], 'Skole': ['STRYJSKI'], 'Tłumacz': ['TŁUMACKI'], 'Żydaczów': ['ŻYDACZOWSKI'],
        'Turka': ['TURCZAŃSKI'],
    },
    # Bircza (abolished 1931: Przemyśl, Dobromil), Staremiasto / Stary Sambor
    # (1931: Sambor, Turka), Cieszanów (= Lubaczów, seat moved), Lisko = Lesko,
    # Strzyżów (abolished 1932: its neighbours Rzeszów, Krosno, Ropczyce, Jasło)
    'lwowskie': {
        'Bóbrka': ['BÓBRECKI'], 'Bircza': ['PRZEMYSKI', 'DOBROMILSKI', 'LESKI'], 'Brzozów': ['BRZOZOWSKI'],
        'Cieszanów': ['LUBACZOWSKI'], 'Lubaczów': ['LUBACZOWSKI'], 'Dobromil': ['DOBROMILSKI'],
        'Drohobycz': ['DROHOBYCKI'], 'Gródek': ['GRÓDECKI'], 'Jarosław': ['JAROSŁAWSKI'],
        'Jaworów': ['JAWOROWSKI'], 'Kolbuszowa': ['KOLBUSZOWSKI'], 'Krosno': ['KROŚNIEŃSKI'],
        'Lesko': ['LESKI'], 'Lisko': ['LESKI'], 'Lwów': ['LWOWSKI', 'LWÓW (MIASTO)'], 'Łańcut': ['ŁAŃCUCKI'],
        'Mościska': ['MOŚCISKI'], 'Nisko': ['NIŻAŃSKI'], 'Przemyśl': ['PRZEMYSKI'], 'Przeworsk': ['PRZEWORSKI'],
        'Rawa': ['RAWSKI (RAWA RUSKA)'], 'Rudki': ['RUDECKI'], 'Rzeszów': ['RZESZOWSKI'], 'Sambor': ['SAMBORSKI'],
        'Sanok': ['SANOCKI'], 'Sokal': ['SOKALSKI'], 'Staremiasto': ['SAMBORSKI', 'TURCZAŃSKI'],
        'Stary Sambor': ['SAMBORSKI', 'TURCZAŃSKI'], 'Tarnobrzeg': ['TARNOBRZESKI'], 'Turka': ['TURCZAŃSKI'],
        'Żółkiew': ['ŻÓŁKIEWSKI'], 'Mielec': ['MIELECKI'], 'Ropczyce': ['ROPCZYCKI'],
        'Strzyżów': ['RZESZOWSKI', 'KROŚNIEŃSKI', 'ROPCZYCKI', 'JASIELSKI'],
    },
    'tarnopolskie': {
        'Borszczów': ['BORSZCZOWSKI'], 'Brody': ['BRODZKI'], 'Brzeżany': ['BRZEŻAŃSKI'], 'Buczacz': ['BUCZACKI'],
        'Czortków': ['CZORTKOWSKI'], 'Husiatyn': ['KOPYCZYNIECKI'], 'Kopyczyńce': ['KOPYCZYNIECKI'],
        'Kamionka': ['KAMIONECKI'], 'Podhajce': ['PODHAJECKI'], 'Przemyślany': ['PRZEMYŚLAŃSKI'],
        'Radziechów': ['RADZIECHOWSKI'], 'Skałat': ['SKAŁACKI'], 'Tarnopol': ['TARNOPOLSKI'],
        'Trembowla': ['TREMBOWELSKI'], 'Zaleszczyki': ['ZALESZCZYCKI'], 'Zbaraż': ['ZBARASKI'],
        'Zborów': ['ZBOROWSKI'], 'Złoczów': ['ZŁOCZOWSKI'],
    },
    # Ostróg (abolished 1925: Zdołbunów), Równe (1925: also Kostopol, Zdołbunów)
    'wolynskie': {
        'Dubno': ['DUBIEŃSKI', 'ZDOŁBUNOWSKI'], 'Horochów': ['HOROCHOWSKI'], 'Kowel': ['KOWELSKI'],
        'Krzemieniec': ['KRZEMIENIECKI'], 'Luboml': ['LUBOMELSKI'], 'Łuck': ['ŁUCKI'],
        'Ostróg': ['ZDOŁBUNOWSKI', 'RÓWIEŃSKI', 'DUBIEŃSKI'], 'Równe': ['RÓWIEŃSKI', 'KOSTOPOLSKI', 'ZDOŁBUNOWSKI'],
        'Włodzimierz': ['WŁODZIMIERSKI'], 'Sarny': ['SARNEŃSKI', 'KOSTOPOLSKI'], 'Kostopol': ['KOSTOPOLSKI'],
        'Zdołbunów': ['ZDOŁBUNOWSKI'],
    },
    # Lida (1929: also Szczuczyn)
    'nowogrodzkie': {
        'Baranowicze': ['BARANOWICKI'], 'Lida': ['LIDZKI', 'SZCZUCZYŃSKI (WOJ. NOWOGRÓDZKIE)'],
        'Nieśwież': ['NIEŚWIESKI'], 'Nowogródek': ['NOWOGRÓDZKI'], 'Słonim': ['SŁONIMSKI'],
        'Stołpce': ['STOŁPECKI'], 'Wołożyn': ['WOŁOŻYŃSKI'], 'Szczuczyn': ['SZCZUCZYŃSKI (WOJ. NOWOGRÓDZKIE)'],
    },
    # Duniłowicze (1926: Postawy), Wilejka (1927: also Mołodeczno)
    'wilenskie': {
        'Brasław': ['BRASŁAWSKI'], 'Duniłowicze': ['POSTAWSKI', 'DZIŚNIEŃSKI'], 'Dzisna': ['DZIŚNIEŃSKI'],
        'Wilejka': ['WILEJSKI', 'MOŁODECZAŃSKI'],
    },
    # Kolno (abolished 1932: Łomża, Szczuczyn, Ostrołęka), Sejny (1925: Suwałki, Augustów),
    # Białowieża (the forest powiat of 1921, later Bielsk and Prużany)
    'bialostockie': {
        'Augustów': ['AUGUSTOWSKI'], 'Białystok': ['BIAŁOSTOCKI', 'BIAŁYSTOK (MIASTO)'],
        'Bielsk': ['BIELSKI (BIELSK PODLASKI)'], 'Grodno': ['GRODZIEŃSKI'],
        'Kolno': ['ŁOMŻYŃSKI', 'SZCZUCZYŃSKI (WOJ. BIAŁOSTOCKIE)', 'OSTROŁĘCKI'], 'Łomża': ['ŁOMŻYŃSKI'],
        'Ostrów': ['OSTROWSKI (OSTRÓW MAZOWIECKA)'], 'Ostrołęka': ['OSTROŁĘCKI'],
        'Sejny': ['SUWALSKI', 'AUGUSTOWSKI'], 'Sokółka': ['SOKÓLSKI'], 'Suwałki': ['SUWALSKI'],
        'Szczuczyn': ['SZCZUCZYŃSKI (WOJ. BIAŁOSTOCKIE)'], 'Wołkowysk': ['WOŁKOWYSKI'],
        'Wysokie Mazowieckie': ['WYSOKOMAZOWIECKI'], 'Białowieża': ['BIELSKI (BIELSK PODLASKI)', 'PRUŻAŃSKI'],
    },
    # Konstantynów (abolished 1932: Biała and Siedlce), Nowo-Aleksandria = Puławy
    'lubelskie': {
        'Biała': ['BIALSKI (BIAŁA PODLASKA)'], 'Biłgoraj': ['BIŁGORAJSKI'], 'Chełm': ['CHEŁMSKI'],
        'Garwolin': ['GARWOLIŃSKI'], 'Hrubieszów': ['HRUBIESZOWSKI'], 'Janów': ['JANOWSKI'],
        'Konstantynów': ['BIALSKI (BIAŁA PODLASKA)', 'SIEDLECKI'], 'Krasnystaw': ['KRASNOSTAWSKI'],
        'Lubartów': ['LUBARTOWSKI'], 'Lublin': ['LUBELSKI', 'LUBLIN (MIASTO)'], 'Łuków': ['ŁUKOWSKI'],
        'Nowo-Aleksandria': ['PUŁAWSKI'], 'Puławy': ['PUŁAWSKI'], 'Radzyń': ['RADZYŃSKI'],
        'Siedlce': ['SIEDLECKI'], 'Sokołów': ['SOKOŁOWSKI'], 'Węgrów': ['WĘGROWSKI'],
        'Tomaszów': ['TOMASZOWSKI'], 'Włodawa': ['WŁODAWSKI'], 'Zamość': ['ZAMOJSKI'],
    },
    # Grybów (abolished 1932: Gorlice, Nowy Sącz), Oświęcim (1932: Biała, Chrzanów,
    # Wadowice), Pilzno (1932: Ropczyce, Jasło, Tarnów), Podgórze and Wieliczka (1932:
    # Kraków, Bochnia, Myślenice); Mielec and Ropczyce were in Lwów voivodeship in 1921;
    # Spisz (the Polish Spisz and Orawa, joined to Nowy Targ in 1925)
    'krakowskie': {
        'Biała': ['BIALSKI (BIAŁA KRAKOWSKA)'], 'Bochnia': ['BOCHEŃSKI'], 'Brzesko': ['BRZESKI (BRZESKO)'],
        'Chrzanów': ['CHRZANOWSKI'], 'Dąbrowa': ['DĄBROWSKI'], 'Gorlice': ['GORLICKI'],
        'Grybów': ['GORLICKI', 'NOWOSĄDECKI'], 'Jasło': ['JASIELSKI'], 'Kraków': ['KRAKOWSKI', 'KRAKÓW (MIASTO)'],
        'Limanowa': ['LIMANOWSKI'], 'Mielec': ['MIELECKI'], 'Myślenice': ['MYŚLENICKI'],
        'Nowy Sącz': ['NOWOSĄDECKI'], 'Nowy Targ': ['NOWOTARSKI'], 'Spisz': ['NOWOTARSKI'],
        'Oświęcim': ['BIALSKI (BIAŁA KRAKOWSKA)', 'CHRZANOWSKI', 'WADOWICKI'],
        'Pilzno': ['ROPCZYCKI', 'JASIELSKI', 'TARNOWSKI'], 'Podgórze': ['KRAKOWSKI', 'KRAKÓW (MIASTO)'],
        'Ropczyce': ['ROPCZYCKI'], 'Tarnów': ['TARNOWSKI'], 'Wadowice': ['WADOWICKI'],
        'Wieliczka': ['KRAKOWSKI', 'BOCHEŃSKI', 'MYŚLENICKI'], 'Żywiec': ['ŻYWIECKI'], 'Cieszyn': ['CIESZYŃSKI'],
    },
    # Cieszyn Silesia (pages at the end of t. XII)
    'cieszynskie': {
        'Bielsko': ['BIELSKI (BIELSKO)', 'BIELSKO (MIASTO)'], 'Cieszyn': ['CIESZYŃSKI'],
    }}
# volume tag -> 1934 voivodeship, for the fallback mapping by name stem
VOIV_OF = {'poleskie': 'POLESKIE', 'stanislawowskie': 'STANISŁAWOWSKIE', 'lwowskie': 'LWOWSKIE',
           'tarnopolskie': 'TARNOPOLSKIE', 'wolynskie': 'WOŁYŃSKIE', 'nowogrodzkie': 'NOWOGRÓDZKIE',
           'wilenskie': 'ZIEMIA WILEŃSKA', 'bialostockie': 'BIAŁOSTOCKIE', 'lubelskie': 'LUBELSKIE',
           'krakowskie': 'KRAKOWSKIE', 'warszawskie': 'WARSZAWSKIE', 'lodzkie': 'ŁÓDZKIE',
           'kieleckie': 'KIELECKIE', 'poznanskie': 'POZNAŃSKIE', 'pomorskie': 'POMORSKIE',
           'cieszynskie': 'ŚLĄSKIE'}

CYR = {'а': 'a', 'б': 'b', 'в': 'v', 'г': 'h', 'ґ': 'g', 'д': 'd', 'е': 'e', 'ё': 'o', 'є': 'e', 'ж': 'z',
       'з': 'z', 'и': 'i', 'і': 'i', 'ї': 'i', 'й': 'i', 'к': 'k', 'л': 'l', 'м': 'm', 'н': 'n', 'о': 'o',
       'п': 'p', 'р': 'r', 'с': 's', 'т': 't', 'у': 'u', 'ў': 'v', 'ф': 'f', 'х': 'h', 'ц': 'c', 'ч': 'c',
       'ш': 's', 'щ': 'sc', 'ъ': '', 'ы': 'i', 'ь': '', 'э': 'e', 'ю': 'iu', 'я': 'ia', "'": '', '’': ''}

# size / age / position modifiers in Polish, Belarusian and Russian (Cyrillic
# and Latin transliteration) -> one token, moved to the end of the name
MODS = [('zzbig', r'wielk\w*|bol\W?sh\w*|vyalik\w*|velik\w*|больш\w*|вялік\w*|велик\w*'),
        ('zzsmall', r'mał\w*|mal(?:yy|yye|aya|oye|yya|aye|y|ya|e)|мал\w*'),
        ('zznew', r'now[aey]\w*|nov(?:yy|yye|aya|oye|yya|aye|y|ya|e|ыя)|нов\w*'),
        ('zzold', r'star[aey]\w*|star(?:yy|yye|aya|oye|yya|aye|y|ya)|стар\w*'),
        ('zzupper', r'górn\w*|verkhn\w*|vierkhn\w*|верхн\w*|вэрхн\w*'),
        ('zzlower', r'doln\w*|nizhn\w*|nizhni\w*|ніжн\w*|нижн\w*')]

def mods(s):
    s = s.lower()
    toks = []
    for tok, rx in MODS:
        if re.search(rf'(?<![\w])({rx})(?![\w])', s):
            toks.append(tok)
            s = re.sub(rf'(?<![\w])({rx})(?![\w])', ' ', s)
    return s, ' '.join(sorted(toks))

def ending(s):
    # -ów / -ava / -ovo / -ev / -iv -> one form (Domaczów ~ Damachava ~ Domachevo)
    return re.sub(r'(uv|ava|av|ava|eva|ev|iv|avo)\b', 'av', s)

def key_lat(s):
    """Latin transliteration of Belarusian / Russian / Ukrainian names
    (BGN or national systems: Damachava, Bol'shie Motykaly)."""
    s, t = mods(s)
    for a, b in (('shch', 'sc'), ('kh', 'h'), ('ch', 'c'), ('sh', 's'), ('zh', 'z'), ('ts', 'c'), ('dz', 'z'),
                 ('yy', 'i'), ('y', 'i'), ('w', 'v'), ('g', 'h'), ("'", ''), ('’', ''), ('j', 'i')):
        s = s.replace(a, b)
    return squash(ending(squash(s)) + ' ' + t)

def key_pl(s):
    s, t = mods(s)
    for a, b in (('szcz', 'sc'), ('sz', 's'), ('cz', 'c'), ('rz', 'z'), ('ch', 'h'), ('dż', 'z'), ('dz', 'z'),
                 ('ł', 'l'), ('ś', 's'), ('ć', 'c'), ('ź', 'z'), ('ż', 'z'), ('ń', 'n'), ('ó', 'u'),
                 ('ą', 'o'), ('ę', 'e'), ('w', 'v'), ('y', 'i'), ('j', 'i'), ('g', 'h')):
        s = s.replace(a, b)
    return squash(ending(squash(s)) + ' ' + t)

def key_cyr(s):
    s, t = mods(s)
    s = ''.join(CYR.get(c, c) for c in s)
    return squash(ending(squash(s)) + ' ' + t)

def squash(s):
    s = unicodedata.normalize('NFKD', s)
    s = ''.join(c for c in s if c.isalpha() or c == ' ')
    s = s.replace('o', 'a').replace('ia', 'a').replace('iu', 'u')
    s = re.sub(r'(.)\1+', r'\1', s)
    return re.sub(r'\s+', ' ', s).strip()

def is_cyr(s):
    return bool(re.search('[а-яіўїєґ]', s.lower()))

def is_polish_like(s):
    return bool(re.search('[łśćźżńóąę]|cz|sz|rz|ow|w', s.lower())) and not is_cyr(s)

def load_places(powiats_1934, buffer_km=12):
    g = gpd.read_file(os.path.join(ROOT, 'data', 'processed', 'powiats_1934.gpkg')).to_crs(3035)
    area = g[g.powiat.isin(powiats_1934)]
    if area.empty:
        raise ValueError(f'no 1934 powiats among {powiats_1934}')
    poly = area.geometry.union_all().buffer(buffer_km * 1000)
    frames = []
    for cc in ('BY', 'UA', 'PL', 'LT'):
        f = os.path.join(ROOT, 'data', 'raw', 'external', 'geonames', cc, f'{cc}.txt')
        d = pd.read_csv(f, sep='\t', names=GN_COLS, dtype=str, quoting=3, keep_default_na=False)
        d = d[d.fclass == 'P']
        frames.append(d)
    d = pd.concat(frames)
    d['lat'] = d.lat.astype(float); d['lon'] = d.lon.astype(float)
    pts = gpd.GeoDataFrame(d, geometry=gpd.points_from_xy(d.lon, d.lat), crs=4326).to_crs(3035)
    pts = pts[pts.within(poly)].copy()
    pts['x'], pts['y'] = pts.geometry.x, pts.geometry.y
    rows = []
    for r in pts.itertuples():
        names = {r.name, r.asciiname} | set(a for a in r.alternatenames.split(',') if a)
        keys = set()
        for n in names:
            if is_cyr(n):
                keys.add(key_cyr(n))
            else:
                if is_polish_like(n):
                    keys.add(key_pl(n))
                keys.add(key_lat(n))
        for k in keys:
            if len(k) >= 3:
                rows.append((k, r.geonameid, r.name, r.x, r.y, int(r.population or 0)))
    return pd.DataFrame(rows, columns=['key', 'geonameid', 'gn_name', 'x', 'y', 'gpop'])

# town markers: "M-to Lwów", "Bochnia, m-to", "Lubaczów. m to.", "Komarno, in-to"
# (OCR of m-to), "Chrzanów, m-ko", "Borysław, wieś" (a village in the towns section)
TOWN_MARK = re.compile(r'^\W*(?:M-?\s?to|Miasto)\s+|(?:[,.:]\s*|\s+)(?:m|in|1n|rn)(?:\s*[-_.:]\s*|\s+)'
                       r'(?:to|ko|tn|lo)\b\W*$|,\s*wie[śs]\W*$', re.I)

def is_town(kind, gmina):
    return str(kind).lower() in ('town', 'miasto') or gmina == '(towns)' or str(gmina).startswith('I. Miasta')

def base_name(name):
    n = re.sub(r'[*"„”()\d]', '', TOWN_MARK.sub('', name))
    return re.sub(r'\s+', ' ', n).strip(' .,-')

MODIFIERS = r'(wielk\w*|mał\w*|mat\w|now\w|star\w|górn\w*|doln\w*|średn\w*|podhoreck\w*|biskupsk\w*|' \
            r'szlacheck\w*|kolonj\w*|folwark|futor\w*|chutor\w*|i|ii|iii|iv)'

def core_name(name):
    """'Motykały Wielkie' -> 'Motykały', 'Wólka Podhorecka' -> 'Wólka': twin and
    sub-villages carry the main village's name plus a modifier, and GeoNames
    often has only the main village."""
    words = [w for w in base_name(name).split() if not re.fullmatch(MODIFIERS, w.lower())]
    return ' '.join(words) if words else ''

def plain(s):
    return unicodedata.normalize('NFKD', s.lower()).encode('ascii', 'ignore').decode().replace('l', 'l')

# Seats whose 1934 powiat adjective shares no 4-letter stem with the 1921 seat
# name (or a two-word seat whose last word misleads), for the volumes without
# an explicit mapping: voivodeship -> plain seat name -> 1934 powiats.
# Słupca was abolished in 1932 (Konin, Koło and Września took its gminas).
STEM_EXCEPTIONS = {
    'WARSZAWSKIE': {'rawa': ['RAWSKI (RAWA MAZOWIECKA)'], 'minsk mazowiecki': ['MIŃSKI'], 'minsk': ['MIŃSKI']},
    # The pre-split Będzin district included the later Zawiercie district.
    'KIELECKIE': {'bedzin': ['BĘDZIŃSKI', 'ZAWIERCIAŃSKI', 'SOSNOWIEC'],
                  'konskie': ['KONECKI'], 'ilza': ['IŁŻECKI']},
    'ŁÓDZKIE': {'kolo': ['KOLSKI'], 'slupca': ['KONIŃSKI', 'KOLSKI', 'WRZESIŃSKI']},
    # Puck and Wejherowo (Gdynia's powiat) made the Morski powiat in 1927; Gniew was abolished in 1932
    # 1921 powiats abolished in 1932 (and seats whose stem the adjective hides:
    # Kępno ~ KĘPIŃSKI, Środa ~ ŚREDZKI); the rural Bydgoszcz powiat, not the city
    'POZNAŃSKIE': {'bydgoszcz': ['BYDGOSKI', 'BYDGOSZCZ (MIASTO)'], 'kepno': ['KĘPIŃSKI'], 'sroda': ['ŚREDZKI'],
                   'nowy tomysl': ['NOWOTOMYSKI'], 'ostrzeszow': ['KĘPIŃSKI'], 'pleszew': ['JAROCIŃSKI'],
                   'grodzisk': ['NOWOTOMYSKI', 'WOLSZTYŃSKI', 'KOŚCIAŃSKI', 'POZNAŃSKI'],
                   'kozmin': ['KROTOSZYŃSKI', 'GOSTYŃSKI', 'JAROCIŃSKI'],
                   'odolanow': ['OSTROWSKI (OSTRÓW WIELKOPOLSKI)', 'KROTOSZYŃSKI'],
                   'strzelno': ['MOGILEŃSKI', 'INOWROCŁAWSKI'], 'witkowo': ['GNIEŹNIEŃSKI', 'WRZESIŃSKI'],
                   'smigiel': ['KOŚCIAŃSKI', 'LESZCZYŃSKI']},
    'POMORSKIE': {'puck': ['MORSKI'], 'wejherowo': ['MORSKI', 'GDYNIA (MIASTO)'],
                  'gniew': ['TCZEWSKI', 'STAROGARDZKI']},
}

def stem_powiats(pw, voiv):
    """Fallback for a 1921 powiat with no explicit mapping: the 1934 powiat(s)
    of the voivodeship whose name shares the longest stem with the seat
    (Kalisz ~ KALISKI, Gniezno ~ GNIEZNIENSKI); otherwise the whole
    voivodeship (hit = '(voivodeship)')."""
    seat = re.sub(r'[^a-z ]', ' ', plain(pw.replace('ł', 'l').replace('Ł', 'L')))
    seat = re.sub(r'\b(pow|powiat|m|miasto)\b', ' ', seat).split()
    exc = STEM_EXCEPTIONS.get(voiv, {}).get(' '.join(seat))
    if exc:
        return exc, ' '.join(seat)
    seat = seat[-1] if seat else ''
    gp = gpd.read_file(os.path.join(ROOT, 'data', 'processed', 'powiats_1934.gpkg'))
    names = gp.loc[gp.voiv == voiv, 'powiat'].tolist()
    def pref(a, b):
        n = 0
        while n < min(len(a), len(b)) and a[n] == b[n]:
            n += 1
        return n
    sc = {n: pref(seat, plain(n.replace('Ł', 'L').replace('ł', 'l')).split(' (')[0]) for n in names}
    best = max(sc.values()) if sc else 0
    need = max(min(4, len(seat)), 0.6 * len(seat))
    if seat and best >= need:
        return [n for n in names if sc[n] >= max(need, best - 2)], seat
    return names, '(voivodeship)'

def main():
    tag = sys.argv[1]
    loc = pd.read_csv(os.path.join(ROOT, 'data', 'processed', 'skorowidz1921', f'{tag}_localities.csv'))
    pmap = POWIATS_1921.get(tag) or POWIATS_1921.get(tag.split('_')[0]) or {}
    voiv = VOIV_OF.get(tag.split('_')[0])
    out = []
    for pw, sub in loc.groupby('powiat', dropna=False):
        sc = {k: fuzz.partial_ratio(k.lower(), pw.lower()) for k in pmap} if isinstance(pw, str) else {}
        hit = max(sc, key=sc.get) if sc and max(sc.values()) >= 80 else None
        if hit is not None:
            targets = pmap[hit]
        elif isinstance(pw, str) and voiv:
            targets, hit = stem_powiats(pw, voiv)
            print(f'powiat {pw!r}: by name stem -> {targets}')
        else:
            print(f'powiat {pw!r}: not mapped, {len(sub)} rows skipped')
            continue
        places = load_places(targets)
        keys = places.key.tolist()
        res = []
        for r in sub.itertuples():
            k = "" if pd.isna(r.name) else key_pl(base_name(str(r.name)))
            if len(k) < 3:
                res.append((r.Index, None, None, None, None, 0, 0, "")); continue
            m = process.extract(k, keys, scorer=fuzz.ratio, limit=8)
            cands = [(sc, places.iloc[i]) for _, sc, i in m if sc >= 75]
            via = ''
            if not cands:
                kc = key_pl(core_name(str(r.name)))
                if len(kc) >= 4 and kc != k:
                    m2 = process.extract(kc, keys, scorer=fuzz.ratio, limit=8)
                    cands = [(sc, places.iloc[i]) for _, sc, i in m2 if sc >= 85]
                    via = 'core_name'
            if not cands:
                res.append((r.Index, None, None, None, None, m[0][1] if m else 0, 0, '')); continue
            best = cands[0]
            n_top = len({c[1].geonameid for c in cands if c[0] >= best[0] - 3})
            if is_town(r.kind, r.gmina):     # a town: the largest place among near-equal names
                near = [c for c in cands if c[0] >= best[0] - 3]
                best = max(near, key=lambda c: (c[1].gpop, c[0]))
                n_top = 1
            res.append((r.Index, best[1].geonameid, best[1].gn_name, best[1].x, best[1].y, best[0], n_top, via))
        R = pd.DataFrame(res, columns=['i', 'geonameid', 'gn_name', 'x', 'y', 'score', 'n_top', 'via']
                         ).set_index('i')
        S = sub.join(R)
        S['powiat_1921'] = hit
        # gmina coherence: re-pick ambiguous matches nearest the gmina's confident centre
        for gm, gs in S.groupby('gmina'):
            if is_town('', gm):              # a powiat's towns are not one place
                continue
            conf = gs[(gs.score >= 90) & (gs.n_top == 1)]
            if len(conf) < 3:
                continue
            cx, cy = conf.x.median(), conf.y.median()
            for idx, r in gs.iterrows():
                if pd.isna(r['name']) or is_town(r['kind'], gm):
                    continue
                k = key_pl(core_name(str(r['name'])) if r.get('via') == 'core_name' else base_name(str(r['name'])))
                if len(k) < 3:
                    continue
                m = process.extract(k, keys, scorer=fuzz.ratio, limit=8)
                cands = [(sc, places.iloc[i]) for _, sc, i in m if sc >= 75]
                if not cands:
                    continue
                d = [((p.x - cx) ** 2 + (p.y - cy) ** 2) ** 0.5 / 1000 for _, p in cands]
                # score minus a distance penalty (1 point per 2 km beyond 15 km)
                adj = [sc - max(0, dk - 15) / 2 for (sc, _), dk in zip(cands, d)]
                j = int(np.argmax(adj))
                sc, p = cands[j]
                S.loc[idx, ['geonameid', 'gn_name', 'x', 'y', 'score']] = [p.geonameid, p.gn_name, p.x, p.y, sc]
                S.loc[idx, 'dist_gmina_km'] = d[j]
        out.append(S)
    G = pd.concat(out)
    G['quality'] = np.select(
        [G.score >= 95, G.score >= 85, G.score >= 75], ['exact', 'good', 'fuzzy'], 'none')
    G.loc[(G.via == 'core_name') & G.quality.isin(['exact', 'good', 'fuzzy']), 'quality'] = 'core_name'
    G.loc[G.get('dist_gmina_km', pd.Series(index=G.index, dtype=float)).fillna(0) > 40, 'quality'] = 'far'
    od = os.path.join(ROOT, 'data', 'processed', 'skorowidz1921')
    G.to_csv(os.path.join(od, f'{tag}_geocoded.csv'), index=False)
    pop = G['pop'].fillna(0)
    print(G.groupby('quality').agg(rows=('name', 'size'), pop=('pop', 'sum')))
    print(f'population geocoded (exact/good/fuzzy/core_name): '
          f'{pop[G.quality.isin(["exact", "good", "fuzzy", "core_name"])].sum() / max(pop.sum(), 1):.1%}')

if __name__ == '__main__':
    main()
