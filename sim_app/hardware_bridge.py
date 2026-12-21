#!/usr/bin/env python3
"""
Local Hardware Bridge for Mini-Sumo 3D Lab (ESP32-C3 SuperMini real hardware).

Matches the exact protocol already implemented in `firmware/sumo_esp32_c3/sumo_esp32_c3.ino`:
  - USB-C Serial (115200 baud, requires optional `pyserial`):
      TX: `M <L> <R>\n` (-100..100), `S\n` (E-STOP), `RC\n`, `AUTO\n`, `STATUS\n`
      RX: `[NAME] VBAT=7.85V | L=0.50 R=0.50 | SL=1200 SR=1200 | I2C=1`
  - Wi-Fi AP HTTP (stdlib `urllib.request`, zero extra dependencies, e.g. `http://192.168.4.1`):
      GET `/api/cmd?l=<L>&r=<R>`
      GET `/api/mode?m=rc|auto|stop`
      GET `/api/status`

Runs in its own daemon thread so MuJoCo's 1 kHz loop never blocks on COM/HTTP timeouts,
and sends an immediate `STOP` (`M 0 0` + `S`) on disconnect or Emergency Stop.
"""

from __future__ import annotations

import json
import re
import threading
import time
import urllib.error
import urllib.request

try:
    import serial
    import serial.tools.list_ports
    HAS_PYSERIAL = True
except ImportError:
    serial = None
    HAS_PYSERIAL = False

_STATUS_RE = re.compile(
    r"\[(?P<name>[^\]]+)\]\s*VBAT=(?P<vbat>[-0-9.]+)V\s*\|\s*L=(?P<l>[-0-9.]+)\s*R=(?P<r>[-0-9.]+)\s*\|\s*SL=(?P<sl>\d+)\s*SR=(?P<sr>\d+)\s*\|\s*I2C=(?P<i2c>\d+)"
)


def list_serial_ports() -> list[dict]:
    if not HAS_PYSERIAL:
        return []
    out = []
    for p in serial.tools.list_ports.comports():
        out.append({
            "port": p.device,
            "desc": p.description or p.device,
        })
    return out


class HardwareBridge:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._stop_evt = threading.Event()
        self._thread: threading.Thread | None = None

        self.enabled = False
        self.transport = "none"   # none | serial | wifi
        self.target = ""          # COMx | http://192.168.4.1
        self.baud = 115200
        self.connected = False
        self.error = ""
        self.estop = False
        self.last_tx_ms = 0

        self._cmd_l = 0.0
        self._cmd_r = 0.0
        self._pending_mode: str | None = None
        self._ser = None
        self._last_status_t = 0.0
        self._telemetry = {
            "name": "",
            "vbat": 0.0,
            "usb": False,
            "mode": "DESCONECTADO",
            "l": 0.0,
            "r": 0.0,
            "sl": 0,
            "sr": 0,
            "i2c": False,
            "alert": "OK",
        }

    def connect(self, transport: str, target: str, baud: int = 115200) -> dict:
        self.disconnect()
        transport = (transport or "").lower().strip()
        target = (target or "").strip()

        if transport == "serial":
            if not HAS_PYSERIAL:
                self.error = "pyserial no instalado (pip install pyserial)"
                return self.snapshot()
            if not target:
                self.error = "Selecciona un puerto COM"
                return self.snapshot()
            try:
                ser = serial.Serial(target, int(baud), timeout=0.05, write_timeout=0.15)
                time.sleep(0.15)
                ser.reset_input_buffer()
                with self._lock:
                    self._ser = ser
                    self.transport = "serial"
                    self.target = target
                    self.baud = int(baud)
                    self.connected = True
                    self.enabled = True
                    self.estop = False
                    self.error = ""
                    self._pending_mode = "rc"
            except Exception as exc:
                self.error = f"Serial error: {exc}"
                return self.snapshot()

        elif transport == "wifi":
            url = target or "http://192.168.4.1"
            if not url.startswith("http://") and not url.startswith("https://"):
                url = "http://" + url
            url = url.rstrip("/")
            # Quick reachability probe (1.0 s timeout)
            try:
                with urllib.request.urlopen(f"{url}/api/status", timeout=1.0) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
                with self._lock:
                    self.transport = "wifi"
                    self.target = url
                    self.connected = True
                    self.enabled = True
                    self.estop = False
                    self.error = ""
                    self._telemetry.update(data)
                    self._pending_mode = "rc"
            except Exception as exc:
                self.error = f"Wi-Fi AP sin respuesta ({url}): {exc}"
                return self.snapshot()
        else:
            self.error = f"Transporte inválido: {transport}"
            return self.snapshot()

        self._stop_evt.clear()
        self._thread = threading.Thread(target=self._worker, daemon=True)
        self._thread.start()
        return self.snapshot()

    def disconnect(self) -> dict:
        self._stop_evt.set()
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=0.6)
        self._thread = None

        with self._lock:
            ser = self._ser
            tr = self.transport
            url = self.target
            self._ser = None
            self.connected = False
            self.enabled = False
            self.transport = "none"
            self._cmd_l = 0.0
            self._cmd_r = 0.0
            self._telemetry["mode"] = "DESCONECTADO"

        # Failsafe STOP
        if ser is not None:
            try:
                ser.write(b"M 0 0\nS\n")
                ser.flush()
            except Exception:
                pass
            try:
                ser.close()
            except Exception:
                pass
        elif tr == "wifi" and url:
            try:
                urllib.request.urlopen(f"{url}/api/mode?m=stop", timeout=0.35).read()
            except Exception:
                pass
        return self.snapshot()

    def set_drive(self, l: float, r: float) -> None:
        with self._lock:
            if self.estop:
                self._cmd_l = 0.0
                self._cmd_r = 0.0
                return
            self._cmd_l = max(-1.0, min(1.0, float(l)))
            self._cmd_r = max(-1.0, min(1.0, float(r)))

    def set_mode(self, mode: str) -> None:
        m = (mode or "stop").lower().strip()
        if m not in ("rc", "auto", "stop"):
            return
        with self._lock:
            self.estop = (m == "stop")
            if self.estop:
                self._cmd_l = 0.0
                self._cmd_r = 0.0
            self._pending_mode = m

    def trigger_estop(self) -> None:
        self.set_mode("stop")

    def snapshot(self) -> dict:
        with self._lock:
            return {
                "has_pyserial": HAS_PYSERIAL,
                "connected": self.connected,
                "enabled": self.enabled,
                "transport": self.transport,
                "target": self.target,
                "estop": self.estop,
                "error": self.error,
                "last_tx_ms": self.last_tx_ms,
                "telemetry": dict(self._telemetry),
            }

    def _worker(self) -> None:
        while not self._stop_evt.is_set():
            t0 = time.perf_counter()
            with self._lock:
                tr = self.transport
                url = self.target
                ser = self._ser
                l_val = int(round(self._cmd_l * 100.0))
                r_val = int(round(self._cmd_r * 100.0))
                pm = self._pending_mode
                self._pending_mode = None
                estop = self.estop

            if tr == "serial" and ser is not None:
                try:
                    if pm == "stop" or estop:
                        ser.write(b"M 0 0\nS\n")
                    elif pm == "rc":
                        ser.write(b"RC\n")
                    elif pm == "auto":
                        ser.write(b"AUTO\n")
                    if not estop and pm != "auto":
                        ser.write(f"M {l_val} {r_val}\n".encode("ascii"))
                    if (t0 - self._last_status_t) >= 0.25:
                        ser.write(b"STATUS\n")
                        self._last_status_t = t0
                    ser.flush()
                    # Read any pending status lines
                    while ser.in_waiting:
                        line = ser.readline().decode("utf-8", errors="ignore").strip()
                        m = _STATUS_RE.search(line)
                        if m:
                            with self._lock:
                                vbat = float(m.group("vbat"))
                                self._telemetry.update({
                                    "name": m.group("name"),
                                    "vbat": vbat,
                                    "usb": vbat < 3.0,
                                    "mode": "PARO" if estop else "RC",
                                    "l": float(m.group("l")),
                                    "r": float(m.group("r")),
                                    "sl": int(m.group("sl")),
                                    "sr": int(m.group("sr")),
                                    "i2c": m.group("i2c") == "1",
                                    "alert": "CORTE_BAT" if (3.0 <= vbat < 6.4) else ("BAT_BAJA" if (3.0 <= vbat < 6.8) else "OK"),
                                })
                        elif "OK STOP" in line:
                            with self._lock:
                                self._telemetry["mode"] = "PARO"
                        elif "OK AUTO" in line:
                            with self._lock:
                                self._telemetry["mode"] = "AUTO"
                    with self._lock:
                        self.last_tx_ms = int(time.time() * 1000)
                except Exception as exc:
                    with self._lock:
                        self.error = f"Desconexión serial: {exc}"
                        self.connected = False
                        self.enabled = False
                    break

            elif tr == "wifi" and url:
                try:
                    if pm:
                        urllib.request.urlopen(f"{url}/api/mode?m={pm}", timeout=0.45).read()
                    if not estop:
                        urllib.request.urlopen(f"{url}/api/cmd?l={l_val}&r={r_val}", timeout=0.35).read()
                    if (t0 - self._last_status_t) >= 0.30:
                        with urllib.request.urlopen(f"{url}/api/status", timeout=0.45) as resp:
                            data = json.loads(resp.read().decode("utf-8"))
                        with self._lock:
                            self._telemetry.update(data)
                        self._last_status_t = t0
                    with self._lock:
                        self.last_tx_ms = int(time.time() * 1000)
                except Exception as exc:
                    with self._lock:
                        self.error = f"Wi-Fi error: {exc}"

            dt = time.perf_counter() - t0
            time.sleep(max(0.015, 0.050 - dt))  # ~20 Hz command rate (< 600 ms firmware watchdog!)
