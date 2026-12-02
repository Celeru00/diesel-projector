import os
import socket
import subprocess
import sys
import time
import urllib.request
import webbrowser
from pathlib import Path

APP = Path(__file__).with_name("app.py")
TITLE = "Diesel Forecast Dashboard"
THEME = {
    "theme.base": "light",
    "theme.primaryColor": "#257de0",
    "theme.backgroundColor": "#f9f9f9",
    "theme.secondaryBackgroundColor": "#ffffff",
    "theme.textColor": "#191919",
}


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def start_server(port: int) -> subprocess.Popen:
    args = [
        sys.executable,
        "-m",
        "fuelcast.interface.dashboard.server",
        str(os.getpid()),
        str(APP),
        "--server.headless=true",
        f"--server.port={port}",
        "--server.address=127.0.0.1",
        "--browser.gatherUsageStats=false",
        "--client.toolbarMode=minimal",
        *(f"--{k}={v}" for k, v in THEME.items()),
    ]
    return subprocess.Popen(args, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)


def wait_until_ready(url: str, proc: subprocess.Popen, timeout: float = 60.0) -> None:
    deadline = time.time() + timeout
    while time.time() < deadline:
        if proc.poll() is not None:
            raise RuntimeError(f"Dashboard server exited: {proc.stderr.read().decode(errors='replace')[-2000:]}")
        try:
            with urllib.request.urlopen(f"{url}/_stcore/health", timeout=1) as r:
                if r.status == 200:
                    return
        except OSError:
            time.sleep(0.3)
    raise TimeoutError("Dashboard server did not start within 60 seconds")


def open_window(url: str) -> bool:
    try:
        import webview
    except ImportError:
        return False
    try:
        webview.create_window(TITLE, url, width=1440, height=920, min_size=(960, 640))
        webview.start()
    except Exception:
        return False
    return True


def launch(browser: bool = False) -> None:
    port = free_port()
    url = f"http://127.0.0.1:{port}"
    proc = start_server(port)
    try:
        wait_until_ready(url, proc)
        print(f"Dashboard running at {url}", flush=True)
        if browser or not open_window(url):
            webbrowser.open(url)
            print("Opened in your browser. Press Ctrl+C to stop.")
            proc.wait()
    except KeyboardInterrupt:
        pass
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()
