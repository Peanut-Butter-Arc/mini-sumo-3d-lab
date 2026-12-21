#!/usr/bin/env python3
"""
Mini-Sumo V3 — 2WD Brazos Arriba (Vertical Overhead Arms -> Side Drop Blades!)
- Stowed envelope: 97.00 mm (W) x 99.66 mm (L) x ~83 mm (H)  [<= 100 x 100 mm!]
- Deployed (90° gull-wing drop): ~162 mm total lateral blade span!
- Uses double-sided `pcb_v2` (94 x 36 mm) tilted 20°.
- 1x MG90S servo mounted longitudinally (shaft facing +Y) drives a TRUE 4-gear involute
  spur train (m=1.0, z=12, CD=12.0 mm, Y-axis shafts) so both vertical arms swing outward
  simultaneously and deploy 2 beveled side flank blades low at opponent height!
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
Y_FRONT_BULK_IN = 75.2
Y_FRONT_BULK_OUT = Y_FRONT_BULK_IN + WALL_T  # 77.2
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

# PCB V2 tilted 20° raised 1.6 mm cleanly above longitudinal MG90S servo (Z<=39.6)!
TILT_DEG = 20.0
TILT_RAD = math.radians(TILT_DEG)
COS_T, SIN_T = math.cos(TILT_RAD), math.sin(TILT_RAD)
PCB_C_Y = 46.5
PCB_C_Z = 48.0
PCB_PLANE = Plane(origin=(0.0, PCB_C_Y, PCB_C_Z), x_dir=(1.0, 0.0, 0.0), z_dir=(0.0, SIN_T, COS_T))

# Longitudinal Y-axis 4-Gear Involute Spur Train (m=1.0, z=12, CD=12.0 mm)
GEAR_M = 1.0
GEAR_Z = 12
GEAR_W = 4.6
GEAR_XS = (-18.0, -6.0, 6.0, 18.0)
GEAR_Z_C = 33.5
SERVO_FACE_Y = 80.8          # MG90S body Y = 58.3..80.8 (1.3 mm clear of LiPo!), boss 80.8..84.8!
GEAR_Y_BACK = SERVO_FACE_Y + 4.2   # 85.0 mm
GEAR_Y_FRONT = GEAR_Y_BACK + GEAR_W  # 89.6 mm

# Overhead arm pivot centered at (side*18.0, 87.3, 33.5), rotating around +Y!
ARM_Y_CENTER = 0.5 * (GEAR_Y_BACK + GEAR_Y_FRONT)  # 87.3 mm
ARM_Y_THICK = 5.4


def build_chassis_arriba() -> Solid:
    with BuildPart() as bp:
        with Locations((0.0, 42.75, (BASE_BOT_Z + BASE_TOP_Z) / 2.0)):
            Box(X_CHASSIS_OUT * 2.0, 85.5, BASE_TOP_Z - BASE_BOT_Z)

        for side in (-1, 1):
            xm = side * ((X_MOTOR_IN + X_MOTOR_OUT) / 2.0)
            yz_p = Plane(origin=(xm - 9.4, 0.0, 0.0), x_dir=(0, 1, 0), z_dir=(1, 0, 0))
            with BuildSketch(yz_p):
                with BuildLine():
                    Polyline((7.89, BASE_TOP_Z), (45.68, BASE_TOP_Z), (45.68, 6.00), (7.89, 9.97), close=True)
                make_face()
            extrude(amount=18.8)

        tall_h = 64.0
        for side in (-1, 1):
            with Locations((side * (X_MOTOR_OUT + WALL_T / 2.0), Y_FRONT_BULK_OUT / 2.0, BASE_TOP_Z + tall_h / 2.0)):
                Box(WALL_T, Y_FRONT_BULK_OUT, tall_h)
            with Locations((side * (X_INNER_BAY + INNER_WALL_T / 2.0), Y_FRONT_BULK_OUT / 2.0, BASE_TOP_Z + tall_h / 2.0)):
                Box(INNER_WALL_T, Y_FRONT_BULK_OUT, tall_h)

        with Locations((0.0, 1.5, BASE_TOP_Z + tall_h / 2.0)):
            Box(X_CHASSIS_OUT * 2.0, 3.0, tall_h)
        with Locations((0.0, (Y_FRONT_BULK_IN + Y_FRONT_BULK_OUT) / 2.0, BASE_TOP_Z + 12.0)):
            Box(X_CHASSIS_OUT * 2.0, WALL_T, 24.0)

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

        # Slice top along PCB_PLANE
        with BuildSketch(PCB_PLANE):
            Rectangle(width=120.0, height=130.0)
        extrude(amount=45.0, mode=Mode.SUBTRACT)
        with Locations((0.0, 1.5, 58.0)):
            Box(X_CHASSIS_OUT * 2.0 + 4.0, 4.0, 24.0, mode=Mode.SUBTRACT)

        for sx in (-PCB2_HOLE_DX, PCB2_HOLE_DX):
            for sy in (-PCB2_HOLE_DY, PCB2_HOLE_DY):
                with BuildSketch(PCB_PLANE):
                    with Locations((sx, sy)):
                        Circle(radius=1.6)
                extrude(amount=-9.0, mode=Mode.SUBTRACT)

        # Front Y-axis Double-Shear Gear Gearbox (rear wall Y=81.0..83.4, front bridge Y=90.8..93.2)
        # Rear plate holds MG90S ears cleanly (cutout for MG90S body centered at X=-0.6, Z=33.5)
        with Locations((0.0, 82.0, 27.5)):
            Box(50.0, 2.6, 26.0)
        with Locations((-0.6, 82.0, GEAR_Z_C)):
            Box(23.6, 5.0, 12.8, mode=Mode.SUBTRACT)
        # Lower support pedestal from baseplate (Z=5..15)
        with Locations((0.0, 82.0, 10.0)):
            Box(50.0, 3.0, 10.0)
        # Side mounting cheeks below gear axis Z<=25 so overhead arms swing cleanly out to 90°!
        for side in (-1, 1):
            with Locations((side * 22.0, 82.0, 21.5)):
                Box(6.0, 3.0, 33.0)
        # Front thin C-frame tie strip holding the 4 horizontal M3 gear pivot pins (Y = 90.8..93.2)
        with Locations((0.0, 91.9, GEAR_Z_C)):
            Box(46.0, 2.4, 9.6)
        # Narrow bottom chin bracket connecting front tie strip back down to baseplate behind blade
        with Locations((0.0, 88.2, 23.5)):
            Box(22.0, 8.8, 3.0)
        with Locations((0.0, 91.9, 27.0)):
            Box(18.0, 2.4, 10.0)
        for gx in GEAR_XS:
            with Locations((gx, 91.9, GEAR_Z_C)):
                with Locations(Rot(90, 0, 0)):
                    Cylinder(radius=1.6, height=4.5, mode=Mode.SUBTRACT)

        # Rear axle & TT motor screws
        for side in (-1, 1):
            wx = side * (X_MOTOR_OUT + WALL_T / 2.0)
            with Locations((wx, Y_REAR_AXLE, Z_AXLE)):
                with Locations(Rot(0, 90, 0)):
                    Cylinder(radius=5.0, height=WALL_T + 2.0, mode=Mode.SUBTRACT)
            for hy, hz in ((31.0, 18.9), (41.0, 17.8)):
                with Locations((wx, hy, hz)):
                    with Locations(Rot(0, 90, 0)):
                        Cylinder(radius=1.6, height=WALL_T + 2.0, mode=Mode.SUBTRACT)

        for sx in (-5.5, 5.5):
            with Locations((sx, 68.0, (BASE_BOT_Z + BASE_TOP_Z) / 2.0)):
                Box(6.0, 5.5, 4.0, mode=Mode.SUBTRACT)
        for bx in (-20.0, 0.0, 20.0):
            with Locations((bx, 84.5, 11.0)):
                with Locations(Rot(90, 0, 0)):
                    Cylinder(radius=1.6, height=5.0, mode=Mode.SUBTRACT)

    p = bp.part
    p.label = "chassis_2wd_v3_arriba"
    p.color = Color("#475569")
    return p


def build_front_blade_v3(hole_specs) -> Solid:
    with BuildPart() as bp:
        yz_w = Plane(origin=(-X_WHEEL_OUT, 0.0, 0.0), x_dir=(0, 1, 0), z_dir=(1, 0, 0))
        with BuildSketch(yz_w):
            with BuildLine():
                Polyline(
                    (83.5, BASE_BOT_Z), (88.0, 0.5),
                    (Y_BLADE_TIP, Z_BLADE_LIP_BOT), (Y_BLADE_TIP, Z_BLADE_LIP_TOP),
                    (Y_BLADE_TOP, Z_BLADE_TOP), (83.5, 13.5), close=True,
                )
            make_face()
        extrude(amount=X_WHEEL_OUT * 2.0)

        with Locations((0.0, 84.5, 9.5)):
            Box(58.0, 2.2, 12.0)

        for sx in (-26.0, 26.0):
            sk_p = Plane(origin=(sx - 3.0, 0.0, 0.0), x_dir=(0, 1, 0), z_dir=(1, 0, 0))
            with BuildSketch(sk_p):
                with BuildLine():
                    Polyline((83.5, 3.0), (85.5, 0.0), (92.0, 0.0), (93.8, 0.55), (93.8, 2.2), (83.5, 4.0), close=True)
                make_face()
            extrude(amount=6.0)

        for sx, sy, sz, inv_n in hole_specs:
            hp = Plane(origin=(sx, sy, sz), x_dir=(1.0, 0.0, 0.0), z_dir=inv_n)
            with BuildSketch(hp.offset(-0.3)):
                Circle(radius=1.6)
            extrude(amount=4.2, mode=Mode.SUBTRACT)

        for bx in (-20.0, 0.0, 20.0):
            with Locations((bx, 84.5, 11.0)):
                with Locations(Rot(90, 0, 0)):
                    Cylinder(radius=1.6, height=5.0, mode=Mode.SUBTRACT)

    p = bp.part
    p.label = "front_blade_v3_arriba"
    p.color = Color("#DC2626")
    return p


def build_overhead_arm_blade(side: int, angle_deg: float = 0.0) -> tuple[Solid, Solid]:
    """
    Gull-wing arm + lateral beveled blade pivoting around +Y axis at (side*18.0, ARM_Y_CENTER, GEAR_Z_C).
    - STOWED (0°): rises straight UP (+Z) like samurai mantis blades (Z = 33.5..83.5 mm, X <= +/-45 mm!).
    - DEPLOYED (90°): RIGHT swings +90° (out to +X/+68..+80 mm), LEFT swings -90° (-X/-68..-80 mm),
      dropping 2 wide low flank blades down to Z ~ 13..25 mm (~160 mm span)!
    Returns (arm_solid, steel_fin_solid) already rotated & placed in world CAD coords.
    """
    px, py, pz = side * 18.0, ARM_Y_CENTER, GEAR_Z_C

    # Local XZ profile relative to pivot (0, 0), +X outward for RIGHT (+1)
    # Strut rises straight up Z=0..50, curving slightly outward to +X=16..22 mm
    arm_xz = [
        (-4.5, -3.5),
        ( 4.5, -3.5),
        (16.0, 12.0),
        (22.0, 48.0),   # top elbow at Z=81.5
        (14.0, 48.0),
        ( 9.5, 18.0),
        (-4.5,  3.5),
    ]
    # NOTE: Plane(x_dir=(1,0,0), z_dir=(0,1,0)) has local y_dir = z x x = (0,0,-1)!
    # So pass -z in local 2D coords to map +z -> WORLD +Z (straight UP when stowed)!
    pts_a = [(side * x, -z) for (x, z) in arm_xz]
    if side == -1:
        pts_a.reverse()

    fin_xz = [
        (20.5, 32.0),
        (30.0, 33.0),
        (29.0, 58.0),
        (19.5, 58.0),
        (17.5, 48.0),
        (17.5, 33.0),
    ]
    pts_f = [(side * x, -z) for (x, z) in fin_xz]
    if side == -1:
        pts_f.reverse()

    xz_plane = Plane(origin=(0.0, -ARM_Y_THICK / 2.0, 0.0), x_dir=(1.0, 0.0, 0.0), z_dir=(0.0, 1.0, 0.0))
    with BuildPart() as bp_arm:
        with BuildSketch(xz_plane):
            with BuildLine():
                Polyline(*pts_a, close=True)
            make_face()
        extrude(amount=ARM_Y_THICK)
        with BuildSketch(Plane(origin=(0.0, -4.0, 0.0), x_dir=(1, 0, 0), z_dir=(0, 1, 0))):
            Circle(radius=1.6)
        extrude(amount=8.0, mode=Mode.SUBTRACT)

    fin_plane = Plane(origin=(0.0, -7.5, 0.0), x_dir=(1.0, 0.0, 0.0), z_dir=(0.0, 1.0, 0.0))
    with BuildPart() as bp_fin:
        with BuildSketch(fin_plane):
            with BuildLine():
                Polyline(*pts_f, close=True)
            make_face()
        extrude(amount=14.0)  # wide 14 mm flanking steel scoop blade!

    arm = bp_arm.part
    fin = bp_fin.part
    # Right-hand rule around +Y: +angle turns +Z -> +X (RIGHT arm outward), -angle turns +Z -> -X (LEFT arm outward)!
    rot_y = angle_deg if side == 1 else -angle_deg
    arm = arm.rotate(Axis.Y, rot_y).translate((px, py, pz))
    fin = fin.rotate(Axis.Y, rot_y).translate((px, py, pz))
    arm.label = f"arm_up_{'left' if side == -1 else 'right'}_v3"
    arm.color = Color("#A855F7")
    fin.label = f"blade_side_{'left' if side == -1 else 'right'}_v3"
    fin.color = Color("#E2E8F0")
    return arm, fin


def build_pose(angle_deg: float = 0.0, export_files: bool = False):
    chassis = build_chassis_arriba()
    steel_blade, blade_screws, hole_specs = build_steel_blade_and_screws(
        width=2.0 * X_WHEEL_OUT,
        y_top=Y_BLADE_TOP, z_top=Z_BLADE_TOP,
        y_tip_plastic=Y_BLADE_TIP, z_tip_plastic=Z_BLADE_LIP_TOP,
        y_steel_tip=Y_STEEL_TIP, z_steel_tip=Z_STEEL_TIP,
        screw_xs=BLADE_SCREW_XS, screw_y=BLADE_SCREW_Y,
        blade_t=BLADE_T, screw_shank_len=3.9,
    )
    blade = build_front_blade_v3(hole_specs)

    x_m = (X_MOTOR_IN + X_MOTOR_OUT) / 2.0
    m_rl = v2.build_tt_motor_pitched(-x_m, -1); m_rl.label = "tt_motor_rl"
    m_rr = v2.build_tt_motor_pitched(x_m, 1);   m_rr.label = "tt_motor_rr"
    r_rl, t_rl = v2.build_silicone_wheel_pair(-1, "rl")
    r_rr, t_rr = v2.build_silicone_wheel_pair(1, "rr")
    lipo = v2.build_lipo_battery(); lipo.label = "lipo_2s"
    pcb_parts = build_populated_pcb_v2_parts(PCB_PLANE, PCB2_T, caps_horizontal=True)

    # 1x MG90S mounted longitudinally (output shaft pointing +Y toward G2 at X=-6.0, Z=33.5!)
    servo_plane = Plane(origin=(-6.0, SERVO_FACE_Y, GEAR_Z_C), x_dir=(1.0, 0.0, 0.0), z_dir=(0.0, 1.0, 0.0))
    servo_parts = build_mg90s_servo(servo_plane, "mg90s_overhead")

    gears = []
    for idx, gx in enumerate(GEAR_XS):
        gp = Plane(origin=(gx, GEAR_Y_BACK, GEAR_Z_C), x_dir=(1.0, 0.0, 0.0), z_dir=(0.0, 1.0, 0.0))
        base_phase = 15.0 if (idx % 2 == 0) else 0.0
        spin = -angle_deg if (idx % 2 == 0) else angle_deg
        g = build_spur_gear(
            gp, module=GEAR_M, teeth=GEAR_Z, width=GEAR_W, bore_d=3.2,
            phase_deg=base_phase + spin, hub_h=0.8, hub_d=7.0,
            label=f"gear_{idx+1}_12t", color_hex="#F59E0B" if idx in (0, 3) else "#FB923C",
        )
        gears.append(g)

    pins = []
    for idx, gx in enumerate(GEAR_XS):
        with BuildPart() as bp_pin:
            with Locations((gx, 87.5, GEAR_Z_C)):
                with Locations(Rot(90, 0, 0)):
                    Cylinder(radius=1.45, height=11.0)
        pin = bp_pin.part; pin.label = f"pin_{idx+1}"; pin.color = Color("#CBD5E1")
        pins.append(pin)

    arm_l, fin_l = build_overhead_arm_blade(-1, angle_deg)
    arm_r, fin_r = build_overhead_arm_blade(1, angle_deg)

    solids = [
        chassis, blade, steel_blade, *blade_screws,
        m_rl, m_rr, r_rl, r_rr, t_rl, t_rr, lipo,
        *pcb_parts, *servo_parts, *gears, *pins, arm_l, fin_l, arm_r, fin_r,
    ]
    assy = Compound(label=f"sumo_2wd_v3_arriba_{int(angle_deg)}", children=solids)

    if export_files:
        export_stl(chassis, str(OUT_DIR / "print_chassis_2wd_v3_arriba.stl"))
        export_stl(blade, str(OUT_DIR / "print_front_blade_v3_arriba.stl"))
        al0, fl0 = build_overhead_arm_blade(-1, 0.0)
        ar0, fr0 = build_overhead_arm_blade(1, 0.0)
        export_stl(al0, str(OUT_DIR / "print_arm_left_up.stl"))
        export_stl(ar0, str(OUT_DIR / "print_arm_right_up.stl"))
        export_stl(fl0, str(OUT_DIR / "print_side_blade_left.stl"))
        export_stl(fr0, str(OUT_DIR / "print_side_blade_right.stl"))
        export_stl(gears[0], str(OUT_DIR / "print_gear_12t_m1.stl"))

    return assy, {
        "chassis": chassis, "blade": blade, "lipo": lipo,
        "m_rl": m_rl, "m_rr": m_rr, "t_rl": t_rl, "t_rr": t_rr,
        "pcb": pcb_parts[0], "mp1584": pcb_parts[10], "cbulk": pcb_parts[14],
        "servo": servo_parts[0], "arm_l": arm_l, "arm_r": arm_r, "fin_l": fin_l, "fin_r": fin_r,
        "gears": gears,
    }


def main() -> None:
    stowed, sm = build_pose(0.0, export_files=True)
    bb0 = stowed.bounding_box()
    print(f"[2WD V3 ARRIBA STOWED]   X={bb0.min.X:.2f}..{bb0.max.X:.2f} ({bb0.size.X:.2f}mm) | Y={bb0.min.Y:.2f}..{bb0.max.Y:.2f} ({bb0.size.Y:.2f}mm) | Z={bb0.min.Z:.2f}..{bb0.max.Z:.2f} ({bb0.size.Z:.2f}mm)")

    deployed, dm = build_pose(90.0, export_files=False)
    bb1 = deployed.bounding_box()
    print(f"[2WD V3 ARRIBA DEPLOYED] X={bb1.min.X:.2f}..{bb1.max.X:.2f} ({bb1.size.X:.2f}mm) | Y={bb1.min.Y:.2f}..{bb1.max.Y:.2f} ({bb1.size.Y:.2f}mm) | Z={bb1.min.Z:.2f}..{bb1.max.Z:.2f} ({bb1.size.Z:.2f}mm)")

    export_step(stowed, str(OUT_DIR / "sumo_2wd_v3_arriba_stowed.step"))
    export_step(deployed, str(OUT_DIR / "sumo_2wd_v3_arriba_deployed.step"))

    pairs = [
        ("pcb", sm["pcb"], "m_rl", sm["m_rl"]),
        ("pcb", sm["pcb"], "m_rr", sm["m_rr"]),
        ("pcb", sm["pcb"], "servo", sm["servo"]),
        ("mp1584", sm["mp1584"], "servo", sm["servo"]),
        ("cbulk", sm["cbulk"], "m_rr", sm["m_rr"]),
        ("servo", sm["servo"], "lipo", sm["lipo"]),
        ("servo", sm["servo"], "m_rl", sm["m_rl"]),
        ("servo", sm["servo"], "m_rr", sm["m_rr"]),
        ("arm_l_stowed", sm["arm_l"], "chassis", sm["chassis"]),
        ("arm_r_stowed", sm["arm_r"], "chassis", sm["chassis"]),
        ("arm_l_stowed", sm["arm_l"], "pcb", sm["pcb"]),
        ("arm_r_stowed", sm["arm_r"], "pcb", sm["pcb"]),
        ("fin_l_stowed", sm["fin_l"], "pcb", sm["pcb"]),
        ("fin_r_stowed", sm["fin_r"], "pcb", sm["pcb"]),
        ("arm_l_deployed", dm["arm_l"], "chassis", dm["chassis"]),
        ("arm_r_deployed", dm["arm_r"], "chassis", dm["chassis"]),
        ("fin_l_deployed", dm["fin_l"], "blade", dm["blade"]),
        ("fin_r_deployed", dm["fin_r"], "blade", dm["blade"]),
        ("g1_g2", sm["gears"][0], "g2", sm["gears"][1]),
        ("g2_g3", sm["gears"][1], "g3", sm["gears"][2]),
        ("g3_g4", sm["gears"][2], "g4", sm["gears"][3]),
    ]
    hits = audit_interferences(pairs, tol_mm3=0.5)
    print(f"[2WD V3 ARRIBA INTERFERENCE AUDIT] {len(hits)} hits:")
    for a, b, v in hits:
        print(f"  HIT: {a} <-> {b} = {v:.2f} mm^3")

    render_assembly_views(stowed.children, OUT_DIR / "views_stowed.png",
                          f"Mini-Sumo V3 2WD Brazos Arriba (Cerrado: {bb0.size.X:.1f} x {bb0.size.Y:.1f} x {bb0.size.Z:.1f} mm)")
    render_assembly_views(deployed.children, OUT_DIR / "views_deployed.png",
                          f"Mini-Sumo V3 2WD Brazos Arriba (Cuchillas 90°: {bb1.size.X:.1f} x {bb1.size.Y:.1f} mm)")
    render_assembly_views(stowed.children, OUT_DIR / "section_cut.png",
                          "Mini-Sumo V3 2WD Brazos Arriba — Corte (X <= 0)", section_x=0.0)
    print("[2WD V3 ARRIBA] Complete!")


if __name__ == "__main__":
    main()
