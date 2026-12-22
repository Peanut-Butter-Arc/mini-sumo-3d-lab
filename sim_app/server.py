#!/usr/bin/env python3
"""
Interactive 3D Mini-Sumo Simulator Server v2 (MuJoCo 4.2.0 + Coupled Electrical/Thermal ODE)
Bug fixes & realism upgrades:
  1. FIXED CRITICAL FRICTION BUG: Dohyo now has `priority="0" friction="0.01"` and every tire
     has `priority="1" friction="{mu}"`, so PLA (0.35), TPU (0.65), O-ring (0.95), and
     Silicone 15A/20A/30A (1.65/1.45/1.25) produce 100% authentic MuJoCo traction & slip!
  2. Live contact spark impulses streamed directly from MuJoCo `data.contact`.
  3. Real KO / Round Winner detection, Scoreboard (J1 vs J2), post-KO motor cutoff,
     and smart AI that never drives blindly off the Dohyo after winning.
  4. 3 selectable AI strategies (Agresivo, Flanqueo/Feint, Defensivo) + anti-stall pivot.
  5. Live Wheel Slip %, Pushing Power (W), RPM, and exact Blade Clearance (mm) telemetry.
  6. Unclamped inductive voltage overshoot (TVS-capped at V_oc + 2.5 V) to reveal real
     C_BULK1 = 0 uF spikes on the oscilloscope!
  7. Animated MG90S servo flipper angle for Mark 8.4 (drops from 0° to 58° at fight start).
  8. Configurable simulation speed (0.5x / 1x / 2x) + J1 <-> J2 instant swap.
"""

from __future__ import annotations

import asyncio
import http.server
import json
import math
import mimetypes
import os
import platform
import socketserver
import sys
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path

import mujoco
import numpy as np
import websockets

from hardware_bridge import HAS_PYSERIAL, HardwareBridge, list_serial_ports

if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
    APP_DIR = Path(sys._MEIPASS)
else:
    APP_DIR = Path(__file__).resolve().parent
HTTP_PORT = 8765
WS_PORT = 8766


def detect_system_hw() -> dict:
    cpu = platform.processor() or os.environ.get("PROCESSOR_IDENTIFIER", "CPU x64")
    threads = os.cpu_count() or 1
    ram_gb = 0.0
    gpu = ""
    if sys.platform == "win32":
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\CentralProcessor\0") as k:
                cpu = str(winreg.QueryValueEx(k, "ProcessorNameString")[0]).strip()
        except Exception:
            pass
        try:
            import ctypes
            class MEMORYSTATUSEX(ctypes.Structure):
                _fields_ = [
                    ("dwLength", ctypes.c_ulong),
                    ("dwMemoryLoad", ctypes.c_ulong),
                    ("ullTotalPhys", ctypes.c_ulonglong),
                    ("ullAvailPhys", ctypes.c_ulonglong),
                    ("ullTotalPageFile", ctypes.c_ulonglong),
                    ("ullAvailPageFile", ctypes.c_ulonglong),
                    ("ullTotalVirtual", ctypes.c_ulonglong),
                    ("ullAvailVirtual", ctypes.c_ulonglong),
                    ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
                ]
            ms = MEMORYSTATUSEX()
            ms.dwLength = ctypes.sizeof(ms)
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(ms)):
                ram_gb = round(ms.ullTotalPhys / (1024 ** 3), 1)
        except Exception:
            pass
    return {"cpu": cpu, "threads": threads, "ram_gb": ram_gb, "gpu": gpu}


SYS_HW = detect_system_hw()

V1_META = json.loads((APP_DIR / "assets" / "v1_physics.json").read_text(encoding="utf-8"))
V1_COL_DIR = str((APP_DIR / "assets" / "v1_col").resolve()).replace("\\", "/")
V2_META = json.loads((APP_DIR / "assets" / "v2_physics.json").read_text(encoding="utf-8"))
V2_COL_DIR = str((APP_DIR / "assets" / "v2_col").resolve()).replace("\\", "/")
M84_META = json.loads((APP_DIR / "assets" / "mark84_physics.json").read_text(encoding="utf-8"))
M84_COL_DIR = str((APP_DIR / "assets" / "mark84_col").resolve()).replace("\\", "/")


def _load_opt_meta(name: str):
    p = APP_DIR / "assets" / f"{name}_physics.json"
    cdir = str((APP_DIR / "assets" / f"{name}_col").resolve()).replace("\\", "/")
    return (json.loads(p.read_text(encoding="utf-8")), cdir) if p.exists() else (None, cdir)


V3_LIMPIO_META, V3_LIMPIO_COL_DIR = _load_opt_meta("v3_2wd_limpio")
V3_ALAS_META, V3_ALAS_COL_DIR = _load_opt_meta("v3_2wd_alas")
V3_ARRIBA_META, V3_ARRIBA_COL_DIR = _load_opt_meta("v3_2wd_arriba")
V3_GARRAS_META, V3_GARRAS_COL_DIR = _load_opt_meta("v3_4wd_garras")

V3_META_MAP = {
    "v3_2wd_limpio": (V3_LIMPIO_META, V3_LIMPIO_COL_DIR),
    "v3_2wd_alas":   (V3_ALAS_META,   V3_ALAS_COL_DIR),
    "v3_2wd_arriba": (V3_ARRIBA_META, V3_ARRIBA_COL_DIR),
    "v3_4wd_garras": (V3_GARRAS_META, V3_GARRAS_COL_DIR),
}

EXT_ROBOT_KEYS = (
    "cytron_mddrc5",
    "at4ni_atani",
    "jlukas_dodeca",
    "celiobenj_gear24",
    "manuel_robosumo",
    "soldado_raso",
    "ze_pequeno",
    "mini_kaisei",
)
EXT_META_MAP = {k: _load_opt_meta(k) for k in EXT_ROBOT_KEYS}
V3_META_MAP.update({k: v for k, v in EXT_META_MAP.items() if v[0] is not None})

SOLO_MODES = ("solo_p1", "bench_push", "bench_accel", "bench_wings")

mimetypes.add_type("model/gltf-binary", ".glb")
mimetypes.add_type("application/javascript", ".js")
mimetypes.add_type("image/png", ".png")

# ── CATALOGS ─────────────────────────────────────────────────────────────
TIRE_COMPOUNDS = {
    "silicone_15a": {"label": "Silicón Shore 15A", "mu": 1.65, "color": "#00c4b4", "roll": 0.012, "rough": 0.85},
    "silicone_20a": {"label": "Silicón Shore 20A", "mu": 1.45, "color": "#00a896", "roll": 0.009, "rough": 0.80},
    "silicone_30a": {"label": "Silicón Shore 30A", "mu": 1.25, "color": "#1f8a9c", "roll": 0.007, "rough": 0.72},
    "rubber_oring": {"label": "O-ring de goma",    "mu": 0.95, "color": "#343a42", "roll": 0.006, "rough": 0.68},
    "tpu_95a":      {"label": "TPU 95A impreso",   "mu": 0.65, "color": "#d97706", "roll": 0.005, "rough": 0.55},
    "pla_smooth":   {"label": "PLA liso impreso",  "mu": 0.35, "color": "#94a3b8", "roll": 0.003, "rough": 0.30},
}

MOTOR_PRESETS = {
    "tt_1_48":        {"label": "TT Amarillo 1:48 (6V)",     "r_a": 4.60, "l_a": 1.5e-3, "v_brush": 0.60, "k_e": 0.258, "eta": 0.38, "strip_nm": 0.160},
    "tt_1_120":       {"label": "TT Amarillo 1:120 (6V)",    "r_a": 4.60, "l_a": 1.5e-3, "v_brush": 0.60, "k_e": 0.560, "eta": 0.36, "strip_nm": 0.314},
    "n20_metal":      {"label": "N20 Metal 300 RPM (6V)",    "r_a": 3.20, "l_a": 0.9e-3, "v_brush": 0.50, "k_e": 0.215, "eta": 0.62, "strip_nm": 0.637},
    "jsumo_core":     {"label": "JSumo Core (Mark 8.4 / 2S)", "r_a": 2.60, "l_a": 0.8e-3, "v_brush": 0.50, "k_e": 0.118, "eta": 0.66, "strip_nm": 0.450},
    "jsumo_core_6v4": {"label": "JSumo Core 6V 400 RPM",     "r_a": 1.88, "l_a": 0.7e-3, "v_brush": 0.45, "k_e": 0.128, "eta": 0.72, "strip_nm": 0.420},
    "gm25_12v_580":   {"label": "Cytron GM25 12V 580 RPM",   "r_a": 0.95, "l_a": 0.6e-3, "v_brush": 0.50, "k_e": 0.185, "eta": 0.72, "strip_nm": 1.800},
    "mg996r_360":     {"label": "MG996R 360° Servo",         "r_a": 2.80, "l_a": 2.0e-3, "v_brush": 0.50, "k_e": 0.850, "eta": 0.55, "strip_nm": 1.150},
}

DRIVER_PRESETS = {
    "tb6612_single":   {"label": "TB6612FNG (1 ch/motor)",    "short": "TB6612",  "r_drv": 0.50, "v_drop": 0.0, "i_cont": 1.2, "i_peak": 3.2,  "t_shut": 155.0, "r_th": 65.0, "r_prot": 0.0635, "i_bus_max": 8.0},
    "tb6612_parallel": {"label": "2× TB6612FNG (paralelo)",   "short": "TB6612×2","r_drv": 0.25, "v_drop": 0.0, "i_cont": 2.4, "i_peak": 6.4,  "t_shut": 155.0, "r_th": 65.0, "r_prot": 0.0635, "i_bus_max": 8.0},
    "mddrc5":          {"label": "Cytron MDDRC5 (5A/20A)",    "short": "MDDRC5",  "r_drv": 0.08, "v_drop": 0.0, "i_cont": 5.0, "i_peak": 20.0, "t_shut": 160.0, "r_th": 24.0, "r_prot": 0.0200, "i_bus_max": 20.0},
    "l298n":           {"label": "L298N BJT (−2.2 V caída)",  "short": "L298N",   "r_drv": 0.35, "v_drop": 2.2, "i_cont": 2.0, "i_peak": 3.0,  "t_shut": 145.0, "r_th": 35.0, "r_prot": 0.0200, "i_bus_max": 6.0},
    "drv8871_dual":    {"label": "2× DRV8871DDA (3.6A/ch)",   "short": "DRV8871", "r_drv": 0.56, "v_drop": 0.0, "i_cont": 3.6, "i_peak": 3.6,  "t_shut": 175.0, "r_th": 38.0, "r_prot": 0.0200, "i_bus_max": 10.0},
}

BATTERY_PRESETS = {
    "lipo_80":        {"label": "LiPo 2S 30C (8.0V)",          "v_oc": 8.0,  "r_bat": 0.045},
    "lipo_2s_xl6009": {"label": "LiPo 2S + XL6009 Boost (8V)", "v_oc": 8.0,  "r_bat": 0.140},
    "lipo_3s_111":    {"label": "LiPo 3S 11.1V (11.8V carg.)", "v_oc": 11.8, "r_bat": 0.055},
    "lipo_3s_124":    {"label": "LiPo 3S Full (12.4V)",        "v_oc": 12.4, "r_bat": 0.050},
    "lipo_66":        {"label": "LiPo 2S Baja (6.6V)",         "v_oc": 6.6,  "r_bat": 0.080},
    "18650_bad":      {"label": "18650 Baratas (0.35Ω)",       "v_oc": 7.2,  "r_bat": 0.350},
}

ROBOT_SPECS = {
    "v1": {
        "label": "V1 · 4WD",
        "short": "V1 4WD",
        "source": "Build123d CAD",
        "desc": "4 motores TT, PCB elevada y gran tracción en los 4 ejes.",
        "glb": "./assets/v1_body.glb",
        "flipper_glb": None,
        "thumb": "./assets/thumb_v1.png",
        "num_motors": 4,
        "parallel_tb_ch": False,
        "chassis_half_w_mm": 34.0,
        "base_wheel_d_mm": 32.0,
        "base_wheel_w_mm": 16.0,
        "base_blade_gap_mm": 0.00,
        "base_wheel_g": 10.5,
        "default_ballast_g": 11.0,
        "body_g": 412.0,
        "wings_g": 0.0,
        "default_motor": "tt_1_48",
        "default_compound": "silicone_15a",
        "axles": [[0.0213, +1], [-0.0217, +1], [0.0213, -1], [-0.0217, -1]],
        "accent": "#ef4444",
        "stats": {"traccion": 92, "empuje": 86, "velocidad": 60, "estabilidad": 80, "eficiencia": 58},
    },
    "v2": {
        "label": "V2 · 2WD Inclinado",
        "short": "V2 2WD",
        "source": "Build123d CAD",
        "desc": "Cuña 22°, Ø32 mm + silicón 15A, 100 mm ancho, filo 0.00 mm y lastre acero frontal.",
        "glb": "./assets/v2_body.glb",
        "flipper_glb": None,
        "thumb": "./assets/thumb_v2.png",
        "num_motors": 2,
        "parallel_tb_ch": True,
        "chassis_half_w_mm": 32.5,
        "base_wheel_d_mm": 32.0,
        "base_wheel_w_mm": 17.5,
        "base_blade_gap_mm": 0.00,
        "base_wheel_g": 12.0,
        "default_ballast_g": 20.0,
        "body_g": 434.0,
        "default_motor": "tt_1_48",
        "default_compound": "silicone_15a",
        "axles": [[-0.0177, +1], [-0.0177, -1]],
        "accent": "#14b8a6",
        "stats": {"traccion": 90, "empuje": 91, "velocidad": 62, "estabilidad": 96, "eficiencia": 92},
    },
    "mark84": {
        "label": "Mark 8.4 · SolidWorks",
        "short": "Mark 8.4",
        "source": "SolidWorks 2025",
        "desc": "Sólidos B-Rep reales, alas laterales con engranes (eje X) + servo MG90S real (1.8 kg·cm) y 2× JSumo Core.",
        "glb": "./assets/mark84_body.glb",
        "wing_r_glb": "./assets/mark84_wing_r.glb",
        "wing_l_glb": "./assets/mark84_wing_l.glb",
        "pivot_r_m": M84_META["pivot_r_m"],
        "pivot_l_m": M84_META["pivot_l_m"],
        "thumb": "./assets/thumb_mark84.png",
        "num_motors": 2,
        "parallel_tb_ch": False,
        "chassis_half_w_mm": 27.0,
        "base_wheel_d_mm": 30.0,
        "base_wheel_w_mm": 21.6,
        "base_blade_gap_mm": 0.00,
        "base_wheel_g": 16.0,
        "default_ballast_g": 12.0,
        "body_g": M84_META["body_total_incl_wings_est_g"],
        "default_motor": "jsumo_core",
        "default_compound": "silicone_20a",
        "axles": [[-0.03558, +1], [-0.03558, -1]],
        "accent": "#f97316",
        "stats": {"traccion": 90, "empuje": 92, "velocidad": 90, "estabilidad": 84, "eficiencia": 68},
    },
    "v3_2wd_limpio": {
        "label": "V3 · 2WD Limpio",
        "short": "V3 Limpio",
        "source": "PCB V2 94×36",
        "desc": "Cuña 20° Ø32 mm + silicón 15A, 100 mm ancho, filo 0.00 mm y 72 g acero frontal.",
        "glb": "./assets/v3_2wd_limpio_body.glb",
        "flipper_glb": None,
        "thumb": "./assets/thumb_v3_2wd_limpio.png",
        "num_motors": 2,
        "parallel_tb_ch": True,
        "chassis_half_w_mm": 32.5,
        "base_wheel_d_mm": 32.0,
        "base_wheel_w_mm": 17.5,
        "base_blade_gap_mm": 0.00,
        "base_wheel_g": 12.0,
        "default_ballast_g": 20.0,
        "body_g": 434.0,
        "default_motor": "tt_1_48",
        "default_compound": "silicone_15a",
        "axles": [[-0.0177, +1], [-0.0177, -1]],
        "accent": "#38bdf8",
        "wing_axis": None,
        "wing_max_deg": 0.0,
        "stats": {"traccion": 92, "empuje": 92, "velocidad": 64, "estabilidad": 98, "eficiencia": 95},
    },
    "v3_2wd_alas": {
        "label": "V3 · 2WD Alas",
        "short": "V3 Alas",
        "source": "PCB V2 + MG90S",
        "desc": "2WD Ø32 mm + silicón 15A, filo 0.00 mm, 62 g acero frontal y alas hasta 133 mm.",
        "glb": "./assets/v3_2wd_alas_body.glb",
        "wing_r_glb": "./assets/v3_2wd_alas_wing_r.glb",
        "wing_l_glb": "./assets/v3_2wd_alas_wing_l.glb",
        "pivot_r_m": (V3_ALAS_META["pivot_r_m"] if V3_ALAS_META else [0.0455, -0.018, 0.0293]),
        "pivot_l_m": (V3_ALAS_META["pivot_l_m"] if V3_ALAS_META else [0.0455, 0.018, 0.0293]),
        "wing_axis": "z",
        "wing_max_deg": 62.0,
        "thumb": "./assets/thumb_v3_2wd_alas.png",
        "num_motors": 2,
        "parallel_tb_ch": True,
        "chassis_half_w_mm": 32.5,
        "base_wheel_d_mm": 32.0,
        "base_wheel_w_mm": 17.5,
        "base_blade_gap_mm": 0.00,
        "base_wheel_g": 12.0,
        "default_ballast_g": 20.0,
        "body_g": (V3_ALAS_META["target_body_g"] if V3_ALAS_META else 399.7),
        "wings_g": (V3_ALAS_META.get("wings_total_g", 0.0) if V3_ALAS_META else 34.3),
        "default_motor": "tt_1_48",
        "default_compound": "silicone_15a",
        "axles": [[-0.0190, +1], [-0.0190, -1]],
        "accent": "#06b6d4",
        "stats": {"traccion": 90, "empuje": 90, "velocidad": 62, "estabilidad": 95, "eficiencia": 86},
    },
    "v3_2wd_arriba": {
        "label": "DELTA APEX · v3.7",
        "short": "DELTA APEX",
        "source": "GT3 · Cuña Alta 25mm",
        "desc": "Pesos COTS fijos (TT 29g, LiPo 50g), 45/112 g acero, cuña alta, cola GT3 y logo 3D (498 g).",
        "glb": "./assets/v3_2wd_arriba_body.glb",
        "wing_r_glb": "./assets/v3_2wd_arriba_wing_r.glb",
        "wing_l_glb": "./assets/v3_2wd_arriba_wing_l.glb",
        "pivot_r_m": (V3_ARRIBA_META["pivot_r_m"] if V3_ARRIBA_META else [0.0468, -0.018, 0.0310]),
        "pivot_l_m": (V3_ARRIBA_META["pivot_l_m"] if V3_ARRIBA_META else [0.0468, 0.018, 0.0310]),
        "wing_axis": "x",
        "wing_max_deg": 90.0,
        "thumb": "./assets/thumb_v3_2wd_arriba.png",
        "num_motors": 2,
        "parallel_tb_ch": True,
        "chassis_half_w_mm": 32.5,
        "base_wheel_d_mm": 32.0,
        "base_wheel_w_mm": 17.5,
        "base_blade_gap_mm": 0.00,
        "base_wheel_g": 12.0,
        "default_ballast_g": 20.0,
        "body_g": (V3_ARRIBA_META["target_body_g"] if V3_ARRIBA_META else 410.0),
        "wings_g": (V3_ARRIBA_META.get("wings_total_g", 0.0) if V3_ARRIBA_META else 24.0),
        "default_motor": "tt_1_48",
        "default_compound": "silicone_15a",
        "axles": [[-0.0200, +1], [-0.0200, -1]],
        "accent": "#a855f7",
        "stats": {"traccion": 89, "empuje": 90, "velocidad": 60, "estabilidad": 92, "eficiencia": 84},
    },
    "v3_4wd_garras": {
        "label": "V3 · 4WD Garras",
        "short": "V3 Garras",
        "source": "PCB V2 + MG90S",
        "desc": "4WD Ø32 mm + silicón 15A, 100 mm ancho, filo 0.00 mm, 56 g acero y garras 54 mm.",
        "glb": "./assets/v3_4wd_garras_body.glb",
        "wing_r_glb": "./assets/v3_4wd_garras_wing_r.glb",
        "wing_l_glb": "./assets/v3_4wd_garras_wing_l.glb",
        "pivot_r_m": (V3_GARRAS_META["pivot_r_m"] if V3_GARRAS_META else [0.0430, -0.018, 0.0437]),
        "pivot_l_m": (V3_GARRAS_META["pivot_l_m"] if V3_GARRAS_META else [0.0430, 0.018, 0.0437]),
        "wing_axis": "z",
        "wing_max_deg": 106.0,
        "thumb": "./assets/thumb_v3_4wd_garras.png",
        "num_motors": 4,
        "parallel_tb_ch": False,
        "chassis_half_w_mm": 34.0,
        "base_wheel_d_mm": 32.0,
        "base_wheel_w_mm": 16.0,
        "base_blade_gap_mm": 0.00,
        "base_wheel_g": 10.5,
        "default_ballast_g": 11.0,
        "body_g": (V3_GARRAS_META["target_body_g"] if V3_GARRAS_META else 399.5),
        "wings_g": (V3_GARRAS_META.get("wings_total_g", 0.0) if V3_GARRAS_META else 12.5),
        "default_motor": "tt_1_48",
        "default_compound": "silicone_15a",
        "axles": [[0.0213, +1], [-0.0217, +1], [0.0213, -1], [-0.0217, -1]],
        "accent": "#f43f5e",
        "stats": {"traccion": 95, "empuje": 90, "velocidad": 60, "estabilidad": 86, "eficiencia": 62},
    },
    # ── COMUNIDAD GITHUB (3 STL REALES + 5 PERFILES FW/DOCS) ─────────────
    "cytron_mddrc5": {
        "label": "Cytron MDDRC5 · 500g RC",
        "short": "Cytron 500g",
        "category": "comunidad",
        "asset_kind": "STL Real",
        "license": "Sin licencia explícita",
        "repo_url": "https://github.com/CytronTechnologies/mddrc5",
        "source": "STL Real · 3S 11.8V",
        "desc": "STL oficial Sumo500gRCBody+Bracket (+90° Z). Build oficial Cytron: MDDRC5 (5A/20A), 3S LiPo, 2× GM25 12V 580 RPM y ruedas Al+Sil Ø32×22 mm.",
        "hw_summary": "RC Rx · MDDRC5 (5A/20A) · 3S LiPo 11.8V · 2× GM25 12V 580RPM · Al+Sil Ø32×22 (21.5 g/par)",
        "fidelity_note": "STLs y specs oficiales del tutorial Cytron (R_a/k_e del motor derivados de datasheet SPG20HP-34K).",
        "glb": "./assets/cytron_mddrc5_body.glb",
        "thumb": "./assets/thumb_cytron_mddrc5.png",
        "num_motors": 2,
        "parallel_tb_ch": False,
        "base_chassis_w_mm": 99.0,
        "chassis_half_w_mm": 26.5,
        "base_wheel_d_mm": 32.0,
        "base_wheel_w_mm": 22.0,
        "base_blade_gap_mm": 0.00,
        "base_wheel_g": 10.75,
        "default_ballast_g": 20.0,
        "body_g": 436.5,
        "wings_g": 0.0,
        "default_motor": "gm25_12v_580",
        "default_driver": "mddrc5",
        "default_battery": "lipo_3s_111",
        "default_ramp_ms": 0.0,
        "default_compound": "silicone_20a",
        "axles": [[-0.032, +1], [-0.032, -1]],
        "accent": "#f97316",
        "stats": {"traccion": 94, "empuje": 98, "velocidad": 97, "estabilidad": 88, "eficiencia": 92},
    },
    "at4ni_atani": {
        "label": "AT4NI · ATANI PLA",
        "short": "ATANI",
        "category": "comunidad",
        "asset_kind": "STL Real",
        "license": "Sin licencia explícita",
        "repo_url": "https://github.com/AT4NI/Mini-Sumo",
        "source": "STL Real · Nano RC",
        "desc": "STL oficial AT2_3_ANT.STL (PLA + pala acero ref.). ATANI_RC.ino: Arduino Nano + puente H TB6612 (PWM 255/235, giro 150/255).",
        "hw_summary": "Arduino Nano · TB6612FNG (AI1/2/PWA) · 2S LiPo* · 2× N20 Metal* · Ø30×14* (*no en repo)",
        "fidelity_note": "STL y lógica PWM verificados; el repo no publica modelo exacto de motor, batería ni llanta (KETSINI usa DRV8871 para otros bots).",
        "glb": "./assets/at4ni_atani_body.glb",
        "thumb": "./assets/thumb_at4ni_atani.png",
        "num_motors": 2,
        "parallel_tb_ch": False,
        "base_chassis_w_mm": 97.0,
        "chassis_half_w_mm": 29.5,
        "base_wheel_d_mm": 30.0,
        "base_wheel_w_mm": 14.0,
        "base_blade_gap_mm": 0.00,
        "base_wheel_g": 12.0,
        "default_ballast_g": 20.0,
        "body_g": 434.0,
        "wings_g": 0.0,
        "default_motor": "n20_metal",
        "default_driver": "tb6612_single",
        "default_battery": "lipo_80",
        "default_ramp_ms": 0.0,
        "default_compound": "silicone_20a",
        "axles": [[-0.017, +1], [-0.017, -1]],
        "accent": "#ef4444",
        "stats": {"traccion": 85, "empuje": 82, "velocidad": 72, "estabilidad": 80, "eficiencia": 84},
    },
    "jlukas_dodeca": {
        "label": "JLukas · Dodecaedro",
        "short": "Dodeca",
        "category": "comunidad",
        "asset_kind": "STL Real",
        "license": "Sin licencia explícita",
        "repo_url": "https://github.com/jlukas1001/mini-sumo",
        "source": "STL Real · iBus RC",
        "desc": "STLs reales chasis + tapas dodecaedro (campeón Robotic People Fest). receptorRc.cpp: FlySky iBus + TB6612FNG (STBY=6) + rin_350 Ø35 mm.",
        "hw_summary": "Arduino + FlySky iBus · TB6612FNG (STBY=6) · 2S LiPo* · 2× JSumo Core* · Ø35×13.5 (rin_350.stl)",
        "fidelity_note": "STLs, rin Ø35 mm y driver TB6612 verificados en repo; motor y batería no especificados (estimado calibrable).",
        "glb": "./assets/jlukas_dodeca_body.glb",
        "thumb": "./assets/thumb_jlukas_dodeca.png",
        "num_motors": 2,
        "parallel_tb_ch": False,
        "base_chassis_w_mm": 82.8,
        "chassis_half_w_mm": 36.0,
        "base_wheel_d_mm": 35.0,
        "base_wheel_w_mm": 13.5,
        "base_blade_gap_mm": 1.40,
        "base_wheel_g": 14.0,
        "default_ballast_g": 18.0,
        "body_g": 434.0,
        "wings_g": 0.0,
        "default_motor": "jsumo_core",
        "default_driver": "tb6612_single",
        "default_battery": "lipo_80",
        "default_ramp_ms": 0.0,
        "default_compound": "silicone_20a",
        "axles": [[-0.003, +1], [-0.003, -1]],
        "accent": "#10b981",
        "stats": {"traccion": 86, "empuje": 84, "velocidad": 92, "estabilidad": 94, "eficiencia": 76},
    },
    "celiobenj_gear24": {
        "label": "GEAR 2024 · MG996R",
        "short": "GEAR 2024",
        "category": "comunidad",
        "asset_kind": "Perfil FW/Docs",
        "license": "Sin licencia explícita",
        "repo_url": "https://github.com/celiobenj/mini-sumo-robot-2024",
        "source": "FW · L298N/MG996R",
        "desc": "2º GEAR 2024 (UEA). README: ESP32 DevKit + Bluepad32 + 2× MG996R 360° + L298N (−2.2 V caída BJT real!) + buzzer piezo + 2S/3S LiPo.",
        "hw_summary": "ESP32 DevKit (Bluepad32) · L298N (−2.2V BJT) · 2S LiPo · 2× MG996R 360° · Buzzer piezo",
        "fidelity_note": "Hardware y caída real BJT L298N modelados según README/código; carcasa propia representativa (sin STL en repo).",
        "glb": "./assets/celiobenj_gear24_body.glb",
        "thumb": "./assets/thumb_celiobenj_gear24.png",
        "num_motors": 2,
        "parallel_tb_ch": False,
        "chassis_half_w_mm": 34.0,
        "base_wheel_d_mm": 36.0,
        "base_wheel_w_mm": 14.0,
        "base_blade_gap_mm": 0.00,
        "base_wheel_g": 15.0,
        "default_ballast_g": 20.0,
        "body_g": 426.0,
        "wings_g": 0.0,
        "default_motor": "mg996r_360",
        "default_driver": "l298n",
        "default_battery": "lipo_80",
        "default_ramp_ms": 0.0,
        "default_compound": "rubber_oring",
        "axles": [[-0.015, +1], [-0.015, -1]],
        "accent": "#3b82f6",
        "stats": {"traccion": 74, "empuje": 80, "velocidad": 28, "estabilidad": 88, "eficiencia": 46},
    },
    "manuel_robosumo": {
        "label": "RoboSumo · MDF+SLT20",
        "short": "RoboSumo",
        "category": "comunidad",
        "asset_kind": "DXF/Foto Ref.",
        "license": "Sin licencia explícita",
        "repo_url": "https://github.com/ManuelLopezB/RoboSumo",
        "source": "BOM Exacto · MDF",
        "desc": "BOM 100% documentado: MDF 5.5 mm corte láser, PIC16F877A + 4 MHz, TB6612FNG, XL6009 (8V boost), L7805, 2× JSumo Core 6V 400RPM, SLT20 33×20, 3× QTR-1RC, HC-05.",
        "hw_summary": "PIC16F877A + 4MHz · TB6612FNG · 2S+XL6009 8V+L7805 · 2× Core 6V 400RPM · SLT20 Ø33×20 · 3× QTR-1RC · HC-05",
        "fidelity_note": "Todos los componentes y potencias verificados del README/fotos/DXF; geometría 3D reconstruida fiel a fotos MDF 5.5 mm.",
        "glb": "./assets/manuel_robosumo_body.glb",
        "thumb": "./assets/thumb_manuel_robosumo.png",
        "num_motors": 2,
        "parallel_tb_ch": False,
        "chassis_half_w_mm": 29.5,
        "base_wheel_d_mm": 33.0,
        "base_wheel_w_mm": 20.0,
        "base_blade_gap_mm": 0.00,
        "base_wheel_g": 16.0,
        "default_ballast_g": 18.0,
        "body_g": 430.0,
        "wings_g": 0.0,
        "default_motor": "jsumo_core_6v4",
        "default_driver": "tb6612_single",
        "default_battery": "lipo_2s_xl6009",
        "default_ramp_ms": 0.0,
        "default_compound": "silicone_20a",
        "axles": [[-0.017, +1], [-0.017, -1]],
        "accent": "#0284c7",
        "stats": {"traccion": 90, "empuje": 89, "velocidad": 90, "estabilidad": 88, "eficiencia": 72},
    },
    "soldado_raso": {
        "label": "Soldado Raso · 3×ToF",
        "short": "Soldado",
        "category": "comunidad",
        "asset_kind": "Perfil FW/Docs",
        "license": "Sin licencia explícita",
        "repo_url": "https://github.com/mastromauro/SoldadoRaso",
        "source": "FW · 3× VL53L0X",
        "desc": "500 g auto: ESP32 + Bluepad32 + 3× VL53L0X ToF (0x30/31/32, XSHUT 25/33/32) + 2× QRE1113. Motores/driver/batería no publicados (estimado calibrable).",
        "hw_summary": "ESP32 (Bluepad32) · 3× VL53L0X ToF · 2× QRE1113 · TB6612* · 2S LiPo* · 2× N20 Metal* (*no en repo)",
        "fidelity_note": "Sensores VL53L0X/QRE1113 y MCU verificados en sketches; tren motriz no publicado (estimado calibrable).",
        "glb": "./assets/soldado_raso_body.glb",
        "thumb": "./assets/thumb_soldado_raso.png",
        "num_motors": 2,
        "parallel_tb_ch": False,
        "chassis_half_w_mm": 33.5,
        "base_wheel_d_mm": 32.0,
        "base_wheel_w_mm": 15.0,
        "base_blade_gap_mm": 0.00,
        "base_wheel_g": 12.0,
        "default_ballast_g": 20.0,
        "body_g": 432.0,
        "wings_g": 0.0,
        "default_motor": "n20_metal",
        "default_driver": "tb6612_single",
        "default_battery": "lipo_80",
        "default_ramp_ms": 0.0,
        "default_compound": "silicone_20a",
        "axles": [[-0.018, +1], [-0.018, -1]],
        "accent": "#84cc16",
        "stats": {"traccion": 86, "empuje": 85, "velocidad": 72, "estabilidad": 89, "eficiencia": 86},
    },
    "ze_pequeno": {
        "label": "ZePequeno · Winter XIII",
        "short": "ZePequeno",
        "category": "comunidad",
        "asset_kind": "Perfil FW/Docs",
        "license": "Sin licencia explícita",
        "repo_url": "https://github.com/MinervaBots/ZePequeno",
        "source": "FW · MinervaBots",
        "desc": "MinervaBots Winter XIII: 2× IR + 2× sensores borde + DIP-4 estrategias + LED + botón ON. constants.h: maxPWM=255, backPWM=150, arcPWM=80.",
        "hw_summary": "MCU (Teensy/AVR) · 2× IR · 2× Borde · DIP-4 · TB6612* · 2S LiPo* · 2× N20* (*propietario)",
        "fidelity_note": "Sensores, DIP-4 y perfil PWM/rampa extraídos de constants.h; tren motriz real de MinervaBots es privado (estimado calibrable).",
        "glb": "./assets/ze_pequeno_body.glb",
        "thumb": "./assets/thumb_ze_pequeno.png",
        "num_motors": 2,
        "parallel_tb_ch": False,
        "chassis_half_w_mm": 33.0,
        "base_wheel_d_mm": 30.0,
        "base_wheel_w_mm": 16.0,
        "base_blade_gap_mm": 0.00,
        "base_wheel_g": 12.0,
        "default_ballast_g": 20.0,
        "body_g": 432.0,
        "wings_g": 0.0,
        "default_motor": "n20_metal",
        "default_driver": "tb6612_single",
        "default_battery": "lipo_80",
        "default_ramp_ms": 140.0,
        "default_compound": "silicone_20a",
        "axles": [[-0.017, +1], [-0.017, -1]],
        "accent": "#eab308",
        "stats": {"traccion": 88, "empuje": 87, "velocidad": 70, "estabilidad": 92, "eficiencia": 86},
    },
    "mini_kaisei": {
        "label": "mini-Kaisei · BluePill",
        "short": "mini-Kaisei",
        "category": "comunidad",
        "asset_kind": "Perfil FW/Docs",
        "license": "MIT",
        "repo_url": "https://github.com/Raiden-Team/mini-Kaisei-BluePill-legacy",
        "source": "FW MIT · 9 Sensores",
        "desc": "Raiden Team (MIT, Robochallenge BR 2024 / RSM 2025): STM32F103 BluePill, TIM1 4ch PWM (0–1000), 9× dist + 4× línea + IR + bandera servo (TIM3).",
        "hw_summary": "STM32F103 BluePill · 2× DRV8871* · 9× Dist + 4× Línea + IR + Bandera Servo · 2S LiPo* · 2× Core* (*propietario)",
        "fidelity_note": "MCU, 9 sensores, 4 líneas, TIM1/TIM3 y bandera verificados (MIT); motores/batería/puente exactos son privados.",
        "glb": "./assets/mini_kaisei_body.glb",
        "thumb": "./assets/thumb_mini_kaisei.png",
        "num_motors": 2,
        "parallel_tb_ch": False,
        "chassis_half_w_mm": 31.5,
        "base_wheel_d_mm": 30.0,
        "base_wheel_w_mm": 18.0,
        "base_blade_gap_mm": 0.00,
        "base_wheel_g": 16.0,
        "default_ballast_g": 18.0,
        "body_g": 430.0,
        "wings_g": 0.0,
        "default_motor": "jsumo_core",
        "default_driver": "drv8871_dual",
        "default_battery": "lipo_80",
        "default_ramp_ms": 0.0,
        "default_compound": "silicone_15a",
        "axles": [[-0.018, +1], [-0.018, -1]],
        "accent": "#dc2626",
        "stats": {"traccion": 94, "empuje": 93, "velocidad": 92, "estabilidad": 94, "eficiencia": 84},
    },
}


@dataclass
class RobotCfg:
    archetype: str = "v1"
    compound: str = "silicone_20a"
    wheel_d_mm: float = 40.0
    wheel_w_mm: float = 14.5
    ballast_g: float = 11.0
    motor: str = "tt_1_48"
    driver: str = "tb6612_single"
    battery: str = "lipo_80"
    buck: str = "MP1584EN"
    c_bulk_uf: float = 1000.0
    ramp_ms: float = 180.0
    ai_style: str = "flank"  # aggressive | flank | evade
    # Optional real-world bench calibration overrides (0.0 = use preset)
    mu_override: float = 0.0
    mass_scale: float = 1.0
    r_a_override: float = 0.0
    r_bat_override: float = 0.0

    def spec(self) -> dict:
        return ROBOT_SPECS[self.archetype]

    def effective_mu(self) -> float:
        return self.mu_override if self.mu_override > 0.01 else TIRE_COMPOUNDS[self.compound]["mu"]

    def total_width_mm(self) -> float:
        sp = self.spec()
        base_chassis_w = float(sp.get("base_chassis_w_mm", 100.0 if self.archetype == "mark84" else 0.0))
        return max(base_chassis_w, 2.0 * (sp["chassis_half_w_mm"] + self.wheel_w_mm))

    def blade_gap_mm(self) -> float:
        sp = self.spec()
        return max(0.0, sp["base_blade_gap_mm"] + 0.5 * (self.wheel_d_mm - sp["base_wheel_d_mm"]))

    def wheel_mass_g(self) -> float:
        sp = self.spec()
        scale = (self.wheel_d_mm / sp["base_wheel_d_mm"]) * (self.wheel_w_mm / sp["base_wheel_w_mm"])
        return sp["base_wheel_g"] * scale + self.ballast_g

    def total_mass_g(self) -> float:
        sp = self.spec()
        return (sp["body_g"] + sp.get("wings_g", 0.0)) * self.mass_scale + sp["num_motors"] * self.wheel_mass_g()


def make_cfg_for_archetype(archetype: str) -> RobotCfg:
    sp = ROBOT_SPECS[archetype]
    def_drv = sp.get("default_driver") or ("tb6612_parallel" if sp.get("parallel_tb_ch") else "tb6612_single")
    return RobotCfg(
        archetype=archetype,
        compound=sp["default_compound"],
        wheel_d_mm=sp["base_wheel_d_mm"],
        wheel_w_mm=sp["base_wheel_w_mm"],
        ballast_g=sp["default_ballast_g"],
        motor=sp["default_motor"],
        driver=def_drv,
        battery=sp.get("default_battery", "lipo_80"),
        buck="MP1584EN",
        c_bulk_uf=1000.0,
        ramp_ms=float(sp.get("default_ramp_ms", 180.0)),
        ai_style="flank",
    )


def apply_cfg_dict(cfg: RobotCfg, d: dict) -> None:
    if d.get("archetype") in ROBOT_SPECS and d["archetype"] != cfg.archetype:
        prev_ai = cfg.ai_style
        fresh = make_cfg_for_archetype(d["archetype"])
        fresh.ai_style = prev_ai
        cfg.__dict__.update(fresh.__dict__)
    if d.get("compound") in TIRE_COMPOUNDS:
        cfg.compound = d["compound"]
    if "wheel_d_mm" in d:
        cfg.wheel_d_mm = float(np.clip(float(d["wheel_d_mm"]), 26.0, 48.0))
    if "wheel_w_mm" in d:
        cfg.wheel_w_mm = float(np.clip(float(d["wheel_w_mm"]), 10.0, 23.0))
    if "ballast_g" in d:
        cfg.ballast_g = float(np.clip(float(d["ballast_g"]), 0.0, 40.0))
    if d.get("motor") in MOTOR_PRESETS:
        cfg.motor = d["motor"]
    if d.get("driver") in DRIVER_PRESETS:
        cfg.driver = d["driver"]
    if d.get("battery") in BATTERY_PRESETS:
        cfg.battery = d["battery"]
    if d.get("buck") in ("MP1584EN", "LM2596"):
        cfg.buck = d["buck"]
    if "c_bulk_uf" in d:
        cfg.c_bulk_uf = float(np.clip(float(d["c_bulk_uf"]), 0.0, 2200.0))
    if "ramp_ms" in d:
        cfg.ramp_ms = float(np.clip(float(d["ramp_ms"]), 0.0, 300.0))
    if d.get("ai_style") in ("aggressive", "flank", "evade"):
        cfg.ai_style = d["ai_style"]
    if "mu_override" in d:
        cfg.mu_override = float(np.clip(float(d["mu_override"]), 0.0, 2.5))
    if "mass_scale" in d:
        cfg.mass_scale = float(np.clip(float(d["mass_scale"]), 0.5, 1.8))
    if "r_a_override" in d:
        cfg.r_a_override = float(np.clip(float(d["r_a_override"]), 0.0, 15.0))
    if "r_bat_override" in d:
        cfg.r_bat_override = float(np.clip(float(d["r_bat_override"]), 0.0, 1.0))


# ── COUPLED ELECTRICAL / THERMAL SOLVER ──────────────────────────────────
@dataclass
class ElecState:
    cfg: RobotCfg
    i_m: np.ndarray = field(init=False)
    cmd_filt: np.ndarray = field(init=False)
    v_c1: float = 8.0
    v_prot: float = 8.0
    v_c2: float = 5.0
    v_esp_5v: float = 4.65
    i_bat: float = 0.0
    t_mos: float = 25.0
    t_tb: float = 25.0
    t_mot: float = 25.0
    tb_shutdown: bool = False
    gear_strip_alarm: bool = False
    overcurrent_alarm: bool = False
    brownout_alarm: bool = False

    def __post_init__(self):
        n = self.cfg.spec()["num_motors"]
        v_oc = BATTERY_PRESETS[self.cfg.battery]["v_oc"]
        self.i_m = np.zeros(n, dtype=float)
        self.cmd_filt = np.zeros(n, dtype=float)
        self.v_c1 = v_oc
        self.v_prot = v_oc

    def step(self, dt: float, pwm_cmd: np.ndarray, omega_m: np.ndarray, t_now: float) -> tuple[np.ndarray, dict]:
        cfg = self.cfg
        sp = cfg.spec()
        n_mot = sp["num_motors"]
        mp = MOTOR_PRESETS[cfg.motor]
        dp = DRIVER_PRESETS.get(cfg.driver, DRIVER_PRESETS["tb6612_parallel" if sp["parallel_tb_ch"] else "tb6612_single"])
        bp = BATTERY_PRESETS[cfg.battery]
        r_a_eff = cfg.r_a_override if cfg.r_a_override > 0.05 else mp["r_a"]
        r_bat_eff = cfg.r_bat_override if cfg.r_bat_override > 0.005 else bp["r_bat"]
        r_drv = dp["r_drv"]
        v_drv_drop = dp["v_drop"]
        r_branch = r_a_eff + r_drv
        r_sup = r_bat_eff + dp["r_prot"]
        eff_buck, v_drop_buck = (0.82, 1.50) if cfg.buck == "LM2596" else (0.88, 1.00)

        if cfg.ramp_ms > 1.0:
            max_step = dt / (cfg.ramp_ms * 0.001)
            for idx in range(n_mot):
                tgt = float(np.clip(pwm_cmd[idx], -1.0, 1.0))
                diff = tgt - self.cmd_filt[idx]
                self.cmd_filt[idx] = tgt if abs(diff) <= max_step else self.cmd_filt[idx] + math.copysign(max_step, diff)
        else:
            self.cmd_filt = np.clip(pwm_cmd, -1.0, 1.0)

        if self.t_tb >= dp["t_shut"]:
            self.tb_shutdown = True
        elif self.t_tb <= dp["t_shut"] - 25.0:
            self.tb_shutdown = False
        pwm_eff = np.zeros(n_mot) if self.tb_shutdown else self.cmd_filt

        n_sub = 6
        h = dt / n_sub
        c1_f = cfg.c_bulk_uf * 1e-6
        esr1 = 0.08
        has_c1 = c1_f > 1e-9
        g_sup = 1.0 / r_sup
        g_esr = (1.0 / esr1) if has_c1 else 0.0
        alpha_c1 = (1.0 - math.exp(-h / max(c1_f * esr1, 1e-9))) if has_c1 else 1.0
        alpha_c2 = min(1.0, h / (470e-6 * 2.5))
        inv_denom = 1.0 / (1.0 + h * r_branch / mp["l_a"])
        h_la = h / mp["l_a"]
        i_esp = 0.35 if (int(t_now * 10) % 6 == 0) else 0.20
        p5 = 5.0 * i_esp
        e_b = mp["k_e"] * omega_m
        v_oc = bp["v_oc"]
        v_br = mp["v_brush"] + v_drv_drop

        i_m = self.i_m
        v_p = self.v_prot
        v_c1 = self.v_c1
        v_c2 = self.v_c2

        for _ in range(n_sub):
            for _fp in range(3):
                v_cmd = pwm_eff * v_p
                diff = v_cmd - e_b
                v_drive = np.where(np.abs(v_cmd) > 1e-4, v_cmd - np.sign(diff) * np.minimum(v_br, np.abs(diff)), 0.0)
                i_next = (i_m + h_la * (v_drive - e_b)) * inv_denom
                i_next = np.where(np.abs(pwm_eff) < 1e-4, i_m * 0.85, i_next)
                i_mot_bus = float(np.sum(np.abs(pwm_eff) * np.abs(i_next)))
                i_buck = p5 / (eff_buck * (v_p if v_p > 4.0 else 4.0))
                i_load = i_mot_bus + i_buck
                if has_c1:
                    vn = (v_oc * g_sup + v_c1 * g_esr - i_load) / (g_sup + g_esr)
                else:
                    vn = v_oc - i_load * r_sup
                # Allow realistic small inductive/back-EMF overshoot (TVS-clamped at V_oc + 2.5V)
                vn = 0.0 if vn < 0.0 else (v_oc + 2.5 if vn > v_oc + 2.5 else vn)
                v_p = 0.5 * v_p + 0.5 * vn
            i_m = i_next
            if has_c1:
                v_c1 += alpha_c1 * (v_p - v_c1)
            else:
                v_c1 = v_p
            vt = v_p - v_drop_buck
            vt = 0.0 if vt < 0.0 else (5.0 if vt > 5.0 else vt)
            v_c2 += alpha_c2 * (vt - v_c2)

        self.i_m = i_m
        self.v_prot = v_p
        self.v_c1 = v_c1
        self.v_c2 = v_c2
        self.i_bat = max(0.0, (v_oc - v_p) * g_sup)
        self.v_esp_5v = max(0.0, v_c2 - 0.35)

        p_mos_each = ((0.5 * self.i_bat) ** 2) * (0.047 if dp["r_prot"] > 0.03 else 0.010)
        self.t_mos += dt * (p_mos_each - (self.t_mos - 25.0) / 125.0) / 0.15
        p_drv_m = (i_m ** 2) * r_drv + np.abs(i_m) * v_drv_drop
        if cfg.driver == "tb6612_parallel":
            p_tb_ic = float(np.max(p_drv_m))
        elif n_mot == 4:
            p_tb_ic = max(float(np.sum(p_drv_m[:2])), float(np.sum(p_drv_m[2:])))
        else:
            p_tb_ic = float(np.sum(p_drv_m))
        self.t_tb += dt * (p_tb_ic - (self.t_tb - 25.0) / dp["r_th"]) / 0.35
        p_mot = float(np.max(i_m ** 2) * r_a_eff)
        self.t_mot += dt * (p_mot - (self.t_mot - 25.0) / 18.0) / 12.0

        tau = mp["eta"] * mp["k_e"] * i_m
        tau_max_nm = float(np.max(np.abs(tau)))
        i_mot_max = float(np.max(np.abs(i_m)))
        i_ch_max = i_mot_max * (0.5 if cfg.driver == "tb6612_parallel" else 1.0)
        rpm_avg = float(np.mean(np.abs(omega_m)) * 60.0 / (2.0 * math.pi))

        self.brownout_alarm = self.v_esp_5v < 4.00
        self.overcurrent_alarm = self.i_bat > dp["i_bus_max"]
        self.gear_strip_alarm = tau_max_nm > mp["strip_nm"]

        return tau, {
            "v_bat": round(v_oc - self.i_bat * r_bat_eff, 2),
            "v_prot": round(self.v_prot, 2),
            "v_esp": round(self.v_esp_5v, 2),
            "i_bat": round(self.i_bat, 2),
            "i_mot": round(i_mot_max, 2),
            "i_tb_ch": round(i_ch_max, 2),
            "driver_short": dp["short"],
            "driver_t_shut": round(dp["t_shut"], 0),
            "power_w": round(self.v_prot * self.i_bat, 1),
            "rpm": round(rpm_avg, 0),
            "tau_kgcm": round(tau_max_nm * 100.0 / 9.81, 2),
            "t_tb": round(self.t_tb, 1),
            "t_mos": round(self.t_mos, 1),
            "t_mot": round(self.t_mot, 1),
            "brownout": self.brownout_alarm,
            "overcurrent": self.overcurrent_alarm,
            "gear_strip": self.gear_strip_alarm,
            "tb_shutdown": self.tb_shutdown,
            "mass_g": round(cfg.total_mass_g(), 1),
            "width_mm": round(cfg.total_width_mm(), 1),
            "blade_gap_mm": round(cfg.blade_gap_mm(), 2),
            "legal_mass": cfg.total_mass_g() <= 500.5,
            "legal_width": cfg.total_width_mm() <= 100.05,
        }


# ── DYNAMIC MUJOCO SLOT BUILDER (REAL SOLIDWORKS HULLS + HINGE WINGS!) ──
def _robot_body_xml(slot: str, cfg: RobotCfg, pos_str: str, yaw_deg: float) -> tuple[str, str, str, str]:
    sp = cfg.spec()
    tc = TIRE_COMPOUNDS[cfg.compound]
    r = cfg.wheel_d_mm * 0.0005
    wh = cfg.wheel_w_mm * 0.0005
    y_abs = sp["chassis_half_w_mm"] * 0.001 + wh
    mw = cfg.wheel_mass_g() * 0.001
    # Clamp dz so choosing smaller tires than base_wheel_d_mm cannot sink the chassis floor and lift wheels off Dohyo
    dz = max(-0.0008, r - sp["base_wheel_d_mm"] * 0.0005)
    eq_xml = ""
    extra_bodies = ""
    extra_acts = ""

    if cfg.archetype in ("v1", "v2"):
        meta = V1_META if cfg.archetype == "v1" else V2_META
        cdir = V1_COL_DIR if cfg.archetype == "v1" else V2_COL_DIR
        cm = meta["collision_meshes"]
        mesh_asset = "\n        ".join(
            f'<mesh name="{slot}_{k}" file="{cdir}/{k}.stl"/>' for k in cm
        )
        body_geoms = "\n        ".join(
            f'<geom name="{slot}_{k}" type="mesh" mesh="{slot}_{k}" pos="0 0 {dz:.5f}" mass="{v["mass_g"]*0.001*cfg.mass_scale:.5f}" priority="1" friction="{v["friction"]}"/>'
            for k, v in cm.items()
        )
    elif cfg.archetype in V3_META_MAP:
        meta, cdir = V3_META_MAP[cfg.archetype]
        cm = meta["collision_meshes"]
        mesh_asset = "\n        ".join(
            f'<mesh name="{slot}_{k}" file="{cdir}/{k}.stl"/>' for k in cm
        )
        b_lines, wr_lines, wl_lines = [], [], []
        for k, info in cm.items():
            mkg = info["mass_g"] * 0.001 * cfg.mass_scale
            fri = info["friction"]
            grp = info.get("group", "body")
            if grp == "body":
                b_lines.append(f'<geom name="{slot}_{k}" type="mesh" mesh="{slot}_{k}" pos="0 0 {dz:.5f}" mass="{mkg:.5f}" priority="1" friction="{fri}"/>')
            elif grp == "wing_r":
                wr_lines.append(f'<geom name="{slot}_{k}" type="mesh" mesh="{slot}_{k}" mass="{mkg:.5f}" priority="1" friction="{fri}"/>')
            elif grp == "wing_l":
                wl_lines.append(f'<geom name="{slot}_{k}" type="mesh" mesh="{slot}_{k}" mass="{mkg:.5f}" priority="1" friction="{fri}"/>')
        body_geoms = "\n        ".join(b_lines)
        w_axis = meta.get("wing_axis")
        if w_axis and wr_lines and wl_lines:
            ax_vec = "1 0 0" if w_axis == "x" else ("0 1 0" if w_axis == "y" else "0 0 1")
            max_deg = float(meta.get("wing_max_deg", 90.0))
            max_rad = math.radians(max_deg)
            pr = meta["pivot_r_m"]
            pl = meta["pivot_l_m"]
            stall = float(meta.get("servo_stall_nm", 0.177))
            extra_bodies = f"""
      <body name="{slot}_wing_r" pos="{pr[0]:.5f} {pr[1]:.5f} {pr[2]+dz:.5f}">
        <joint name="{slot}_wr_j" type="hinge" axis="{ax_vec}" limited="true" range="0 {max_deg:.1f}" damping="0.008" armature="0.00015"/>
        {' '.join(wr_lines)}
      </body>
      <body name="{slot}_wing_l" pos="{pl[0]:.5f} {pl[1]:.5f} {pl[2]+dz:.5f}">
        <joint name="{slot}_wl_j" type="hinge" axis="{ax_vec}" limited="true" range="-{max_deg:.1f} 0" damping="0.008" armature="0.00015"/>
        {' '.join(wl_lines)}
      </body>"""
            eq_xml = f'<joint joint1="{slot}_wr_j" joint2="{slot}_wl_j" polycoef="0 -1 0 0 0"/>'
            extra_acts = f"""
    <position name="{slot}_servo_r" joint="{slot}_wr_j" kp="2.5" kv="0.12" forcerange="-{stall:.3f} {stall:.3f}" ctrlrange="0 {max_rad:.4f}"/>
    <position name="{slot}_servo_l" joint="{slot}_wl_j" kp="2.5" kv="0.12" forcerange="-{stall:.3f} {stall:.3f}" ctrlrange="-{max_rad:.4f} 0"/>"""
    else:  # mark84 — 100% SolidWorks STEP convex-hull multi-body rig!
        cm = M84_META["collision_meshes"]
        mesh_asset = "\n        ".join(
            f'<mesh name="{slot}_{k}" file="{M84_COL_DIR}/{k}.stl"/>' for k in cm
        )
        b_lines = []
        wr_lines = []
        wl_lines = []
        for k, info in cm.items():
            mkg = info["mass_g"] * 0.001 * cfg.mass_scale
            if info["group"] == "body":
                fri = "0.15 0.002 0.0002" if k in ("m84_col_razor", "m84_col_baseplate", "m84_col_wedge") else "0.32 0.005 0.001"
                b_lines.append(f'<geom name="{slot}_{k}" type="mesh" mesh="{slot}_{k}" pos="0 0 {dz:.5f}" mass="{mkg:.5f}" priority="1" friction="{fri}"/>')
            elif info["group"] == "wing_r":
                wr_lines.append(f'<geom name="{slot}_{k}" type="mesh" mesh="{slot}_{k}" mass="{mkg:.5f}" priority="1" friction="0.22 0.003 0.0003"/>')
            elif info["group"] == "wing_l":
                wl_lines.append(f'<geom name="{slot}_{k}" type="mesh" mesh="{slot}_{k}" mass="{mkg:.5f}" priority="1" friction="0.22 0.003 0.0003"/>')
        extra_kg = (M84_META["missing_hw_est_g"] + M84_META["non_col_body_mass_g"]) * 0.001 * cfg.mass_scale
        b_lines.append(f'<geom name="{slot}_missing_hw" type="box" pos="-0.024 0 {0.022+dz:.5f}" size="0.016 0.022 0.010" mass="{extra_kg:.5f}" contype="0" conaffinity="0"/>')
        body_geoms = "\n        ".join(b_lines)
        pr = M84_META["pivot_r_m"]
        pl = M84_META["pivot_l_m"]
        stall = float(M84_META["servo_stall_nm"])
        extra_bodies = f"""
      <body name="{slot}_wing_r" pos="{pr[0]:.5f} {pr[1]:.5f} {pr[2]+dz:.5f}">
        <joint name="{slot}_wr_j" type="hinge" axis="1 0 0" limited="true" range="0 90" damping="0.005" armature="0.0001"/>
        {' '.join(wr_lines)}
      </body>
      <body name="{slot}_wing_l" pos="{pl[0]:.5f} {pl[1]:.5f} {pl[2]+dz:.5f}">
        <joint name="{slot}_wl_j" type="hinge" axis="1 0 0" limited="true" range="-90 0" damping="0.005" armature="0.0001"/>
        {' '.join(wl_lines)}
      </body>"""
        eq_xml = f'<joint joint1="{slot}_wr_j" joint2="{slot}_wl_j" polycoef="0 -1 0 0 0"/>'
        extra_acts = f"""
    <position name="{slot}_servo_r" joint="{slot}_wr_j" kp="2.5" kv="0.12" forcerange="-{stall:.3f} {stall:.3f}" ctrlrange="0 1.5708"/>
    <position name="{slot}_servo_l" joint="{slot}_wl_j" kp="2.5" kv="0.12" forcerange="-{stall:.3f} {stall:.3f}" ctrlrange="-1.5708 0"/>"""

    wheels_xml = []
    acts_xml = []
    mu_eff = cfg.effective_mu()
    for idx, (ax, side) in enumerate(sp["axles"]):
        jname = f"{slot}_j_{idx}"
        wheels_xml.append(f"""
        <body name="{slot}_w_{idx}" pos="{ax:.5f} {side*y_abs:.5f} {r:.5f}">
          <joint name="{jname}" type="hinge" axis="0 1 0"/>
          <geom name="{slot}_g_w_{idx}" type="cylinder" euler="90 0 0" size="{r:.5f} {wh:.5f}" mass="{mw:.5f}" condim="4" priority="1" friction="{mu_eff:.3f} {tc['roll']:.4f} 0.0008"/>
        </body>""")
        acts_xml.append(f'<motor name="{slot}_act_{idx}" joint="{jname}" gear="1" ctrllimited="true" ctrlrange="-1.2 1.2"/>')

    body_xml = f"""
    <body name="{slot}_body" pos="{pos_str}" euler="0 0 {yaw_deg:.1f}">
      <freejoint name="{slot}_free"/>
      {body_geoms}
      {''.join(wheels_xml)}{extra_bodies}
    </body>"""
    return mesh_asset, body_xml, "\n    ".join(acts_xml) + extra_acts, eq_xml


def build_xml(c1: RobotCfg, c2: RobotCfg, mode: str = "auto") -> str:
    is_solo = mode in SOLO_MODES
    if mode == "bench_accel":
        p1_pos = "-0.260 0.0 0.0"
    elif mode == "bench_push":
        p1_pos = "-0.020 0.0 0.0"
    else:
        p1_pos = "0.0 0.0 0.0" if is_solo else "-0.185 0.0 0.0"
    p2_pos = "0.95 0.95 0.0" if is_solo else "0.185 0.0 0.0"
    m1, b1, a1, eq1 = _robot_body_xml("p1", c1, p1_pos, 0.0)
    m2, b2, a2, eq2 = _robot_body_xml("p2", c2, p2_pos, 180.0)
    fixture_xml = ""
    if mode == "bench_push":
        # Rigid virtual load cell wall directly ahead of J1 nose (+X); bottom extends below z=0
        # so ultra-thin 0.00-0.45mm razor blades hit the vertical face and never pinch in a z=0 seam.
        fixture_xml = '<geom name="load_cell_wall" type="box" pos="0.068 0 0.030" size="0.012 0.110 0.060" priority="1" friction="0.25 0.003 0.0003"/>'
    elif mode == "bench_wings":
        # Rigid wing-block obstacle on the right side to verify real MG90S torque-limited stop
        fixture_xml = '<geom name="wing_obstacle" type="box" pos="0.028 -0.095 0.045" size="0.020 0.015 0.045" priority="1" friction="0.30 0.004 0.0004"/>'
    eq_block = f"<equality>\n    {eq1}\n    {eq2}\n  </equality>" if (eq1 or eq2) else ""
    return f"""
<mujoco model="sumo_interactive_v6">
  <compiler angle="degree" coordinate="local" inertiafromgeom="auto"/>
  <option timestep="0.001" gravity="0 0 -9.81" integrator="implicitfast" noslip_iterations="6" iterations="50"/>
  <default>
    <joint damping="0.0012" armature="0.00005"/>
    <geom solref="0.005 1.0" solimp="0.94 0.99 0.001"/>
  </default>
  <asset>
    {m1}
    {m2}
  </asset>
  <worldbody>
    <geom name="outer_floor" type="plane" pos="0 0 -0.028" size="2.5 2.5 0.05" priority="0" friction="0.5 0.01 0.001"/>
    <body name="dohyo" pos="0 0 -0.0125">
      <geom name="dohyo_ring" type="cylinder" size="0.385 0.0125" condim="4" priority="0" friction="0.01 0.001 0.0001"/>
    </body>
    {fixture_xml}
    {b1}
    {b2}
  </worldbody>
  {eq_block}
  <actuator>
    {a1}
    {a2}
  </actuator>
</mujoco>
"""


# ── SIMULATOR ENGINE ─────────────────────────────────────────────────────
class SumoSimEngine:
    def __init__(self):
        self.cfg1 = make_cfg_for_archetype("v3_2wd_arriba" if V3_ARRIBA_META else "mark84")
        self.cfg2 = make_cfg_for_archetype("mark84")
        self.mode = "auto"      # auto | manual_p1 | manual_p2 | pvp | solo_p1
        self.paused = False
        self.wings_open = True
        self.sim_speed = 1.0    # 0.5 | 1.0 | 2.0
        self.cmd_p1 = (0.0, 0.0)
        self.cmd_p2 = (0.0, 0.0)
        self.plug_test_until = 0.0
        self.t_sim = 0.0
        self.score = {"p1": 0, "p2": 0}
        self.round_winner = None  # None | "p1" | "p2" | "draw"
        self.stall_timer = {"p1": 0.0, "p2": 0.0}
        self.feint_until = {"p1": 0.0, "p2": 0.0}
        self.feint_dir = {"p1": 1.0, "p2": -1.0}
        self.rebuild(reset_score=False)

    def rebuild(self, reset_score: bool = False):
        if reset_score:
            self.score = {"p1": 0, "p2": 0}
        self.round_winner = None
        self.stall_timer = {"p1": 0.0, "p2": 0.0}
        self.feint_until = {"p1": 0.0, "p2": 0.0}
        self.push_force_n = 0.0
        self.push_peak_n = 0.0
        self.p1_start_x = 0.0
        self.model = mujoco.MjModel.from_xml_string(build_xml(self.cfg1, self.cfg2, mode=self.mode))
        self.data = mujoco.MjData(self.model)
        self.el1 = ElecState(self.cfg1)
        self.el2 = ElecState(self.cfg2)
        self.t_sim = 0.0
        self.n1 = self.cfg1.spec()["num_motors"]
        self.n2 = self.cfg2.spec()["num_motors"]
        self.b1 = mujoco.mj_name2id(self.model, mujoco.mjtObj.mjOBJ_BODY, "p1_body")
        self.b2 = mujoco.mj_name2id(self.model, mujoco.mjtObj.mjOBJ_BODY, "p2_body")
        self.j1 = [mujoco.mj_name2id(self.model, mujoco.mjtObj.mjOBJ_JOINT, f"p1_j_{i}") for i in range(self.n1)]
        self.j2 = [mujoco.mj_name2id(self.model, mujoco.mjtObj.mjOBJ_JOINT, f"p2_j_{i}") for i in range(self.n2)]
        self.d1 = [self.model.jnt_dofadr[j] for j in self.j1]
        self.d2 = [self.model.jnt_dofadr[j] for j in self.j2]
        self.q1 = [self.model.jnt_qposadr[j] for j in self.j1]
        self.q2 = [self.model.jnt_qposadr[j] for j in self.j2]
        self.df1 = self.model.jnt_dofadr[mujoco.mj_name2id(self.model, mujoco.mjtObj.mjOBJ_JOINT, "p1_free")]
        self.df2 = self.model.jnt_dofadr[mujoco.mj_name2id(self.model, mujoco.mjtObj.mjOBJ_JOINT, "p2_free")]
        self.act_w1 = [mujoco.mj_name2id(self.model, mujoco.mjtObj.mjOBJ_ACTUATOR, f"p1_act_{i}") for i in range(self.n1)]
        self.act_w2 = [mujoco.mj_name2id(self.model, mujoco.mjtObj.mjOBJ_ACTUATOR, f"p2_act_{i}") for i in range(self.n2)]

        def _wing_ids(slot: str):
            wr_j = mujoco.mj_name2id(self.model, mujoco.mjtObj.mjOBJ_JOINT, f"{slot}_wr_j")
            wl_j = mujoco.mj_name2id(self.model, mujoco.mjtObj.mjOBJ_JOINT, f"{slot}_wl_j")
            if wr_j < 0:
                return None
            return {
                "q_r": int(self.model.jnt_qposadr[wr_j]),
                "q_l": int(self.model.jnt_qposadr[wl_j]),
                "a_r": int(mujoco.mj_name2id(self.model, mujoco.mjtObj.mjOBJ_ACTUATOR, f"{slot}_servo_r")),
                "a_l": int(mujoco.mj_name2id(self.model, mujoco.mjtObj.mjOBJ_ACTUATOR, f"{slot}_servo_l")),
            }

        self.w_ids1 = _wing_ids("p1")
        self.w_ids2 = _wing_ids("p2")
        self.g_set1 = {
            gid for gid in range(self.model.ngeom)
            if (nm := (mujoco.mj_id2name(self.model, mujoco.mjtObj.mjOBJ_GEOM, gid) or "")).startswith("p1_")
            and "_g_w_" not in nm and "missing_hw" not in nm
        }
        self.g_set2 = {
            gid for gid in range(self.model.ngeom)
            if (nm := (mujoco.mj_id2name(self.model, mujoco.mjtObj.mjOBJ_GEOM, gid) or "")).startswith("p2_")
            and "_g_w_" not in nm and "missing_hw" not in nm
        }
        self.g_load_cell = mujoco.mj_name2id(self.model, mujoco.mjtObj.mjOBJ_GEOM, "load_cell_wall")
        self.g_wing_obs = mujoco.mj_name2id(self.model, mujoco.mjtObj.mjOBJ_GEOM, "wing_obstacle")
        for _ in range(30):
            mujoco.mj_step(self.model, self.data)
        self.p1_start_x = float(self.data.xpos[self.b1, 0])

    def _expand_lr(self, n_mot: int, l: float, r: float) -> np.ndarray:
        return np.array([l, l, r, r], dtype=float) if n_mot == 4 else np.array([l, r], dtype=float)

    def _ai_drive(self, slot: str, me_id: int, opp_id: int, style: str, my_spd: float, dt: float) -> tuple[float, float]:
        # Post-KO safety: stop chasing off the Dohyo!
        if self.round_winner is not None:
            return (0.0, 0.0)
        pm = self.data.xpos[me_id]
        po = self.data.xpos[opp_id]
        qm = self.data.xquat[me_id]
        w, x, y, z = qm
        yaw = math.atan2(2.0 * (w * z + x * y), 1.0 - 2.0 * (y * y + z * z))

        # 1. Edge sensor evasion (simulated TCRT5000 white Tawara border)
        r_me = math.hypot(pm[0], pm[1])
        if r_me > 0.335:
            ang_c = math.atan2(-pm[1], -pm[0])
            err_c = math.atan2(math.sin(ang_c - yaw), math.cos(ang_c - yaw))
            if abs(err_c) > 0.65:
                return (-0.85, 0.85) if err_c > 0 else (0.85, -0.85)
            return (0.90, 0.90)

        # 2. Anti-stall feint (only for "flank" style if stuck head-to-head > 2.2 s)
        dist = math.hypot(po[0] - pm[0], po[1] - pm[1])
        if style == "flank":
            if dist < 0.13 and my_spd < 0.04:
                self.stall_timer[slot] += dt
                if self.stall_timer[slot] > 2.2:
                    self.stall_timer[slot] = 0.0
                    self.feint_until[slot] = self.t_sim + 0.42
                    self.feint_dir[slot] *= -1.0
            else:
                self.stall_timer[slot] = max(0.0, self.stall_timer[slot] - dt)
            if self.t_sim < self.feint_until[slot]:
                if self.t_sim < self.feint_until[slot] - 0.22:
                    return (-0.90, -0.45) if self.feint_dir[slot] > 0 else (-0.45, -0.90)
                return (0.95, 0.35) if self.feint_dir[slot] > 0 else (0.35, 0.95)

        ang = math.atan2(po[1] - pm[1], po[0] - pm[0])
        err = math.atan2(math.sin(ang - yaw), math.cos(ang - yaw))
        if style == "evade":
            if dist < 0.18:
                turn = float(np.clip((err + 0.9) * 1.4, -0.95, 0.95))
                return (float(np.clip(0.55 - turn, -1, 1)), float(np.clip(0.55 + turn, -1, 1)))
            turn = float(np.clip(err * 1.4, -0.85, 0.85))
            return (float(np.clip(0.82 - turn, -1, 1)), float(np.clip(0.82 + turn, -1, 1)))

        turn = float(np.clip(err * 1.6, -0.9, 0.9))
        fwd = 1.0 if abs(err) < 0.65 else 0.30
        return (float(np.clip(fwd - turn, -1.0, 1.0)), float(np.clip(fwd + turn, -1.0, 1.0)))

    def _collect_impact_sparks(self) -> list[list[float]]:
        sparks = []
        for i in range(self.data.ncon):
            con = self.data.contact[i]
            g1, g2 = int(con.geom1), int(con.geom2)
            if (g1 in self.g_set1 and g2 in self.g_set2) or (g1 in self.g_set2 and g2 in self.g_set1):
                pos = con.pos
                sparks.append([round(float(pos[0]), 4), round(float(pos[1]), 4), round(float(pos[2]), 4)])
                if len(sparks) >= 6:
                    break
        return sparks

    def _compute_slip_pct(self, w_ang_vel: np.ndarray, cfg: RobotCfg, chassis_spd: float) -> float:
        r = cfg.wheel_d_mm * 0.0005
        wheel_tang = float(np.mean(np.abs(w_ang_vel)) * r)
        if wheel_tang < 0.05:
            return 0.0
        slip = abs(wheel_tang - chassis_spd) / max(wheel_tang, chassis_spd, 0.05) * 100.0
        return round(min(100.0, slip), 0)

    def _wing_state(self, w_ids: dict | None) -> tuple[float, float, float]:
        if not w_ids:
            return (0.0, 0.0, 0.0)
        wr = float(self.data.qpos[w_ids["q_r"]])
        wl = float(self.data.qpos[w_ids["q_l"]])
        fr = abs(float(self.data.actuator_force[w_ids["a_r"]]))
        fl = abs(float(self.data.actuator_force[w_ids["a_l"]]))
        tau_kgcm = max(fr, fl) * 100.0 / 9.81
        return (round(wr, 4), round(wl, 4), round(tau_kgcm, 2))

    def _measure_load_cell_n(self) -> float:
        if self.g_load_cell < 0:
            return 0.0
        f6 = np.zeros(6, dtype=np.float64)
        fx_sum = 0.0
        for i in range(self.data.ncon):
            c = self.data.contact[i]
            if c.geom1 == self.g_load_cell or c.geom2 == self.g_load_cell:
                mujoco.mj_contactForce(self.model, self.data, i, f6)
                # Normal force is component 0 in MuJoCo contact frame
                fx_sum += abs(float(f6[0]))
        return fx_sum

    def step_frame(self, dt_wall: float = 0.025) -> dict:
        sparks = []
        is_solo = self.mode in SOLO_MODES
        if not self.paused:
            dt_sim_total = dt_wall * self.sim_speed
            n_ms = max(1, min(50, int(round(dt_sim_total * 1000.0))))
            dt_e = 0.001
            f_acc = 0.0
            for _ in range(n_ms):
                s1 = float(np.linalg.norm(self.data.qvel[self.df1:self.df1 + 2]))
                s2 = float(np.linalg.norm(self.data.qvel[self.df2:self.df2 + 2]))
                if self.t_sim < self.plug_test_until:
                    p = (1.0, 1.0) if (self.plug_test_until - self.t_sim) > 0.8 else (-1.0, -1.0)
                    l1, r1 = p
                    l2, r2 = p
                elif self.mode == "bench_push":
                    l1, r1 = (1.0, 1.0) if self.t_sim < 2.5 else (0.0, 0.0)
                    l2, r2 = (0.0, 0.0)
                elif self.mode == "bench_accel":
                    l1, r1 = (1.0, 1.0) if self.t_sim < 1.2 else (0.0, 0.0)
                    l2, r2 = (0.0, 0.0)
                elif self.mode == "bench_wings":
                    l1, r1 = (0.0, 0.0)
                    l2, r2 = (0.0, 0.0)
                elif self.round_winner is not None and not is_solo:
                    l1 = r1 = l2 = r2 = 0.0
                elif self.mode == "auto":
                    l1, r1 = self._ai_drive("p1", self.b1, self.b2, self.cfg1.ai_style, s1, dt_e)
                    l2, r2 = self._ai_drive("p2", self.b2, self.b1, self.cfg2.ai_style, s2, dt_e)
                elif self.mode == "manual_p1":
                    l1, r1 = self.cmd_p1
                    l2, r2 = self._ai_drive("p2", self.b2, self.b1, self.cfg2.ai_style, s2, dt_e)
                elif self.mode == "manual_p2":
                    l1, r1 = self._ai_drive("p1", self.b1, self.b2, self.cfg1.ai_style, s1, dt_e)
                    l2, r2 = self.cmd_p1
                elif self.mode == "pvp":
                    l1, r1 = self.cmd_p1
                    l2, r2 = self.cmd_p2
                else:
                    l1, r1 = self.cmd_p1
                    l2, r2 = (0.0, 0.0)

                w1 = np.array([self.data.qvel[i] for i in self.d1])
                w2 = np.array([self.data.qvel[i] for i in self.d2])
                tau1, self.tel1 = self.el1.step(dt_e, self._expand_lr(self.n1, l1, r1), w1, self.t_sim)
                tau2, self.tel2 = self.el2.step(dt_e, self._expand_lr(self.n2, l2, r2), w2, self.t_sim)
                for idx_a, aid in enumerate(self.act_w1):
                    self.data.ctrl[aid] = tau1[idx_a]
                for idx_a, aid in enumerate(self.act_w2):
                    self.data.ctrl[aid] = tau2[idx_a]
                if self.w_ids1:
                    wmax1 = math.radians(float(self.cfg1.spec().get("wing_max_deg", 90.0)))
                    wt1 = wmax1 if (self.wings_open and self.t_sim >= 0.12) else 0.0
                    self.data.ctrl[self.w_ids1["a_r"]] = wt1
                    self.data.ctrl[self.w_ids1["a_l"]] = -wt1
                if self.w_ids2:
                    wmax2 = math.radians(float(self.cfg2.spec().get("wing_max_deg", 90.0)))
                    wt2 = wmax2 if (self.wings_open and self.t_sim >= 0.12) else 0.0
                    self.data.ctrl[self.w_ids2["a_r"]] = wt2
                    self.data.ctrl[self.w_ids2["a_l"]] = -wt2
                mujoco.mj_step(self.model, self.data)
                if self.mode == "bench_push":
                    f_acc += self._measure_load_cell_n()
                self.t_sim += dt_e
            if self.mode == "bench_push":
                self.push_force_n = f_acc / n_ms
                self.push_peak_n = max(self.push_peak_n, self.push_force_n)
            sparks = self._collect_impact_sparks()
        else:
            if not hasattr(self, "tel1"):
                _, self.tel1 = self.el1.step(0.0, np.zeros(self.n1), np.zeros(self.n1), self.t_sim)
                _, self.tel2 = self.el2.step(0.0, np.zeros(self.n2), np.zeros(self.n2), self.t_sim)

        p1 = self.data.xpos[self.b1]
        q1 = self.data.xquat[self.b1]
        p2 = self.data.xpos[self.b2]
        q2 = self.data.xquat[self.b2]
        out1 = bool(math.hypot(p1[0], p1[1]) > 0.395 or p1[2] < -0.015)
        out2 = False if is_solo else bool(math.hypot(p2[0], p2[1]) > 0.395 or p2[2] < -0.015)

        if not is_solo and self.round_winner is None and self.t_sim > 0.3:
            if out1 and out2:
                self.round_winner = "draw"
            elif out1:
                self.round_winner = "p2"
                self.score["p2"] += 1
            elif out2:
                self.round_winner = "p1"
                self.score["p1"] += 1

        spd1 = float(np.linalg.norm(self.data.qvel[self.df1:self.df1 + 2]))
        spd2 = float(np.linalg.norm(self.data.qvel[self.df2:self.df2 + 2]))
        w1 = np.array([self.data.qvel[i] for i in self.d1])
        w2 = np.array([self.data.qvel[i] for i in self.d2])
        pitch1 = math.degrees(math.asin(max(-1.0, min(1.0, 2.0 * (q1[0] * q1[2] - q1[3] * q1[1])))))
        dist1_mm = (float(p1[0]) - self.p1_start_x) * 1000.0

        self.tel1["ring_out"] = out1
        self.tel2["ring_out"] = out2
        self.tel1["spd_ms"] = round(spd1, 2)
        self.tel2["spd_ms"] = round(spd2, 2)
        self.tel1["slip_pct"] = self._compute_slip_pct(w1, self.cfg1, spd1)
        self.tel2["slip_pct"] = self._compute_slip_pct(w2, self.cfg2, spd2)
        self.tel1["pitch_deg"] = round(pitch1, 1)
        self.tel1["dist_mm"] = round(dist1_mm, 1)
        wr1, wl1, wtau1 = self._wing_state(self.w_ids1)
        wr2, wl2, wtau2 = self._wing_state(self.w_ids2)
        self.tel1["wing_deg"] = round(math.degrees(wr1), 1)
        self.tel2["wing_deg"] = round(math.degrees(wr2), 1)
        self.tel1["wing_tau_kgcm"] = wtau1
        self.tel2["wing_tau_kgcm"] = wtau2

        return {
            "type": "state",
            "t": round(self.t_sim, 2),
            "paused": self.paused,
            "wings_open": self.wings_open,
            "sim_speed": self.sim_speed,
            "mode": self.mode,
            "solo_mode": is_solo,
            "score": self.score,
            "winner": self.round_winner,
            "ncon": int(self.data.ncon),
            "push_force_n": round(self.push_force_n, 2),
            "push_peak_n": round(self.push_peak_n, 2),
            "dist_mm": round(dist1_mm, 1),
            "pitch_deg": round(pitch1, 1),
            "sparks": sparks,
            "p1": {
                "pos": [round(float(v), 5) for v in p1],
                "quat": [round(float(v), 5) for v in q1],
                "w_ang": [round(float(self.data.qpos[i]), 4) for i in self.q1],
                "wing_r_ang": wr1,
                "wing_l_ang": wl1,
                "tel": self.tel1,
                "cfg": self.cfg1.__dict__,
            },
            "p2": {
                "pos": [round(float(v), 5) for v in p2],
                "quat": [round(float(v), 5) for v in q2],
                "w_ang": [round(float(self.data.qpos[i]), 4) for i in self.q2],
                "wing_r_ang": wr2,
                "wing_l_ang": wl2,
                "tel": self.tel2,
                "cfg": self.cfg2.__dict__,
            },
        }


def start_http_server(http_port: int = HTTP_PORT, ws_port: int = WS_PORT) -> socketserver.TCPServer:
    class QuietServer(socketserver.TCPServer):
        allow_reuse_address = True

    class NoCacheHandler(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *a, **kw):
            super().__init__(*a, directory=str(APP_DIR), **kw)

        def do_GET(self):
            if self.path.split("?")[0] == "/health":
                body = json.dumps({
                    "ok": True,
                    "app": "Mini-Sumo-3D-Lab",
                    "version": "3.9.0",
                    "http_port": http_port,
                    "ws_port": ws_port,
                    "sys_hw": SYS_HW,
                }).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return
            super().do_GET()

        def end_headers(self):
            self.send_header("Cache-Control", "no-store, no-cache, must-revalidate, max-age=0")
            self.send_header("Pragma", "no-cache")
            self.send_header("Expires", "0")
            super().end_headers()

        def log_message(self, *a):
            return

    httpd = QuietServer(("127.0.0.1", http_port), NoCacheHandler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


async def main(http_port: int = HTTP_PORT, ws_port: int = WS_PORT, stop_event: threading.Event | None = None) -> None:
    global HTTP_PORT, WS_PORT
    HTTP_PORT, WS_PORT = http_port, ws_port
    engine = SumoSimEngine()
    hw = HardwareBridge()
    httpd = start_http_server(http_port, ws_port)
    print(f"Simulador Mini-Sumo 3D listo -> http://127.0.0.1:{http_port}  (WS :{ws_port})")
    print(f"Hardware Local PC -> {SYS_HW['cpu']} ({SYS_HW['threads']}T) | {SYS_HW['ram_gb']} GB RAM")
    print(f"Puente ESP32-C3 -> pyserial={'OK' if HAS_PYSERIAL else 'NO (solo Wi-Fi AP)'}")

    clients: set = set()
    idle_since: list[float | None] = [time.time()]
    _client_tracker = getattr(main, "state", None)
    if _client_tracker is None:
        main.state = {"ws_clients": 0, "idle_since": time.time()}
    else:
        main.state["ws_clients"] = 0
        main.state["idle_since"] = time.time()

    async def broadcast(payload_dict: dict) -> None:
        payload = json.dumps(payload_dict)
        dead = []
        for c in list(clients):
            try:
                await c.send(payload)
            except Exception:
                dead.append(c)
        for c in dead:
            clients.discard(c)

    async def ws_handler(ws):
        clients.add(ws)
        idle_since[0] = None
        main.state["ws_clients"] = len(clients)
        main.state["idle_since"] = None
        try:
            await ws.send(json.dumps({
                "type": "catalog",
                "archetypes": ROBOT_SPECS,
                "compounds": TIRE_COMPOUNDS,
                "motors": MOTOR_PRESETS,
                "drivers": DRIVER_PRESETS,
                "batteries": BATTERY_PRESETS,
                "initial": {"p1": engine.cfg1.__dict__, "p2": engine.cfg2.__dict__},
                "score": engine.score,
                "mode": engine.mode,
                "wings_open": engine.wings_open,
                "sim_speed": engine.sim_speed,
                "hw": hw.snapshot(),
                "serial_ports": list_serial_ports(),
                "sys_hw": SYS_HW,
            }))
            async for raw in ws:
                try:
                    msg = json.loads(raw)
                except Exception:
                    continue
                tp = msg.get("type")
                if tp == "cmd":
                    l1 = float(msg.get("l1", 0.0))
                    r1 = float(msg.get("r1", 0.0))
                    l2 = float(msg.get("l2", 0.0))
                    r2 = float(msg.get("r2", 0.0))
                    engine.cmd_p1 = (l1, r1)
                    engine.cmd_p2 = (l2, r2)
                    if hw.enabled:
                        hw.set_drive(l1, r1)
                elif tp == "mode":
                    m = msg.get("mode", "auto")
                    if m in ("auto", "manual_p1", "manual_p2", "pvp") or m in SOLO_MODES:
                        engine.mode = m
                        if msg.get("reset", True):
                            engine.rebuild(reset_score=False)
                elif tp == "speed":
                    engine.sim_speed = float(np.clip(float(msg.get("value", 1.0)), 0.25, 2.5))
                elif tp == "swap":
                    engine.cfg1, engine.cfg2 = engine.cfg2, engine.cfg1
                    engine.score["p1"], engine.score["p2"] = engine.score["p2"], engine.score["p1"]
                    engine.paused = False
                    engine.plug_test_until = 0.0
                    engine.rebuild(reset_score=False)
                    await broadcast({
                        "type": "sync_cfg",
                        "p1": engine.cfg1.__dict__,
                        "p2": engine.cfg2.__dict__,
                        "score": engine.score,
                        "mode": engine.mode,
                    })
                elif tp == "reset":
                    engine.plug_test_until = 0.0
                    engine.paused = False
                    engine.rebuild(reset_score=bool(msg.get("reset_score", False)))
                elif tp == "pause":
                    engine.paused = bool(msg.get("paused", not engine.paused))
                elif tp == "wings":
                    engine.wings_open = bool(msg.get("open", not engine.wings_open))
                elif tp == "hw_list_ports":
                    await ws.send(json.dumps({"type": "serial_ports", "ports": list_serial_ports(), "has_pyserial": HAS_PYSERIAL}))
                elif tp == "hw_connect":
                    snap = hw.connect(msg.get("transport", "wifi"), msg.get("target", ""), int(msg.get("baud", 115200)))
                    await broadcast({"type": "hw_status", "hw": snap})
                elif tp == "hw_disconnect":
                    snap = hw.disconnect()
                    await broadcast({"type": "hw_status", "hw": snap})
                elif tp == "hw_mode":
                    hw.set_mode(msg.get("mode", "stop"))
                    await broadcast({"type": "hw_status", "hw": hw.snapshot()})
                elif tp == "hw_estop":
                    hw.trigger_estop()
                    engine.cmd_p1 = (0.0, 0.0)
                    await broadcast({"type": "hw_status", "hw": hw.snapshot()})
                elif tp == "plug_test":
                    engine.paused = False
                    engine.rebuild(reset_score=False)
                    engine.plug_test_until = engine.t_sim + 1.4
                elif tp == "apply_cfg":
                    if "p1" in msg:
                        apply_cfg_dict(engine.cfg1, msg["p1"])
                    if "p2" in msg:
                        apply_cfg_dict(engine.cfg2, msg["p2"])
                    engine.paused = False
                    engine.plug_test_until = 0.0
                    engine.rebuild(reset_score=False)
                    await broadcast({
                        "type": "sync_cfg",
                        "p1": engine.cfg1.__dict__,
                        "p2": engine.cfg2.__dict__,
                        "score": engine.score,
                        "mode": engine.mode,
                    })
        except websockets.ConnectionClosed:
            pass
        finally:
            clients.discard(ws)
            main.state["ws_clients"] = len(clients)
            if not clients:
                now_i = time.time()
                idle_since[0] = now_i
                main.state["idle_since"] = now_i

    async def sim_loop():
        while not (stop_event and stop_event.is_set()):
            t0 = time.perf_counter()
            if clients:
                state = engine.step_frame(0.025)
                state["hw"] = hw.snapshot()
                await broadcast(state)
            dt = time.perf_counter() - t0
            await asyncio.sleep(max(0.004, 0.025 - dt))

    try:
        async with websockets.serve(ws_handler, "127.0.0.1", ws_port, ping_interval=20, ping_timeout=30):
            await sim_loop()
    finally:
        hw.disconnect()
        httpd.shutdown()
        httpd.server_close()


if __name__ == "__main__":
    asyncio.run(main())
