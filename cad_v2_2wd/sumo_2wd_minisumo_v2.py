#!/usr/bin/env python3
"""
Parametric 2WD Rear-Drive Mini-Sumo V2 (PRO INCLINED WEDGE SILHOUETTE)
- Competition envelope: 97.0 mm (W) x 98.5 mm (L) x ~58.0 mm (H)  [<= 100 x 100 mm!]
- Classic competitive 22.0° inclined body, sloped side armor fairings & 22.0° inclined PCB deck.
- 2x rear Yellow TT gearmotors pitched -6.0° nose-down (tucked low inside front wedge!)
  while keeping 2x extra-wide Ø40.0 x 16.0 mm weighted rear wheels 100% vertical on Z=0.0.
- Full-width 97.0 mm aggressive front sumo blade ("cuchilla") w/ 0.5 mm razor lip,
  2x integrated front skid runners (Z=0.0), 3x M3 steel-edge holes, 2x VL53L0X ports,
  and angled upper nose cowl bridging cleanly into the 22° inclined body.
- Exact compatibility with Phase 1 `sumo_4wd_v1` PCB (86.0 x 74.0 x 1.6 mm, 77 x 65 mm M3 holes).
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

_COMMON_DIR = str(Path(__file__).resolve().parent.parent / "cad_common")
if _COMMON_DIR not in sys.path:
    sys.path.insert(0, _COMMON_DIR)
from sumo_hardware_3d import build_populated_pcb_parts, build_steel_blade_and_screws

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
    RectangleRounded,
    RegularPolygon,
    Rot,
    Solid,
    export_stl,
    extrude,
    make_face,
)

# ── PARAMETRIC DIMENSIONS (mm) ───────────────────────────────────────────
WALL_T = 2.0
INNER_WALL_T = 1.8
BASE_BOT_Z = 3.5
BASE_TOP_Z = 5.0

# Inclined wedge angle (classic competitive Mini-Sumo silhouette)
TILT_DEG = 22.0
TILT_RAD = math.radians(TILT_DEG)
COS_T = math.cos(TILT_RAD)
SIN_T = math.sin(TILT_RAD)

# TT motor nose-down pitch around axle axis (tucks front motor cans low under wedge!)
MOTOR_PITCH_DEG = 6.0
MP_RAD = math.radians(MOTOR_PITCH_DEG)
COS_M = math.cos(MP_RAD)
SIN_M = math.sin(MP_RAD)

# TT gearmotor body dimensions
TT_GB_X = 18.8
TT_GB_Y = 38.0
TT_GB_Z = 22.5
TT_CAN_D = 18.0
TT_CAN_L = 28.0
TT_CAP_D = 15.0
TT_CAP_L = 3.5
TT_SHAFT_D = 5.3
TT_SHAFT_FLAT = 3.5
TT_SHAFT_LEN = 9.0

# Rear Axle & Chassis Widths
Y_REAR_AXLE = 20.5
Z_AXLE = 20.0
X_INNER_BAY = 8.9                             # 17.8 mm central bay for 16 mm 2S LiPo
X_MOTOR_IN = X_INNER_BAY + INNER_WALL_T       # 10.7
X_MOTOR_OUT = X_MOTOR_IN + TT_GB_X            # 29.5
X_CHASSIS_OUT = X_MOTOR_OUT + WALL_T          # 31.5
Y_FRONT_BULK_IN = 79.3
Y_FRONT_BULK_OUT = Y_FRONT_BULK_IN + WALL_T   # 81.3

# Extra-wide weighted rear wheels (100% vertical!)
WHEEL_D = 40.0
WHEEL_W = 16.0
X_WHEEL_IN = X_CHASSIS_OUT + 1.0              # 32.5
X_WHEEL_OUT = X_WHEEL_IN + WHEEL_W            # 48.5 -> total width = 97.0 mm!
NUT_AF = 10.2
NUT_DEPTH = 6.0
NUT_BCD = 26.0

# Front Blade / Wedge ("cuchilla" + bolted stainless steel scraper edge)
Y_BLADE_TOP = 86.0
Z_BLADE_TOP = 8.8
Y_BLADE_TIP = 97.2                            # plastic wedge ends at 97.2 mm
Z_BLADE_LIP_BOT = 0.9
Z_BLADE_LIP_TOP = 1.7
Y_STEEL_TIP = 99.6                            # total robot length = 99.6 mm <= 100.0 mm!
Z_STEEL_TIP = Z_BLADE_TOP + (Y_STEEL_TIP - Y_BLADE_TOP) * ((Z_BLADE_LIP_TOP - Z_BLADE_TOP) / (Y_BLADE_TIP - Y_BLADE_TOP))
BLADE_SCREW_XS = (-32.0, 0.0, 32.0)
BLADE_SCREW_Y = 91.8
BLADE_T = 0.8

# 2S LiPo Battery (16 x 54 x 30 mm)
LIPO_X = 16.0
LIPO_Y = 54.0
LIPO_Z = 30.0
LIPO_Y_BACK = 3.0                             # Y = 3.0 .. 57.0, Z = 5.0 .. 35.0

# Phase 1 PCB (`sumo_4wd_v1`: 86.0 x 74.0 x 1.6 mm, holes 77 x 65 mm)
PCB_W = 86.0
PCB_L = 74.0
PCB_T = 1.6
PCB_R = 2.5
PCB_HOLE_DX = 77.0 / 2.0                      # 38.5
PCB_HOLE_DY = 65.0 / 2.0                      # 32.5

# Anchor PCB front-bottom edge at (Y = 78.0, Z = 28.5) tilted +22° back-upward
PCB_FRONT_Y = 78.0
PCB_FRONT_Z = 28.5
PCB_C_Y = PCB_FRONT_Y - (PCB_L / 2.0) * COS_T   # 43.694
PCB_C_Z = PCB_FRONT_Z + (PCB_L / 2.0) * SIN_T   # 42.360

# Inclined PCB plane: +y_local goes forward-down, +z_local goes perpendicular UP-forward
PCB_PLANE = Plane(
    origin=(0.0, PCB_C_Y, PCB_C_Z),
    x_dir=(1.0, 0.0, 0.0),
    z_dir=(0.0, SIN_T, COS_T),
)


def z_pcb_bot(y: float) -> float:
    return PCB_FRONT_Z + (PCB_FRONT_Y - y) * math.tan(TILT_RAD)


# Envelope & clearance assertions
assert 2.0 * X_WHEEL_OUT <= 100.0, f"Width {2.0 * X_WHEEL_OUT} > 100 mm!"
assert Y_STEEL_TIP <= 100.0, f"Length {Y_STEEL_TIP} > 100 mm!"
assert z_pcb_bot(Y_REAR_AXLE) - WHEEL_D >= 10.0, "Rear wheel too close to inclined PCB!"
assert z_pcb_bot(LIPO_Y_BACK + LIPO_Y) - (BASE_TOP_Z + LIPO_Z) >= 1.5, "LiPo too close to inclined PCB!"


def build_tt_motor_pitched(x_center: float, side: int) -> Solid:
    """Horizontal TT motor pitched -6.0° nose-down about rear axle; shaft stays level along ±X."""
    motor_plane = Plane(
        origin=(x_center, Y_REAR_AXLE, Z_AXLE),
        x_dir=(1.0, 0.0, 0.0),
        z_dir=(0.0, SIN_M, COS_M),
    )
    with BuildPart() as bp:
        # Pitched gearbox: y_local in [-11.5, +26.5], z_local in [-11.25, +11.25]
        with BuildSketch(motor_plane.offset(-TT_GB_Z / 2.0)):
            with Locations((0.0, 7.5)):  # center of [-11.5, +26.5]
                Rectangle(width=TT_GB_X, height=TT_GB_Y)
        extrude(amount=TT_GB_Z)

        # Cylindrical DC motor can pointing along motor_plane.y_dir (nose-down -6°)
        y_dir = (0.0, COS_M, -SIN_M)
        can_origin = (
            x_center,
            Y_REAR_AXLE + 26.5 * COS_M,
            Z_AXLE - 26.5 * SIN_M,
        )
        can_plane = Plane(origin=can_origin, x_dir=(1.0, 0.0, 0.0), z_dir=y_dir)
        with BuildSketch(can_plane):
            Circle(radius=TT_CAN_D / 2.0)
        extrude(amount=TT_CAN_L)

        # Rear plastic end-cap
        cap_origin = (
            x_center,
            Y_REAR_AXLE + (26.5 + TT_CAN_L) * COS_M,
            Z_AXLE - (26.5 + TT_CAN_L) * SIN_M,
        )
        cap_plane = Plane(origin=cap_origin, x_dir=(1.0, 0.0, 0.0), z_dir=y_dir)
        with BuildSketch(cap_plane):
            Circle(radius=TT_CAP_D / 2.0)
        extrude(amount=TT_CAP_L)

        # Level outward double-flat output shaft centered at (Y_REAR_AXLE, Z_AXLE)
        x_face = x_center + side * (TT_GB_X / 2.0)
        shaft_plane = Plane(
            origin=(x_face, Y_REAR_AXLE, Z_AXLE),
            x_dir=(0.0, 1.0, 0.0),
            z_dir=(side, 0.0, 0.0),
        )
        with BuildSketch(shaft_plane):
            Circle(radius=TT_SHAFT_D / 2.0)
            Rectangle(width=TT_SHAFT_D * 2.0, height=TT_SHAFT_FLAT, mode=Mode.INTERSECT)
        extrude(amount=TT_SHAFT_LEN)

    part = bp.part
    part.color = Color("#F5C400")
    return part


def build_wide_wheel(side: int, socket_clearance: float = 0.0) -> Solid:
    """Extra-wide Ø40.0 x 16.0 mm weighted rear sumo wheel w/ 3x O-ring grooves & 6x M6 nut pockets."""
    x_in = side * X_WHEEL_IN
    plane_in = Plane(origin=(x_in, Y_REAR_AXLE, Z_AXLE), x_dir=(0, 1, 0), z_dir=(side, 0, 0))
    plane_out = Plane(origin=(side * X_WHEEL_OUT, Y_REAR_AXLE, Z_AXLE), x_dir=(0, 1, 0), z_dir=(side, 0, 0))

    with BuildPart() as bp:
        with BuildSketch(plane_in):
            Circle(radius=WHEEL_D / 2.0)
        extrude(amount=WHEEL_W)

        for offset_x in (3.2, 8.0, 12.8):
            g_plane = Plane(
                origin=(side * (X_WHEEL_IN + offset_x - 1.1), Y_REAR_AXLE, Z_AXLE),
                x_dir=(0, 1, 0),
                z_dir=(side, 0, 0),
            )
            with BuildSketch(g_plane):
                Circle(radius=WHEEL_D / 2.0 + 0.5)
                Circle(radius=WHEEL_D / 2.0 - 1.5, mode=Mode.SUBTRACT)
            extrude(amount=2.2, mode=Mode.SUBTRACT)

        with BuildSketch(plane_out):
            Circle(radius=6.0)
        extrude(amount=-2.0, mode=Mode.SUBTRACT)

        hex_r = NUT_AF / math.sqrt(3.0)
        for i in range(6):
            ang = math.radians(i * 60.0)
            dy = (NUT_BCD / 2.0) * math.cos(ang)
            dz = (NUT_BCD / 2.0) * math.sin(ang)
            with BuildSketch(plane_out):
                with Locations((dy, dz)):
                    RegularPolygon(radius=hex_r, side_count=6, rotation=i * 60.0)
            extrude(amount=-NUT_DEPTH, mode=Mode.SUBTRACT)

        shaft_engage = (X_MOTOR_OUT + TT_SHAFT_LEN) - X_WHEEL_IN
        with BuildSketch(plane_in):
            Circle(radius=TT_SHAFT_D / 2.0 + socket_clearance)
            Rectangle(
                width=(TT_SHAFT_D + 2.0 * socket_clearance) * 2.0,
                height=TT_SHAFT_FLAT + 2.0 * socket_clearance,
                mode=Mode.INTERSECT,
            )
        extrude(amount=shaft_engage + (0.3 if socket_clearance > 0 else 0.0), mode=Mode.SUBTRACT)

        with BuildSketch(plane_out):
            Circle(radius=1.4)
        extrude(amount=-WHEEL_W, mode=Mode.SUBTRACT)

    part = bp.part
    part.color = Color("#22252A")
    return part


def build_silicone_wheel_pair(side: int, label_suffix: str) -> tuple[Solid, Solid]:
    """2-piece wide cast-silicone wheel (toothed weighted rim + teal #00A896 Ø40 x 16 mm tire)."""
    rim_core_r = 16.8
    tooth_r_out = 17.6
    tooth_w = 2.6
    root_r_in = 15.6
    center_groove_w = 3.2
    center_groove_r_in = 15.8
    m5_af = 8.2
    m5_depth = 5.0
    m5_bcd = 19.6
    num_teeth = 12

    plane_in = Plane(origin=(side * X_WHEEL_IN, Y_REAR_AXLE, Z_AXLE), x_dir=(0, 1, 0), z_dir=(side, 0, 0))
    plane_out = Plane(origin=(side * X_WHEEL_OUT, Y_REAR_AXLE, Z_AXLE), x_dir=(0, 1, 0), z_dir=(side, 0, 0))

    with BuildPart() as bp_rim:
        with BuildSketch(plane_in):
            Circle(radius=rim_core_r)
        extrude(amount=WHEEL_W)

        for i in range(num_teeth):
            ang_t = i * (360.0 / num_teeth)
            ang_r = ang_t + (180.0 / num_teeth)
            tr = math.radians(ang_t)
            rr = math.radians(ang_r)
            cx_t = side * (X_WHEEL_IN + WHEEL_W / 2.0)
            rad_t = rim_core_r + (tooth_r_out - rim_core_r) / 2.0 - 0.3
            p_t = Plane(
                origin=(cx_t, Y_REAR_AXLE + rad_t * math.cos(tr), Z_AXLE + rad_t * math.sin(tr)),
                x_dir=(0, -math.sin(tr), math.cos(tr)),
                z_dir=(0, math.cos(tr), math.sin(tr)),
            )
            with BuildSketch(p_t):
                Rectangle(width=tooth_w, height=WHEEL_W)
            extrude(amount=(tooth_r_out - rim_core_r) / 2.0 + 0.3, both=True)

            rad_r = root_r_in + (rim_core_r - root_r_in) / 2.0 + 0.2
            p_r = Plane(
                origin=(cx_t, Y_REAR_AXLE + rad_r * math.cos(rr), Z_AXLE + rad_r * math.sin(rr)),
                x_dir=(0, -math.sin(rr), math.cos(rr)),
                z_dir=(0, math.cos(rr), math.sin(rr)),
            )
            with BuildSketch(p_r):
                Rectangle(width=tooth_w * 0.85, height=WHEEL_W)
            extrude(amount=(rim_core_r - root_r_in) / 2.0 + 0.2, both=True, mode=Mode.SUBTRACT)

        gz0 = (WHEEL_W - center_groove_w) / 2.0
        g_plane = Plane(origin=(side * (X_WHEEL_IN + gz0), Y_REAR_AXLE, Z_AXLE), x_dir=(0, 1, 0), z_dir=(side, 0, 0))
        with BuildSketch(g_plane):
            Circle(radius=tooth_r_out + 1.0)
            Circle(radius=center_groove_r_in, mode=Mode.SUBTRACT)
        extrude(amount=center_groove_w, mode=Mode.SUBTRACT)

        hex_r = m5_af / math.sqrt(3.0)
        for i in range(6):
            ang_deg = i * 60.0
            ang = math.radians(ang_deg)
            dy = (m5_bcd / 2.0) * math.cos(ang)
            dz = (m5_bcd / 2.0) * math.sin(ang)
            with BuildSketch(plane_out):
                with Locations((dy, dz)):
                    RegularPolygon(radius=hex_r, side_count=6, rotation=ang_deg)
            extrude(amount=-m5_depth, mode=Mode.SUBTRACT)

        shaft_engage = (X_MOTOR_OUT + TT_SHAFT_LEN) - X_WHEEL_IN
        with BuildSketch(plane_in):
            Circle(radius=TT_SHAFT_D / 2.0)
            Rectangle(width=TT_SHAFT_D * 2.0, height=TT_SHAFT_FLAT, mode=Mode.INTERSECT)
        extrude(amount=shaft_engage, mode=Mode.SUBTRACT)

        with BuildSketch(plane_in):
            Circle(radius=1.4)
        extrude(amount=WHEEL_W, mode=Mode.SUBTRACT)

    rim = bp_rim.part
    rim.label = f"rim_toothed_{label_suffix}"
    rim.color = Color("#22252A")

    with BuildPart() as bp_ring:
        with BuildSketch(plane_in):
            Circle(radius=WHEEL_D / 2.0)
            Circle(radius=root_r_in - 0.2, mode=Mode.SUBTRACT)
        extrude(amount=WHEEL_W)
    tire = bp_ring.part - rim
    if not isinstance(tire, Solid):
        tire = max(tire.solids(), key=lambda s: s.volume)
    tire.label = f"tire_silicon_{label_suffix}"
    tire.color = Color("#00A896")
    return rim, tire


def build_chassis_v2() -> Solid:
    with BuildPart() as bp:
        # 1. Rigid baseplate (X = +/-31.5, Y = 0..80.5, Z = 3.5..5.0)
        with Locations((0.0, Y_FRONT_BULK_OUT / 2.0, (BASE_BOT_Z + BASE_TOP_Z) / 2.0)):
            Box(X_CHASSIS_OUT * 2.0, Y_FRONT_BULK_OUT, BASE_TOP_Z - BASE_BOT_Z)

        # 2. Angled -6.0° motor cradle wedges under each gearbox (seats TT motors flush on Z_base!)
        for side in (-1, 1):
            xm = side * ((X_MOTOR_IN + X_MOTOR_OUT) / 2.0)
            yz_p = Plane(origin=(xm - TT_GB_X / 2.0, 0.0, 0.0), x_dir=(0, 1, 0), z_dir=(1, 0, 0))
            with BuildSketch(yz_p):
                with BuildLine():
                    Polyline(
                        (7.89, BASE_TOP_Z),
                        (45.68, BASE_TOP_Z),
                        (45.68, 6.00),
                        (7.89, 9.97),
                        close=True,
                    )
                make_face()
            extrude(amount=TT_GB_X)

        # 3. Tall outer & inner sidewalls (will be sliced cleanly flush to 22° PCB_PLANE!)
        tall_h = 62.0
        for side in (-1, 1):
            with Locations((side * (X_MOTOR_OUT + WALL_T / 2.0), Y_FRONT_BULK_OUT / 2.0, BASE_TOP_Z + tall_h / 2.0)):
                Box(WALL_T, Y_FRONT_BULK_OUT, tall_h)
            with Locations((side * (X_INNER_BAY + INNER_WALL_T / 2.0), Y_FRONT_BULK_OUT / 2.0, BASE_TOP_Z + tall_h / 2.0)):
                Box(INNER_WALL_T, Y_FRONT_BULK_OUT, tall_h)

        # 4. Rear bulkhead (Y=0..3.0 -> massive rear ballast wall!) & front bulkhead (Y=78.5..80.5)
        with Locations((0.0, 1.5, BASE_TOP_Z + tall_h / 2.0)):
            Box(X_CHASSIS_OUT * 2.0, 3.0, tall_h)
        with Locations((0.0, (Y_FRONT_BULK_IN + Y_FRONT_BULK_OUT) / 2.0, BASE_TOP_Z + tall_h / 2.0)):
            Box(X_CHASSIS_OUT * 2.0, WALL_T, tall_h)

        # 5. Sloped side armor cheek fairings (X = +/-31.5 .. +/-42.0, Y = 43.0 .. 80.5)
        #    Gives the iconic wedge-tank look AND holds the front inclined M3 PCB mounts!
        #    Clears rear wheels (Y <= 40.5) by 2.5 mm!
        for side in (-1, 1):
            arm_x_out = PCB_HOLE_DX + 3.5  # 42.0
            with Locations((side * (X_CHASSIS_OUT + arm_x_out) / 2.0, (43.0 + Y_FRONT_BULK_OUT) / 2.0, (BASE_BOT_Z + 66.0) / 2.0)):
                Box(arm_x_out - X_CHASSIS_OUT, Y_FRONT_BULK_OUT - 43.0, 66.0 - BASE_BOT_Z)
            # Rear cantilevered PCB standoff wings (X = +/-29.5 .. +/-42.0, Y = 9.5 .. 17.5, Z_bot = 46.0)
            # > 6.2 mm clear above Ø40 rear wheel arc!
            with Locations((side * (X_MOTOR_OUT + arm_x_out) / 2.0, 13.5, (46.0 + 66.0) / 2.0)):
                Box(arm_x_out - X_MOTOR_OUT, 8.0, 20.0)

        # 6. Trim EVERYTHING above PCB_PLANE to create the sleek 22.0° inclined top surface!
        with BuildSketch(PCB_PLANE):
            Rectangle(width=120.0, height=120.0)
        extrude(amount=40.0, mode=Mode.SUBTRACT)

        # 7. Taper lower front edge of the side cheek fairings (looks like real sumo armor!)
        for side in (-1, 1):
            x_start = X_CHASSIS_OUT if side == 1 else -(PCB_HOLE_DX + 3.5)
            cheek_cut_p = Plane(origin=(x_start, 0.0, 0.0), x_dir=(0, 1, 0), z_dir=(1, 0, 0))
            with BuildSketch(cheek_cut_p):
                with BuildLine():
                    Polyline(
                        (43.0, 3.0),
                        (56.0, 3.0),
                        (43.0, 24.0),
                        close=True,
                    )
                make_face()
            extrude(amount=10.5, mode=Mode.SUBTRACT)

        # 8. 4x Coaxial M3 PCB Mounting Holes drilled perpendicular through PCB_PLANE!
        for sx in (-PCB_HOLE_DX, PCB_HOLE_DX):
            for sy in (-PCB_HOLE_DY, PCB_HOLE_DY):
                with BuildSketch(PCB_PLANE):
                    with Locations((sx, sy)):
                        Circle(radius=1.6)
                extrude(amount=-9.0, mode=Mode.SUBTRACT)

        # 9. Rear axle Ø10.0 mm bores + 2x M3 TT mounting holes per side
        for side in (-1, 1):
            wx = side * (X_MOTOR_OUT + WALL_T / 2.0)
            with Locations((wx, Y_REAR_AXLE, Z_AXLE)):
                with Locations(Rot(0, 90, 0)):
                    Cylinder(radius=5.0, height=WALL_T + 2.0, mode=Mode.SUBTRACT)
            for hy, hz in ((31.0, 18.9), (41.0, 17.8)):
                with Locations((wx, hy, hz)):
                    with Locations(Rot(0, 90, 0)):
                        Cylinder(radius=1.6, height=WALL_T + 2.0, mode=Mode.SUBTRACT)

        # 10. 2x bottom front floor-sensor cutouts (TCRT5000, clear of battery Y <= 57.0)
        for sx in (-5.5, 5.5):
            with Locations((sx, 72.0, (BASE_BOT_Z + BASE_TOP_Z) / 2.0)):
                Box(6.0, 5.5, 4.0, mode=Mode.SUBTRACT)

        # 11. 3x front blade M3 mounting holes in front bulkhead (Y = 78.5..80.5)
        for bx in (-20.0, 0.0, 20.0):
            with Locations((bx, (Y_FRONT_BULK_IN + Y_FRONT_BULK_OUT) / 2.0, 12.0)):
                with Locations(Rot(90, 0, 0)):
                    Cylinder(radius=1.6, height=WALL_T + 2.0, mode=Mode.SUBTRACT)

    part = bp.part
    part.color = Color("#3A3F47")
    return part


def build_front_blade_v2(hole_specs: list | None = None) -> Solid:
    """Full-width 97.0 mm inclined sumo blade + central cowl bridging cleanly into 22° nose."""
    with BuildPart() as bp:
        # 1. Full-width 97.0 mm front wedge scoop (Y = 81.3 .. 97.2)
        yz_w = Plane(origin=(-X_WHEEL_OUT, 0.0, 0.0), x_dir=(0, 1, 0), z_dir=(1, 0, 0))
        with BuildSketch(yz_w):
            with BuildLine():
                Polyline(
                    (Y_FRONT_BULK_OUT, BASE_BOT_Z),
                    (88.0, 0.5),
                    (Y_BLADE_TIP, Z_BLADE_LIP_BOT),
                    (Y_BLADE_TIP, Z_BLADE_LIP_TOP),
                    (Y_BLADE_TOP, Z_BLADE_TOP),
                    (Y_FRONT_BULK_OUT, 14.0),
                    close=True,
                )
            make_face()
        extrude(amount=X_WHEEL_OUT * 2.0)

        # 2. Central inclined cowl/visor bridging smoothly from blade (Y=81.3, Z=14) to PCB nose (Z=28.0)
        yz_c = Plane(origin=(-X_CHASSIS_OUT, 0.0, 0.0), x_dir=(0, 1, 0), z_dir=(1, 0, 0))
        with BuildSketch(yz_c):
            with BuildLine():
                Polyline(
                    (Y_FRONT_BULK_OUT, BASE_BOT_Z),
                    (Y_FRONT_BULK_OUT + 2.2, BASE_BOT_Z),
                    (Y_FRONT_BULK_OUT + 2.2, 13.5),
                    (82.5, 22.0),
                    (Y_FRONT_BULK_OUT, 28.0),
                    close=True,
                )
            make_face()
        extrude(amount=X_CHASSIS_OUT * 2.0)

        # 3. 2x integrated low-friction front skid runners touching Z = 0.0 (level stance!)
        for sx in (-26.0, 26.0):
            sk_plane = Plane(origin=(sx - 3.0, 0.0, 0.0), x_dir=(0, 1, 0), z_dir=(1, 0, 0))
            with BuildSketch(sk_plane):
                with BuildLine():
                    Polyline(
                        (82.5, 3.0),
                        (84.5, 0.0),
                        (91.5, 0.0),
                        (93.5, 0.55),
                        (93.5, 2.2),
                        (82.5, 4.0),
                        close=True,
                    )
                make_face()
            extrude(amount=6.0)

        # 4. 3x perpendicular M3 mounting holes for the stainless steel scraper blade
        if hole_specs:
            for sx, sy, sz, inv_n in hole_specs:
                hp = Plane(origin=(sx, sy, sz), x_dir=(1.0, 0.0, 0.0), z_dir=inv_n)
                with BuildSketch(hp.offset(-0.3)):
                    Circle(radius=1.6)
                extrude(amount=4.2, mode=Mode.SUBTRACT)
        else:
            for bx in BLADE_SCREW_XS:
                with Locations((bx, BLADE_SCREW_Y, 2.5)):
                    Cylinder(radius=1.6, height=12.0, mode=Mode.SUBTRACT)

        # 5. 3x rear flange M3 mounting holes
        for bx in (-20.0, 0.0, 20.0):
            with Locations((bx, Y_FRONT_BULK_OUT + 1.1, 12.0)):
                with Locations(Rot(90, 0, 0)):
                    Cylinder(radius=1.6, height=6.0, mode=Mode.SUBTRACT)

        # 6. 2x recessed VL53L0X laser sensor ports facing forward
        for sx in (-16.5, 16.5):
            with Locations((sx, Y_FRONT_BULK_OUT + 1.4, 21.0)):
                Box(11.0, 4.0, 6.0, mode=Mode.SUBTRACT)

    part = bp.part
    part.color = Color("#C83232")
    return part


def build_lipo_battery() -> Solid:
    with BuildPart() as bp:
        with Locations((0.0, LIPO_Y_BACK + LIPO_Y / 2.0, BASE_TOP_Z + LIPO_Z / 2.0)):
            Box(LIPO_X, LIPO_Y, LIPO_Z)
    part = bp.part
    part.color = Color("#1E6BD6")
    return part


def build_pcb_deck_inclined() -> Solid:
    with BuildPart() as bp:
        with BuildSketch(PCB_PLANE):
            RectangleRounded(width=PCB_W, height=PCB_L, radius=PCB_R)
        extrude(amount=PCB_T)

        for sx in (-PCB_HOLE_DX, PCB_HOLE_DX):
            for sy in (-PCB_HOLE_DY, PCB_HOLE_DY):
                with BuildSketch(PCB_PLANE):
                    with Locations((sx, sy)):
                        Circle(radius=1.6)
                extrude(amount=PCB_T + 1.0, mode=Mode.SUBTRACT)
    part = bp.part
    part.color = Color("#1B5E3A")
    return part


def build_assembly():
    chassis = build_chassis_v2()
    chassis.label = "chassis_main_v2"

    steel_blade, blade_screws, hole_specs = build_steel_blade_and_screws(
        width=2.0 * X_WHEEL_OUT,
        y_top=Y_BLADE_TOP,
        z_top=Z_BLADE_TOP,
        y_tip_plastic=Y_BLADE_TIP,
        z_tip_plastic=Z_BLADE_LIP_TOP,
        y_steel_tip=Y_STEEL_TIP,
        z_steel_tip=Z_STEEL_TIP,
        screw_xs=BLADE_SCREW_XS,
        screw_y=BLADE_SCREW_Y,
        blade_t=BLADE_T,
        screw_shank_len=3.9,
    )

    blade = build_front_blade_v2(hole_specs=hole_specs)
    blade.label = "front_blade_wedge_v2"

    x_m = (X_MOTOR_IN + X_MOTOR_OUT) / 2.0
    m_rl = build_tt_motor_pitched(-x_m, -1)
    m_rl.label = "tt_motor_rl"
    m_rr = build_tt_motor_pitched(x_m, 1)
    m_rr.label = "tt_motor_rr"

    r_rl, t_rl = build_silicone_wheel_pair(-1, "rl")
    r_rr, t_rr = build_silicone_wheel_pair(1, "rr")

    lipo = build_lipo_battery()
    lipo.label = "lipo_2s_battery"

    pcb_parts = build_populated_pcb_parts(PCB_PLANE, PCB_T)

    solids = [chassis, blade, steel_blade, *blade_screws, m_rl, m_rr, r_rl, r_rr, t_rl, t_rr, lipo, *pcb_parts]
    assy = Compound(label="sumo_2wd_minisumo_v2", children=solids)

    out_dir = Path(__file__).resolve().parent
    export_stl(chassis, str(out_dir / "print_chassis_2wd_v2.stl"))
    export_stl(blade, str(out_dir / "print_front_blade_v2.stl"))

    bb = assy.bounding_box()
    print(f"V2 Inclined Envelope X: {bb.min.X:.2f} .. {bb.max.X:.2f} mm (Width  = {bb.size.X:.2f} mm <= 100.0 mm)")
    print(f"V2 Inclined Envelope Y: {bb.min.Y:.2f} .. {bb.max.Y:.2f} mm (Length = {bb.size.Y:.2f} mm <= 100.0 mm)")
    print(f"V2 Inclined Envelope Z: {bb.min.Z:.2f} .. {bb.max.Z:.2f} mm (Height = {bb.size.Z:.2f} mm)")
    return assy


result = build_assembly()
part = result
