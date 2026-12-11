"""Run: python3 tests/lifecycle_browser.py (local Chromium and Playwright)."""
from pathlib import Path
from os import environ
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from functools import partial
from threading import Thread
from playwright.sync_api import sync_playwright

with ThreadingHTTPServer(('127.0.0.1', 0), partial(SimpleHTTPRequestHandler, directory=Path(__file__).resolve().parents[1])) as server:
    Thread(target=server.serve_forever, daemon=True).start()
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=environ.get('CHROMIUM_BIN','/usr/bin/chromium'), args=['--no-sandbox'])
        page = browser.new_page(viewport={'width': 320, 'height': 740}, is_mobile=True, has_touch=True)
        page.on('dialog', lambda d: d.accept())
        page.add_init_script("""window.mock = {watches:0, stops:0, hidden:false};window.wall=Date.now();Date.now=()=>wall;
Object.defineProperty(document,'visibilityState',{get:()=>mock.hidden?'hidden':'visible'});
Object.defineProperty(navigator,'geolocation',{value:{
 watchPosition(f){mock.fix=f;return ++mock.watches},clearWatch(){mock.stops++}
}});
window.setHidden=(v)=>{mock.hidden=v;document.dispatchEvent(new Event('visibilitychange'))};
window.fix=(lat,t)=>mock.fix({coords:{latitude:lat,longitude:31,accuracy:5,speed:2},timestamp:t});
""")
        page.goto(f'http://127.0.0.1:{server.server_port}/')
        page.locator('#startBtn').click()
        page.evaluate('fix(30,wall);wall+=6000;fix(30.0001,wall)')
        assert page.locator('#distance').inner_text() == '0.01'
        page.evaluate('setHidden(true);fix(30.0002,Date.now());setHidden(false)')
        assert page.evaluate('mock.stops') == 1, 'hidden session must stop location'
        assert page.locator('#pauseBtn').inner_text() == 'متابعة'
        assert page.locator('#speed').inner_text() == '—'
        page.reload()
        assert page.locator('#pauseBtn').inner_text() == 'متابعة'
        assert page.locator('#distance').inner_text() == '0.01'
        assert page.evaluate('mock.watches') == 0
        page.locator('#pauseBtn').click()
        page.evaluate('fix(35,Date.now())')
        assert page.locator('#distance').inner_text() == '0.01', 'no false distance across pause'
        page.locator('#finishBtn').click()
        page.locator('[data-tab=history]').click()
        assert '0.01' in page.locator('#historyList').inner_text()
        page.reload()
        assert page.locator('#startBtn').is_enabled()
        for width in (320,390,844):
            page.set_viewport_size({'width':width,'height':740 if width<844 else 390})
            for tab in ('home','log','history','settings'):
                page.locator(f'[data-tab={tab}]').click()
                assert page.evaluate('document.documentElement.scrollWidth === innerWidth'), (width,tab)
        print('Walk lifecycle and 12 viewport/tab checks passed')
