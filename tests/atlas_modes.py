"""Optional browser regression check. Run with python tests/atlas_modes.py."""
import csv
from pathlib import Path
from shutil import which
from playwright.sync_api import sync_playwright

html = Path(__file__).resolve().parents[1] / 'outputs/maps/settlements.html'
def census_sizes():
    """Compute eligible records from the source so geocoding updates need no test edits."""
    totals = {'nat_': 0, 'rel_': 0}
    with (html.parents[2] / 'data/processed/localities_1931_downscaled.csv').open() as source:
        rows = csv.DictReader(source)
        fields = {k: [c for c in rows.fieldnames if c.startswith(k)] for k in totals}
        for row in rows:
            pop = float(row['pop21'] or 0)
            if pop > 0:
                for k, cols in fields.items():
                    values = [float(row[c] or 0) for c in cols]
                    totals[k] += min(values) >= 0 and sum(values) == pop
    return totals


sizes = census_sizes()
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=which('chromium'))
    p = browser.new_page(viewport={'width': 1200, 'height': 820})
    errors = []
    p.on('pageerror', lambda e: errors.append(str(e)))
    p.set_content(html.read_text())
    p.wait_for_function("document.querySelector('#status').textContent.includes('locations')")
    p.evaluate("""() => {
      const proto=CanvasRenderingContext2D.prototype, arc=proto.arc,clear=proto.clearRect;
      proto.clearRect=function(...args){window.radii=new Set();window.arcs=0;window.wedges=0;clear.apply(this,args)};
      proto.arc=function(...args){window.radii.add(args[2]);window.arcs++;if(args[4]-args[3]<6.28318)window.wedges++;arc.apply(this,args)};
    }""")
    p.select_option('#dotSize','equal')
    p.wait_for_function("window.radii?.size===1")
    count = p.evaluate('window.arcs')
    assert count > 10000
    p.select_option('#displayMode','multiple')
    p.wait_for_function('n=>window.arcs>n',arg=count)
    assert p.evaluate('window.radii.size') == 1
    assert p.locator('#group').is_hidden()
    assert p.locator('#pieKey > div').count() == 10
    p.locator('#choices input').first.uncheck()
    assert 'Unchecked' in p.inner_text('#pieKey')
    p.fill('#query','Gdynia · city remainder')
    p.locator('#results button').first.click()
    assert 'Citywide estimate' in p.inner_text('#detail')
    p.uncheck('#balances')
    assert 'Citywide estimate' not in p.inner_text('#detail')
    p.fill('#query','city remainder')
    assert p.locator('#results button').count() == 0
    p.check('#balances')
    assert p.locator('#results button').count() == 15
    p.fill('#query','places-poland-parts:26954')
    assert p.locator('#results button').count() == 1
    assert 'Dziarniki' in p.inner_text('#results')
    p.fill('#query','Dziamniki')
    p.locator('#results button').first.click()
    assert 'Dziarniki' in p.inner_text('#detail')
    assert '12. Dziamniki' in p.inner_text('#detail')
    assert 'part of a village' in p.inner_text('#detail')
    assert 'One letter differs' in p.inner_text('#detail')
    p.fill('#query','Wiczyu')
    p.locator('#results button').first.click()
    assert 'Wiczyn' in p.inner_text('#detail')
    assert 'p-048 · row 17' in p.inner_text('#detail')
    assert '4 of the five' in p.inner_text('#detail')
    p.fill('#query','Тучин')
    p.locator('#results button').first.click()
    assert 'Tuczyn' in p.inner_text('#detail')
    assert 'p-061 · row 64' in p.inner_text('#detail')
    p.select_option('#basis','nationality')
    assert p.locator('#scenario').is_hidden() and p.locator('#balances').is_hidden()
    assert p.locator('#choices input').count() == 8
    assert f"{sizes['nat_']:,} records" in p.inner_text('#status')
    assert '2,157' in p.inner_text('#detail') and '2,943' in p.inner_text('#detail')
    assert '—' in p.inner_text('#detail')
    p.select_option('#basis','religion')
    assert '2,159' in p.inner_text('#detail')
    assert f"{sizes['rel_']:,} records" in p.inner_text('#status')
    p.select_option('#displayMode','single')
    p.select_option('#group',label='Greek Catholic')
    assert 'unavailable' in p.inner_text('#detail')
    p.fill('#query','Тучин')
    assert p.locator('#results button').count() == 0
    p.select_option('#layer','areas')
    assert '1931' in p.inner_text('#year')
    p.select_option('#layer','points')
    assert '1921' in p.inner_text('#year')
    assert p.locator('#group option:checked').inner_text() == 'Greek Catholic'
    p.select_option('#displayMode','multiple')
    p.select_option('#basis','model')
    assert p.locator('#choices input:checked').count() == 9
    p.fill('#query','Dobrzyń nad Drwęcą')
    p.locator('#results button').first.click()
    assert 'p-167 · row 21' in p.inner_text('#detail')
    assert 'municipal index' in p.inner_text('#detail')
    p.fill('#query','PRNG estate proxy')
    p.locator('#results button').first.click()
    assert 'Approximate estate location' in p.inner_text('#detail')
    p.fill('#query','Łomianki Górne')
    p.locator('#results button').first.click()
    assert 'p-201 · row 7' in p.inner_text('#detail')
    assert 'part of a city' in p.inner_text('#detail')
    p.fill('#query','warszawa')
    p.locator('#results button').first.click()
    p.click('#method summary')
    assert p.locator('#rules tr').count() == 11
    p.select_option('#scenario',value='2')
    assert p.locator('#rules tr').first.inner_text().endswith('50%')
    p.select_option('#scenario',label='Census baseline')
    assert p.locator('#rules tr').first.inner_text().endswith('0%')
    p.click('#method summary')
    assert p.locator('#detail .swatch').count() == 10
    p.select_option('#layer','coverage')
    assert p.locator('#pointOptions').is_hidden()
    p.select_option('#layer','points')
    assert 'Unchecked' in p.inner_text('#pieKey')
    p.click('#allGroups')
    assert p.locator('#choices input:checked').count() == 10
    p.set_viewport_size({'width':390,'height':844})
    assert p.evaluate('document.documentElement.scrollWidth <= innerWidth')
    p.select_option('#dotSize','population')
    p.wait_for_function('window.radii.size>1')
    p.select_option('#displayMode','single')
    assert p.locator('#group').is_visible()
    p.select_option('#displayMode','plurality')
    p.wait_for_function('window.arcs>10000 && !window.wedges')
    assert p.locator('#scale').is_hidden()
    p.select_option('#basis','trial')
    p.fill('#query','Kobryń')
    p.locator('#results button').first.click()
    assert 'Religious proxy' in p.inner_text('#detail')
    p.select_option('#layer','areas')
    p.wait_for_function('window.arcs===0')
    assert 'Tie' in p.inner_text('#pieKey')
    p.fill('#query','Augustowski')
    p.locator('#results button').first.click()
    assert 'Plurality' in p.inner_text('#detail')
    for scope, total in [('urban','12,099'),('rural','62,652')]:
        p.select_option('#modelScope',scope)
        assert '234 of 261 districts' in p.inner_text('#status')
        assert 'Countryside' in p.inner_text('#detail > table:first-of-type')
        assert 'Towns' in p.inner_text('#detail > table:first-of-type')
        assert 'Town and rural inputs' in p.inner_text('#detail')
        for scenario in range(6):
            p.select_option('#scenario',str(scenario))
            assert total+' people' in p.inner_text('#detail')
            assert 'Plurality' in p.inner_text('#detail')
    p.select_option('#displayMode','multiple')
    p.wait_for_function('window.wedges>100')
    p.select_option('#displayMode','single')
    p.fill('#query','Brasławski')
    p.locator('#results button').first.click()
    assert 'No separate town' in p.inner_text('#detail')
    p.select_option('#modelScope','base')
    assert '261 of 261 districts' in p.inner_text('#status')
    p.select_option('#displayMode','plurality')
    p.fill('#query','Augustowski')
    p.locator('#results button').first.click()
    for basis, expected in [('lang31','68,674'),('rel31','67,821')]:
        p.select_option('#areaBasis',basis)
        assert '1931' in p.inner_text('#year')
        assert 'Plurality' in p.inner_text('#detail')
        assert expected in p.inner_text('#detail')
        if basis=='rel31':
            p.locator('#detail summary').click()
            assert '166 other Christians' in p.inner_text('#detail details')
            assert 'Greek Catholic, Evangelical' in p.inner_text('#detail details')
        assert p.locator('#scenario').is_hidden()
        p.select_option('#displayMode','multiple')
        p.wait_for_function('window.wedges>100')
        p.select_option('#displayMode','single')
        p.select_option('#group',value='1')
        p.select_option('#displayMode','plurality')
    for scope,number,total in [('urban',73,'12,099'),('rural',72,'62,652'),('total',100,'74,751')]:
        p.select_option('#scope',scope)
        assert f'{number} of 261 districts' in p.inner_text('#status')
        assert total+' people' in p.inner_text('#detail')
    p.select_option('#areaBasis','lang31')
    assert '78 of 261 districts' in p.inner_text('#status')
    assert 'No usable regional row' in p.inner_text('#detail')
    p.fill('#query','Białostocki')
    p.locator('#results button').first.click()
    p.select_option('#scope','urban')
    assert '67 of 261 districts' in p.inner_text('#status')
    assert '26,206 people' in p.inner_text('#detail')
    assert 'Plurality · Polish' in p.inner_text('#detail')
    p.select_option('#displayMode','multiple')
    p.wait_for_function('window.wedges>100')
    p.select_option('#scope','rural')
    assert '113,872 people' in p.inner_text('#detail')
    p.select_option('#displayMode','single')
    p.select_option('#scope','base')
    assert '261 of 261 districts' in p.inner_text('#status')
    p.select_option('#displayMode','plurality')
    p.fill('#query','Augustowski')
    p.locator('#results button').first.click()
    for basis in ('nationality','religion'):
        p.select_option('#areaBasis',basis)
        assert 'mapped records only' in p.inner_text('#detail')
        assert '1921' in p.inner_text('#year')
    p.select_option('#displayMode','multiple')
    p.wait_for_function('window.wedges>100')
    p.select_option('#areaBasis','model')
    p.select_option('#dotSize','equal')
    p.wait_for_function('window.radii.size===1 && window.wedges>100')
    assert p.evaluate('document.documentElement.scrollWidth <= innerWidth')
    p.select_option('#layer','validation')
    assert '217 districts' in p.inner_text('#status')
    assert p.locator('#scenario').is_hidden()
    p.fill('#query','Grudziądzki')
    p.locator('#results button').first.click()
    assert '3,849 urban speakers versus 3,839' in p.inner_text('#detail')
    p.select_option('#checkMethod','huber')
    assert '217 districts · Mean absolute error 2.51 pp' in p.inner_text('#status')
    assert 'Huber regression' in p.inner_text('#detail')
    p.fill('#query','Łukowski')
    p.locator('#results button').first.click()
    assert '2.04 pp spread' in p.inner_text('#detail summary')
    p.locator('#detail summary').click()
    assert '70.12%' in p.inner_text('#detail details')
    assert p.locator('#detail details tr').count() == 6
    p.select_option('#checkMethod','ipf')
    assert '46 districts' in p.inner_text('#status')
    for group, n in [('yi_he',169),('de',83),('bel',19),('ukr_rus',48),('ru',18)]:
        p.select_option('#checkGroup',group)
        assert f'{n} districts' in p.inner_text('#status')
    p.select_option('#checkMethod','adjusted')
    p.fill('#query','Suwalski')
    p.locator('#results button').first.click()
    assert '19.53' in p.inner_text('#detail')
    assert '1.73% published' in p.inner_text('#detail')
    assert p.evaluate('document.documentElement.scrollWidth <= innerWidth')
    p.select_option('#layer','areas')
    assert p.locator('#checkMethod').is_hidden()
    assert p.locator('#scenario').is_visible()
    p.select_option('#displayMode','single')
    for district,expected in [('Oszmiański','80 → 806'),('Wileńsko-Trocki','16,928 rural'), ('Kobryński','607 urban Russian'), ('Łuniniecki','Local (tutejszy)'), ('Wąbrzeski','417 → 1,117')]:
        p.fill('#query',district)
        p.locator('#results button').first.click()
        p.locator('#detail summary').click()
        assert expected in p.inner_text('#detail details')
        assert p.evaluate('document.documentElement.scrollWidth <= innerWidth')
    assert not errors, errors
    browser.close()
