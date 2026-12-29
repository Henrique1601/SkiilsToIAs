#!/usr/bin/env python3
"""Instant desktop launcher for SkiilsToIAs Telemetry (WebView2/Edge App Mode, zero Rust needed)."""

from __future__ import annotations

import shutil
import socket
import subprocess
import sys
import time
import urllib.request
import webbrowser
from pathlib import Path

APP_DIR = Path(__file__).resolve().parent
REPO_ROOT = APP_DIR.parent.parent
DASHBOARD_SCRIPT = REPO_ROOT / "scripts" / "dashboard.py"


def find_free_port(preferred: int = 8765) -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        if s.connect_ex(("127.0.0.1", preferred)) != 0:
            return preferred
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def wait_for_health(url: str, timeout: float = 8.0) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            with urllib.request.urlopen(f"{url}/api/summary", timeout=1.0) as resp:
                if resp.status == 200:
                    return True
        except Exception:
            time.sleep(0.2)
    return False


def main() -> int:
    port = find_free_port(8765)
    url = f"http://127.0.0.1:{port}"
    proc = subprocess.Popen(
        [sys.executable, str(DASHBOARD_SCRIPT), "--host", "127.0.0.1", "--port", str(port)],
        cwd=str(REPO_ROOT),
    )
    if not wait_for_health(url):
        print(f"Falha ao iniciar servidor local em {url}", file=sys.stderr)
        proc.terminate()
        return 1

    edge = shutil.which("msedge") or r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
    if Path(edge).exists():
        print(f"Abrindo SkiilsToIAs Telemetry em modo App Desktop: {url}")
        subprocess.Popen([edge, f"--app={url}", "--window-size=1280,820"])
    else:
        print(f"Abrindo SkiilsToIAs Telemetry no navegador: {url}")
        webbrowser.open(url)

    print("Pressione Ctrl+C neste terminal para encerrar o servidor local.")
    try:
        proc.wait()
    except KeyboardInterrupt:
        proc.terminate()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
