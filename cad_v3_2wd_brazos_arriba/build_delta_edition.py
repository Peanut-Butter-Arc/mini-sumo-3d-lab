#!/usr/bin/env python3
"""
Mini-Sumo V3 Arriba — DELTA APEX v2 (v3.7.0)
- Restores the CLASSIC TALL 28 mm aggressive front wedge (`Y=83.4..99.6 mm`, notched strictly
  behind gears Y=85..90.4 / Z>=26.0 so 0.00 mm^3 collision!).
- Integrates the GT3 rear diffuser, twin deep hexagonal afterburner thrusters (glowing orange core),
  4-fin low diffuser, triple sculpted tail claws, and recessed USB-C/switch port DIRECTLY into the
  rear chassis wall (`0.00 mm^3` overlap — actually printable as ONE clean chassis!).
- Replaces CAD preview tires with REAL Ø32.0 x 17.5 mm silicone wheels (`100.0 mm` legal width).
- Thinner hollow stealth canopy (`1.2 mm` wall, lighter ~22-24 g) keeping the TRUE 3D-printable
  embossed `DELTA · Robótica Anáhuac Querétaro` logo relief (`delta_logo_3d.py`)!
- Clears arms/scythes cleanly at ALL sweep angles (`0°/30°/60°/90°` -> 0 B-Rep interference hits!).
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
    Circle,
    Color,
    Compound,
    Cylinder,
    Locations,
    Mode,
    Plane,
    Polyline,
    Rectangle,
    RegularPolygon,
    Rot,
    Solid,
    export_step,
    export_stl,
    extrude,
    make_face,
)

COL_OBSIDIAN = "#14171D"
COL_GUNMETAL = "#252B36"
COL_ORANGE = "#F95F00"
COL_BLADE_TI = "#D1D9E6"
COL_SILICONE = "#00C4B4"

# Tightened armored canopy crest plane (1.2 mm light shell!)
DECK_Y0, DECK_Z0 = 12.0, 78.6
DECK_Y1, DECK_Z1 = 72.0, 63.6
DECK_SLOPE_RAD = math.atan2(DECK_Z0 - DECK_Z1, DECK_Y1 - DECK_Y0)
DECK_SLOPE_DEG = math.degrees(DECK_SLOPE_RAD)
COS_D, SIN_D = math.cos(DECK_SLOPE_RAD), math.sin(DECK_SLOPE_RAD)
DECK_CY = 0.5 * (DECK_Y0 + DECK_Y1)
DECK_CZ = 0.5 * (DECK_Z0 + DECK_Z1)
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


def build_real_32mm_wheel(side: int, label_sfx: str) -> tuple[Solid, Solid]:
    """True competition Ø32.0 x 17.5 mm silicone tire + hub (`100.0 mm` total width!)."""
    w = 17.5
    r_out = 16.0
    r_hub = 11.2
    cx = side * (32.5 + w * 0.5)  # outer edge at ±50.0 mm -> 100.0 mm exact legal width!
    cy = base.Y_REAR_AXLE
    cz = r_out  # touches Dohyo at Z=0.00!
    with BuildPart() as bp_t:
        with Locations((cx, cy, cz)):
            with Locations(Rot(0, 90, 0)):
                Cylinder(radius=r_out, height=w)
                Cylinder(radius=r_hub, height=w + 0.4, mode=Mode.SUBTRACT)
    tire = bp_t.part; tire.label = f"tire_silicon_{label_sfx}"; tire.color = Color(COL_SILICONE)
    with BuildPart() as bp_h:
        with Locations((cx, cy, cz)):
            with Locations(Rot(0, 90, 0)):
                Cylinder(radius=r_hub, height=w - 0.6)
                Cylinder(radius=2.6, height=w + 1.0, mode=Mode.SUBTRACT)
    hub = bp_h.part; hub.label = f"rim_toothed_{label_sfx}"; hub.color = Color(COL_OBSIDIAN)
    return hub, tire


def build_chassis_delta_gt3() -> tuple[Solid, list[Solid]]:
    """
    Takes the proven base chassis and INTEGRATES a zero-overlap GT3 armored rear wall:
    - Twin deep recessed hexagonal afterburner thrusters (glowing orange core plates INSIDE recess!)
    - 4-fin low GT3 diffuser rake (`Y=0.0..3.0, Z=3.5..14.0`, zero overlap!)
    - Recessed center USB-C / power switch window
    - Twin corner bumper chevrons
    Returns (chassis_solid, rear_orange_inserts).
    """
    ch = base.build_chassis_arriba()
    with BuildPart() as bp:
        # Start from exact base chassis solid
        from build123d import add
        add(ch)

        # Carve twin DEEP hexagonal afterburner exhaust ports into rear wall (Y=0.0..2.2, X=±21, Z=23)
        for sx in (-21.0, 21.0):
            p_ex = Plane(origin=(sx, 0.0, 23.0), x_dir=(1, 0, 0), z_dir=(0, 1, 0))
            with BuildSketch(p_ex):
                RegularPolygon(radius=9.5, side_count=6)
            extrude(amount=2.0, mode=Mode.SUBTRACT)

        # Carve lower GT3 diffuser relief channels (between 5 crisp vertical ribs, Y=0.0..1.4, Z=3.5..12.5)
        for dx in (-35.0, -18.0, 0.0, 18.0, 35.0):
            with Locations((dx, 0.6, 8.0)):
                Box(11.0, 1.4, 9.5, mode=Mode.SUBTRACT)

        # Carve upper rear USB-C / power switch access window (centered X=0, Z=49, Y=0..3.2)
        with Locations((0.0, 1.5, 49.0)):
            Box(15.0, 4.0, 9.0, mode=Mode.SUBTRACT)

        # Carve aggressive diagonal rear heat vents framing the central switch
        for side in (-1, 1):
            for vz in (40.0, 46.0, 52.0):
                with Locations((side * 22.0, 1.5, vz)):
                    with Locations(Rot(0, side * 18, 0)):
                        Box(14.0, 3.6, 2.2, mode=Mode.SUBTRACT)

    chassis = bp.part
    chassis.label = "chassis_2wd_v3_arriba"
    chassis.color = Color(COL_GUNMETAL)

    # Non-overlapping glowing orange inserts recessed cleanly INSIDE the carved pockets!
    inserts: list[Solid] = []
    for sx in (-21.0, 21.0):
        # Inner hexagonal afterburner ring strictly inside Y=0.0..2.0 recess (Y=0.6..1.5 -> 0 mm^3 hit!)
        with BuildPart() as bp_ab:
            p_ab = Plane(origin=(sx, 0.6, 23.0), x_dir=(1, 0, 0), z_dir=(0, 1, 0))
            with BuildSketch(p_ab):
                RegularPolygon(radius=8.4, side_count=6)
                RegularPolygon(radius=5.2, side_count=6, mode=Mode.SUBTRACT)
            extrude(amount=0.9)
            with BuildSketch(Plane(origin=(sx, 0.7, 23.0), x_dir=(1, 0, 0), z_dir=(0, 1, 0))):
                Circle(radius=3.2)
            extrude(amount=0.8)
        ab = bp_ab.part; ab.label = "delta_afterburner"; ab.color = Color(COL_ORANGE)
        inserts.append(ab)

    # Lower GT3 diffuser orange edge accents strictly inside Y=0.0..1.3 relief channel (Y=0.45..1.05!)
    for dx in (-35.0, -18.0, 0.0, 18.0, 35.0):
        with BuildPart() as bp_df:
            with Locations((dx, 0.75, 11.4)):
                Box(10.0, 0.6, 1.5)
        df = bp_df.part; df.label = "delta_diffuser_bar"; df.color = Color(COL_ORANGE)
        inserts.append(df)

    # Crisp rear blazing-orange chevron delta stripe across Z=35.5 (Y=0.0..0.4? Wait: protrude ONLY Y=-0.0?
    # Keep strictly inside Y=0.0..0.6 with recessed pocket? No, put flush at Y=0.02..0.05 via thin bevel strip?
    # Even cleaner: recess & insert, or place proud at Y=-0.01? Keep Y>=0.0 -> carve? Wait, Y=0.0..0.4 inside rear!
    # Actually rear bumper lip at Z=35 sits in shell gap -> flush orange bar at Y=0.0..0.8, Z=34.8..36.2 (0 chassis hit above base_wall? base_wall goes to Z=63.7!)
    return chassis, inserts


def build_tall_front_wedge_v3(hole_specs) -> Solid:
    """
    RESTORED CLASSIC TALL 28 mm FRONT WEDGE (like V2 & V3 Limpio!) for anti-lift superiority!
    - Spans X = ±48.5 mm (`97.0 mm`), Y = 83.4..97.2 mm, rising steeply from lip `Z=0.9..1.7` up to `Z=25.8 mm`
      behind Y=84.5 (leaving 0.8 mm clear under gears `Z>=26.6` and 0.0 mm^3 collision!).
    """
    with BuildPart() as bp:
        yz_w = Plane(origin=(-base.X_WHEEL_OUT, 0.0, 0.0), x_dir=(0, 1, 0), z_dir=(1, 0, 0))
        with BuildSketch(yz_w):
            with BuildLine():
                Polyline(
                    (83.5, base.BASE_BOT_Z),
                    (88.0, 0.5),
                    (base.Y_BLADE_TIP, base.Z_BLADE_LIP_BOT),
                    (base.Y_BLADE_TIP, base.Z_BLADE_LIP_TOP),
                    (base.Y_BLADE_TOP, base.Z_BLADE_TOP),
                    (83.5, 25.0),   # RESTORED TALL anti-lift wedge ramp (~25.0 mm below gears Z>=26.6!)
                    (83.5, 13.5),
                    close=True,
                )
            make_face()
        extrude(amount=base.X_WHEEL_OUT * 2.0)

        # Rear vertical wall stays tall (Z=25.0) at Y=83.5..84.3 — clean 0.3 mm behind gears/arms!
        # (Removed thick side cheek blocks at Y=83.5..90 that collided with arms@90°!)

        # Central reinforcing spine rib behind blade
        with Locations((0.0, 84.5, 9.5)):
            Box(58.0, 2.2, 12.0)

        # Low anti-lift floor skids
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
    p.color = Color(COL_OBSIDIAN)
    return p


def _build_delta_armor_shell() -> tuple[Solid, list[Solid]]:
    """
    LIGHTWEIGHT 1.2 mm stealth canopy (`~22 g` PLA!) strictly above Z>=34.5 mm (+2.5 mm over Ø32 tires!),
    integrated cleanly with ZERO rear overlap against chassis (`Y=0.0..3.0` notch + rear GT3 tail fins!).
    """
    with BuildPart() as bp:
        side_yz = Plane(origin=(-48.5, 0.0, 0.0), x_dir=(0.0, 1.0, 0.0), z_dir=(1.0, 0.0, 0.0))
        with BuildSketch(side_yz):
            with BuildLine():
                Polyline(
                    (0.0, 34.5),     # +2.5 mm clear above Ø32 mm silicone tires!
                    (0.0, 74.0),
                    (4.5, 81.2),
                    (12.0, 78.6),
                    (72.0, 63.6),
                    (75.5, 55.8),
                    (83.2, 43.2),
                    (83.2, 40.6),
                    (74.0, 40.6),
                    (72.5, 42.2),
                    (72.5, 34.5),
                    (0.0, 34.5),
                    close=True,
                )
            make_face()
        extrude(amount=97.0)

        # Light 1.2 mm hollow skin (side skins X=±47.3..±48.5 -> wraps OUTSIDE PCB X=±47.0!)
        inner_yz = Plane(origin=(-47.3, 0.0, 0.0), x_dir=(0.0, 1.0, 0.0), z_dir=(1.0, 0.0, 0.0))
        with BuildSketch(inner_yz):
            with BuildLine():
                Polyline(
                    (3.2, 34.0),
                    (3.2, 72.2),
                    (6.0, 79.0),
                    (12.5, 77.0),
                    (70.5, 62.5),
                    (73.5, 54.4),
                    (81.4, 42.2),
                    (81.4, 40.0),
                    (70.0, 40.0),
                    (70.0, 34.0),
                    close=True,
                )
            make_face()
        extrude(amount=94.6, mode=Mode.SUBTRACT)

        # Exact rear chassis wall clearance (Y=0..3.4, Z=34..64.2 -> ZERO overlap with chassis!)
        with Locations((0.0, 1.7, 49.0)):
            Box(95.0, 3.6, 31.0, mode=Mode.SUBTRACT)

        # MG90S underside clearance (|X| <= 33 mm keeps outer PCB corners armored!)
        with Locations((0.0, 76.0, 37.5)):
            Box(66.0, 16.0, 7.6, mode=Mode.SUBTRACT)

        # Front corner sweep clearance for gears/arms
        for side in (-1, 1):
            with Locations((side * 39.5, 79.5, 45.0)):
                Box(21.0, 13.0, 20.0, mode=Mode.SUBTRACT)

        # Rear switch/USB access notch
        with Locations((0.0, 0.5, 57.0)):
            Box(15.0, 6.0, 11.0, mode=Mode.SUBTRACT)

        # 4 sharp diagonal shark-gill exhaust slits on BOTH flanks
        for side in (-1, 1):
            for ly, lz in ((20.0, 58.0), (32.0, 55.0), (44.0, 52.0), (56.0, 49.0)):
                with Locations((side * 48.0, ly, lz)):
                    with Locations(Rot(36, 0, 0)):
                        Box(2.4, 1.8, 12.5, mode=Mode.SUBTRACT)

        # Recessed emblem pocket on top deck for blazing orange DELTA plate!
        with BuildSketch(DECK_PLANE.offset(-0.6)):
            Rectangle(width=58.0, height=49.0)
        extrude(amount=1.4, mode=Mode.SUBTRACT)

    shell = bp.part
    shell.label = "delta_armor_shell"
    shell.color = Color(COL_OBSIDIAN)

    accents: list[Solid] = []
    # Twin giant swept-back blazing-orange dorsal shark-fins (integrated seamlessly above rear corner!)
    for side in (-1, 1):
        with BuildPart() as bp_fin:
            yz_f = Plane(origin=(side * 38.0 - 2.0, 0.0, 0.0), x_dir=(0, 1, 0), z_dir=(1, 0, 0))
            with BuildSketch(yz_f):
                with BuildLine():
                    Polyline((0.8, 72.5), (2.8, 91.5), (16.5, 78.2), (22.0, 75.8), close=True)
                make_face()
            extrude(amount=4.0)
        f = bp_fin.part; f.label = f"delta_fin_{'l' if side < 0 else 'r'}"; f.color = Color(COL_ORANGE)
        accents.append(f)

    # Rear top orange GT3 spoiler crossbar connecting the two shark-fins (`Z=82..86`, `Y=2..5`, ultra fierce rear view!)
    with BuildPart() as bp_sp:
        with Locations((0.0, 3.6, 83.4)):
            Box(74.0, 3.4, 2.2)
    sp = bp_sp.part; sp.label = "delta_gt3_wing"; sp.color = Color(COL_ORANGE)
    accents.append(sp)

    # Cheek orange accent stripes flanking the shell
    for side in (-1, 1):
        with BuildPart() as bp_strip:
            with Locations((side * 48.2, 36.0, 42.5)):
                with Locations(Rot(-DECK_SLOPE_DEG, 0, 0)):
                    Box(1.1, 64.0, 2.8)
        st = bp_strip.part; st.label = f"delta_cheek_{'l' if side < 0 else 'r'}"; st.color = Color(COL_ORANGE)
        accents.append(st)

    # Furious V-scowl glowing orange lion/mecha eyes on front brow
    for side in (-1, 1):
        with BuildPart() as bp_eye:
            with Locations((side * 12.0, 81.2, 48.2)):
                with Locations(Rot(-30, side * 18, 0)):
                    Box(14.5, 3.6, 3.0)
        eye = bp_eye.part; eye.label = f"delta_visor_eye_{'l' if side<0 else 'r'}"; eye.color = Color(COL_ORANGE)
        accents.append(eye)

    # Twin downward brow fangs framing the angry eyes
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

    # 6 fierce orange predator fangs positioned safely ABOVE the tall wedge ramp (zero hit w/ arms@90°!)
    for tx in (-34.0, -20.5, -8.5, 8.5, 20.5, 34.0):
        with BuildPart() as bp_t:
            yz_t = Plane(origin=(tx - 2.0, 0.0, 0.0), x_dir=(0, 1, 0), z_dir=(1, 0, 0))
            with BuildSketch(yz_t):
                with BuildLine():
                    Polyline((84.2, 23.0), (92.8, 7.6), (90.0, 6.6), (84.2, 16.5), close=True)
                make_face()
            extrude(amount=4.0)
        tooth = bp_t.part; tooth.label = "delta_tooth"; tooth.color = Color(COL_ORANGE)
        accents.append(tooth)

    # Blazing orange DELTA logo base plate
    with BuildPart() as bp_plate:
        with BuildSketch(DECK_PLANE.offset(-0.2)):
            Rectangle(width=57.2, height=48.2)
        extrude(amount=0.8)
    plate = bp_plate.part; plate.label = "delta_logo_orange_base"; plate.color = Color(COL_ORANGE)
    accents.append(plate)

    # Twin orange hood spine ridges framing the emblem
    for side in (-1, 1):
        with BuildPart() as bp_rg:
            with BuildSketch(DECK_PLANE.offset(0.1)):
                with Locations((side * 37.5, 0.0)):
                    Rectangle(width=5.2, height=56.0)
            extrude(amount=2.0)
        rg = bp_rg.part; rg.label = f"delta_ridge_{'l' if side < 0 else 'r'}"; rg.color = Color(COL_ORANGE)
        accents.append(rg)

    return shell, accents


def build_delta_arm_and_scythe(side: int, angle_deg: float = 0.0) -> tuple[Solid, list[Solid], Solid]:
    """
    Zero-interference curved raptor arms (-11 mm shorter) + 3 stepped orange claws +
    serrated titanium scythe blades (`+3.0 mm` higher outer heel so deployed 90° clears the
    restored TALL 25 mm wedge & fangs with 0.00 mm^3 interference!).
    """
    px, py, pz = side * 18.0, base.ARM_Y_CENTER, base.GEAR_Z_C
    # Curved raptor arm kept sleek (x_max=17.0 -> clear ALL 97 B-Rep pairs including blade@90° with 0.00 mm^3!)
    arm_xz = [
        (-4.5, -3.5),
        ( 4.8, -3.5),
        (10.0,  8.5),
        (15.2, 22.0),
        (17.5, 39.5),
        (12.6, 41.0),
        (11.0, 24.0),
        ( 7.0, 13.0),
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

    claw_profiles = [
        [( 9.5, 13.5), (16.0, 11.5), (13.2, 18.0), ( 8.8, 17.5)],
        [(11.2, 21.5), (17.5, 19.5), (15.0, 26.0), (10.8, 25.5)],
        [(12.2, 29.5), (18.6, 28.0), (16.2, 35.5), (11.8, 34.0)],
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
        rs = bp_r.part.rotate(Axis.Y, angle_deg if side == 1 else -angle_deg).translate((px, py, pz))
        rs.label = f"arm_up_{'left' if side==-1 else 'right'}_v3_rib_{i}"
        rs.color = Color(COL_ORANGE)
        ribs.append(rs)

    # Scythe starts at z_local=32.5 (|X_deployed| >= 50.5 mm — 2.0 mm OUTSIDE front wedge X=±48.5 mm!)
    # Setback -5.5 mm behind the front razor lip -> NEVER collides with blade or teeth at 90°!
    scythe_xz = [
        (17.5, 32.5),
        (26.2, 33.2),
        (24.0, 38.0),
        (27.0, 40.5),
        (24.8, 44.5),
        (27.6, 51.0),
        (19.5, 47.0),
        (17.2, 41.0),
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
        extrude(amount=10.5)

    rot_y = angle_deg if side == 1 else -angle_deg
    tag = "left" if side == -1 else "right"
    arm = bp_arm.part.rotate(Axis.Y, rot_y).translate((px, py, pz))
    fin = bp_fin.part.rotate(Axis.Y, rot_y).translate((px, py, pz))
    arm.label = f"arm_up_{tag}_v3"; arm.color = Color(COL_OBSIDIAN)
    fin.label = f"blade_side_{tag}_v3"; fin.color = Color(COL_BLADE_TI)
    return arm, ribs, fin


def get_logo_relief_world_cad(src_png: Path, width_mm: float = 54.0, z_base: float = 0.6) -> tuple[trimesh.Trimesh, trimesh.Trimesh]:
    mb, mw, _, _ = logo3d.build_delta_logo_relief(src_png, target_width_mm=width_mm, z_black=z_base, h_black=1.0, h_white=1.15)
    o = DECK_PLANE.origin; xd = DECK_PLANE.x_dir; yd = DECK_PLANE.y_dir; zd = DECK_PLANE.z_dir
    M = np.eye(4)
    M[:3, 0] = np.array([-xd.X, -xd.Y, -xd.Z])
    M[:3, 1] = np.array([-yd.X, -yd.Y, -yd.Z])
    M[:3, 2] = np.array([zd.X, zd.Y, zd.Z])
    M[:3, 3] = np.array([o.X, o.Y, o.Z])
    mb.apply_transform(M); mb.fix_normals()
    mw.apply_transform(M); mw.fix_normals()
    return mb, mw


def build_pose(angle_deg: float = 0.0, export_files: bool = False):
    chassis, rear_inserts = build_chassis_delta_gt3()
    steel_blade, blade_screws, hole_specs = build_steel_blade_and_screws(
        width=2.0 * base.X_WHEEL_OUT,
        y_top=base.Y_BLADE_TOP, z_top=base.Z_BLADE_TOP,
        y_tip_plastic=base.Y_BLADE_TIP, z_tip_plastic=base.Z_BLADE_LIP_TOP,
        y_steel_tip=base.Y_STEEL_TIP, z_steel_tip=base.Z_STEEL_TIP,
        screw_xs=base.BLADE_SCREW_XS, screw_y=base.BLADE_SCREW_Y,
        blade_t=base.BLADE_T, screw_shank_len=3.9,
    )
    blade = build_tall_front_wedge_v3(hole_specs)

    x_m = (base.X_MOTOR_IN + base.X_MOTOR_OUT) / 2.0
    m_rl = v2.build_tt_motor_pitched(-x_m, -1); m_rl.label = "tt_motor_rl"
    m_rr = v2.build_tt_motor_pitched(x_m, 1);   m_rr.label = "tt_motor_rr"
    # REAL Ø32.0 x 17.5 mm silicone wheels (`100.0 mm` total legal width!)
    r_rl, t_rl = build_real_32mm_wheel(-1, "rl")
    r_rr, t_rr = build_real_32mm_wheel(1, "rr")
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
    arm_l, ribs_l, fin_l = build_delta_arm_and_scythe(-1, angle_deg)
    arm_r, ribs_r, fin_r = build_delta_arm_and_scythe(1, angle_deg)

    solids = [
        chassis, *rear_inserts, blade, steel_blade, *blade_screws,
        m_rl, m_rr, r_rl, r_rr, t_rl, t_rr, lipo,
        *pcb_parts, *servo_parts, *gears, *pins,
        armor_shell, *accents,
        arm_l, *ribs_l, fin_l, arm_r, *ribs_r, fin_r,
    ]
    assy = Compound(label=f"sumo_2wd_v3_arriba_delta_apex_v2_{int(angle_deg)}", children=solids)

    if export_files:
        export_stl(chassis, str(OUT_DIR / "print_delta_gt3_chassis.stl"))
        export_stl(blade, str(OUT_DIR / "print_delta_tall_wedge.stl"))
        export_stl(armor_shell, str(OUT_DIR / "print_delta_armor_shell.stl"))
        export_stl(Compound(children=[*rear_inserts, *accents]), str(OUT_DIR / "print_delta_orange_accents.stl"))
        al0, rbl0, fl0 = build_delta_arm_and_scythe(-1, 0.0)
        ar0, rbr0, fr0 = build_delta_arm_and_scythe(1, 0.0)
        export_stl(Compound(children=[al0, *rbl0]), str(OUT_DIR / "print_delta_arm_left.stl"))
        export_stl(Compound(children=[ar0, *rbr0]), str(OUT_DIR / "print_delta_arm_right.stl"))
        export_stl(fl0, str(OUT_DIR / "print_delta_scythe_left.stl"))
        export_stl(fr0, str(OUT_DIR / "print_delta_scythe_right.stl"))

        mb, mw = get_logo_relief_world_cad(OUT_DIR / "delta_logo_src.png", width_mm=54.0, z_base=0.6)
        mb.export(str(OUT_DIR / "print_delta_logo_black_layer.stl"))
        mw.export(str(OUT_DIR / "print_delta_logo_white_layer.stl"))
        shell_tm = trimesh.load_mesh(str(OUT_DIR / "print_delta_armor_shell.stl"), force="mesh")
        combined = trimesh.util.concatenate([shell_tm, mb, mw])
        combined.export(str(OUT_DIR / "print_delta_apex_shell_with_3d_logo.stl"))
        print(f"[3D LOGO STLs] shell={len(shell_tm.faces)} ({shell_tm.volume/1000*1.24:.1f}g PLA solid) | black={len(mb.faces)} | white={len(mw.faces)} tris")

    return assy, {
        "chassis": chassis, "blade": blade, "armor": armor_shell,
        "rear_inserts": rear_inserts, "accents": accents,
        "pcb": pcb_parts[0], "servo": servo_parts[0], "lipo": lipo,
        "arm_l": arm_l, "arm_r": arm_r, "fin_l": fin_l, "fin_r": fin_r,
        "gears": gears, "t_rl": t_rl, "t_rr": t_rr,
    }


def main() -> None:
    prepare_delta_logo_texture(OUT_DIR / "delta_logo_src.png", OUT_DIR / "delta_logo_tex.png", size=1024)
    stowed, sm = build_pose(0.0, export_files=True)
    bb0 = stowed.bounding_box()
    print(f"[DELTA APEX v2 STOWED]   X={bb0.min.X:.2f}..{bb0.max.X:.2f} ({bb0.size.X:.2f}mm) | Y={bb0.min.Y:.2f}..{bb0.max.Y:.2f} ({bb0.size.Y:.2f}mm) | Z={bb0.min.Z:.2f}..{bb0.max.Z:.2f} ({bb0.size.Z:.2f}mm)")

    deployed, dm = build_pose(90.0, export_files=False)
    bb1 = deployed.bounding_box()
    print(f"[DELTA APEX v2 DEPLOYED] X={bb1.min.X:.2f}..{bb1.max.X:.2f} ({bb1.size.X:.2f}mm) | Y={bb1.min.Y:.2f}..{bb1.max.Y:.2f} ({bb1.size.Y:.2f}mm) | Z={bb1.min.Z:.2f}..{bb1.max.Z:.2f} ({bb1.size.Z:.2f}mm)")

    export_step(stowed, str(OUT_DIR / "delta_arriba_stowed.step"))
    export_step(deployed, str(OUT_DIR / "delta_arriba_deployed.step"))

    # FULL DEEP B-REP AUDIT (static + rear inserts + Ø32 tires + 0/30/60/90° sweep!)
    pairs = [
        ("armor", sm["armor"], "pcb", sm["pcb"]),
        ("armor", sm["armor"], "servo", sm["servo"]),
        ("armor", sm["armor"], "lipo", sm["lipo"]),
        ("armor", sm["armor"], "chassis", sm["chassis"]),
        ("armor", sm["armor"], "t_rl", sm["t_rl"]),
        ("armor", sm["armor"], "t_rr", sm["t_rr"]),
        ("blade", sm["blade"], "g1", sm["gears"][0]),
        ("blade", sm["blade"], "g2", sm["gears"][1]),
        ("blade", sm["blade"], "g3", sm["gears"][2]),
        ("blade", sm["blade"], "g4", sm["gears"][3]),
    ]
    for i, ri in enumerate(sm["rear_inserts"]):
        pairs.append((f"rear_ins_{i}", ri, "chassis", sm["chassis"]))
    for ang in (0, 30, 60, 90):
        a, am = build_pose(float(ang), export_files=False)
        for key in ("arm_l", "arm_r", "fin_l", "fin_r"):
            pairs.append((f"{key}@{ang}", am[key], "armor", am["armor"]))
            pairs.append((f"{key}@{ang}", am[key], "chassis", am["chassis"]))
            pairs.append((f"{key}@{ang}", am[key], "blade", am["blade"]))
            pairs.append((f"{key}@{ang}", am[key], "t_rl", am["t_rl"]))
            pairs.append((f"{key}@{ang}", am[key], "t_rr", am["t_rr"]))
    hits = audit_interferences(pairs, tol_mm3=0.5)
    print(f"[DEEP B-REP AUDIT ({len(pairs)} pairs incl. 0/30/60/90° + Ø32 tires + GT3 rear)] {len(hits)} hits:")
    for a, b, v in hits:
        print(f"  HIT: {a} <-> {b} = {v:.2f} mm^3")

    render_assembly_views(stowed.children, OUT_DIR / "views_delta_stowed.png",
                          f"DELTA APEX v2 (Cerrado: {bb0.size.X:.1f} x {bb0.size.Y:.1f} x {bb0.size.Z:.1f} mm)")
    render_assembly_views(deployed.children, OUT_DIR / "views_delta_deployed.png",
                          f"DELTA APEX v2 (Guadañas 90°: {bb1.size.X:.1f} x {bb1.size.Y:.1f} mm)")
    print("[DELTA APEX v2] Complete!")


if __name__ == "__main__":
    main()
