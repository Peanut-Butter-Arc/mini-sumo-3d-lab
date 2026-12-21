#!/usr/bin/env python3
"""
Generator for SUMO V2 COMPACT (Double-Sided Bar Carrier matching Mark 8.4 footprint!)
  - Size: 94.0 x 36.0 mm (3,384 mm^2 -> 46.8% smaller than V1's 86 x 74 mm = 6,364 mm^2;
          nearly identical width to Mark 8.4's 95.0 mm PCB!)
  - Double-sided layout:
      * TOP (F.Cu):    U2 (TB6612FNG L) | U1 (ESP32-C3 SuperMini) | U3 (TB6612FNG R)
                       + J_I2C1, J_I2C2, J_SERVO, J_RC_AUX1, J_STBY, J_BAT, J_SW, J_5V_EN,
                         J_M_FL/RL/FR/RR, J_SENS_L/R, 4x M3 mounting holes
      * BOTTOM (B.Cu): Nested 2-Buck bay (MP1584EN + Mini-360, NO bulky blue LM2596!)
                       under U2's belly; C_BULK1 + C_BULK2 under U3's belly;
                       ALL 28 JLCPCB Basic SMD parts (9 unique LCSC codes, single-side Economic SMT on Bottom!)
  - Keeps 100% of V1 electrical functions (2x AO3401A RPP, SS34 anti-backfeed, VBAT divider,
    dual power LEDs, I2C pull-ups, PWM pull-downs, STBY kill-switch, RC 1k protection, decoupling).
"""

from __future__ import annotations

import csv
import json
import math
import uuid
from dataclasses import dataclass, field
from pathlib import Path

BOARD_W = 94.0
BOARD_H = 36.0
CORNER_R = 2.5

OUT_DIR = Path(__file__).resolve().parent


def uid(seed: str) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_DNS, f"sumo.v2compact.{seed}"))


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
    side: str = "F"  # "F" (Top) or "B" (Bottom)
    pads: list[PadDef] = field(default_factory=list)
    attr: str = "smd"
    lcsc: str = ""
    mpn: str = ""
    jlcpcb_fp: str = ""
    jlcpcb_class: str = ""
    courtyard_pad: float = 0.2
    silk_rect: tuple[float, float, float, float] | None = None
    silk_circle: float | None = None
    ref_offset: tuple[float, float] = (0.0, -1.6)
    ref_size: float = 0.65
    show_ref: bool = True
    pin1_dot: tuple[float, float] | None = None
    cathode_bar_x: float | None = None
    extra_silk: list[tuple[str, float, float, float]] = field(default_factory=list)
    exclude_bom: bool = False


def smd_layers(side: str) -> str:
    return '"B.Cu" "B.Paste" "B.Mask"' if side == "B" else '"F.Cu" "F.Paste" "F.Mask"'


def make_r0603(ref: str, val: str, x: float, y: float, rot: float, n1: str, n2: str,
               lcsc: str, mpn: str, side: str = "B") -> CompDef:
    ly = smd_layers(side)
    return CompDef(
        ref=ref, val=val, fp_name="Resistor_SMD:R_0603_1608Metric",
        x=x, y=y, rot=rot, side=side,
        pads=[
            PadDef("1", "smd", "roundrect", -0.775, 0.0, 0.8, 0.95, n1, layers=ly),
            PadDef("2", "smd", "roundrect",  0.775, 0.0, 0.8, 0.95, n2, layers=ly),
        ],
        attr="smd", lcsc=lcsc, mpn=mpn, jlcpcb_fp="R0603", jlcpcb_class="Basic",
        silk_rect=(-1.3, -0.6, 1.3, 0.6), ref_offset=(0.0, -1.25), ref_size=0.58,
        show_ref=False,
    )


def make_c0603(ref: str, val: str, x: float, y: float, rot: float, n1: str, n2: str, side: str = "B") -> CompDef:
    ly = smd_layers(side)
    return CompDef(
        ref=ref, val=val, fp_name="Capacitor_SMD:C_0603_1608Metric",
        x=x, y=y, rot=rot, side=side,
        pads=[
            PadDef("1", "smd", "roundrect", -0.775, 0.0, 0.8, 0.95, n1, layers=ly),
            PadDef("2", "smd", "roundrect",  0.775, 0.0, 0.8, 0.95, n2, layers=ly),
        ],
        attr="smd", lcsc="C14663", mpn="CC0603KRX7R9BB104", jlcpcb_fp="C0603", jlcpcb_class="Basic",
        silk_rect=(-1.3, -0.6, 1.3, 0.6), show_ref=False,
    )


def make_c0805(ref: str, val: str, x: float, y: float, rot: float, n1: str, n2: str, side: str = "B") -> CompDef:
    ly = smd_layers(side)
    return CompDef(
        ref=ref, val=val, fp_name="Capacitor_SMD:C_0805_2012Metric",
        x=x, y=y, rot=rot, side=side,
        pads=[
            PadDef("1", "smd", "roundrect", -0.95, 0.0, 1.0, 1.3, n1, layers=ly),
            PadDef("2", "smd", "roundrect",  0.95, 0.0, 1.0, 1.3, n2, layers=ly),
        ],
        attr="smd", lcsc="C15850", mpn="CL21A106KAYNNNE", jlcpcb_fp="C0805", jlcpcb_class="Basic",
        silk_rect=(-1.55, -0.78, 1.55, 0.78), show_ref=False,
    )


def make_led0603(ref: str, val: str, x: float, y: float, rot: float, n_k: str, n_a: str, side: str = "B") -> CompDef:
    ly = smd_layers(side)
    return CompDef(
        ref=ref, val=val, fp_name="LED_SMD:LED_0603_1608Metric",
        x=x, y=y, rot=rot, side=side,
        pads=[
            PadDef("1", "smd", "roundrect", -0.775, 0.0, 0.8, 0.9, n_k, layers=ly),
            PadDef("2", "smd", "roundrect",  0.775, 0.0, 0.8, 0.9, n_a, layers=ly),
        ],
        attr="smd", lcsc="C2286", mpn="KT-0603R", jlcpcb_fp="LED0603-R", jlcpcb_class="Basic",
        cathode_bar_x=-1.4, pin1_dot=(-1.65, 0.0), show_ref=False,
    )


def make_sot23_pmos(ref: str, x: float, y: float, rot: float, n_g: str, n_s: str, n_d: str, side: str = "B") -> CompDef:
    ly = smd_layers(side)
    return CompDef(
        ref=ref, val="AO3401A", fp_name="Package_TO_SOT_SMD:SOT-23",
        x=x, y=y, rot=rot, side=side,
        pads=[
            PadDef("1", "smd", "roundrect", -0.95,  1.0, 0.8, 1.05, n_g, layers=ly),
            PadDef("2", "smd", "roundrect",  0.95,  1.0, 0.8, 1.05, n_s, layers=ly),
            PadDef("3", "smd", "roundrect",  0.00, -1.0, 0.8, 1.05, n_d, layers=ly),
        ],
        attr="smd", lcsc="C15127", mpn="AO3401A", jlcpcb_fp="SOT-23-3", jlcpcb_class="Basic",
        silk_rect=(-1.45, -0.32, 1.45, 0.32), pin1_dot=(-1.8, 1.05), show_ref=False,
    )


def make_sma_diode(ref: str, val: str, x: float, y: float, rot: float, n_k: str, n_a: str, side: str = "B") -> CompDef:
    ly = smd_layers(side)
    return CompDef(
        ref=ref, val=val, fp_name="Diode_SMD:D_SMA",
        x=x, y=y, rot=rot, side=side,
        pads=[
            PadDef("1", "smd", "roundrect", -2.0, 0.0, 1.5, 1.7, n_k, layers=ly),
            PadDef("2", "smd", "roundrect",  2.0, 0.0, 1.5, 1.7, n_a, layers=ly),
        ],
        attr="smd", lcsc="C8678", mpn="SS34", jlcpcb_fp="SMA", jlcpcb_class="Basic",
        silk_rect=(-3.05, -1.45, 3.05, 1.45), cathode_bar_x=-3.25, pin1_dot=(-3.6, 0.0), show_ref=False,
    )


def make_header_1xN(ref: str, val: str, x: float, y: float, rot: float,
                    nets: list[str], side: str = "F", pitch: float = 2.54,
                    pad_d: float = 1.65, drill: float = 1.0,
                    show_ref: bool = False, silk_box: bool = True,
                    pin_labels: list[str] | None = None, label_dx: float = -2.2) -> CompDef:
    n = len(nets)
    pads = [
        PadDef(str(i + 1), "thru_hole", "rect" if i == 0 else "circle",
               0.0, i * pitch, pad_d, pad_d, net, drill=drill, layers='"*.Cu" "*.Mask"')
        for i, net in enumerate(nets)
    ]
    extra = [(lbl, label_dx, i * pitch, 0.58) for i, lbl in enumerate(pin_labels)] if pin_labels else []
    return CompDef(
        ref=ref, val=val, fp_name=f"Connector_PinHeader_2.54mm:PinHeader_1x{n:02d}_P2.54mm_Vertical",
        x=x, y=y, rot=rot, side=side, pads=pads, attr="through_hole",
        silk_rect=(-1.3, -1.3, 1.3, (n - 1) * pitch + 1.3) if silk_box else None,
        show_ref=show_ref, ref_offset=(0.0, -2.1), ref_size=0.68,
        extra_silk=extra, exclude_bom=True,
    )


def make_cap_tht(ref: str, val: str, x: float, y: float, n_pos: str, n_neg: str, side: str = "B") -> CompDef:
    return CompDef(
        ref=ref, val=val, fp_name="Capacitor_THT:CP_Radial_D10.0mm_P5.00mm",
        x=x, y=y, rot=0.0, side=side,
        pads=[
            PadDef("1", "thru_hole", "rect", -2.5, 0.0, 1.9, 1.9, n_pos, drill=1.0, layers='"*.Cu" "*.Mask"'),
            PadDef("2", "thru_hole", "circle", 2.5, 0.0, 1.9, 1.9, n_neg, drill=1.0, layers='"*.Cu" "*.Mask"'),
        ],
        attr="through_hole", silk_circle=5.0, ref_offset=(0.0, -5.8), ref_size=0.72,
        extra_silk=[("+", -3.4, -1.8, 0.8), ("-", 3.4, -1.8, 0.8)],
        exclude_bom=True,
    )


def make_m3_hole(ref: str, x: float, y: float) -> CompDef:
    return CompDef(
        ref=ref, val="M3_NPTH", fp_name="MountingHole:MountingHole_3.2mm_M3",
        x=x, y=y, rot=0.0, side="F",
        pads=[PadDef("", "np_thru_hole", "circle", 0.0, 0.0, 3.2, 3.2, "", drill=3.2, layers='"*.Cu" "*.Mask"')],
        courtyard_pad=0.0, attr="exclude_from_pos_files", silk_circle=2.9, show_ref=False, exclude_bom=True,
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
    pads = [
        PadDef(num, "thru_hole", "rect" if num == "1" else "circle",
               0.0, i * 2.54, 1.65, 1.65, net, drill=1.0, layers='"*.Cu" "*.Mask"')
        for i, (num, net) in enumerate(left_nets)
    ] + [
        PadDef(num, "thru_hole", "circle",
               15.24, i * 2.54, 1.65, 1.65, net, drill=1.0, layers='"*.Cu" "*.Mask"')
        for i, (num, net) in enumerate(right_nets)
    ]
    return CompDef(
        ref="U1", val="ESP32-C3_SuperMini", fp_name="Custom:ESP32_C3_SuperMini_2x8_15.24mm",
        x=x, y=y, rot=0.0, side="F", pads=pads, attr="through_hole",
        silk_rect=(-1.35, -1.55, 16.59, 19.35),
        ref_offset=(7.62, 11.2), ref_size=0.8,
        extra_silk=[("USB-C ^", 7.62, -2.35, 0.72), ("ESP32-C3", 7.62, 7.6, 0.78), ("SUPERMINI", 7.62, 9.2, 0.65)],
        exclude_bom=True,
    )


def make_tb6612(ref: str, label: str, x: float, y: float,
                pwm: str, in1: str, in2: str, stby: str,
                m1_a: str, m1_b: str, m2_b: str, m2_a: str,
                text_y: float = 6.2) -> CompDef:
    top = [("1", pwm), ("2", in2), ("3", in1), ("4", stby), ("5", in1), ("6", in2), ("7", pwm), ("8", "GND")]
    bot = [("9", "VBAT_PROT"), ("10", "+3V3"), ("11", "GND"), ("12", m1_a), ("13", m1_b), ("14", m2_b), ("15", m2_a), ("16", "GND")]
    pads = [
        PadDef(num, "thru_hole", "rect" if num == "1" else "circle",
               i * 2.54, 0.0, 1.65, 1.65, net, drill=1.0, layers='"*.Cu" "*.Mask"')
        for i, (num, net) in enumerate(top)
    ] + [
        PadDef(num, "thru_hole", "circle",
               i * 2.54, 17.78, 1.65, 1.65, net, drill=1.0, layers='"*.Cu" "*.Mask"')
        for i, (num, net) in enumerate(bot)
    ]
    return CompDef(
        ref=ref, val="TB6612FNG_Module", fp_name="Custom:TB6612FNG_Module_2x8_17.78mm",
        x=x, y=y, rot=0.0, side="F", pads=pads, attr="through_hole",
        silk_rect=(-1.35, -1.35, 19.13, 19.13),
        ref_offset=(8.89, text_y), ref_size=0.82,
        extra_silk=[(label, 8.89, text_y + 2.0, 0.8), ("TB6612FNG", 8.89, text_y + 3.8, 0.72)],
        exclude_bom=True,
    )


def build_design():
    comps: list[CompDef] = []

    # ── 4x M3 Mounting Holes (87.0 x 29.0 mm) ────────────────────────────
    comps += [
        make_m3_hole("H1", 3.5, 3.5),
        make_m3_hole("H2", 90.5, 3.5),
        make_m3_hole("H3", 3.5, 32.5),
        make_m3_hole("H4", 90.5, 32.5),
    ]

    # ── TOP (F.Cu): 3 Plug-In Modules across 94 mm bar (Mark 8.4 width!) ─
    comps.append(make_tb6612("U2", "LEFT 4WD", 8.89, 5.08, "L_PWM", "L_IN1", "L_IN2", "TB_STBY", "M_FL1", "M_FL2", "M_RL2", "M_RL1", text_y=6.2))
    comps.append(make_esp32_c3_supermini(39.37, 5.08))
    comps.append(make_tb6612("U3", "RIGHT 4WD", 67.31, 5.08, "R_PWM", "R_IN1", "R_IN2", "TB_STBY", "M_FR1", "M_FR2", "M_RR2", "M_RR1", text_y=2.6))

    # ── TOP (F.Cu): Side Expansion Corridors (9.9 mm wide!) ──────────────
    comps.append(make_header_1xN("J_I2C1", "I2C_1", 33.02, 5.08, 0.0, ["+3V3", "GND", "I2C_SDA", "I2C_SCL"], side="F",
                                 pin_labels=["3", "G", "D", "C"], label_dx=-2.0))
    comps.append(make_header_1xN("J_SERVO", "SERVO", 33.02, 16.51, 0.0, ["5V_SW", "GND", "SERVO_PWM"], side="F",
                                 pin_labels=["5", "G", "S"], label_dx=-2.0))
    comps.append(make_header_1xN("J_I2C2", "I2C_2", 60.96, 5.08, 0.0, ["+3V3", "GND", "I2C_SDA", "I2C_SCL"], side="F",
                                 pin_labels=["3", "G", "D", "C"], label_dx=2.0))
    comps.append(make_header_1xN("J_RC_AUX1", "RC_AUX1", 60.96, 16.51, 0.0, ["5V_SW", "GND", "RC_SIG"], side="F",
                                 pin_labels=["5", "G", "R"], label_dx=2.0))

    # ── TOP (F.Cu): Bottom Edge Power, Motor & Sensor Strip (Y = 31.21) ──
    comps.append(make_header_1xN("J_M_FL", "MOTOR_FL", 10.16, 31.21, 90.0, ["M_FL1", "M_FL2"], pad_d=1.75, drill=1.05))
    comps.append(make_header_1xN("J_M_RL", "MOTOR_RL", 16.51, 31.21, 90.0, ["M_RL2", "M_RL1"], pad_d=1.75, drill=1.05))
    comps.append(make_header_1xN("J_SENS_L", "SENS_L", 24.13, 31.21, 90.0, ["+3V3", "GND", "SENS_L"]))
    comps.append(make_header_1xN("J_STBY", "KILL_SW", 33.02, 31.21, 90.0, ["TB_STBY", "GND"]))
    comps.append(CompDef(
        ref="J_BAT", val="2S_LiPo_5.08mm", fp_name="TerminalBlock:TerminalBlock_bornier-2_P5.08mm",
        x=41.91, y=31.21, rot=0.0, side="F",
        pads=[
            PadDef("1", "thru_hole", "rect", 0.0, 0.0, 2.7, 2.7, "GND", drill=1.4, layers='"*.Cu" "*.Mask"'),
            PadDef("2", "thru_hole", "circle", 5.08, 0.0, 2.7, 2.7, "BAT+", drill=1.4, layers='"*.Cu" "*.Mask"'),
        ],
        attr="through_hole", silk_rect=(-2.4, -3.3, 7.48, 3.3),
        ref_offset=(2.54, -4.1), ref_size=0.68, show_ref=False,
        extra_silk=[("B-", 0.0, 2.4, 0.6), ("B+", 5.08, 2.4, 0.6)], exclude_bom=True,
    ))
    comps.append(make_header_1xN("J_SW", "PWR_SW", 53.34, 31.21, 90.0, ["BAT+", "VBAT_RAW"], pad_d=1.75, drill=1.05))
    comps.append(make_header_1xN("J_5V_EN", "5V_CAL_JUMPER", 59.69, 31.21, 90.0, ["+5V_REG", "5V_SW"]))
    comps.append(make_header_1xN("J_M_FR", "MOTOR_FR", 67.31, 31.21, 90.0, ["M_FR1", "M_FR2"], pad_d=1.75, drill=1.05))
    comps.append(make_header_1xN("J_M_RR", "MOTOR_RR", 73.66, 31.21, 90.0, ["M_RR2", "M_RR1"], pad_d=1.75, drill=1.05))
    comps.append(make_header_1xN("J_SENS_R", "SENS_R", 80.01, 31.21, 90.0, ["+3V3", "GND", "SENS_R"]))

    # ── BOTTOM (B.Cu): Shared 2-Buck Bay (MP1584EN + Mini-360, NO LM2596!) ─
    # Outer pins X=8.89 & 26.67 (span=17.78 mm = MP1584EN)
    # Inner pins X=11.43 & 24.13 (span=12.70 mm = Mini-360!)
    # Rows Y=10.16 & 17.78 (span=7.62 mm -> fits inside U2 belly with 5.08 mm clearance to U2 rows!)
    comps.append(make_header_1xN("J_MP_OUTP", "MP1584_M360_OUT+", 8.89, 10.16, 90.0, ["+5V_REG", "+5V_REG"], side="B", silk_box=False))
    comps.append(make_header_1xN("J_MP_OUTN", "MP1584_M360_OUT-", 8.89, 17.78, 90.0, ["GND", "GND"], side="B", silk_box=False))
    comps.append(make_header_1xN("J_MP_INP", "MP1584_M360_IN+", 24.13, 10.16, 90.0, ["VBAT_PROT", "VBAT_PROT"], side="B", silk_box=False))
    comps.append(make_header_1xN("J_MP_INN", "MP1584_M360_IN-", 24.13, 17.78, 90.0, ["GND", "GND"], side="B", silk_box=False))

    # ── BOTTOM (B.Cu): Bulk Electrolytic Caps under U3's belly ───────────
    comps.append(make_cap_tht("C_BULK1", "470-1000uF", 71.00, 13.97, "VBAT_PROT", "GND", side="B"))
    comps.append(make_cap_tht("C_BULK2", "470-1000uF", 81.80, 13.97, "+5V_REG", "GND", side="B"))

    # ── BOTTOM (B.Cu): ALL 28 JLCPCB Basic SMD Components (9 LCSC Basic) ─
    # Reverse Polarity Protection + Schottky D3 inside U1 belly (X = 42.5..51.8, Y = 5.5..22.5)
    comps.append(make_sot23_pmos("Q1", 49.00, 19.80, 0.0, "RPP_GATE", "VBAT_PROT", "VBAT_RAW", side="B"))
    comps.append(make_sot23_pmos("Q2", 44.60, 19.80, 0.0, "RPP_GATE", "VBAT_PROT", "VBAT_RAW", side="B"))
    comps.append(make_r0603("R1", "33k", 49.00, 16.50, 0.0, "RPP_GATE", "VBAT_PROT", "C25779", "0603WAF3302T5E", side="B"))
    comps.append(make_r0603("R2", "10k", 44.60, 16.50, 0.0, "RPP_GATE", "GND", "C25804", "0603WAF1002T5E", side="B"))

    # Back-feed Schottky D3 (SS34) + 5V/3V3 local decoupling inside U1 belly
    comps.append(make_sma_diode("D3", "SS34", 47.00, 6.80, 0.0, "ESP_5V", "5V_SW", side="B"))
    comps.append(make_c0603("C3", "100nF", 43.80, 9.80, 0.0, "ESP_5V", "GND", side="B"))
    comps.append(make_c0805("C9", "10uF",  43.80, 12.20, 0.0, "ESP_5V", "GND", side="B"))
    comps.append(make_c0603("C4", "100nF", 50.20, 9.80, 0.0, "+3V3", "GND", side="B"))
    comps.append(make_c0805("C10", "10uF", 50.20, 12.20, 0.0, "+3V3", "GND", side="B"))
    comps.append(make_c0603("C6", "100nF", 47.00, 14.30, 0.0, "+5V_REG", "GND", side="B"))

    # Battery Voltage Monitor (R3=33k, R4=10k, C5=100nF) -> U1.9 (54.61, 22.86)
    comps.append(make_r0603("R3", "33k", 58.00, 21.80, 0.0, "VBAT_PROT", "VBAT_ADC", "C25779", "0603WAF3302T5E", side="B"))
    comps.append(make_r0603("R4", "10k", 58.00, 19.60, 0.0, "VBAT_ADC", "GND", "C25804", "0603WAF1002T5E", side="B"))
    comps.append(make_c0603("C5", "100nF", 58.00, 17.40, 0.0, "VBAT_ADC", "GND", side="B"))

    # Power Status LEDs (left strip X=29.5, Y=11..16 or top strip Y=2.4)
    comps.append(make_r0603("R10", "1k", 20.50, 2.50, 0.0, "VBAT_PROT", "LED_BAT_A", "C21190", "0603WAF1001T5E", side="B"))
    comps.append(make_led0603("D1", "RED", 24.50, 2.50, 180.0, "GND", "LED_BAT_A", side="B"))
    comps.append(make_r0603("R11", "1k", 11.50, 2.50, 0.0, "+5V_REG", "LED_5V_A", "C21190", "0603WAF1001T5E", side="B"))
    comps.append(make_led0603("D2", "RED", 15.50, 2.50, 180.0, "GND", "LED_5V_A", side="B"))

    # I2C pull-ups (R8/R9) near J_I2C1
    comps.append(make_r0603("R8", "4.7k", 29.80, 9.80, 90.0, "I2C_SDA", "+3V3", "C23162", "0603WAF4701T5E", side="B"))
    comps.append(make_r0603("R9", "4.7k", 29.80, 14.20, 90.0, "I2C_SCL", "+3V3", "C23162", "0603WAF4701T5E", side="B"))

    # PWM pull-downs (R5/R6), STBY pull-up (R7), RC series protection (R12)
    comps.append(make_r0603("R5", "10k", 36.60, 7.60, 90.0, "L_PWM", "GND", "C25804", "0603WAF1002T5E", side="B"))
    comps.append(make_r0603("R6", "10k", 64.20, 7.60, 90.0, "R_PWM", "GND", "C25804", "0603WAF1002T5E", side="B"))
    comps.append(make_r0603("R7", "10k", 30.20, 25.60, 0.0, "TB_STBY", "+3V3", "C25804", "0603WAF1002T5E", side="B"))
    comps.append(make_r0603("R12", "1k", 57.60, 13.80, 0.0, "AUX1_RX", "RC_SIG", "C21190", "0603WAF1001T5E", side="B"))

    # Local Motor VM decoupling caps (left edge under U2, right edge under U3) + C11 near J_SERVO/J_RC_AUX1
    comps.append(make_c0603("C1", "100nF", 4.60, 12.20, 0.0, "VBAT_PROT", "GND", side="B"))
    comps.append(make_c0805("C7", "10uF",  4.60, 15.00, 0.0, "VBAT_PROT", "GND", side="B"))
    comps.append(make_c0603("C2", "100nF", 89.40, 12.20, 0.0, "VBAT_PROT", "GND", side="B"))
    comps.append(make_c0805("C8", "10uF",  89.40, 15.00, 0.0, "VBAT_PROT", "GND", side="B"))
    comps.append(make_c0805("C11", "10uF", 64.00, 16.50, 90.0, "5V_SW", "GND", side="B"))

    pad_pos: dict[tuple[str, str], tuple[float, float]] = {}
    for c in comps:
        for p in c.pads:
            rx, ry = rot_pt(p.lx, p.ly, c.rot)
            pad_pos[(c.ref, p.num)] = (c.x + rx, c.y + ry)

    tracks: list[tuple[str, str, float, list[tuple[float, float]]]] = []
    vias: list[tuple[str, float, float, float, float]] = []

    def tr(net: str, layer: str, w: float, pts: list[tuple[float, float]]) -> None:
        tracks.append((net, layer, w, pts))

    def via(net: str, x: float, y: float, sz: float = 0.6, dr: float = 0.3) -> None:
        vias.append((net, x, y, sz, dr))

    def pp(ref: str, num: str) -> tuple[float, float]:
        return pad_pos[(ref, num)]

    # Note: Check SMD layers carefully — SMD pads on B.Cu connect on B.Cu!
    # F.Cu is almost completely wide open (only THT pads + GND pour) -> ideal horizontal highway!

    # ── 1. BAT+ (1.2 mm, F.Cu) ───────────────────────────────────────────
    tr("BAT+", "F.Cu", 1.2, [pp("J_BAT", "2"), pp("J_SW", "1")])

    # ── 2. VBAT_RAW (1.2 mm) — J_SW.2 (55.88, 29.21) -> Q1.3 & Q2.3 ──────
    via("VBAT_RAW", 55.88, 26.20, 0.8, 0.4)
    tr("VBAT_RAW", "F.Cu", 1.2, [pp("J_SW", "2"), (55.88, 26.20)])
    tr("VBAT_RAW", "B.Cu", 1.2, [(55.88, 26.20), (49.00, 26.20), (49.00, 21.80), pp("Q1", "3")])
    tr("VBAT_RAW", "B.Cu", 1.2, [(49.00, 21.80), (44.60, 21.80), pp("Q2", "3")])

    # ── 3. RPP_GATE (0.28 mm, B.Cu) — Q1.1, Q2.1, R1.1, R2.1 ─────────────
    tr("RPP_GATE", "B.Cu", 0.28, [pp("Q1", "1"), pp("R1", "1")])
    tr("RPP_GATE", "B.Cu", 0.28, [pp("Q2", "1"), pp("R2", "1")])
    tr("RPP_GATE", "B.Cu", 0.28, [pp("Q1", "1"), (46.80, 20.80), (46.80, 18.80), pp("Q2", "1")])

    # ── 4. VBAT_PROT (1.2 mm main trunk on F.Cu highway Y = 18.8!) ──────
    # Q1.2 (49.95, 20.80) & Q2.2 (45.55, 20.80) -> via up to F.Cu Y=18.8!
    via("VBAT_PROT", 51.30, 20.80, 0.8, 0.4)
    via("VBAT_PROT", 46.80, 17.50, 0.7, 0.35)
    tr("VBAT_PROT", "B.Cu", 0.7, [pp("Q1", "2"), (51.30, 20.80)])
    tr("VBAT_PROT", "B.Cu", 0.7, [pp("Q2", "2"), (45.55, 19.60), (46.80, 19.60), (46.80, 17.50)])
    tr("VBAT_PROT", "B.Cu", 0.4, [pp("R1", "2"), (51.30, 16.50), (51.30, 20.80)])
    # Main F.Cu VBAT_PROT horizontal bus at Y = 25.00 (clears U1/U2/U3 bottom row Y=22.86 by 2.14 mm!)
    via("VBAT_PROT", 46.80, 25.00, 0.8, 0.4)
    tr("VBAT_PROT", "F.Cu", 1.2, [(51.30, 20.80), (51.30, 25.00), (46.80, 25.00)])
    tr("VBAT_PROT", "B.Cu", 0.6, [(46.80, 17.50), (46.80, 25.00)])
    # Feed U2.9 (8.89, 22.86) and U3.9 (67.31, 22.86) along F.Cu Y = 25.00
    tr("VBAT_PROT", "F.Cu", 1.2, [(46.80, 25.00), (8.89, 25.00), pp("U2", "9")])
    tr("VBAT_PROT", "F.Cu", 1.2, [(51.30, 25.00), (67.31, 25.00), pp("U3", "9")])
    # Feed MP1584/Mini-360 IN+ (24.13, 10.16) & (26.67, 10.16)
    tr("VBAT_PROT", "B.Cu", 1.2, [(26.67, 25.00), (26.67, 10.16), pp("J_MP_INP", "1")])
    via("VBAT_PROT", 26.67, 25.00, 0.8, 0.4)
    # Feed C_BULK1.1 (68.50, 13.97)
    tr("VBAT_PROT", "B.Cu", 1.2, [pp("U3", "9"), (68.50, 21.67), pp("C_BULK1", "1")])
    # Feed R10.1 (19.725, 2.50) LED_BAT
    tr("VBAT_PROT", "B.Cu", 0.3, [pp("J_MP_INP", "1"), (24.13, 7.00), (19.725, 7.00), pp("R10", "1")])
    tr("LED_BAT_A", "B.Cu", 0.3, [pp("R10", "2"), pp("D1", "2")])
    # Feed R3.1 (57.225, 21.80) VBAT divider
    via("VBAT_PROT", 56.20, 25.00, 0.65, 0.3)
    tr("VBAT_PROT", "B.Cu", 0.3, [(56.20, 25.00), (56.20, 21.80), pp("R3", "1")])
    # Feed local VM caps C1/C7 (left) and C2/C8 (right)
    via("VBAT_PROT", 6.20, 22.86, 0.65, 0.3)
    tr("VBAT_PROT", "F.Cu", 0.5, [pp("U2", "9"), (6.20, 22.86)])
    tr("VBAT_PROT", "B.Cu", 0.5, [(6.20, 22.86), (6.20, 15.00), (3.65, 15.00), pp("C7", "1")])
    tr("VBAT_PROT", "B.Cu", 0.5, [(3.65, 15.00), (3.825, 12.20), pp("C1", "1")])
    via("VBAT_PROT", 88.45, 22.86, 0.65, 0.3)
    tr("VBAT_PROT", "F.Cu", 0.5, [pp("U3", "9"), (88.45, 25.00), (88.45, 22.86)])
    tr("VBAT_PROT", "B.Cu", 0.5, [(88.45, 22.86), (88.45, 15.00), pp("C8", "1")])
    tr("VBAT_PROT", "B.Cu", 0.5, [pp("C8", "1"), (88.625, 12.20), pp("C2", "1")])

    # ── 5. +5V_REG (1.0 mm) — Buck OUT+ -> C_BULK2 -> J_5V_EN.1 + C6 + R11
    tr("+5V_REG", "B.Cu", 1.0, [pp("J_MP_OUTP", "1"), pp("J_MP_OUTP", "2")])
    tr("+5V_REG", "F.Cu", 1.0, [pp("J_MP_OUTP", "2"), (11.43, 13.00), (36.80, 13.00), (36.80, 2.00), (59.69, 2.00)])
    # Drop down to J_5V_EN.1 (59.69, 29.21) on F.Cu right edge of U1
    tr("+5V_REG", "F.Cu", 1.0, [(59.69, 2.00), (59.69, 2.80), (63.40, 2.80), (63.40, 26.80), (59.69, 26.80), pp("J_5V_EN", "1")])
    # Feed C_BULK2.1 (79.30, 13.97) on F.Cu via Y=2.80
    tr("+5V_REG", "F.Cu", 1.0, [(63.40, 2.80), (79.30, 2.80), (79.30, 13.97), pp("C_BULK2", "1")])
    # Feed R11.1 (10.725, 2.50) LED_5V
    tr("+5V_REG", "B.Cu", 0.3, [pp("J_MP_OUTP", "2"), (10.725, 7.00), pp("R11", "1")])
    tr("LED_5V_A", "B.Cu", 0.3, [pp("R11", "2"), pp("D2", "2")])
    # Feed C6.1 (46.225, 14.30)
    via("+5V_REG", 46.225, 13.00, 0.6, 0.3)
    tr("+5V_REG", "B.Cu", 0.35, [(46.225, 13.00), pp("C6", "1")])

    # ── 6. 5V_SW (1.0 mm) — J_5V_EN.2 (62.23, 29.21) -> D3.2, J_SERVO.1, J_RC_AUX1.1, C11.1
    via("5V_SW", 62.23, 26.00, 0.75, 0.35)
    tr("5V_SW", "F.Cu", 1.0, [pp("J_5V_EN", "2"), (62.23, 26.00)])
    tr("5V_SW", "B.Cu", 0.9, [(62.23, 26.00), (62.23, 18.80), (64.00, 18.80), pp("C11", "1")])
    tr("5V_SW", "F.Cu", 0.8, [(62.23, 26.00), (60.96, 26.00), pp("J_RC_AUX1", "1")])
    # Across F.Cu Y = 15.00 to J_SERVO.1 (33.02, 16.51) & D3.2 (49.00, 6.80)
    tr("5V_SW", "F.Cu", 0.8, [pp("J_RC_AUX1", "1"), (58.00, 16.51), (58.00, 15.00), (33.02, 15.00), pp("J_SERVO", "1")])
    via("5V_SW", 49.00, 15.00, 0.65, 0.3)
    tr("5V_SW", "B.Cu", 0.6, [(49.00, 15.00), (49.00, 8.20), pp("D3", "2")])

    # ── 7. ESP_5V (0.55 mm) — D3.1 (45.00, 6.80) -> C3.1, C9.1, U1.16 (54.61, 5.08)
    tr("ESP_5V", "B.Cu", 0.5, [pp("D3", "1"), (43.025, 6.80), pp("C3", "1"), pp("C9", "1")])
    tr("ESP_5V", "B.Cu", 0.55, [pp("D3", "1"), (45.00, 4.20), (53.73, 4.20), pp("U1", "16")])

    # ── 8. +3V3 (0.45 mm) — U1.14 (54.61, 10.16) -> C4, C10, J_I2C2.1, J_I2C1.1, U2.10, U3.10, J_SENS_L/R, R7/R8/R9
    tr("+3V3", "B.Cu", 0.45, [pp("U1", "14"), (51.15, 10.16), pp("C4", "1"), pp("C10", "1")])
    tr("+3V3", "F.Cu", 0.45, [pp("U1", "14"), (57.20, 10.16), (57.20, 5.08), pp("J_I2C2", "1")])
    tr("+3V3", "F.Cu", 0.45, [(57.20, 5.08), (57.20, 3.60), (33.02, 3.60), pp("J_I2C1", "1")])
    # Feed U2.10 (11.43, 22.86) and U3.10 (69.85, 22.86) + SENS_L/R
    via("+3V3", 31.20, 6.00, 0.6, 0.3)
    tr("+3V3", "F.Cu", 0.4, [pp("J_I2C1", "1"), (31.20, 6.00)])
    tr("+3V3", "B.Cu", 0.35, [(31.20, 6.00), (29.80, 6.00), pp("R8", "2")])
    tr("+3V3", "B.Cu", 0.35, [(29.80, 10.575), (28.60, 10.575), (28.60, 14.975), pp("R9", "2")])
    tr("+3V3", "F.Cu", 0.45, [(31.20, 6.00), (29.50, 6.00), (29.50, 26.80), (24.13, 26.80), pp("J_SENS_L", "1")])
    tr("+3V3", "F.Cu", 0.45, [(24.13, 26.80), (11.43, 26.80), pp("U2", "10")])
    tr("+3V3", "F.Cu", 0.45, [(69.85, 22.86), (69.85, 26.80), (80.01, 26.80), pp("J_SENS_R", "1")])
    via("+3V3", 31.00, 25.60, 0.6, 0.3)
    tr("+3V3", "B.Cu", 0.35, [(31.00, 25.60), pp("R7", "2")])
    tr("+3V3", "F.Cu", 0.45, [(29.50, 26.80), (31.00, 25.60), (69.85, 26.80)])

    # ── 9. I2C BUS (0.28 mm) — U1.4/5 -> J_I2C1, J_I2C2, R8/R9 ───────────
    tr("I2C_SDA", "B.Cu", 0.28, [pp("U1", "4"), (35.80, 12.70), (35.80, 10.16), pp("J_I2C1", "3")])
    tr("I2C_SDA", "B.Cu", 0.28, [pp("J_I2C1", "3"), (31.20, 10.16), pp("R8", "1")])
    tr("I2C_SDA", "F.Cu", 0.28, [pp("U1", "4"), (39.37, 10.80), (58.60, 10.80), (58.60, 10.16), pp("J_I2C2", "3")])
    tr("I2C_SCL", "B.Cu", 0.28, [pp("U1", "5"), (36.80, 15.24), (36.80, 12.70), pp("J_I2C1", "4")])
    tr("I2C_SCL", "B.Cu", 0.28, [pp("J_I2C1", "4"), (31.20, 12.70), pp("R9", "1")])
    tr("I2C_SCL", "F.Cu", 0.28, [pp("U1", "5"), (40.50, 14.00), (59.20, 14.00), (59.20, 12.70), pp("J_I2C2", "4")])

    # ── 10. VBAT_ADC (0.28 mm) — U1.9 (54.61, 22.86) -> R3.2, R4.1, C5.1 ─
    tr("VBAT_ADC", "B.Cu", 0.28, [pp("U1", "9"), (56.50, 22.86), (58.775, 21.80), pp("R3", "2")])
    tr("VBAT_ADC", "B.Cu", 0.28, [pp("R3", "2"), (58.775, 19.60), (57.225, 19.60), pp("R4", "1"), pp("C5", "1")])

    # ── 11. LEFT 4WD SIGNALS (U1 -> U2 via F.Cu open highway Y=6..9 mm!) ─
    tr("L_PWM", "F.Cu", 0.28, [pp("U1", "1"), (36.60, 5.08), (36.60, 1.50), (8.89, 1.50), pp("U2", "1")])
    tr("L_PWM", "F.Cu", 0.28, [pp("U2", "1"), (8.89, 7.60), (24.13, 7.60), pp("U2", "7")])
    via("L_PWM", 36.60, 6.825, 0.55, 0.28)
    tr("L_PWM", "B.Cu", 0.28, [(36.60, 6.825), pp("R5", "1")])

    tr("L_IN1", "F.Cu", 0.28, [pp("U1", "2"), (28.00, 7.62), (28.00, 3.00), (13.97, 3.00), pp("U2", "3")])
    tr("L_IN1", "F.Cu", 0.28, [pp("U2", "3"), (13.97, 6.80), (19.05, 6.80), pp("U2", "5")])

    tr("L_IN2", "F.Cu", 0.28, [pp("U1", "3"), (28.60, 10.16), (28.60, 3.60), (11.43, 3.60), pp("U2", "2")])
    tr("L_IN2", "F.Cu", 0.28, [pp("U2", "2"), (11.43, 8.60), (21.59, 8.60), pp("U2", "6")])

    # ── 12. RIGHT 4WD SIGNALS (U1 -> U3) ─────────────────────────────────
    tr("R_PWM", "F.Cu", 0.28, [pp("U1", "6"), (42.50, 17.78), (42.50, 20.60), (67.31, 20.60), (67.31, 5.08), pp("U3", "1")])
    tr("R_PWM", "F.Cu", 0.28, [pp("U3", "1"), (67.31, 7.60), (82.55, 7.60), pp("U3", "7")])
    via("R_PWM", 64.20, 6.825, 0.55, 0.28)
    tr("R_PWM", "B.Cu", 0.28, [(64.20, 6.825), pp("R6", "1")])
    tr("R_PWM", "F.Cu", 0.28, [(64.20, 6.825), (64.20, 5.08), pp("U3", "1")])

    tr("R_IN1", "F.Cu", 0.28, [pp("U1", "12"), (57.00, 15.24), (57.00, 1.50), (72.39, 1.50), pp("U3", "3")])
    tr("R_IN1", "F.Cu", 0.28, [pp("U3", "3"), (72.39, 6.80), (77.47, 6.80), pp("U3", "5")])

    tr("R_IN2", "F.Cu", 0.28, [pp("U1", "13"), (56.40, 12.70), (56.40, 2.20), (69.85, 2.20), pp("U3", "2")])
    tr("R_IN2", "F.Cu", 0.28, [pp("U3", "2"), (69.85, 8.60), (80.01, 8.60), pp("U3", "6")])

    # ── 13. TB_STBY (0.28 mm) — U2.4 <-> U3.4 <-> J_STBY.1 <-> R7.1 ──────
    tr("TB_STBY", "F.Cu", 0.28, [pp("U2", "4"), (16.51, 9.40), (65.00, 9.40), (74.93, 9.40), pp("U3", "4")])
    tr("TB_STBY", "B.Cu", 0.28, [pp("U2", "4"), (16.51, 27.60), (33.02, 27.60), pp("J_STBY", "1")])
    tr("TB_STBY", "B.Cu", 0.28, [pp("J_STBY", "1"), (29.425, 29.21), (29.425, 25.60), pp("R7", "1")])

    # ── 14. SENS_L / SENS_R / AUX1_RX / RC_SIG / SERVO_PWM ───────────────
    tr("SENS_L", "F.Cu", 0.28, [pp("U1", "10"), (51.00, 20.32), (51.00, 27.80), (29.21, 27.80), pp("J_SENS_L", "3")])
    tr("SENS_R", "F.Cu", 0.28, [pp("U1", "11"), (52.20, 17.78), (52.20, 24.00), (85.09, 24.00), pp("J_SENS_R", "3")])
    tr("AUX1_RX", "B.Cu", 0.28, [pp("U1", "7"), (41.20, 20.32), (41.20, 13.80), pp("R12", "1")])
    tr("RC_SIG", "B.Cu", 0.28, [pp("R12", "2"), (60.96, 13.80), pp("J_RC_AUX1", "3")])
    tr("SERVO_PWM", "F.Cu", 0.28, [pp("U1", "8"), (35.50, 22.86), (35.50, 21.59), pp("J_SERVO", "3")])

    # ── 15. MOTOR OUTPUTS (1.0 mm, B.Cu straight down from U2/U3!) ───────
    tr("M_FL1", "B.Cu", 1.0, [pp("U2", "12"), (16.51, 26.20), (10.16, 26.20), pp("J_M_FL", "1")])
    tr("M_FL2", "B.Cu", 1.0, [pp("U2", "13"), (19.05, 26.90), (12.70, 26.90), pp("J_M_FL", "2")])
    tr("M_RL2", "B.Cu", 1.0, [pp("U2", "14"), (21.59, 25.60), (16.51, 25.60), pp("J_M_RL", "1")])
    tr("M_RL1", "B.Cu", 1.0, [pp("U2", "15"), (24.13, 27.60), (19.05, 27.60), pp("J_M_RL", "2")])

    tr("M_FR1", "B.Cu", 1.0, [pp("U3", "12"), (74.93, 25.80), (67.31, 25.80), pp("J_M_FR", "1")])
    tr("M_FR2", "B.Cu", 1.0, [pp("U3", "13"), (77.47, 26.60), (69.85, 26.60), pp("J_M_FR", "2")])
    tr("M_RR2", "B.Cu", 1.0, [pp("U3", "14"), (80.01, 27.40), (73.66, 27.40), pp("J_M_RR", "1")])
    tr("M_RR1", "B.Cu", 1.0, [pp("U3", "15"), (82.55, 28.10), (76.20, 28.10), pp("J_M_RR", "2")])

    # ── Run deterministic 2-layer A* Manhattan router ────────────────────
    import sys
    sys.path.insert(0, str(OUT_DIR))
    from autoroute_v2 import route_board
    tracks, vias, failed = route_board(comps, BOARD_W, BOARD_H, pad_pos)
    # Direct GND bridges so the J_RC_AUX1.2 / R4.2 / C5.2 pocket ties solidly into main GND
    # (zero isolated copper islands on F.Cu or B.Cu).
    tracks.append(("GND", "B.Cu", 0.35, [pp("R4", "2"), (60.96, 19.60), pp("J_RC_AUX1", "2")]))
    tracks.append(("GND", "F.Cu", 0.35, [pp("J_RC_AUX1", "2"), (62.20, 20.20), (72.39, 20.20), pp("U3", "11")]))
    # Tie the C11.2 B.Cu GND pocket directly to the solid F.Cu GND plane.
    vias.append(("GND", 63.15, 16.00, 0.58, 0.30))
    if failed:
        print(f"WARNING: {len(failed)} failed connections!")

    nets = sorted({p.net for c in comps for p in c.pads if p.net})
    nets = [""] + nets
    return comps, tracks, vias, nets


def emit_outline() -> str:
    w, h, r = BOARD_W, BOARD_H, CORNER_R
    segs = [
        ((r, 0), (w - r, 0)), ((w, r), (w, h - r)),
        ((w - r, h), (r, h)), ((0, h - r), (0, r)),
    ]
    arcs = [
        ((w - r, 0), (w - r + r * 0.7071, r - r * 0.7071), (w, r)),
        ((w, h - r), (w - r + r * 0.7071, h - r + r * 0.7071), (w - r, h)),
        ((r, h), (r - r * 0.7071, h - r + r * 0.7071), (0, h - r)),
        ((0, r), (r - r * 0.7071, r - r * 0.7071), (r, 0)),
    ]
    out = []
    for i, (a, b) in enumerate(segs):
        out.append(f'  (gr_line (start {fmt(a[0])} {fmt(a[1])}) (end {fmt(b[0])} {fmt(b[1])}) (stroke (width 0.1) (type default)) (layer "Edge.Cuts") (uuid "{uid(f"el_{i}")}"))')
    for i, (a, m, b) in enumerate(arcs):
        out.append(f'  (gr_arc (start {fmt(a[0])} {fmt(a[1])}) (mid {fmt(m[0])} {fmt(m[1])}) (end {fmt(b[0])} {fmt(b[1])}) (stroke (width 0.1) (type default)) (layer "Edge.Cuts") (uuid "{uid(f"ea_{i}")}"))')
    return "\n".join(out)


def emit_footprint(c: CompDef, net_id: dict[str, int]) -> str:
    layer = "B.Cu" if c.side == "B" else "F.Cu"
    silk = "B.SilkS" if c.side == "B" else "F.SilkS"
    crtyd = "B.CrtYd" if c.side == "B" else "F.CrtYd"
    fab = "B.Fab" if c.side == "B" else "F.Fab"

    lines = [
        f'  (footprint "{c.fp_name}" (layer "{layer}")',
        f'    (uuid "{uid("fp_" + c.ref)}")',
        f'    (at {fmt(c.x)} {fmt(c.y)} {fmt(c.rot)})',
        f'    (attr {c.attr})',
        f'    (fp_text reference "{c.ref}" (at {fmt(c.ref_offset[0])} {fmt(c.ref_offset[1])} 0) (layer "{silk}") (hide {"no" if c.show_ref else "yes"}) (uuid "{uid("ref_" + c.ref)}") (effects (font (size {fmt(c.ref_size)} {fmt(c.ref_size)}) (thickness 0.11)){" (justify mirror)" if c.side == "B" else ""}))',
        f'    (fp_text value "{c.val}" (at 0 2.0 0) (layer "{fab}") (hide yes) (uuid "{uid("val_" + c.ref)}") (effects (font (size 0.6 0.6) (thickness 0.1))))',
    ]
    if c.silk_rect:
        x1, y1, x2, y2 = c.silk_rect
        lines.append(f'    (fp_rect (start {fmt(x1)} {fmt(y1)}) (end {fmt(x2)} {fmt(y2)}) (stroke (width 0.11) (type default)) (fill none) (layer "{silk}") (uuid "{uid("sr_" + c.ref)}"))')
    if c.silk_circle:
        lines.append(f'    (fp_circle (center 0 0) (end {fmt(c.silk_circle)} 0) (stroke (width 0.11) (type default)) (fill none) (layer "{silk}") (uuid "{uid("sc_" + c.ref)}"))')
    if c.pin1_dot:
        dx, dy = c.pin1_dot
        lines.append(f'    (fp_circle (center {fmt(dx)} {fmt(dy)}) (end {fmt(dx + 0.16)} {fmt(dy)}) (stroke (width 0.1) (type default)) (fill solid) (layer "{silk}") (uuid "{uid("p1_" + c.ref)}"))')
    if c.cathode_bar_x is not None:
        lines.append(f'    (fp_line (start {fmt(c.cathode_bar_x)} -1.1) (end {fmt(c.cathode_bar_x)} 1.1) (stroke (width 0.2) (type default)) (layer "{silk}") (uuid "{uid("cb_" + c.ref)}"))')
    for i, (txt, lx, ly, sz) in enumerate(c.extra_silk):
        lines.append(f'    (fp_text user "{txt}" (at {fmt(lx)} {fmt(ly)} 0) (layer "{silk}") (uuid "{uid(f"et_{c.ref}_{i}")}") (effects (font (size {fmt(sz)} {fmt(sz)}) (thickness 0.1)){" (justify mirror)" if c.side == "B" else ""}))')

    for i, p in enumerate(c.pads):
        nc = f' (net {net_id[p.net]} "{p.net}")' if p.net else ""
        dc = f' (drill {fmt(p.drill)})' if p.drill > 0 else ""
        rc = f' (roundrect_rratio {fmt(p.rratio)})' if p.shape == "roundrect" else ""
        lines.append(f'    (pad "{p.num}" {p.kind} {p.shape} (at {fmt(p.lx)} {fmt(p.ly)} {fmt(c.rot)}) (size {fmt(p.sx)} {fmt(p.sy)}){dc} (layers {p.layers}){rc}{nc} (uuid "{uid(f"pad_{c.ref}_{i}")}"))')

    model_map_ref = {
        "U1": "esp32_c3_supermini.step",
        "U2": "tb6612fng_module.step",
        "U3": "tb6612fng_module.step",
        "J_MP_OUTP": "mp1584en_buck.step",
        "C_BULK1": "cap_bulk_10mm.step",
        "C_BULK2": "cap_bulk_10mm.step",
        "J_BAT": "jbat_508.step",
        "J_5V_EN": "jumper_5v.step",
        "J_SW": "hdr_1x2.step", "J_M_FL": "hdr_1x2.step", "J_M_RL": "hdr_1x2.step",
        "J_M_FR": "hdr_1x2.step", "J_M_RR": "hdr_1x2.step", "J_STBY": "hdr_1x2.step",
        "J_SENS_L": "hdr_1x3.step", "J_SENS_R": "hdr_1x3.step", "J_SERVO": "hdr_1x3.step", "J_RC_AUX1": "hdr_1x3.step",
        "J_I2C1": "hdr_1x4.step", "J_I2C2": "hdr_1x4.step",
    }
    model_map_fp = {
        "Resistor_SMD:R_0603_1608Metric": "r0603.step",
        "Capacitor_SMD:C_0603_1608Metric": "c0603.step",
        "Capacitor_SMD:C_0805_2012Metric": "c0805.step",
        "LED_SMD:LED_0603_1608Metric": "led0603_red.step",
        "Package_TO_SOT_SMD:SOT-23": "sot23_ao3401a.step",
        "Diode_SMD:D_SMA": "sma_ss34.step",
    }
    mf = model_map_ref.get(c.ref) or model_map_fp.get(c.fp_name)
    if mf:
        if c.ref == "J_MP_OUTP":
            # mp1584en_buck.step was authored in board coords relative to J_MP_OUTP (rot=0, hanging at -Z).
            # Cancel B.Cu flip (X=180) and footprint rot=90 (Z=90) or attach neatly via U2 below.
            pass
        else:
            # KiCad already flips B.Cu footprints 180° around X onto the bottom surface (-Z).
            lines.append(f'    (model "${{KIPRJMOD}}/3dmodels/{mf}"\n      (offset (xyz 0 0 0))\n      (scale (xyz 1 1 1))\n      (rotate (xyz 0 0 0))\n    )')
    if c.ref == "U2":
        # Anchor mp1584en_buck.step on U2 (F.Cu, rot=0 at 8.89, 5.08) shifted -5.08 Y, -1.6 Z
        # so its board-frame coords land squarely inside the bottom MP1584EN / MINI-360 bay.
        lines.append('    (model "${KIPRJMOD}/3dmodels/mp1584en_buck.step"\n      (offset (xyz 0 -5.08 -1.6))\n      (scale (xyz 1 1 1))\n      (rotate (xyz 0 0 0))\n    )')

    lines.append("  )")
    return "\n".join(lines)


def emit_board_silk() -> str:
    items = [
        ("SUMO V2", 33.0, 1.8, 0.82, 0.14, "F.SilkS", False),
        ("94x36mm", 61.2, 1.8, 0.82, 0.14, "F.SilkS", False),
        ("FL", 11.4, 34.3, 0.65, 0.11, "F.SilkS", False),
        ("RL", 17.8, 34.3, 0.65, 0.11, "F.SilkS", False),
        ("SL", 26.7, 34.3, 0.65, 0.11, "F.SilkS", False),
        ("ST", 34.3, 34.3, 0.65, 0.11, "F.SilkS", False),
        ("SW", 54.6, 34.3, 0.65, 0.11, "F.SilkS", False),
        ("5V!", 60.9, 34.3, 0.65, 0.11, "F.SilkS", False),
        ("FR", 68.6, 34.3, 0.65, 0.11, "F.SilkS", False),
        ("RR", 74.9, 34.3, 0.65, 0.11, "F.SilkS", False),
        ("SR", 82.6, 34.3, 0.65, 0.11, "F.SilkS", False),
        ("MP1584EN / MINI-360", 17.78, 13.97, 0.68, 0.12, "B.SilkS", True),
        ("5V OUT <- IN VBAT", 17.78, 15.60, 0.58, 0.10, "B.SilkS", True),
        ("SMD BOTTOM - JLCPCB ECON", 47.0, 34.5, 0.72, 0.12, "B.SilkS", True),
    ]
    out = []
    for i, (t, x, y, sz, th, ly, mir) in enumerate(items):
        out.append(f'  (gr_text "{t}" (at {fmt(x)} {fmt(y)} 0) (layer "{ly}") (uuid "{uid(f"bt_{i}")}") (effects (font (size {fmt(sz)} {fmt(sz)}) (thickness {fmt(th)})){" (justify mirror)" if mir else ""}))')
    out.append(f'  (gr_rect (start 6.8 6.8) (end 28.8 21.2) (stroke (width 0.12) (type dash)) (fill none) (layer "B.SilkS") (uuid "{uid("buck_box_v2")}"))')
    return "\n".join(out)


def emit_zones(gnd_id: int) -> str:
    w, h, o = BOARD_W - 0.4, BOARD_H - 0.4, 0.4
    out = []
    for ly in ("F.Cu", "B.Cu"):
        out.append(f"""  (zone (net {gnd_id}) (net_name "GND") (layer "{ly}") (uuid "{uid("zone_gnd_" + ly)}")
    (hatch edge 0.5)
    (connect_pads (clearance 0.18))
    (min_thickness 0.16)
    (filled_areas_thickness no)
    (fill yes (thermal_gap 0.24) (thermal_bridge_width 0.35))
    (polygon (pts (xy {fmt(o)} {fmt(o)}) (xy {fmt(w)} {fmt(o)}) (xy {fmt(w)} {fmt(h)}) (xy {fmt(o)} {fmt(h)})))
  )""")
    return "\n".join(out)


def write_exports(comps, tracks, vias, nets) -> Path:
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
            seg_lines.append(f'  (segment (start {fmt(a[0])} {fmt(a[1])}) (end {fmt(b[0])} {fmt(b[1])}) (width {fmt(width)}) (layer "{layer}") (net {nid}) (uuid "{uid(f"s_{si}")}"))')
            si += 1
    via_lines = [
        f'  (via (at {fmt(vx)} {fmt(vy)}) (size {fmt(vsz)}) (drill {fmt(vdr)}) (layers "F.Cu" "B.Cu") (net {net_id[net]}) (uuid "{uid(f"v_{i}")}"))'
        for i, (net, vx, vy, vsz, vdr) in enumerate(vias)
    ]

    pcb_txt = f"""(kicad_pcb (version 20240108) (generator "sumo_v2_compact_gen") (generator_version "8.0")
  (general (thickness 1.6) (legacy_teardrops no))
  (paper "A4")
  (title_block
    (title "SUMO V2 COMPACT (94x36mm) - Double-Sided Mini-Sumo Carrier")
    (date "2026-12-21")
    (rev "2.0")
    (comment 1 "Double-sided: Modules TOP / 2-Buck (MP1584+Mini360) + Caps + 28 Basic SMDs BOTTOM")
    (comment 2 "No blue LM2596; Mark 8.4 width bar form factor (-46.8% area vs V1)")
  )
  (layers
    (0 "F.Cu" signal) (31 "B.Cu" signal)
    (32 "B.Adhes" user "B.Adhesive") (33 "F.Adhes" user "F.Adhesive")
    (34 "B.Paste" user) (35 "F.Paste" user)
    (36 "B.SilkS" user "B.Silkscreen") (37 "F.SilkS" user "F.Silkscreen")
    (38 "B.Mask" user) (39 "F.Mask" user)
    (40 "Dwgs.User" user "User.Drawings") (41 "Cmts.User" user "User.Comments")
    (42 "Eco1.User" user "User.Eco1") (43 "Eco2.User" user "User.Eco2")
    (44 "Edge.Cuts" user) (45 "Margin" user)
    (46 "B.CrtYd" user "B.Courtyard") (47 "F.CrtYd" user "F.Courtyard")
    (48 "B.Fab" user) (49 "F.Fab" user)
  )
  (setup
    (pad_to_mask_clearance 0)
    (pcbplotparams (layerselection 0x00010fc_ffffffff) (outputdirectory "gerbers/") (usegerberattributes yes) (creategerberjobfile yes))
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
    pcb_path = OUT_DIR / "sumo_v2_compact.kicad_pcb"
    pcb_path.write_text(pcb_txt, encoding="utf-8")

    pro = {
        "board": {
            "design_settings": {
                "rules": {
                    "min_clearance": 0.18, "min_copper_edge_clearance": 0.3,
                    "min_hole_clearance": 0.22, "min_hole_to_hole": 0.22,
                    "min_track_width": 0.18, "min_via_annular_width": 0.13,
                    "min_via_diameter": 0.50, "min_text_height": 0.55, "min_text_thickness": 0.08,
                    "min_resolved_spokes": 1,
                }
            }
        },
        "meta": {"filename": "sumo_v2_compact.kicad_pro", "version": 1},
    }
    (OUT_DIR / "sumo_v2_compact.kicad_pro").write_text(json.dumps(pro, indent=2), encoding="utf-8")

    # JLCPCB BOM (grouped by LCSC Basic code)
    groups: dict[tuple[str, str, str], list[str]] = {}
    for c in comps:
        if c.exclude_bom or c.attr != "smd":
            continue
        groups.setdefault((c.val, c.jlcpcb_fp, c.lcsc), []).append(c.ref)
    with (OUT_DIR / "jlcpcb_bom.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #", "Class"])
        for (val, fp, lcsc), refs in sorted(groups.items(), key=lambda x: x[0][2]):
            w.writerow([val, ",".join(refs), fp, lcsc, "Basic"])

    # JLCPCB CPL (Bottom layer SMT assembly!)
    with (OUT_DIR / "jlcpcb_cpl.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        for c in comps:
            if c.exclude_bom or c.attr != "smd":
                continue
            w.writerow([c.ref, f"{c.x:.2f}mm", f"{BOARD_H - c.y:.2f}mm", "Bottom" if c.side == "B" else "Top", f"{c.rot % 360:.0f}"])

    # Hand-soldering checklist BOM
    with (OUT_DIR / "bom_soldar_a_mano.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Ref", "Componente", "Cara", "Notas"])
        for c in comps:
            if c.attr == "through_hole":
                w.writerow([c.ref, c.val, "Bottom" if c.side == "B" else "Top", "THT 2.54mm / soldar a mano"])

    print(f"Wrote {pcb_path.name} ({BOARD_W}x{BOARD_H}mm = {BOARD_W*BOARD_H:.0f}mm^2) | {len(comps)} comps | {si} segs | {len(vias)} vias | {len(nets)-1} nets")
    return pcb_path


if __name__ == "__main__":
    write_exports(*build_design())
