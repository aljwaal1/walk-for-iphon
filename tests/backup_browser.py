"""Run with: CHROMIUM_BIN=/path/to/chromium python3 tests/backup_browser.py."""
from playwright.sync_api import sync_playwright
from pathlib import Path
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
import os,threading,functools

with ThreadingHTTPServer(('127.0.0.1',0),functools.partial(SimpleHTTPRequestHandler,directory=str(Path(__file__).resolve().parents[1]))) as server:
 threading.Thread(target=server.serve_forever,daemon=True).start()
 with sync_playwright() as p:
  b=p.chromium.launch(executable_path=os.getenv('CHROMIUM_BIN','/usr/bin/chromium'), args=['--no-sandbox'])
  page=b.new_page(viewport={'width':390,'height':844},is_mobile=True,has_touch=True)
  page.goto('http://127.0.0.1:%s'%server.server_port)
  page.evaluate("state.sessions = [{id:1,date:'2026-12-11',time:'13:10',minutes:15,km:1,type:'gps'}];save();renderAll()")
  page.locator('#importFile').set_input_files({'name':'bad.json','mimeType':'application/json','buffer':b'{"settings":{"goalMinutes":-1},"sessions":[{"date":"invalid date","minutes":"3","km":-5}]}'})
  page.wait_for_timeout(150)
  assert page.evaluate('state.sessions[0].id')==1, 'Import corrupted current valid session'
  assert page.evaluate("JSON.parse(localStorage.getItem(STORE)).sessions[0].id")==1, 'Import corrupted on-disk records'
  page.once('dialog',lambda dialog:dialog.dismiss())
  page.locator('#importFile').set_input_files({'name':'cancel.json','mimeType':'application/json','buffer':b'{"sessions":[]}'})
  page.wait_for_timeout(150)
  assert page.evaluate('state.sessions[0].id')==1, 'Canceled restore changed current history'
  page.once('dialog',lambda dialog:dialog.accept())
  page.locator('#importFile').set_input_files({'name':'good.json','mimeType':'application/json','buffer':b'{"settings":{"goalMinutes":45},"sessions":[{"id":2,"date":"2026-12-10","time":"13:15","minutes":30,"km":2,"type":"gps"}]}'})
  page.wait_for_timeout(150)
  assert page.evaluate("JSON.parse(localStorage.getItem(STORE)).sessions[0].km")==2
  assert page.evaluate('state.settings.goalKm')==2
  print("Walk backup restore regression passed")
