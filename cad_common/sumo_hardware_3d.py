#!/usr/bin/env python3
"""
Shared 3D Hardware Builders for Mini-Sumo V1 (4WD) & V2 (2WD Inclined)
- Populated `sumo_4wd_v1` PCB (86.0 x 74.0 x 1.6 mm) with all hand-soldered modules
  and key JLCPCB SMD power parts at exact KiCad coordinates.
- Beveled stainless steel scraper blade ("cuchilla metálica") + 3x M3 countersunk screws.

Coordinate convention for `pcb_plane`:
- Origin = center of PCB bottom face.
- x_dir  = right (+X), u = x_kicad - 43.0 (-43 .. +43 mm)
- y_dir  = forward (+Y on V1, forward-down 22 deg on V2), v = y_kicad - 37.0 (-37 .. +37 mm)
  -> U1 (ESP32-C3 USB-C, y_kicad=8.0) and J_BAT (y_kicad=6.2) face REAR (-Y).
  -> U2/U3 (TB6612FNG, y_kicad=46.5..64.3) and J_M_* (y_kicad=69.5) face FRONT (+Y).
- z_dir  = perpendicular UP normal from PCB bottom face.
"""

from __future__ import annotations

import math
from typing import Iterable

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
    extrude,
    make_face,
)

# Exact PCB outline constants matching `pcb/generate_sumo_pcb.py`
PCB_W = 86.0
PCB_L = 74.0
PCB_T = 1.6
PCB_R = 2.5
PCB_HOLE_DX = 77.0 / 2.0  # 38.5 -> x_k = 4.5, 81.5
PCB_HOLE_DY = 65.0 / 2.0  # 32.5 -> y_k = 4.5, 69.5


def _k2l(xk: float, yk: float) -> tuple[float, float]:
    """Convert KiCad board coords (0..86, 0..74) to centered PCB-local (u, v)."""
    return (xk - PCB_W / 2.0, yk - PCB_L / 2.0)


def _build_group_box_cyl(
    items: list[tuple],
    label: str,
    color_hex: str,
) -> Solid | Compound:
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
        s = bp.part
        if isinstance(s, Solid):
            solids.append(s)
        else:
            solids.extend(s.solids())
    if len(solids) == 1:
        part = solids[0]
    else:
        part = Compound(label=label, children=solids)
    part.label = label
    part.color = Color(color_hex)
    return part


def build_populated_pcb_parts(pcb_plane: Plane, pcb_t: float = PCB_T) -> list[Solid]:
    """
    Build the full populated `sumo_4wd_v1` PCB seated flush on `pcb_plane`.
    Every sub-part touches its mounting surface at z=0 seam with 0.0 mm^3 overlap.
    Returns a list of labeled, colored Solid/Compound children ready for Compound().
    """
    pcb_top = pcb_plane.offset(pcb_t)

    # 1. Green FR4 Base PCB (86.0 x 74.0 x 1.6 mm, 4x M3 NPTH holes)
    with BuildPart() as bp_pcb:
        with BuildSketch(pcb_plane):
            RectangleRounded(width=PCB_W, height=PCB_L, radius=PCB_R)
        extrude(amount=pcb_t)
        for sx in (-PCB_HOLE_DX, PCB_HOLE_DX):
            for sy in (-PCB_HOLE_DY, PCB_HOLE_DY):
                with BuildSketch(pcb_plane):
                    with Locations((sx, sy)):
                        Circle(radius=1.6)
                extrude(amount=pcb_t + 1.0, mode=Mode.SUBTRACT)
    pcb_board = bp_pcb.part
    pcb_board.label = "pcb_fr4_base"
    pcb_board.color = Color("#1B5E3A")

    # 2. All Black 2.54 mm Female / Pin Headers (flush on pcb_top, z=0..H_HDR)
    H_MOD_HDR = 8.5  # standard female header height for pluggable modules
    H_PIN_HDR = 6.5  # expansion / motor / switch pin headers
    hdr_items: list[tuple] = [
        # U1 ESP32-C3 SuperMini 2x8 female headers (x=12.70, 27.94; y=8.00..25.78)
        ("box", pcb_top, 12.70, 16.89, 2.50, 20.32, 0.0, H_MOD_HDR),
        ("box", pcb_top, 27.94, 16.89, 2.50, 20.32, 0.0, H_MOD_HDR),
        # U2 TB6612FNG Left 2x8 female headers (x=12.70..30.48; y=46.50, 64.28)
        ("box", pcb_top, 21.59, 46.50, 20.32, 2.50, 0.0, H_MOD_HDR),
        ("box", pcb_top, 21.59, 64.28, 20.32, 2.50, 0.0, H_MOD_HDR),
        # U3 TB6612FNG Right 2x8 female headers (x=43.18..60.96; y=46.50, 64.28)
        ("box", pcb_top, 52.07, 46.50, 20.32, 2.50, 0.0, H_MOD_HDR),
        ("box", pcb_top, 52.07, 64.28, 20.32, 2.50, 0.0, H_MOD_HDR),
        # LM2596 outer bay 4x corner 2-pin female headers (center 59.69, 31.75)
        ("box", pcb_top, 40.64, 25.40, 2.50, 5.08, 0.0, H_MOD_HDR),
        ("box", pcb_top, 40.64, 38.10, 2.50, 5.08, 0.0, H_MOD_HDR),
        ("box", pcb_top, 78.74, 25.40, 2.50, 5.08, 0.0, H_MOD_HDR),
        ("box", pcb_top, 78.74, 38.10, 2.50, 5.08, 0.0, H_MOD_HDR),
        # J_SW power switch header (78.74, 10.16..12.70)
        ("box", pcb_top, 78.74, 11.43, 2.50, 5.08, 0.0, H_PIN_HDR),
        # J_M_* motor headers (y=69.50, rot=90 -> x..x+2.54)
        ("box", pcb_top, 21.59, 69.50, 4.80, 2.40, 0.0, H_PIN_HDR),
        ("box", pcb_top, 26.67, 69.50, 4.80, 2.40, 0.0, H_PIN_HDR),
        ("box", pcb_top, 52.07, 69.50, 4.80, 2.40, 0.0, H_PIN_HDR),
        ("box", pcb_top, 57.15, 69.50, 4.80, 2.40, 0.0, H_PIN_HDR),
        # Left expansion headers (x=4.50)
        ("box", pcb_top, 4.50, 13.81, 2.50, 10.16, 0.0, H_PIN_HDR),  # J_I2C1
        ("box", pcb_top, 4.50, 25.81, 2.50, 10.16, 0.0, H_PIN_HDR),  # J_I2C2
        ("box", pcb_top, 4.50, 37.04, 2.50, 7.62, 0.0, H_PIN_HDR),   # J_SENS_L
        ("box", pcb_top, 4.50, 47.04, 2.50, 7.62, 0.0, H_PIN_HDR),   # J_SENS_R
        # Right bottom expansion headers
        ("box", pcb_top, 71.12, 49.54, 2.50, 7.62, 0.0, H_PIN_HDR),  # J_SERVO
        ("box", pcb_top, 78.74, 49.54, 2.50, 7.62, 0.0, H_PIN_HDR),  # J_RC_AUX1
        ("box", pcb_top, 72.39, 60.96, 4.80, 2.40, 0.0, H_PIN_HDR),  # J_STBY
    ]
    headers_grp = _build_group_box_cyl(hdr_items, "pcb_headers_254mm", "#1E2024")

    # 3. U1 ESP32-C3 SuperMini (black daughterboard + silver USB-C + RF shield + red antenna)
    H_MOD_PCB = 1.2
    esp_pcb = _build_group_box_cyl(
        [("box", pcb_top, 20.32, 16.89, 18.0, 22.5, H_MOD_HDR, H_MOD_PCB)],
        "mod_esp32_c3_pcb",
        "#181B20",
    )
    esp_metal = _build_group_box_cyl(
        [
            # USB-C shell facing REAR (-v edge at y_k=5.64, sticking 1.2 mm past edge -> y_k=4.44..11.44)
            ("box", pcb_top, 20.32, 7.94, 8.9, 7.0, H_MOD_HDR + H_MOD_PCB, 3.2),
            # RF metallic shield can
            ("box", pcb_top, 20.32, 18.80, 12.0, 11.4, H_MOD_HDR + H_MOD_PCB, 2.5),
        ],
        "mod_esp32_c3_metal",
        "#C8D0D8",
    )
    esp_ant = _build_group_box_cyl(
        [("box", pcb_top, 20.32, 26.60, 3.4, 1.8, H_MOD_HDR + H_MOD_PCB, 1.2)],
        "mod_esp32_c3_antenna",
        "#C83232",
    )

    # 4. U2 & U3 Red TB6612FNG Dual H-Bridge Modules + black SSOP-24 ICs
    tb_pcbs = _build_group_box_cyl(
        [
            ("box", pcb_top, 21.59, 55.39, 20.4, 20.4, H_MOD_HDR, H_MOD_PCB),
            ("box", pcb_top, 52.07, 55.39, 20.4, 20.4, H_MOD_HDR, H_MOD_PCB),
        ],
        "mod_tb6612_pcbs",
        "#C82828",
    )
    tb_ics = _build_group_box_cyl(
        [
            ("box", pcb_top, 21.59, 55.39, 8.6, 5.4, H_MOD_HDR + H_MOD_PCB, 1.4),
            ("box", pcb_top, 52.07, 55.39, 8.6, 5.4, H_MOD_HDR + H_MOD_PCB, 1.4),
        ],
        "mod_tb6612_ics",
        "#181A1E",
    )

    # 5. LM2596 Buck Regulator Module (mounted on outer bay headers, center 59.69, 31.75)
    H_BUCK_PCB = 1.6
    Z_BUCK_TOP = H_MOD_HDR + H_BUCK_PCB
    buck_pcb = _build_group_box_cyl(
        [("box", pcb_top, 59.69, 31.75, 43.0, 21.0, H_MOD_HDR, H_BUCK_PCB)],
        "mod_lm2596_pcb",
        "#1D5FA7",
    )
    buck_inductor = _build_group_box_cyl(
        [("box", pcb_top, 59.20, 34.50, 12.0, 12.0, Z_BUCK_TOP, 6.2)],
        "mod_lm2596_inductor",
        "#22252A",
    )
    buck_caps = _build_group_box_cyl(
        [
            ("cyl", pcb_top, 73.20, 31.75, 3.3, Z_BUCK_TOP, 6.8),
            ("cyl", pcb_top, 46.20, 31.75, 3.3, Z_BUCK_TOP, 6.8),
        ],
        "mod_lm2596_caps",
        "#B8C2CC",
    )
    buck_trimpot = _build_group_box_cyl(
        [("box", pcb_top, 59.20, 24.40, 9.5, 4.4, Z_BUCK_TOP, 9.5)],
        "mod_lm2596_trimpot",
        "#1E88E5",
    )
    buck_screw = _build_group_box_cyl(
        [("cyl", pcb_top, 62.60, 24.40, 1.0, Z_BUCK_TOP + 9.5, 1.2)],
        "mod_lm2596_trim_screw",
        "#D4AF37",
    )

    # 6. Bulk Electrolytic Caps (C_BULK1 @ 59.50, 14.50 & C_BULK2 @ 46.50, 14.50)
    H_BULK = 11.5
    bulk_bodies = _build_group_box_cyl(
        [
            ("cyl", pcb_top, 59.50, 14.50, 4.9, 0.0, H_BULK),
            ("cyl", pcb_top, 46.50, 14.50, 4.9, 0.0, H_BULK),
        ],
        "caps_bulk_bodies",
        "#183D6E",
    )
    bulk_tops = _build_group_box_cyl(
        [
            ("cyl", pcb_top, 59.50, 14.50, 4.4, H_BULK, 0.5),
            ("cyl", pcb_top, 46.50, 14.50, 4.4, H_BULK, 0.5),
        ],
        "caps_bulk_tops",
        "#C8D0D8",
    )

    # 7. J_BAT 5.08 mm Blue Screw Terminal (center 69.54, 6.20)
    jbat_body = _build_group_box_cyl(
        [("box", pcb_top, 69.54, 6.20, 9.6, 6.6, 0.0, 9.8)],
        "conn_jbat_terminal",
        "#1E78C8",
    )
    jbat_screws = _build_group_box_cyl(
        [
            ("cyl", pcb_top, 67.00, 6.20, 1.6, 9.8, 0.6),
            ("cyl", pcb_top, 72.08, 6.20, 1.6, 9.8, 0.6),
        ],
        "conn_jbat_screws",
        "#C8D0D8",
    )

    # 8. J_5V_EN Yellow Safety Calibration Jumper (36.83, 8.00..10.54)
    jumper_5v = _build_group_box_cyl(
        [("box", pcb_top, 36.83, 9.27, 2.5, 5.1, 0.0, 6.0)],
        "jumper_5v_enable",
        "#F5C400",
    )

    # 9. Key JLCPCB Basic SMD Power Parts (Q1/Q2 AO3401A, D3 SS34, D1/D2 LEDs)
    smd_black = _build_group_box_cyl(
        [
            ("box", pcb_top, 72.20, 14.50, 2.9, 1.6, 0.0, 1.05),  # Q1 AO3401A
            ("box", pcb_top, 72.20, 19.20, 2.9, 1.6, 0.0, 1.05),  # Q2 AO3401A
            ("box", pcb_top, 35.40, 15.60, 4.5, 2.6, 0.0, 2.10),  # D3 SS34
        ],
        "smd_power_ics",
        "#20242A",
    )
    smd_leds = _build_group_box_cyl(
        [
            ("box", pcb_top, 60.20, 5.20, 1.6, 0.9, 0.0, 0.8),  # D1
            ("box", pcb_top, 48.20, 5.20, 1.6, 0.9, 0.0, 0.8),  # D2
        ],
        "smd_status_leds",
        "#E53935",
    )

    all_parts = [
        pcb_board,
        headers_grp,
        esp_pcb,
        esp_metal,
        esp_ant,
        tb_pcbs,
        tb_ics,
        buck_pcb,
        buck_inductor,
        buck_caps,
        buck_trimpot,
        buck_screw,
        bulk_bodies,
        bulk_tops,
        jbat_body,
        jbat_screws,
        jumper_5v,
        smd_black,
        smd_leds,
    ]
    # Flatten any Compound that holds multiple disconnected solids into one Solid/Compound cleanly
    out: list[Solid] = []
    for p in all_parts:
        out.append(p)
    return out


def build_steel_blade_and_screws(
    width: float,
    y_top: float,
    z_top: float,
    y_tip_plastic: float,
    z_tip_plastic: float,
    y_steel_tip: float,
    z_steel_tip: float,
    screw_xs: Iterable[float] = (-32.0, 0.0, 32.0),
    screw_y: float = 92.0,
    blade_t: float = 0.8,
    screw_shank_len: float = 4.2,
) -> tuple[Solid, list[Solid], list[tuple[float, float, float, tuple[float, float, float]]]]:
    """
    Build a beveled stainless steel scraper blade flush on the plastic front ramp
    from (y_top, z_top) past (y_tip_plastic, z_tip_plastic) down to (y_steel_tip, z_steel_tip).

    Returns:
      (steel_blade_solid, [m3_screw_solids], hole_specs)
    where each entry in hole_specs is (x, y_on_ramp, z_on_ramp, inward_normal_unit)
    so the calling chassis/blade script can drill coaxial Ø3.2 mm holes perpendicular to the ramp!
    """
    dy = y_steel_tip - y_top
    dz = z_steel_tip - z_top
    ramp_len = math.hypot(dy, dz)
    # Unit vector going down-forward along ramp, and outward-upward unit normal
    ty, tz = dy / ramp_len, dz / ramp_len
    ny, nz = -tz, ty  # since dy > 0, dz < 0 => ny > 0, nz > 0 (up-forward normal)
    assert nz > 0.0 and ny > 0.0, "Blade normal must point upward-forward!"

    # Bottom surface lies strictly flush on plastic ramp line (y_top, z_top) -> (y_steel_tip, z_steel_tip)
    # Top surface is offset by +blade_t * (ny, nz), beveling down cleanly over the last 3.2 mm to a 0.12 mm razor edge
    bevel_back = 3.2
    y_bev_start = y_steel_tip - bevel_back * ty + blade_t * ny
    z_bev_start = z_steel_tip - bevel_back * tz + blade_t * nz
    y_edge_top = y_steel_tip + 0.12 * ny
    z_edge_top = z_steel_tip + 0.12 * nz

    y_top_out = y_top + blade_t * ny
    z_top_out = z_top + blade_t * nz

    yz_plane = Plane(origin=(-width / 2.0, 0.0, 0.0), x_dir=(0.0, 1.0, 0.0), z_dir=(1.0, 0.0, 0.0))
    with BuildPart() as bp_blade:
        with BuildSketch(yz_plane):
            with BuildLine():
                Polyline(
                    (y_top, z_top),
                    (y_steel_tip, z_steel_tip),
                    (y_edge_top, z_edge_top),
                    (y_bev_start, z_bev_start),
                    (y_top_out, z_top_out),
                    close=True,
                )
            make_face()
        extrude(amount=width)

        # Compute exact screw axis intersection on plastic ramp line
        t_param = (screw_y - y_top) / dy
        z_on_ramp = z_top + t_param * dz
        assert 0.05 < t_param < 0.85, f"Screw Y={screw_y} outside ramp range [{y_top:.2f}, {y_steel_tip:.2f}]"

        hole_specs = []
        screw_xs_list = list(screw_xs)
        for sx in screw_xs_list:
            # Plane centered on blade bottom surface with z_dir pointing outward-upward
            sp = Plane(
                origin=(sx, screw_y, z_on_ramp),
                x_dir=(1.0, 0.0, 0.0),
                z_dir=(0.0, ny, nz),
            )
            # Through hole Ø3.2 mm in steel blade
            with BuildSketch(sp.offset(-0.2)):
                Circle(radius=1.6)
            extrude(amount=blade_t + 0.6, mode=Mode.SUBTRACT)
            hole_specs.append((sx, screw_y, z_on_ramp, (0.0, -ny, -nz)))

    steel_blade = bp_blade.part
    steel_blade.label = "steel_blade_edge"
    steel_blade.color = Color("#D0D7DE")

    # Build 3x M3 stainless button/countersunk-style screws seated flush on top face of steel blade
    screws: list[Solid] = []
    for idx, (sx, sy, sz, inv_n) in enumerate(hole_specs):
        ny_o, nz_o = -inv_n[1], -inv_n[2]
        sp_top = Plane(
            origin=(sx, sy, sz),
            x_dir=(1.0, 0.0, 0.0),
            z_dir=(0.0, ny_o, nz_o),
        )
        with BuildPart() as bp_sc:
            # Low-profile wide flange head resting flush on outer face of steel blade (z = blade_t .. blade_t + 1.0)
            with BuildSketch(sp_top.offset(blade_t)):
                Circle(radius=2.8)
            extrude(amount=0.85)
            # Ø2.95 mm shank passing cleanly through Ø3.2 mm steel + plastic holes
            with BuildSketch(sp_top.offset(blade_t)):
                Circle(radius=1.475)
            extrude(amount=-screw_shank_len)
        sc = bp_sc.part
        sc.label = f"blade_m3_screw_{idx + 1}"
        sc.color = Color("#9EA8B3")
        screws.append(sc)

    return steel_blade, screws, hole_specs


def build_standalone_populated_pcb() -> Compound:
    """Standalone populated `sumo_4wd_v1` PCB centered at origin on Z=0 for inspection."""
    parts = build_populated_pcb_parts(Plane.XY, PCB_T)
    assy = Compound(label="sumo_4wd_v1_populated_3d", children=parts)
    bb = assy.bounding_box()
    print(f"Populated PCB X: {bb.min.X:.2f} .. {bb.max.X:.2f} mm ({bb.size.X:.2f} mm)")
    print(f"Populated PCB Y: {bb.min.Y:.2f} .. {bb.max.Y:.2f} mm ({bb.size.Y:.2f} mm)")
    print(f"Populated PCB Z: {bb.min.Z:.2f} .. {bb.max.Z:.2f} mm ({bb.size.Z:.2f} mm)")
    return assy


if __name__ == "__main__":
    result = build_standalone_populated_pcb()
    part = result
