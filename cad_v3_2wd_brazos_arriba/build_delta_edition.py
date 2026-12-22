#!/usr/bin/env python3
"""
Mini-Sumo V3 Arriba — DELTA Anáhuac Querétaro Stealth Edition (Build123d CAD)
- Keeps original chassis, PCB V2 (94x36 mm tilted 20°), LiPo 2S, TT motors, MG90S & 4-gear train
  100% compatible (reuses `sumo_2wd_v3_brazos_arriba.py`).
- Adds a removable, 3D-printable, hollow-shell aggressive stealth armor canopy (`print_delta_armor_shell.stl`)
  that COMPLETELY encloses the exposed PCB V2, TB6612, ESP32-C3, JBAT screws, LiPo, motors & MG90S!
- Sculpted matte-obsidian (#14171D) faceted armor + DELTA blazing orange (#F95F00) louvers, brow fangs,
  twin dorsal spoiler shark-fins, and a raised beveled hood plaque carrying the UV-mapped
  DELTA · Robótica Anáhuac Querétaro logo (`delta_logo_tex.png`).
- Replaces purple stick arms & boxy bricks with aggressive matte-obsidian/orange tapered arms
  (-11 mm shorter) and swept beveled titanium scythe side-blades (-5.5 mm setback, +2.5 mm floor clearance).
- Strictly <= 100 x 100 mm stowed envelope, 0 B-Rep interference hits!
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter, ImageOps

OUT_DIR = Path(__file__).resolve().parent
_COMMON = str(OUT_DIR.parent / "cad_common")
if _COMMON not in sys.path:
    sys.path.insert(0, _COMMON)
_V2_DIR = str(OUT_DIR.parent / "cad_v2_2wd")
if _V2_DIR not in sys.path:
    sys.path.insert(0, _V2_DIR)
if str(OUT_DIR) not in sys.path:
    sys.path.insert(0, str(OUT_DIR))

import sumo_2wd_minisumo_v2 as v2
import sumo_2wd_v3_brazos_arriba as base
from sumo_hardware_3d import build_steel_blade_and_screws
from sumo_v2_hardware import (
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
    loft,
    make_face,
)

# Color Palette — matched directly to DELTA Anáhuac Querétaro logo!
COL_OBSIDIAN = "#14171D"   # Primary matte stealth armor
COL_GUNMETAL = "#252B36"   # Secondary structural chassis / armor ribs
COL_ORANGE = "#F95F00"     # DELTA blazing racing orange
COL_BLADE_TI = "#D1D9E6"   # Brushed titanium/steel blade edge

# Armored Canopy Crest Plane (raised +3.5 mm above PCB V2/JBAT/ESP32 — ZERO poking through!)
# Rear edge Y=12 mm -> Z=80.5 mm; Front crest Y=72 mm -> Z=64.5 mm (clears ESP32 Z=62.2 @ Y=67 & JBAT Z=64.2 @ Y=38!)
DECK_Y0, DECK_Z0 = 12.0, 80.5
DECK_Y1, DECK_Z1 = 72.0, 64.5
DECK_SLOPE_RAD = math.atan2(DECK_Z0 - DECK_Z1, DECK_Y1 - DECK_Y0)
DECK_SLOPE_DEG = math.degrees(DECK_SLOPE_RAD)
COS_D, SIN_D = math.cos(DECK_SLOPE_RAD), math.sin(DECK_SLOPE_RAD)
DECK_CY = 0.5 * (DECK_Y0 + DECK_Y1)  # 42.0
DECK_CZ = 0.5 * (DECK_Z0 + DECK_Z1)  # 69.5
DECK_PLANE = Plane(origin=(0.0, DECK_CY, DECK_CZ), x_dir=(1.0, 0.0, 0.0), z_dir=(0.0, SIN_D, COS_D))


def prepare_delta_logo_texture(src_png: Path, dst_png: Path, size: int = 1024) -> Path:
    """Upscale & sharpen the user's DELTA logo onto a crisp orange-bordered 1024x1024 badge."""
    im = Image.open(src_png).convert("RGBA")
    bg = Image.new("RGBA", im.size, (249, 95, 0, 255))
    bg.alpha_composite(im)
    rgb = bg.convert("RGB")
    rgb = rgb.resize((size, size), Image.Resampling.LANCZOS)
    rgb = rgb.filter(ImageFilter.UnsharpMask(radius=1.8, percent=135, threshold=2))
    rgb = ImageOps.expand(rgb.crop((14, 14, size - 14, size - 14)), border=14, fill=(20, 23, 29))
    rgb.save(dst_png, "PNG")
    return dst_png


def _build_delta_armor_shell() -> tuple[Solid, list[Solid]]:
    """
    Closed, menacing stealth canopy covering PCB V2, ESP32-C3, TB6612, JBAT, LiPo,
    TT motors, and MG90S servo. NO gaping side windows, NO roof poke-through!
    Stays strictly inside X=[-48.2,+48.2], Y=[0.0,83.2] (zero interference with arms/gears/tires).
    """
    with BuildPart() as bp:
        # Extrude full-width 96.4 mm (X=-48.2..+48.2) solid side profile, hollow cleanly inside!
        # Wait: keep 1.9 mm thick outer skin (walls strictly OUTSIDE PCB X=±47.0? Actually PCB fits inside X=[-47.0,+47.0],
        # so putting shell X=[-48.5,+48.5] = 97.0 mm legal width wraps cleanly outside the PCB edges with 1.5 mm walls!)
        side_yz = Plane(origin=(-48.5, 0.0, 0.0), x_dir=(0.0, 1.0, 0.0), z_dir=(1.0, 0.0, 0.0))
        with BuildSketch(side_yz):
            with BuildLine():
                Polyline(
                    (0.0, 34.5),     # rear skirt bottom (clears Ø32 mm wheel top Z=32 mm + 2.5 mm!)
                    (0.0, 74.5),     # fierce armored tail
                    (4.5, 83.0),     # sharp rear spoiler apex
                    (12.0, 80.5),    # start of flat armored logo crest
                    (72.0, 64.5),    # front edge of logo crest (clears ESP32 Z=62.2!)
                    (75.5, 56.5),    # stepped stealth brow
                    (83.2, 43.2),    # aggressive front visor nose (1.4 mm clear of Y=84.6 arm/gears!)
                    (83.2, 40.6),    # visor lip (clears MG90S Z=39.6 & gears Z=40.4!)
                    (74.0, 40.6),    # underside above MG90S
                    (72.5, 42.2),
                    (72.5, 34.5),    # front cheek bottom behind MG90S side
                    (0.0, 34.5),
                    close=True,
                )
            make_face()
        extrude(amount=97.0)

        # Hollow inner electronics bay cleanly (1.4 mm armored side skins X=±47.1..±48.5 — wraps OUTSIDE PCB!)
        inner_yz = Plane(origin=(-47.1, 0.0, 0.0), x_dir=(0.0, 1.0, 0.0), z_dir=(1.0, 0.0, 0.0))
        with BuildSketch(inner_yz):
            with BuildLine():
                Polyline(
                    (2.2, 34.0),
                    (2.2, 72.5),
                    (6.0, 79.5),
                    (12.5, 78.0),
                    (70.5, 62.5),    # +1.8 mm clear above ESP32 (62.2 @ Y=67) & JBAT (64.2 @ Y=38 -> inner=71.2!)
                    (73.5, 54.0),
                    (81.0, 42.2),
                    (81.0, 40.0),
                    (70.0, 40.0),
                    (70.0, 34.0),
                    close=True,
                )
            make_face()
        extrude(amount=94.2, mode=Mode.SUBTRACT)

        # Subtle rear chassis top clearance inside Y=0..3.4 so canopy snaps flush over rear chassis wall
        with Locations((0.0, 1.7, 49.0)):
            Box(95.0, 3.6, 31.0, mode=Mode.SUBTRACT)

        # Open clean underside pocket across MG90S + chassis outer wall (|X| <= 33), keeping outer PCB corners shielded!
        with Locations((0.0, 76.0, 37.5)):
            Box(66.0, 16.0, 7.6, mode=Mode.SUBTRACT)

        # Trim front side cheek corners at |X|>29, Y=74..84 so gears/arms swing freely with 0 hits!
        for side in (-1, 1):
            with Locations((side * 39.5, 79.5, 45.0)):
                Box(21.0, 13.0, 20.0, mode=Mode.SUBTRACT)

        # Rear switch / USB-C access window (small recessed tail port!)
        with Locations((0.0, 0.5, 56.0)):
            Box(14.0, 6.0, 10.0, mode=Mode.SUBTRACT)

        # Narrow fierce diagonal shark-gill exhaust slits along side cheeks (1.6 mm thin slits!)
        for side in (-1, 1):
            for ly, lz in ((20.0, 60.0), (32.0, 56.5), (44.0, 53.0), (56.0, 49.5)):
                with Locations((side * 48.0, ly, lz)):
                    with Locations(Rot(35, 0, 0)):
                        Box(2.4, 1.8, 12.0, mode=Mode.SUBTRACT)

        # Aggressive visor intake slit flush on outer brow nose (glaring straight forward!)
        with Locations((0.0, 82.2, 43.8)):
            Box(36.0, 4.0, 2.2, mode=Mode.SUBTRACT)

    shell = bp.part

    accents: list[Solid] = []
    # Twin aggressive blazing-orange rear dorsal shark-fins (swept back!)
    for side in (-1, 1):
        with BuildPart() as bp_fin:
            yz_f = Plane(origin=(side * 34.0 - 1.8, 0.0, 0.0), x_dir=(0, 1, 0), z_dir=(1, 0, 0))
            with BuildSketch(yz_f):
                with BuildLine():
                    Polyline((1.5, 76.0), (4.0, 90.0), (16.0, 79.2), (20.0, 77.5), close=True)
                make_face()
            extrude(amount=3.6)
        f = bp_fin.part
        f.label = f"delta_fin_{'l' if side < 0 else 'r'}"
        f.color = Color(COL_ORANGE)
        accents.append(f)

    # Twin sharp front brow fangs hugging the stealth visor (clear of bezel!)
    for side in (-1, 1):
        with BuildPart() as bp_fang:
            yz_fg = Plane(origin=(side * 22.0 - 2.2, 0.0, 0.0), x_dir=(0, 1, 0), z_dir=(1, 0, 0))
            with BuildSketch(yz_fg):
                with BuildLine():
                    Polyline((73.0, 61.5), (83.6, 44.0), (80.5, 42.0), (72.2, 55.5), close=True)
                make_face()
            extrude(amount=4.4)
        fg = bp_fang.part
        fg.label = f"delta_fang_{'l' if side < 0 else 'r'}"
        fg.color = Color(COL_ORANGE)
        accents.append(fg)

    # Glowing orange cyclops predator eye bar glaring straight out of the front brow visor!
    with BuildPart() as bp_eye:
        with Locations((0.0, 82.4, 43.8)):
            Box(34.0, 1.8, 2.0)
    eye = bp_eye.part
    eye.label = "delta_visor_eye"
    eye.color = Color(COL_ORANGE)
    accents.append(eye)

    # Blazing orange angled cheek accent stripes on both flanks
    for side in (-1, 1):
        with BuildPart() as bp_strip:
            with Locations((side * 48.2, 38.0, 42.0)):
                with Locations(Rot(-DECK_SLOPE_DEG, 0, 0)):
                    Box(1.2, 62.0, 2.8)
        st = bp_strip.part
        st.label = f"delta_cheek_{'l' if side < 0 else 'r'}"
        st.color = Color(COL_ORANGE)
        accents.append(st)

    # Raised blazing-orange bezel frame sitting PROUD (+0.4..+1.8 mm!) above DECK_PLANE (ZERO z-fighting!)
    with BuildPart() as bp_bez:
        with BuildSketch(DECK_PLANE.offset(0.1)):
            Rectangle(width=58.0, height=56.0)
            Rectangle(width=52.6, height=50.6, mode=Mode.SUBTRACT)
        extrude(amount=1.7)
    bez = bp_bez.part
    bez.label = "delta_logo_bezel"
    bez.color = Color(COL_ORANGE)
    accents.append(bez)

    # Flat obsidian backing plate sitting cleanly proud (+0.1..+1.0 mm) inside the orange bezel
    with BuildPart() as bp_plate:
        with BuildSketch(DECK_PLANE.offset(0.1)):
            Rectangle(width=52.8, height=50.8)
        extrude(amount=0.9)
    plate = bp_plate.part
    plate.label = "delta_logo_plate"
    plate.color = Color(COL_OBSIDIAN)
    accents.append(plate)

    # Twin orange stealth hood spine ridges flanking the emblem (+0.1..+2.0 mm proud!)
    for side in (-1, 1):
        with BuildPart() as bp_rg:
            with BuildSketch(DECK_PLANE.offset(0.1)):
                with Locations((side * 37.5, 0.0)):
                    Rectangle(width=4.6, height=56.0)
            extrude(amount=1.9)
        rg = bp_rg.part
        rg.label = f"delta_ridge_{'l' if side < 0 else 'r'}"
        rg.color = Color(COL_ORANGE)
        accents.append(rg)

    # Twin orange serrated shark-tooth accents at front wedge corners
    for side in (-1, 1):
        with BuildPart() as bp_t:
            yz_t = Plane(origin=(side * 41.0 - 2.4, 0.0, 0.0), x_dir=(0, 1, 0), z_dir=(1, 0, 0))
            with BuildSketch(yz_t):
                with BuildLine():
                    Polyline((84.2, 13.0), (94.0, 4.2), (91.0, 3.0), (84.2, 9.0), close=True)
                make_face()
            extrude(amount=4.8)
        tooth = bp_t.part
        tooth.label = f"delta_tooth_{'l' if side < 0 else 'r'}"
        tooth.color = Color(COL_ORANGE)
        accents.append(tooth)

    shell.label = "delta_armor_shell"
    shell.color = Color(COL_OBSIDIAN)
    return shell, accents


def build_delta_arm_and_scythe(side: int, angle_deg: float = 0.0) -> tuple[Solid, Solid, Solid]:
    """
    Aggressive shortened (-11 mm!) matte-obsidian predator arm + racing-orange claw rib +
    swept beveled titanium scythe blade (set back -5.5 mm & lifted +2.5 mm so it NEVER snags
    opponents ahead of the razor lip!).
    Returns (arm_solid, orange_rib_solid, scythe_blade_solid) in world CAD coords.
    """
    px, py, pz = side * 18.0, base.ARM_Y_CENTER, base.GEAR_Z_C
    # NOTE: Plane(x_dir=(1,0,0), z_dir=(0,1,0)) maps local y -> -WORLD_Z, so pass -z!
    arm_xz = [
        (-4.5, -3.5),
        ( 4.8, -3.5),
        (16.5,  9.5),
        (23.0, 39.0),   # shortened ~9-11 mm vs original 48 mm!
        (15.0, 41.0),   # sharp predatory elbow crest
        (10.0, 14.5),
        (-4.5,  3.5),
    ]
    pts_a = [(side * x, -z) for (x, z) in arm_xz]
    if side == -1:
        pts_a.reverse()

    rib_xz = [
        (13.2, 13.0),
        (19.0, 14.0),
        (21.4, 34.5),
        (17.2, 35.5),
    ]
    pts_r = [(side * x, -z) for (x, z) in rib_xz]
    if side == -1:
        pts_r.reverse()

    # Swept trapezoidal scythe blade (X outward, Z up when stowed; max X stays <= 46.5 mm stowed!)
    # Set back -5.5 mm in Y (CAD front = +Y, so -Y is rear!) so deployed blades sit BEHIND the front razor!
    scythe_xz = [
        (17.5, 25.5),   # inner heel
        (25.8, 26.8),   # lower fang point (deployed -> Z=33.5-25.8.. = +7.7 mm? Wait: +33.5-27.5=+6 mm!)
        (27.2, 47.0),   # fierce outer scythe tip (deployed Y-span ~144 mm, stowed Z=80.5 mm!)
        (20.0, 43.0),   # sharp top rake bevel
        (17.2, 36.5),
    ]
    pts_f = [(side * x, -z) for (x, z) in scythe_xz]
    if side == -1:
        pts_f.reverse()

    arm_p = Plane(origin=(0.0, -2.7, 0.0), x_dir=(1.0, 0.0, 0.0), z_dir=(0.0, 1.0, 0.0))
    with BuildPart() as bp_arm:
        with BuildSketch(arm_p):
            with BuildLine():
                Polyline(*pts_a, close=True)
            make_face()
        extrude(amount=5.4)
        # M3 shaft bore
        with Locations(Rot(90, 0, 0)):
            Cylinder(radius=1.6, height=8.0, mode=Mode.SUBTRACT)

    rib_p = Plane(origin=(0.0, -3.2, 0.0), x_dir=(1.0, 0.0, 0.0), z_dir=(0.0, 1.0, 0.0))
    with BuildPart() as bp_rib:
        with BuildSketch(rib_p):
            with BuildLine():
                Polyline(*pts_r, close=True)
            make_face()
        extrude(amount=6.4)

    # Setback -5.5 mm in CAD Y (shifted toward rear chassis so deployed scythes guard flanks behind front razor!)
    fin_p = Plane(origin=(0.0, -11.5, 0.0), x_dir=(1.0, 0.0, 0.0), z_dir=(0.0, 1.0, 0.0))
    with BuildPart() as bp_fin:
        with BuildSketch(fin_p):
            with BuildLine():
                Polyline(*pts_f, close=True)
            make_face()
        extrude(amount=11.0)  # sleek 11 mm brushed titanium blade!

    rot_y = angle_deg if side == 1 else -angle_deg
    arm = bp_arm.part.rotate(Axis.Y, rot_y).translate((px, py, pz))
    rib = bp_rib.part.rotate(Axis.Y, rot_y).translate((px, py, pz))
    fin = bp_fin.part.rotate(Axis.Y, rot_y).translate((px, py, pz))
    tag = "left" if side == -1 else "right"
    arm.label = f"arm_up_{tag}_v3"
    arm.color = Color(COL_OBSIDIAN)
    rib.label = f"arm_up_{tag}_v3_rib"
    rib.color = Color(COL_ORANGE)
    fin.label = f"blade_side_{tag}_v3"
    fin.color = Color(COL_BLADE_TI)
    return arm, rib, fin


def build_pose(angle_deg: float = 0.0, export_files: bool = False):
    chassis = base.build_chassis_arriba()
    chassis.color = Color(COL_GUNMETAL)

    steel_blade, blade_screws, hole_specs = build_steel_blade_and_screws(
        width=2.0 * base.X_WHEEL_OUT,
        y_top=base.Y_BLADE_TOP, z_top=base.Z_BLADE_TOP,
        y_tip_plastic=base.Y_BLADE_TIP, z_tip_plastic=base.Z_BLADE_LIP_TOP,
        y_steel_tip=base.Y_STEEL_TIP, z_steel_tip=base.Z_STEEL_TIP,
        screw_xs=base.BLADE_SCREW_XS, screw_y=base.BLADE_SCREW_Y,
        blade_t=base.BLADE_T, screw_shank_len=3.9,
    )
    blade = base.build_front_blade_v3(hole_specs)
    blade.color = Color(COL_OBSIDIAN)  # dark stealth front wedge!

    x_m = (base.X_MOTOR_IN + base.X_MOTOR_OUT) / 2.0
    m_rl = v2.build_tt_motor_pitched(-x_m, -1); m_rl.label = "tt_motor_rl"
    m_rr = v2.build_tt_motor_pitched(x_m, 1);   m_rr.label = "tt_motor_rr"
    r_rl, t_rl = v2.build_silicone_wheel_pair(-1, "rl")
    r_rr, t_rr = v2.build_silicone_wheel_pair(1, "rr")
    lipo = v2.build_lipo_battery(); lipo.label = "lipo_2s"
    pcb_parts = build_populated_pcb_v2_parts(base.PCB_PLANE, PCB2_T, caps_horizontal=True)

    servo_plane = Plane(origin=(-6.0, base.SERVO_FACE_Y, base.GEAR_Z_C), x_dir=(1.0, 0.0, 0.0), z_dir=(0.0, 1.0, 0.0))
    servo_parts = build_mg90s_servo(servo_plane, "mg90s_overhead")

    gears = []
    for idx, gx in enumerate(base.GEAR_XS):
        gp = Plane(origin=(gx, base.GEAR_Y_BACK, base.GEAR_Z_C), x_dir=(1.0, 0.0, 0.0), z_dir=(0.0, 1.0, 0.0))
        base_phase = 15.0 if (idx % 2 == 0) else 0.0
        spin = -angle_deg if (idx % 2 == 0) else angle_deg
        g = build_spur_gear(
            gp, module=base.GEAR_M, teeth=base.GEAR_Z, width=base.GEAR_W, bore_d=3.2,
            phase_deg=base_phase + spin, hub_h=0.8, hub_d=7.0,
            label=f"gear_{idx+1}_12t", color_hex=COL_ORANGE if idx in (0, 3) else "#FB923C",
        )
        gears.append(g)

    pins = []
    for idx, gx in enumerate(base.GEAR_XS):
        with BuildPart() as bp_pin:
            with Locations((gx, 87.5, base.GEAR_Z_C)):
                with Locations(Rot(90, 0, 0)):
                    Cylinder(radius=1.45, height=11.0)
        pin = bp_pin.part; pin.label = f"pin_{idx+1}"; pin.color = Color("#CBD5E1")
        pins.append(pin)

    armor_shell, accents = _build_delta_armor_shell()
    arm_l, rib_l, fin_l = build_delta_arm_and_scythe(-1, angle_deg)
    arm_r, rib_r, fin_r = build_delta_arm_and_scythe(1, angle_deg)

    solids = [
        chassis, blade, steel_blade, *blade_screws,
        m_rl, m_rr, r_rl, r_rr, t_rl, t_rr, lipo,
        *pcb_parts, *servo_parts, *gears, *pins,
        armor_shell, *accents,
        arm_l, rib_l, fin_l, arm_r, rib_r, fin_r,
    ]
    assy = Compound(label=f"sumo_2wd_v3_arriba_delta_{int(angle_deg)}", children=solids)

    if export_files:
        export_stl(armor_shell, str(OUT_DIR / "print_delta_armor_shell.stl"))
        export_stl(Compound(children=accents), str(OUT_DIR / "print_delta_orange_accents.stl"))
        al0, _, fl0 = build_delta_arm_and_scythe(-1, 0.0)
        ar0, _, fr0 = build_delta_arm_and_scythe(1, 0.0)
        export_stl(al0, str(OUT_DIR / "print_delta_arm_left.stl"))
        export_stl(ar0, str(OUT_DIR / "print_delta_arm_right.stl"))
        export_stl(fl0, str(OUT_DIR / "print_delta_scythe_left.stl"))
        export_stl(fr0, str(OUT_DIR / "print_delta_scythe_right.stl"))

    return assy, {
        "chassis": chassis, "blade": blade, "armor": armor_shell,
        "pcb": pcb_parts[0], "jbat": pcb_parts[6] if len(pcb_parts) > 6 else pcb_parts[0],
        "esp32": pcb_parts[1] if len(pcb_parts) > 1 else pcb_parts[0],
        "servo": servo_parts[0], "lipo": lipo,
        "arm_l": arm_l, "arm_r": arm_r, "fin_l": fin_l, "fin_r": fin_r,
        "gears": gears, "accents": accents,
    }


def main() -> None:
    prepare_delta_logo_texture(OUT_DIR / "delta_logo_src.png", OUT_DIR / "delta_logo_tex.png", size=1024)

    stowed, sm = build_pose(0.0, export_files=True)
    bb0 = stowed.bounding_box()
    print(f"[DELTA ARRIBA STOWED]   X={bb0.min.X:.2f}..{bb0.max.X:.2f} ({bb0.size.X:.2f}mm) | Y={bb0.min.Y:.2f}..{bb0.max.Y:.2f} ({bb0.size.Y:.2f}mm) | Z={bb0.min.Z:.2f}..{bb0.max.Z:.2f} ({bb0.size.Z:.2f}mm)")

    deployed, dm = build_pose(90.0, export_files=False)
    bb1 = deployed.bounding_box()
    print(f"[DELTA ARRIBA DEPLOYED] X={bb1.min.X:.2f}..{bb1.max.X:.2f} ({bb1.size.X:.2f}mm) | Y={bb1.min.Y:.2f}..{bb1.max.Y:.2f} ({bb1.size.Y:.2f}mm) | Z={bb1.min.Z:.2f}..{bb1.max.Z:.2f} ({bb1.size.Z:.2f}mm)")

    export_step(stowed, str(OUT_DIR / "delta_arriba_stowed.step"))
    export_step(deployed, str(OUT_DIR / "delta_arriba_deployed.step"))

    pairs = [
        ("armor", sm["armor"], "pcb", sm["pcb"]),
        ("armor", sm["armor"], "esp32", sm["esp32"]),
        ("armor", sm["armor"], "jbat", sm["jbat"]),
        ("armor", sm["armor"], "servo", sm["servo"]),
        ("armor", sm["armor"], "lipo", sm["lipo"]),
        ("armor", sm["armor"], "chassis", sm["chassis"]),
        ("armor", sm["armor"], "arm_l_stowed", sm["arm_l"]),
        ("armor", sm["armor"], "arm_r_stowed", sm["arm_r"]),
        ("armor", sm["armor"], "fin_l_stowed", sm["fin_l"]),
        ("armor", sm["armor"], "fin_r_stowed", sm["fin_r"]),
        ("armor", dm["armor"], "arm_l_deployed", dm["arm_l"]),
        ("armor", dm["armor"], "arm_r_deployed", dm["arm_r"]),
        ("armor", dm["armor"], "fin_l_deployed", dm["fin_l"]),
        ("armor", dm["armor"], "fin_r_deployed", dm["fin_r"]),
        ("armor", sm["armor"], "g1", sm["gears"][0]),
        ("armor", sm["armor"], "g4", sm["gears"][3]),
    ]
    hits = audit_interferences(pairs, tol_mm3=0.5)
    print(f"[DELTA ARRIBA INTERFERENCE AUDIT] {len(hits)} hits:")
    for a, b, v in hits:
        print(f"  HIT: {a} <-> {b} = {v:.2f} mm^3")

    render_assembly_views(stowed.children, OUT_DIR / "views_delta_stowed.png",
                          f"DELTA Anahuac Qro — V3 Arriba Stealth (Cerrado: {bb0.size.X:.1f} x {bb0.size.Y:.1f} x {bb0.size.Z:.1f} mm)")
    render_assembly_views(deployed.children, OUT_DIR / "views_delta_deployed.png",
                          f"DELTA Anahuac Qro — V3 Arriba Stealth (Guadañas 90°: {bb1.size.X:.1f} x {bb1.size.Y:.1f} mm)")
    render_assembly_views(stowed.children, OUT_DIR / "views_delta_section.png",
                          "DELTA Anahuac Qro — Corte Longitudinal (X <= 0)", section_x=0.0)
    print("[DELTA ARRIBA] Build complete!")


if __name__ == "__main__":
    main()
