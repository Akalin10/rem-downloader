import ctypes
import os
import sys
from pathlib import Path

from rem_bridge import Bridge

ROOT = Path(__file__).resolve().parent

def run(webview, smoke=False):
    api = Bridge()
    page = ROOT / "ui" / "index.html"
    window = webview.create_window(
        "Rem Downloader",
        str(page),
        js_api=api,
        width=1070,
        height=780,
        min_size=(540, 530),
        background_color="#e9eff5",
        text_select=False,
        hidden=smoke,
    )
    api._window = window

    def check():
        if smoke:
            print(window.evaluate_js("JSON.stringify({title: document.title, ready: !!window.pywebview?.api?.identify, cookies: !!window.pywebview?.api?.cookie_status, background: !!window.pywebview?.api?.next_background_variant, oldHistory: !!window.pywebview?.api?.history, edition: document.querySelector('#edition')?.textContent, page: location.pathname, assets: [...document.styleSheets].length})"), flush=True)
            window.destroy()

    if smoke:
        window.events.loaded += check
    window.events.closing += api._shutdown
    webview.start(gui="edgechromium", debug=False, private_mode=True, http_server=True, icon=str(ROOT / "RemIcon.ico"))

if __name__ == "__main__":
    os.environ.setdefault("PYTHONDONTWRITEBYTECODE", "1")
    try:
        import webview
        run(webview, "--smoke" in sys.argv)
    except Exception as error:
        if "--smoke" in sys.argv or sys.platform != "win32":
            raise
        ctypes.windll.user32.MessageBoxW(None, str(error), "Rem Downloader", 0x10)