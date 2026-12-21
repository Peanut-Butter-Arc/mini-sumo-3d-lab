#!/usr/bin/env python3
"""
Mini-Sumo V3 — 2WD Limpio (Ultralight Inclined Wedge + Double-Sided PCB V2 94x36, NO Arms/Servo)
- Envelope: 97.00 mm (W) x 99.66 mm (L) x ~58 mm (H)  [<= 100 x 100 mm!]
- Simplest, lightest, lowest-CG 2WD design using `pcb_v2` (94 x 36 mm).
- No servo, no gears, no moving arms -> maximum budget for chassis/wheel tungsten/M6 ballast!
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

_COMMON = str(Path(__file__).resolve().parent.parent / "cad_common")
if _COMMON not in sys.path:
    sys.path.insert(0, _COMMON)
_V2_DIR = str(Path(__file__).resolve().parent.parent / "cad_v2_2wd")
if _V2_DIR not in sys.path:
    sys.path.insert(0, _V2_DIR)

import sumo_2wd_minisumo_v2 as v2
from sumo_hardware_3d import build_steel_blade_and_screws
from sumo_v2_hardware import (
    PCB2_HOLE_DX,
    PCB2_HOLE_DY,
    PCB2_T,
    audit_interferences,
    build_populated_pcb_v2_parts,
    render_assembly_views,
)

from build123d import (
    Box,
    BuildLine,
    BuildPart,
    BuildSketch,
    Circle,
    Color,
    Compound,
    Cylinder,
    Locations,
    Mode,
    Plane,
    Polyline,
    Rectangle,
    Rot,
    Solid,
    export_step,
    export_stl,
    extrude,
    make_face,
)

OUT_DIR = Path(__file__).resolve().parent

WALL_T = 2.0
INNER_WALL_T = 1.8
BASE_BOT_Z = 3.5
BASE_TOP_Z = 5.0
Y_REAR_AXLE = 20.5
Z_AXLE = 20.0
X_INNER_BAY = 8.9
X_MOTOR_IN = X_INNER_BAY + INNER_WALL_T
X_MOTOR_OUT = X_MOTOR_IN + 18.8
X_CHASSIS_OUT = X_MOTOR_OUT + WALL_T
Y_FRONT_BULK_IN = 79.3
Y_FRONT_BULK_OUT = Y_FRONT_BULK_IN + WALL_T  # 81.3
X_WHEEL_OUT = 48.5

Y_BLADE_TOP = 86.0
Z_BLADE_TOP = 8.8
Y_BLADE_TIP = 97.2
Z_BLADE_LIP_BOT = 0.9
Z_BLADE_LIP_TOP = 1.7
Y_STEEL_TIP = 99.6
Z_STEEL_TIP = Z_BLADE_TOP + (Y_STEEL_TIP - Y_BLADE_TOP) * ((Z_BLADE_LIP_TOP - Z_BLADE_TOP) / (Y_BLADE_TIP - Y_BLADE_TOP))
BLADE_SCREW_XS = (-32.0, 0.0, 32.0)
BLADE_SCREW_Y = 91.8
BLADE_T = 0.8

TILT_DEG = 20.0
TILT_RAD = math.radians(TILT_DEG)
COS_T, SIN_T = math.cos(TILT_RAD), math.sin(TILT_RAD)
PCB_C_Y = 48.0
PCB_C_Z = 44.5
PCB_PLANE = Plane(origin=(0.0, PCB_C_Y, PCB_C_Z), x_dir=(1.0, 0.0, 0.0), z_dir=(0.0, SIN_T, COS_T))


def build_chassis_limpio() -> Solid:
    with BuildPart() as bp:
        # 1. Baseplate
        with Locations((0.0, Y_FRONT_BULK_OUT / 2.0, (BASE_BOT_Z + BASE_TOP_Z) / 2.0)):
            Box(X_CHASSIS_OUT * 2.0, Y_FRONT_BULK_OUT, BASE_TOP_Z - BASE_BOT_Z)

        # 2. Angled -6° motor cradles
        for side in (-1, 1):
            xm = side * ((X_MOTOR_IN + X_MOTOR_OUT) / 2.0)
            yz_p = Plane(origin=(xm - 9.4, 0.0, 0.0), x_dir=(0, 1, 0), z_dir=(1, 0, 0))
            with BuildSketch(yz_p):
                with BuildLine():
                    Polyline((7.89, BASE_TOP_Z), (45.68, BASE_TOP_Z), (45.68, 6.00), (7.89, 9.97), close=True)
                make_face()
            extrude(amount=18.8)

        # 3. Sleek continuous wedge walls trimmed along PCB_PLANE
        tall_h = 62.0
        for side in (-1, 1):
            with Locations((side * (X_MOTOR_OUT + WALL_T / 2.0), Y_FRONT_BULK_OUT / 2.0, BASE_TOP_Z + tall_h / 2.0)):
                Box(WALL_T, Y_FRONT_BULK_OUT, tall_h)
            with Locations((side * (X_INNER_BAY + INNER_WALL_T / 2.0), Y_FRONT_BULK_OUT / 2.0, BASE_TOP_Z + tall_h / 2.0)):
                Box(INNER_WALL_T, Y_FRONT_BULK_OUT, tall_h)

        with Locations((0.0, 1.5, BASE_TOP_Z + tall_h / 2.0)):
            Box(X_CHASSIS_OUT * 2.0, 3.0, tall_h)
        with Locations((0.0, (Y_FRONT_BULK_IN + Y_FRONT_BULK_OUT) / 2.0, BASE_TOP_Z + tall_h / 2.0)):
            Box(X_CHASSIS_OUT * 2.0, WALL_T, tall_h)

        # 4. Cantilevered M3 PCB V2 standoff brackets (87 x 29 mm) + armored front cheek armor
        for sx in (-PCB2_HOLE_DX, PCB2_HOLE_DX):
            side = 1 if sx > 0 else -1
            for sy in (-PCB2_HOLE_DY, PCB2_HOLE_DY):
                y_w = PCB_C_Y + sy * COS_T
                z_w = PCB_C_Z - sy * SIN_T
                arm_z_bot = max(z_w - 7.0, 42.5)
                arm_h = z_w - arm_z_bot + 5.0
                arm_x_in = X_MOTOR_OUT - 0.5
                arm_x_out = abs(sx) + 3.5
                with Locations((side * (arm_x_in + arm_x_out) / 2.0, y_w, arm_z_bot + arm_h / 2.0)):
                    Box(arm_x_out - arm_x_in, 7.6, arm_h)
                if y_w < 38.0:
                    with Locations((side * (X_MOTOR_OUT + WALL_T / 2.0), y_w, (40.0 + z_w) / 2.0)):
                        Box(WALL_T + 1.0, 7.6, z_w - 40.0 + 3.0)

        # Low armored side cheeks in front of rear wheels (Y = 43..81.3)
        for side in (-1, 1):
            with Locations((side * (X_CHASSIS_OUT + 4.5), 62.15, 19.0)):
                Box(9.0, 38.3, 30.0)
            x0 = X_CHASSIS_OUT if side == 1 else -(X_CHASSIS_OUT + 9.0)
            cp = Plane(origin=(x0, 0.0, 0.0), x_dir=(0, 1, 0), z_dir=(1, 0, 0))
            with BuildSketch(cp):
                with BuildLine():
                    Polyline((43.0, 3.0), (54.0, 3.0), (43.0, 22.0), close=True)
                make_face()
            extrude(amount=9.5, mode=Mode.SUBTRACT)

        # Slice top ENTIRE body flush to PCB_PLANE (clean wedge!)
        with BuildSketch(PCB_PLANE):
            Rectangle(width=120.0, height=130.0)
        extrude(amount=45.0, mode=Mode.SUBTRACT)

        # Trim rear wall neat below Z=44
        with Locations((0.0, 1.5, 56.0)):
            Box(X_CHASSIS_OUT * 2.0 + 4.0, 4.0, 24.0, mode=Mode.SUBTRACT)

        # Coaxial M3 PCB V2 holes
        for sx in (-PCB2_HOLE_DX, PCB2_HOLE_DX):
            for sy in (-PCB2_HOLE_DY, PCB2_HOLE_DY):
                with BuildSketch(PCB_PLANE):
                    with Locations((sx, sy)):
                        Circle(radius=1.6)
                extrude(amount=-9.0, mode=Mode.SUBTRACT)

        # Rear axle & M3 TT screw bores
        for side in (-1, 1):
            wx = side * (X_MOTOR_OUT + WALL_T / 2.0)
            with Locations((wx, Y_REAR_AXLE, Z_AXLE)):
                with Locations(Rot(0, 90, 0)):
                    Cylinder(radius=5.0, height=WALL_T + 2.0, mode=Mode.SUBTRACT)
            for hy, hz in ((31.0, 18.9), (41.0, 17.8)):
                with Locations((wx, hy, hz)):
                    with Locations(Rot(0, 90, 0)):
                        Cylinder(radius=1.6, height=WALL_T + 2.0, mode=Mode.SUBTRACT)

        # Floor sensor cutouts
        for sx in (-5.5, 5.5):
            with Locations((sx, 72.0, (BASE_BOT_Z + BASE_TOP_Z) / 2.0)):
                Box(6.0, 5.5, 4.0, mode=Mode.SUBTRACT)

        # Front blade M3 holes
        for bx in (-20.0, 0.0, 20.0):
            with Locations((bx, (Y_FRONT_BULK_IN + Y_FRONT_BULK_OUT) / 2.0, 12.0)):
                with Locations(Rot(90, 0, 0)):
                    Cylinder(radius=1.6, height=WALL_T + 2.0, mode=Mode.SUBTRACT)

    p = bp.part
    p.label = "chassis_2wd_v3_limpio"
    p.color = Color("#38BDF8")
    return p


def build_assembly(export_files: bool = False):
    chassis = build_chassis_limpio()
    steel_blade, blade_screws, hole_specs = build_steel_blade_and_screws(
        width=2.0 * X_WHEEL_OUT,
        y_top=Y_BLADE_TOP, z_top=Z_BLADE_TOP,
        y_tip_plastic=Y_BLADE_TIP, z_tip_plastic=Z_BLADE_LIP_TOP,
        y_steel_tip=Y_STEEL_TIP, z_steel_tip=Z_STEEL_TIP,
        screw_xs=BLADE_SCREW_XS, screw_y=BLADE_SCREW_Y,
        blade_t=BLADE_T, screw_shank_len=3.9,
    )
    blade = v2.build_front_blade_v2(hole_specs=hole_specs)
    blade.label = "front_blade_v3_limpio"

    x_m = (X_MOTOR_IN + X_MOTOR_OUT) / 2.0
    m_rl = v2.build_tt_motor_pitched(-x_m, -1); m_rl.label = "tt_motor_rl"
    m_rr = v2.build_tt_motor_pitched(x_m, 1);   m_rr.label = "tt_motor_rr"
    r_rl, t_rl = v2.build_silicone_wheel_pair(-1, "rl")
    r_rr, t_rr = v2.build_silicone_wheel_pair(1, "rr")
    lipo = v2.build_lipo_battery(); lipo.label = "lipo_2s"
    pcb_parts = build_populated_pcb_v2_parts(PCB_PLANE, PCB2_T, caps_horizontal=True)

    solids = [chassis, blade, steel_blade, *blade_screws, m_rl, m_rr, r_rl, r_rr, t_rl, t_rr, lipo, *pcb_parts]
    assy = Compound(label="sumo_2wd_v3_limpio", children=solids)

    if export_files:
        export_stl(chassis, str(OUT_DIR / "print_chassis_2wd_v3_limpio.stl"))
        export_stl(blade, str(OUT_DIR / "print_front_blade_v3_limpio.stl"))
    return assy, {
        "pcb": pcb_parts[0], "mp1584": pcb_parts[10], "cbulk": pcb_parts[14],
        "m_rl": m_rl, "m_rr": m_rr, "lipo": lipo, "t_rl": t_rl, "t_rr": t_rr,
    }


result, _meta = build_assembly(export_files=False)


def main() -> None:
    assy, sm = build_assembly(export_files=True)
    bb = assy.bounding_box()
    print(f"[2WD V3 LIMPIO] X={bb.min.X:.2f}..{bb.max.X:.2f} ({bb.size.X:.2f}mm) | Y={bb.min.Y:.2f}..{bb.max.Y:.2f} ({bb.size.Y:.2f}mm) | Z={bb.min.Z:.2f}..{bb.max.Z:.2f} ({bb.size.Z:.2f}mm)")
    export_step(assy, str(OUT_DIR / "sumo_2wd_v3_limpio.step"))
    hits = audit_interferences([
        ("pcb", sm["pcb"], "m_rl", sm["m_rl"]),
        ("pcb", sm["pcb"], "m_rr", sm["m_rr"]),
        ("pcb", sm["pcb"], "lipo", sm["lipo"]),
        ("mp1584", sm["mp1584"], "m_rl", sm["m_rl"]),
        ("cbulk", sm["cbulk"], "m_rr", sm["m_rr"]),
        ("cbulk", sm["cbulk"], "t_rr", sm["t_rr"]),
    ], tol_mm3=0.5)
    print(f"[2WD V3 LIMPIO INTERFERENCE AUDIT] {len(hits)} hits:")
    for a, b, v in hits:
        print(f"  HIT: {a} <-> {b} = {v:.2f} mm^3")
    render_assembly_views(assy.children, OUT_DIR / "views_limpio.png",
                          f"Mini-Sumo V3 2WD Limpio ({bb.size.X:.1f} x {bb.size.Y:.1f} x {bb.size.Z:.1f} mm)")
    print("[2WD V3 LIMPIO] Complete!")


if __name__ == "__main__":
    main()
