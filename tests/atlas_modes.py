"""Optional browser regression check. Run with python tests/atlas_modes.py."""
from pathlib import Path
from shutil import which
from playwright.sync_api import sync_playwright

html = Path(__file__).resolve().parents[1] / 'outputs/maps/settlements.html'
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=which('chromium'))
    p = browser.new_page(viewport={'width': 1200, 'height': 820})
    errors = []
    p.on('pageerror', lambda e: errors.append(str(e)))
    p.set_content(html.read_text())
    p.wait_for_function("document.querySelector('#status').textContent.includes('locations')")
    p.evaluate("""() => {
      const proto=CanvasRenderingContext2D.prototype, arc=proto.arc,clear=proto.clearRect;
      proto.clearRect=function(...args){window.radii=new Set();window.arcs=0;clear.apply(this,args)};
      proto.arc=function(...args){window.radii.add(args[2]);window.arcs++;arc.apply(this,args)};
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
    p.fill('#query','Тучин')
    p.locator('#results button').first.click()
    assert 'Tuczyn' in p.inner_text('#detail')
    assert 'p-061 · row 64' in p.inner_text('#detail')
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
    p.select_option('#scenario',label='Census baseline')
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
    assert not errors, errors
    browser.close()
