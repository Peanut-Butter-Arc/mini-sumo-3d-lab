#!/usr/bin/env python3
"""
Standalone Windows Desktop Launcher for Mini-Sumo 3D Lab v3.4.1.
- Zero Python required when frozen with PyInstaller.
- Zero hangs: waits for `/health` == 200 before opening the UI window.
- Hardware-accelerated GPU window via Edge/Chrome `--app=` mode with high-performance
  discrete GPU flags (`--force-high-performance-gpu`, `--use-angle=d3d11`, `--enable-webgl`).
- Auto-picks free local ports if 8765/8766 are already occupied.
- Cleanly shuts down the MuJoCo backend & HardwareBridge when the app window closes.
"""

from __future__ import annotations

import asyncio
import json
import os
import shutil
import socket
import subprocess
import sys
import threading
import time
import traceback
import urllib.request
import webbrowser
from pathlib import Path

APP_VERSION = "3.4.1"
LOG_DIR = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "MiniSumo3DLab"
LOG_DIR.mkdir(parents=True, exist_ok=True)
LOG_FILE = LOG_DIR / "launcher.log"


def _log(msg: str) -> None:
    try:
        with LOG_FILE.open("a", encoding="utf-8") as f:
            f.write(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {msg}\n")
    except Exception:
        pass


def _msgbox(title: str, text: str, flags: int = 0x10) -> None:
    if sys.platform == "win32":
        try:
            import ctypes
            ctypes.windll.user32.MessageBoxW(0, text, title, flags)
            return
        except Exception:
            pass
    print(f"[{title}] {text}")


def _port_free(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            s.bind(("127.0.0.1", port))
            return True
        except OSError:
            return False


def _probe_existing_app(http_port: int = 8765) -> dict | None:
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{http_port}/health", timeout=0.6) as resp:
            d = json.loads(resp.read().decode("utf-8"))
            if d.get("app") == "Mini-Sumo-3D-Lab":
                return d
    except Exception:
        return None
    return None


def _pick_ports(allow_default: bool = True) -> tuple[int, int]:
    if allow_default and _port_free(8765) and _port_free(8766):
        return (8765, 8766)
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s1, socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s2:
        s1.bind(("127.0.0.1", 0))
        s2.bind(("127.0.0.1", 0))
        return (s1.getsockname()[1], s2.getsockname()[1])


def _find_chromium_browser() -> str | None:
    candidates = [
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        shutil.which("msedge") or "",
        shutil.which("chrome") or "",
    ]
    for c in candidates:
        if c and Path(c).is_file():
            return c
    return None


def _open_app_window(url: str) -> subprocess.Popen | None:
    browser = _find_chromium_browser()
    if not browser:
        webbrowser.open(url)
        return None
    profile_dir = LOG_DIR / "app_profile"
    profile_dir.mkdir(parents=True, exist_ok=True)
    args = [
        browser,
        f"--app={url}",
        f"--user-data-dir={profile_dir}",
        "--window-size=1480,920",
        "--no-first-run",
        "--no-default-browser-check",
        "--disable-extensions",
        "--enable-webgl",
        "--ignore-gpu-blocklist",
        "--enable-gpu-rasterization",
        "--enable-zero-copy",
        "--force-high-performance-gpu",
        "--use-angle=d3d11",
    ]
    _log(f"Launching GPU app window: {browser} {url}")
    return subprocess.Popen(args)


def main() -> None:
    _log(f"=== Mini-Sumo 3D Lab v{APP_VERSION} starting ===")
    if sys.platform == "win32":
        try:
            import ctypes
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            pass

    try:
        import server as sim_server
    except Exception as exc:
        err = traceback.format_exc()
        _log(err)
        _msgbox("Mini-Sumo 3D Lab — Error de inicio", f"No se pudo cargar el motor MuJoCo:\n{exc}\n\nLog: {LOG_FILE}")
        return

    existing = _probe_existing_app(8765)
    if existing and existing.get("version") == APP_VERSION:
        hp = int(existing.get("http_port", 8765))
        wp = int(existing.get("ws_port", 8766))
        url = f"http://127.0.0.1:{hp}/?v=13&ws={wp}"
        _log(f"Reusing existing v{APP_VERSION} backend at {url}")
        proc = _open_app_window(url)
        if proc:
            proc.wait()
        return

    if existing:
        _log(f"Detected older backend v{existing.get('version')} on :8765 — spawning isolated v{APP_VERSION} ports.")
    http_port, ws_port = _pick_ports(allow_default=(existing is None))
    stop_evt = threading.Event()
    srv_err: list[str] = []

    def _run_srv() -> None:
        try:
            asyncio.run(sim_server.main(http_port=http_port, ws_port=ws_port, stop_event=stop_evt))
        except Exception:
            srv_err.append(traceback.format_exc())
            _log("Server thread error:\n" + srv_err[-1])

    t = threading.Thread(target=_run_srv, daemon=True)
    t.start()

    # Wait cleanly until /health responds (never open a blank/hanging tab!)
    ready = False
    deadline = time.time() + 18.0
    while time.time() < deadline:
        if srv_err:
            break
        if _probe_existing_app(http_port):
            ready = True
            break
        time.sleep(0.1)

    if not ready:
        stop_evt.set()
        detail = srv_err[-1] if srv_err else "Tiempo de espera agotado iniciando MuJoCo."
        _msgbox("Mini-Sumo 3D Lab — Error", f"El servidor local no respondió:\n{detail[:600]}\n\nLog: {LOG_FILE}")
        return

    url = f"http://127.0.0.1:{http_port}/?v=13&ws={ws_port}"
    proc = _open_app_window(url)
    try:
        # Keep backend alive while app window runs OR while any WebSocket client is connected!
        # Survives Edge/Chrome IPC broker handoff where `proc.poll()` exits early.
        min_alive_until = time.time() + 18.0
        while t.is_alive():
            if proc is not None and proc.poll() is None:
                time.sleep(0.5)
                continue
            st = getattr(sim_server.main, "state", {"ws_clients": 0, "idle_since": time.time()})
            if st.get("ws_clients", 0) > 0:
                time.sleep(0.75)
                continue
            if time.time() < min_alive_until:
                time.sleep(0.5)
                continue
            idle_s = time.time() - (st.get("idle_since") or 0.0)
            if idle_s >= 10.0:
                break
            time.sleep(0.75)
    except KeyboardInterrupt:
        pass
    finally:
        _log("Window closed, shutting down backend cleanly.")
        stop_evt.set()
        t.join(timeout=2.5)


if __name__ == "__main__":
    main()
