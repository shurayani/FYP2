"""IPECS desktop app: opens the laptop version of IPECS in its own window, with no browser and no terminal.

How it works
    The same Streamlit app (app.py) runs as a small server on this computer only (127.0.0.1, a free port),
    and a native window (pywebview, which uses Microsoft Edge WebView2 on Windows) shows it. Closing the window
    stops the server. Nothing is opened to the network, and the app still works offline: data stays in the
    local SQLite database exactly as before.

Run it
    From the source code:  python desktop/ipecs_desktop.py      (uses the project's data/ folder)
    As a program:          IPECS.exe built by desktop/build_desktop.bat (uses %LOCALAPPDATA%\\IPECS)
"""
import html
import os
import socket
import subprocess
import sys
import threading
import time
import urllib.request
from pathlib import Path

FROZEN = bool(getattr(sys, "frozen", False))
CODE_DIR = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))
SERVER_FLAG = "--ipecs-server"
APP_TITLE = "IPECS"
START_TIMEOUT = 90          # seconds; the first start of the .exe is slower (Windows scans the new files)


# ---------------------------------------------------------------- server side (runs in a child process)
def _exit_when_parent_closes(parent_pid: int):
    """Stop this server as soon as the window process ends (even by a crash), so no IPECS server is left
    running in the background."""
    try:
        if sys.platform == "win32":
            import ctypes
            k32 = ctypes.windll.kernel32
            handle = k32.OpenProcess(0x00100000, False, parent_pid)       # SYNCHRONIZE
            if handle:
                k32.WaitForSingleObject(handle, 0xFFFFFFFF)               # wait until the window process ends
        else:
            while os.getppid() == parent_pid:
                time.sleep(2)
    except Exception:
        return
    os._exit(0)


def run_server(port: str, parent_pid: int):
    os.chdir(CODE_DIR)                       # Streamlit reads .streamlit/config.toml from the working folder
    if FROZEN:
        os.environ["IPECS_DESKTOP"] = "1"    # the .exe keeps its data in the per-user folder (utils/config.py)
    threading.Thread(target=_exit_when_parent_closes, args=(parent_pid,), daemon=True).start()
    from streamlit.web import cli as stcli
    sys.argv = [
        "streamlit", "run", str(CODE_DIR / "app.py"),
        "--server.address", "127.0.0.1",
        "--server.port", port,
        "--server.headless", "true",
        "--server.fileWatcherType", "none",
        "--server.runOnSave", "false",
        "--browser.gatherUsageStats", "false",
        "--global.developmentMode", "false",
    ]
    sys.exit(stcli.main())


# ---------------------------------------------------------------- window side
def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def _log_dir() -> Path:
    if FROZEN:
        sys.path.insert(0, str(CODE_DIR))
        os.environ["IPECS_DESKTOP"] = "1"
        from utils.config import BASE_DIR
        d = BASE_DIR / "logs"
    else:
        d = CODE_DIR / "data" / "logs"
    d.mkdir(parents=True, exist_ok=True)
    return d


def start_server(port: int, log_path: Path) -> subprocess.Popen:
    if FROZEN:
        cmd = [sys.executable, SERVER_FLAG, str(port), str(os.getpid())]
    else:
        cmd = [sys.executable, str(Path(__file__).resolve()), SERVER_FLAG, str(port), str(os.getpid())]
    flags = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
    log = open(log_path, "w", encoding="utf-8", errors="replace")
    return subprocess.Popen(cmd, cwd=str(CODE_DIR), stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT,
                            creationflags=flags)


def wait_until_ready(port: int, proc: subprocess.Popen) -> bool:
    url = f"http://127.0.0.1:{port}/_stcore/health"
    end = time.time() + START_TIMEOUT
    while time.time() < end:
        if proc.poll() is not None:                       # the server stopped with an error
            return False
        try:
            with urllib.request.urlopen(url, timeout=2) as r:
                if r.status == 200:
                    return True
        except Exception:
            pass
        time.sleep(0.4)
    return False


def stop_server(proc: subprocess.Popen):
    if proc.poll() is None:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()


LOADING_HTML = """<!doctype html><html><head><meta charset="utf-8"><style>
html,body{height:100%;margin:0;background:#F5F6F8;color:#15191D;font-family:"Segoe UI",system-ui,sans-serif}
@media (prefers-color-scheme:dark){html,body{background:#151917;color:#E6E3DA}}
.w{height:100%;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:14px}
h1{font-family:"Segoe UI",system-ui,sans-serif;font-weight:700;font-size:34px;margin:0;letter-spacing:.5px}
p{margin:0;opacity:.7;font-size:14px}
.bar{width:180px;height:3px;background:rgba(127,127,127,.25);border-radius:3px;overflow:hidden}
.bar i{display:block;width:40%;height:100%;background:#3E8E68;animation:m 1.1s ease-in-out infinite}
@keyframes m{0%{transform:translateX(-100%)}100%{transform:translateX(250%)}}
</style></head><body><div class="w"><h1>IPECS</h1><div class="bar"><i></i></div>
<p>Starting&hellip;</p></div></body></html>"""


def error_html(log_path: Path) -> str:
    try:
        tail = "".join(log_path.read_text(encoding="utf-8", errors="replace").splitlines(True)[-25:])
    except Exception:
        tail = ""
    return ("<!doctype html><html><head><meta charset='utf-8'></head>"
            "<body style='font-family:Segoe UI,system-ui,sans-serif;padding:28px;background:#F5F6F8;color:#15191D'>"
            "<h2 style='font-family:Georgia,serif'>IPECS could not start</h2>"
            f"<p>The details are saved in <code>{html.escape(str(log_path))}</code>.</p>"
            f"<pre style='white-space:pre-wrap;font-size:12px;background:#fff;padding:12px;border:1px solid #ddd'>"
            f"{html.escape(tail)}</pre></body></html>")


def main():
    port = _free_port()
    log_path = _log_dir() / "ipecs_server.log"
    proc = start_server(port, log_path)
    url = f"http://127.0.0.1:{port}/"

    try:
        import webview
    except ImportError:                                   # pywebview missing: fall back to the normal browser
        import webbrowser
        if wait_until_ready(port, proc):
            webbrowser.open(url)
        try:
            proc.wait()
        finally:
            stop_server(proc)
        return

    try:
        webview.settings["ALLOW_DOWNLOADS"] = True        # PDF / Excel reports from st.download_button
    except Exception:
        pass
    window = webview.create_window(APP_TITLE, html=LOADING_HTML, width=1280, height=820, min_size=(960, 640))

    def _load():
        if wait_until_ready(port, proc):
            window.load_url(url)
        else:
            window.load_html(error_html(log_path))

    storage = log_path.parent.parent / "window"          # keeps the chosen theme (light / dark) between starts
    try:
        webview.start(_load, private_mode=False, storage_path=str(storage))
    finally:
        stop_server(proc)


if __name__ == "__main__":
    if len(sys.argv) >= 4 and sys.argv[1] == SERVER_FLAG:
        run_server(sys.argv[2], int(sys.argv[3]))
    else:
        main()
