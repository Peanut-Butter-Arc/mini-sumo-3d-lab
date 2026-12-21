#!/usr/bin/env python3
"""
Parametric Cast-Silicone Sumo Wheels & 3-Piece Split Casting Molds (V1 4WD + V2 2WD)
- V1 (4WD): Ø40.0 x 14.5 mm finished tire + toothed weighted rim + 3-piece split mold
- V2 (2WD): Ø40.0 x 16.0 mm finished tire + toothed weighted rim + 3-piece split mold
- Both drop directly onto the existing V1 (`cad/`) and V2 (`cad_v2_2wd/`) TT shafts!

Mechanical interlock design:
- 12x radial teeth (R = 16.8..17.6 mm) + 12x root channels (R = 15.6..16.8 mm)
  + 1x circumferential center anchor groove (3.2 mm wide, R = 15.8..17.8 mm)
  -> zero rotational slip, zero axial peeling!
- 6x recessed M5 steel hex nut pockets (8.2 mm AF, 5.0 mm deep, Ø19.6 mm BCD)
  -> radial outer wall = 1.07 mm, spoke = 1.60 mm, inner hub wall = 2.90+ mm.
- 3-piece split mold (base w/ self-centering double-flat TT boss + 2 identical half-shells
  clamped by 2x M3 bolts) -> effortless tear-free demolding, zero supports to print!
"""

from __future__ import annotations

import math
from pathlib import Path

from build123d import (
    Align,
    Box,
    BuildPart,
    BuildSketch,
    Circle,
    Color,
    Compound,
    Cylinder,
    Locations,
    Mode,
    Plane,
    Rectangle,
    RegularPolygon,
    Rot,
    Solid,
    export_step,
    export_stl,
    extrude,
)

# ── SHARED PARAMETRIC DIMENSIONS (mm) ────────────────────────────────────
TIRE_R_OUT = 20.0                 # Ø40.0 mm exact finished tire OD
RIM_CORE_R = 16.8                 # Ø33.6 mm rim core (~3.2 mm silicone wall)
TOOTH_R_OUT = 17.6                # radial interlock teeth tip radius
TOOTH_W = 2.6                     # tangential width of radial tooth
ROOT_R_IN = 15.6                  # radial root channel bottom radius
NUM_TEETH = 12
CENTER_GROOVE_W = 3.2             # circumferential axial-lock groove width
CENTER_GROOVE_R_IN = 15.8

# M5 steel hex nut weight pockets (6x on Ø19.6 mm BCD)
M5_NUT_AF = 8.2                   # across flats (+0.2 mm print clearance)
M5_NUT_DEPTH = 5.0
M5_NUT_BCD = 19.6                 # R = 9.8 mm -> outer vertex = 14.534 mm (< 15.6 mm root)

# TT motor double-flat shaft interface
TT_SHAFT_D = 5.3
TT_SHAFT_FLAT = 3.5
TT_SOCKET_DEPTH = 6.0
M25_BORE_R = 1.4

# 3-Piece Split Casting Mold
BASE_R = 28.0                     # Ø56.0 mm baseplate
BASE_H = 4.0                      # Z = 0.0 .. 4.0
COLLAR_R_IN = 24.0                # locks split half-shells coaxially
COLLAR_H = 2.0                    # Z = 4.0 .. 6.0
SHELL_WALL = 4.0                  # R = 20.0 .. 24.0
SHELL_LIP_H = 2.0                 # extra height above tire top for pouring
EAR_X_OUT = 33.0                  # clamping ear outer X
EAR_HALF_Y = 4.5                  # ear thickness per half-shell along Y
EAR_M3_X = 28.5                   # coaxial M3 clamping bolt center
EAR_M3_R = 1.6

# Wall thickness safety check around M5 pockets
_m5_outer_vertex = (M5_NUT_BCD / 2.0) + (M5_NUT_AF / math.sqrt(3.0))
_outer_wall = ROOT_R_IN - _m5_outer_vertex
_spoke_w = (M5_NUT_BCD / 2.0) - M5_NUT_AF
_inner_hub_wall = (M5_NUT_BCD / 2.0) - (M5_NUT_AF / 2.0) - (TT_SHAFT_D / 2.0 + 0.15)
assert _outer_wall >= 0.9, f"M5 outer wall too thin: {_outer_wall:.3f} mm"
assert _spoke_w >= 1.2, f"M5 spoke too thin: {_spoke_w:.3f} mm"
assert _inner_hub_wall >= 1.5, f"M5 inner hub wall too thin: {_inner_hub_wall:.3f} mm"


def build_toothed_rim(width_mm: float, socket_clearance: float = 0.0) -> Solid:
    """Toothed weighted rim seated on Z = BASE_H .. BASE_H + width_mm."""
    z0 = BASE_H
    with BuildPart() as bp:
        # 1. Core rim cylinder
        with BuildSketch(Plane.XY.offset(z0)):
            Circle(radius=RIM_CORE_R)
        extrude(amount=width_mm)

        # 2. 12x radial interlock teeth + 12x recessed root channels
        for i in range(NUM_TEETH):
            ang_t = i * (360.0 / NUM_TEETH)
            ang_r = ang_t + (180.0 / NUM_TEETH)
            # Tooth protruding radially to TOOTH_R_OUT
            with Locations(Rot(0, 0, ang_t)):
                with Locations((RIM_CORE_R + (TOOTH_R_OUT - RIM_CORE_R) / 2.0 - 0.3, 0.0, z0 + width_mm / 2.0)):
                    Box((TOOTH_R_OUT - RIM_CORE_R) + 0.6, TOOTH_W, width_mm)
            # Root channel recessed radially to ROOT_R_IN (alternating angular phase)
            with Locations(Rot(0, 0, ang_r)):
                with Locations((ROOT_R_IN + (RIM_CORE_R - ROOT_R_IN) / 2.0 + 0.2, 0.0, z0 + width_mm / 2.0)):
                    Box((RIM_CORE_R - ROOT_R_IN) + 0.4, TOOTH_W * 0.85, width_mm, mode=Mode.SUBTRACT)

        # 3. Circumferential center anchor groove (prevents axial peeling!)
        gz0 = z0 + (width_mm - CENTER_GROOVE_W) / 2.0
        with BuildSketch(Plane.XY.offset(gz0)):
            Circle(radius=TOOTH_R_OUT + 1.0)
            Circle(radius=CENTER_GROOVE_R_IN, mode=Mode.SUBTRACT)
        extrude(amount=CENTER_GROOVE_W, mode=Mode.SUBTRACT)

        # 4. 6x recessed M5 steel hex nut weight pockets on top face
        hex_r = M5_NUT_AF / math.sqrt(3.0)
        for i in range(6):
            ang_deg = i * 60.0
            ang = math.radians(ang_deg)
            px = (M5_NUT_BCD / 2.0) * math.cos(ang)
            py = (M5_NUT_BCD / 2.0) * math.sin(ang)
            with BuildSketch(Plane.XY.offset(z0 + width_mm)):
                with Locations((px, py)):
                    # Rotate so a vertex points radially outward (clean spokes!)
                    RegularPolygon(radius=hex_r, side_count=6, rotation=ang_deg)
            extrude(amount=-M5_NUT_DEPTH, mode=Mode.SUBTRACT)

        # 5. Double-flat TT shaft socket (bottom face Z = z0, depth 6.0 mm)
        with BuildSketch(Plane.XY.offset(z0)):
            Circle(radius=TT_SHAFT_D / 2.0 + socket_clearance)
            Rectangle(
                width=(TT_SHAFT_D + 2.0 * socket_clearance) * 2.0,
                height=TT_SHAFT_FLAT + 2.0 * socket_clearance,
                mode=Mode.INTERSECT,
            )
        extrude(amount=TT_SOCKET_DEPTH, mode=Mode.SUBTRACT)

        # 6. Center M2.5 screw bore through entire rim
        with BuildSketch(Plane.XY.offset(z0)):
            Circle(radius=M25_BORE_R)
        extrude(amount=width_mm, mode=Mode.SUBTRACT)

    part = bp.part
    part.color = Color("#22252A")
    return part


def build_cast_tire(width_mm: float, rim_solid: Solid) -> Solid:
    """Exact boolean silicone tire ring interlocking with `toothed_rim` (zero interference)."""
    z0 = BASE_H
    with BuildPart() as bp:
        with BuildSketch(Plane.XY.offset(z0)):
            Circle(radius=TIRE_R_OUT)
            Circle(radius=ROOT_R_IN - 0.2, mode=Mode.SUBTRACT)
        extrude(amount=width_mm)
    outer_ring = bp.part
    tire = outer_ring - rim_solid
    if not isinstance(tire, Solid):
        # Extract the main outer tire solid if boolean returns a Compound
        solids = tire.solids()
        tire = max(solids, key=lambda s: s.volume)
    tire.color = Color("#00A896")
    return tire


def build_mold_base(boss_clearance: float = 0.0) -> Solid:
    """Circular Ø56 mm mold baseplate + outer alignment collar + central double-flat TT boss."""
    with BuildPart() as bp:
        # Baseplate disc (Z = 0 .. 4.0)
        with BuildSketch(Plane.XY):
            Circle(radius=BASE_R)
        extrude(amount=BASE_H)

        # Concentric alignment collar (R = 24.0 .. 28.0, Z = 4.0 .. 6.0)
        with BuildSketch(Plane.XY.offset(BASE_H)):
            Circle(radius=BASE_R)
            Circle(radius=COLLAR_R_IN, mode=Mode.SUBTRACT)
        extrude(amount=COLLAR_H)

        # Integral central double-flat TT centering boss (Z = 4.0 .. 9.8, seals leak path!)
        r_b = max(0.5, TT_SHAFT_D / 2.0 + boss_clearance)
        f_b = max(0.5, TT_SHAFT_FLAT + 2.0 * boss_clearance)
        with BuildSketch(Plane.XY.offset(BASE_H)):
            Circle(radius=r_b)
            Rectangle(width=r_b * 3.0, height=f_b, mode=Mode.INTERSECT)
        extrude(amount=5.8)

    part = bp.part
    part.color = Color("#4A5568")
    return part


def build_mold_shell_half(width_mm: float, side_y: int) -> Solid:
    """Symmetric half-shell split along Y = 0 (side_y = +1 or -1) w/ M3 clamping ears."""
    z0 = BASE_H
    shell_h = width_mm + SHELL_LIP_H
    ear_z_bot = BASE_H + COLLAR_H
    ear_z_top = BASE_H + width_mm
    ear_h = ear_z_top - ear_z_bot
    bolt_z = BASE_H + width_mm / 2.0

    with BuildPart() as bp:
        # Full ring cavity (R = 20.0 .. 24.0, Z = 4.0 .. 4.0 + width_mm + 2.0)
        with BuildSketch(Plane.XY.offset(z0)):
            Circle(radius=COLLAR_R_IN)
            Circle(radius=TIRE_R_OUT, mode=Mode.SUBTRACT)
        extrude(amount=shell_h)

        # Cut away the opposite half along Y = 0
        cut_y_len = 80.0
        cut_y_center = -side_y * (cut_y_len / 2.0)
        with Locations((0.0, cut_y_center, z0 + shell_h / 2.0)):
            Box(80.0, cut_y_len, shell_h + 4.0, mode=Mode.SUBTRACT)

        # 2x external clamping ears at X = +/- (24.0 .. 33.0), Y = 0 .. side_y*4.5
        ear_len_x = EAR_X_OUT - COLLAR_R_IN + 1.0  # slight overlap into curved shell wall
        for side_x in (-1, 1):
            ex = side_x * (COLLAR_R_IN + EAR_X_OUT) / 2.0 - side_x * 0.5
            ey = side_y * (EAR_HALF_Y / 2.0)
            with Locations((ex, ey, (ear_z_bot + ear_z_top) / 2.0)):
                Box(ear_len_x, EAR_HALF_Y, ear_h)
            # Drill Ø3.2 mm M3 clamping bolt hole along Y
            with Locations((side_x * EAR_M3_X, ey, bolt_z)):
                with Locations(Rot(90, 0, 0)):
                    Cylinder(radius=EAR_M3_R, height=EAR_HALF_Y + 4.0, mode=Mode.SUBTRACT)

    part = bp.part
    part.color = Color("#D97706" if side_y > 0 else "#B45309")
    return part


def build_wheel_mold_kit(width_mm: float, tag: str, out_dir: Path) -> Compound:
    """Build 5-solid assembly (exact nominal fit) + export 3 printable STLs (w/ FDM clearances)."""
    rim = build_toothed_rim(width_mm, socket_clearance=0.0)
    rim.label = f"toothed_rim_{tag}"

    tire = build_cast_tire(width_mm, rim)
    tire.label = f"cast_silicone_tire_{tag}"

    base = build_mold_base(boss_clearance=0.0)
    base.label = f"mold_base_{tag}"

    shell_p = build_mold_shell_half(width_mm, 1)
    shell_p.label = f"mold_shell_pos_y_{tag}"

    shell_n = build_mold_shell_half(width_mm, -1)
    shell_n.label = f"mold_shell_neg_y_{tag}"

    assy = Compound(label=f"silicone_wheel_mold_{tag}", children=[rim, tire, base, shell_p, shell_n])

    # Export printable STLs with tuned FDM clearances!
    w_str = f"{width_mm:.1f}".replace(".", "_")
    rim_print = build_toothed_rim(width_mm, socket_clearance=0.15)
    base_print = build_mold_base(boss_clearance=-0.10)
    export_stl(rim_print, str(out_dir / f"{tag}_print_rim_{w_str}mm.stl"))
    export_stl(base_print, str(out_dir / f"{tag}_print_mold_base_{w_str}mm.stl"))
    export_stl(shell_p, str(out_dir / f"{tag}_print_mold_shell_half_{w_str}mm.stl"))

    print(
        f"[{tag.upper()}] Width={width_mm:.1f}mm | Rim Vol={rim.volume:.1f}mm^3 | "
        f"Silicone Vol={tire.volume:.1f}mm^3 (~{tire.volume * 0.0011:.1f}g @ 1.1 g/cm^3)"
    )
    return assy


def main_build() -> Compound:
    out_dir = Path(__file__).resolve().parent
    print(
        f"M5 Pocket Walls -> outer={_outer_wall:.2f}mm, spoke={_spoke_w:.2f}mm, "
        f"inner_hub={_inner_hub_wall:.2f}mm"
    )
    v1_assy = build_wheel_mold_kit(14.5, "v1", out_dir)
    export_step(v1_assy, str(out_dir / "v1_4wd_silicone_wheel_mold_assembly.step"))
    v2_assy = build_wheel_mold_kit(16.0, "v2", out_dir)
    return v2_assy


result = main_build()
part = result
