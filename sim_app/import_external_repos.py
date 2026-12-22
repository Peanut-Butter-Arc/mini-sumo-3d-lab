#!/usr/bin/env python3
"""
Import & normalize 8 external GitHub Mini-Sumo projects into Mini-Sumo 3D Lab assets.

Group A — REAL 3D STL CADs (converted from gitignored build_setup/ext_repos/):
  1. cytron_mddrc5   — https://github.com/CytronTechnologies/mddrc5          (License: NONE)
  2. at4ni_atani     — https://github.com/AT4NI/Mini-Sumo                    (License: NONE)
  3. jlukas_dodeca   — https://github.com/jlukas1001/mini-sumo               (License: NONE)

Group B — Representative Build123d shells from firmware/docs specs (no CAD STL in repo):
  4. celiobenj_gear24 — https://github.com/celiobenj/mini-sumo-robot-2024    (License: NONE)
  5. manuel_robosumo  — https://github.com/ManuelLopezB/RoboSumo             (License: NONE)
  6. soldado_raso     — https://github.com/mastromauro/SoldadoRaso           (License: NONE)
  7. ze_pequeno       — https://github.com/MinervaBots/ZePequeno             (License: NONE)
  8. mini_kaisei      — https://github.com/Raiden-Team/mini-Kaisei-BluePill-legacy (License: MIT)

All exported GLBs use native MuJoCo coordinates: Z-UP, +X forward, meters.
All collision STL parts are watertight convex hulls whose masses sum exactly to target_body_g.
"""

from __future__ import annotations

import json
import math
import shutil
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
import numpy as np
import trimesh
from trimesh.visual.material import PBRMaterial
from trimesh.visual.texture import TextureVisuals

from build123d import (
    Align,
    Box,
    BuildLine,
    BuildPart,
    BuildSketch,
    Cylinder,
    Locations,
    Plane,
    Polygon,
    Polyline,
    Pos,
    Rot,
    extrude,
    make_face,
)

ROOT = Path(__file__).resolve().parent.parent
EXT_DIR = ROOT / "build_setup" / "ext_repos"
ASSETS = ROOT / "sim_app" / "assets"
PREVIEW_DIR = ROOT / "build_setup" / "ext_orient"


def rgba(hex_str: str, a: int = 255) -> list[int]:
    h = hex_str.lstrip("#")
    return [int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), a]


def paint(mesh: trimesh.Trimesh, hex_color: str, metallic: float = 0.15, roughness: float = 0.55) -> trimesh.Trimesh:
    m = mesh.copy()
    m.visual = TextureVisuals(
        material=PBRMaterial(
            baseColorFactor=rgba(hex_color),
            metallicFactor=metallic,
            roughnessFactor=roughness,
        )
    )
    return m


def b123_to_trimesh(shape) -> trimesh.Trimesh:
    verts, tris = shape.tessellate(tolerance=0.25, angular_tolerance=0.25)
    v = np.array([[p.X, p.Y, p.Z] for p in verts], dtype=np.float64)
    f = np.array(tris, dtype=np.int64)
    m = trimesh.Trimesh(vertices=v, faces=f, process=True)
    m.fix_normals()
    return m


def make_convex(m: trimesh.Trimesh) -> trimesh.Trimesh:
    h = m.convex_hull
    h.fix_normals()
    return h


def make_box_mesh(size_xyz: tuple[float, float, float], center_xyz: tuple[float, float, float]) -> trimesh.Trimesh:
    m = trimesh.creation.box(extents=size_xyz)
    m.apply_translation(center_xyz)
    return m


def make_wedge_mesh(x_back: float, x_tip: float, half_y: float, z_bot: float, z_back_top: float, z_tip_top: float) -> trimesh.Trimesh:
    with BuildPart() as bp:
        with BuildSketch(Plane.XZ):
            with BuildLine():
                pts = [
                    (x_back, z_bot),
                    (x_tip, z_bot),
                    (x_tip, z_tip_top),
                    (x_back, z_back_top),
                ]
                Polyline(*pts, close=True)
            make_face()
        extrude(amount=half_y, both=True)
    return b123_to_trimesh(bp.part)


def make_profile_wedge(pts_xz: list[tuple[float, float]], half_y: float) -> trimesh.Trimesh:
    with BuildPart() as bp:
        with BuildSketch(Plane.XZ):
            with BuildLine():
                Polyline(*pts_xz, close=True)
            make_face()
        extrude(amount=half_y, both=True)
    return b123_to_trimesh(bp.part)


def export_robot_bundle(
    key: str,
    source_desc: str,
    license_note: str,
    visual_parts: list[tuple[str, trimesh.Trimesh, str, float, float]],
    col_specs: list[dict],
    target_body_g: float,
    base_wheel_d_mm: float,
    base_wheel_w_mm: float,
    chassis_half_w_mm: float,
    axles: list[list[float]],
    tire_color: str,
    bg_hex: str,
) -> dict:
    """
    visual_parts: [(name, mesh_mm_zup, hex_color, metallic, roughness), ...]
    col_specs: [{"name": str, "mesh": trimesh_mm, "category": str, "friction": str, "mass_g": float}, ...]
    """
    col_dir = ASSETS / f"{key}_col"
    if col_dir.exists():
        shutil.rmtree(col_dir)
    col_dir.mkdir(parents=True, exist_ok=True)

    # 1. Export Z-UP meters GLB
    scene = trimesh.Scene()
    all_mm_parts = []
    for pname, m_mm, col_hex, met, rgh in visual_parts:
        m_m = m_mm.copy()
        m_m.apply_scale(0.001)
        m_m = paint(m_m, col_hex, metallic=met, roughness=rgh)
        scene.add_geometry(m_m, node_name=pname)
        all_mm_parts.append((m_mm, col_hex))
    glb_path = ASSETS / f"{key}_body.glb"
    scene.export(str(glb_path), file_type="glb")

    # 2. Export watertight convex-hull STLs (meters!) summing EXACTLY to target_body_g
    raw_sum = sum(c["mass_g"] for c in col_specs)
    scale_m = target_body_g / raw_sum if raw_sum > 0 else 1.0
    cm_dict = {}
    mass_acc = 0.0
    for idx, cs in enumerate(col_specs):
        hull_mm = make_convex(cs["mesh"])
        assert hull_mm.is_watertight, f"{key} col {cs['name']} is NOT watertight!"
        vol_cm3 = float(abs(hull_mm.volume) / 1000.0)
        hull_m = hull_mm.copy()
        hull_m.apply_scale(0.001)
        cname = f"{key}_col_{idx:02d}_{cs['category']}"
        stl_path = col_dir / f"{cname}.stl"
        hull_m.export(str(stl_path), file_type="stl")
        if idx < len(col_specs) - 1:
            mg = round(cs["mass_g"] * scale_m, 2)
            mass_acc += mg
        else:
            mg = round(target_body_g - mass_acc, 2)
        cm_dict[cname] = {
            "label": cs["name"],
            "group": "body",
            "category": cs["category"],
            "friction": cs["friction"],
            "vol_cm3": round(vol_cm3, 2),
            "mass_g": mg,
            "tris": int(len(hull_m.faces)),
            "file": f"assets/{key}_col/{cname}.stl",
        }

    # 3. Physics JSON
    phys = {
        "source": source_desc,
        "license": license_note,
        "target_body_g": round(target_body_g, 2),
        "wings_total_g": 0.0,
        "wing_axis": None,
        "wing_max_deg": 0.0,
        "pivot_r_m": None,
        "pivot_l_m": None,
        "servo_stall_nm": 0.0,
        "base_wheel_d_mm": base_wheel_d_mm,
        "base_wheel_w_mm": base_wheel_w_mm,
        "chassis_half_w_mm": chassis_half_w_mm,
        "collision_meshes": cm_dict,
    }
    (ASSETS / f"{key}_physics.json").write_text(json.dumps(phys, indent=2), encoding="utf-8")

    # 4. Fallback PNG thumbnail (280x176) w/ wheels drawn
    render_thumb_png(key, all_mm_parts, axles, chassis_half_w_mm, base_wheel_d_mm, base_wheel_w_mm, tire_color, bg_hex)

    # Bounds summary
    comb = np.vstack([m.vertices for m, _ in all_mm_parts])
    glb_kb = glb_path.stat().st_size / 1024.0
    tot_col_g = sum(v["mass_g"] for v in cm_dict.values())
    print(f"OK {key:18s} | size={np.round(comb.max(0)-comb.min(0),1)} mm | z=[{comb[:,2].min():.1f},{comb[:,2].max():.1f}] | GLB={glb_kb:6.1f} KB | hulls={len(cm_dict):2d} | col_g={tot_col_g:.2f}")
    return {"key": key, "parts": all_mm_parts, "axles": axles, "chw": chassis_half_w_mm, "wd": base_wheel_d_mm, "ww": base_wheel_w_mm, "tcol": tire_color}


def make_wheel_cyl(x: float, y: float, r: float, w: float) -> trimesh.Trimesh:
    m = trimesh.creation.cylinder(radius=r, height=w, sections=24)
    # cylinder axis is Z; rotate 90 deg around X so axis is Y
    m.apply_transform(trimesh.transformations.rotation_matrix(math.pi / 2, [1, 0, 0]))
    m.apply_translation([x, y, r])
    return m


def render_thumb_png(key, parts, axles, chw, wd, ww, tire_color, bg_hex):
    fig = plt.figure(figsize=(2.8, 1.76), dpi=100, facecolor=bg_hex)
    ax = fig.add_axes([0, 0, 1, 1], projection="3d", facecolor=bg_hex)
    r = wd * 0.5
    y_abs = chw + ww * 0.5
    draw_list = list(parts)
    for ax_x_m, side in axles:
        draw_list.append((make_wheel_cyl(ax_x_m * 1000.0, side * y_abs, r, ww), tire_color))
    for m, col in draw_list:
        faces = m.faces
        if len(faces) > 6000:
            step = max(1, len(faces) // 4000)
            faces = faces[::step]
        pc = Poly3DCollection(m.vertices[faces], facecolor=col, edgecolor="#0f172a", linewidth=0.08, alpha=0.98)
        ax.add_collection3d(pc)
    ax.set_xlim(-55, 55)
    ax.set_ylim(-55, 55)
    ax.set_zlim(0, 72)
    ax.set_box_aspect([1, 1, 0.68])
    ax.view_init(elev=26, azim=-40)
    ax.set_axis_off()
    fig.savefig(ASSETS / f"thumb_{key}.png", dpi=100, facecolor=bg_hex)
    plt.close(fig)


# ─────────────────────────────────────────────────────────────────────────
# GROUP A: 3 REAL EXTERNAL STLs
# ─────────────────────────────────────────────────────────────────────────
def build_cytron_mddrc5() -> dict:
    body = trimesh.load(EXT_DIR / "cytron/3d-files/robot-sumo-500g-rc/Sumo500gRCBody.stl", force="mesh")
    brk = trimesh.load(EXT_DIR / "cytron/3d-files/robot-sumo-500g-rc/Sumo500gRCBracket.stl", force="mesh")
    # Verified from cytron_axes.png: nose wedge points -Y, bracket at +Y -> rotate +90 deg around Z!
    R90 = trimesh.transformations.rotation_matrix(math.pi / 2.0, [0, 0, 1])
    body.apply_transform(R90)
    brk.apply_transform(R90)
    shift = np.array([
        -(body.bounds[0, 0] + body.bounds[1, 0]) * 0.5,
        -(body.bounds[0, 1] + body.bounds[1, 1]) * 0.5,
        -body.bounds[0, 2] + 1.5,  # +1.5mm lift so Ø32x22mm official silicone wheels carry full weight!
    ])
    body.apply_translation(shift)
    brk.apply_translation(shift)

    # Separate steel blade lip + copper baseplate rim documented in Cytron README
    blade = make_wedge_mesh(x_back=31.0, x_tip=49.0, half_y=49.4, z_bot=0.0, z_back_top=1.7, z_tip_top=0.45)
    copper_base = make_box_mesh((70.0, 94.0, 1.2), (2.0, 0.0, 1.6))
    # Official Cytron MDDRC5 board (69.1 x 35.6 mm) + screw terminals + heatsink
    mddrc5_pcb = make_box_mesh((35.6, 62.0, 2.2), (2.0, 0.0, 16.5))
    term_blk = make_box_mesh((9.0, 26.0, 9.0), (-9.0, 0.0, 21.8))
    mdd_ic = make_box_mesh((14.0, 22.0, 5.0), (5.0, 0.0, 19.8))
    # 3S 11.1V LiPo pack (yellow/black XT60 vibe) mounted on rear deck
    lipo_3s = make_box_mesh((23.0, 38.0, 14.0), (-32.0, 0.0, 22.0))
    lipo_lbl = make_box_mesh((18.0, 28.0, 1.2), (-32.0, 0.0, 29.5))
    # 2x GM25 12V 580RPM brushed motor cans (Ø25mm) inside rear bracket
    gm_l = make_wheel_cyl(-32.0, 15.0, 10.5, 22.0)
    gm_r = make_wheel_cyl(-32.0, -15.0, 10.5, 22.0)
    # Fix motor Z center inside bracket
    gm_l.apply_translation([0.0, 0.0, 16.0 - 10.5])
    gm_r.apply_translation([0.0, 0.0, 16.0 - 10.5])

    visual_parts = [
        ("cytron_body_stl", body, "#1e293b", 0.22, 0.52),
        ("cytron_bracket_stl", brk, "#f97316", 0.18, 0.45),
        ("cytron_copper_base", copper_base, "#b45309", 0.78, 0.34),
        ("cytron_steel_blade", blade, "#cbd5e1", 0.86, 0.26),
        ("cytron_mddrc5_pcb", mddrc5_pcb, "#0f766e", 0.25, 0.45),
        ("cytron_term_blk", term_blk, "#2563eb", 0.15, 0.50),
        ("cytron_mdd_heatsink", mdd_ic, "#111827", 0.55, 0.35),
        ("cytron_lipo_3s", lipo_3s, "#1f2937", 0.15, 0.58),
        ("cytron_lipo_label", lipo_lbl, "#facc15", 0.15, 0.48),
        ("cytron_gm25_l", gm_l, "#94a3b8", 0.82, 0.30),
        ("cytron_gm25_r", gm_r, "#94a3b8", 0.82, 0.30),
    ]
    body_hull_front = make_box_mesh((46.0, 96.0, 26.0), (14.0, 0.0, 15.0))
    body_hull_rear = make_box_mesh((28.0, 50.0, 24.0), (-31.5, 0.0, 19.5))
    col_specs = [
        {"name": "cytron_body_front", "mesh": body_hull_front, "category": "chassis", "friction": "0.30 0.005 0.001", "mass_g": 100.0},
        {"name": "cytron_bracket_rear", "mesh": body_hull_rear, "category": "chassis", "friction": "0.30 0.005 0.001", "mass_g": 65.0},
        {"name": "cytron_steel_blade", "mesh": blade, "category": "blade", "friction": "0.08 0.001 0.0001", "mass_g": 45.0},
        {"name": "cytron_pcb_mddrc5", "mesh": mddrc5_pcb, "category": "pcb", "friction": "0.30 0.004 0.001", "mass_g": 36.5},
        {"name": "cytron_lipo_3s", "mesh": lipo_3s, "category": "battery", "friction": "0.30 0.004 0.001", "mass_g": 95.0},
        {"name": "cytron_ballast_rear", "mesh": make_box_mesh((20.0, 44.0, 5.0), (-29.0, 0.0, 5.2)), "category": "ballast", "friction": "0.20 0.002 0.0002", "mass_g": 95.0},
    ]
    return export_robot_bundle(
        key="cytron_mddrc5",
        source_desc="REAL STL: CytronTechnologies/mddrc5 (MDDRC5 + 3S LiPo + 2x GM25 12V 580RPM + Al+Sil Ø32x22)",
        license_note="Sin licencia explícita en repo (solo referencia local)",
        visual_parts=visual_parts,
        col_specs=col_specs,
        target_body_g=436.5,  # + 2*(10.75+20) = 498.0 g EXACT!
        base_wheel_d_mm=32.0,
        base_wheel_w_mm=22.0,
        chassis_half_w_mm=26.5,  # outer wheel ±48.5mm inside ±49.5mm wedge!
        axles=[[-0.032, 1], [-0.032, -1]],
        tire_color="#00a896",
        bg_hex="#101f26",
    )


def build_at4ni_atani() -> dict:
    raw = trimesh.load(EXT_DIR / "at4ni/3D_MODEL/ATANI_MODEL/AT2_3_ANT.STL", force="mesh")
    # Verified from at4ni_axes.png: nose wedge points +X ALREADY, Z is UP!
    shift = np.array([
        -(raw.bounds[0, 0] + raw.bounds[1, 0]) * 0.5,
        -(raw.bounds[0, 1] + raw.bounds[1, 1]) * 0.5,
        -raw.bounds[0, 2] + 1.2,  # +1.2mm floor clearance so Ø30mm wheels carry traction
    ])
    raw.apply_translation(shift)
    blade = make_wedge_mesh(x_back=31.0, x_tip=47.0, half_y=48.3, z_bot=0.0, z_back_top=1.5, z_tip_top=0.45)
    # Arduino Nano + mini-USB + red TB6612FNG carrier
    nano = make_box_mesh((18.0, 44.0, 2.5), (-14.0, 0.0, 24.0))
    usb_mini = make_box_mesh((8.0, 10.0, 4.0), (-20.0, -21.0, 26.2))
    tb = make_box_mesh((18.0, 18.0, 2.8), (-2.0, 0.0, 24.2))
    n20_l = make_box_mesh((24.0, 12.0, 10.0), (-16.0, 18.0, 14.0))
    n20_r = make_box_mesh((24.0, 12.0, 10.0), (-16.0, -18.0, 14.0))

    visual_parts = [
        ("at4ni_atani_stl", raw, "#dc2626", 0.14, 0.52),
        ("at4ni_blade_tip", blade, "#cbd5e1", 0.85, 0.28),
        ("at4ni_nano_ref", nano, "#0369a1", 0.22, 0.45),
        ("at4ni_usb_mini", usb_mini, "#cbd5e1", 0.85, 0.25),
        ("at4ni_tb6612", tb, "#b91c1c", 0.25, 0.44),
        ("at4ni_n20_l", n20_l, "#d97706", 0.72, 0.35),
        ("at4ni_n20_r", n20_r, "#d97706", 0.72, 0.35),
    ]
    # Note: keep rear wheel bay open in collision geometry too, and shift nose mass forward!
    col_wedge = make_wedge_mesh(x_back=2.0, x_tip=44.0, half_y=47.5, z_bot=1.4, z_back_top=30.0, z_tip_top=2.0)
    col_core = make_box_mesh((38.0, 56.0, 28.0), (-20.0, 0.0, 16.0))
    col_horns = make_box_mesh((16.0, 62.0, 16.0), (14.0, 0.0, 44.0))
    col_specs = [
        {"name": "at4ni_wedge", "mesh": col_wedge, "category": "chassis", "friction": "0.18 0.003 0.0005", "mass_g": 140.0},
        {"name": "at4ni_core", "mesh": col_core, "category": "chassis", "friction": "0.32 0.005 0.001", "mass_g": 115.0},
        {"name": "at4ni_horns", "mesh": col_horns, "category": "armor", "friction": "0.28 0.004 0.0005", "mass_g": 20.0},
        {"name": "at4ni_blade", "mesh": blade, "category": "blade", "friction": "0.08 0.001 0.0001", "mass_g": 35.0},
        {"name": "at4ni_nano_bat", "mesh": make_box_mesh((24.0, 42.0, 12.0), (-18.0, 0.0, 12.0)), "category": "battery", "friction": "0.30 0.004 0.001", "mass_g": 54.0},
        {"name": "at4ni_ballast", "mesh": make_box_mesh((26.0, 56.0, 4.5), (-15.0, 0.0, 4.5)), "category": "ballast", "friction": "0.18 0.002 0.0002", "mass_g": 70.0},
    ]
    return export_robot_bundle(
        key="at4ni_atani",
        source_desc="REAL STL: AT4NI/Mini-Sumo (AT2_3_ANT.STL, +X fwd, +Z up)",
        license_note="Sin licencia explícita en repo (solo referencia local)",
        visual_parts=visual_parts,
        col_specs=col_specs,
        target_body_g=434.0,  # + 2*(12+20) = 498.0 g
        base_wheel_d_mm=30.0,
        base_wheel_w_mm=14.0,
        chassis_half_w_mm=29.5,  # outer wheel ±43.5mm tucked inside ATANI rear rails (±48.5mm)!
        axles=[[-0.017, 1], [-0.017, -1]],
        tire_color="#00a896",
        bg_hex="#241114",
    )


def build_jlukas_dodeca() -> dict:
    ch = trimesh.load(EXT_DIR / "jlukas/diseno 3d/miniSumo stl/chasis.stl", force="mesh")
    td = trimesh.load(EXT_DIR / "jlukas/diseno 3d/miniSumo stl/tapaDerecha.stl", force="mesh")
    ti = trimesh.load(EXT_DIR / "jlukas/diseno 3d/miniSumo stl/tapaIzquierda.stl", force="mesh")
    # Lift +1.4mm so Ø35mm wheels (from rin_350.stl!) carry traction on Dohyo cleanly
    dz = 1.4
    for m in (ch, td, ti):
        m.apply_translation([0.0, 0.0, dz])

    # Lightweight faceted cap replacing 176k-face taoaUr.stl!
    with BuildPart() as bp_cap:
        with BuildSketch(Plane.XY.offset(56.8 + dz)):
            Polygon(*[(25 * math.cos(math.pi / 12 + i * math.pi / 6), 25 * math.sin(math.pi / 12 + i * math.pi / 6)) for i in range(12)])
        extrude(amount=3.0)
    top_cap = b123_to_trimesh(bp_cap.part)
    # Subtle front directional chevron badge + FlySky iBus Rx antenna + TB6612 inside
    chev = make_wedge_mesh(x_back=28.0, x_tip=41.5, half_y=12.0, z_bot=10.0, z_back_top=14.0, z_tip_top=10.5)
    ibus_rx = make_box_mesh((16.0, 22.0, 6.0), (-8.0, 0.0, 63.0))
    ant = b123_to_trimesh(Pos(-14.0, 8.0, 72.0) * Cylinder(0.9, 14.0))
    tb_chip = make_box_mesh((16.0, 16.0, 2.5), (8.0, 0.0, 62.5))

    visual_parts = [
        ("jlukas_chasis_stl", ch, "#10b981", 0.20, 0.48),
        ("jlukas_tapa_der_stl", td, "#1e293b", 0.28, 0.46),
        ("jlukas_tapa_izq_stl", ti, "#334155", 0.28, 0.46),
        ("jlukas_top_cap_lite", top_cap, "#0f172a", 0.35, 0.40),
        ("jlukas_front_mark", chev, "#facc15", 0.25, 0.42),
        ("jlukas_ibus_rx", ibus_rx, "#1f2937", 0.25, 0.48),
        ("jlukas_antenna", ant, "#eab308", 0.65, 0.30),
        ("jlukas_tb6612", tb_chip, "#dc2626", 0.25, 0.45),
    ]
    # Clean watertight dodecagonal prism collision hull (+ low-friction bottom skirt)
    with BuildPart() as bp_low:
        with BuildSketch(Plane.XY.offset(1.5)):
            Polygon(*[(40.5 * math.cos(i * math.pi / 6), 40.5 * math.sin(i * math.pi / 6)) for i in range(12)])
        extrude(amount=40.0)
    with BuildPart() as bp_top:
        with BuildSketch(Plane.XY.offset(41.5)):
            Polygon(*[(38.0 * math.cos(i * math.pi / 6), 38.0 * math.sin(i * math.pi / 6)) for i in range(12)])
        extrude(amount=18.5)
    col_low = b123_to_trimesh(bp_low.part)
    col_top = b123_to_trimesh(bp_top.part)
    col_specs = [
        {"name": "jlukas_dodeca_lower", "mesh": col_low, "category": "chassis", "friction": "0.18 0.003 0.0004", "mass_g": 210.0},
        {"name": "jlukas_dodeca_upper", "mesh": col_top, "category": "armor", "friction": "0.28 0.004 0.0005", "mass_g": 110.0},
        {"name": "jlukas_ballast_low", "mesh": make_box_mesh((36.0, 48.0, 8.0), (4.0, 0.0, 6.0)), "category": "ballast", "friction": "0.20 0.002 0.0002", "mass_g": 114.0},
    ]
    return export_robot_bundle(
        key="jlukas_dodeca",
        source_desc="REAL STL: jlukas1001/mini-sumo (chasis.stl + tapaDerecha/Izquierda.stl, Robotic People Fest champ)",
        license_note="Sin licencia explícita en repo (solo referencia local)",
        visual_parts=visual_parts,
        col_specs=col_specs,
        target_body_g=434.0,  # + 2*(14+18) = 498.0 g
        base_wheel_d_mm=35.0,
        base_wheel_w_mm=13.5,
        chassis_half_w_mm=36.0,  # 2*(36+13.5) = 99.0 mm!
        axles=[[-0.003, 1], [-0.003, -1]],
        tire_color="#00a896",
        bg_hex="#0c201b",
    )


# ─────────────────────────────────────────────────────────────────────────
# GROUP B: 5 FIRMWARE / DOCS-ONLY REPRESENTATIVE BUILD123D SHELLS
# ─────────────────────────────────────────────────────────────────────────
def build_celiobenj_gear24() -> dict:
    # Compact blue-titanium fighter w/ 2x MG996R 360° continuous servos + L298N red module w/ heatsink + ESP32 + buzzer
    body = make_profile_wedge([(-42, 2.0), (36, 2.0), (48, 2.0), (48, 4.0), (22, 34.0), (-42, 38.0)], half_y=33.0)
    cheek_l = make_wedge_mesh(12.0, 47.0, 7.0, 2.0, 14.0, 2.8)
    cheek_l.apply_translation([0.0, 40.0, 0.0])
    cheek_r = make_wedge_mesh(12.0, 47.0, 7.0, 2.0, 14.0, 2.8)
    cheek_r.apply_translation([0.0, -40.0, 0.0])
    blade = make_wedge_mesh(34.0, 50.0, 47.0, 0.0, 2.5, 0.45)
    servo_l = make_box_mesh((40.0, 20.0, 32.0), (-14.0, 20.5, 19.0))
    servo_r = make_box_mesh((40.0, 20.0, 32.0), (-14.0, -20.5, 19.0))
    l298_pcb = make_box_mesh((22.0, 24.0, 2.4), (-26.0, -14.0, 39.2))
    l298_hs = make_box_mesh((10.0, 16.0, 11.0), (-26.0, -14.0, 45.8))
    esp = make_box_mesh((28.0, 52.0, 3.5), (2.0, 0.0, 39.5))
    esp_can = make_box_mesh((14.0, 16.0, 2.8), (11.0, 0.0, 42.4))
    buzzer = b123_to_trimesh(Pos(-28.0, 18.0, 42.5) * Cylinder(6.0, 8.0))
    stripe = make_box_mesh((20.0, 42.0, 1.8), (22.0, 0.0, 34.8))
    visual_parts = [
        ("celio_body", body, "#1e293b", 0.25, 0.46),
        ("celio_cheek_l", cheek_l, "#2563eb", 0.25, 0.42),
        ("celio_cheek_r", cheek_r, "#2563eb", 0.25, 0.42),
        ("celio_blade", blade, "#e2e8f0", 0.85, 0.25),
        ("celio_mg996r_l", servo_l, "#111827", 0.15, 0.58),
        ("celio_mg996r_r", servo_r, "#111827", 0.15, 0.58),
        ("celio_l298n_pcb", l298_pcb, "#dc2626", 0.25, 0.45),
        ("celio_l298n_hs", l298_hs, "#94a3b8", 0.88, 0.26),
        ("celio_esp32", esp, "#1d4ed8", 0.30, 0.45),
        ("celio_esp_rf", esp_can, "#cbd5e1", 0.88, 0.24),
        ("celio_buzzer", buzzer, "#facc15", 0.55, 0.35),
        ("celio_accent", stripe, "#38bdf8", 0.20, 0.38),
    ]
    col_specs = [
        {"name": "celio_chassis", "mesh": body, "category": "chassis", "friction": "0.28 0.004 0.001", "mass_g": 180.0},
        {"name": "celio_blade", "mesh": blade, "category": "blade", "friction": "0.08 0.001 0.0001", "mass_g": 28.0},
        {"name": "celio_mg996r_pair", "mesh": make_box_mesh((40.0, 62.0, 30.0), (-14.0, 0.0, 19.0)), "category": "motor", "friction": "0.30 0.004 0.001", "mass_g": 110.0},
        {"name": "celio_bat_esp", "mesh": make_box_mesh((30.0, 52.0, 10.0), (-10.0, 0.0, 38.0)), "category": "battery", "friction": "0.30 0.004 0.001", "mass_g": 56.0},
        {"name": "celio_ballast", "mesh": make_box_mesh((22.0, 54.0, 6.0), (14.0, 0.0, 5.2)), "category": "ballast", "friction": "0.18 0.002 0.0002", "mass_g": 52.0},
    ]
    return export_robot_bundle(
        key="celiobenj_gear24",
        source_desc="PERFIL FW/DOCS: celiobenj/mini-sumo-robot-2024 (2nd place GEAR 2024, ESP32+Bluepad32+2×MG996R 360°)",
        license_note="Sin licencia explícita — carcasa representativa propia",
        visual_parts=visual_parts,
        col_specs=col_specs,
        target_body_g=426.0,  # + 2*(15+20) = 496.0 g
        base_wheel_d_mm=36.0,
        base_wheel_w_mm=14.0,
        chassis_half_w_mm=34.0,  # 2*(34+14) = 96.0 mm
        axles=[[-0.015, 1], [-0.015, -1]],
        tire_color="#343a42",
        bg_hex="#111b2e",
    )


def build_manuel_robosumo() -> dict:
    # FAITHFUL to real photos (pic_0.jpg, pic_1.jpg) & README BOM:
    # 5.5mm laser-cut finger-jointed MDF wedge, black steel blade + 3 screws, PIC16F877A PDIP + 4MHz crystal,
    # red Pololu TB6612FNG, XL6009 boost (8V), standing vertical HC-05 BT (rear-left!), 3x QTR-1RC, SLT20 33x20mm!
    body = make_profile_wedge([(-40, 1.8), (36, 1.8), (47, 1.8), (47, 3.2), (16, 26.0), (-40, 28.0)], half_y=28.8)
    wall_l = make_box_mesh((56.0, 5.5, 26.0), (-12.0, 26.5, 16.0))
    wall_r = make_box_mesh((56.0, 5.5, 26.0), (-12.0, -26.5, 16.0))
    cheek_l = make_wedge_mesh(12.0, 47.0, 10.0, 2.0, 12.0, 2.8)
    cheek_l.apply_translation([0.0, 38.8, 0.0])
    cheek_r = make_wedge_mesh(12.0, 47.0, 10.0, 2.0, 12.0, 2.8)
    cheek_r.apply_translation([0.0, -38.8, 0.0])
    skirt_f = make_box_mesh((22.0, 96.0, 2.5), (36.0, 0.0, 3.0))
    blade = make_wedge_mesh(34.0, 49.0, 49.0, 0.0, 2.0, 0.45)
    # 3 mounting screw heads on front steel blade
    scr_l = b123_to_trimesh(Pos(41.0, 32.0, 2.2) * Cylinder(2.2, 1.8))
    scr_c = b123_to_trimesh(Pos(41.0, 0.0, 2.2) * Cylinder(2.2, 1.8))
    scr_r = b123_to_trimesh(Pos(41.0, -32.0, 2.2) * Cylinder(2.2, 1.8))
    # Red painted MDF ramp trim + main green PCB + PIC16F877A + crystal + TB6612 + XL6009 + standing HC-05 + 3x QTR-1RC
    ramp_art = make_wedge_mesh(18.0, 38.0, 22.0, 9.5, 25.0, 9.8)
    main_pcb = make_box_mesh((46.0, 46.0, 2.0), (-12.0, 0.0, 28.8))
    pic_ic = make_box_mesh((38.0, 13.0, 4.0), (-12.0, 4.0, 31.6))
    xtal = make_box_mesh((10.0, 4.5, 3.5), (-6.0, -6.0, 31.4))
    tb = make_box_mesh((16.0, 18.0, 3.0), (2.0, 14.0, 31.2))
    xl6009 = make_box_mesh((22.0, 14.0, 6.0), (-16.0, -14.0, 32.8))
    # Standing vertical HC-05 Bluetooth module (exact placement from pic_0.jpg!)
    hc05 = make_box_mesh((3.2, 15.0, 28.0), (-34.0, 19.0, 42.0))
    hc_ant = make_box_mesh((3.4, 13.0, 6.0), (-34.0, 19.0, 52.5))
    # 3x QTR-1RC edge sensors (2 front corners + 1 rear center!)
    qtr_l = make_box_mesh((7.0, 10.0, 4.0), (42.0, 36.0, 4.0))
    qtr_r = make_box_mesh((7.0, 10.0, 4.0), (42.0, -36.0, 4.0))
    qtr_b = make_box_mesh((7.0, 10.0, 4.0), (-39.0, 0.0, 6.0))
    visual_parts = [
        ("manuel_body_mdf", body, "#b08968", 0.06, 0.82),
        ("manuel_wall_l", wall_l, "#3e2723", 0.05, 0.86),
        ("manuel_wall_r", wall_r, "#3e2723", 0.05, 0.86),
        ("manuel_cheek_l", cheek_l, "#9c6644", 0.06, 0.82),
        ("manuel_cheek_r", cheek_r, "#9c6644", 0.06, 0.82),
        ("manuel_skirt_black", skirt_f, "#111827", 0.45, 0.42),
        ("manuel_blade", blade, "#cbd5e1", 0.88, 0.24),
        ("manuel_scr_l", scr_l, "#94a3b8", 0.90, 0.22),
        ("manuel_scr_c", scr_c, "#94a3b8", 0.90, 0.22),
        ("manuel_scr_r", scr_r, "#94a3b8", 0.90, 0.22),
        ("manuel_ramp_red", ramp_art, "#b91c1c", 0.08, 0.72),
        ("manuel_main_pcb", main_pcb, "#15803d", 0.20, 0.48),
        ("manuel_pic16f877a", pic_ic, "#111827", 0.15, 0.62),
        ("manuel_xtal_4mhz", xtal, "#e2e8f0", 0.92, 0.20),
        ("manuel_tb6612", tb, "#dc2626", 0.25, 0.45),
        ("manuel_xl6009", xl6009, "#0284c7", 0.25, 0.46),
        ("manuel_hc05", hc05, "#1d4ed8", 0.22, 0.44),
        ("manuel_hc05_ant", hc_ant, "#eab308", 0.75, 0.30),
        ("manuel_qtr_l", qtr_l, "#0f172a", 0.20, 0.50),
        ("manuel_qtr_r", qtr_r, "#0f172a", 0.20, 0.50),
        ("manuel_qtr_b", qtr_b, "#0f172a", 0.20, 0.50),
    ]
    col_specs = [
        {"name": "manuel_chassis", "mesh": body, "category": "chassis", "friction": "0.28 0.004 0.001", "mass_g": 155.0},
        {"name": "manuel_skirt", "mesh": skirt_f, "category": "chassis", "friction": "0.20 0.003 0.0005", "mass_g": 30.0},
        {"name": "manuel_blade", "mesh": blade, "category": "blade", "friction": "0.08 0.001 0.0001", "mass_g": 35.0},
        {"name": "manuel_jsumo_bat", "mesh": make_box_mesh((46.0, 50.0, 18.0), (-14.0, 0.0, 14.0)), "category": "battery", "friction": "0.30 0.004 0.001", "mass_g": 115.0},
        {"name": "manuel_ballast", "mesh": make_box_mesh((24.0, 52.0, 5.0), (14.0, 0.0, 4.8)), "category": "ballast", "friction": "0.18 0.002 0.0002", "mass_g": 95.0},
    ]
    return export_robot_bundle(
        key="manuel_robosumo",
        source_desc="PERFIL FW/DOCS: ManuelLopezB/RoboSumo (PIC16F877A + TB6612FNG + 2× JSumo Core + SLT20 33×20mm)",
        license_note="Sin licencia explícita — carcasa representativa propia",
        visual_parts=visual_parts,
        col_specs=col_specs,
        target_body_g=430.0,  # + 2*(16+18) = 498.0 g
        base_wheel_d_mm=33.0,
        base_wheel_w_mm=20.0,
        chassis_half_w_mm=29.5,  # 2*(29.5+20) = 99.0 mm (authentic wide SLT20 tires!)
        axles=[[-0.017, 1], [-0.017, -1]],
        tire_color="#00a896",
        bg_hex="#0c1c2c",
    )


def build_soldado_raso() -> dict:
    # Olive tactical autonomous 500g Mini-Sumo w/ 3× VL53L0X ToF (0x30/31/32 purple breakouts) + 2× QRE1113 + ESP32
    body = make_profile_wedge([(-41, 1.8), (35, 1.8), (47, 1.8), (47, 3.8), (18, 29.0), (-26, 33.0), (-41, 29.0)], half_y=32.5)
    cheek_l = make_wedge_mesh(12.0, 47.0, 7.5, 2.0, 14.0, 2.8)
    cheek_l.apply_translation([0.0, 40.0, 0.0])
    cheek_r = make_wedge_mesh(12.0, 47.0, 7.5, 2.0, 14.0, 2.8)
    cheek_r.apply_translation([0.0, -40.0, 0.0])
    blade = make_wedge_mesh(34.0, 49.0, 48.0, 0.0, 2.2, 0.45)
    visor = make_box_mesh((10.0, 56.0, 8.0), (26.0, 0.0, 24.5))
    tof_c = make_box_mesh((3.5, 13.0, 7.0), (31.2, 0.0, 24.5))
    tof_l = make_box_mesh((3.5, 13.0, 7.0), (29.5, 19.0, 24.5))
    tof_r = make_box_mesh((3.5, 13.0, 7.0), (29.5, -19.0, 24.5))
    tof_l.apply_transform(trimesh.transformations.rotation_matrix(math.radians(24), [0, 0, 1], point=[29.5, 19.0, 24.5]))
    tof_r.apply_transform(trimesh.transformations.rotation_matrix(math.radians(-24), [0, 0, 1], point=[29.5, -19.0, 24.5]))
    qre_l = make_box_mesh((7.0, 9.0, 3.0), (41.0, 28.0, 3.8))
    qre_r = make_box_mesh((7.0, 9.0, 3.0), (41.0, -28.0, 3.8))
    hat = make_box_mesh((28.0, 44.0, 3.5), (-14.0, 0.0, 34.8))
    esp_rf = make_box_mesh((14.0, 16.0, 2.5), (-8.0, 0.0, 37.6))
    led = make_box_mesh((4.0, 12.0, 2.5), (-32.0, 0.0, 33.0))
    visual_parts = [
        ("soldado_hull", body, "#4d7c0f", 0.14, 0.58),
        ("soldado_cheek_l", cheek_l, "#292524", 0.22, 0.52),
        ("soldado_cheek_r", cheek_r, "#292524", 0.22, 0.52),
        ("soldado_blade", blade, "#cbd5e1", 0.85, 0.28),
        ("soldado_visor", visor, "#1c1917", 0.22, 0.42),
        ("soldado_tof_c", tof_c, "#9333ea", 0.20, 0.35),
        ("soldado_tof_l", tof_l, "#9333ea", 0.20, 0.35),
        ("soldado_tof_r", tof_r, "#9333ea", 0.20, 0.35),
        ("soldado_qre_l", qre_l, "#020617", 0.18, 0.42),
        ("soldado_qre_r", qre_r, "#020617", 0.18, 0.42),
        ("soldado_esp32", hat, "#1e293b", 0.25, 0.48),
        ("soldado_esp_rf", esp_rf, "#cbd5e1", 0.85, 0.24),
        ("soldado_led", led, "#facc15", 0.10, 0.25),
    ]
    col_specs = [
        {"name": "soldado_chassis", "mesh": body, "category": "chassis", "friction": "0.28 0.004 0.001", "mass_g": 180.0},
        {"name": "soldado_blade", "mesh": blade, "category": "blade", "friction": "0.08 0.001 0.0001", "mass_g": 32.0},
        {"name": "soldado_visor", "mesh": visor, "category": "armor", "friction": "0.25 0.004 0.001", "mass_g": 18.0},
        {"name": "soldado_bat_n20", "mesh": make_box_mesh((44.0, 50.0, 18.0), (-14.0, 0.0, 14.0)), "category": "battery", "friction": "0.30 0.004 0.001", "mass_g": 100.0},
        {"name": "soldado_ballast", "mesh": make_box_mesh((24.0, 56.0, 5.0), (14.0, 0.0, 4.8)), "category": "ballast", "friction": "0.18 0.002 0.0002", "mass_g": 102.0},
    ]
    return export_robot_bundle(
        key="soldado_raso",
        source_desc="PERFIL FW/DOCS: mastromauro/SoldadoRaso (500g auto, ESP32+Bluepad32, 3× VL53L0X + 2× QRE1113)",
        license_note="Sin licencia explícita — carcasa representativa propia",
        visual_parts=visual_parts,
        col_specs=col_specs,
        target_body_g=432.0,  # + 2*(12+20) = 496.0 g
        base_wheel_d_mm=32.0,
        base_wheel_w_mm=15.0,
        chassis_half_w_mm=33.5,  # 97.0 mm
        axles=[[-0.018, 1], [-0.018, -1]],
        tire_color="#00a896",
        bg_hex="#182012",
    )


def build_ze_pequeno() -> dict:
    # MinervaBots gold/obsidian low-angle wedge (Winter XIII): 2x IR + 2x Edge + DIP-4 switch + Start button + LED
    body = make_profile_wedge([(-41, 1.8), (36, 1.8), (48, 1.8), (48, 3.0), (10, 22.0), (-41, 25.0)], half_y=32.2)
    cheek_l = make_wedge_mesh(-6.0, 46.0, 8.0, 2.0, 17.0, 2.8)
    cheek_l.apply_translation([0.0, 40.0, 0.0])
    cheek_r = make_wedge_mesh(-6.0, 46.0, 8.0, 2.0, 17.0, 2.8)
    cheek_r.apply_translation([0.0, -40.0, 0.0])
    blade = make_wedge_mesh(34.0, 49.5, 48.8, 0.0, 2.0, 0.40)
    bar = make_box_mesh((8.0, 52.0, 5.0), (12.0, 0.0, 23.5))
    ir_l = make_box_mesh((4.0, 10.0, 4.0), (16.5, 16.0, 23.5))
    ir_r = make_box_mesh((4.0, 10.0, 4.0), (16.5, -16.0, 23.5))
    dip4 = make_box_mesh((11.0, 14.0, 4.0), (-26.0, 16.0, 26.8))
    btn_on = b123_to_trimesh(Pos(-26.0, -16.0, 27.0) * Cylinder(3.5, 4.5))
    stripe = make_box_mesh((46.0, 16.0, 1.6), (-14.0, 0.0, 25.5))
    visual_parts = [
        ("ze_body", body, "#111827", 0.28, 0.44),
        ("ze_cheek_l", cheek_l, "#eab308", 0.30, 0.38),
        ("ze_cheek_r", cheek_r, "#eab308", 0.30, 0.38),
        ("ze_blade", blade, "#e2e8f0", 0.88, 0.22),
        ("ze_sensor_bar", bar, "#f59e0b", 0.20, 0.35),
        ("ze_ir_l", ir_l, "#ef4444", 0.10, 0.20),
        ("ze_ir_r", ir_r, "#ef4444", 0.10, 0.20),
        ("ze_dip4", dip4, "#2563eb", 0.20, 0.42),
        ("ze_btn_on", btn_on, "#ef4444", 0.20, 0.38),
        ("ze_gold_stripe", stripe, "#facc15", 0.45, 0.32),
    ]
    col_specs = [
        {"name": "ze_chassis", "mesh": body, "category": "chassis", "friction": "0.24 0.004 0.0008", "mass_g": 165.0},
        {"name": "ze_cheek_l", "mesh": cheek_l, "category": "armor", "friction": "0.22 0.003 0.0005", "mass_g": 18.0},
        {"name": "ze_cheek_r", "mesh": cheek_r, "category": "armor", "friction": "0.22 0.003 0.0005", "mass_g": 18.0},
        {"name": "ze_blade", "mesh": blade, "category": "blade", "friction": "0.08 0.001 0.0001", "mass_g": 36.0},
        {"name": "ze_bat_n20", "mesh": make_box_mesh((42.0, 48.0, 16.0), (-15.0, 0.0, 12.0)), "category": "battery", "friction": "0.30 0.004 0.001", "mass_g": 95.0},
        {"name": "ze_ballast", "mesh": make_box_mesh((26.0, 56.0, 4.5), (15.0, 0.0, 4.5)), "category": "ballast", "friction": "0.18 0.002 0.0002", "mass_g": 100.0},
    ]
    return export_robot_bundle(
        key="ze_pequeno",
        source_desc="PERFIL FW/DOCS: MinervaBots/ZePequeno (500g Winter XIII, arc-search & edge FSM)",
        license_note="Sin licencia explícita — carcasa representativa propia",
        visual_parts=visual_parts,
        col_specs=col_specs,
        target_body_g=432.0,  # + 2*(12+20) = 496.0 g
        base_wheel_d_mm=30.0,
        base_wheel_w_mm=16.0,
        chassis_half_w_mm=33.0,  # 98.0 mm
        axles=[[-0.017, 1], [-0.017, -1]],
        tire_color="#00a896",
        bg_hex="#211b0d",
    )


def build_mini_kaisei() -> dict:
    # Raiden-Team mini-Kaisei (MIT, Robochallenge BR 2024 / RSM 2025):
    # STM32F103C8T6 BluePill, 9x distance sensors (8 watch arc + 1 attack), 4x corner line sensors, servo flag arm
    body = make_profile_wedge([(-41, 1.8), (37, 1.8), (48, 1.8), (48, 2.8), (8, 19.5), (-41, 22.5)], half_y=30.8)
    cheek_l = make_wedge_mesh(8.0, 48.0, 9.2, 2.0, 12.0, 2.6)
    cheek_l.apply_translation([0.0, 40.0, 0.0])
    cheek_r = make_wedge_mesh(8.0, 48.0, 9.2, 2.0, 12.0, 2.6)
    cheek_r.apply_translation([0.0, -40.0, 0.0])
    blade = make_wedge_mesh(34.0, 50.0, 49.4, 0.0, 1.8, 0.35)
    bluepill = make_box_mesh((23.0, 53.0, 2.6), (-14.0, 0.0, 23.6))
    bp_usb = make_box_mesh((6.0, 8.0, 3.0), (-24.0, 0.0, 25.8))
    drv_l = make_box_mesh((10.0, 10.0, 2.0), (-14.0, 20.0, 23.4))
    drv_r = make_box_mesh((10.0, 10.0, 2.0), (-14.0, -20.0, 23.4))
    flag_arm = make_box_mesh((46.0, 3.0, 16.0), (-2.0, -28.0, 30.0))
    flag_tip = make_box_mesh((10.0, 4.0, 16.0), (22.0, -28.0, 30.0))
    fin_l = make_wedge_mesh(-38.0, 12.0, 2.0, 22.0, 31.0, 22.5)
    fin_l.apply_translation([0.0, 26.0, 0.0])
    visor = make_box_mesh((8.0, 52.0, 5.0), (14.0, 0.0, 20.8))
    visual_parts = [
        ("kaisei_body", body, "#b91c1c", 0.28, 0.40),
        ("kaisei_cheek_l", cheek_l, "#111827", 0.30, 0.44),
        ("kaisei_cheek_r", cheek_r, "#111827", 0.30, 0.44),
        ("kaisei_blade", blade, "#e2e8f0", 0.90, 0.20),
        ("kaisei_bluepill", bluepill, "#2563eb", 0.25, 0.38),
        ("kaisei_bp_usb", bp_usb, "#cbd5e1", 0.88, 0.22),
        ("kaisei_drv_l", drv_l, "#0f172a", 0.28, 0.42),
        ("kaisei_drv_r", drv_r, "#0f172a", 0.28, 0.42),
        ("kaisei_flag_arm", flag_arm, "#0f172a", 0.32, 0.44),
        ("kaisei_flag_tip", flag_tip, "#ef4444", 0.22, 0.36),
        ("kaisei_fin_l", fin_l, "#111827", 0.28, 0.44),
        ("kaisei_visor", visor, "#020617", 0.15, 0.30),
    ]
    # Add 9 cyan LED/optical pips across front arc visor (8 watch + 1 center attack!)
    for idx, yy in enumerate(np.linspace(-23.0, 23.0, 9)):
        pip = make_box_mesh((2.6, 2.8, 2.6), (18.4, float(yy), 21.0 + (1.2 if idx == 4 else 0.0)))
        visual_parts.append((f"kaisei_sens_{idx}", pip, "#facc15" if idx == 4 else "#38bdf8", 0.12, 0.20))
    col_specs = [
        {"name": "kaisei_chassis", "mesh": body, "category": "chassis", "friction": "0.22 0.004 0.0006", "mass_g": 150.0},
        {"name": "kaisei_blade", "mesh": blade, "category": "blade", "friction": "0.08 0.001 0.0001", "mass_g": 42.0},
        {"name": "kaisei_flag", "mesh": flag_arm, "category": "armor", "friction": "0.25 0.004 0.0005", "mass_g": 14.0},
        {"name": "kaisei_jsumo_bat", "mesh": make_box_mesh((44.0, 50.0, 15.0), (-15.0, 0.0, 11.5)), "category": "battery", "friction": "0.30 0.004 0.001", "mass_g": 110.0},
        {"name": "kaisei_ballast", "mesh": make_box_mesh((28.0, 54.0, 4.5), (15.0, 0.0, 4.5)), "category": "ballast", "friction": "0.18 0.002 0.0002", "mass_g": 114.0},
    ]
    return export_robot_bundle(
        key="mini_kaisei",
        source_desc="PERFIL FW/DOCS (MIT): Raiden-Team/mini-Kaisei-BluePill-legacy (STM32F103C8T6, Robochallenge BR 2024 / RSM 2025)",
        license_note="Licencia MIT — carcasa representativa propia",
        visual_parts=visual_parts,
        col_specs=col_specs,
        target_body_g=430.0,  # + 2*(16+18) = 498.0 g
        base_wheel_d_mm=30.0,
        base_wheel_w_mm=18.0,
        chassis_half_w_mm=31.5,  # 2*(31.5+18) = 99.0 mm
        axles=[[-0.018, 1], [-0.018, -1]],
        tire_color="#00c4b4",
        bg_hex="#260f13",
    )


def render_contact_sheet(items: list[dict], out_path: Path) -> None:
    fig = plt.figure(figsize=(16, 8), facecolor="#0b1120")
    fig.suptitle("8 External Mini-Sumo Robots — Converted Z-UP / +X Forward (Red=+X Nose)", color="white", fontweight="bold", fontsize=13)
    for i, it in enumerate(items, 1):
        ax = fig.add_subplot(2, 4, i, projection="3d", facecolor="#131c2e")
        r = it["wd"] * 0.5
        y_abs = it["chw"] + it["ww"] * 0.5
        draw_list = list(it["parts"])
        for ax_x_m, side in it["axles"]:
            draw_list.append((make_wheel_cyl(ax_x_m * 1000.0, side * y_abs, r, it["ww"]), it["tcol"]))
        for m, col in draw_list:
            faces = m.faces
            if len(faces) > 6000:
                faces = faces[::max(1, len(faces) // 4000)]
            ax.add_collection3d(Poly3DCollection(m.vertices[faces], facecolor=col, edgecolor="#0f172a", linewidth=0.06, alpha=0.96))
        ax.quiver(0, 0, 12, 58, 0, 0, color="#ef4444", lw=1.8, arrow_length_ratio=0.14)
        ax.set_xlim(-55, 58)
        ax.set_ylim(-55, 55)
        ax.set_zlim(0, 68)
        ax.set_box_aspect([1, 1, 0.65])
        ax.view_init(elev=24, azim=-38)
        ax.set_axis_off()
        ax.set_title(it["key"], color="#e2e8f0", fontsize=10, fontweight="bold")
    plt.tight_layout()
    plt.savefig(out_path, dpi=130, facecolor="#0b1120")
    plt.close(fig)


def main():
    PREVIEW_DIR.mkdir(parents=True, exist_ok=True)
    items = [
        build_cytron_mddrc5(),
        build_at4ni_atani(),
        build_jlukas_dodeca(),
        build_celiobenj_gear24(),
        build_manuel_robosumo(),
        build_soldado_raso(),
        build_ze_pequeno(),
        build_mini_kaisei(),
    ]
    sheet = PREVIEW_DIR / "all_8_converted.png"
    render_contact_sheet(items, sheet)
    print(f"CONTACT SHEET SAVED -> {sheet}")


if __name__ == "__main__":
    main()
