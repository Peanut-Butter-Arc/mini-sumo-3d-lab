#!/usr/bin/env python3
"""
Mini-Sumo V3 Arriba — DELTA APEX Edition (Full-Body Predator Armor + 3D-Printed Embossed Logo!)
- Keeps original chassis, PCB V2 (94x36 mm tilted 20°), LiPo 2S, TT motors, MG90S & 4-gear train
  100% compatible (reuses `sumo_2wd_v3_brazos_arriba.py`).
- Full-body aggressive predator armor (<= 97.0 x 99.66 mm stowed, 0 B-Rep hits!):
  * Faceted matte-obsidian stealth canopy lowered -1.7 mm (`DECK_Z0=78.8 -> DECK_Z1=63.6`).
  * Full-body rear armored tail diffuser (`delta_rear_armor`): covers rear motors & LiPo completely
    with twin recessed blazing-orange thruster vents, triple rear tail spikes/claws, and twin
    swept-back razor shark-fins!
  * Fierce angry V-scowl glowing orange predator eyes glaring straight forward from the brow!
  * Front wedge serrated fangs & shark-teeth flanking (never obstructing!) the 0.00 mm steel razor.
  * Sculpted wheel-arch fang fenders + cheek armor covering PCB corners cleanly.
  * Curved raptor-gauntlet arms with 3 blazing-orange inner claws & serrated titanium scythe blades
    (-11 mm shorter, -5.5 mm setback behind front razor, +2.5 mm floor clearance).
  * True 3D-printable EMBOSSED `DELTA · Robótica Anáhuac Querétaro` logo relief (via `delta_logo_3d.py`)
    fused into `print_delta_apex_armor_with_logo.stl` AND exported as separate AMS/filament-swap STLs!
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
import trimesh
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

import delta_logo_3d as logo3d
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
    make_face,
)

# Color Palette — DELTA Anáhuac Querétaro
COL_OBSIDIAN = "#14171D"   # Primary matte stealth armor
COL_GUNMETAL = "#252B36"   # Chassis / inner structure
COL_ORANGE = "#F95F00"     # DELTA blazing racing orange
COL_BLADE_TI = "#D1D9E6"   # Brushed titanium scythe steel

# Tightened armored canopy crest plane (still clears ESP32 Z=62.2 @ Y=67 & JBAT Z=64.2 @ Y=38!)
DECK_Y0, DECK_Z0 = 12.0, 78.8
DECK_Y1, DECK_Z1 = 72.0, 63.6
DECK_SLOPE_RAD = math.atan2(DECK_Z0 - DECK_Z1, DECK_Y1 - DECK_Y0)
DECK_SLOPE_DEG = math.degrees(DECK_SLOPE_RAD)
COS_D, SIN_D = math.cos(DECK_SLOPE_RAD), math.sin(DECK_SLOPE_RAD)
DECK_CY = 0.5 * (DECK_Y0 + DECK_Y1)  # 42.0
DECK_CZ = 0.5 * (DECK_Z0 + DECK_Z1)  # 71.2
DECK_PLANE = Plane(origin=(0.0, DECK_CY, DECK_CZ), x_dir=(1.0, 0.0, 0.0), z_dir=(0.0, SIN_D, COS_D))


def prepare_delta_logo_texture(src_png: Path, dst_png: Path, size: int = 1024) -> Path:
    im = Image.open(src_png).convert("RGBA")
    bg = Image.new("RGBA", im.size, (249, 95, 0, 255))
    bg.alpha_composite(im)
    rgb = bg.convert("RGB").resize((size, size), Image.Resampling.LANCZOS)
    rgb = rgb.filter(ImageFilter.UnsharpMask(radius=1.8, percent=135, threshold=2))
    rgb = ImageOps.expand(rgb.crop((14, 14, size - 14, size - 14)), border=14, fill=(20, 23, 29))
    rgb.save(dst_png, "PNG")
    return dst_png


def _build_delta_armor_shell() -> tuple[Solid, list[Solid], list[Solid]]:
    """
    Returns (main_obsidian_shell, obsidian_body_plates, orange_accents).
    - Full-body enclosure: top hood + side armored fang fenders + COMPLETE rear tail diffuser!
    - Strictly inside X=[-48.5,+48.5], Y=[0.0,83.4] (zero hits with arms/gears/tires).
    """
    with BuildPart() as bp:
        side_yz = Plane(origin=(-48.5, 0.0, 0.0), x_dir=(0.0, 1.0, 0.0), z_dir=(1.0, 0.0, 0.0))
        with BuildSketch(side_yz):
            with BuildLine():
                Polyline(
                    (0.0, 34.5),     # wheel-arch top clearance (Ø32 mm tire top = 32.0 + 2.5 mm!)
                    (0.0, 74.0),     # steep armored rear spine
                    (4.5, 81.5),     # fierce rear spoiler peak
                    (12.0, 78.8),    # logo deck rear
                    (72.0, 63.6),    # logo deck front (clears ESP32 Z=62.2!)
                    (75.5, 55.8),    # stepped angry predator brow
                    (83.2, 43.2),    # sharp snout lip (1.4 mm clear of arms/gears at Y>=84.6!)
                    (83.2, 40.6),
                    (74.0, 40.6),
                    (72.5, 42.2),
                    (72.5, 34.5),
                    (0.0, 34.5),
                    close=True,
                )
            make_face()
        extrude(amount=97.0)

        # Hollow inner bay (1.4 mm armored skins outside PCB X=±47.0!)
        inner_yz = Plane(origin=(-47.1, 0.0, 0.0), x_dir=(0.0, 1.0, 0.0), z_dir=(1.0, 0.0, 0.0))
        with BuildSketch(inner_yz):
            with BuildLine():
                Polyline(
                    (2.2, 34.0),
                    (2.2, 72.0),
                    (6.0, 78.8),
                    (12.5, 76.8),
                    (70.5, 62.6),
                    (73.5, 54.0),
                    (81.0, 42.2),
                    (81.0, 40.0),
                    (70.0, 40.0),
                    (70.0, 34.0),
                    close=True,
                )
            make_face()
        extrude(amount=94.2, mode=Mode.SUBTRACT)

        # Flush snap notch for rear chassis top wall (Y=0..3.4)
        with Locations((0.0, 1.7, 49.0)):
            Box(95.0, 3.6, 31.0, mode=Mode.SUBTRACT)

        # MG90S underside pocket (|X| <= 33 mm keeps front PCB corners completely armored!)
        with Locations((0.0, 76.0, 37.5)):
            Box(66.0, 16.0, 7.6, mode=Mode.SUBTRACT)

        # Trim front side cheek corners at |X|>29, Y=74..84 so gears/arms swing freely
        for side in (-1, 1):
            with Locations((side * 39.5, 79.5, 45.0)):
                Box(21.0, 13.0, 20.0, mode=Mode.SUBTRACT)

        # Rear switch / USB-C access bay window (central tail slot)
        with Locations((0.0, 0.5, 57.0)):
            Box(14.0, 6.0, 11.0, mode=Mode.SUBTRACT)

        # 4 sharp diagonal shark-gill exhaust slits on BOTH flanks!
        for side in (-1, 1):
            for ly, lz in ((20.0, 58.0), (32.0, 55.0), (44.0, 52.0), (56.0, 49.0)):
                with Locations((side * 48.0, ly, lz)):
                    with Locations(Rot(36, 0, 0)):
                        Box(2.4, 2.0, 13.0, mode=Mode.SUBTRACT)

        # Recessed armored bezel pocket on top deck for orange DELTA emblem plate!
        with BuildSketch(DECK_PLANE.offset(-0.6)):
            Rectangle(width=58.0, height=49.0)
        extrude(amount=1.4, mode=Mode.SUBTRACT)

    shell = bp.part
    shell.label = "delta_armor_shell"
    shell.color = Color(COL_OBSIDIAN)

    body_dark: list[Solid] = []
    accents: list[Solid] = []

    # ── 1. FULL REAR ARMORED TAIL & SPIKED DIFFUSER (Y=0.0..2.2, X=-47.5..+47.5, Z=3.8..35.0) ──
    # Completely hides the bare grey rear wall, yellow TT rears & blue LiPo!
    with BuildPart() as bp_rear:
        with Locations((0.0, 0.9, 19.6)):
            Box(95.0, 1.8, 31.6)
        # Beveled rear chamfer cut bottom edge (Y=0.0, Z=3.8..9.0 -> fierce diffuser rake!)
        with Locations((0.0, -0.5, 3.5)):
            with Locations(Rot(30, 0, 0)):
                Box(96.0, 4.0, 10.0, mode=Mode.SUBTRACT)
        # Twin recessed exhaust thruster pockets!
        for sx in (-21.0, 21.0):
            with Locations((sx, 0.3, 22.0)):
                Box(18.0, 1.4, 14.0, mode=Mode.SUBTRACT)
    rear_plate = bp_rear.part
    rear_plate.label = "delta_rear_armor"
    rear_plate.color = Color(COL_OBSIDIAN)
    body_dark.append(rear_plate)

    # Twin glowing orange jet-exhaust thruster grates + triple rear spiked diffuser fangs!
    for sx in (-21.0, 21.0):
        for gz in (17.5, 22.0, 26.5):
            with BuildPart() as bp_ex:
                with Locations((sx, 0.35, gz)):
                    Box(16.0, 0.8, 1.9)
            ex = bp_ex.part; ex.label = "delta_exhaust_bar"; ex.color = Color(COL_ORANGE)
            accents.append(ex)

    # Triple central rear armored tail claws / spikes (strictly inside Y >= 0.0 -> legal <= 99.66 mm!)
    for sx, sh in ((-6.5, 28.0), (0.0, 34.0), (6.5, 28.0)):
        with BuildPart() as bp_sp:
            yz_s = Plane(origin=(sx - 1.8, 0.0, 0.0), x_dir=(0, 1, 0), z_dir=(1, 0, 0))
            with BuildSketch(yz_s):
                with BuildLine():
                    Polyline((0.0, 6.0), (0.0, sh), (2.2, sh + 5.0), (2.2, 6.0), close=True)
                make_face()
            extrude(amount=3.6)
        sp = bp_sp.part; sp.label = "delta_tail_spike"; sp.color = Color(COL_ORANGE if sx == 0 else COL_OBSIDIAN)
        (accents if sx == 0 else body_dark).append(sp)

    # Rear upper serrated crest horns framing the switch window!
    for side in (-1, 1):
        with BuildPart() as bp_horn:
            yz_h = Plane(origin=(side * 16.0 - 2.0, 0.0, 0.0), x_dir=(0, 1, 0), z_dir=(1, 0, 0))
            with BuildSketch(yz_h):
                with BuildLine():
                    Polyline((0.2, 66.0), (0.2, 82.0), (6.0, 87.5), (10.0, 77.0), (4.5, 72.0), close=True)
                make_face()
            extrude(amount=4.0)
        h = bp_horn.part; h.label = f"delta_rear_horn_{'l' if side<0 else 'r'}"; h.color = Color(COL_OBSIDIAN)
        body_dark.append(h)

    # Twin giant swept-back blazing-orange dorsal shark-fins at rear outer corners!
    for side in (-1, 1):
        with BuildPart() as bp_fin:
            yz_f = Plane(origin=(side * 37.5 - 2.0, 0.0, 0.0), x_dir=(0, 1, 0), z_dir=(1, 0, 0))
            with BuildSketch(yz_f):
                with BuildLine():
                    Polyline((0.8, 72.0), (2.8, 91.5), (16.5, 78.2), (22.0, 75.8), close=True)
                make_face()
            extrude(amount=4.0)
        f = bp_fin.part; f.label = f"delta_fin_{'l' if side < 0 else 'r'}"; f.color = Color(COL_ORANGE)
        accents.append(f)

    # ── 2. SIDE ARMORED WHEEL-ARCH FANG FENDERS (hugs above Ø32 mm tires, Z>=33.5!) ──
    for side in (-1, 1):
        with BuildPart() as bp_fd:
            yz_fd = Plane(origin=(side * 47.0 - (0.0 if side > 0 else 1.5), 0.0, 0.0), x_dir=(0, 1, 0), z_dir=(1, 0, 0))
            with BuildSketch(yz_fd):
                with BuildLine():
                    Polyline((1.5, 34.5), (42.0, 34.5), (48.0, 30.0), (54.0, 34.5), (68.0, 34.5), (68.0, 41.0), (1.5, 41.0), close=True)
                make_face()
            extrude(amount=1.5)
        fd = bp_fd.part; fd.label = f"delta_fender_{'l' if side<0 else 'r'}"; fd.color = Color(COL_OBSIDIAN)
        body_dark.append(fd)
        # Blazing orange angled cheek claw-stripe!
        with BuildPart() as bp_strip:
            with Locations((side * 48.2, 36.0, 43.0)):
                with Locations(Rot(-DECK_SLOPE_DEG, 0, 0)):
                    Box(1.2, 64.0, 3.0)
        st = bp_strip.part; st.label = f"delta_cheek_{'l' if side < 0 else 'r'}"; st.color = Color(COL_ORANGE)
        accents.append(st)

    # ── 3. FRONT PREDATOR FACE: V-SCOWL GLOWING EYES, BROW FANGS & WEDGE CLAWS! ──
    # Twin furious V-angled blazing-orange lion/mecha eyes sitting PROUD on outer front brow!
    for side in (-1, 1):
        with BuildPart() as bp_eye:
            # Angle inward/downward toward center like an angry scowl!
            with Locations((side * 12.0, 81.2, 48.2)):
                with Locations(Rot(-30, side * 18, 0)):
                    Box(14.5, 3.6, 3.0)
        eye = bp_eye.part; eye.label = f"delta_visor_eye_{'l' if side<0 else 'r'}"; eye.color = Color(COL_ORANGE)
        accents.append(eye)

    # Twin oversized downward-curving brow fangs flanking the angry eyes!
    for side in (-1, 1):
        with BuildPart() as bp_fang:
            yz_fg = Plane(origin=(side * 22.8 - 2.3, 0.0, 0.0), x_dir=(0, 1, 0), z_dir=(1, 0, 0))
            with BuildSketch(yz_fg):
                with BuildLine():
                    Polyline((72.5, 62.5), (84.2, 42.5), (80.8, 40.8), (71.8, 55.0), close=True)
                make_face()
            extrude(amount=4.6)
        fg = bp_fang.part; fg.label = f"delta_fang_{'l' if side < 0 else 'r'}"; fg.color = Color(COL_ORANGE)
        accents.append(fg)

    # 6 aggressive serrated predator jaw teeth / tusks lining the upper wedge (Z>=5.2, zero interference w/ 0.00 mm razor!)
    for tx in (-41.5, -24.5, -10.5, 10.5, 24.5, 41.5):
        h_t = 14.2 if abs(tx) > 35 else (11.5 if abs(tx) > 18 else 10.2)
        with BuildPart() as bp_t:
            yz_t = Plane(origin=(tx - 2.2, 0.0, 0.0), x_dir=(0, 1, 0), z_dir=(1, 0, 0))
            with BuildSketch(yz_t):
                with BuildLine():
                    Polyline((84.2, h_t), (94.2, 5.2), (91.0, 4.2), (84.2, 9.2), close=True)
                make_face()
            extrude(amount=4.4)
        tooth = bp_t.part; tooth.label = "delta_tooth"; tooth.color = Color(COL_ORANGE)
        accents.append(tooth)

    # ── 4. TOP DECK: BLAZING ORANGE LOGO BASE + OBSIDIAN STEALTH RIDGES ──
    with BuildPart() as bp_plate:
        with BuildSketch(DECK_PLANE.offset(-0.2)):
            Rectangle(width=57.2, height=48.2)
        extrude(amount=0.8)
    plate = bp_plate.part; plate.label = "delta_logo_orange_base"; plate.color = Color(COL_ORANGE)
    accents.append(plate)

    # Raised beveled matte-obsidian corner frame locks flanking the orange DELTA emblem
    for side in (-1, 1):
        with BuildPart() as bp_rg:
            with BuildSketch(DECK_PLANE.offset(0.1)):
                with Locations((side * 37.5, 0.0)):
                    Rectangle(width=5.2, height=56.0)
            extrude(amount=2.2)
        rg = bp_rg.part; rg.label = f"delta_ridge_{'l' if side < 0 else 'r'}"; rg.color = Color(COL_ORANGE)
        accents.append(rg)

    return shell, body_dark, accents


def build_delta_arm_and_scythe(side: int, angle_deg: float = 0.0) -> tuple[Solid, list[Solid], Solid]:
    """
    Fierce curved raptor-gauntlet arms (-11 mm shorter) with 3 stepped blazing-orange inner claws
    and serrated swept brushed-titanium scythe blades (-5.5 mm setback behind front razor, +2.5 mm floor clearance!).
    """
    px, py, pz = side * 18.0, base.ARM_Y_CENTER, base.GEAR_Z_C
    # Curved mantis/raptor gauntlet arm
    arm_xz = [
        (-4.5, -3.5),
        ( 5.0, -3.5),
        (17.5,  8.0),
        (25.5, 22.0),
        (22.5, 40.5),
        (14.5, 42.0),
        (16.0, 24.0),
        ( 9.5, 13.5),
        (-4.5,  3.5),
    ]
    pts_a = [(side * x, -z) for (x, z) in arm_xz]
    if side == -1:
        pts_a.reverse()

    arm_p = Plane(origin=(0.0, -2.7, 0.0), x_dir=(1.0, 0.0, 0.0), z_dir=(0.0, 1.0, 0.0))
    with BuildPart() as bp_arm:
        with BuildSketch(arm_p):
            with BuildLine():
                Polyline(*pts_a, close=True)
            make_face()
        extrude(amount=5.4)
        with Locations(Rot(90, 0, 0)):
            Cylinder(radius=1.6, height=8.0, mode=Mode.SUBTRACT)

    # 3 fierce stepped blazing-orange raptor claws along the arm's inner cutting arc!
    claw_profiles = [
        [(13.0, 14.0), (21.0, 11.5), (17.5, 18.5), (12.0, 18.0)],
        [(15.5, 22.0), (24.5, 19.5), (21.0, 26.5), (14.5, 26.0)],
        [(16.5, 30.0), (24.2, 28.5), (21.5, 36.5), (15.5, 35.0)],
    ]
    ribs = []
    rib_p = Plane(origin=(0.0, -3.4, 0.0), x_dir=(1.0, 0.0, 0.0), z_dir=(0.0, 1.0, 0.0))
    for i, prof in enumerate(claw_profiles):
        pts_r = [(side * x, -z) for (x, z) in prof]
        if side == -1:
            pts_r.reverse()
        with BuildPart() as bp_r:
            with BuildSketch(rib_p):
                with BuildLine():
                    Polyline(*pts_r, close=True)
                make_face()
            extrude(amount=6.8)
        rs = bp_r.part
        rs = rs.rotate(Axis.Y, angle_deg if side == 1 else -angle_deg).translate((px, py, pz))
        rs.label = f"arm_up_{'left' if side==-1 else 'right'}_v3_rib_{i}"
        rs.color = Color(COL_ORANGE)
        ribs.append(rs)

    # Swept serrated titanium scythe blade (jagged predator edge, -5.5 mm setback behind front razor!)
    scythe_xz = [
        (17.5, 25.5),
        (26.2, 26.5),   # wicked lower fang hook
        (24.0, 32.0),   # serrated tooth 1 notch
        (27.0, 34.5),   # serrated fang 2
        (24.8, 39.5),   # serrated tooth 2 notch
        (27.6, 47.8),   # razor outer apex (stowed Z <= 81.3 mm, deployed X = ±65.8 mm!)
        (19.5, 43.2),
        (17.2, 36.5),
    ]
    pts_f = [(side * x, -z) for (x, z) in scythe_xz]
    if side == -1:
        pts_f.reverse()

    fin_p = Plane(origin=(0.0, -11.5, 0.0), x_dir=(1.0, 0.0, 0.0), z_dir=(0.0, 1.0, 0.0))
    with BuildPart() as bp_fin:
        with BuildSketch(fin_p):
            with BuildLine():
                Polyline(*pts_f, close=True)
            make_face()
        extrude(amount=11.0)

    rot_y = angle_deg if side == 1 else -angle_deg
    tag = "left" if side == -1 else "right"
    arm = bp_arm.part.rotate(Axis.Y, rot_y).translate((px, py, pz))
    fin = bp_fin.part.rotate(Axis.Y, rot_y).translate((px, py, pz))
    arm.label = f"arm_up_{tag}_v3"; arm.color = Color(COL_OBSIDIAN)
    fin.label = f"blade_side_{tag}_v3"; fin.color = Color(COL_BLADE_TI)
    return arm, ribs, fin


def get_logo_relief_world_cad(src_png: Path, width_mm: float = 54.0, z_base: float = 0.6) -> tuple[trimesh.Trimesh, trimesh.Trimesh]:
    """
    Returns (black_crest_trimesh, white_detail_trimesh) oriented right-side up when facing
    the front of the robot, transformed onto `DECK_PLANE` in CAD mm!
    - Local +Y (top of lion spikes) -> DECK_PLANE local -Y (toward rear Y=12 mm!)
    - Local -Y (bottom banner) -> DECK_PLANE local +Y (toward front Y=72 mm!)
    - Local -X ("D" left side) -> DECK_PLANE local +X (robot's RIGHT +X -> LEFT on screen facing front!)
    """
    mb, mw, _, _ = logo3d.build_delta_logo_relief(src_png, target_width_mm=width_mm, z_black=z_base, h_black=1.0, h_white=1.15)
    # Build 4x4 transform: rotate 180 deg around Z (flips +X/-X and +Y/-Y!), then apply DECK_PLANE frame!
    o = DECK_PLANE.origin
    xd = DECK_PLANE.x_dir
    yd = DECK_PLANE.y_dir
    zd = DECK_PLANE.z_dir
    # Rotating logo 180 deg in DECK_PLANE maps logo (+x, +y, +z) -> (-x_d, -y_d, +z_d):
    # Check: logo top (+y) -> -y_d. Wait: what is DECK_PLANE.y_dir in CAD?
    # z_d = (0, sin, cos), x_d = (1, 0, 0) => y_d = z_d x x_d = (0, cos, -sin) -> points FORWARD (+Y)!
    # So -y_d points REARWARD (-Y), which puts the lion spikes at the rear & text at the front!
    # And -x_d puts "D" at +X (LEFT when viewed from the front)!
    M = np.eye(4)
    M[:3, 0] = np.array([-xd.X, -xd.Y, -xd.Z])
    M[:3, 1] = np.array([-yd.X, -yd.Y, -yd.Z])
    M[:3, 2] = np.array([zd.X, zd.Y, zd.Z])
    M[:3, 3] = np.array([o.X, o.Y, o.Z])
    # Fix winding parity: det(diag(-1,-1,+1)) = +1.0 (proper right-handed rotation!)
    mb.apply_transform(M); mb.fix_normals()
    mw.apply_transform(M); mw.fix_normals()
    return mb, mw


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
    blade.color = Color(COL_OBSIDIAN)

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

    armor_shell, body_dark, accents = _build_delta_armor_shell()
    arm_l, ribs_l, fin_l = build_delta_arm_and_scythe(-1, angle_deg)
    arm_r, ribs_r, fin_r = build_delta_arm_and_scythe(1, angle_deg)

    solids = [
        chassis, blade, steel_blade, *blade_screws,
        m_rl, m_rr, r_rl, r_rr, t_rl, t_rr, lipo,
        *pcb_parts, *servo_parts, *gears, *pins,
        armor_shell, *body_dark, *accents,
        arm_l, *ribs_l, fin_l, arm_r, *ribs_r, fin_r,
    ]
    assy = Compound(label=f"sumo_2wd_v3_arriba_delta_apex_{int(angle_deg)}", children=solids)

    if export_files:
        export_stl(armor_shell, str(OUT_DIR / "print_delta_armor_shell.stl"))
        export_stl(Compound(children=body_dark), str(OUT_DIR / "print_delta_rear_and_fenders.stl"))
        export_stl(Compound(children=accents), str(OUT_DIR / "print_delta_orange_accents.stl"))
        al0, rbl0, fl0 = build_delta_arm_and_scythe(-1, 0.0)
        ar0, rbr0, fr0 = build_delta_arm_and_scythe(1, 0.0)
        export_stl(Compound(children=[al0, *rbl0]), str(OUT_DIR / "print_delta_arm_left.stl"))
        export_stl(Compound(children=[ar0, *rbr0]), str(OUT_DIR / "print_delta_arm_right.stl"))
        export_stl(fl0, str(OUT_DIR / "print_delta_scythe_left.stl"))
        export_stl(fr0, str(OUT_DIR / "print_delta_scythe_right.stl"))

        # 3D-PRINTABLE EMBOSSED LOGO STLs (separate AMS layers + combined single-color embossed shell!)
        mb, mw = get_logo_relief_world_cad(OUT_DIR / "delta_logo_src.png", width_mm=54.0, z_base=0.6)
        mb.export(str(OUT_DIR / "print_delta_logo_black_layer.stl"))
        mw.export(str(OUT_DIR / "print_delta_logo_white_layer.stl"))
        shell_tm = trimesh.load_mesh(str(OUT_DIR / "print_delta_armor_shell.stl"), force="mesh")
        combined = trimesh.util.concatenate([shell_tm, mb, mw])
        combined.export(str(OUT_DIR / "print_delta_apex_shell_with_3d_logo.stl"))
        print(f"[3D LOGO STLs] shell={len(shell_tm.faces)} | black={len(mb.faces)} | white={len(mw.faces)} tris -> print_delta_apex_shell_with_3d_logo.stl")

    return assy, {
        "chassis": chassis, "blade": blade, "armor": armor_shell,
        "rear": body_dark[0], "pcb": pcb_parts[0],
        "servo": servo_parts[0], "lipo": lipo,
        "arm_l": arm_l, "arm_r": arm_r, "fin_l": fin_l, "fin_r": fin_r,
        "gears": gears, "t_rl": t_rl, "t_rr": t_rr,
    }


def main() -> None:
    prepare_delta_logo_texture(OUT_DIR / "delta_logo_src.png", OUT_DIR / "delta_logo_tex.png", size=1024)
    stowed, sm = build_pose(0.0, export_files=True)
    bb0 = stowed.bounding_box()
    print(f"[DELTA APEX STOWED]   X={bb0.min.X:.2f}..{bb0.max.X:.2f} ({bb0.size.X:.2f}mm) | Y={bb0.min.Y:.2f}..{bb0.max.Y:.2f} ({bb0.size.Y:.2f}mm) | Z={bb0.min.Z:.2f}..{bb0.max.Z:.2f} ({bb0.size.Z:.2f}mm)")

    deployed, dm = build_pose(90.0, export_files=False)
    bb1 = deployed.bounding_box()
    print(f"[DELTA APEX DEPLOYED] X={bb1.min.X:.2f}..{bb1.max.X:.2f} ({bb1.size.X:.2f}mm) | Y={bb1.min.Y:.2f}..{bb1.max.Y:.2f} ({bb1.size.Y:.2f}mm) | Z={bb1.min.Z:.2f}..{bb1.max.Z:.2f} ({bb1.size.Z:.2f}mm)")

    export_step(stowed, str(OUT_DIR / "delta_arriba_stowed.step"))
    export_step(deployed, str(OUT_DIR / "delta_arriba_deployed.step"))

    pairs = [
        ("armor", sm["armor"], "pcb", sm["pcb"]),
        ("armor", sm["armor"], "servo", sm["servo"]),
        ("armor", sm["armor"], "lipo", sm["lipo"]),
        ("armor", sm["armor"], "chassis", sm["chassis"]),
        ("rear", sm["rear"], "lipo", sm["lipo"]),
        ("armor", sm["armor"], "arm_l_stowed", sm["arm_l"]),
        ("armor", sm["armor"], "arm_r_stowed", sm["arm_r"]),
        ("armor", dm["armor"], "arm_l_deployed", dm["arm_l"]),
        ("armor", dm["armor"], "arm_r_deployed", dm["arm_r"]),
        ("armor", sm["armor"], "g1", sm["gears"][0]),
        ("armor", sm["armor"], "g4", sm["gears"][3]),
    ]
    hits = audit_interferences(pairs, tol_mm3=0.5)
    print(f"[DELTA APEX INTERFERENCE AUDIT] {len(hits)} hits:")
    for a, b, v in hits:
        print(f"  HIT: {a} <-> {b} = {v:.2f} mm^3")

    render_assembly_views(stowed.children, OUT_DIR / "views_delta_stowed.png",
                          f"DELTA APEX — V3 Arriba Full Stealth (Cerrado: {bb0.size.X:.1f} x {bb0.size.Y:.1f} x {bb0.size.Z:.1f} mm)")
    render_assembly_views(deployed.children, OUT_DIR / "views_delta_deployed.png",
                          f"DELTA APEX — V3 Arriba Full Stealth (Guadañas 90°: {bb1.size.X:.1f} x {bb1.size.Y:.1f} mm)")
    print("[DELTA APEX] Build complete!")


if __name__ == "__main__":
    main()
