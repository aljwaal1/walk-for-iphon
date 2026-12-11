"""Regression: walk coverage is based on fresh valid fixes, not elapsed time."""
from pathlib import Path
from os import environ
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from functools import partial
from threading import Thread
from playwright.sync_api import sync_playwright

with ThreadingHTTPServer(('127.0.0.1',0),partial(SimpleHTTPRequestHandler,directory=Path(__file__).resolve().parents[1])) as server:
    Thread(target=server.serve_forever,daemon=True).start()
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=environ.get('CHROMIUM_BIN','/usr/bin/chromium'),args=['--no-sandbox'])
        page=browser.new_page(viewport={'width':320,'height':740},is_mobile=True,has_touch=True)
        page.on('dialog',lambda d:d.accept())
        page.add_init_script("""window.mock={};window.wall=Date.now();Date.now=()=>wall;Object.defineProperty(navigator,'geolocation',{value:{
        watchPosition(ok,fail){mock.ok=ok;mock.fail=fail;return 42},clearWatch(){}
        }});window.sendFix=(lat,acc,ms)=>mock.ok({coords:{latitude:lat,longitude:31,accuracy:acc,speed:2},timestamp:ms});
        """)
        page.goto(f'http://127.0.0.1:{server.server_port}/')
        page.locator('#startBtn').click()
        page.evaluate("sendFix(30,6,wall);wall+=6000;sendFix(120,6,wall)")
        assert 'غير صالحة' in page.locator('#gpsStatus').inner_text(), 'invalid latitude must not seed a valid interval'
        page.evaluate("sendFix(30,6,wall-30000);sendFix(30.0005,6,wall)")
        assert page.locator('#distance').inner_text()=='0.00', 'cannot bridge a cached fix'
        page.evaluate("wall+=4000;sendFix(30.0006,6,wall);wall+=1000;sendFix(30.0007,80,wall)")
        assert page.locator('#distance').inner_text()=='0.01'
        assert 'ضعيف' in page.locator('#gpsStatus').inner_text()
        assert '00:00:04' in page.locator('#gpsCoverage').inner_text()
        page.evaluate("wall+=5000;sendFix(30.0007,6,wall);wall+=2000;sendFix(31,6,wall)")
        assert 'قفزة' in page.locator('#gpsStatus').inner_text()
        assert '00:00:04' in page.locator('#gpsCoverage').inner_text()
        assert '22%' in page.locator('#gpsCoverageRatio').inner_text()
        page.evaluate("wall+=2000;sendFix(30.0008,6,wall)")
        assert page.locator('#distance').inner_text()=='0.01', 'restart cannot bridge over the discarded jump'
        page.locator('#pauseBtn').click()
        page.reload()
        assert '00:00:04' in page.locator('#gpsCoverage').inner_text()
        page.locator('#finishBtn').click()
        page.locator('[data-tab=history]').click()
        assert '00:00:04' in page.locator('#historyList').inner_text()
        print('Walk: malformed/cached fixes, low accuracy, measured duration, reload and history verified')
