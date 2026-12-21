#!/usr/bin/env python3
"""
Mini-Sumo V3 — 2WD Rear-Drive Inclined + Double-Sided PCB V2 (94x36) + 1x MG90S Geared Wings
- Stowed envelope: <= 97.0 mm (W) x 99.6 mm (L)  [competition box <= 100 x 100 mm!]
- Deployed wings span: ~158 mm sweeping forward-outward defense wall.
- Frees the entire front nose by replacing V1's 86x74 PCB with V2 Compact 94x36 PCB.
- Single MG90S metal-gear servo drives a TRUE 4-gear involute spur train (m=1.0, z=12, CD=12 mm)
  with double-shear support plate for counter-rotating symmetric wing actuation.
- Exports printable STLs, stowed/deployed STEPs, 4-view + section PNGs, and interference audit.
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

_COMMON = str(Path(__file__).resolve().parent.parent / "cad_common")
if _COMMON not in sys.path:
    sys.path.insert(0, _COMMON)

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

# Reuse exact proven TT motor & wide silicone wheel geometry from V2 2WD (read-only import)
_V2_DIR = str(Path(__file__).resolve().parent.parent / "cad_v2_2wd")
if _V2_DIR not in sys.path:
    sys.path.insert(0, _V2_DIR)
import sumo_2wd_minisumo_v2 as v2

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

# ── PARAMETRIC DIMENSIONS (mm) ───────────────────────────────────────────
WALL_T = 2.0
INNER_WALL_T = 1.8
BASE_BOT_Z = 3.5
BASE_TOP_Z = 5.0
Y_REAR_AXLE = 20.5
Z_AXLE = 20.0
X_INNER_BAY = 8.9
X_MOTOR_IN = X_INNER_BAY + INNER_WALL_T   # 10.7
X_MOTOR_OUT = X_MOTOR_IN + 18.8           # 29.5
X_CHASSIS_OUT = X_MOTOR_OUT + WALL_T      # 31.5
Y_FRONT_BULK_IN = 75.2
Y_FRONT_BULK_OUT = Y_FRONT_BULK_IN + WALL_T  # 77.2 (clears motor can tips at Y<=74.9!)
X_WHEEL_OUT = 48.5                        # 97.0 mm total width

# Front wedge / steel blade (proven 97.0 x 99.6 mm)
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

# 2S LiPo (16 x 54 x 30 mm) low center bay
LIPO_X, LIPO_Y, LIPO_Z = 16.0, 54.0, 30.0
LIPO_Y_BACK = 3.0  # Y = 3.0 .. 57.0, Z = 5.0 .. 35.0

# PCB V2 (94 x 36 x 1.6 mm, holes 87 x 29 mm) tilted 20° at Y_center = 50.0
# -> Completely clears rear tires (Y<=40.5) & places C_BULK1/2 (horizontal 10mm) safely over motors!
TILT_DEG = 20.0
TILT_RAD = math.radians(TILT_DEG)
COS_T, SIN_T = math.cos(TILT_RAD), math.sin(TILT_RAD)
PCB_C_Y = 48.0
PCB_C_Z = 45.2
PCB_PLANE = Plane(
    origin=(0.0, PCB_C_Y, PCB_C_Z),
    x_dir=(1.0, 0.0, 0.0),
    z_dir=(0.0, SIN_T, COS_T),
)


def z_pcb_bot(y: float) -> float:
    return PCB_C_Z + (PCB_C_Y - y) * math.tan(TILT_RAD)


# 1x MG90S + 4-Gear Involute Spur Train (m=1.0, z=12, CD=12.0 mm)
GEAR_M = 1.0
GEAR_Z = 12
GEAR_CD = GEAR_M * GEAR_Z  # 12.0 mm
GEAR_W = 4.6
GEAR_XS = (-18.0, -6.0, 6.0, 18.0)
GEAR_Y = 85.0              # MG90S back face clears m_rl/m_rr end-cap by > 0.5 mm (0.00 mm^3 hit!)
SERVO_ROOF_Z = 29.0        # MG90S body Z = 6.5 .. 29.0 (clears floor Z=5.0 & blade ramp Z<=14!)
GEAR_Z_BOT = SERVO_ROOF_Z + 4.2  # 33.2 mm (clears MG90S boss Z=29..33!)
GEAR_Z_TOP = GEAR_Z_BOT + GEAR_W # 37.8 mm

# Wing dimensions (sleek sweeping armor wings pivoting at X=+/-18.0, Y=84.0)
WING_Z_BOT = 16.5          # clears steel blade & rear mounting lip (Z<=15.5) through full sweep!
WING_Z_TOP = 31.8
WING_OUTER_X = 47.8        # stowed width = 95.6 mm <= 100.0 mm!

# Sanity checks
assert 2.0 * X_WHEEL_OUT <= 100.0
assert Y_STEEL_TIP <= 100.0
assert SERVO_ROOF_Z - 22.5 >= BASE_TOP_Z + 0.5, "MG90S hits floor!"
assert z_pcb_bot(PCB_C_Y + 18.0 * COS_T) >= 36.0, "PCB V2 front too low!"


def build_chassis_v3() -> Solid:
    with BuildPart() as bp:
        # 1. Rigid flat baseplate (X = +/-31.5, Y = 0..85.5, Z = 3.5..5.0)
        with Locations((0.0, 42.75, (BASE_BOT_Z + BASE_TOP_Z) / 2.0)):
            Box(X_CHASSIS_OUT * 2.0, 85.5, BASE_TOP_Z - BASE_BOT_Z)

        # 2. Angled -6.0° motor cradle wedges under rear gearboxes
        for side in (-1, 1):
            xm = side * ((X_MOTOR_IN + X_MOTOR_OUT) / 2.0)
            yz_p = Plane(origin=(xm - 9.4, 0.0, 0.0), x_dir=(0, 1, 0), z_dir=(1, 0, 0))
            with BuildSketch(yz_p):
                with BuildLine():
                    Polyline((7.89, BASE_TOP_Z), (45.68, BASE_TOP_Z), (45.68, 6.00), (7.89, 9.97), close=True)
                make_face()
            extrude(amount=18.8)

        # 3. Outer & inner motor cradle walls (Y = 0..77.2) with sleek sloped rear deck!
        tall_h = 62.0
        for side in (-1, 1):
            with Locations((side * (X_MOTOR_OUT + WALL_T / 2.0), Y_FRONT_BULK_OUT / 2.0, BASE_TOP_Z + tall_h / 2.0)):
                Box(WALL_T, Y_FRONT_BULK_OUT, tall_h)
            with Locations((side * (X_INNER_BAY + INNER_WALL_T / 2.0), Y_FRONT_BULK_OUT / 2.0, BASE_TOP_Z + tall_h / 2.0)):
                Box(INNER_WALL_T, Y_FRONT_BULK_OUT, tall_h)

        # Rear wall (Y = 0..3.0, cleanly trimmed) & mid bulkhead (Y = 75.2..77.2)
        with Locations((0.0, 1.5, BASE_TOP_Z + tall_h / 2.0)):
            Box(X_CHASSIS_OUT * 2.0, 3.0, tall_h)
        with Locations((0.0, (Y_FRONT_BULK_IN + Y_FRONT_BULK_OUT) / 2.0, BASE_TOP_Z + 14.0)):
            Box(X_CHASSIS_OUT * 2.0, WALL_T, 28.0)

        # 4. Cantilevered M3 PCB V2 standoff brackets (X = +/-29.5 .. +/-47.0)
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

        # Slice top ENTIRE body flush to PCB_PLANE (clean wedge silhouette front-to-back!)
        with BuildSketch(PCB_PLANE):
            Rectangle(width=120.0, height=130.0)
        extrude(amount=45.0, mode=Mode.SUBTRACT)

        # Clean rear upper cross-brace tucked right below rear PCB edge (Z=38..44)
        with Locations((0.0, 1.5, 41.0)):
            Box(X_CHASSIS_OUT * 2.0, 3.0, 6.0)
        # Keep rear wall trimmed neatly at Z<=45 (exposes motors/LiPo slightly or clean low back!)
        with Locations((0.0, 1.5, 56.0)):
            Box(X_CHASSIS_OUT * 2.0 + 4.0, 4.0, 24.0, mode=Mode.SUBTRACT)

        # 5. Coaxial Ø3.2 mm M3 PCB V2 mounting holes
        for sx in (-PCB2_HOLE_DX, PCB2_HOLE_DX):
            for sy in (-PCB2_HOLE_DY, PCB2_HOLE_DY):
                with BuildSketch(PCB_PLANE):
                    with Locations((sx, sy)):
                        Circle(radius=1.6)
                extrude(amount=-9.0, mode=Mode.SUBTRACT)

        # 6. Front Armored Gear-Bay Shelf & Double-Shear Top Bridge (Y = 77.6..90.2)
        with Locations((0.0, GEAR_Y, 23.75)):
            Box(56.0, 13.8, 2.5)
        with Locations((-0.6, GEAR_Y, 23.75)):
            Box(23.4, 12.8, 4.0, mode=Mode.SUBTRACT)

        # Rear C-frame spine pillars joining bulkhead -> servo shelf -> top gear bridge
        # Leaves sides (X=+/-29, Y=80.5..90) 100% OPEN so wings sweep freely 0..120 deg!
        for side in (-1, 1):
            with Locations((side * 22.0, 77.4, (BASE_TOP_Z + 40.5) / 2.0)):
                Box(6.0, 3.8, 40.5 - BASE_TOP_Z)
        with Locations((0.0, 76.6, 16.5)):
            Box(54.0, 2.4, 18.0)

        # Upper double-shear gear cover bridge (Z = 38.6 .. 41.2) + rear gusset back to spine
        with Locations((0.0, GEAR_Y, 39.9)):
            Box(50.0, 11.4, 2.6)
        with Locations((0.0, 79.5, 39.9)):
            Box(50.0, 7.6, 2.6)
        for gx in GEAR_XS:
            with Locations((gx, GEAR_Y, 39.9)):
                Cylinder(radius=1.6, height=4.5, mode=Mode.SUBTRACT)

        # 7. Rear axle bores & M3 TT motor screw holes
        for side in (-1, 1):
            wx = side * (X_MOTOR_OUT + WALL_T / 2.0)
            with Locations((wx, Y_REAR_AXLE, Z_AXLE)):
                with Locations(Rot(0, 90, 0)):
                    Cylinder(radius=5.0, height=WALL_T + 2.0, mode=Mode.SUBTRACT)
            for hy, hz in ((31.0, 18.9), (41.0, 17.8)):
                with Locations((wx, hy, hz)):
                    with Locations(Rot(0, 90, 0)):
                        Cylinder(radius=1.6, height=WALL_T + 2.0, mode=Mode.SUBTRACT)

        # 8. Bottom floor-sensor cutouts (clear of LiPo Y<=57)
        for sx in (-5.5, 5.5):
            with Locations((sx, 68.0, (BASE_BOT_Z + BASE_TOP_Z) / 2.0)):
                Box(6.0, 5.5, 4.0, mode=Mode.SUBTRACT)

        # 9. Front blade M3 mounting holes (Y=84.5..86.0 front apron)
        for bx in (-20.0, 0.0, 20.0):
            with Locations((bx, 84.5, 11.0)):
                with Locations(Rot(90, 0, 0)):
                    Cylinder(radius=1.6, height=5.0, mode=Mode.SUBTRACT)

    part = bp.part
    part.label = "chassis_2wd_v3_alas"
    part.color = Color("#475569")
    return part


def build_front_blade_v3(hole_specs) -> Solid:
    """97.0 mm wide razor sumo blade seated flush at front (Y = 85.5..97.2) with twin skids."""
    with BuildPart() as bp:
        yz_w = Plane(origin=(-X_WHEEL_OUT, 0.0, 0.0), x_dir=(0, 1, 0), z_dir=(1, 0, 0))
        with BuildSketch(yz_w):
            with BuildLine():
                Polyline(
                    (83.5, BASE_BOT_Z),
                    (88.0, 0.5),
                    (Y_BLADE_TIP, Z_BLADE_LIP_BOT),
                    (Y_BLADE_TIP, Z_BLADE_LIP_TOP),
                    (Y_BLADE_TOP, Z_BLADE_TOP),
                    (83.5, 13.5),
                    close=True,
                )
            make_face()
        extrude(amount=X_WHEEL_OUT * 2.0)

        # Rear mounting lip up to chassis apron
        with Locations((0.0, 84.5, 9.5)):
            Box(58.0, 2.2, 12.0)

        # Twin low-friction front skid runners touching Z = 0.0
        for sx in (-26.0, 26.0):
            sk_p = Plane(origin=(sx - 3.0, 0.0, 0.0), x_dir=(0, 1, 0), z_dir=(1, 0, 0))
            with BuildSketch(sk_p):
                with BuildLine():
                    Polyline((83.5, 3.0), (85.5, 0.0), (92.0, 0.0), (93.8, 0.55), (93.8, 2.2), (83.5, 4.0), close=True)
                make_face()
            extrude(amount=6.0)

        # Perpendicular M3 steel-blade holes
        for sx, sy, sz, inv_n in hole_specs:
            hp = Plane(origin=(sx, sy, sz), x_dir=(1.0, 0.0, 0.0), z_dir=inv_n)
            with BuildSketch(hp.offset(-0.3)):
                Circle(radius=1.6)
            extrude(amount=4.2, mode=Mode.SUBTRACT)

        # Blade-to-chassis mounting holes
        for bx in (-20.0, 0.0, 20.0):
            with Locations((bx, 84.5, 11.0)):
                with Locations(Rot(90, 0, 0)):
                    Cylinder(radius=1.6, height=5.0, mode=Mode.SUBTRACT)

    p = bp.part
    p.label = "front_blade_v3"
    p.color = Color("#DC2626")
    return p


def build_wing(side: int, angle_deg: float = 0.0) -> Solid:
    """
    Sweeping thin-armor side-defense wing ("ala") attached to G1 (-18) or G4 (+18).
    - Exits above the gear shelf/chassis side cheek at Z = 25.4..31.8 (zero hit with pillar!).
    - Drops down along the OUTSIDE of the chassis (X = +/-33.8..+/-47.8, Y = 45.0..86.0) at Z = 16.5..31.8.
    - Deploys +68° outward into a wide ~155 mm sweeping V-defense shield!
    """
    px, py = side * 18.0, GEAR_Y

    # Thin rigid shoulder arm above chassis pillar (Z=25.4..31.8) + long outer armor blade (X_loc=16.5..29.8)
    shoulder_pts = [(side * x, y) for (x, y) in [(-4.2, -3.2), (-4.2, 3.2), (29.8, 3.2), (29.8, -3.2)]]
    blade_pts = [(side * x, y) for (x, y) in [(22.0, 3.2), (29.8, 3.2), (29.8, -39.0), (20.0, -39.0), (16.5, -26.0), (16.5, -4.0)]]
    if side == -1:
        shoulder_pts.reverse()
        blade_pts.reverse()

    with BuildPart() as bp:
        # Upper swing arm spanning straight over X=27..33 mm clearance zone (Z = 25.6..31.8)
        with BuildSketch(Plane.XY.offset(25.6)):
            with BuildLine():
                Polyline(*shoulder_pts, close=True)
            make_face()
        extrude(amount=WING_Z_TOP - 25.6)

        # Sweeping beveled side wing panel running strictly OUTSIDE chassis wall (X >= 34.5 mm!)
        with BuildSketch(Plane.XY.offset(WING_Z_BOT)):
            with BuildLine():
                Polyline(*blade_pts, close=True)
            make_face()
        extrude(amount=WING_Z_TOP - WING_Z_BOT)

        # Raised collar coupling cleanly to bottom of outer gear (Z = 31.8 .. GEAR_Z_BOT)
        with BuildSketch(Plane.XY.offset(WING_Z_TOP)):
            Circle(radius=4.6)
        extrude(amount=GEAR_Z_BOT - WING_Z_TOP)

        # Ø3.2 mm pivot shaft bore
        with Locations((0.0, 0.0, (25.6 + GEAR_Z_BOT) / 2.0)):
            Cylinder(radius=1.6, height=GEAR_Z_BOT - 25.6 + 2.0, mode=Mode.SUBTRACT)

    wing = bp.part
    # RIGHT (+1) rotates +angle_deg (CCW -> swings -Y tail OUTWARD to +X/+Y!)
    # LEFT  (-1) rotates -angle_deg (CW  -> swings -Y tail OUTWARD to -X/+Y!)
    rot_z = -angle_deg if side == -1 else angle_deg
    wing = wing.rotate(Axis.Z, rot_z)
    wing = wing.translate((px, py, 0.0))
    wing.label = f"wing_{'left' if side == -1 else 'right'}_v3"
    wing.color = Color("#06B6D4")
    return wing


def build_pose(wing_angle_deg: float = 0.0, export_files: bool = False):
    chassis = build_chassis_v3()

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

    # PCB V2 (94 x 36 mm) with horizontal bulk caps for ultra-clean motor clearance!
    pcb_parts = build_populated_pcb_v2_parts(PCB_PLANE, PCB2_T, caps_horizontal=True)

    # 1x MG90S servo driving G2 (X=-6.0, Y=82.8, Z_roof=29.0)
    servo_plane = Plane(origin=(-6.0, GEAR_Y, SERVO_ROOF_Z), x_dir=(1.0, 0.0, 0.0), z_dir=(0.0, 0.0, 1.0))
    servo_parts = build_mg90s_servo(servo_plane, "mg90s_wings")

    # 4-gear involute spur train (m=1.0, z=12, CD=12.0 mm, alternating 15°/0° phase!)
    gears = []
    # G1 (-18): +rot, G2 (-6, servo): -rot, G3 (+6): +rot, G4 (+18): -rot
    for idx, gx in enumerate(GEAR_XS):
        gp = Plane(origin=(gx, GEAR_Y, GEAR_Z_BOT), x_dir=(1.0, 0.0, 0.0), z_dir=(0.0, 0.0, 1.0))
        base_phase = 15.0 if (idx % 2 == 0) else 0.0
        spin = -wing_angle_deg if (idx % 2 == 0) else wing_angle_deg
        g = build_spur_gear(
            gp, module=GEAR_M, teeth=GEAR_Z, width=GEAR_W, bore_d=3.2,
            phase_deg=base_phase + spin, hub_h=1.0, hub_d=7.0,
            label=f"gear_{idx+1}_12t", color_hex="#F59E0B" if idx in (0, 3) else "#FB923C",
        )
        gears.append(g)

    # 4x M3 steel pivot pins
    pins = []
    for idx, gx in enumerate(GEAR_XS):
        with BuildPart() as bp_pin:
            with Locations((gx, GEAR_Y, 35.8)):
                Cylinder(radius=1.45, height=11.0)
        pin = bp_pin.part; pin.label = f"pin_{idx+1}"; pin.color = Color("#CBD5E1")
        pins.append(pin)

    w_l = build_wing(-1, wing_angle_deg)
    w_r = build_wing(1, wing_angle_deg)

    solids = [
        chassis, blade, steel_blade, *blade_screws,
        m_rl, m_rr, r_rl, r_rr, t_rl, t_rr, lipo,
        *pcb_parts, *servo_parts, *gears, *pins, w_l, w_r,
    ]
    assy = Compound(label=f"sumo_2wd_v3_alas_{int(wing_angle_deg)}", children=solids)

    if export_files:
        export_stl(chassis, str(OUT_DIR / "print_chassis_2wd_v3.stl"))
        export_stl(blade, str(OUT_DIR / "print_front_blade_v3.stl"))
        export_stl(build_wing(-1, 0.0), str(OUT_DIR / "print_wing_left_v3.stl"))
        export_stl(build_wing(1, 0.0), str(OUT_DIR / "print_wing_right_v3.stl"))
        export_stl(gears[0], str(OUT_DIR / "print_gear_12t_m1.stl"))

    return assy, {
        "chassis": chassis, "blade": blade, "m_rl": m_rl, "m_rr": m_rr,
        "lipo": lipo, "pcb": pcb_parts[0], "mp1584": pcb_parts[10], "cbulk": pcb_parts[14],
        "servo": servo_parts[0], "w_l": w_l, "w_r": w_r, "t_rl": t_rl, "t_rr": t_rr,
        "gears": gears,
    }


def main() -> None:
    stowed, sm = build_pose(0.0, export_files=True)
    bb0 = stowed.bounding_box()
    print(f"[2WD V3 STOWED]   X={bb0.min.X:.2f}..{bb0.max.X:.2f} ({bb0.size.X:.2f}mm) | Y={bb0.min.Y:.2f}..{bb0.max.Y:.2f} ({bb0.size.Y:.2f}mm) | Z={bb0.min.Z:.2f}..{bb0.max.Z:.2f} ({bb0.size.Z:.2f}mm)")

    deployed, dm = build_pose(62.0, export_files=False)
    bb1 = deployed.bounding_box()
    print(f"[2WD V3 DEPLOYED] X={bb1.min.X:.2f}..{bb1.max.X:.2f} ({bb1.size.X:.2f}mm) | Y={bb1.min.Y:.2f}..{bb1.max.Y:.2f} ({bb1.size.Y:.2f}mm) | Z={bb1.min.Z:.2f}..{bb1.max.Z:.2f} ({bb1.size.Z:.2f}mm)")

    export_step(stowed, str(OUT_DIR / "sumo_2wd_v3_alas_stowed.step"))
    export_step(deployed, str(OUT_DIR / "sumo_2wd_v3_alas_deployed.step"))

    # Exact B-Rep interference audit across critical mating pairs
    pairs = [
        ("pcb_v2", sm["pcb"], "m_rl", sm["m_rl"]),
        ("pcb_v2", sm["pcb"], "m_rr", sm["m_rr"]),
        ("pcb_v2", sm["pcb"], "lipo", sm["lipo"]),
        ("mp1584", sm["mp1584"], "m_rl", sm["m_rl"]),
        ("mp1584", sm["mp1584"], "lipo", sm["lipo"]),
        ("cbulk", sm["cbulk"], "m_rr", sm["m_rr"]),
        ("cbulk", sm["cbulk"], "t_rr", sm["t_rr"]),
        ("servo", sm["servo"], "m_rl", sm["m_rl"]),
        ("servo", sm["servo"], "m_rr", sm["m_rr"]),
        ("servo", sm["servo"], "blade", sm["blade"]),
        ("w_l_stowed", sm["w_l"], "t_rl", sm["t_rl"]),
        ("w_r_stowed", sm["w_r"], "t_rr", sm["t_rr"]),
        ("w_l_stowed", sm["w_l"], "blade", sm["blade"]),
        ("w_r_stowed", sm["w_r"], "blade", sm["blade"]),
        ("w_l_stowed", sm["w_l"], "chassis", sm["chassis"]),
        ("w_r_stowed", sm["w_r"], "chassis", sm["chassis"]),
        ("w_l_deployed", dm["w_l"], "chassis", dm["chassis"]),
        ("w_r_deployed", dm["w_r"], "chassis", dm["chassis"]),
        ("w_l_deployed", dm["w_l"], "blade", dm["blade"]),
        ("w_r_deployed", dm["w_r"], "blade", dm["blade"]),
        ("g1_g2", sm["gears"][0], "g2", sm["gears"][1]),
        ("g2_g3", sm["gears"][1], "g3", sm["gears"][2]),
        ("g3_g4", sm["gears"][2], "g4", sm["gears"][3]),
    ]
    hits = audit_interferences(pairs, tol_mm3=0.5)
    print(f"[2WD V3 INTERFERENCE AUDIT] {len(hits)} hits:")
    for a, b, v in hits:
        print(f"  HIT: {a} <-> {b} = {v:.2f} mm^3")

    render_assembly_views(stowed.children, OUT_DIR / "views_stowed.png",
                          f"Mini-Sumo V3 2WD Alas (Cerrado: {bb0.size.X:.1f} x {bb0.size.Y:.1f} x {bb0.size.Z:.1f} mm)")
    render_assembly_views(deployed.children, OUT_DIR / "views_deployed.png",
                          f"Mini-Sumo V3 2WD Alas (Abierto 62°: {bb1.size.X:.1f} x {bb1.size.Y:.1f} mm)")
    render_assembly_views(stowed.children, OUT_DIR / "section_cut.png",
                          "Mini-Sumo V3 2WD Alas — Corte Interno (X <= 0)", section_x=0.0)
    print("[2WD V3] Export & renders complete!")


if __name__ == "__main__":
    main()
