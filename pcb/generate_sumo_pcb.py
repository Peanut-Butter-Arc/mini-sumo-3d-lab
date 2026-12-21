#!/usr/bin/env python3
"""
Generator for SUMO 4WD V1 (Mini-Sumo 10x10cm & Multi-Project Robotics Carrier PCB)
- 86.0 x 74.0 mm, 2-layer FR4, 1.6 mm, 1 oz Cu, R=2.5 mm corners
- 100% JLCPCB Basic Parts for all 28 SMD components (9 unique LCSC parts)
- Hand-soldered 2.54 mm headers: ESP32-C3 SuperMini, 2x TB6612FNG (4WD tank mode),
  nested dual/triple buck regulator bay (LM2596 / MP1584EN / Mini-360),
  2S LiPo terminal, power switch, bulk caps, 5V safety jumper, expansion headers.
- Exports:
  * sumo_4wd_v1.kicad_pcb  (KiCad 8/9/10 S-expression, version 20240108)
  * sumo_4wd_v1.kicad_pro  (2-layer JLCPCB design rules)
  * jlcpcb_bom.csv         (JLCPCB SMT Assembly BOM - 100% Basic Parts)
  * jlcpcb_cpl.csv         (JLCPCB SMT Pick & Place CPL - bottom-left origin)
  * bom_soldar_a_mano.csv  (Through-hole headers & modules checklist)
"""

from __future__ import annotations

import csv
import json
import math
import uuid
from dataclasses import dataclass, field
from pathlib import Path

BOARD_W = 86.0
BOARD_H = 74.0
CORNER_R = 2.5

OUT_DIR = Path(__file__).resolve().parent


def uid(seed: str) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_DNS, f"sumo4wd.v1.{seed}"))


def fmt(val: float) -> str:
    s = f"{val:.4f}".rstrip("0").rstrip(".")
    return "0" if s == "-0" else s


def rot_pt(x: float, y: float, deg: float) -> tuple[float, float]:
    a = math.radians(deg)
    ca, sa = math.cos(a), math.sin(a)
    return (x * ca + y * sa, -x * sa + y * ca)


@dataclass
class PadDef:
    num: str
    kind: str
    shape: str
    lx: float
    ly: float
    sx: float
    sy: float
    net: str = ""
    drill: float = 0.0
    layers: str = '"F.Cu" "F.Paste" "F.Mask"'
    rratio: float = 0.25


@dataclass
class CompDef:
    ref: str
    val: str
    fp_name: str
    x: float
    y: float
    rot: float
    pads: list[PadDef] = field(default_factory=list)
    body_w: float = 2.0
    body_h: float = 1.5
    courtyard_pad: float = 0.25
    attr: str = "smd"
    lcsc: str = ""
    mpn: str = ""
    jlcpcb_fp: str = ""
    jlcpcb_class: str = ""
    cpl_rot_offset: float = 0.0
    silk_rect: tuple[float, float, float, float] | None = None
    silk_circle: float | None = None
    ref_offset: tuple[float, float] = (0.0, -1.8)
    ref_size: float = 0.8
    show_ref: bool = True
    pin1_dot: tuple[float, float] | None = None
    cathode_bar_x: float | None = None
    extra_silk: list[tuple[str, float, float, float]] = field(default_factory=list)
    exclude_bom: bool = False


def make_r0603(ref: str, val: str, x: float, y: float, rot: float, n1: str, n2: str,
               lcsc: str, mpn: str, ref_offset: tuple[float, float] = (0.0, -1.5)) -> CompDef:
    return CompDef(
        ref=ref, val=val, fp_name="Resistor_SMD:R_0603_1608Metric",
        x=x, y=y, rot=rot,
        pads=[
            PadDef("1", "smd", "roundrect", -0.775, 0.0, 0.8, 0.95, n1),
            PadDef("2", "smd", "roundrect",  0.775, 0.0, 0.8, 0.95, n2),
        ],
        body_w=2.35, body_h=0.95, courtyard_pad=0.2,
        attr="smd", lcsc=lcsc, mpn=mpn, jlcpcb_fp="R0603", jlcpcb_class="Basic",
        silk_rect=(-1.35, -0.62, 1.35, 0.62), ref_offset=ref_offset, ref_size=0.7,
    )


def make_c0603(ref: str, val: str, x: float, y: float, rot: float, n1: str, n2: str,
               ref_offset: tuple[float, float] = (0.0, -1.5)) -> CompDef:
    return CompDef(
        ref=ref, val=val, fp_name="Capacitor_SMD:C_0603_1608Metric",
        x=x, y=y, rot=rot,
        pads=[
            PadDef("1", "smd", "roundrect", -0.775, 0.0, 0.8, 0.95, n1),
            PadDef("2", "smd", "roundrect",  0.775, 0.0, 0.8, 0.95, n2),
        ],
        body_w=2.35, body_h=0.95, courtyard_pad=0.2,
        attr="smd", lcsc="C14663", mpn="CC0603KRX7R9BB104", jlcpcb_fp="C0603", jlcpcb_class="Basic",
        silk_rect=(-1.35, -0.62, 1.35, 0.62), ref_offset=ref_offset, ref_size=0.7,
    )


def make_c0805(ref: str, val: str, x: float, y: float, rot: float, n1: str, n2: str,
               ref_offset: tuple[float, float] = (0.0, -1.65)) -> CompDef:
    return CompDef(
        ref=ref, val=val, fp_name="Capacitor_SMD:C_0805_2012Metric",
        x=x, y=y, rot=rot,
        pads=[
            PadDef("1", "smd", "roundrect", -0.95, 0.0, 1.0, 1.3, n1),
            PadDef("2", "smd", "roundrect",  0.95, 0.0, 1.0, 1.3, n2),
        ],
        body_w=2.9, body_h=1.3, courtyard_pad=0.2,
        attr="smd", lcsc="C15850", mpn="CL21A106KAYNNNE", jlcpcb_fp="C0805", jlcpcb_class="Basic",
        silk_rect=(-1.6, -0.8, 1.6, 0.8), ref_offset=ref_offset, ref_size=0.72,
    )


def make_led0603(ref: str, val: str, x: float, y: float, rot: float, n_k: str, n_a: str,
                 ref_offset: tuple[float, float] = (0.0, -1.5)) -> CompDef:
    # Pin 1 = Cathode (-), Pin 2 = Anode (+)
    return CompDef(
        ref=ref, val=val, fp_name="LED_SMD:LED_0603_1608Metric",
        x=x, y=y, rot=rot,
        pads=[
            PadDef("1", "smd", "roundrect", -0.775, 0.0, 0.8, 0.9, n_k),
            PadDef("2", "smd", "roundrect",  0.775, 0.0, 0.8, 0.9, n_a),
        ],
        body_w=2.35, body_h=0.95, courtyard_pad=0.2,
        attr="smd", lcsc="C2286", mpn="KT-0603R", jlcpcb_fp="LED0603-R", jlcpcb_class="Basic",
        cathode_bar_x=-1.42, pin1_dot=(-1.68, 0.0), ref_offset=ref_offset, ref_size=0.7,
    )


def make_sot23_pmos(ref: str, x: float, y: float, rot: float,
                    n_g: str, n_s: str, n_d: str,
                    ref_offset: tuple[float, float] = (0.0, -2.5)) -> CompDef:
    # AO3401A SOT-23-3: 1=G, 2=S, 3=D
    return CompDef(
        ref=ref, val="AO3401A", fp_name="Package_TO_SOT_SMD:SOT-23",
        x=x, y=y, rot=rot,
        pads=[
            PadDef("1", "smd", "roundrect", -0.95,  1.0, 0.8, 1.05, n_g),
            PadDef("2", "smd", "roundrect",  0.95,  1.0, 0.8, 1.05, n_s),
            PadDef("3", "smd", "roundrect",  0.00, -1.0, 0.8, 1.05, n_d),
        ],
        body_w=2.9, body_h=3.05, courtyard_pad=0.2,
        attr="smd", lcsc="C15127", mpn="AO3401A", jlcpcb_fp="SOT-23-3", jlcpcb_class="Basic",
        silk_rect=(-1.45, -0.32, 1.45, 0.32), pin1_dot=(-1.85, 1.1),
        ref_offset=ref_offset, ref_size=0.75,
    )


def make_sma_diode(ref: str, val: str, x: float, y: float, rot: float,
                   n_k: str, n_a: str, ref_offset: tuple[float, float] = (0.0, -2.35)) -> CompDef:
    # SS34 DO-214AC/SMA: 1=Cathode, 2=Anode
    return CompDef(
        ref=ref, val=val, fp_name="Diode_SMD:D_SMA",
        x=x, y=y, rot=rot,
        pads=[
            PadDef("1", "smd", "roundrect", -2.0, 0.0, 1.5, 1.7, n_k),
            PadDef("2", "smd", "roundrect",  2.0, 0.0, 1.5, 1.7, n_a),
        ],
        body_w=5.5, body_h=2.7, courtyard_pad=0.2,
        attr="smd", lcsc="C8678", mpn="SS34", jlcpcb_fp="SMA", jlcpcb_class="Basic",
        silk_rect=(-3.05, -1.45, 3.05, 1.45), cathode_bar_x=-3.25, pin1_dot=(-3.6, 0.0),
        ref_offset=ref_offset, ref_size=0.8,
    )


def make_header_1xN(ref: str, val: str, x: float, y: float, rot: float,
                    nets: list[str], pitch: float = 2.54,
                    pad_d: float = 1.7, drill: float = 1.0,
                    ref_offset: tuple[float, float] | None = None,
                    show_ref: bool = True,
                    silk_box: bool = True,
                    pin_labels: list[str] | None = None,
                    label_dx: float = -2.35) -> CompDef:
    n = len(nets)
    pads = []
    for i, net in enumerate(nets):
        pads.append(PadDef(
            str(i + 1), "thru_hole", "rect" if i == 0 else "circle",
            0.0, i * pitch, pad_d, pad_d, net, drill=drill,
            layers='"*.Cu" "*.Mask"',
        ))
    h_tot = (n - 1) * pitch + 2.54
    extra = []
    if pin_labels:
        for i, lbl in enumerate(pin_labels):
            extra.append((lbl, label_dx, i * pitch, 0.62))
    return CompDef(
        ref=ref, val=val, fp_name=f"Connector_PinHeader_2.54mm:PinHeader_1x{n:02d}_P2.54mm_Vertical",
        x=x, y=y, rot=rot, pads=pads,
        body_w=2.54, body_h=h_tot, courtyard_pad=0.2,
        attr="through_hole",
        silk_rect=(-1.35, -1.35, 1.35, (n - 1) * pitch + 1.35) if silk_box else None,
        ref_offset=ref_offset if ref_offset else (0.0, -2.4),
        ref_size=0.76, show_ref=show_ref, extra_silk=extra,
        exclude_bom=True,
    )


def make_cap_tht(ref: str, val: str, x: float, y: float, n_pos: str, n_neg: str,
                 ref_offset: tuple[float, float] = (0.0, -6.1)) -> CompDef:
    return CompDef(
        ref=ref, val=val, fp_name="Capacitor_THT:CP_Radial_D10.0mm_P5.00mm",
        x=x, y=y, rot=0.0,
        pads=[
            PadDef("1", "thru_hole", "rect", -2.5, 0.0, 2.0, 2.0, n_pos, drill=1.0, layers='"*.Cu" "*.Mask"'),
            PadDef("2", "thru_hole", "circle", 2.5, 0.0, 2.0, 2.0, n_neg, drill=1.0, layers='"*.Cu" "*.Mask"'),
        ],
        body_w=10.2, body_h=10.2, courtyard_pad=0.25,
        attr="through_hole", silk_circle=5.1, ref_offset=ref_offset, ref_size=0.78,
        extra_silk=[("+", -3.6, -1.9, 0.85), ("-", 3.6, -1.9, 0.85)],
        exclude_bom=True,
    )


def make_m3_hole(ref: str, x: float, y: float) -> CompDef:
    return CompDef(
        ref=ref, val="M3_NPTH", fp_name="MountingHole:MountingHole_3.2mm_M3",
        x=x, y=y, rot=0.0,
        pads=[PadDef("", "np_thru_hole", "circle", 0.0, 0.0, 3.2, 3.2, "", drill=3.2, layers='"*.Cu" "*.Mask"')],
        body_w=6.0, body_h=6.0, courtyard_pad=0.0,
        attr="exclude_from_pos_files", silk_circle=3.0, show_ref=False,
        exclude_bom=True,
    )


def make_esp32_c3_supermini(x: float, y: float) -> CompDef:
    left_nets = [
        ("1", "L_PWM"), ("2", "L_IN1"), ("3", "L_IN2"), ("4", "I2C_SDA"),
        ("5", "I2C_SCL"), ("6", "R_PWM"), ("7", "AUX1_RX"), ("8", "SERVO_PWM"),
    ]
    right_nets = [
        ("16", "ESP_5V"), ("15", "GND"), ("14", "+3V3"), ("13", "R_IN2"),
        ("12", "R_IN1"), ("11", "SENS_R"), ("10", "SENS_L"), ("9", "VBAT_ADC"),
    ]
    pads = []
    for i, (num, net) in enumerate(left_nets):
        pads.append(PadDef(num, "thru_hole", "rect" if num == "1" else "circle",
                           0.0, i * 2.54, 1.7, 1.7, net, drill=1.0, layers='"*.Cu" "*.Mask"'))
    for i, (num, net) in enumerate(right_nets):
        pads.append(PadDef(num, "thru_hole", "circle",
                           15.24, i * 2.54, 1.7, 1.7, net, drill=1.0, layers='"*.Cu" "*.Mask"'))
    extra = [
        ("USB-C ^", 7.62, -2.55, 0.8),
        ("ESP32-C3", 7.62, 7.6, 0.85),
        ("SUPERMINI", 7.62, 9.3, 0.72),
    ]
    return CompDef(
        ref="U1", val="ESP32-C3_SuperMini", fp_name="Custom:ESP32_C3_SuperMini_2x8_15.24mm",
        x=x, y=y, rot=0.0, pads=pads,
        body_w=18.0, body_h=22.5, courtyard_pad=0.25,
        attr="through_hole",
        silk_rect=(-1.38, -1.65, 16.62, 19.65),
        ref_offset=(7.62, 11.4), ref_size=0.85,
        extra_silk=extra, exclude_bom=True,
    )


def make_tb6612(ref: str, label: str, x: float, y: float,
                pwm: str, in1: str, in2: str, stby: str,
                m1_a: str, m1_b: str, m2_b: str, m2_a: str) -> CompDef:
    top = [
        ("1", pwm), ("2", in2), ("3", in1), ("4", stby),
        ("5", in1), ("6", in2), ("7", pwm), ("8", "GND"),
    ]
    bot = [
        ("9", "VBAT_PROT"), ("10", "+3V3"), ("11", "GND"), ("12", m1_a),
        ("13", m1_b), ("14", m2_b), ("15", m2_a), ("16", "GND"),
    ]
    pads = []
    for i, (num, net) in enumerate(top):
        pads.append(PadDef(num, "thru_hole", "rect" if num == "1" else "circle",
                           i * 2.54, 0.0, 1.7, 1.7, net, drill=1.0, layers='"*.Cu" "*.Mask"'))
    for i, (num, net) in enumerate(bot):
        pads.append(PadDef(num, "thru_hole", "circle",
                           i * 2.54, 17.78, 1.7, 1.7, net, drill=1.0, layers='"*.Cu" "*.Mask"'))
    extra = [
        (label, 8.89, 7.6, 0.88),
        ("TB6612FNG", 8.89, 9.4, 0.78),
        ("P", 0.0, 2.0, 0.62), ("I2", 2.54, 2.0, 0.62), ("I1", 5.08, 2.0, 0.62), ("ST", 7.62, 2.0, 0.62),
        ("I1", 10.16, 2.0, 0.62), ("I2", 12.70, 2.0, 0.62), ("P", 15.24, 2.0, 0.62), ("G", 17.78, 2.0, 0.62),
        ("VM", 0.0, 15.78, 0.62), ("VC", 2.54, 15.78, 0.62), ("G", 5.08, 15.78, 0.62), ("A1", 7.62, 15.78, 0.62),
        ("A2", 10.16, 15.78, 0.62), ("B2", 12.70, 15.78, 0.62), ("B1", 15.24, 15.78, 0.62), ("G", 17.78, 15.78, 0.62),
    ]
    return CompDef(
        ref=ref, val="TB6612FNG_Module", fp_name="Custom:TB6612FNG_Module_2x8_17.78mm",
        x=x, y=y, rot=0.0, pads=pads,
        body_w=20.4, body_h=20.4, courtyard_pad=0.2,
        attr="through_hole",
        silk_rect=(-1.4, -1.4, 19.18, 19.18),
        ref_offset=(8.89, 5.7), ref_size=0.88,
        extra_silk=extra, exclude_bom=True,
    )


def build_design():
    comps: list[CompDef] = []

    # ── 4x M3 Mounting Holes ─────────────────────────────────────────────
    comps += [
        make_m3_hole("H1", 4.5, 4.5),
        make_m3_hole("H2", 81.5, 4.5),
        make_m3_hole("H3", 4.5, 69.5),
        make_m3_hole("H4", 81.5, 69.5),
    ]

    # ── ESP32-C3 SuperMini (U1) ──────────────────────────────────────────
    comps.append(make_esp32_c3_supermini(12.70, 8.00))

    # ── 2x TB6612FNG (U2 Left 4WD, U3 Right 4WD) ─────────────────────────
    comps.append(make_tb6612(
        "U2", "LEFT 4WD", 12.70, 46.50,
        "L_PWM", "L_IN1", "L_IN2", "TB_STBY",
        "M_FL1", "M_FL2", "M_RL2", "M_RL1",
    ))
    comps.append(make_tb6612(
        "U3", "RIGHT 4WD", 43.18, 46.50,
        "R_PWM", "R_IN1", "R_IN2", "TB_STBY",
        "M_FR1", "M_FR2", "M_RR2", "M_RR1",
    ))

    # ── Motor Terminals (bottom edge, straight down from U2/U3) ──────────
    comps.append(make_header_1xN("J_M_FL", "MOTOR_FL", 20.32, 69.50, 90.0, ["M_FL1", "M_FL2"],
                                 pad_d=1.8, drill=1.05, show_ref=False))
    comps.append(make_header_1xN("J_M_RL", "MOTOR_RL", 25.40, 69.50, 90.0, ["M_RL2", "M_RL1"],
                                 pad_d=1.8, drill=1.05, show_ref=False))
    comps.append(make_header_1xN("J_M_FR", "MOTOR_FR", 50.80, 69.50, 90.0, ["M_FR1", "M_FR2"],
                                 pad_d=1.8, drill=1.05, show_ref=False))
    comps.append(make_header_1xN("J_M_RR", "MOTOR_RR", 55.88, 69.50, 90.0, ["M_RR2", "M_RR1"],
                                 pad_d=1.8, drill=1.05, show_ref=False))

    # ── Power Input Terminal (2S LiPo 5.08mm) & Main Switch ──────────────
    comps.append(CompDef(
        ref="J_BAT", val="2S_LiPo_5.08mm", fp_name="TerminalBlock:TerminalBlock_bornier-2_P5.08mm",
        x=67.00, y=6.20, rot=0.0,
        pads=[
            PadDef("1", "thru_hole", "rect", 0.0, 0.0, 2.8, 2.8, "GND", drill=1.4, layers='"*.Cu" "*.Mask"'),
            PadDef("2", "thru_hole", "circle", 5.08, 0.0, 2.8, 2.8, "BAT+", drill=1.4, layers='"*.Cu" "*.Mask"'),
        ],
        body_w=10.5, body_h=7.2, courtyard_pad=0.25, attr="through_hole",
        silk_rect=(-2.5, -3.5, 7.58, 3.5),
        ref_offset=(2.54, -4.6), ref_size=0.8,
        extra_silk=[("BAT-", 0.0, 2.55, 0.65), ("BAT+", 5.08, 2.55, 0.65)],
        exclude_bom=True,
    ))
    comps.append(make_header_1xN(
        "J_SW", "PWR_SW", 78.74, 10.16, 0.0, ["BAT+", "VBAT_RAW"],
        pad_d=1.8, drill=1.05, ref_offset=(0.0, -2.1), show_ref=True,
    ))

    # ── Bulk Electrolytic Caps (anti-brownout) ───────────────────────────
    comps.append(make_cap_tht("C_BULK1", "470-1000uF", 59.50, 14.50, "VBAT_PROT", "GND", ref_offset=(0.0, -6.1)))
    comps.append(make_cap_tht("C_BULK2", "470-1000uF", 46.50, 14.50, "+5V_REG", "GND", ref_offset=(0.0, -6.1)))

    # ── 5V Calibration Safety Jumper ─────────────────────────────────────
    comps.append(make_header_1xN(
        "J_5V_EN", "5V_CAL_JUMPER", 36.83, 8.00, 0.0, ["+5V_REG", "5V_SW"],
        pad_d=1.7, drill=1.0, ref_offset=(0.0, -2.1),
    ))

    # ── Triple Nested Buck Regulator Bay (center 59.69, 31.75) ───────────
    comps.append(make_header_1xN("J_LM_INP", "LM2596_IN+", 78.74, 24.13, 0.0, ["VBAT_PROT", "VBAT_PROT"],
                                 pad_d=1.7, drill=1.0, show_ref=False))
    comps.append(make_header_1xN("J_LM_INN", "LM2596_IN-", 78.74, 36.83, 0.0, ["GND", "GND"],
                                 pad_d=1.7, drill=1.0, show_ref=False))
    comps.append(make_header_1xN("J_LM_OUTP", "LM2596_OUT+", 40.64, 24.13, 0.0, ["+5V_REG", "+5V_REG"],
                                 pad_d=1.7, drill=1.0, show_ref=False))
    comps.append(make_header_1xN("J_LM_OUTN", "LM2596_OUT-", 40.64, 36.83, 0.0, ["GND", "GND"],
                                 pad_d=1.7, drill=1.0, show_ref=False))

    comps.append(make_header_1xN("J_MP_INP", "MP1584_IN+", 68.58, 26.67, 0.0, ["VBAT_PROT", "VBAT_PROT"],
                                 pad_d=1.65, drill=1.0, show_ref=False))
    comps.append(make_header_1xN("J_MP_INN", "MP1584_IN-", 68.58, 34.29, 0.0, ["GND", "GND"],
                                 pad_d=1.65, drill=1.0, show_ref=False))
    comps.append(make_header_1xN("J_MP_OUTP", "MP1584_OUT+", 50.80, 26.67, 0.0, ["+5V_REG", "+5V_REG"],
                                 pad_d=1.65, drill=1.0, show_ref=False))
    comps.append(make_header_1xN("J_MP_OUTN", "MP1584_OUT-", 50.80, 34.29, 0.0, ["GND", "GND"],
                                 pad_d=1.65, drill=1.0, show_ref=False))

    comps.append(make_header_1xN("J_M360_INP", "MINI360_IN+", 66.04, 27.94, 0.0, ["VBAT_PROT"],
                                 pad_d=1.6, drill=0.95, show_ref=False, silk_box=False))
    comps.append(make_header_1xN("J_M360_INN", "MINI360_IN-", 66.04, 35.56, 0.0, ["GND"],
                                 pad_d=1.6, drill=0.95, show_ref=False, silk_box=False))
    comps.append(make_header_1xN("J_M360_OUTP", "MINI360_OUT+", 53.34, 27.94, 0.0, ["+5V_REG"],
                                 pad_d=1.6, drill=0.95, show_ref=False, silk_box=False))
    comps.append(make_header_1xN("J_M360_OUTN", "MINI360_OUT-", 53.34, 35.56, 0.0, ["GND"],
                                 pad_d=1.6, drill=0.95, show_ref=False, silk_box=False))

    # ── Left Edge Multi-Project Expansion Headers ────────────────────────
    comps.append(make_header_1xN("J_I2C1", "I2C_1", 4.50, 10.00, 0.0,
                                 ["+3V3", "GND", "I2C_SDA", "I2C_SCL"],
                                 ref_offset=(0.0, -2.0),
                                 pin_labels=["3V", "G", "SD", "SC"], label_dx=-2.35))
    comps.append(make_header_1xN("J_I2C2", "I2C_2", 4.50, 22.00, 0.0,
                                 ["+3V3", "GND", "I2C_SDA", "I2C_SCL"],
                                 ref_offset=(0.0, -2.0),
                                 pin_labels=["3V", "G", "SD", "SC"], label_dx=-2.35))
    comps.append(make_header_1xN("J_SENS_L", "SENS_L", 4.50, 34.50, 0.0,
                                 ["+3V3", "GND", "SENS_L"],
                                 ref_offset=(0.0, -2.0),
                                 pin_labels=["3V", "G", "SL"], label_dx=-2.35))
    comps.append(make_header_1xN("J_SENS_R", "SENS_R", 4.50, 44.50, 0.0,
                                 ["+3V3", "GND", "SENS_R"],
                                 ref_offset=(0.0, -2.0),
                                 pin_labels=["3V", "G", "SR"], label_dx=-2.35))

    # ── Right Bottom Expansion Headers ───────────────────────────────────
    comps.append(make_header_1xN("J_SERVO", "SERVO", 71.12, 47.00, 0.0,
                                 ["5V_SW", "GND", "SERVO_PWM"],
                                 ref_offset=(0.0, -2.0),
                                 pin_labels=["5V", "G", "S"], label_dx=-2.2))
    comps.append(make_header_1xN("J_RC_AUX1", "RC_AUX1", 78.74, 47.00, 0.0,
                                 ["5V_SW", "GND", "RC_SIG"],
                                 ref_offset=(0.0, -2.0),
                                 pin_labels=["5V", "G", "RX"], label_dx=-2.3))
    comps.append(make_header_1xN("J_STBY", "KILL_SW", 71.12, 60.96, 90.0,
                                 ["TB_STBY", "GND"],
                                 ref_offset=(2.35, 1.27)))

    # ── 28 SMD Components (100% JLCPCB Basic Parts, 9 unique LCSC #s) ────
    # Reverse Polarity Protection: Q1 + Q2 (rot=270: 3=D RIGHT, 1=G LEFT-TOP, 2=S LEFT-BOT)
    comps.append(make_sot23_pmos("Q1", 72.20, 14.50, 270.0, "RPP_GATE", "VBAT_PROT", "VBAT_RAW", ref_offset=(0.0, -2.35)))
    comps.append(make_sot23_pmos("Q2", 72.20, 19.20, 270.0, "RPP_GATE", "VBAT_PROT", "VBAT_RAW", ref_offset=(0.0, 2.45)))
    # R1 (33k) & R2 (10k) to LEFT of Q1/Q2 (rot=180: Pin 1=RPP_GATE RIGHT, Pin 2 LEFT)
    comps.append(make_r0603("R1", "33k", 67.80, 13.55, 180.0, "RPP_GATE", "VBAT_PROT", "C25779", "0603WAF3302T5E", (0.0, -1.25)))
    comps.append(make_r0603("R2", "10k", 67.80, 18.25, 180.0, "RPP_GATE", "GND",       "C25804", "0603WAF1002T5E", (0.0, -1.25)))

    # Back-feed Schottky Diode D3 (SS34): Pin 1=Cathode(ESP_5V, left), Pin 2=Anode(5V_SW, right)
    comps.append(make_sma_diode("D3", "SS34", 35.40, 15.60, 0.0, "ESP_5V", "5V_SW", ref_offset=(0.0, -2.15)))

    # Power Status LEDs (rot=180 so Anode=Pin 2 is on LEFT facing R10/R11)
    comps.append(make_r0603("R10", "1k", 56.00, 5.20, 0.0, "VBAT_PROT", "LED_BAT_A", "C21190", "0603WAF1001T5E", (0.0, -1.25)))
    comps.append(make_led0603("D1", "RED", 60.20, 5.20, 180.0, "GND", "LED_BAT_A", (0.0, -1.25)))
    comps.append(make_r0603("R11", "1k", 44.00, 5.20, 0.0, "+5V_REG", "LED_5V_A", "C21190", "0603WAF1001T5E", (0.0, -1.25)))
    comps.append(make_led0603("D2", "RED", 48.20, 5.20, 180.0, "GND", "LED_5V_A", (0.0, -1.25)))

    # Battery Voltage Monitor (R3=33k, R4=10k, C5=100nF) -> VBAT_ADC (U1.9 @ 27.94, 25.78)
    comps.append(make_r0603("R3", "33k", 33.80, 26.80, 180.0, "VBAT_PROT", "VBAT_ADC", "C25779", "0603WAF3302T5E", (2.15, 0.0)))
    comps.append(make_r0603("R4", "10k", 33.80, 29.20, 0.0,   "VBAT_ADC", "GND",       "C25804", "0603WAF1002T5E", (-2.15, 0.0)))
    comps.append(make_c0603("C5", "100nF", 33.80, 31.60, 0.0, "VBAT_ADC", "GND", (0.0, 1.35)))

    # I2C Pull-Ups (R8, R9 = 4.7k)
    comps.append(make_r0603("R8", "4.7k", 8.80, 13.70, 90.0,  "I2C_SDA", "+3V3", "C23162", "0603WAF4701T5E", (0.0, -1.65)))
    comps.append(make_r0603("R9", "4.7k", 8.80, 20.10, 270.0, "I2C_SCL", "+3V3", "C23162", "0603WAF4701T5E", (0.0, -1.65)))

    # PWM Pull-Downs (R5, R6 = 10k -> GND) + STBY Pull-Up (R7 = 10k -> +3V3)
    comps.append(make_r0603("R5", "10k", 9.60, 48.80, 180.0, "L_PWM", "GND", "C25804", "0603WAF1002T5E", (0.0, -1.25)))
    comps.append(make_r0603("R6", "10k", 40.00, 48.80, 180.0, "R_PWM", "GND", "C25804", "0603WAF1002T5E", (0.0, -1.25)))
    comps.append(make_r0603("R7", "10k", 65.50, 57.50, 0.0, "TB_STBY", "+3V3", "C25804", "0603WAF1002T5E", (0.0, -1.25)))

    # RC / AUX1 Series Protection Resistor (R12 = 1k, AUX1_RX -> RC_SIG)
    comps.append(make_r0603("R12", "1k", 75.00, 55.20, 0.0, "AUX1_RX", "RC_SIG", "C21190", "0603WAF1001T5E", (0.0, 1.35)))

    # Local SMD Decoupling Caps
    comps.append(make_c0603("C1", "100nF", 9.00, 61.50, 180.0, "VBAT_PROT", "GND", (0.0, 1.45)))
    comps.append(make_c0805("C7", "10uF",  9.00, 64.28, 180.0, "VBAT_PROT", "GND", (0.0, -1.75)))
    comps.append(make_c0603("C2", "100nF", 38.80, 61.50, 180.0, "VBAT_PROT", "GND", (0.0, 1.45)))
    comps.append(make_c0805("C8", "10uF",  38.80, 64.28, 180.0, "VBAT_PROT", "GND", (0.0, -1.75)))
    comps.append(make_c0603("C3", "100nF", 33.40, 19.60, 0.0, "ESP_5V", "GND", (0.0, -1.45)))
    comps.append(make_c0805("C9", "10uF",  33.40, 22.40, 0.0, "ESP_5V", "GND", (0.0, 1.75)))
    comps.append(make_c0603("C4",  "100nF", 31.20, 10.60, 0.0, "+3V3", "GND", (0.0, -1.45)))
    comps.append(make_c0805("C10", "10uF",  31.20, 13.08, 0.0, "+3V3", "GND", (-0.55, 1.80)))
    comps.append(make_c0603("C6", "100nF", 39.20, 19.80, 180.0, "+5V_REG", "GND", (0.0, -1.25)))
    comps.append(make_c0805("C11", "10uF", 71.12, 43.20, 0.0, "5V_SW", "GND", (0.0, -1.5)))

    pad_pos: dict[tuple[str, str], tuple[float, float]] = {}
    for c in comps:
        for p in c.pads:
            rx, ry = rot_pt(p.lx, p.ly, c.rot)
            pad_pos[(c.ref, p.num)] = (c.x + rx, c.y + ry)

    tracks: list[tuple[str, str, float, list[tuple[float, float]]]] = []
    vias: list[tuple[str, float, float, float, float]] = []

    def tr(net: str, layer: str, w: float, pts: list[tuple[float, float]]) -> None:
        tracks.append((net, layer, w, pts))

    def via(net: str, x: float, y: float, size: float = 0.7, drill: float = 0.35) -> None:
        vias.append((net, x, y, size, drill))

    def pp(ref: str, num: str) -> tuple[float, float]:
        return pad_pos[(ref, num)]

    # ── BAT+ (1.5 mm) ────────────────────────────────────────────────────
    tr("BAT+", "F.Cu", 1.5, [pp("J_BAT", "2"), (74.78, 6.20), pp("J_SW", "1")])

    # ── VBAT_RAW (1.5 mm) — J_SW.2 -> Q1.3 & Q2.3 (Drain RIGHT side) ────
    tr("VBAT_RAW", "F.Cu", 1.5, [pp("J_SW", "2"), (78.74, 14.50), (75.20, 14.50), pp("Q1", "3")])
    tr("VBAT_RAW", "F.Cu", 1.5, [(75.20, 14.50), (75.20, 19.20), pp("Q2", "3")])

    # ── RPP_GATE (0.3 mm) — Q1.1, Q2.1, R1.1, R2.1 (LEFT side) ──────────
    tr("RPP_GATE", "F.Cu", 0.3, [pp("Q1", "1"), pp("R1", "1")])
    tr("RPP_GATE", "F.Cu", 0.3, [pp("Q2", "1"), pp("R2", "1")])
    tr("RPP_GATE", "F.Cu", 0.3, [pp("R1", "1"), (69.50, 14.475), (69.50, 17.325), pp("R2", "1")])

    # ── VBAT_PROT (1.5 mm main trunk) ────────────────────────────────────
    via("VBAT_PROT", 71.00, 16.50, 0.85, 0.4)
    via("VBAT_PROT", 71.00, 21.30, 0.85, 0.4)
    tr("VBAT_PROT", "F.Cu", 0.8, [pp("Q1", "2"), (71.00, 16.50)])
    tr("VBAT_PROT", "F.Cu", 0.8, [pp("Q2", "2"), (71.00, 21.30)])
    tr("VBAT_PROT", "B.Cu", 1.5, [(71.00, 16.50), (71.00, 21.30), (75.91, 21.30), pp("J_LM_INP", "1"), pp("J_LM_INP", "2")])
    via("VBAT_PROT", 65.80, 13.55, 0.7, 0.35)
    tr("VBAT_PROT", "F.Cu", 0.4, [pp("R1", "2"), (65.80, 13.55)])
    tr("VBAT_PROT", "B.Cu", 1.5, [(71.00, 21.30), (65.80, 21.30), (65.80, 13.55)])
    tr("VBAT_PROT", "B.Cu", 1.5, [(65.80, 21.30), (57.00, 21.30), pp("C_BULK1", "1")])
    tr("VBAT_PROT", "F.Cu", 1.5, [pp("J_LM_INP", "2"), pp("J_MP_INP", "1"), pp("J_MP_INP", "2")])
    tr("VBAT_PROT", "F.Cu", 1.2, [pp("J_MP_INP", "1"), (67.31, 27.94), pp("J_M360_INP", "1")])
    tr("VBAT_PROT", "F.Cu", 0.35, [pp("R10", "1"), (55.225, 12.725), pp("C_BULK1", "1")])
    tr("LED_BAT_A", "F.Cu", 0.3, [pp("R10", "2"), pp("D1", "2")])
    # Main B.Cu feeder down X = 36.80 -> Y = 59.20 -> U3.9 & U2.9
    # Hop over 5V_SW (B.Cu X=38.6) on F.Cu at Y=21.60 between (41.20, 21.60) and (36.80, 21.60)!
    via("VBAT_PROT", 41.20, 21.60, 0.85, 0.4)
    via("VBAT_PROT", 36.80, 21.60, 0.85, 0.4)
    tr("VBAT_PROT", "B.Cu", 1.5, [(57.00, 21.30), (41.50, 21.30), (41.20, 21.60)])
    tr("VBAT_PROT", "F.Cu", 1.5, [(41.20, 21.60), (36.80, 21.60)])
    tr("VBAT_PROT", "B.Cu", 1.5, [(36.80, 21.60), (36.80, 59.20)])
    tr("VBAT_PROT", "B.Cu", 1.5, [(36.80, 59.20), (43.18, 59.20), pp("U3", "9")])
    tr("VBAT_PROT", "B.Cu", 1.5, [(36.80, 59.20), (12.70, 59.20), pp("U2", "9")])
    # R3.1 (34.575, 26.80) tap
    via("VBAT_PROT", 35.80, 26.80, 0.7, 0.35)
    tr("VBAT_PROT", "B.Cu", 0.4, [(36.80, 26.80), (35.80, 26.80)])
    tr("VBAT_PROT", "F.Cu", 0.4, [(35.80, 26.80), pp("R3", "1")])
    # Local VM caps C1/C7 near U2.9
    via("VBAT_PROT", 11.10, 61.50, 0.7, 0.35)
    tr("VBAT_PROT", "B.Cu", 0.6, [(12.70, 61.50), (11.10, 61.50)])
    tr("VBAT_PROT", "F.Cu", 0.6, [(11.10, 61.50), pp("C1", "1"), (9.95, 61.675), pp("C7", "1")])
    # Local VM caps C2/C8 near U3.9
    via("VBAT_PROT", 41.20, 61.50, 0.7, 0.35)
    tr("VBAT_PROT", "B.Cu", 0.6, [(43.18, 61.50), (41.20, 61.50)])
    tr("VBAT_PROT", "F.Cu", 0.6, [(41.20, 61.50), (39.575, 61.50), pp("C2", "1"), pp("C8", "1")])

    # ── +5V_REG (1.5 mm) ─────────────────────────────────────────────────
    tr("+5V_REG", "F.Cu", 1.5, [pp("J_LM_OUTP", "1"), pp("J_LM_OUTP", "2")])
    tr("+5V_REG", "F.Cu", 1.5, [pp("J_LM_OUTP", "2"), pp("J_MP_OUTP", "1"), pp("J_MP_OUTP", "2")])
    tr("+5V_REG", "F.Cu", 1.2, [pp("J_MP_OUTP", "1"), (52.07, 27.94), pp("J_M360_OUTP", "1")])
    tr("+5V_REG", "F.Cu", 1.5, [pp("J_LM_OUTP", "1"), (44.00, 24.13), pp("C_BULK2", "1")])
    tr("+5V_REG", "F.Cu", 1.5, [pp("C_BULK2", "1"), (44.00, 11.20), (40.80, 8.00), pp("J_5V_EN", "1")])
    tr("+5V_REG", "F.Cu", 0.35, [pp("R11", "1"), (43.225, 7.225), (44.00, 8.00), (44.00, 11.20)])
    tr("LED_5V_A", "F.Cu", 0.3, [pp("R11", "2"), pp("D2", "2")])
    tr("+5V_REG", "F.Cu", 0.5, [(44.00, 19.80), pp("C6", "1")])

    # ── 5V_SW (1.2 mm) ───────────────────────────────────────────────────
    tr("5V_SW", "F.Cu", 1.2, [pp("J_5V_EN", "2"), (37.40, 11.11), pp("D3", "2")])
    via("5V_SW", 38.60, 13.50, 0.9, 0.45)
    tr("5V_SW", "F.Cu", 1.0, [pp("D3", "2"), (38.60, 14.40), (38.60, 13.50)])
    tr("5V_SW", "B.Cu", 1.2, [(38.60, 13.50), (38.60, 42.50), (71.12, 42.50), pp("J_SERVO", "1")])
    tr("5V_SW", "F.Cu", 1.2, [pp("J_SERVO", "1"), pp("J_RC_AUX1", "1")])
    via("5V_SW", 69.00, 43.20, 0.7, 0.35)
    tr("5V_SW", "B.Cu", 0.6, [(69.00, 42.50), (69.00, 43.20)])
    tr("5V_SW", "F.Cu", 0.6, [(69.00, 43.20), pp("C11", "1")])

    # ── ESP_5V (0.6 mm) — RIGHT of C4/C10 (X=34.40) then above to U1.16 ──
    tr("ESP_5V", "F.Cu", 0.6, [pp("D3", "1"), (32.625, 16.375), pp("C3", "1"), pp("C9", "1")])
    tr("ESP_5V", "F.Cu", 0.6, [pp("D3", "1"), (34.40, 14.60), (34.40, 6.20), (29.74, 6.20), pp("U1", "16")])

    # ── +3V3 (0.5 mm) — ABOVE U1, well clear of H1 (4.5, 4.5)! ───────────
    tr("+3V3", "F.Cu", 0.5, [pp("U1", "14"), pp("C10", "1")])
    tr("+3V3", "F.Cu", 0.5, [pp("C10", "1"), (30.25, 10.60), pp("C4", "1")])
    tr("+3V3", "B.Cu", 0.5, [pp("U1", "14"), (25.50, 13.08), (25.50, 5.40), (8.20, 5.40), (7.00, 6.60), (7.00, 7.50), pp("J_I2C1", "1")])
    tr("+3V3", "B.Cu", 0.5, [pp("J_I2C1", "1"), (2.20, 12.30), (2.20, 19.70), pp("J_I2C2", "1")])
    tr("+3V3", "B.Cu", 0.5, [pp("J_I2C2", "1"), (2.20, 24.30), (2.20, 32.20), pp("J_SENS_L", "1")])
    tr("+3V3", "B.Cu", 0.5, [pp("J_SENS_L", "1"), (2.20, 36.80), (2.20, 42.20), pp("J_SENS_R", "1")])
    # R8.2 -> J_I2C1.1 on F.Cu
    tr("+3V3", "F.Cu", 0.3, [pp("R8", "2"), (8.80, 10.00), pp("J_I2C1", "1")])
    # R9.2 -> via (8.80, 22.00) -> straight up B.Cu at X=8.80 into (8.80, 5.40)
    via("+3V3", 8.80, 22.00, 0.65, 0.3)
    tr("+3V3", "F.Cu", 0.3, [pp("R9", "2"), (8.80, 22.00)])
    tr("+3V3", "B.Cu", 0.35, [(8.80, 22.00), (8.80, 5.40)])
    # Bottom +3V3 rail
    tr("+3V3", "B.Cu", 0.5, [pp("J_SENS_R", "1"), (2.20, 46.80), (2.20, 66.50), (13.02, 66.50), pp("U2", "10")])
    tr("+3V3", "B.Cu", 0.5, [pp("U2", "10"), (15.24, 66.50), (43.50, 66.50), pp("U3", "10")])
    via("+3V3", 67.60, 57.50, 0.65, 0.3)
    tr("+3V3", "F.Cu", 0.35, [pp("R7", "2"), (67.60, 57.50)])
    tr("+3V3", "B.Cu", 0.4, [(67.60, 57.50), (67.60, 66.50), (45.72, 66.50), pp("U3", "10")])

    # ── I2C BUS (0.3 mm) ─────────────────────────────────────────────────
    tr("I2C_SDA", "F.Cu", 0.3, [pp("U1", "4"), (9.945, 15.62), (8.80, 14.475), pp("R8", "1")])
    tr("I2C_SDA", "F.Cu", 0.3, [pp("R8", "1"), (5.105, 14.475), pp("J_I2C1", "3")])
    tr("I2C_SDA", "B.Cu", 0.3, [pp("J_I2C1", "3"), (6.00, 16.58), (6.00, 25.58), pp("J_I2C2", "3")])
    tr("I2C_SCL", "F.Cu", 0.3, [pp("U1", "5"), (9.965, 18.16), (8.80, 19.325), pp("R9", "1")])
    tr("I2C_SCL", "F.Cu", 0.3, [pp("R9", "1"), (7.20, 19.325), (5.495, 17.62), pp("J_I2C1", "4")])
    tr("I2C_SCL", "F.Cu", 0.3, [pp("J_I2C1", "4"), (7.20, 20.32), (7.20, 26.92), pp("J_I2C2", "4")])

    # ── VBAT_ADC (0.3 mm, F.Cu) ──────────────────────────────────────────
    tr("VBAT_ADC", "F.Cu", 0.3, [pp("U1", "9"), (29.80, 25.78), (30.82, 26.80), pp("R3", "2")])
    tr("VBAT_ADC", "F.Cu", 0.3, [pp("R3", "2"), pp("R4", "1"), pp("C5", "1")])

    # ── LEFT 4WD DRIVE SIGNALS (U1 -> U2, strictly ordered B.Cu columns) ─
    tr("L_PWM", "B.Cu", 0.3, [pp("U1", "1"), (10.80, 9.90), (10.80, 44.60), pp("U2", "1")])
    tr("L_PWM", "F.Cu", 0.3, [pp("U2", "1"), (10.40, 48.80), pp("R5", "1")])
    tr("L_IN1", "B.Cu", 0.3, [pp("U1", "2"), (16.00, 10.54), (16.00, 44.72), pp("U2", "3")])
    tr("L_IN1", "B.Cu", 0.3, [pp("U2", "3"), (19.48, 48.20), (21.16, 48.20), pp("U2", "5")])
    via("L_IN2", 14.80, 13.08, 0.65, 0.3)
    tr("L_IN2", "F.Cu", 0.3, [pp("U1", "3"), (14.80, 13.08)])
    tr("L_IN2", "B.Cu", 0.3, [(14.80, 13.08), (14.80, 46.06), pp("U2", "2")])
    tr("L_IN2", "B.Cu", 0.3, [pp("U2", "2"), (18.14, 49.40), (22.50, 49.40), pp("U2", "6")])
    tr("L_PWM", "B.Cu", 0.3, [pp("U2", "1"), (16.80, 50.60), (23.84, 50.60), pp("U2", "7")])

    # ── CENTRAL VERTICAL B.Cu COLUMNS -> HORIZONTAL F.Cu BUSES ───────────
    via("SENS_L", 24.40, 23.24, 0.65, 0.3)
    via("SENS_L", 24.40, 34.50, 0.65, 0.3)
    tr("SENS_L", "F.Cu", 0.3, [pp("U1", "10"), (24.40, 23.24)])
    tr("SENS_L", "B.Cu", 0.3, [(24.40, 23.24), (24.40, 34.50)])
    tr("SENS_L", "F.Cu", 0.3, [(24.40, 34.50), (9.58, 34.50), pp("J_SENS_L", "3")])

    via("SENS_R", 25.80, 20.70, 0.65, 0.3)
    via("SENS_R", 25.80, 37.40, 0.65, 0.3)
    tr("SENS_R", "F.Cu", 0.3, [pp("U1", "11"), (25.80, 20.70)])
    tr("SENS_R", "B.Cu", 0.3, [(25.80, 20.70), (25.80, 37.40)])
    tr("SENS_R", "F.Cu", 0.3, [(25.80, 37.40), (9.20, 37.40), (9.20, 44.88), pp("J_SENS_R", "3")])

    via("SERVO_PWM", 22.00, 25.78, 0.65, 0.3)
    via("SERVO_PWM", 22.00, 41.20, 0.65, 0.3)
    tr("SERVO_PWM", "F.Cu", 0.3, [pp("U1", "8"), (22.00, 25.78)])
    tr("SERVO_PWM", "B.Cu", 0.3, [(22.00, 25.78), (22.00, 41.20)])
    tr("SERVO_PWM", "F.Cu", 0.3, [(22.00, 41.20), (67.20, 41.20), (67.20, 52.08), pp("J_SERVO", "3")])

    via("AUX1_RX", 20.20, 23.24, 0.65, 0.3)
    via("AUX1_RX", 20.20, 42.20, 0.65, 0.3)
    tr("AUX1_RX", "F.Cu", 0.3, [pp("U1", "7"), (20.20, 23.24)])
    tr("AUX1_RX", "B.Cu", 0.3, [(20.20, 23.24), (20.20, 42.20)])
    tr("AUX1_RX", "F.Cu", 0.3, [(20.20, 42.20), (65.80, 42.20), (65.80, 55.20), pp("R12", "1")])
    tr("RC_SIG",  "F.Cu", 0.3, [pp("R12", "2"), (78.74, 55.20), pp("J_RC_AUX1", "3")])

    via("R_IN1", 29.50, 43.20, 0.65, 0.3)
    tr("R_IN1", "B.Cu", 0.3, [pp("U1", "12"), (29.50, 19.72), (29.50, 43.20)])
    tr("R_IN1", "F.Cu", 0.3, [(29.50, 43.20), (44.96, 43.20), pp("U3", "3")])

    via("R_IN2", 30.80, 44.20, 0.65, 0.3)
    tr("R_IN2", "B.Cu", 0.3, [pp("U1", "13"), (30.80, 18.48), (30.80, 44.20)])
    tr("R_IN2", "F.Cu", 0.3, [(30.80, 44.20), (43.42, 44.20), pp("U3", "2")])

    via("R_PWM", 18.80, 20.70, 0.65, 0.3)
    via("R_PWM", 18.80, 44.90, 0.65, 0.3)
    tr("R_PWM", "F.Cu", 0.3, [pp("U1", "6"), (18.80, 20.70)])
    tr("R_PWM", "B.Cu", 0.3, [(18.80, 20.70), (18.80, 44.90)])
    tr("R_PWM", "F.Cu", 0.3, [(18.80, 44.90), (41.58, 44.90), pp("U3", "1")])
    tr("R_PWM", "F.Cu", 0.3, [pp("U3", "1"), (40.88, 48.80), pp("R6", "1")])

    # Nested U-jumpers under U3 on B.Cu
    tr("R_IN1", "B.Cu", 0.3, [pp("U3", "3"), (49.96, 48.20), (51.64, 48.20), pp("U3", "5")])
    tr("R_IN2", "B.Cu", 0.3, [pp("U3", "2"), (48.62, 49.40), (52.98, 49.40), pp("U3", "6")])
    tr("R_PWM", "B.Cu", 0.3, [pp("U3", "1"), (47.28, 50.60), (54.32, 50.60), pp("U3", "7")])

    # ── TB_STBY (0.3 mm, F.Cu Y=52.00 -> drops at X=63.20 via B.Cu to Y=57.50) ─
    tr("TB_STBY", "F.Cu", 0.3, [pp("U2", "4"), (20.32, 52.00), (50.80, 52.00), pp("U3", "4")])
    tr("TB_STBY", "F.Cu", 0.3, [pp("U3", "4"), (50.80, 52.00), (63.20, 52.00)])
    via("TB_STBY", 63.20, 52.00, 0.65, 0.3)
    tr("TB_STBY", "B.Cu", 0.3, [(63.20, 52.00), (63.20, 57.50)])
    via("TB_STBY", 63.20, 57.50, 0.65, 0.3)
    tr("TB_STBY", "F.Cu", 0.3, [(63.20, 57.50), pp("R7", "1"), (64.725, 59.50), (66.185, 60.96), pp("J_STBY", "1")])

    # ── MOTOR OUTPUTS (1.2 mm straight vertical pairs) ───────────────────
    tr("M_FL1", "F.Cu", 1.2, [pp("U2", "12"), pp("J_M_FL", "1")])
    tr("M_FL2", "F.Cu", 1.2, [pp("U2", "13"), pp("J_M_FL", "2")])
    tr("M_RL2", "F.Cu", 1.2, [pp("U2", "14"), pp("J_M_RL", "1")])
    tr("M_RL1", "F.Cu", 1.2, [pp("U2", "15"), pp("J_M_RL", "2")])
    tr("M_FR1", "F.Cu", 1.2, [pp("U3", "12"), pp("J_M_FR", "1")])
    tr("M_FR2", "F.Cu", 1.2, [pp("U3", "13"), pp("J_M_FR", "2")])
    tr("M_RR2", "F.Cu", 1.2, [pp("U3", "14"), pp("J_M_RR", "1")])
    tr("M_RR1", "F.Cu", 1.2, [pp("U3", "15"), pp("J_M_RR", "2")])

    # ── GND STITCHING VIAS ───────────────────────────────────────────────
    gnd_via_pts = [
        (8.5, 3.8), (20.0, 3.5), (36.0, 3.5), (52.0, 3.5), (63.5, 3.5),
        (10.0, 29.0), (32.5, 47.0), (39.0, 54.5), (34.0, 69.5), (45.0, 69.5),
        (64.0, 69.5), (75.0, 69.5), (82.5, 20.0), (82.5, 32.0), (82.5, 44.0),
        (82.5, 58.0), (63.0, 46.5), (48.0, 39.5), (24.0, 57.0), (54.0, 57.0),
        (73.5, 31.0), (59.5, 31.75), (45.5, 31.75), (62.5, 20.0), (51.0, 17.5),
        (6.8, 56.0), (6.8, 63.0), (32.5, 57.0), (76.0, 63.0),
        (35.2, 19.6), (35.2, 22.4),  # near C3/C9 GND pads
        (7.0, 61.5), (7.0, 64.28),   # near C1/C7 GND pads
        (35.2, 61.5), (35.2, 64.28), # near C2/C8 GND pads
        (37.4, 19.8),                # near C6 GND pad
        (33.1, 10.6), (33.1, 13.08), # near C4/C10 GND pads
    ]
    for vx, vy in gnd_via_pts:
        via("GND", vx, vy, 0.65, 0.3)

    return comps, tracks, vias


def collect_nets(comps: list[CompDef]) -> list[str]:
    seen: list[str] = [""]
    for c in comps:
        for p in c.pads:
            if p.net and p.net not in seen:
                seen.append(p.net)
    return seen


def emit_outline() -> str:
    w, h, r = BOARD_W, BOARD_H, CORNER_R
    segs = [
        ((r, 0), (w - r, 0)),
        ((w, r), (w, h - r)),
        ((w - r, h), (r, h)),
        ((0, h - r), (0, r)),
    ]
    k = r * (1.0 - math.sqrt(0.5))
    arcs = [
        ((0, r), (k, k), (r, 0)),
        ((w - r, 0), (w - k, k), (w, r)),
        ((w, h - r), (w - k, h - k), (w - r, h)),
        ((r, h), (k, h - k), (0, h - r)),
    ]
    out = []
    for i, ((x1, y1), (x2, y2)) in enumerate(segs):
        out.append(
            f'  (gr_line (start {fmt(x1)} {fmt(y1)}) (end {fmt(x2)} {fmt(y2)}) '
            f'(stroke (width 0.1) (type default)) (layer "Edge.Cuts") (uuid "{uid(f"edge_l_{i}")}"))'
        )
    for i, ((x1, y1), (xm, ym), (x2, y2)) in enumerate(arcs):
        out.append(
            f'  (gr_arc (start {fmt(x1)} {fmt(y1)}) (mid {fmt(xm)} {fmt(ym)}) (end {fmt(x2)} {fmt(y2)}) '
            f'(stroke (width 0.1) (type default)) (layer "Edge.Cuts") (uuid "{uid(f"edge_a_{i}")}"))'
        )
    return "\n".join(out)


def emit_footprint(c: CompDef, net_id: dict[str, int]) -> str:
    lines = [
        f'  (footprint "{c.fp_name}"',
        f'    (layer "F.Cu")',
        f'    (uuid "{uid("fp_" + c.ref)}")',
        f'    (at {fmt(c.x)} {fmt(c.y)}{"" if c.rot == 0 else " " + fmt(c.rot)})',
    ]
    if c.attr:
        lines.append(f'    (attr {c.attr})')

    rx, ry = c.ref_offset
    hide_ref = "" if c.show_ref else " hide"
    lines.append(
        f'    (property "Reference" "{c.ref}" (at {fmt(rx)} {fmt(ry)} 0) '
        f'(layer "F.SilkS"){hide_ref} (uuid "{uid("ref_" + c.ref)}") '
        f'(effects (font (size {fmt(c.ref_size)} {fmt(c.ref_size)}) (thickness 0.12))))'
    )
    lines.append(
        f'    (property "Value" "{c.val}" (at 0 0 0) '
        f'(layer "F.Fab") hide (uuid "{uid("val_" + c.ref)}") '
        f'(effects (font (size 0.8 0.8) (thickness 0.12))))'
    )
    if c.lcsc:
        lines.append(
            f'    (property "LCSC" "{c.lcsc}" (at 0 0 0) '
            f'(layer "F.Fab") hide (uuid "{uid("lcsc_" + c.ref)}") '
            f'(effects (font (size 0.6 0.6) (thickness 0.1))))'
        )

    if c.silk_rect:
        x1, y1, x2, y2 = c.silk_rect
        lines.append(
            f'    (fp_rect (start {fmt(x1)} {fmt(y1)}) (end {fmt(x2)} {fmt(y2)}) '
            f'(stroke (width 0.12) (type default)) (fill none) (layer "F.SilkS") '
            f'(uuid "{uid("sr_" + c.ref)}"))'
        )
    if c.silk_circle:
        lines.append(
            f'    (fp_circle (center 0 0) (end {fmt(c.silk_circle)} 0) '
            f'(stroke (width 0.12) (type default)) (fill none) (layer "F.SilkS") '
            f'(uuid "{uid("sc_" + c.ref)}"))'
        )
    if c.cathode_bar_x is not None:
        cx = c.cathode_bar_x
        bh = 1.2 if "SMA" in c.jlcpcb_fp else 0.5
        lines.append(
            f'    (fp_line (start {fmt(cx)} {fmt(-bh)}) (end {fmt(cx)} {fmt(bh)}) '
            f'(stroke (width 0.25) (type default)) (layer "F.SilkS") (uuid "{uid("cb_" + c.ref)}"))'
        )
    if c.pin1_dot:
        dx, dy = c.pin1_dot
        lines.append(
            f'    (fp_circle (center {fmt(dx)} {fmt(dy)}) (end {fmt(dx + 0.18)} {fmt(dy)}) '
            f'(stroke (width 0.12) (type default)) (fill solid) (layer "F.SilkS") (uuid "{uid("p1_" + c.ref)}"))'
        )
    for i, (txt, lx, ly, sz) in enumerate(c.extra_silk):
        lines.append(
            f'    (fp_text user "{txt}" (at {fmt(lx)} {fmt(ly)} 0) '
            f'(layer "F.SilkS") (uuid "{uid(f"et_{c.ref}_{i}")}") '
            f'(effects (font (size {fmt(sz)} {fmt(sz)}) (thickness 0.1))))'
        )

    if c.pads and c.courtyard_pad > 0:
        min_x = min(p.lx - p.sx / 2 for p in c.pads) - c.courtyard_pad
        max_x = max(p.lx + p.sx / 2 for p in c.pads) + c.courtyard_pad
        min_y = min(p.ly - p.sy / 2 for p in c.pads) - c.courtyard_pad
        max_y = max(p.ly + p.sy / 2 for p in c.pads) + c.courtyard_pad
        lines.append(
            f'    (fp_rect (start {fmt(min_x)} {fmt(min_y)}) (end {fmt(max_x)} {fmt(max_y)}) '
            f'(stroke (width 0.05) (type default)) (fill none) (layer "F.CrtYd") '
            f'(uuid "{uid("cy_" + c.ref)}"))'
        )

    for i, p in enumerate(c.pads):
        net_clause = f' (net {net_id[p.net]} "{p.net}")' if p.net else ""
        drill_clause = f' (drill {fmt(p.drill)})' if p.drill > 0 else ""
        rr_clause = f' (roundrect_rratio {fmt(p.rratio)})' if p.shape == "roundrect" else ""
        lines.append(
            f'    (pad "{p.num}" {p.kind} {p.shape} (at {fmt(p.lx)} {fmt(p.ly)}) '
            f'(size {fmt(p.sx)} {fmt(p.sy)}){drill_clause} (layers {p.layers}){rr_clause}{net_clause} '
            f'(uuid "{uid(f"pad_{c.ref}_{i}")}"))'
        )

    # Portable KiCad 3D STEP model mapping (${KIPRJMOD}/3dmodels/*.step)
    model_map_ref = {
        "U1": "esp32_c3_supermini.step",
        "U2": "tb6612fng_module.step",
        "U3": "tb6612fng_module.step",
        "J_LM_OUTP": "lm2596_buck.step",
        "C_BULK1": "cap_bulk_10mm.step",
        "C_BULK2": "cap_bulk_10mm.step",
        "J_BAT": "jbat_508.step",
        "J_5V_EN": "jumper_5v.step",
        "J_SW": "hdr_1x2.step",
        "J_M_FL": "hdr_1x2.step",
        "J_M_RL": "hdr_1x2.step",
        "J_M_FR": "hdr_1x2.step",
        "J_M_RR": "hdr_1x2.step",
        "J_STBY": "hdr_1x2.step",
        "J_SENS_L": "hdr_1x3.step",
        "J_SENS_R": "hdr_1x3.step",
        "J_SERVO": "hdr_1x3.step",
        "J_RC_AUX1": "hdr_1x3.step",
        "J_I2C1": "hdr_1x4.step",
        "J_I2C2": "hdr_1x4.step",
    }
    model_map_fp = {
        "Resistor_SMD:R_0603_1608Metric": "r0603.step",
        "Capacitor_SMD:C_0603_1608Metric": "c0603.step",
        "Capacitor_SMD:C_0805_2012Metric": "c0805.step",
        "LED_SMD:LED_0603_1608Metric": "led0603_red.step",
        "Package_TO_SOT_SMD:SOT-23": "sot23_ao3401a.step",
        "Diode_SMD:D_SMA": "sma_ss34.step",
    }
    model_file = model_map_ref.get(c.ref) or model_map_fp.get(c.fp_name)
    if model_file:
        lines.append(
            f'    (model "${{KIPRJMOD}}/3dmodels/{model_file}"\n'
            f'      (offset (xyz 0 0 0))\n'
            f'      (scale (xyz 1 1 1))\n'
            f'      (rotate (xyz 0 0 0))\n'
            f'    )'
        )

    lines.append("  )")
    return "\n".join(lines)


def emit_board_silk() -> str:
    texts = [
        ("SUMO 4WD V1  JLCPCB BASIC", 43.0, 2.2, 1.3, 0.2),
        ("AJUSTAR 5.0V ANTES DE CERRAR J_5V_EN!", 59.7, 21.8, 0.8, 0.13),
        ("LM2596/MP1584/M360", 59.7, 30.8, 0.72, 0.12),
        ("5V OUT+ <- IN+ VBAT", 59.7, 32.6, 0.68, 0.11),
        ("GND OUT- <- IN- GND", 59.7, 39.6, 0.68, 0.11),
        ("FL", 21.59, 72.1, 0.85, 0.14),
        ("RL", 26.67, 72.1, 0.85, 0.14),
        ("FR", 52.07, 72.1, 0.85, 0.14),
        ("RR", 57.15, 72.1, 0.85, 0.14),
        ("SW", 82.2, 11.4, 0.65, 0.11),
        ("VBAT", 58.1, 3.6, 0.62, 0.1),
        ("5V", 46.1, 3.6, 0.62, 0.1),
    ]
    out = []
    for i, (t, x, y, sz, th) in enumerate(texts):
        out.append(
            f'  (gr_text "{t}" (at {fmt(x)} {fmt(y)} 0) (layer "F.SilkS") (uuid "{uid(f"bt_{i}")}") '
            f'(effects (font (size {fmt(sz)} {fmt(sz)}) (thickness {fmt(th)}))))'
        )
    out.append(
        f'  (gr_rect (start 38.8 22.5) (end 80.6 41.0) '
        f'(stroke (width 0.12) (type dash)) (fill none) (layer "F.SilkS") (uuid "{uid("buck_box")}"))'
    )
    return "\n".join(out)


def emit_zones(gnd_id: int) -> str:
    w, h = BOARD_W - 0.5, BOARD_H - 0.5
    o = 0.5
    out = []
    for layer in ("F.Cu", "B.Cu"):
        out.append(f"""  (zone (net {gnd_id}) (net_name "GND") (layer "{layer}") (uuid "{uid("zone_gnd_" + layer)}")
    (hatch edge 0.5)
    (connect_pads (clearance 0.25))
    (min_thickness 0.25)
    (filled_areas_thickness no)
    (fill yes (thermal_gap 0.35) (thermal_bridge_width 0.45))
    (polygon
      (pts
        (xy {fmt(o)} {fmt(o)}) (xy {fmt(w)} {fmt(o)}) (xy {fmt(w)} {fmt(h)}) (xy {fmt(o)} {fmt(h)})
      )
    )
  )""")
    return "\n".join(out)


def write_kicad_pcb(comps, tracks, vias, nets) -> Path:
    net_id = {n: i for i, n in enumerate(nets)}
    net_lines = "\n".join(f'  (net {i} "{n}")' for i, n in enumerate(nets))
    fp_lines = "\n".join(emit_footprint(c, net_id) for c in comps)

    seg_lines = []
    si = 0
    for net, layer, width, pts in tracks:
        nid = net_id[net]
        for a, b in zip(pts[:-1], pts[1:]):
            if math.hypot(b[0] - a[0], b[1] - a[1]) < 1e-4:
                continue
            seg_lines.append(
                f'  (segment (start {fmt(a[0])} {fmt(a[1])}) (end {fmt(b[0])} {fmt(b[1])}) '
                f'(width {fmt(width)}) (layer "{layer}") (net {nid}) (uuid "{uid(f"seg_{si}")}"))'
            )
            si += 1

    via_lines = []
    for vi, (net, vx, vy, vsz, vdr) in enumerate(vias):
        nid = net_id[net]
        via_lines.append(
            f'  (via (at {fmt(vx)} {fmt(vy)}) (size {fmt(vsz)}) (drill {fmt(vdr)}) '
            f'(layers "F.Cu" "B.Cu") (net {nid}) (uuid "{uid(f"via_{vi}")}"))'
        )

    content = f"""(kicad_pcb (version 20240108) (generator "sumo_4wd_v1_gen") (generator_version "8.0")
  (general
    (thickness 1.6)
    (legacy_teardrops no)
  )
  (paper "A4")
  (title_block
    (title "SUMO 4WD V1 - Mini-Sumo & Multi-Project Robotics Carrier")
    (date "2026-12-20")
    (rev "1.0")
    (comment 1 "100% JLCPCB Basic SMD Parts (28 parts / 9 unique LCSC)")
    (comment 2 "ESP32-C3 SuperMini + 2x TB6612FNG + Nested LM2596/MP1584/Mini360")
  )
  (layers
    (0 "F.Cu" signal)
    (31 "B.Cu" signal)
    (32 "B.Adhes" user "B.Adhesive")
    (33 "F.Adhes" user "F.Adhesive")
    (34 "B.Paste" user)
    (35 "F.Paste" user)
    (36 "B.SilkS" user "B.Silkscreen")
    (37 "F.SilkS" user "F.Silkscreen")
    (38 "B.Mask" user)
    (39 "F.Mask" user)
    (40 "Dwgs.User" user "User.Drawings")
    (41 "Cmts.User" user "User.Comments")
    (42 "Eco1.User" user "User.Eco1")
    (43 "Eco2.User" user "User.Eco2")
    (44 "Edge.Cuts" user)
    (45 "Margin" user)
    (46 "B.CrtYd" user "B.Courtyard")
    (47 "F.CrtYd" user "F.Courtyard")
    (48 "B.Fab" user)
    (49 "F.Fab" user)
  )
  (setup
    (pad_to_mask_clearance 0)
    (pcbplotparams
      (layerselection 0x00010fc_ffffffff)
      (plot_on_all_layers_selection 0x0000000_00000000)
      (disableapertmacros no)
      (usegerberextensions no)
      (usegerberattributes yes)
      (usegerberadvancedattributes yes)
      (creategerberjobfile yes)
      (dashed_line_dash_ratio 12.0)
      (dashed_line_gap_ratio 3.0)
      (svgprecision 4)
      (plotframeref no)
      (viasonmask no)
      (mode 1)
      (useauxorigin no)
      (hpglpennumber 1)
      (hpglpenspeed 20)
      (hpglpendiameter 15.0)
      (pdf_front_fp_property_popups yes)
      (pdf_back_fp_property_popups yes)
      (dxfpolygonmode yes)
      (dxfimperialunits yes)
      (dxfusepcbnewfont yes)
      (psnegative no)
      (psa4output no)
      (plotreference yes)
      (plotvalue yes)
      (plotfptext yes)
      (plotinvisibletext no)
      (sketchpadsonfab no)
      (subtractmaskfromsilk no)
      (outputformat 1)
      (mirror no)
      (drillshape 1)
      (scaleselection 1)
      (outputdirectory "gerbers/")
    )
  )
{net_lines}
{fp_lines}
{emit_outline()}
{emit_board_silk()}
{chr(10).join(seg_lines)}
{chr(10).join(via_lines)}
{emit_zones(net_id["GND"])}
)
"""
    pcb_path = OUT_DIR / "sumo_4wd_v1.kicad_pcb"
    pcb_path.write_text(content, encoding="utf-8")
    return pcb_path


def write_kicad_pro() -> Path:
    pro = {
        "board": {
            "design_settings": {
                "defaults": {
                    "board_outline_line_width": 0.1,
                    "copper_line_width": 0.25,
                    "copper_text_size_h": 1.5,
                    "copper_text_size_v": 1.5,
                    "copper_text_thickness": 0.3,
                    "silk_line_width": 0.12,
                    "silk_text_size_h": 0.8,
                    "silk_text_size_v": 0.8,
                    "silk_text_thickness": 0.12,
                },
                "rules": {
                    "min_clearance": 0.2,
                    "min_connection": 0.0,
                    "min_copper_edge_clearance": 0.3,
                    "min_hole_clearance": 0.25,
                    "min_hole_to_hole": 0.25,
                    "min_microvia_diameter": 0.2,
                    "min_microvia_drill": 0.1,
                    "min_resolved_spokes": 1,
                    "min_silk_clearance": 0.0,
                    "min_text_height": 0.6,
                    "min_text_thickness": 0.08,
                    "min_through_hole_diameter": 0.3,
                    "min_track_width": 0.2,
                    "min_via_annular_width": 0.13,
                    "min_via_diameter": 0.5,
                    "solder_mask_clearance": 0.0,
                    "solder_mask_min_width": 0.0,
                },
            }
        },
        "meta": {"filename": "sumo_4wd_v1.kicad_pro", "version": 1},
    }
    pro_path = OUT_DIR / "sumo_4wd_v1.kicad_pro"
    pro_path.write_text(json.dumps(pro, indent=2), encoding="utf-8")
    return pro_path


def write_jlcpcb_bom_cpl(comps: list[CompDef]) -> None:
    smd = [c for c in comps if c.attr == "smd" and c.lcsc]
    groups: dict[tuple[str, str, str], list[str]] = {}
    for c in smd:
        groups.setdefault((c.val, c.jlcpcb_fp, c.lcsc), []).append(c.ref)

    bom_path = OUT_DIR / "jlcpcb_bom.csv"
    with bom_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #"])
        for (val, fp, lcsc), refs in sorted(groups.items(), key=lambda kv: kv[0][2]):
            w.writerow([val, ",".join(sorted(refs)), fp, lcsc])

    cpl_path = OUT_DIR / "jlcpcb_cpl.csv"
    with cpl_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Designator", "Val", "Package", "Mid X", "Mid Y", "Rotation", "Layer"])
        for c in sorted(smd, key=lambda x: x.ref):
            mid_x = c.x
            mid_y = BOARD_H - c.y
            rot = (c.rot + c.cpl_rot_offset) % 360.0
            w.writerow([c.ref, c.val, c.jlcpcb_fp, f"{mid_x:.3f}", f"{mid_y:.3f}", f"{rot:.1f}", "Top"])

    hand_path = OUT_DIR / "bom_soldar_a_mano.csv"
    rows = [
        ("U1", "ESP32-C3 SuperMini + 2x header hembra 1x8 2.54mm", "1", "Socket desmontable"),
        ("U2, U3", "Modulos TB6612FNG + 4x header hembra 1x8 2.54mm", "2 modulos", "Socket desmontable (17.78mm)"),
        ("J_LM_*", "Regulador grande LM2596 + headers 1x2 2.54mm (opcional)", "4x 1x2", "Instalar SOLO UN regulador"),
        ("J_MP_*", "Regulador mini MP1584EN + headers 1x2 2.54mm (opcional)", "4x 1x2", "Instalar SOLO UN regulador"),
        ("J_M360_*", "Regulador Mini-360 + 4 pines individuales (opcional)", "4 pines", "Instalar SOLO UN regulador"),
        ("J_BAT", "Bornera tornillo 2 pines paso 5.08 mm", "1", "Entrada LiPo 2S (7.4V)"),
        ("J_SW", "Interruptor general + header 1x2 2.54 mm", "1", "Corte BAT+"),
        ("J_5V_EN", "Header macho 1x2 2.54 mm + jumper cap", "1", "Cerrar SOLO tras ajustar buck a 5.00V"),
        ("C_BULK1, C_BULK2", "Capacitor electrolitico 470uF-1000uF >=16V (D10mm P5mm)", "2", "Anti-reinicio ESP32"),
        ("J_M_FL,RL,FR,RR", "Headers macho/hembra 1x2 2.54 mm", "4", "4 motores TT amarillos"),
        ("J_I2C1, J_I2C2", "Headers 1x4 2.54 mm (3V3, GND, SDA, SCL)", "2", "VL53L0X / OLED / MPU6050"),
        ("J_SENS_L, J_SENS_R", "Headers 1x3 2.54 mm (3V3, GND, SIG)", "2", "Sensores piso/linea dohyo"),
        ("J_SERVO", "Header macho 1x3 2.54 mm (5V, GND, PWM)", "1", "Servo / actuador"),
        ("J_RC_AUX1", "Header macho 1x3 2.54 mm (5V, GND, RX)", "1", "Receptor RC iBUS/PPM o UART"),
        ("J_STBY", "Header macho 1x2 2.54 mm (TB_STBY, GND)", "1", "Kill-switch opcional (puentear=APAGAR)"),
    ]
    with hand_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Designador", "Componente", "Cantidad", "Notas"])
        w.writerows(rows)

    print(f"SMD parts: {len(smd)} total, {len(groups)} unique LCSC codes -> {bom_path.name}, {cpl_path.name}")


def main() -> None:
    comps, tracks, vias = build_design()
    nets = collect_nets(comps)
    pcb_path = write_kicad_pcb(comps, tracks, vias, nets)
    pro_path = write_kicad_pro()
    write_jlcpcb_bom_cpl(comps)
    print(f"Wrote {pcb_path} ({pcb_path.stat().st_size} bytes)")
    print(f"Wrote {pro_path}")
    print(f"Total components: {len(comps)}, tracks: {len(tracks)}, vias: {len(vias)}, nets: {len(nets)-1}")


if __name__ == "__main__":
    main()
