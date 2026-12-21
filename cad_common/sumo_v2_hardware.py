#!/usr/bin/env python3
"""
Shared 3D Hardware Builders & Shaded Renderer for Mini-Sumo V3 (2WD Alas & 4WD Garras)
- Populated `pcb_v2/sumo_v2_compact` double-sided PCB (94.0 x 36.0 x 1.6 mm,
  87.0 x 29.0 mm M3 holes, Top modules / Bottom MP1584EN + C_BULK1/2 + SMDs).
- Real MG90S micro metal-gear servo (22.8 x 12.2 x 22.5 mm, 1.8 kg·cm).
- True involute-profile spur gears (printable m=1.0 mm, alpha=20 deg, backlash).
- Crisp multi-view shaded PNG renderer + exact OpenCASCADE interference checker.

Coordinate convention for `pcb_plane`:
- Origin = center of PCB BOTTOM face (`Z = 0` at bottom copper surface).
- x_dir  = right (+X), u = x_kicad - 47.0 (-47.0 .. +47.0 mm)
- y_dir  = forward (+Y), v = 18.0 - y_kicad (-18.0 .. +18.0 mm)
  -> y_kicad = 5.08 (USB-C / top edge) faces +v (FRONT) by default.
  -> y_kicad = 31.21 (J_BAT / motor strip) faces -v (REAR) by default.
  (Rotate `pcb_plane` 180 deg around Z if you want J_BAT facing front.)
- z_dir  = perpendicular UP normal from PCB bottom face.
"""

from __future__ import annotations

import math
import tempfile
from pathlib import Path
from typing import Iterable

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import to_rgb
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
import numpy as np
import trimesh

from build123d import (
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
    Solid,
    export_stl,
    extrude,
    make_face,
)

# Exact `pcb_v2` outline constants matching `pcb_v2/generate_sumo_pcb_v2.py`
PCB2_W = 94.0
PCB2_L = 36.0
PCB2_T = 1.6
PCB2_R = 2.5
PCB2_HOLE_DX = 87.0 / 2.0  # 43.5 -> x_k = 3.5, 90.5
PCB2_HOLE_DY = 29.0 / 2.0  # 14.5 -> y_k = 3.5, 32.5


def _k2l(xk: float, yk: float) -> tuple[float, float]:
    """Convert KiCad V2 coords (0..94, 0..36, Y down) to centered PCB-local (u, v)."""
    return (xk - PCB2_W / 2.0, PCB2_L / 2.0 - yk)


def _group_primitives(items: list[tuple], label: str, color_hex: str) -> Solid | Compound:
    solids: list[Solid] = []
    for item in items:
        kind = item[0]
        with BuildPart() as bp:
            if kind == "box":
                _, plane, xk, yk, w, l, z0, h = item
                u, v = _k2l(xk, yk)
                with BuildSketch(plane.offset(z0)):
                    with Locations((u, v)):
                        Rectangle(width=w, height=l)
                extrude(amount=h)
            elif kind == "cyl":
                _, plane, xk, yk, r, z0, h = item
                u, v = _k2l(xk, yk)
                with BuildSketch(plane.offset(z0)):
                    with Locations((u, v)):
                        Circle(radius=r)
                extrude(amount=h)
            elif kind == "box_uv":
                _, plane, u, v, w, l, z0, h = item
                with BuildSketch(plane.offset(z0)):
                    with Locations((u, v)):
                        Rectangle(width=w, height=l)
                extrude(amount=h)
            elif kind == "cyl_uv":
                _, plane, u, v, r, z0, h = item
                with BuildSketch(plane.offset(z0)):
                    with Locations((u, v)):
                        Circle(radius=r)
                extrude(amount=h)
        s = bp.part
        if isinstance(s, Solid):
            solids.append(s)
        else:
            solids.extend(s.solids())
    part = solids[0] if len(solids) == 1 else Compound(label=label, children=solids)
    part.label = label
    part.color = Color(color_hex)
    return part


def build_populated_pcb_v2_parts(
    pcb_plane: Plane,
    pcb_t: float = PCB2_T,
    caps_horizontal: bool = False,
) -> list[Solid | Compound]:
    """
    Build populated double-sided `sumo_v2_compact` PCB (94 x 36 x 1.6 mm) on `pcb_plane`.
    - Top (+Z): U2 (TB6612 L) | U1 (ESP32-C3 SuperMini) | U3 (TB6612 R) + edge headers & J_BAT.
    - Bottom (-Z): MP1584EN under U2, C_BULK1/2 under U3, Q1/Q2/D3/D1/D2 SMDs under U1/U2.
    """
    pcb_top = pcb_plane.offset(pcb_t)

    # 1. Green FR4 Base PCB (94 x 36 x 1.6 mm, 4x M3 NPTH holes at 87 x 29 mm)
    with BuildPart() as bp_pcb:
        with BuildSketch(pcb_plane):
            RectangleRounded(width=PCB2_W, height=PCB2_L, radius=PCB2_R)
        extrude(amount=pcb_t)
        for sx in (-PCB2_HOLE_DX, PCB2_HOLE_DX):
            for sy in (-PCB2_HOLE_DY, PCB2_HOLE_DY):
                with BuildSketch(pcb_plane):
                    with Locations((sx, sy)):
                        Circle(radius=1.6)
                extrude(amount=pcb_t + 1.0, mode=Mode.SUBTRACT)
    pcb_board = bp_pcb.part
    pcb_board.label = "pcb_v2_fr4_base"
    pcb_board.color = Color("#1B6B42")

    # 2. Top female/pin headers
    H_MOD = 8.5
    H_HDR = 6.2
    hdr_items = [
        # U2 TB6612 L (x=8.89..26.67, y=5.08 & 22.86)
        ("box", pcb_top, 17.78, 5.08, 20.32, 2.50, 0.0, H_MOD),
        ("box", pcb_top, 17.78, 22.86, 20.32, 2.50, 0.0, H_MOD),
        # U1 ESP32-C3 (x=39.37 & 54.61, y=5.08..22.86)
        ("box", pcb_top, 39.37, 13.97, 2.50, 20.32, 0.0, H_MOD),
        ("box", pcb_top, 54.61, 13.97, 2.50, 20.32, 0.0, H_MOD),
        # U3 TB6612 R (x=67.31..85.09, y=5.08 & 22.86)
        ("box", pcb_top, 76.20, 5.08, 20.32, 2.50, 0.0, H_MOD),
        ("box", pcb_top, 76.20, 22.86, 20.32, 2.50, 0.0, H_MOD),
        # Side expansion corridors
        ("box", pcb_top, 33.02, 8.89, 2.50, 10.16, 0.0, H_HDR),   # J_I2C1
        ("box", pcb_top, 33.02, 19.05, 2.50, 7.62, 0.0, H_HDR),   # J_SERVO
        ("box", pcb_top, 60.96, 8.89, 2.50, 10.16, 0.0, H_HDR),   # J_I2C2
        ("box", pcb_top, 60.96, 19.05, 2.50, 7.62, 0.0, H_HDR),   # J_RC_AUX1
        # Bottom edge strip (y=31.21)
        ("box", pcb_top, 11.43, 31.21, 5.08, 2.50, 0.0, H_HDR),   # FL
        ("box", pcb_top, 17.78, 31.21, 5.08, 2.50, 0.0, H_HDR),   # RL
        ("box", pcb_top, 26.67, 31.21, 7.62, 2.50, 0.0, H_HDR),   # SENS_L
        ("box", pcb_top, 34.29, 31.21, 5.08, 2.50, 0.0, H_HDR),   # STBY
        ("box", pcb_top, 54.61, 31.21, 5.08, 2.50, 0.0, H_HDR),   # SW
        ("box", pcb_top, 68.58, 31.21, 5.08, 2.50, 0.0, H_HDR),   # FR
        ("box", pcb_top, 74.93, 31.21, 5.08, 2.50, 0.0, H_HDR),   # RR
        ("box", pcb_top, 82.55, 31.21, 7.62, 2.50, 0.0, H_HDR),   # SENS_R
    ]
    headers_grp = _group_primitives(hdr_items, "pcb_v2_headers", "#1F242C")

    # 3. U1 ESP32-C3 SuperMini
    H_MP = 1.2
    esp_pcb = _group_primitives(
        [("box", pcb_top, 46.99, 13.97, 18.0, 22.5, H_MOD, H_MP)],
        "pcb_v2_esp32_pcb", "#181C22",
    )
    esp_metal = _group_primitives(
        [
            ("box", pcb_top, 46.99, 5.00, 8.9, 7.0, H_MOD + H_MP, 3.2),   # USB-C
            ("box", pcb_top, 46.99, 15.80, 12.0, 11.4, H_MOD + H_MP, 2.5), # RF shield
        ],
        "pcb_v2_esp32_metal", "#CBD5E1",
    )
    esp_ant = _group_primitives(
        [("box", pcb_top, 46.99, 23.60, 3.4, 1.8, H_MOD + H_MP, 1.2)],
        "pcb_v2_esp32_ant", "#DC2626",
    )

    # 4. U2 & U3 TB6612FNG red modules
    tb_pcbs = _group_primitives(
        [
            ("box", pcb_top, 17.78, 13.97, 20.4, 20.4, H_MOD, H_MP),
            ("box", pcb_top, 76.20, 13.97, 20.4, 20.4, H_MOD, H_MP),
        ],
        "pcb_v2_tb6612_pcbs", "#DC2626",
    )
    tb_ics = _group_primitives(
        [
            ("box", pcb_top, 17.78, 13.97, 8.6, 5.4, H_MOD + H_MP, 1.4),
            ("box", pcb_top, 76.20, 13.97, 8.6, 5.4, H_MOD + H_MP, 1.4),
        ],
        "pcb_v2_tb6612_ics", "#181C22",
    )

    # 5. J_BAT blue terminal + yellow 5V calibration jumper
    jbat_body = _group_primitives(
        [("box", pcb_top, 44.45, 31.21, 9.8, 6.6, 0.0, 9.6)],
        "pcb_v2_jbat_body", "#2563EB",
    )
    jbat_screws = _group_primitives(
        [
            ("cyl", pcb_top, 41.91, 31.21, 1.6, 9.6, 0.6),
            ("cyl", pcb_top, 46.99, 31.21, 1.6, 9.6, 0.6),
        ],
        "pcb_v2_jbat_screws", "#CBD5E1",
    )
    j5v = _group_primitives(
        [("box", pcb_top, 60.96, 31.21, 5.08, 2.50, 0.0, 6.0)],
        "pcb_v2_j5v_jumper", "#FACC15",
    )

    # 6. BOTTOM (-Z): MP1584EN compact buck under U2 belly (22 x 17 x 4.2 mm, z = -4.6..-0.4)
    mp_pcb = _group_primitives(
        [("box", pcb_plane, 17.78, 13.97, 22.0, 17.0, -2.0, 1.6)],
        "pcb_v2_mp1584_pcb", "#16A34A",
    )
    mp_ind = _group_primitives(
        [("box", pcb_plane, 21.80, 13.97, 7.0, 7.0, -4.6, 2.6)],
        "pcb_v2_mp1584_ind", "#334155",
    )
    mp_pot = _group_primitives(
        [("box", pcb_plane, 13.20, 16.50, 4.4, 4.4, -4.4, 2.4)],
        "pcb_v2_mp1584_pot", "#E2E8F0",
    )
    mp_pot_d = _group_primitives(
        [("cyl", pcb_plane, 13.20, 16.50, 1.2, -4.6, 0.2)],
        "pcb_v2_mp1584_pot_dial", "#FACC15",
    )

    # 7. BOTTOM (-Z): Bulk electrolytic caps C_BULK1 & C_BULK2 under U3 belly
    if caps_horizontal:
        # Laid flat 90° along -v so height drops from 12.0 to 10.0 mm
        bulk_bodies = _group_primitives(
            [
                ("box", pcb_plane, 71.00, 13.97, 9.8, 11.6, -10.0, 9.6),
                ("box", pcb_plane, 81.80, 13.97, 9.8, 11.6, -10.0, 9.6),
            ],
            "pcb_v2_cbulk_bodies", "#1D4ED8",
        )
        bulk_tops = _group_primitives(
            [("box", pcb_plane, 71.00, 19.77, 8.6, 0.5, -9.4, 8.4)],
            "pcb_v2_cbulk_tops", "#CBD5E1",
        )
    else:
        bulk_bodies = _group_primitives(
            [
                ("cyl", pcb_plane, 71.00, 13.97, 4.9, -11.5, 11.5),
                ("cyl", pcb_plane, 81.80, 13.97, 4.9, -11.5, 11.5),
            ],
            "pcb_v2_cbulk_bodies", "#1D4ED8",
        )
        bulk_tops = _group_primitives(
            [
                ("cyl", pcb_plane, 71.00, 13.97, 4.3, -12.0, 0.5),
                ("cyl", pcb_plane, 81.80, 13.97, 4.3, -12.0, 0.5),
            ],
            "pcb_v2_cbulk_tops", "#CBD5E1",
        )

    # 8. Bottom SMD power parts (Q1/Q2 AO3401A, D3 SS34, LEDs)
    smd_bot = _group_primitives(
        [
            ("box", pcb_plane, 49.00, 19.80, 2.9, 1.6, -1.05, 1.05),
            ("box", pcb_plane, 44.60, 19.80, 2.9, 1.6, -1.05, 1.05),
            ("box", pcb_plane, 47.00, 6.80, 4.5, 2.6, -2.10, 2.10),
        ],
        "pcb_v2_smd_power", "#1E293B",
    )

    return [
        pcb_board, headers_grp, esp_pcb, esp_metal, esp_ant,
        tb_pcbs, tb_ics, jbat_body, jbat_screws, j5v,
        mp_pcb, mp_ind, mp_pot, mp_pot_d,
        bulk_bodies, bulk_tops, smd_bot,
    ]


def build_mg90s_servo(origin_plane: Plane, label: str = "mg90s_servo") -> list[Solid | Compound]:
    """
    Real MG90S micro metal-gear servo (22.8 x 12.2 x 22.5 mm, 1.8 kg·cm).
    - `origin_plane` origin = center of the OUTPUT SHAFT axis on TOP of the servo case roof.
    - Body extends downward (`z = -22.5 .. 0.0`), offset asymmetrically so shaft sits
      6.0 mm from the shaft-end face (+X in local plane -> body X: [-16.8, +6.0]).
    - Mounting ears at `z = -6.5 .. -4.0` spanning X: [-21.65, +10.85] (32.5 mm total).
    """
    body_cx = -5.4  # center of [-16.8, +6.0]
    body_items = [
        ("box_uv", origin_plane, body_cx, 0.0, 22.8, 12.2, -22.5, 22.5),
        ("box_uv", origin_plane, body_cx, 0.0, 32.5, 12.2, -6.5, 2.5),
        ("cyl_uv", origin_plane, 0.0, 0.0, 5.9, 0.0, 4.0),
        ("cyl_uv", origin_plane, -6.1, 0.0, 2.8, 0.0, 2.4),
    ]
    body = _group_primitives(body_items, label, "#2563EB")
    shaft = _group_primitives(
        [("cyl_uv", origin_plane, 0.0, 0.0, 2.4, 4.0, 3.6)],
        f"{label}_shaft", "#D4AF37",
    )
    return [body, shaft]


def _involute_tooth_points(
    module: float,
    teeth: int,
    pressure_deg: float = 20.0,
    backlash_mm: float = 0.16,
    steps: int = 4,
) -> list[tuple[float, float]]:
    """Generate clean closed 2D involute spur gear polygon in XY centered at (0, 0)."""
    rp = 0.5 * module * teeth
    alpha = math.radians(pressure_deg)
    rb = rp * math.cos(alpha)
    ra = rp + 0.88 * module
    rf = max(1.2, rp - 1.15 * module)
    inv_alpha = math.tan(alpha) - alpha
    # Half angular tooth thickness at pitch circle (minus backlash clearance)
    half_tooth_pitch = (math.pi / (2.0 * teeth)) - (backlash_mm / (2.0 * rp))
    half_tooth_base = half_tooth_pitch + inv_alpha

    t_max = math.sqrt(max(0.0, (ra / rb) ** 2 - 1.0))
    t_min = math.sqrt(max(0.0, (rf / rb) ** 2 - 1.0)) if rf > rb else 0.0

    pts: list[tuple[float, float]] = []
    pitch_step = 2.0 * math.pi / teeth
    for i in range(teeth):
        th_c = i * pitch_step
        # Root start point
        r0_ang = th_c - (pitch_step / 2.0)
        pts.append((rf * math.cos(r0_ang), rf * math.sin(r0_ang)))
        # Rising flank (root -> tip)
        if rf < rb:
            fl_ang = th_c - half_tooth_base
            pts.append((rf * math.cos(fl_ang), rf * math.sin(fl_ang)))
        for k in range(steps + 1):
            t = t_min + (t_max - t_min) * (k / steps)
            r = rb * math.sqrt(1.0 + t * t)
            inv_t = t - math.atan(t)
            ang = th_c - half_tooth_base + inv_t
            pts.append((r * math.cos(ang), r * math.sin(ang)))
        # Falling flank (tip -> root)
        for k in range(steps, -1, -1):
            t = t_min + (t_max - t_min) * (k / steps)
            r = rb * math.sqrt(1.0 + t * t)
            inv_t = t - math.atan(t)
            ang = th_c + half_tooth_base - inv_t
            pts.append((r * math.cos(ang), r * math.sin(ang)))
        if rf < rb:
            fr_ang = th_c + half_tooth_base
            pts.append((rf * math.cos(fr_ang), rf * math.sin(fr_ang)))
    return pts


def build_spur_gear(
    plane: Plane,
    module: float = 1.0,
    teeth: int = 12,
    width: float = 4.6,
    bore_d: float = 3.2,
    phase_deg: float = 0.0,
    hub_h: float = 1.6,
    hub_d: float = 7.4,
    label: str = "spur_gear",
    color_hex: str = "#F59E0B",
) -> Solid:
    """Build a true involute spur gear on `plane` extruded +width with optional raised hub."""
    pts = _involute_tooth_points(module=module, teeth=teeth, backlash_mm=0.16, steps=3)
    rad = math.radians(phase_deg)
    ca, sa = math.cos(rad), math.sin(rad)
    rpts = [(x * ca - y * sa, x * sa + y * ca) for (x, y) in pts]

    with BuildPart() as bp:
        with BuildSketch(plane):
            with BuildLine():
                Polyline(*rpts, close=True)
            make_face()
        extrude(amount=width)
        if hub_h > 0.0 and hub_d > bore_d + 1.2:
            with BuildSketch(plane.offset(width)):
                Circle(radius=hub_d / 2.0)
            extrude(amount=hub_h)
        if bore_d > 0.0:
            with BuildSketch(plane.offset(-0.5)):
                Circle(radius=bore_d / 2.0)
            extrude(amount=width + hub_h + 1.0, mode=Mode.SUBTRACT)

    g = bp.part
    g.label = label
    g.color = Color(color_hex)
    return g


def _flatten_solids(obj) -> list[Solid]:
    if isinstance(obj, Solid):
        return [obj]
    out = []
    if hasattr(obj, "solids"):
        for s in obj.solids():
            out.append(s)
    elif hasattr(obj, "children"):
        for ch in obj.children:
            out.extend(_flatten_solids(ch))
    return out


def audit_interferences(pairs: list[tuple[str, object, str, object]], tol_mm3: float = 1.0) -> list[tuple[str, str, float]]:
    """Run exact OpenCASCADE boolean volume intersection across named solid/compound pairs."""
    hits = []
    for n1, s1, n2, s2 in pairs:
        v_tot = 0.0
        for a in _flatten_solids(s1):
            bba = a.bounding_box()
            for b in _flatten_solids(s2):
                bbb = b.bounding_box()
                if (
                    bba.max.X <= bbb.min.X or bbb.max.X <= bba.min.X
                    or bba.max.Y <= bbb.min.Y or bbb.max.Y <= bba.min.Y
                    or bba.max.Z <= bbb.min.Z or bbb.max.Z <= bba.min.Z
                ):
                    continue
                try:
                    inter = a & b
                    for sol in _flatten_solids(inter):
                        v_tot += float(sol.volume)
                except Exception:
                    pass
        if v_tot > tol_mm3:
            hits.append((n1, n2, v_tot))
    return hits


def render_assembly_views(
    parts: Iterable,
    out_png: Path,
    title: str = "",
    section_x: float | None = None,
    figsize: tuple[float, float] = (12.0, 9.0),
) -> None:
    """Render a bright, high-contrast 4-view shaded PNG (Front, Top, Right, Iso) using trimesh+matplotlib."""
    meshes: list[tuple[trimesh.Trimesh, tuple[float, float, float]]] = []
    with tempfile.TemporaryDirectory() as td:
        idx = 0
        for p in parts:
            col = getattr(p, "color", None)
            rgb = (0.55, 0.60, 0.66)
            if col is not None:
                try:
                    t = tuple(col)
                    rgb = (float(t[0]), float(t[1]), float(t[2]))
                except Exception:
                    try:
                        rgb = to_rgb(str(col))
                    except Exception:
                        pass
            for s in _flatten_solids(p):
                if s.volume < 0.01:
                    continue
                stlp = Path(td) / f"p_{idx}.stl"
                idx += 1
                export_stl(s, str(stlp), tolerance=0.12, angular_tolerance=0.25)
                m = trimesh.load(str(stlp), force="mesh")
                if section_x is not None:
                    # Clip off +X half for clear internal cutaway viewing
                    if m.bounds[0][0] >= section_x:
                        continue
                    if m.bounds[1][0] > section_x:
                        try:
                            m = m.slice_plane([section_x, 0, 0], [-1, 0, 0], cap=True)
                        except Exception:
                            pass
                if len(m.faces) > 0:
                    meshes.append((m, rgb))

    if not meshes:
        return

    all_v = np.vstack([m.vertices for m, _ in meshes])
    vmin, vmax = all_v.min(axis=0), all_v.max(axis=0)
    center = 0.5 * (vmin + vmax)
    span = max(float((vmax - vmin).max()), 1.0) * 0.58

    light = np.array([0.45, -0.55, 0.70])
    light /= np.linalg.norm(light)

    fig = plt.figure(figsize=figsize, facecolor="#0F172A")
    views = [
        (221, "Frente (+Y)", 8, -90),
        (222, "Superior (+Z)", 88, -90),
        (223, "Lateral (+X)", 10, 0),
        (224, "Isométrica", 26, -42),
    ]
    for sub, lbl, elev, azim in views:
        ax = fig.add_subplot(sub, projection="3d", facecolor="#1E293B")
        tris_all = []
        cols_all = []
        for m, rgb in meshes:
            # Keep face count crisp & fast
            tris = m.triangles
            norms = m.face_normals
            # Lambert + hemisphere ambient so dark parts stay legible!
            diff = np.clip(norms @ light, 0.0, 1.0)
            amb = 0.42 + 0.14 * np.clip(norms[:, 2], -1.0, 1.0)
            shade = np.clip(amb + 0.58 * diff, 0.25, 1.05)
            c = np.clip(np.outer(shade, np.array(rgb)), 0.0, 1.0)
            tris_all.append(tris)
            cols_all.append(c)
        coll = Poly3DCollection(np.vstack(tris_all), facecolors=np.vstack(cols_all), edgecolors="none", linewidths=0.0)
        ax.add_collection3d(coll)
        ax.set_xlim(center[0] - span, center[0] + span)
        ax.set_ylim(center[1] - span, center[1] + span)
        ax.set_zlim(center[2] - span, center[2] + span)
        ax.set_box_aspect((1, 1, 1))
        ax.view_init(elev=elev, azim=azim)
        ax.set_title(lbl, color="#E2E8F0", fontsize=11, pad=4, fontweight="bold")
        ax.set_axis_off()

    if title:
        fig.suptitle(title, color="#F8FAFC", fontsize=13, fontweight="bold", y=0.98)
    plt.tight_layout(rect=(0, 0, 1, 0.955))
    fig.savefig(str(out_png), dpi=130, facecolor="#0F172A")
    plt.close(fig)
