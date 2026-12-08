"""Run: python3 tests/reminder_browser.py (Playwright + local Chromium)."""
import functools
import http.server
import os
import threading
from pathlib import Path
from tempfile import TemporaryDirectory

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass


def main():
    handler = functools.partial(QuietHandler, directory=ROOT)
    with http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        origin = f"http://127.0.0.1:{server.server_port}"
        with sync_playwright() as pw:
            executable = os.environ.get("CHROMIUM_BIN")
            launch_args = {"executable_path": executable} if executable else {}
            browser = pw.chromium.launch(
                **launch_args,
                args=["--no-sandbox", "--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1"],
            )
            context = browser.new_context(
                viewport={"width": 320, "height": 760},
                locale="ar-JO",
                timezone_id="Asia/Amman",
                accept_downloads=True,
            )
            failures = []
            context.route("**/*", lambda route: route.continue_()
                          if route.request.url.startswith(origin + "/") else route.abort())
            context.add_init_script("""
                if (!localStorage.getItem('walking_pwa_v2')) {
                  localStorage.setItem('walking_pwa_v2', JSON.stringify({sessions: [
                    {id: 1, date: '2026-01-01', time: '٠٨:١٥ ص', minutes: 7,
                     km: 0.4, type: 'manual', notes: 'ملاحظة سابقة ١٢٣'}
                  ]}));
                }
                const mock = window.walkTest = {watched: 0, cleared: 0, woke: 0, released: 0};
                Object.defineProperty(navigator, 'geolocation', {configurable: true, value: {
                  watchPosition() { return ++mock.watched; },
                  clearWatch() { mock.cleared++; }
                }});
                Object.defineProperty(navigator, 'wakeLock', {configurable: true, value: {
                  async request() {
                    mock.woke++;
                    const sentinel = new EventTarget();
                    sentinel.release = async () => {
                      mock.released++;
                      sentinel.dispatchEvent(new Event('release'));
                    };
                    return sentinel;
                  }
                }});
            """)
            page = context.new_page()
            external_requests = []
            page.on("pageerror", lambda error: failures.append(str(error)))
            page.on("request", lambda request: external_requests.append(request.url)
                    if request.url.startswith(("http://", "https://"))
                    and not request.url.startswith(origin + "/") else None)
            page.goto(origin, wait_until="load")
            assert page.locator("html").get_attribute("dir") == "rtl"
            assert page.get_by_role("heading", name="تذكير يومي بالتقويم").is_visible()
            page.evaluate("navigator.serviceWorker.ready.then(() => true)")
            page.wait_for_function("navigator.serviceWorker.controller != null")
            context.set_offline(True)
            page.reload(wait_until="load")

            reminder = page.get_by_label("وقت التذكير اليومي")
            reminder.fill("17:30")
            with TemporaryDirectory() as directory:
                with page.expect_download() as download_info:
                    page.get_by_role("button", name="تنزيل ملف التقويم").click()
                output = Path(directory, "test.ics")
                download_info.value.save_as(output)
                data = output.read_bytes().decode("utf-8")
            assert data.startswith("BEGIN:VCALENDAR\r\n")
            assert "RRULE:FREQ=DAILY\r\n" in data
            assert "BEGIN:VALARM\r\nTRIGGER:PT0M\r\nACTION:DISPLAY\r\n" in data
            assert any(line.startswith("DTSTART:") and line.endswith("T173000")
                       for line in data.splitlines())
            assert "DTSTART;TZID" not in data
            assert "أضف الحدث" in page.locator("#reminderStatus").inner_text()

            page.locator('[data-tab="log"]').click()
            page.locator("#manualMinutes").fill("12")
            page.locator("#manualKm").fill("0.70")
            page.locator("#manualNotes").fill("ملاحظة الاختبار ١٢٣")
            page.locator("#saveManual").click()
            row = page.locator("#historyList .historyItem").first
            assert row.is_visible()
            heading = row.locator("b").inner_text()
            assert not any(digit in heading for digit in "٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹")
            assert "ملاحظة الاختبار ١٢٣" in row.inner_text()
            assert "ملاحظة الاختبار" not in data
            assert "0.70" not in data

            archived = page.locator("#historyList .historyItem").nth(1)
            assert "08:15" in archived.locator("b").inner_text()
            assert "ملاحظة سابقة ١٢٣" in archived.inner_text()
            assert page.evaluate("JSON.parse(localStorage.getItem('walking_pwa_v2')).sessions[1].time") == "٠٨:١٥ ص"

            page.locator('[data-tab="home"]').click()
            assert page.evaluate("document.documentElement.scrollWidth") <= 320
            page.locator("#startBtn").click()
            page.wait_for_function("walkTest.watched == 1 && walkTest.woke == 1")
            page.locator("#pauseBtn").click()
            page.wait_for_function("walkTest.cleared == 1 && walkTest.released == 1")
            page.locator("#pauseBtn").click()
            page.wait_for_function("walkTest.watched == 2 && walkTest.woke == 2")
            page.once("dialog", lambda dialog: dialog.accept())
            page.locator("#resetBtn").click()
            page.wait_for_function("walkTest.cleared == 2 && walkTest.released == 2")
            assert not external_requests, external_requests
            assert not failures, failures
            browser.close()
    print("320px RTL Chromium: offline reminder download and Western timestamps verified.")


if __name__ == "__main__":
    main()
