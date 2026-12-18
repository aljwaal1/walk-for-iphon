"""Phone-sized offline recovery with synthetic movement and browser storage."""
import os, threading
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
from playwright.sync_api import sync_playwright,expect

root=Path(__file__).resolve().parents[1]
with ThreadingHTTPServer(('127.0.0.1',0),partial(SimpleHTTPRequestHandler,directory=root.parent)) as server:
    threading.Thread(target=server.serve_forever,daemon=True).start()
    base=f'http://127.0.0.1:{server.server_port}/{root.name}/'
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM_BIN','/tmp/chromium'),args=['--no-sandbox'])
        for width in (320,390):
            context=browser.new_context(viewport={'width':width,'height':820},is_mobile=True,has_touch=True)
            context.add_init_script("""
              (() => {
                let offset=0,i=0;const origin=Date.now,watchers=new Map(),set=Storage.prototype.setItem;
                Date.now=()=>origin()+offset;
                Object.defineProperty(navigator,'geolocation',{value:{watchPosition(f){watchers.set(++i,f);return i},clearWatch(id){watchers.delete(id)}}});
                Storage.prototype.setItem=function(key,data){
                  if(window.failWalkSave&&key==='walking_pwa_v2')throw new DOMException('Full','QuotaExceededError');
                  return set.call(this,key,data);
                };
                window.walkTest={watchers:()=>watchers.size, step(lat,ms){offset+=ms;for(const accept of watchers.values())accept({timestamp:Date.now(),coords:{latitude:lat,longitude:0,accuracy:6,speed:1}})}};
              })();
            """)
            page=context.new_page()
            errors=[]
            page.on('pageerror',lambda e:errors.append(str(e)))
            page.on('dialog',lambda d:d.accept())
            page.goto(base)
            page.wait_for_function('!!navigator.serviceWorker.controller')
            context.set_offline(True);page.reload()
            page.locator('#startBtn').click()
            page.evaluate('walkTest.step(0,1000);walkTest.step(.0001,10000)')
            expect(page.locator('#distance')).to_have_text('0.01')
            page.evaluate("window.dispatchEvent(new PageTransitionEvent('pagehide',{persisted:true}))")
            expect(page.locator('#pauseBtn')).to_have_text('متابعة')
            assert page.evaluate('walkTest.watchers()')==0
            page.reload()
            expect(page.locator('#pauseBtn')).to_have_text('متابعة',timeout=2000)
            expect(page.locator('#distance')).to_have_text('0.01')
            expect(page.locator('#timer')).to_have_text('00:00:11')
            assert page.evaluate('walkTest.watchers()')==0
            assert page.evaluate("""(() => {const raw=localStorage.getItem('walking_pwa_active_v1');return !!raw&&!/latitude|longitude/i.test(raw)})()""")
            page.evaluate('window.failWalkSave=true')
            page.locator('#finishBtn').click()
            expect(page.locator('#toast')).to_contain_text('تعذّر حفظ')
            expect(page.locator('#distance')).to_have_text('0.01')
            page.evaluate('window.failWalkSave=false')
            page.locator('#finishBtn').click()
            page.locator('[data-tab=history]').click()
            expect(page.locator('#historyList .historyItem')).to_have_count(1)
            page.reload()
            expect(page.locator('#startBtn')).to_be_enabled()
            page.locator('[data-tab=history]').click()
            expect(page.locator('#historyList .historyItem')).to_have_count(1)
            assert not errors,errors
            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
            print(f'PASS {width}px: offline draft recovery, no route points, save retry without duplicate')
            context.close()
        browser.close()
