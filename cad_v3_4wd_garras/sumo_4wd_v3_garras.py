#!/usr/bin/env python3
"""
Mini-Sumo V3 — 4WD Heavy Pusher + Double-Sided PCB V2 (94x36) + 1x MG90S Geared Pincer Claws
- Stowed envelope: <= 97.0 mm (W) x 99.6 mm (L)  [competition box <= 100 x 100 mm!]
- PCB V2 (94 x 36 mm) mounts centered at Y=49.0 mm (rotated 180° around Z) so MP1584EN
  and C_BULK1/2 drop cleanly inside the 25.0 mm empty gap between rear & front TT motor cans!
- Frees the entire front deck (Y=67..99 mm) for a double-shear 1x MG90S + 4-gear involute
  spur train (m=1.0, z=12, CD=12 mm) actuating 2 curved toothed pincer claws ("garras")
  that sweep OPEN to capture and CLAMP SHUT to destabilize the opponent!
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

_COMMON = str(Path(__file__).resolve().parent.parent / "cad_common")
if _COMMON not in sys.path:
    sys.path.insert(0, _COMMON)
_V1_DIR = str(Path(__file__).resolve().parent.parent / "cad")
if _V1_DIR not in sys.path:
    sys.path.insert(0, _V1_DIR)

import sumo_4wd_minisumo as v1
from sumo_hardware_3d import build_steel_blade_and_screws
from sumo_v2_hardware import (
    PCB2_HOLE_DX,
    PCB2_HOLE_DY,
    PCB2_T,
    audit_interferences,
    build_mg90s_servo,
    build_populated_pcb_v2_parts,
    build_spur_gear,
    render_assembly_views,
)

from build123d import (
    Axis,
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
    Rot,
    Solid,
    export_step,
    export_stl,
    extrude,
    make_face,
)

OUT_DIR = Path(__file__).resolve().parent

# ── PARAMETRIC DIMENSIONS (mm) ───────────────────────────────────────────
WALL_T = 2.0
GROUND_CLEAR_Z = 4.0
FLOOR_TOP_Z = 8.5
Y_REAR_AXLE = 23.5
Y_FRONT_AXLE = 66.5
Z_AXLE = 20.0
X_MOTOR_IN = 12.2
X_MOTOR_OUT = 31.0
X_CHASSIS_OUT = 33.0
X_INNER_WALL_IN = 10.2
Y_FRONT_BULK_IN = 77.75
Y_FRONT_BULK_OUT = 79.75
Z_MOTOR_WALL_TOP = 48.0
X_WHEEL_OUT = 48.5  # 97.0 mm width!

# Front Blade / Wedge (proven 97.0 x 99.6 mm)
Y_WING_BACK = 87.5
Y_BLADE_TIP = 97.0
Z_BLADE_LIP_BOT = 1.2
Z_BLADE_LIP_TOP = 2.0
Z_BLADE_MID = 8.5
Z_BLADE_BACK = 18.0
Z_BLADE_FLANGE_TOP = 26.0
Y_STEEL_TIP = 99.6
Z_STEEL_TIP = Z_BLADE_MID + (Y_STEEL_TIP - Y_WING_BACK) * ((Z_BLADE_LIP_TOP - Z_BLADE_MID) / (Y_BLADE_TIP - Y_WING_BACK))
BLADE_SCREW_XS = (-32.0, 0.0, 32.0)
BLADE_SCREW_Y = 92.2
BLADE_T = 0.8

# PCB V2 (94 x 36 mm, holes 87 x 29 mm) centered at Y = 49.0 mm, rotated 180° around Z!
# -> MP1584EN & C_BULK1/2 center at Y = 49.0 - 4.03 = 44.97 mm (DEAD CENTER of 32.5..57.5 mm gap!)
PCB_C_Y = 49.0
PCB_Z_BOT = 80.5
PCB_PLANE = Plane(
    origin=(0.0, PCB_C_Y, PCB_Z_BOT),
    x_dir=(-1.0, 0.0, 0.0),
    z_dir=(0.0, 0.0, 1.0),
)

# 1x MG90S + 4-Gear Involute Spur Train (m=1.0, z=12, CD=12.0 mm)
GEAR_M = 1.0
GEAR_Z = 12
GEAR_W = 4.6
GEAR_XS = (-18.0, -6.0, 6.0, 18.0)
GEAR_Y = 88.2               # Servo back face 88.2 - 6.1 = 82.1 > 81.75 (zero hit on blade flange!)
SERVO_ROOF_Z = 42.5         # MG90S body Z = 20.0 .. 42.5 (clears blade ramp Z<=14 & tires!)
GEAR_Z_BOT = SERVO_ROOF_Z + 4.2   # 46.7 mm (clears MG90S boss Z=42.5..46.5!)
GEAR_Z_TOP = GEAR_Z_BOT + GEAR_W  # 51.3 mm

# Articulated Pincer Claws ("Garras") pivoting at (+/-18.0, 86.2)
# Elevated shoulder clears front tires (Z<=40.0) cleanly when folded back at 0 deg!
CLAW_ARM_Z_BOT = 41.2
CLAW_ARM_Z_TOP = 46.4
CLAW_TIP_Z_BOT = 19.5       # reaches opponent body height cleanly outside Y > 99.6 mm!
CLAW_TIP_Z_TOP = 46.4


def build_chassis_v3() -> Solid:
    with BuildPart() as bp:
        # 1. Rigid baseplate (Z = 4.0 .. 8.5)
        with Locations((0.0, Y_FRONT_BULK_OUT / 2.0, (GROUND_CLEAR_Z + FLOOR_TOP_Z) / 2.0)):
            Box(X_CHASSIS_OUT * 2.0, Y_FRONT_BULK_OUT, FLOOR_TOP_Z - GROUND_CLEAR_Z)

        # Lower ballast cavity
        with Locations((0.0, 44.0, 7.0)):
            Box(20.0, 56.0, 3.0, mode=Mode.SUBTRACT)

        # Floor sensor cutouts
        for sx in (-6.0, 6.0):
            with Locations((sx, 74.8, (GROUND_CLEAR_Z + FLOOR_TOP_Z) / 2.0)):
                Box(6.0, 5.2, 5.0, mode=Mode.SUBTRACT)

        # 2. Outer & inner motor housing walls
        wall_h = Z_MOTOR_WALL_TOP - FLOOR_TOP_Z
        for side in (-1, 1):
            with Locations((side * (X_MOTOR_OUT + WALL_T / 2.0), Y_FRONT_BULK_OUT / 2.0, FLOOR_TOP_Z + wall_h / 2.0)):
                Box(WALL_T, Y_FRONT_BULK_OUT, wall_h)
            with Locations((side * (X_INNER_WALL_IN + WALL_T / 2.0), Y_FRONT_BULK_OUT / 2.0, FLOOR_TOP_Z + wall_h / 2.0)):
                Box(WALL_T, Y_FRONT_BULK_OUT, wall_h)

        # Transverse motor pocket dividers
        for y0, y1 in ((10.25, 12.25), (34.75, 36.75), (53.25, 55.25)):
            for side in (-1, 1):
                with Locations((side * ((X_MOTOR_IN + X_MOTOR_OUT) / 2.0), (y0 + y1) / 2.0, FLOOR_TOP_Z + wall_h / 2.0)):
                    Box(18.8, y1 - y0, wall_h)

        # Rear wall & front bulkhead
        with Locations((0.0, WALL_T / 2.0, FLOOR_TOP_Z + 12.0)):
            Box(X_CHASSIS_OUT * 2.0, WALL_T, 24.0)
        with Locations((0.0, (Y_FRONT_BULK_IN + Y_FRONT_BULK_OUT) / 2.0, FLOOR_TOP_Z + wall_h / 2.0)):
            Box(X_CHASSIS_OUT * 2.0, WALL_T, wall_h)

        # 2S LiPo battery shelf
        with Locations((0.0, 45.0, 13.0)):
            Box(X_INNER_WALL_IN * 2.0, 56.0, 2.0)

        # Axle & TT screw holes
        for side in (-1, 1):
            for y_ax in (Y_REAR_AXLE, Y_FRONT_AXLE):
                with Locations((side * (X_MOTOR_OUT + WALL_T / 2.0), y_ax, Z_AXLE)):
                    with Locations(Rot(0, 90, 0)):
                        Cylinder(radius=5.0, height=WALL_T + 2.0, mode=Mode.SUBTRACT)
                for z_sc in (30.5, 42.5):
                    with Locations((side * (X_MOTOR_OUT + WALL_T / 2.0), y_ax, z_sc)):
                        with Locations(Rot(0, 90, 0)):
                            Cylinder(radius=1.6, height=WALL_T + 2.0, mode=Mode.SUBTRACT)

        # 3. 4x PCB V2 Standoff Towers (Y = 34.5 & 63.5 mm — rise cleanly in empty gap & sides!)
        tower_h = PCB_Z_BOT - Z_MOTOR_WALL_TOP
        arm_z_bot = 74.0
        arm_h = PCB_Z_BOT - arm_z_bot
        for side in (-1, 1):
            for y_hole in (PCB_C_Y - PCB2_HOLE_DY, PCB_C_Y + PCB2_HOLE_DY):  # 34.5, 63.5
                # Vertical pillar seated on outer wall (X = +/-31..+/-33, strictly clear of motor cans!)
                y_pil = 35.8 if y_hole < 50.0 else 54.4
                with Locations((side * (X_MOTOR_OUT + WALL_T / 2.0), y_pil, Z_MOTOR_WALL_TOP + tower_h / 2.0)):
                    Box(WALL_T, 4.2, tower_h)
                # Horizontal rail joining pillar to Y_hole at Z=74..80.5 (clear of motor cans Y<=75.5!)
                y_min_r, y_max_r = min(y_pil, y_hole) - 3.0, max(y_pil, y_hole) + 3.0
                with Locations((side * (X_MOTOR_OUT + WALL_T / 2.0), (y_min_r + y_max_r) / 2.0, arm_z_bot + arm_h / 2.0)):
                    Box(WALL_T + 1.0, y_max_r - y_min_r, arm_h)
                # Cantilevered arm outward to X = +/-47.0 mm (well above Z=40 wheels!)
                arm_x_in = X_MOTOR_OUT
                arm_x_out = PCB2_HOLE_DX + 3.5  # 47.0
                with Locations((side * (arm_x_in + arm_x_out) / 2.0, y_hole, arm_z_bot + arm_h / 2.0)):
                    Box(arm_x_out - arm_x_in, 7.2, arm_h)
                # M3 mounting bore
                with Locations((side * PCB2_HOLE_DX, y_hole, arm_z_bot + arm_h / 2.0)):
                    Cylinder(radius=1.6, height=arm_h + 2.0, mode=Mode.SUBTRACT)

        # 4. Front Double-Shear MG90S Claw Gear-Bridge (Y = 79.75 .. 94.6, Z = 25.0 .. 54.8)
        with Locations((0.0, GEAR_Y, 37.25)):
            Box(58.0, 13.8, 2.5)
        with Locations((-0.6, GEAR_Y, 37.25)):
            Box(23.4, 12.8, 4.0, mode=Mode.SUBTRACT)

        # Rear C-frame spine pillars joining bulkhead -> servo shelf -> top gear bridge
        # Leaves sides 100% OPEN so claws sweep freely 0..120 deg!
        for side in (-1, 1):
            with Locations((side * 22.0, 80.8, (28.0 + 54.8) / 2.0)):
                Box(6.0, 4.2, 54.8 - 28.0)
        with Locations((0.0, 80.7, 37.25)):
            Box(56.0, 2.8, 3.6)

        # Double-shear top gear cover plate (Z = 52.2 .. 54.8) + rear tie to spine
        with Locations((0.0, GEAR_Y, 53.5)):
            Box(50.0, 11.6, 2.6)
        with Locations((0.0, 83.2, 53.5)):
            Box(50.0, 8.6, 2.6)
        for gx in GEAR_XS:
            with Locations((gx, GEAR_Y, 53.5)):
                Cylinder(radius=1.6, height=4.5, mode=Mode.SUBTRACT)

        # Front blade M3 holes
        for bx in (-22.0, 0.0, 22.0):
            with Locations((bx, (Y_FRONT_BULK_IN + Y_FRONT_BULK_OUT) / 2.0, 12.5)):
                with Locations(Rot(90, 0, 0)):
                    Cylinder(radius=1.6, height=WALL_T + 2.0, mode=Mode.SUBTRACT)

    part = bp.part
    part.label = "chassis_4wd_v3_garras"
    part.color = Color("#475569")
    return part


def build_claw(side: int, angle_deg: float = 0.0) -> Solid:
    """
    EXTRA-LONG curved toothed pincer claw ("garra larga", 54 mm reach vs 32 mm!)
    sized to wrap around & destabilize smaller opponents (like Mark 8.4 / 2WD wedges).
    - STOWED (0°): runs sideways to X=+/-47.8 & folds BACK to Y=34.2 mm above Z=40 wheels
      (Z = 41.2..53.6 mm, strictly inside 97.0 x 99.7 mm starting box!).
    - OPEN (72°): giant wide open capture mouth (~148 mm wide, reaching Y~135 mm).
    - CLAMPED (106°): 5-tooth inward gripping jaws close around Y=108..140 mm!
    """
    px, py = side * 18.0, GEAR_Y

    # Extended 54 mm reach arm folded along X_local = 22.0..29.8, Y_local = -54.0..+3.5 (Y_world = 34.2..91.7!)
    arm_pts = [
        (-4.5, -2.5),
        (-4.5,  3.5),
        (29.8,  3.5),    # X = 47.8 mm
        (29.8, -51.5),   # Y = 36.7 mm (54 mm reach! clears rear edge & PCB standoffs Z=74!)
        (21.2, -54.0),   # curved long jaw tip
        (24.0, -47.5),   # tooth 1
        (20.8, -44.0),
        (24.0, -40.5),   # tooth 2
        (20.8, -37.0),
        (24.0, -33.5),   # tooth 3
        (20.8, -30.0),
        (24.0, -26.5),   # tooth 4
        (20.8, -23.0),
        (24.0, -19.5),   # tooth 5
        (23.6, -4.5),    # sweeps cleanly outside chassis wall!
        (16.0, -2.5),
        ( 4.0, -2.5),
    ]
    pts = [(side * x, y) for (x, y) in arm_pts]
    if side == -1:
        pts.reverse()

    tip_pts = [
        (21.2, -54.0),
        (29.8, -51.5),
        (29.8, -19.0),
        (24.0, -19.0),
        (20.8, -23.0),
        (24.0, -26.5),
        (20.8, -30.0),
        (24.0, -33.5),
        (20.8, -37.0),
        (24.0, -40.5),
        (20.8, -44.0),
        (24.0, -47.5),
    ]
    tpts = [(side * x, y) for (x, y) in tip_pts]
    if side == -1:
        tpts.reverse()

    with BuildPart() as bp:
        # Upper horizontal swing arm (Z = 41.2 .. 46.4)
        with BuildSketch(Plane.XY.offset(CLAW_ARM_Z_BOT)):
            with BuildLine():
                Polyline(*pts, close=True)
            make_face()
        extrude(amount=CLAW_ARM_Z_TOP - CLAW_ARM_Z_BOT)

        # Wait: keep downward jaw cheek CLEAR of stowed front tires (front tires are X=34..48.5, Y=46.5..86.5, Z<=40.0)!
        # So place the heavy grip cheek ONLY at X_local = 29.8..29.8? No, raise bottom above Z=41.2 while over wheel!
        # Even better: make the gripping blade a raised vertical jaw WALL Z = 41.2 .. 52.0 + forward hook Z = 32..46.4
        # ONLY on the front-most corner Y = 87.5 .. 92.0? No — vertical tooth paddle Z = 40.8..53.5 grabs opponent!
        # Let's check V1/V2/Mark8.4 opponent heights: V1=82mm, V2=58mm, Mark8.4=50mm! So Z=38..53mm hits ALL 3!
        with BuildSketch(Plane.XY.offset(CLAW_ARM_Z_TOP)):
            with BuildLine():
                Polyline(*tpts, close=True)
            make_face()
        extrude(amount=7.2)  # Vertical reinforced pincer wall Z = 41.2 .. 53.6 mm!

        # Coupling boss up to gear bottom (Z = 46.4 .. GEAR_Z_BOT)
        with BuildSketch(Plane.XY.offset(CLAW_ARM_Z_TOP)):
            Circle(radius=4.6)
        extrude(amount=GEAR_Z_BOT - CLAW_ARM_Z_TOP)

        # Ø3.2 mm M3 pivot bore
        with Locations((0.0, 0.0, (CLAW_ARM_Z_BOT + GEAR_Z_BOT) / 2.0)):
            Cylinder(radius=1.6, height=GEAR_Z_BOT - CLAW_ARM_Z_BOT + 2.0, mode=Mode.SUBTRACT)

    claw = bp.part
    # Left rotates CW (-angle_deg), Right rotates CCW (+angle_deg)
    rot_z = -angle_deg if side == -1 else angle_deg
    claw = claw.rotate(Axis.Z, rot_z)
    claw = claw.translate((px, py, 0.0))
    claw.label = f"claw_{'left' if side == -1 else 'right'}_v3"
    claw.color = Color("#F43F5E")
    return claw


def build_pose(claw_angle_deg: float = 0.0, export_files: bool = False):
    chassis = build_chassis_v3()

    steel_blade, blade_screws, hole_specs = build_steel_blade_and_screws(
        width=2.0 * X_WHEEL_OUT,
        y_top=Y_WING_BACK, z_top=Z_BLADE_MID,
        y_tip_plastic=Y_BLADE_TIP, z_tip_plastic=Z_BLADE_LIP_TOP,
        y_steel_tip=Y_STEEL_TIP, z_steel_tip=Z_STEEL_TIP,
        screw_xs=BLADE_SCREW_XS, screw_y=BLADE_SCREW_Y,
        blade_t=BLADE_T, screw_shank_len=3.8,
    )
    blade = v1.build_front_blade(hole_specs=hole_specs)
    blade.label = "front_blade_v3"

    x_m = (X_MOTOR_IN + X_MOTOR_OUT) / 2.0
    m_rl = v1.build_tt_motor(-x_m, Y_REAR_AXLE, -1);  m_rl.label = "tt_motor_rl"
    m_fl = v1.build_tt_motor(-x_m, Y_FRONT_AXLE, -1); m_fl.label = "tt_motor_fl"
    m_rr = v1.build_tt_motor(x_m, Y_REAR_AXLE, 1);    m_rr.label = "tt_motor_rr"
    m_fr = v1.build_tt_motor(x_m, Y_FRONT_AXLE, 1);   m_fr.label = "tt_motor_fr"

    r_rl, t_rl = v1.build_silicone_wheel_pair(Y_REAR_AXLE, -1, "rl")
    r_fl, t_fl = v1.build_silicone_wheel_pair(Y_FRONT_AXLE, -1, "fl")
    r_rr, t_rr = v1.build_silicone_wheel_pair(Y_REAR_AXLE, 1, "rr")
    r_fr, t_fr = v1.build_silicone_wheel_pair(Y_FRONT_AXLE, 1, "fr")

    lipo = v1.build_lipo_battery(); lipo.label = "lipo_2s"

    # Double-sided PCB V2 centered over the 25.0 mm mid-gap (rotated 180° around Z)!
    pcb_parts = build_populated_pcb_v2_parts(PCB_PLANE, PCB2_T, caps_horizontal=False)

    # 1x MG90S driving G2 (X=-6.0, Y=86.2)
    servo_plane = Plane(origin=(-6.0, GEAR_Y, SERVO_ROOF_Z), x_dir=(1.0, 0.0, 0.0), z_dir=(0.0, 0.0, 1.0))
    servo_parts = build_mg90s_servo(servo_plane, "mg90s_claws")

    # 4-gear involute spur train (m=1.0, z=12, CD=12.0 mm, alternating 15°/0° phase!)
    gears = []
    for idx, gx in enumerate(GEAR_XS):
        gp = Plane(origin=(gx, GEAR_Y, GEAR_Z_BOT), x_dir=(1.0, 0.0, 0.0), z_dir=(0.0, 0.0, 1.0))
        base_phase = 15.0 if (idx % 2 == 0) else 0.0
        spin = -claw_angle_deg if (idx % 2 == 0) else claw_angle_deg
        g = build_spur_gear(
            gp, module=GEAR_M, teeth=GEAR_Z, width=GEAR_W, bore_d=3.2,
            phase_deg=base_phase + spin, hub_h=0.9, hub_d=7.0,
            label=f"gear_{idx+1}_12t", color_hex="#F59E0B" if idx in (0, 3) else "#FB923C",
        )
        gears.append(g)

    pins = []
    for idx, gx in enumerate(GEAR_XS):
        with BuildPart() as bp_pin:
            with Locations((gx, GEAR_Y, 48.0)):
                Cylinder(radius=1.45, height=13.6)
        pin = bp_pin.part; pin.label = f"pin_{idx+1}"; pin.color = Color("#CBD5E1")
        pins.append(pin)

    c_l = build_claw(-1, claw_angle_deg)
    c_r = build_claw(1, claw_angle_deg)

    solids = [
        chassis, blade, steel_blade, *blade_screws,
        m_fl, m_rl, m_fr, m_rr,
        r_fl, r_rl, r_fr, r_rr,
        t_fl, t_rl, t_fr, t_rr,
        lipo, *pcb_parts, *servo_parts, *gears, *pins, c_l, c_r,
    ]
    assy = Compound(label=f"sumo_4wd_v3_garras_{int(claw_angle_deg)}", children=solids)

    if export_files:
        export_stl(chassis, str(OUT_DIR / "print_chassis_4wd_v3.stl"))
        export_stl(blade, str(OUT_DIR / "print_front_blade_v3.stl"))
        export_stl(build_claw(-1, 0.0), str(OUT_DIR / "print_claw_left_v3.stl"))
        export_stl(build_claw(1, 0.0), str(OUT_DIR / "print_claw_right_v3.stl"))
        export_stl(gears[0], str(OUT_DIR / "print_gear_12t_m1.stl"))

    return assy, {
        "chassis": chassis, "blade": blade,
        "m_fl": m_fl, "m_rl": m_rl, "m_fr": m_fr, "m_rr": m_rr,
        "t_fl": t_fl, "t_fr": t_fr, "lipo": lipo,
        "pcb": pcb_parts[0], "mp1584": pcb_parts[10], "cbulk": pcb_parts[14],
        "servo": servo_parts[0], "c_l": c_l, "c_r": c_r, "gears": gears,
    }


def main() -> None:
    stowed, sm = build_pose(0.0, export_files=True)
    bb0 = stowed.bounding_box()
    print(f"[4WD V3 STOWED]  X={bb0.min.X:.2f}..{bb0.max.X:.2f} ({bb0.size.X:.2f}mm) | Y={bb0.min.Y:.2f}..{bb0.max.Y:.2f} ({bb0.size.Y:.2f}mm) | Z={bb0.min.Z:.2f}..{bb0.max.Z:.2f} ({bb0.size.Z:.2f}mm)")

    opened, om = build_pose(72.0, export_files=False)
    bb1 = opened.bounding_box()
    print(f"[4WD V3 OPEN]    X={bb1.min.X:.2f}..{bb1.max.X:.2f} ({bb1.size.X:.2f}mm) | Y={bb1.min.Y:.2f}..{bb1.max.Y:.2f} ({bb1.size.Y:.2f}mm) | Z={bb1.min.Z:.2f}..{bb1.max.Z:.2f} ({bb1.size.Z:.2f}mm)")

    clamped, cm = build_pose(106.0, export_files=False)
    bb2 = clamped.bounding_box()
    print(f"[4WD V3 CLAMPED] X={bb2.min.X:.2f}..{bb2.max.X:.2f} ({bb2.size.X:.2f}mm) | Y={bb2.min.Y:.2f}..{bb2.max.Y:.2f} ({bb2.size.Y:.2f}mm) | Z={bb2.min.Z:.2f}..{bb2.max.Z:.2f} ({bb2.size.Z:.2f}mm)")

    export_step(stowed, str(OUT_DIR / "sumo_4wd_v3_garras_stowed.step"))
    export_step(opened, str(OUT_DIR / "sumo_4wd_v3_garras_open.step"))
    export_step(clamped, str(OUT_DIR / "sumo_4wd_v3_garras_clamped.step"))

    pairs = [
        ("pcb_v2", sm["pcb"], "m_fl", sm["m_fl"]),
        ("pcb_v2", sm["pcb"], "m_rl", sm["m_rl"]),
        ("mp1584", sm["mp1584"], "m_fl", sm["m_fl"]),
        ("mp1584", sm["mp1584"], "m_rl", sm["m_rl"]),
        ("cbulk", sm["cbulk"], "m_fr", sm["m_fr"]),
        ("cbulk", sm["cbulk"], "m_rr", sm["m_rr"]),
        ("servo", sm["servo"], "m_fl", sm["m_fl"]),
        ("servo", sm["servo"], "m_fr", sm["m_fr"]),
        ("servo", sm["servo"], "blade", sm["blade"]),
        ("c_l_stowed", sm["c_l"], "t_fl", sm["t_fl"]),
        ("c_r_stowed", sm["c_r"], "t_fr", sm["t_fr"]),
        ("c_l_stowed", sm["c_l"], "chassis", sm["chassis"]),
        ("c_r_stowed", sm["c_r"], "chassis", sm["chassis"]),
        ("c_l_open", om["c_l"], "chassis", om["chassis"]),
        ("c_r_open", om["c_r"], "chassis", om["chassis"]),
        ("c_l_clamped", cm["c_l"], "chassis", cm["chassis"]),
        ("c_r_clamped", cm["c_r"], "chassis", cm["chassis"]),
        ("c_l_clamped", cm["c_l"], "c_r_clamped", cm["c_r"]),
        ("g1_g2", sm["gears"][0], "g2", sm["gears"][1]),
        ("g2_g3", sm["gears"][1], "g3", sm["gears"][2]),
        ("g3_g4", sm["gears"][2], "g4", sm["gears"][3]),
    ]
    hits = audit_interferences(pairs, tol_mm3=0.5)
    print(f"[4WD V3 INTERFERENCE AUDIT] {len(hits)} hits:")
    for a, b, v in hits:
        print(f"  HIT: {a} <-> {b} = {v:.2f} mm^3")

    render_assembly_views(stowed.children, OUT_DIR / "views_stowed.png",
                          f"Mini-Sumo V3 4WD Garras (Cerrado: {bb0.size.X:.1f} x {bb0.size.Y:.1f} x {bb0.size.Z:.1f} mm)")
    render_assembly_views(opened.children, OUT_DIR / "views_open.png",
                          f"Mini-Sumo V3 4WD Garras Largas (Abierto 72°: {bb1.size.X:.1f} x {bb1.size.Y:.1f} mm)")
    render_assembly_views(clamped.children, OUT_DIR / "views_clamped.png",
                          f"Mini-Sumo V3 4WD Garras Largas (Agarre 106°: {bb2.size.X:.1f} x {bb2.size.Y:.1f} mm)")
    render_assembly_views(stowed.children, OUT_DIR / "section_cut.png",
                          "Mini-Sumo V3 4WD Garras — Corte Interno (X <= 0)", section_x=0.0)
    print("[4WD V3] Export & renders complete!")


if __name__ == "__main__":
    main()
