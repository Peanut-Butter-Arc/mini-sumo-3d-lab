#!/usr/bin/env python3
"""
Realistic Coupled 3D Physics (MuJoCo) + 1 kHz Electromechanical/Thermal Circuit Simulation
Comparing:
  - V1: 4WD Mini-Sumo (4x Yellow TT 1:48 motors, 4x Ø40x14.5 mm Shore-20A silicone wheels, 0.22 mm steel blade)
  - V2: 2WD Rear-Drive Inclined Mini-Sumo (2x Yellow TT 1:48 motors, parallel TB6612 channels,
        2x wide Ø40x16.0 mm silicone wheels + front skids, 0.18 mm steel blade)

STRICT HONESTY / PROVENANCE:
  - 3D rigid-body dynamics, contacts, friction, tipping & pushing: REAL MuJoCo physics engine.
  - Electrical rail/H-bridge/motor/thermal dynamics: 1 kHz coupled Kirchhoff/ODE solver
    (NOTE: ngspice CLI is NOT installed on this Windows host; analytical buck/divider/I2C/RC
    audits were separately verified via `gemcad_power_and_spice_calc`).
  - Geometry/CoM/blades: derived directly from verified Build123d STEP assemblies.
  - Component electrical/thermal parameters: datasheet typical values (clearly documented).
"""

from __future__ import annotations

import json
import math
import os
from dataclasses import dataclass, field
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import mujoco
import numpy as np

OUT_DIR = Path(__file__).resolve().parent
OUT_DIR.mkdir(parents=True, exist_ok=True)


# ── DATASHEET & CAD PARAMETERS ───────────────────────────────────────────
@dataclass
class SimConfig:
    name: str
    num_motors: int          # 4 (V1) or 2 (V2)
    parallel_tb_ch: bool     # False on V1 (1 ch/motor), True on V2 (2 ch/motor parallel)
    v_oc_bat: float = 8.0    # 2S LiPo fresh under rest (~4.0 V/cell)
    r_bat: float = 0.045     # Good 2S LiPo 30C 850mAh (Ohm)
    r_wire_sw: float = 0.040 # Harness + switch + terminal resistance (Ohm)
    r_rpp_total: float = 0.0235  # 2x AO3401A parallel (~47 mOhm each)
    c_bulk1_f: float = 1000e-6   # VBAT_PROT bulk cap (F)
    esr_bulk1: float = 0.08      # Electrolytic ESR (Ohm)
    c_bulk2_f: float = 470e-6    # +5V_REG bulk cap (F)
    buck_type: str = "MP1584EN"  # "MP1584EN" or "LM2596"
    i_esp_avg: float = 0.20      # ESP32-C3 + 2x VL53L0X + LEDs (A)
    i_esp_burst: float = 0.35    # Peak WiFi/RC burst (A)
    # Yellow TT 1:48 motor datasheet-matched electromechanical parameters
    r_a: float = 4.6             # Armature resistance (Ohm)
    l_a: float = 1.5e-3          # Armature inductance (H)
    v_brush: float = 0.6         # Brushed commutator voltage drop (V)
    k_e: float = 0.258           # Back-EMF / torque constant @ output shaft (V*s/rad)
    eta_gear: float = 0.38       # Plastic 1:48 gearbox + brush mechanical efficiency
    gear_strip_nm: float = 0.16  # Plastic gear tooth strip threshold (N*m, ~1.63 kg*cm)
    # Thermal parameters (ambient 25 C)
    t_amb: float = 25.0


def buck_params(buck_type: str) -> tuple[float, float]:
    """Return (efficiency, dropout_v) for selected buck module."""
    if buck_type.upper() == "LM2596":
        return 0.82, 1.50
    return 0.88, 1.00  # MP1584EN


@dataclass
class ElectricalState:
    cfg: SimConfig
    i_m: np.ndarray = field(init=False)
    v_c1: float = field(init=False)
    v_prot: float = field(init=False)
    v_c2: float = 5.0
    v_esp_5v: float = 4.65
    v_3v3: float = 3.30
    i_bat: float = 0.0
    t_mos: float = 25.0      # AO3401A junction temp (C)
    t_tb: float = 25.0       # TB6612FNG worst-case IC junction temp (C)
    t_mot: float = 25.0      # TT motor winding temp (C)
    tb_shutdown: bool = False
    brownout_flag: bool = False
    brownout_count: int = 0

    def __post_init__(self):
        self.i_m = np.zeros(self.cfg.num_motors, dtype=float)
        self.v_c1 = self.cfg.v_oc_bat
        self.v_prot = self.cfg.v_oc_bat

    def step(self, dt: float, pwm: np.ndarray, omega_m: np.ndarray, t_now: float,
             wifi_burst: bool = False, n_sub: int = 8) -> tuple[np.ndarray, dict]:
        cfg = self.cfg
        r_drv = 0.25 if cfg.parallel_tb_ch else 0.50  # TB6612FNG ~0.50 Ohm/ch
        r_branch = cfg.r_a + r_drv
        r_sup = cfg.r_bat + cfg.r_wire_sw + cfg.r_rpp_total
        eff_buck, v_drop_buck = buck_params(cfg.buck_type)

        # Thermal shutdown check on TB6612FNG (155 C trip, 130 C hysteresis reset)
        if self.t_tb >= 155.0:
            self.tb_shutdown = True
        elif self.t_tb <= 130.0:
            self.tb_shutdown = False
        pwm_eff = np.zeros_like(pwm) if self.tb_shutdown else np.clip(pwm, -1.0, 1.0)

        # 1. Coupled implicit sub-step electrical ODE (pure Python scalar-fast loop)
        h = dt / n_sub
        i_esp_now = cfg.i_esp_burst if (wifi_burst or (int(t_now * 20) % 7 == 0)) else cfg.i_esp_avg
        g_sup = 1.0 / r_sup
        g_esr = 1.0 / cfg.esr_bulk1 if cfg.c_bulk1_f > 1e-9 else 0.0
        inv_denom_m = 1.0 / (1.0 + h * r_branch / cfg.l_a)
        h_over_la = h / cfg.l_a
        p_5v_out = 5.0 * i_esp_now
        alpha_c2 = min(1.0, h / max(cfg.c_bulk2_f * 2.5, 1e-5))
        e_b = cfg.k_e * omega_m
        i_m = self.i_m
        v_p = self.v_prot
        v_c1 = self.v_c1
        v_c2 = self.v_c2
        v_oc = cfg.v_oc_bat
        v_br = cfg.v_brush
        has_c1 = cfg.c_bulk1_f > 1e-9

        alpha_c1 = 1.0 - math.exp(-h / max(cfg.c_bulk1_f * cfg.esr_bulk1, 1e-9)) if has_c1 else 1.0
        for _ in range(n_sub):
            for _fp in range(3):
                v_cmd = pwm_eff * v_p
                diff = v_cmd - e_b
                abs_diff = np.abs(diff)
                v_drive = np.where(np.abs(v_cmd) > 1e-4, v_cmd - np.sign(diff) * np.minimum(v_br, abs_diff), 0.0)
                i_m_next = (i_m + h_over_la * (v_drive - e_b)) * inv_denom_m
                i_m_next = np.where(np.abs(pwm_eff) < 1e-4, i_m * 0.9, i_m_next)
                i_mot_bus = float(np.sum(np.abs(pwm_eff) * np.abs(i_m_next)))
                i_buck_in = p_5v_out / (eff_buck * (v_p if v_p > 4.0 else 4.0))
                i_load = i_mot_bus + i_buck_in
                if has_c1:
                    v_new = (v_oc * g_sup + v_c1 * g_esr - i_load) / (g_sup + g_esr)
                else:
                    v_new = v_oc - i_load * r_sup
                if v_new < 0.0:
                    v_new = 0.0
                elif v_new > v_oc:
                    v_new = v_oc
                v_p = 0.5 * v_p + 0.5 * v_new

            i_m = i_m_next
            if has_c1:
                v_c1 += alpha_c1 * (v_p - v_c1)
            else:
                v_c1 = v_p

            v_buck_tgt = v_p - v_drop_buck
            if v_buck_tgt > 5.0:
                v_buck_tgt = 5.0
            elif v_buck_tgt < 0.0:
                v_buck_tgt = 0.0
            v_c2 += alpha_c2 * (v_buck_tgt - v_c2)

        self.i_m = i_m
        self.v_prot = v_p
        self.v_c1 = v_c1
        self.v_c2 = v_c2
        self.i_bat = max(0.0, (v_oc - v_p) * g_sup)
        self.v_esp_5v = max(0.0, v_c2 - 0.35)
        self.v_3v3 = min(3.30, max(0.0, self.v_esp_5v - 0.35))

        # Brownout detector check (ESP32-C3 resets when 5V pin dips < 4.0 V under burst)
        was_bo = self.brownout_flag
        self.brownout_flag = (self.v_esp_5v < 4.00) or (self.v_3v3 < 2.70)
        if self.brownout_flag and not was_bo:
            self.brownout_count += 1

        # 2. Thermal ODEs (single IC carries 2 motors in V1, 1 motor w/ 2 parallel ch in V2)
        p_mos_each = ((0.5 * self.i_bat) ** 2) * 0.047  # each AO3401A carries I_bat/2
        self.t_mos += dt * (p_mos_each - (self.t_mos - cfg.t_amb) / 125.0) / 0.15

        if cfg.parallel_tb_ch:
            # Each TB6612 IC drives 1 motor via 2 parallel channels -> I/2 per channel, total R_drv = 0.25 Ohm
            p_tb_ic = float(np.max(self.i_m ** 2) * 0.25)
        else:
            # Each TB6612 IC drives 2 motors (left pair on U2, right pair on U3) -> 0.50 Ohm per motor
            p_left = float(np.sum(self.i_m[:2] ** 2) * 0.50) if cfg.num_motors == 4 else float(self.i_m[0] ** 2 * 0.50)
            p_right = float(np.sum(self.i_m[2:] ** 2) * 0.50) if cfg.num_motors == 4 else float(self.i_m[1] ** 2 * 0.50)
            p_tb_ic = max(p_left, p_right)
        self.t_tb += dt * (p_tb_ic - (self.t_tb - cfg.t_amb) / 65.0) / 0.35

        p_mot_max = float(np.max(self.i_m ** 2) * cfg.r_a)
        self.t_mot += dt * (p_mot_max - (self.t_mot - cfg.t_amb) / 18.0) / 12.0

        # Output shaft torques sent into MuJoCo
        tau_out = cfg.eta_gear * cfg.k_e * self.i_m

        tel = {
            "v_bat_term": float(cfg.v_oc_bat - self.i_bat * cfg.r_bat),
            "v_prot": float(self.v_prot),
            "v_5v_reg": float(self.v_c2),
            "v_esp_5v": float(self.v_esp_5v),
            "v_3v3": float(self.v_3v3),
            "i_bat": float(self.i_bat),
            "i_motor_max": float(np.max(np.abs(self.i_m))),
            "i_tb_ch_max": float(np.max(np.abs(self.i_m)) * (0.5 if cfg.parallel_tb_ch else 1.0)),
            "tau_motor_max": float(np.max(np.abs(tau_out))),
            "p_mos_each_w": float(p_mos_each),
            "p_tb_ic_w": float(p_tb_ic),
            "t_mos": float(self.t_mos),
            "t_tb": float(self.t_tb),
            "t_mot": float(self.t_mot),
            "brownout": bool(self.brownout_flag),
            "tb_shutdown": bool(self.tb_shutdown),
        }
        return tau_out, tel


# ── MUJOCO 3D MODEL BUILDER (V1 4WD vs V2 2WD INCLINED ON Ø770 mm DOHYO) ──
def build_combat_xml() -> str:
    """
    Build valid MuJoCo MJCF XML with:
      - Official Ø770 mm (R = 0.385 m) matte black Mini-Sumo Dohyo w/ white Tawara ring.
      - V1 (4WD) facing +X, starting at x = -0.18 m.
      - V2 (2WD Inclined) facing -X (rotated 180 deg around Z), starting at x = +0.18 m.
      - Exact CAD wheel centers, blade ramp angles, steel blade tip heights (0.22 mm vs 0.18 mm),
        and 500 g total mass budget per robot.
    """
    # Exact convex prism wedge vertices in robot local frame (X=forward, Y=left, Z=up)
    # Robot body origin is directly under CAD CoM (V1: y_cad=45.2mm, V2: y_cad=38.2mm)
    # V1 wedge: x_cad = 80..99.6 mm -> x_rel = 0.0348..0.0544 m; tip z = 0.00022 m!
    # V2 wedge: x_cad = 81.3..99.6 mm -> x_rel = 0.0431..0.0614 m; tip z = 0.00018 m!
    return """
<mujoco model="minisumo_v1_vs_v2_combat">
  <compiler angle="degree" coordinate="local" inertiafromgeom="auto"/>
  <option timestep="0.0005" gravity="0 0 -9.81" integrator="implicitfast" noslip_iterations="8" iterations="60"/>

  <default>
    <joint damping="0.001" armature="0.00005"/>
    <geom solref="0.004 1.0" solimp="0.95 0.99 0.001" margin="0.0"/>
  </default>

  <asset>
    <texture name="floor_tex" type="2d" builtin="checker" width="256" height="256" rgb1="0.14 0.15 0.17" rgb2="0.16 0.17 0.19"/>
    <material name="mat_floor" texture="floor_tex" texrepeat="6 6" reflectance="0.05"/>
    <material name="mat_dohyo" rgba="0.10 0.11 0.13 1" reflectance="0.08" shininess="0.2"/>
    <material name="mat_tawara" rgba="0.93 0.93 0.90 1"/>
    <material name="mat_chassis" rgba="0.23 0.25 0.29 1"/>
    <material name="mat_blade_red" rgba="0.78 0.19 0.19 1"/>
    <material name="mat_steel" rgba="0.82 0.85 0.88 1" shininess="0.9" specular="0.8"/>
    <material name="mat_yellow" rgba="0.96 0.77 0.02 1"/>
    <material name="mat_silicone" rgba="0.00 0.66 0.59 1"/>
    <material name="mat_pcb" rgba="0.11 0.37 0.23 1"/>
    <material name="mat_tb6612" rgba="0.78 0.15 0.15 1"/>
    <material name="mat_buck" rgba="0.11 0.37 0.65 1"/>
    <material name="mat_lipo" rgba="0.12 0.42 0.84 1"/>

    <!-- V1 Steel/Plastic Wedge Collision Mesh (CoM offset y_cad = 0.0452 m) -->
    <!-- Ramp: (0.0423, 0.0085) -> (0.0544, 0.00022) [34.4 deg] -->
    <mesh name="v1_wedge_mesh" vertex="
      0.0346 -0.0485 0.0040   0.0346  0.0485 0.0040
      0.0423 -0.0485 0.0088   0.0423  0.0485 0.0088
      0.0544 -0.0485 0.00022  0.0544  0.0485 0.00022
      0.0423 -0.0485 0.0012   0.0423  0.0485 0.0012
      0.0346 -0.0330 0.0180   0.0346  0.0330 0.0180
    "/>

    <!-- V2 Steel/Plastic Wedge Collision Mesh (CoM offset y_cad = 0.0382 m) -->
    <!-- Ramp: (0.0478, 0.0088) -> (0.0614, 0.00018) [32.4 deg] -->
    <mesh name="v2_wedge_mesh" vertex="
      0.0431 -0.0485 0.0035   0.0431  0.0485 0.0035
      0.0478 -0.0485 0.0091   0.0478  0.0485 0.0091
      0.0614 -0.0485 0.00018  0.0614  0.0485 0.00018
      0.0498 -0.0485 0.0006   0.0498  0.0485 0.0006
      0.0431 -0.0330 0.0220   0.0431  0.0330 0.0220
    "/>
  </asset>

  <worldbody>
    <light pos="0.0 -0.6 1.2" dir="0.0 0.45 -0.9" diffuse="0.95 0.95 0.95" specular="0.3 0.3 0.3" castshadow="true"/>
    <light pos="0.6 0.6 0.9" dir="-0.5 -0.5 -0.7" diffuse="0.45 0.45 0.50" castshadow="false"/>

    <!-- Arena outer drop floor (25 mm below Dohyo surface) -->
    <geom name="outer_floor" type="plane" pos="0 0 -0.025" size="2 2 0.05" material="mat_floor" friction="0.6 0.01 0.001"/>

    <!-- Official Mini-Sumo Dohyo: Ø770 mm (R = 0.385 m), top surface Z = 0.0 -->
    <body name="dohyo" pos="0 0 -0.0125">
      <geom name="dohyo_ring" type="cylinder" size="0.385 0.0125" material="mat_dohyo" condim="4" friction="1.45 0.005 0.0005"/>
      <!-- Visual white Tawara border band -->
      <geom name="tawara_outer" type="cylinder" pos="0 0 0.0122" size="0.385 0.0004" material="mat_tawara" contype="0" conaffinity="0"/>
      <geom name="dohyo_inner_black" type="cylinder" pos="0 0 0.01235" size="0.360 0.0004" material="mat_dohyo" contype="0" conaffinity="0"/>
    </body>

    <!-- ══════════════════════════════════════════════════════════════════ -->
    <!-- ROBOT V1: 4WD MINI-SUMO (500.0 g, facing +X, starts at x = -0.18 m) -->
    <!-- ══════════════════════════════════════════════════════════════════ -->
    <body name="v1_body" pos="-0.180 0.0 0.0" euler="0 0 0">
      <freejoint name="v1_free"/>
      <!-- Main chassis mass block (360 g + 40 g wedge + 100 g wheels = 500.0 g EXACT!) -->
      <geom name="v1_chassis_col" type="box" pos="-0.0053 0 0.032" size="0.039 0.033 0.027" mass="0.300" material="mat_chassis" friction="0.35 0.005 0.001"/>
      <!-- Visual tall chassis shell, TT cans, battery, populated PCB -->
      <geom name="v1_upper_vis" type="box" pos="-0.0053 0 0.062" size="0.036 0.031 0.016" mass="0.035" material="mat_yellow" contype="0" conaffinity="0"/>
      <geom name="v1_lipo_vis" type="box" pos="0.0 0 0.029" size="0.027 0.008 0.015" mass="0.0001" material="mat_lipo" contype="0" conaffinity="0"/>
      <geom name="v1_pcb_vis" type="box" pos="-0.0007 0 0.0818" size="0.037 0.043 0.001" mass="0.025" material="mat_pcb" contype="0" conaffinity="0"/>
      <geom name="v1_tb_l_vis" type="box" pos="0.018 0.021 0.091" size="0.010 0.010 0.003" mass="0.0001" material="mat_tb6612" contype="0" conaffinity="0"/>
      <geom name="v1_tb_r_vis" type="box" pos="0.018 -0.009 0.091" size="0.010 0.010 0.003" mass="0.0001" material="mat_tb6612" contype="0" conaffinity="0"/>
      <geom name="v1_buck_vis" type="box" pos="-0.006 -0.017 0.093" size="0.011 0.021 0.005" mass="0.0001" material="mat_buck" contype="0" conaffinity="0"/>

      <!-- Sloped Front Blade + Steel Razor Edge (tip z = 0.22 mm!) -->
      <geom name="v1_wedge" type="mesh" mesh="v1_wedge_mesh" mass="0.0396" material="mat_steel" condim="3" friction="0.18 0.002 0.0002"/>
      <geom name="v1_blade_red_vis" type="box" pos="0.038 0 0.012" size="0.005 0.033 0.009" mass="0.0001" material="mat_blade_red" contype="0" conaffinity="0"/>

      <!-- 4x Articulated Motorized Silicone Wheels (Ø40.0 x 14.5 mm, 25 g each) -->
      <body name="v1_w_fl" pos="0.0213 0.04125 0.020">
        <joint name="v1_j_fl" type="hinge" axis="0 1 0"/>
        <geom name="v1_g_fl" type="cylinder" euler="90 0 0" size="0.020 0.00725" mass="0.025" material="mat_silicone" condim="4" friction="1.45 0.008 0.001"/>
      </body>
      <body name="v1_w_rl" pos="-0.0217 0.04125 0.020">
        <joint name="v1_j_rl" type="hinge" axis="0 1 0"/>
        <geom name="v1_g_rl" type="cylinder" euler="90 0 0" size="0.020 0.00725" mass="0.025" material="mat_silicone" condim="4" friction="1.45 0.008 0.001"/>
      </body>
      <body name="v1_w_fr" pos="0.0213 -0.04125 0.020">
        <joint name="v1_j_fr" type="hinge" axis="0 1 0"/>
        <geom name="v1_g_fr" type="cylinder" euler="90 0 0" size="0.020 0.00725" mass="0.025" material="mat_silicone" condim="4" friction="1.45 0.008 0.001"/>
      </body>
      <body name="v1_w_rr" pos="-0.0217 -0.04125 0.020">
        <joint name="v1_j_rr" type="hinge" axis="0 1 0"/>
        <geom name="v1_g_rr" type="cylinder" euler="90 0 0" size="0.020 0.00725" mass="0.025" material="mat_silicone" condim="4" friction="1.45 0.008 0.001"/>
      </body>
    </body>

    <!-- ══════════════════════════════════════════════════════════════════════════ -->
    <!-- ROBOT V2: 2WD INCLINED MINI-SUMO (500.0 g, facing -X, starts at x=+0.18 m) -->
    <!-- ══════════════════════════════════════════════════════════════════════════ -->
    <body name="v2_body" pos="0.180 0.0 0.0" euler="0 0 180">
      <freejoint name="v2_free"/>
      <!-- Low-CG Rear-biased Chassis Mass Block (rear wheels carry ~68% static weight; 500.0 g EXACT!) -->
      <geom name="v2_chassis_col" type="box" pos="-0.0060 0 0.020" size="0.036 0.0315 0.015" mass="0.335" material="mat_chassis" friction="0.30 0.005 0.001"/>
      <geom name="v2_rear_ballast" type="box" pos="-0.030 0 0.018" size="0.008 0.028 0.014" mass="0.040" material="mat_chassis" contype="0" conaffinity="0"/>
      <!-- Visual 22° inclined populated PCB + modules -->
      <geom name="v2_pcb_vis" type="box" pos="0.0055 0 0.0424" euler="0 22 0" size="0.037 0.043 0.001" mass="0.025" material="mat_pcb" contype="0" conaffinity="0"/>
      <geom name="v2_tb_l_vis" type="box" pos="0.022 0.021 0.045" euler="0 22 0" size="0.010 0.010 0.003" mass="0.0001" material="mat_tb6612" contype="0" conaffinity="0"/>
      <geom name="v2_tb_r_vis" type="box" pos="0.022 -0.009 0.045" euler="0 22 0" size="0.010 0.010 0.003" mass="0.0001" material="mat_tb6612" contype="0" conaffinity="0"/>
      <geom name="v2_buck_vis" type="box" pos="-0.001 -0.017 0.056" euler="0 22 0" size="0.011 0.021 0.005" mass="0.0001" material="mat_buck" contype="0" conaffinity="0"/>

      <!-- Sloped Front Blade + Steel Razor Edge (tip z = 0.18 mm!) -->
      <geom name="v2_wedge" type="mesh" mesh="v2_wedge_mesh" mass="0.0296" material="mat_steel" condim="3" friction="0.18 0.002 0.0002"/>
      <geom name="v2_blade_red_vis" type="box" pos="0.045 0 0.013" size="0.004 0.033 0.010" mass="0.0001" material="mat_blade_red" contype="0" conaffinity="0"/>

      <!-- 2x Integrated Low-Friction Front Skid Runners (touching Z = 0.0, μ = 0.18) -->
      <geom name="v2_skid_l" type="box" pos="0.0498  0.026 0.0020" size="0.0040 0.003 0.0020" mass="0.005" material="mat_blade_red" condim="3" friction="0.18 0.002 0.0002"/>
      <geom name="v2_skid_r" type="box" pos="0.0498 -0.026 0.0020" size="0.0040 0.003 0.0020" mass="0.005" material="mat_blade_red" condim="3" friction="0.18 0.002 0.0002"/>

      <!-- 2x Wide Articulated Motorized Rear Silicone Wheels (Ø40.0 x 16.0 mm, 30 g each) -->
      <body name="v2_w_rl" pos="-0.0177 0.0405 0.020">
        <joint name="v2_j_rl" type="hinge" axis="0 1 0"/>
        <geom name="v2_g_rl" type="cylinder" euler="90 0 0" size="0.020 0.0080" mass="0.030" material="mat_silicone" condim="4" friction="1.50 0.008 0.001"/>
      </body>
      <body name="v2_w_rr" pos="-0.0177 -0.0405 0.020">
        <joint name="v2_j_rr" type="hinge" axis="0 1 0"/>
        <geom name="v2_g_rr" type="cylinder" euler="90 0 0" size="0.020 0.0080" mass="0.030" material="mat_silicone" condim="4" friction="1.50 0.008 0.001"/>
      </body>
    </body>
  </worldbody>

  <actuator>
    <motor name="v1_act_fl" joint="v1_j_fl" gear="1" ctrllimited="true" ctrlrange="-0.35 0.35"/>
    <motor name="v1_act_rl" joint="v1_j_rl" gear="1" ctrllimited="true" ctrlrange="-0.35 0.35"/>
    <motor name="v1_act_fr" joint="v1_j_fr" gear="1" ctrllimited="true" ctrlrange="-0.35 0.35"/>
    <motor name="v1_act_rr" joint="v1_j_rr" gear="1" ctrllimited="true" ctrlrange="-0.35 0.35"/>
    <motor name="v2_act_rl" joint="v2_j_rl" gear="1" ctrllimited="true" ctrlrange="-0.35 0.35"/>
    <motor name="v2_act_rr" joint="v2_j_rr" gear="1" ctrllimited="true" ctrlrange="-0.35 0.35"/>
  </actuator>
</mujoco>
"""


def run_combat_test() -> tuple[dict, list[np.ndarray]]:
    xml = build_combat_xml()
    model = mujoco.MjModel.from_xml_string(xml)
    data = mujoco.MjData(model)

    # Confirm masses
    v1_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "v1_body")
    v2_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "v2_body")
    v1_mass = float(model.body_subtreemass[v1_id])
    v2_mass = float(model.body_subtreemass[v2_id])
    print(f"MuJoCo V1 total mass: {v1_mass*1000:.1f} g | V2 total mass: {v2_mass*1000:.1f} g")

    cfg_v1 = SimConfig(name="V1 4WD", num_motors=4, parallel_tb_ch=False, v_oc_bat=8.0, buck_type="MP1584EN")
    cfg_v2 = SimConfig(name="V2 2WD", num_motors=2, parallel_tb_ch=True,  v_oc_bat=8.0, buck_type="MP1584EN")
    el_v1 = ElectricalState(cfg_v1)
    el_v2 = ElectricalState(cfg_v2)

    j_v1 = [mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, n) for n in ("v1_j_fl", "v1_j_rl", "v1_j_fr", "v1_j_rr")]
    j_v2 = [mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, n) for n in ("v2_j_rl", "v2_j_rr")]
    qvel_v1 = [model.jnt_dofadr[j] for j in j_v1]
    qvel_v2 = [model.jnt_dofadr[j] for j in j_v2]

    # Try offscreen renderer for real 3D snapshots
    renderer = None
    try:
        renderer = mujoco.Renderer(model, height=480, width=640)
        cam = mujoco.MjvCamera()
        cam.lookat[:] = [0.0, 0.0, 0.04]
        cam.distance = 0.56
        cam.elevation = -22.0
        cam.azimuth = 110.0
    except Exception as e:
        print(f"WARN: Offscreen renderer unavailable ({e}); skipping snapshots.")

    sim_time = 4.5
    dt_elec = 0.001
    n_steps = int(sim_time / dt_elec)
    sub_mj = int(round(dt_elec / model.opt.timestep))
    snap_times = [0.0, 0.52, 1.30, 3.20]
    snaps: list[np.ndarray] = []

    hist = {k: [] for k in (
        "t", "v1_x", "v2_x", "v1_z", "v2_z", "v1_pitch_deg", "v2_pitch_deg",
        "v1_vprot", "v2_vprot", "v1_vesp", "v2_vesp", "v1_ibat", "v2_ibat",
        "v1_imot", "v2_imot", "v1_itbch", "v2_itbch", "v1_tau", "v2_tau",
        "v1_ttb", "v2_ttb", "v1_tmos", "v2_tmos", "v1_spd", "v2_spd",
    )}

    # Let robots settle 40 ms before full-throttle charge
    for _ in range(80):
        mujoco.mj_step(model, data)

    def body_pitch_deg(quat: np.ndarray) -> float:
        w, x, y, z = quat
        sinp = 2.0 * (w * y - z * x)
        sinp = max(-1.0, min(1.0, sinp))
        return math.degrees(math.asin(sinp))

    for step in range(n_steps):
        t = step * dt_elec
        # 80 ms PWM soft-start ramp (recommended anti-inrush firmware)
        pwm_mag = min(1.0, t / 0.08) if t >= 0.0 else 0.0
        pwm_v1 = np.full(4, pwm_mag)
        pwm_v2 = np.full(2, pwm_mag)

        w1 = np.array([data.qvel[idx] for idx in qvel_v1])
        w2 = np.array([data.qvel[idx] for idx in qvel_v2])

        tau1, tel1 = el_v1.step(dt_elec, pwm_v1, w1, t)
        tau2, tel2 = el_v2.step(dt_elec, pwm_v2, w2, t)

        data.ctrl[0:4] = tau1
        data.ctrl[4:6] = tau2

        for _ in range(sub_mj):
            mujoco.mj_step(model, data)

        # Log every 5 ms
        if step % 5 == 0:
            p1 = data.xpos[v1_id]
            p2 = data.xpos[v2_id]
            q1 = data.xquat[v1_id]
            q2 = data.xquat[v2_id]
            hist["t"].append(t)
            hist["v1_x"].append(float(p1[0] * 1000.0))
            hist["v2_x"].append(float(p2[0] * 1000.0))
            hist["v1_z"].append(float(p1[2] * 1000.0))
            hist["v2_z"].append(float(p2[2] * 1000.0))
            hist["v1_pitch_deg"].append(body_pitch_deg(q1))
            hist["v2_pitch_deg"].append(-body_pitch_deg(q2))  # flipped 180 deg
            hist["v1_vprot"].append(tel1["v_prot"])
            hist["v2_vprot"].append(tel2["v_prot"])
            hist["v1_vesp"].append(tel1["v_esp_5v"])
            hist["v2_vesp"].append(tel2["v_esp_5v"])
            hist["v1_ibat"].append(tel1["i_bat"])
            hist["v2_ibat"].append(tel2["i_bat"])
            hist["v1_imot"].append(tel1["i_motor_max"])
            hist["v2_imot"].append(tel2["i_motor_max"])
            hist["v1_itbch"].append(tel1["i_tb_ch_max"])
            hist["v2_itbch"].append(tel2["i_tb_ch_max"])
            hist["v1_tau"].append(tel1["tau_motor_max"])
            hist["v2_tau"].append(tel2["tau_motor_max"])
            hist["v1_ttb"].append(tel1["t_tb"])
            hist["v2_ttb"].append(tel2["t_tb"])
            hist["v1_tmos"].append(tel1["t_mos"])
            hist["v2_tmos"].append(tel2["t_mos"])
            hist["v1_spd"].append(float(np.mean(w1) * 0.020))
            hist["v2_spd"].append(float(np.mean(w2) * 0.020))

        # Capture 4 combat snapshots
        if renderer is not None and snap_times and t >= snap_times[0]:
            snap_times.pop(0)
            mid_x = 0.5 * (data.xpos[v1_id][0] + data.xpos[v2_id][0])
            cam.lookat[:] = [mid_x, 0.0, 0.045]
            renderer.update_scene(data, camera=cam)
            snaps.append(renderer.render().copy())

    if renderer is not None:
        renderer.close()

    # Determine winner (who stayed inside R=385 mm or pushed opponent farther back!)
    v1_out = any(abs(x) > 385.0 or z < -12.0 for x, z in zip(hist["v1_x"], hist["v1_z"]))
    v2_out = any(abs(x) > 385.0 or z < -12.0 for x, z in zip(hist["v2_x"], hist["v2_z"]))
    summary = {
        "v1_mass_g": round(v1_mass * 1000.0, 1),
        "v2_mass_g": round(v2_mass * 1000.0, 1),
        "v1_final_x_mm": round(hist["v1_x"][-1], 1),
        "v2_final_x_mm": round(hist["v2_x"][-1], 1),
        "v1_ring_out": v1_out,
        "v2_ring_out": v2_out,
        "v1_peak_ibat_a": round(max(hist["v1_ibat"]), 3),
        "v2_peak_ibat_a": round(max(hist["v2_ibat"]), 3),
        "v1_min_vprot_v": round(min(hist["v1_vprot"]), 3),
        "v2_min_vprot_v": round(min(hist["v2_vprot"]), 3),
        "v1_min_vesp_v": round(min(hist["v1_vesp"]), 3),
        "v2_min_vesp_v": round(min(hist["v2_vesp"]), 3),
        "v1_peak_imot_a": round(max(hist["v1_imot"]), 3),
        "v2_peak_imot_a": round(max(hist["v2_imot"]), 3),
        "v1_peak_itb_ch_a": round(max(hist["v1_itbch"]), 3),
        "v2_peak_itb_ch_a": round(max(hist["v2_itbch"]), 3),
        "v1_peak_tau_nm": round(max(hist["v1_tau"]), 4),
        "v2_peak_tau_nm": round(max(hist["v2_tau"]), 4),
        "v1_max_pitch_deg": round(max(abs(p) for p in hist["v1_pitch_deg"]), 2),
        "v2_max_pitch_deg": round(max(abs(p) for p in hist["v2_pitch_deg"]), 2),
        "v1_max_z_mm": round(max(hist["v1_z"]), 2),
        "v2_max_z_mm": round(max(hist["v2_z"]), 2),
        "v1_brownout_count": el_v1.brownout_count,
        "v2_brownout_count": el_v2.brownout_count,
        "v1_tb_shutdown": el_v1.tb_shutdown,
        "v2_tb_shutdown": el_v2.tb_shutdown,
        "history": hist,
    }
    return summary, snaps


def run_electrical_stress_tests() -> dict:
    """Test 2 (Plugging Shock +100% -> -100%) + Test 3 (15 s Stall Thermal & Failure Matrix)."""
    dt = 0.001

    # ── Test 2: Instant Plugging Reversal (0..0.8s +100%, 0.8..2.0s -100%) ──
    def sim_plugging(cfg: SimConfig, deadtime_s: float = 0.0, ramp_s: float = 0.0):
        el = ElectricalState(cfg)
        n = int(2.0 / dt)
        ts, vp, ve, ib, im, tm = [], [], [], [], [], []
        omega_free = np.full(cfg.num_motors, 22.0)  # ~210 RPM coasting
        for k in range(n):
            t = k * dt
            if t < 0.8:
                u = 1.0
                w = omega_free
            elif t < 0.8 + deadtime_s:
                u = 0.0
                w = omega_free * (1.0 - (t - 0.8) * 1.5)
            else:
                tr = t - 0.8 - deadtime_s
                if ramp_s > 0.0:
                    u = 1.0 - 2.0 * min(1.0, tr / ramp_s)  # smooth +1 -> -1 ramp
                else:
                    u = -1.0
                # Decelerate through 0 during plugging/ramping
                w = np.maximum(-18.0, omega_free - (110.0 if ramp_s == 0 else 85.0) * tr)
            tau, tel = el.step(dt, np.full(cfg.num_motors, u), w, t, wifi_burst=(0.8 <= t <= 0.9))
            ts.append(t); vp.append(tel["v_prot"]); ve.append(tel["v_esp_5v"])
            ib.append(tel["i_bat"]); im.append(tel["i_motor_max"]); tm.append(tel["tau_motor_max"])
        return {
            "t": ts, "v_prot": vp, "v_esp": ve, "i_bat": ib, "i_mot": im, "tau_max": tm,
            "peak_ibat_a": round(max(ib), 3),
            "peak_imot_a": round(max(im), 3),
            "peak_tau_nm": round(max(tm), 4),
            "min_vprot_v": round(min(vp), 3),
            "min_vesp_v": round(min(ve), 3),
            "brownout_count": el.brownout_count,
        }

    plug_v1_raw  = sim_plugging(SimConfig("V1 raw",  4, False, v_oc_bat=8.4, buck_type="MP1584EN"))
    plug_v2_raw  = sim_plugging(SimConfig("V2 raw",  2, True,  v_oc_bat=8.4, buck_type="MP1584EN"))
    plug_v1_ramp = sim_plugging(SimConfig("V1 ramp", 4, False, v_oc_bat=8.4, buck_type="MP1584EN"), deadtime_s=0.04, ramp_s=0.18)

    # ── Test 3: 30 s Continuous Stall Thermal & Failure Matrix ──
    scenarios = [
        ("V1 | LiPo 2S 8.4V (llena) + MP1584",    SimConfig("V1 84",    4, False, v_oc_bat=8.4, r_bat=0.045, c_bulk1_f=1000e-6, buck_type="MP1584EN")),
        ("V1 | LiPo 2S 8.0V + MP1584 + 1000uF",   SimConfig("V1 nom",   4, False, v_oc_bat=8.0, r_bat=0.045, c_bulk1_f=1000e-6, buck_type="MP1584EN")),
        ("V2 | LiPo 2S 8.0V + MP1584 + 1000uF",   SimConfig("V2 nom",   2, True,  v_oc_bat=8.0, r_bat=0.045, c_bulk1_f=1000e-6, buck_type="MP1584EN")),
        ("V1 | LiPo 2S 6.6V (baja) + LM2596",     SimConfig("V1 lowLM", 4, False, v_oc_bat=6.6, r_bat=0.080, c_bulk1_f=1000e-6, buck_type="LM2596")),
        ("V1 | LiPo 2S 6.6V (baja) + MP1584",     SimConfig("V1 lowMP", 4, False, v_oc_bat=6.6, r_bat=0.080, c_bulk1_f=1000e-6, buck_type="MP1584EN")),
        ("V2 | LiPo 2S 6.6V (baja) + MP1584",     SimConfig("V2 lowMP", 2, True,  v_oc_bat=6.6, r_bat=0.080, c_bulk1_f=1000e-6, buck_type="MP1584EN")),
        ("V1 | 18650 baratas (Rint=0.35Ω) + LM",  SimConfig("V1 bad",   4, False, v_oc_bat=7.2, r_bat=0.350, c_bulk1_f=100e-6,  buck_type="LM2596")),
        ("V2 | 18650 baratas (Rint=0.35Ω) + MP",  SimConfig("V2 bad",   2, True,  v_oc_bat=7.2, r_bat=0.350, c_bulk1_f=100e-6,  buck_type="MP1584EN")),
        ("V1 | Sin C_BULK1 + LiPo 2S 7.4V",       SimConfig("V1 nocap", 4, False, v_oc_bat=7.4, r_bat=0.080, c_bulk1_f=0.0,     buck_type="LM2596")),
    ]

    matrix = []
    stall_curves = {}
    for label, cfg in scenarios:
        el = ElectricalState(cfg)
        dt_th = 0.004
        n = int(30.0 / dt_th)
        ts, t_tb_l, t_mos_l, t_mot_l, v_esp_l, ib_l = [], [], [], [], [], []
        t_trip = None
        for k in range(n):
            t = k * dt_th
            # Full locked-rotor stall @ omega = 0
            _, tel = el.step(dt_th, np.ones(cfg.num_motors), np.zeros(cfg.num_motors), t, wifi_burst=(k % 125 < 12), n_sub=8)
            if tel["tb_shutdown"] and t_trip is None:
                t_trip = round(t, 2)
            if k % 12 == 0:
                ts.append(t); t_tb_l.append(tel["t_tb"]); t_mos_l.append(tel["t_mos"])
                t_mot_l.append(tel["t_mot"]); v_esp_l.append(tel["v_esp_5v"]); ib_l.append(tel["i_bat"])
        matrix.append({
            "scenario": label,
            "cfg_v_oc": cfg.v_oc_bat,
            "r_bat_ohm": cfg.r_bat,
            "buck": cfg.buck_type,
            "i_bat_stall_a": round(ib_l[5], 2),
            "i_mot_stall_a": round(float(np.max(np.abs(el.i_m))), 2),
            "i_tb_ch_stall_a": round(float(np.max(np.abs(el.i_m)) * (0.5 if cfg.parallel_tb_ch else 1.0)), 2),
            "v_prot_stall_v": round(el.v_prot, 2),
            "v_esp_min_v": round(min(v_esp_l), 2),
            "brownout_events": el.brownout_count,
            "t_mos_30s_c": round(max(t_mos_l), 1),
            "t_tb_30s_c": round(max(t_tb_l), 1),
            "t_mot_30s_c": round(max(t_mot_l), 1),
            "tb_trip_time_s": t_trip,
        })
        stall_curves[label] = {
            "t": ts, "t_tb": t_tb_l, "t_mos": t_mos_l, "t_mot": t_mot_l, "v_esp": v_esp_l, "i_bat": ib_l
        }

    # Assert strictly finite outputs (no NaN / Inf allowed!)
    for row in matrix:
        for k, v in row.items():
            if isinstance(v, (int, float)) and not isinstance(v, bool):
                assert math.isfinite(v), f"Non-finite value in failure_matrix[{row['scenario']}][{k}] = {v}"

    return {
        "plugging": {
            "v1_raw": plug_v1_raw,
            "v2_raw": plug_v2_raw,
            "v1_soft_ramp_180ms": plug_v1_ramp,
        },
        "failure_matrix": matrix,
        "stall_curves": stall_curves,
    }


def generate_plots(combat: dict, snaps: list[np.ndarray], elec: dict) -> None:
    plt.rcParams.update({"font.size": 9, "axes.grid": True, "grid.alpha": 0.3})

    # 1. Combat 3D Snapshots (MuJoCo offscreen render)
    if snaps:
        fig, axes = plt.subplots(2, 2, figsize=(11.5, 7.6), dpi=130)
        titles = ["t = 0.00 s (Salida)", "t = 0.52 s (Impacto de cuchillas)", "t = 1.30 s (Empuje y elevación)", "t = 3.20 s (Resultado en Dohyo)"]
        for ax, img, ttl in zip(axes.flat, snaps, titles):
            ax.imshow(img)
            ax.set_title(ttl, fontweight="bold")
            ax.axis("off")
        fig.suptitle("Simulación Física 3D MuJoCo — V1 (4WD, izquierda) vs V2 (2WD Inclinado, derecha)", fontsize=12, fontweight="bold")
        fig.tight_layout()
        fig.savefig(OUT_DIR / "combat_snapshots_v1_vs_v2.png")
        plt.close(fig)

    # 2. Combat Physics Telemetry
    h = combat["history"]
    t = np.array(h["t"])
    fig, axs = plt.subplots(2, 2, figsize=(12, 7.5), dpi=130)

    axs[0, 0].plot(t, h["v1_x"], label="V1 4WD (X mm)", lw=2, color="#E53935")
    axs[0, 0].plot(t, h["v2_x"], label="V2 2WD Inclinado (X mm)", lw=2, color="#00897B")
    axs[0, 0].axhline(385, ls="--", color="k", alpha=0.5, label="Borde Dohyo (±385 mm)")
    axs[0, 0].axhline(-385, ls="--", color="k", alpha=0.5)
    axs[0, 0].set_title("Posición Longitudinal en Dohyo (X)")
    axs[0, 0].set_ylabel("Posición X (mm)")
    axs[0, 0].legend(fontsize=8)

    axs[0, 1].plot(t, h["v1_pitch_deg"], label="V1 4WD Pitch (°)", lw=2, color="#E53935")
    axs[0, 1].plot(t, h["v2_pitch_deg"], label="V2 2WD Pitch (°)", lw=2, color="#00897B")
    axs[0, 1].set_title("Ángulo de Inclinación / Levantamiento (Pitch)")
    axs[0, 1].set_ylabel("Pitch (°)")
    axs[0, 1].legend(fontsize=8)

    axs[1, 0].plot(t, h["v1_z"], label="V1 4WD Altura CoM/Base (mm)", lw=2, color="#E53935")
    axs[1, 0].plot(t, h["v2_z"], label="V2 2WD Altura CoM/Base (mm)", lw=2, color="#00897B")
    axs[1, 0].set_title("Elevación Vertical en Choque de Cuchillas (Z)")
    axs[1, 0].set_xlabel("Tiempo (s)")
    axs[1, 0].set_ylabel("Altura Z (mm)")
    axs[1, 0].legend(fontsize=8)

    axs[1, 1].plot(t, np.array(h["v1_tau"]) * 100.0 / 9.81, label="V1 4WD Torque/motor (kg·cm)", lw=2, color="#E53935")
    axs[1, 1].plot(t, np.array(h["v2_tau"]) * 100.0 / 9.81, label="V2 2WD Torque/motor (kg·cm)", lw=2, color="#00897B")
    axs[1, 1].axhline(1.63, ls="--", color="#FF6F00", label="Límite engrane plástico TT (~1.63 kg·cm)")
    axs[1, 1].set_title("Torque por Motor TT (1:48)")
    axs[1, 1].set_xlabel("Tiempo (s)")
    axs[1, 1].set_ylabel("Torque (kg·cm)")
    axs[1, 1].legend(fontsize=8)

    fig.suptitle("Dinámica de Combate V1 (4WD) vs V2 (2WD Inclinado) — MuJoCo 3D + Motor TT 1:48 Real", fontsize=12, fontweight="bold")
    fig.tight_layout()
    fig.savefig(OUT_DIR / "sim_fisica_v1_vs_v2.png")
    plt.close(fig)

    # 3. Electrical Voltages & Currents (Combat + Plugging Shock)
    fig, axs = plt.subplots(2, 2, figsize=(12, 7.8), dpi=130)
    axs[0, 0].plot(t, h["v1_vprot"], label="V1 VBAT_PROT", lw=1.8, color="#E53935")
    axs[0, 0].plot(t, h["v2_vprot"], label="V2 VBAT_PROT", lw=1.8, color="#00897B")
    axs[0, 0].plot(t, h["v1_vesp"], label="V1 ESP_5V (tras SS34)", lw=1.4, ls="--", color="#B71C1C")
    axs[0, 0].plot(t, h["v2_vesp"], label="V2 ESP_5V (tras SS34)", lw=1.4, ls="--", color="#004D40")
    axs[0, 0].axhline(4.0, ls=":", color="k", label="Brownout ESP32 (4.0 V)")
    axs[0, 0].set_title("Voltajes en Combate (2S LiPo 8.0 V, MP1584EN)")
    axs[0, 0].set_ylabel("Voltaje (V)")
    axs[0, 0].set_ylim(3.5, 8.3)
    axs[0, 0].legend(fontsize=7.5)

    axs[0, 1].plot(t, h["v1_ibat"], label="V1 I_BAT total (4 motores)", lw=1.8, color="#E53935")
    axs[0, 1].plot(t, h["v2_ibat"], label="V2 I_BAT total (2 motores)", lw=1.8, color="#00897B")
    axs[0, 1].plot(t, h["v1_itbch"], label="V1 I/canal TB6612", lw=1.3, ls="--", color="#FF7043")
    axs[0, 1].plot(t, h["v2_itbch"], label="V2 I/canal TB6612 (paralelo)", lw=1.3, ls="--", color="#26A69A")
    axs[0, 1].axhline(1.2, ls=":", color="#D32F2F", label="Límite cont. TB6612 (1.2 A/ch)")
    axs[0, 1].set_title("Corrientes en Combate (Batería y por canal H-Bridge)")
    axs[0, 1].set_ylabel("Corriente (A)")
    axs[0, 1].legend(fontsize=7.5)

    p1 = elec["plugging"]["v1_raw"]
    p2 = elec["plugging"]["v2_raw"]
    p1d = elec["plugging"]["v1_soft_ramp_180ms"]
    tp = np.array(p1["t"])

    axs[1, 0].plot(tp, p1["i_bat"], label=f"V1 Inversión brusca (pico {p1['peak_ibat_a']:.1f} A)", lw=1.8, color="#E53935")
    axs[1, 0].plot(tp, p2["i_bat"], label=f"V2 Inversión brusca (pico {p2['peak_ibat_a']:.1f} A)", lw=1.8, color="#00897B")
    axs[1, 0].plot(tp, p1d["i_bat"], label=f"V1 rampa suave 180 ms (pico {p1d['peak_ibat_a']:.1f} A)", lw=1.6, ls="--", color="#1565C0")
    axs[1, 0].axhline(8.0, ls=":", color="k", label="Límite 2× AO3401A (8.0 A)")
    axs[1, 0].set_title("Prueba de Choque: Inversión +100% → -100% (t = 0.8 s, 8.4 V)")
    axs[1, 0].set_xlabel("Tiempo (s)")
    axs[1, 0].set_ylabel("Corriente Batería (A)")
    axs[1, 0].set_xlim(0.65, 1.35)
    axs[1, 0].legend(fontsize=7.5)

    axs[1, 1].plot(tp, p1["i_mot"], label=f"V1 I_motor (pico {p1['peak_imot_a']:.2f} A)", lw=1.8, color="#E53935")
    axs[1, 1].plot(tp, p2["i_mot"], label=f"V2 I_motor (pico {p2['peak_imot_a']:.2f} A)", lw=1.8, color="#00897B")
    axs[1, 1].axhline(3.2, ls="--", color="#D32F2F", label="Límite pico TB6612 (3.2 A)")
    axs[1, 1].set_title("Pico de Corriente por Motor en Inversión (Back-EMF)")
    axs[1, 1].set_xlabel("Tiempo (s)")
    axs[1, 1].set_ylabel("Corriente Motor (A)")
    axs[1, 1].set_xlim(0.65, 1.35)
    axs[1, 1].legend(fontsize=7.5)

    fig.suptitle("Telemetría Eléctrica: Voltajes, Corrientes y Pico de Inversión (Plugging)", fontsize=12, fontweight="bold")
    fig.tight_layout()
    fig.savefig(OUT_DIR / "sim_electrica_voltajes_corrientes.png")
    plt.close(fig)

    # 4. Thermal & Failure Matrix (15 s continuous locked-rotor stall)
    sc = elec["stall_curves"]
    fig, axs = plt.subplots(1, 2, figsize=(12.2, 5.2), dpi=130)

    c_v1_84  = sc["V1 | LiPo 2S 8.4V (llena) + MP1584"]
    c_v1_nom = sc["V1 | LiPo 2S 8.0V + MP1584 + 1000uF"]
    c_v2_nom = sc["V2 | LiPo 2S 8.0V + MP1584 + 1000uF"]

    ts = np.array(c_v1_nom["t"])
    axs[0].plot(ts, c_v1_84["t_tb"],  label="V1 TB6612FNG @ 8.4V (llena)", lw=2.1, color="#880E4F")
    axs[0].plot(ts, c_v1_nom["t_tb"], label="V1 TB6612FNG @ 8.0V (1 ch/motor)", lw=2.1, color="#E53935")
    axs[0].plot(ts, c_v2_nom["t_tb"], label="V2 TB6612FNG @ 8.0V (2 ch paralelo)", lw=2.1, color="#00897B")
    axs[0].plot(ts, c_v1_nom["t_mos"], label="V1 AO3401A (cada MOSFET)", lw=1.7, ls="--", color="#FB8C00")
    axs[0].plot(ts, c_v2_nom["t_mos"], label="V2 AO3401A (cada MOSFET)", lw=1.7, ls="--", color="#1E88E5")
    axs[0].plot(ts, c_v1_nom["t_mot"], label="V1 Bobinado TT", lw=1.5, ls=":", color="#6D4C41")
    axs[0].axhline(155, ls="--", color="#B71C1C", alpha=0.8, label="Apagado térmico TB6612 (155 °C)")
    axs[0].set_title("Calentamiento en Bloqueo Total (Stall 30 s)")
    axs[0].set_xlabel("Tiempo bloqueado (s)")
    axs[0].set_ylabel("Temperatura Estimada (°C)")
    axs[0].legend(fontsize=7.5)

    names = [m["scenario"].replace(" | ", "\n") for m in elec["failure_matrix"]]
    v_esps = [m["v_esp_min_v"] for m in elec["failure_matrix"]]
    colors = ["#C62828" if v < 4.0 else "#2E7D32" for v in v_esps]
    y_pos = np.arange(len(names))
    axs[1].barh(y_pos, v_esps, color=colors, alpha=0.88)
    axs[1].axvline(4.0, ls="--", color="#B71C1C", lw=1.5, label="Brownout ESP32-C3 (4.0 V)")
    axs[1].set_yticks(y_pos)
    axs[1].set_yticklabels(names, fontsize=7.5)
    axs[1].invert_yaxis()
    axs[1].set_xlim(0, 5.2)
    axs[1].set_xlabel("Voltaje Mínimo ESP_5V en Stall (V)")
    axs[1].set_title("Matriz de Brownout: ¿Qué combinación se reinicia?")
    for i, v in enumerate(v_esps):
        axs[1].text(v + 0.08, i, f"{v:.2f} V", va="center", fontsize=7.5, fontweight="bold")
    axs[1].legend(fontsize=8, loc="lower right")

    fig.suptitle("Análisis de Fallos Térmicos y Brownout — V1 (4WD) vs V2 (2WD Inclinado)", fontsize=12, fontweight="bold")
    fig.tight_layout()
    fig.savefig(OUT_DIR / "sim_failure_matrix.png")
    plt.close(fig)


def main():
    print("Running MuJoCo 3D Combat Physics + 1 kHz Coupled Electrical Simulation...")
    combat, snaps = run_combat_test()
    print("Running Electrical Plugging Shock & 15 s Stall Thermal Failure Matrix...")
    elec = run_electrical_stress_tests()

    generate_plots(combat, snaps, elec)

    # Save compact JSON summary (without bulky raw arrays)
    out = {
        "combat_summary": {k: v for k, v in combat.items() if k != "history"},
        "plugging_summary": {
            k: {sk: sv for sk, sv in v.items() if sk not in ("t", "v_prot", "v_esp", "i_bat", "i_mot", "tau_max")}
            for k, v in elec["plugging"].items()
        },
        "failure_matrix": elec["failure_matrix"],
    }
    (OUT_DIR / "sim_results.json").write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(out, indent=2, ensure_ascii=False))
    print("DONE. All plots and sim_results.json saved to:", OUT_DIR)


if __name__ == "__main__":
    main()
