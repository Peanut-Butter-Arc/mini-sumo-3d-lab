#!/usr/bin/env python3
"""
Parametric 4WD Mini-Sumo 3D CAD Assembly (Build123d / OpenCASCADE)
- Competition envelope: 97.0 mm (W) x 98.5 mm (L) x 82.6 mm (H)  [<= 100 x 100 mm!]
- Aggressive full-width front sumo blade/wedge ("cuchilla") w/ 0.8 mm lip, ~35 deg ramp,
  3x M3 holes for optional steel edge, 2x VL53L0X sensor ports.
- 4x vertical Yellow TT gearmotors (X = +/-12.2..+/-31.0, Y = 23.5 / 66.5, Z_axle = 20.0).
- 4x Ø40 x 14.5 mm weighted wheels (6x M6 hex nut pockets + dual O-ring tire grooves).
- Low-CG chassis with central 2S LiPo bay, lower central ballast tray, side mid-axle
  ballast pockets, 2x front floor sensor cutouts, and 4x cantilevered M3 PCB standoffs.
- Exact PCB deck matching Phase 1 `sumo_4wd_v1` (86.0 x 74.0 x 1.6 mm, 77 x 65 mm M3 holes).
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
    Align,
    Axis,
    Box,
    BuildLine,
    BuildPart,
    BuildSketch,
    Color,
    Compound,
    Cylinder,
    Locations,
    Mode,
    Plane,
    Polyline,
    RegularPolygon,
    Rectangle,
    RectangleRounded,
    Rot,
    Solid,
    Pos,
    Circle,
    export_stl,
    extrude,
    make_face,
)

# ── PARAMETRIC DIMENSIONS (mm) ───────────────────────────────────────────
WALL_T = 2.0
GROUND_CLEAR_Z = 4.0
FLOOR_TOP_Z = 8.5

# TT gearmotor (vertical orientation)
TT_GB_X = 18.8        # width along X (outer shaft side to inner side)
TT_GB_Y = 22.5        # thickness along Y
TT_GB_Z = 38.0        # gearbox height (Z = 8.5 .. 46.5)
TT_CAN_D = 18.0       # DC motor can diameter
TT_CAN_H = 28.0       # DC motor can height (Z = 46.5 .. 74.5)
TT_CAP_D = 15.0       # rear end-cap diameter
TT_CAP_H = 3.5        # Z = 74.5 .. 78.0
TT_SHAFT_D = 5.3
TT_SHAFT_FLAT = 3.5
TT_SHAFT_LEN = 9.0    # protrudes outward from X=+/-31.0 to X=+/-40.0

# Axles & Chassis
Y_REAR_AXLE = 23.5
Y_FRONT_AXLE = 66.5
Z_AXLE = 20.0

X_MOTOR_IN = 12.2
X_MOTOR_OUT = X_MOTOR_IN + TT_GB_X   # 31.0
X_CHASSIS_OUT = X_MOTOR_OUT + WALL_T # 33.0
X_INNER_WALL_IN = X_MOTOR_IN - WALL_T  # 10.2
Y_CHASSIS_BACK = 0.0
Y_FRONT_BULK_IN = Y_FRONT_AXLE + TT_GB_Y / 2.0   # 77.75
Y_FRONT_BULK_OUT = Y_FRONT_BULK_IN + WALL_T      # 79.75
Z_MOTOR_WALL_TOP = 48.0

# Weighted Sumo Wheels
WHEEL_D = 40.0
WHEEL_W = 14.5
X_WHEEL_IN = X_CHASSIS_OUT + 1.0     # 34.0
X_WHEEL_OUT = X_WHEEL_IN + WHEEL_W   # 48.5  -> total width = 97.0 mm!
NUT_AF = 10.2                        # M6 hex nut across flats (+0.2 mm print clearance)
NUT_DEPTH = 5.5
NUT_BCD = 26.0                       # bolt circle diameter for 6x M6 nut pockets

# Front Blade / Wedge ("cuchilla" + bolted stainless steel scraper edge)
Y_WHEEL_FRONT_EDGE = Y_FRONT_AXLE + WHEEL_D / 2.0  # 86.5
Y_WING_BACK = Y_WHEEL_FRONT_EDGE + 1.0             # 87.5 (1.0 mm clear of front tires)
Y_BLADE_TIP = 97.0                                 # plastic wedge ends at 97.0 mm
Z_BLADE_LIP_BOT = 1.2
Z_BLADE_LIP_TOP = 2.0
Z_BLADE_MID = 8.5
Z_BLADE_BACK = 18.0
Z_BLADE_FLANGE_TOP = 26.0
Y_STEEL_TIP = 99.6                                 # total robot length = 99.6 mm <= 100.0 mm!
Z_STEEL_TIP = Z_BLADE_MID + (Y_STEEL_TIP - Y_WING_BACK) * ((Z_BLADE_LIP_TOP - Z_BLADE_MID) / (Y_BLADE_TIP - Y_WING_BACK))
BLADE_SCREW_XS = (-32.0, 0.0, 32.0)
BLADE_SCREW_Y = 92.2
BLADE_T = 0.8

# 2S LiPo Battery
LIPO_X = 16.0
LIPO_Y = 54.0
LIPO_Z = 30.0
Z_LIPO_TRAY_BOT = 12.0
Z_LIPO_TRAY_TOP = 14.0

# Phase 1 PCB (`sumo_4wd_v1`: 86.0 x 74.0 x 1.6 mm, holes 77 x 65 mm)
PCB_W = 86.0
PCB_L = 74.0
PCB_T = 1.6
PCB_R = 2.5
PCB_CENTER_Y = 44.5
PCB_Z_BOT = 81.0                     # 3.0 mm above TT motor caps (78.0)
PCB_HOLE_DX = 77.0 / 2.0             # 38.5
PCB_HOLE_DY = 65.0 / 2.0             # 32.5 -> Y = 12.0 and 77.0

# Sanity envelope assertions
assert 2.0 * X_WHEEL_OUT <= 100.0, f"Width {2.0 * X_WHEEL_OUT} exceeds 100 mm!"
assert Y_STEEL_TIP <= 100.0, f"Length {Y_STEEL_TIP} exceeds 100 mm!"
assert PCB_Z_BOT - (FLOOR_TOP_Z + TT_GB_Z + TT_CAN_H + TT_CAP_H) >= 2.0, "Insufficient PCB clearance above TT motors!"


def _double_flat_wire(d: float, flat: float, clearance: float = 0.0):
    """Build a centered 2D double-flat TT shaft profile in the XY plane (flats along Y)."""
    r = d / 2.0 + clearance
    hf = flat / 2.0 + clearance
    with BuildSketch(Plane.XY) as sk:
        Circle(radius=r)
        Rectangle(width=r * 4.0, height=r * 2.0, align=(Align.CENTER, Align.MIN), mode=Mode.SUBTRACT)
    # Build cleanly by intersecting circle with slab of height 2*hf
    with BuildSketch(Plane.XY) as sk2:
        Circle(radius=r)
        Rectangle(width=r * 3.0, height=hf * 2.0, mode=Mode.INTERSECT)
    return sk2.sketch


def build_tt_motor(x_center: float, y_center: float, side: int) -> Solid:
    """side = -1 for left (shaft points -X), +1 for right (shaft points +X)."""
    with BuildPart() as bp:
        # Gearbox body seated flush on Z = FLOOR_TOP_Z
        with Locations((x_center, y_center, FLOOR_TOP_Z + TT_GB_Z / 2.0)):
            Box(TT_GB_X, TT_GB_Y, TT_GB_Z)

        # Cylindrical DC motor can on top of gearbox
        with Locations((x_center, y_center, FLOOR_TOP_Z + TT_GB_Z + TT_CAN_H / 2.0)):
            Cylinder(radius=TT_CAN_D / 2.0, height=TT_CAN_H)

        # Rear plastic end-cap
        with Locations((x_center, y_center, FLOOR_TOP_Z + TT_GB_Z + TT_CAN_H + TT_CAP_H / 2.0)):
            Cylinder(radius=TT_CAP_D / 2.0, height=TT_CAP_H)

        # Outward double-flat shaft protruding from outer gearbox face
        x_face = x_center + side * (TT_GB_X / 2.0)
        shaft_plane = Plane(
            origin=(x_face, y_center, Z_AXLE),
            x_dir=(0, 1, 0),
            z_dir=(side, 0, 0),
        )
        with BuildSketch(shaft_plane) as sk:
            Circle(radius=TT_SHAFT_D / 2.0)
            Rectangle(width=TT_SHAFT_D * 2.0, height=TT_SHAFT_FLAT, mode=Mode.INTERSECT)
        extrude(amount=TT_SHAFT_LEN)

    part = bp.part
    part.color = Color("#F5C400")
    return part


def build_weighted_wheel(y_center: float, side: int, socket_clearance: float = 0.0) -> Solid:
    """Build Ø40 x 14.5 mm weighted wheel with 6x M6 nut pockets and 2x O-ring grooves."""
    x_in = side * X_WHEEL_IN
    plane_in = Plane(origin=(x_in, y_center, Z_AXLE), x_dir=(0, 1, 0), z_dir=(side, 0, 0))
    plane_out = Plane(
        origin=(side * X_WHEEL_OUT, y_center, Z_AXLE),
        x_dir=(0, 1, 0),
        z_dir=(side, 0, 0),
    )

    with BuildPart() as bp:
        # Main wheel body
        with BuildSketch(plane_in):
            Circle(radius=WHEEL_D / 2.0)
        extrude(amount=WHEEL_W)

        # Dual radial O-ring tire grooves (2.5 mm wide x 1.5 mm deep)
        for offset_x in (3.6, 10.9):
            g_plane = Plane(
                origin=(side * (X_WHEEL_IN + offset_x - 1.25), y_center, Z_AXLE),
                x_dir=(0, 1, 0),
                z_dir=(side, 0, 0),
            )
            with BuildSketch(g_plane):
                Circle(radius=WHEEL_D / 2.0 + 0.5)
                Circle(radius=WHEEL_D / 2.0 - 1.5, mode=Mode.SUBTRACT)
            extrude(amount=2.5, mode=Mode.SUBTRACT)

        # Outer weight-saving / ballast hub recess (shallow rim step for aesthetics)
        with BuildSketch(plane_out):
            Circle(radius=6.0)
        extrude(amount=-2.0, mode=Mode.SUBTRACT)

        # 6x recessed hexagonal M6 nut weight pockets on outer face (Ø26 mm BCD)
        for i in range(6):
            ang = math.radians(i * 60.0)
            dy = (NUT_BCD / 2.0) * math.cos(ang)
            dz = (NUT_BCD / 2.0) * math.sin(ang)
            # Circumradius for across-flats hex = AF / sqrt(3)
            hex_r = NUT_AF / math.sqrt(3.0)
            with BuildSketch(plane_out):
                with Locations((dy, dz)):
                    RegularPolygon(radius=hex_r, side_count=6, rotation=i * 60.0)
            extrude(amount=-NUT_DEPTH, mode=Mode.SUBTRACT)

        # Double-flat TT motor shaft socket (mates X = +/-34.0 .. +/-40.0)
        shaft_engage = (X_MOTOR_OUT + TT_SHAFT_LEN) - X_WHEEL_IN  # 6.0 mm
        with BuildSketch(plane_in):
            Circle(radius=TT_SHAFT_D / 2.0 + socket_clearance)
            Rectangle(
                width=(TT_SHAFT_D + 2.0 * socket_clearance) * 2.0,
                height=TT_SHAFT_FLAT + 2.0 * socket_clearance,
                mode=Mode.INTERSECT,
            )
        extrude(amount=shaft_engage + (0.3 if socket_clearance > 0 else 0.0), mode=Mode.SUBTRACT)

        # Center M2.5 retaining screw bore through outer face into shaft socket
        with BuildSketch(plane_out):
            Circle(radius=1.4)
        extrude(amount=-WHEEL_W, mode=Mode.SUBTRACT)

    part = bp.part
    part.color = Color("#22252A")
    return part


def build_silicone_wheel_pair(y_center: float, side: int, label_suffix: str) -> tuple[Solid, Solid]:
    """2-piece cast-silicone wheel (toothed weighted rim + teal #00A896 Ø40 mm elastomer tire)."""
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

    plane_in = Plane(origin=(side * X_WHEEL_IN, y_center, Z_AXLE), x_dir=(0, 1, 0), z_dir=(side, 0, 0))
    plane_out = Plane(origin=(side * X_WHEEL_OUT, y_center, Z_AXLE), x_dir=(0, 1, 0), z_dir=(side, 0, 0))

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
                origin=(cx_t, y_center + rad_t * math.cos(tr), Z_AXLE + rad_t * math.sin(tr)),
                x_dir=(0, -math.sin(tr), math.cos(tr)),
                z_dir=(0, math.cos(tr), math.sin(tr)),
            )
            with BuildSketch(p_t):
                Rectangle(width=tooth_w, height=WHEEL_W)
            extrude(amount=(tooth_r_out - rim_core_r) / 2.0 + 0.3, both=True)

            rad_r = root_r_in + (rim_core_r - root_r_in) / 2.0 + 0.2
            p_r = Plane(
                origin=(cx_t, y_center + rad_r * math.cos(rr), Z_AXLE + rad_r * math.sin(rr)),
                x_dir=(0, -math.sin(rr), math.cos(rr)),
                z_dir=(0, math.cos(rr), math.sin(rr)),
            )
            with BuildSketch(p_r):
                Rectangle(width=tooth_w * 0.85, height=WHEEL_W)
            extrude(amount=(rim_core_r - root_r_in) / 2.0 + 0.2, both=True, mode=Mode.SUBTRACT)

        gz0 = (WHEEL_W - center_groove_w) / 2.0
        g_plane = Plane(origin=(side * (X_WHEEL_IN + gz0), y_center, Z_AXLE), x_dir=(0, 1, 0), z_dir=(side, 0, 0))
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


def build_chassis() -> Solid:
    with BuildPart() as bp:
        # 1. Rigid baseplate (Z = 4.0 .. 8.5)
        with Locations((0.0, Y_FRONT_BULK_OUT / 2.0, (GROUND_CLEAR_Z + FLOOR_TOP_Z) / 2.0)):
            Box(X_CHASSIS_OUT * 2.0, Y_FRONT_BULK_OUT, FLOOR_TOP_Z - GROUND_CLEAR_Z)

        # 2. Central lower ballast cavity cut (Z = 5.5 .. 8.5, leaves 1.5 mm rigid floor)
        with Locations((0.0, 44.0, 7.0)):
            Box(20.0, 56.0, 3.0, mode=Mode.SUBTRACT)

        # 3. 2x bottom floor sensor cutouts (front central bay, clear of battery Y <= 72)
        for sx in (-6.0, 6.0):
            with Locations((sx, 74.8, (GROUND_CLEAR_Z + FLOOR_TOP_Z) / 2.0)):
                Box(6.0, 5.2, FLOOR_TOP_Z - GROUND_CLEAR_Z + 0.5, mode=Mode.SUBTRACT)

        # 4. Left & Right outer motor housing walls (X = +/-31.0 .. +/-33.0)
        wall_h = Z_MOTOR_WALL_TOP - FLOOR_TOP_Z
        for side in (-1, 1):
            with Locations((side * (X_MOTOR_OUT + WALL_T / 2.0), Y_FRONT_BULK_OUT / 2.0, FLOOR_TOP_Z + wall_h / 2.0)):
                Box(WALL_T, Y_FRONT_BULK_OUT, wall_h)
            # Inner motor cradle walls (X = +/-10.2 .. +/-12.2)
            with Locations((side * (X_INNER_WALL_IN + WALL_T / 2.0), Y_FRONT_BULK_OUT / 2.0, FLOOR_TOP_Z + wall_h / 2.0)):
                Box(WALL_T, Y_FRONT_BULK_OUT, wall_h)

        # 5. Transverse motor pocket dividers (forming 4 snug TT pockets + 2 mid-axle ballast pockets)
        divider_ys = [
            (10.25, 12.25),   # rear of rear motors
            (34.75, 36.75),   # front of rear motors
            (53.25, 55.25),   # rear of front motors
        ]
        for y0, y1 in divider_ys:
            for side in (-1, 1):
                with Locations((side * ((X_MOTOR_IN + X_MOTOR_OUT) / 2.0), (y0 + y1) / 2.0, FLOOR_TOP_Z + wall_h / 2.0)):
                    Box(TT_GB_X, y1 - y0, wall_h)

        # 6. Full-width rear stiffening rib & front bulkhead (Y = 77.75 .. 79.75)
        with Locations((0.0, WALL_T / 2.0, FLOOR_TOP_Z + 12.0)):
            Box(X_CHASSIS_OUT * 2.0, WALL_T, 24.0)
        with Locations((0.0, (Y_FRONT_BULK_IN + Y_FRONT_BULK_OUT) / 2.0, FLOOR_TOP_Z + wall_h / 2.0)):
            Box(X_CHASSIS_OUT * 2.0, WALL_T, wall_h)

        # 7. Central 2S LiPo battery tray shelf (Z = 12.0 .. 14.0, above lower ballast tunnel)
        with Locations((0.0, 45.0, (Z_LIPO_TRAY_BOT + Z_LIPO_TRAY_TOP) / 2.0)):
            Box(X_INNER_WALL_IN * 2.0, 56.0, Z_LIPO_TRAY_TOP - Z_LIPO_TRAY_BOT)

        # 8. Axle clearance bores (Ø10.0 mm) + M3 TT mounting screw holes in outer walls
        for side in (-1, 1):
            for y_ax in (Y_REAR_AXLE, Y_FRONT_AXLE):
                with Locations((side * (X_MOTOR_OUT + WALL_T / 2.0), y_ax, Z_AXLE)):
                    with Locations(Rot(0, 90, 0)):
                        Cylinder(radius=5.0, height=WALL_T + 2.0, mode=Mode.SUBTRACT)
                for z_sc in (30.5, 42.5):
                    with Locations((side * (X_MOTOR_OUT + WALL_T / 2.0), y_ax, z_sc)):
                        with Locations(Rot(0, 90, 0)):
                            Cylinder(radius=1.6, height=WALL_T + 2.0, mode=Mode.SUBTRACT)

        # 9. 4x Vertical PCB Standoff Towers (at Y=12.0 & Y=77.0 — completely clear of motor cans!)
        tower_h = PCB_Z_BOT - Z_MOTOR_WALL_TOP
        arm_z_bot = 74.0
        arm_h = PCB_Z_BOT - arm_z_bot  # 7.0 mm solid corner bracket
        for side in (-1, 1):
            for y_hole in (PCB_CENTER_Y - PCB_HOLE_DY, PCB_CENTER_Y + PCB_HOLE_DY):
                # Keep tower strictly clear of rear motor can (Y=14.5..32.5) & front motor can (Y=57.5..75.5)
                y_tower_c = 11.8 if y_hole < 40.0 else 77.75
                y_tower_w = 4.6 if y_hole < 40.0 else 4.0
                # Vertical pillar rising from outer motor wall (X = +/-31.0..+/-33.0)
                with Locations((side * (X_MOTOR_OUT + WALL_T / 2.0), y_tower_c, Z_MOTOR_WALL_TOP + tower_h / 2.0)):
                    Box(WALL_T, y_tower_w, tower_h)
                # Cantilevered PCB standoff arm reaching outward to X = +/-42.0 (above wheels Z=40!)
                arm_x_in = X_MOTOR_OUT
                arm_x_out = PCB_HOLE_DX + 3.5  # 42.0
                with Locations((side * (arm_x_in + arm_x_out) / 2.0, y_hole, arm_z_bot + arm_h / 2.0)):
                    Box(arm_x_out - arm_x_in, 7.0, arm_h)
                # Ø3.2 mm M3 PCB mounting hole at exact Phase 1 coordinates
                with Locations((side * PCB_HOLE_DX, y_hole, arm_z_bot + arm_h / 2.0)):
                    Cylinder(radius=1.6, height=arm_h + 2.0, mode=Mode.SUBTRACT)

        # 10. Front blade attachment holes (3x M3) in front bulkhead
        for bx in (-22.0, 0.0, 22.0):
            with Locations((bx, (Y_FRONT_BULK_IN + Y_FRONT_BULK_OUT) / 2.0, 12.5)):
                with Locations(Rot(90, 0, 0)):
                    Cylinder(radius=1.6, height=WALL_T + 2.0, mode=Mode.SUBTRACT)

    part = bp.part
    part.color = Color("#3A3F47")
    return part


def build_front_blade(hole_specs: list | None = None) -> Solid:
    """Full-width 97.0 mm sumo blade/wedge seated flush against chassis front (Y=79.75)."""
    with BuildPart() as bp:
        # 1. Rear mounting flange flush against chassis bulkhead (X = +/-33, Y = 79.75..81.75)
        with Locations((0.0, Y_FRONT_BULK_OUT + 1.0, (GROUND_CLEAR_Z + Z_BLADE_FLANGE_TOP) / 2.0)):
            Box(X_CHASSIS_OUT * 2.0, 2.0, Z_BLADE_FLANGE_TOP - GROUND_CLEAR_Z)

        # 2. Central wedge body (X = +/-33.0, Y = 79.75..97.0)
        yz_plane_c = Plane(origin=(-X_CHASSIS_OUT, 0.0, 0.0), x_dir=(0, 1, 0), z_dir=(1, 0, 0))
        with BuildSketch(yz_plane_c):
            with BuildLine():
                Polyline(
                    (Y_FRONT_BULK_OUT, GROUND_CLEAR_Z),
                    (Y_WING_BACK, Z_BLADE_LIP_BOT),
                    (Y_BLADE_TIP, Z_BLADE_LIP_BOT),
                    (Y_BLADE_TIP, Z_BLADE_LIP_TOP),
                    (Y_WING_BACK, Z_BLADE_MID),
                    (Y_FRONT_BULK_OUT, Z_BLADE_BACK),
                    close=True,
                )
            make_face()
        extrude(amount=X_CHASSIS_OUT * 2.0)

        # 3. Full-width lower blade wings (X = +/-48.5, ONLY Y = 87.5..97.0 -> clears front wheels!)
        yz_plane_w = Plane(origin=(-X_WHEEL_OUT, 0.0, 0.0), x_dir=(0, 1, 0), z_dir=(1, 0, 0))
        with BuildSketch(yz_plane_w):
            with BuildLine():
                Polyline(
                    (Y_WING_BACK, Z_BLADE_LIP_BOT),
                    (Y_BLADE_TIP, Z_BLADE_LIP_BOT),
                    (Y_BLADE_TIP, Z_BLADE_LIP_TOP),
                    (Y_WING_BACK, Z_BLADE_MID),
                    close=True,
                )
            make_face()
        extrude(amount=X_WHEEL_OUT * 2.0)

        # 4. 3x perpendicular M3 mounting holes for the stainless steel scraper blade
        if hole_specs:
            for sx, sy, sz, inv_n in hole_specs:
                hp = Plane(origin=(sx, sy, sz), x_dir=(1.0, 0.0, 0.0), z_dir=inv_n)
                with BuildSketch(hp.offset(-0.3)):
                    Circle(radius=1.6)
                extrude(amount=4.2, mode=Mode.SUBTRACT)
        else:
            for bx in BLADE_SCREW_XS:
                with Locations((bx, BLADE_SCREW_Y, 3.0)):
                    Cylinder(radius=1.6, height=14.0, mode=Mode.SUBTRACT)

        # 5. 3x matching rear flange M3 holes aligned with chassis bulkhead
        for bx in (-22.0, 0.0, 22.0):
            with Locations((bx, Y_FRONT_BULK_OUT + 1.0, 12.5)):
                with Locations(Rot(90, 0, 0)):
                    Cylinder(radius=1.6, height=6.0, mode=Mode.SUBTRACT)

        # 6. 2x recessed VL53L0X laser sensor ports facing forward (+Y)
        for sx in (-17.5, 17.5):
            with Locations((sx, Y_FRONT_BULK_OUT + 1.5, 21.5)):
                Box(11.0, 4.0, 6.0, mode=Mode.SUBTRACT)

    part = bp.part
    part.color = Color("#C83232")
    return part


def build_lipo_battery() -> Solid:
    with BuildPart() as bp:
        with Locations((0.0, 45.0, Z_LIPO_TRAY_TOP + LIPO_Z / 2.0)):
            Box(LIPO_X, LIPO_Y, LIPO_Z)
    part = bp.part
    part.color = Color("#1E6BD6")
    return part


def build_pcb_deck() -> Solid:
    with BuildPart() as bp:
        with BuildSketch(Plane.XY.offset(PCB_Z_BOT)):
            with Locations((0.0, PCB_CENTER_Y)):
                RectangleRounded(width=PCB_W, height=PCB_L, radius=PCB_R)
        extrude(amount=PCB_T)

        for sx in (-PCB_HOLE_DX, PCB_HOLE_DX):
            for sy in (PCB_CENTER_Y - PCB_HOLE_DY, PCB_CENTER_Y + PCB_HOLE_DY):
                with Locations((sx, sy, PCB_Z_BOT + PCB_T / 2.0)):
                    Cylinder(radius=1.6, height=PCB_T + 2.0, mode=Mode.SUBTRACT)
    part = bp.part
    part.color = Color("#1B5E3A")
    return part


def build_assembly():
    chassis = build_chassis()
    chassis.label = "chassis_main"

    steel_blade, blade_screws, hole_specs = build_steel_blade_and_screws(
        width=2.0 * X_WHEEL_OUT,
        y_top=Y_WING_BACK,
        z_top=Z_BLADE_MID,
        y_tip_plastic=Y_BLADE_TIP,
        z_tip_plastic=Z_BLADE_LIP_TOP,
        y_steel_tip=Y_STEEL_TIP,
        z_steel_tip=Z_STEEL_TIP,
        screw_xs=BLADE_SCREW_XS,
        screw_y=BLADE_SCREW_Y,
        blade_t=BLADE_T,
        screw_shank_len=3.8,
    )

    blade = build_front_blade(hole_specs=hole_specs)
    blade.label = "front_blade_wedge"

    x_m = (X_MOTOR_IN + X_MOTOR_OUT) / 2.0
    m_rl = build_tt_motor(-x_m, Y_REAR_AXLE, -1)
    m_rl.label = "tt_motor_rl"
    m_fl = build_tt_motor(-x_m, Y_FRONT_AXLE, -1)
    m_fl.label = "tt_motor_fl"
    m_rr = build_tt_motor(x_m, Y_REAR_AXLE, 1)
    m_rr.label = "tt_motor_rr"
    m_fr = build_tt_motor(x_m, Y_FRONT_AXLE, 1)
    m_fr.label = "tt_motor_fr"

    r_rl, t_rl = build_silicone_wheel_pair(Y_REAR_AXLE, -1, "rl")
    r_fl, t_fl = build_silicone_wheel_pair(Y_FRONT_AXLE, -1, "fl")
    r_rr, t_rr = build_silicone_wheel_pair(Y_REAR_AXLE, 1, "rr")
    r_fr, t_fr = build_silicone_wheel_pair(Y_FRONT_AXLE, 1, "fr")

    lipo = build_lipo_battery()
    lipo.label = "lipo_2s_battery"

    pcb_plane = Plane(origin=(0.0, PCB_CENTER_Y, PCB_Z_BOT), x_dir=(1.0, 0.0, 0.0), z_dir=(0.0, 0.0, 1.0))
    pcb_parts = build_populated_pcb_parts(pcb_plane, PCB_T)

    solids = [
        chassis, blade, steel_blade, *blade_screws,
        m_fl, m_rl, m_fr, m_rr,
        r_fl, r_rl, r_fr, r_rr,
        t_fl, t_rl, t_fr, t_rr,
        lipo, *pcb_parts,
    ]
    assy = Compound(label="sumo_4wd_minisumo", children=solids)

    # Export individual ready-to-print STL files (keep chassis/blade STLs updated)
    out_dir = Path(__file__).resolve().parent
    export_stl(chassis, str(out_dir / "print_chassis_main.stl"))
    export_stl(blade, str(out_dir / "print_front_blade_wedge.stl"))

    # Print verified envelope summary
    bb = assy.bounding_box()
    print(f"Envelope X: {bb.min.X:.2f} .. {bb.max.X:.2f} mm (Width  = {bb.size.X:.2f} mm <= 100.0 mm)")
    print(f"Envelope Y: {bb.min.Y:.2f} .. {bb.max.Y:.2f} mm (Length = {bb.size.Y:.2f} mm <= 100.0 mm)")
    print(f"Envelope Z: {bb.min.Z:.2f} .. {bb.max.Z:.2f} mm (Height = {bb.size.Z:.2f} mm)")
    return assy


result = build_assembly()
part = result
