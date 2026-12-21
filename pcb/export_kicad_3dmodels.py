#!/usr/bin/env python3
"""
Exports portable colored STEP 3D models into `pcb/3dmodels/` for KiCad 10 rendering.
Coordinate system: KiCad 3D footprint-local (+X right, +Y up = -Y_fp, +Z up off F.Cu, mm).
"""

from __future__ import annotations

from pathlib import Path

from build123d import (
    BuildPart,
    BuildSketch,
    Circle,
    Color,
    Compound,
    Locations,
    Plane,
    Rectangle,
    Solid,
    export_step,
    extrude,
)

OUT_DIR = Path(__file__).resolve().parent / "3dmodels"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def _box(x: float, y: float, z0: float, w: float, l: float, h: float, color: str, label: str = "") -> Solid:
    with BuildPart() as bp:
        with BuildSketch(Plane.XY.offset(z0)):
            with Locations((x, y)):
                Rectangle(width=w, height=l)
        extrude(amount=h)
    s = bp.part
    s.color = Color(color)
    if label:
        s.label = label
    return s


def _cyl(x: float, y: float, z0: float, r: float, h: float, color: str, label: str = "") -> Solid:
    with BuildPart() as bp:
        with BuildSketch(Plane.XY.offset(z0)):
            with Locations((x, y)):
                Circle(radius=r)
        extrude(amount=h)
    s = bp.part
    s.color = Color(color)
    if label:
        s.label = label
    return s


def _save(parts: list[Solid], name: str) -> None:
    path = OUT_DIR / f"{name}.step"
    if len(parts) == 1:
        obj = parts[0]
    else:
        obj = Compound(label=name, children=parts)
    export_step(obj, str(path))
    print(f"Exported {path.name} ({path.stat().st_size} bytes)")


def make_header(n_pins: int, pitch: float = 2.54, h_plastic: float = 2.5, h_pin: float = 8.5, female: bool = False) -> list[Solid]:
    parts: list[Solid] = []
    cy = -(n_pins - 1) * pitch / 2.0
    length = n_pins * pitch
    if female:
        parts.append(_box(0.0, cy, 0.0, 2.5, length, 8.5, "#1E2024", "hdr_housing"))
    else:
        parts.append(_box(0.0, cy, 0.0, 2.5, length, h_plastic, "#1E2024", "hdr_base"))
        for i in range(n_pins):
            parts.append(_box(0.0, -i * pitch, h_plastic, 0.64, 0.64, h_pin - h_plastic, "#D4AF37", f"pin_{i+1}"))
    return parts


def main() -> None:
    # 1. ESP32-C3 SuperMini (U1: left row x=0, right row x=15.24, y_3d = 0..-17.78)
    esp = [
        _box(0.0, -8.89, 0.0, 2.5, 20.32, 8.5, "#1E2024", "hdr_l"),
        _box(15.24, -8.89, 0.0, 2.5, 20.32, 8.5, "#1E2024", "hdr_r"),
        _box(7.62, -8.89, 8.5, 18.0, 22.5, 1.2, "#1A1E24", "esp_pcb"),
        # USB-C facing +Y (top edge in KiCad screen view!)
        _box(7.62, 0.06, 9.7, 8.9, 7.0, 3.2, "#C8D0D8", "usb_c"),
        _box(7.62, -10.8, 9.7, 12.0, 11.4, 2.5, "#B8C2CC", "rf_shield"),
        _box(7.62, -18.6, 9.7, 3.4, 1.8, 1.2, "#C83232", "antenna"),
    ]
    _save(esp, "esp32_c3_supermini")

    # 2. TB6612FNG Module (U2/U3: top row y_3d=0, bot row y_3d=-17.78, x=0..17.78)
    tb = [
        _box(8.89, 0.0, 0.0, 20.32, 2.5, 8.5, "#1E2024", "hdr_top"),
        _box(8.89, -17.78, 0.0, 20.32, 2.5, 8.5, "#1E2024", "hdr_bot"),
        _box(8.89, -8.89, 8.5, 20.4, 20.4, 1.2, "#C82828", "tb_pcb"),
        _box(8.89, -8.89, 9.7, 8.6, 5.4, 1.4, "#181A1E", "tb_ic"),
    ]
    for i in range(8):
        tb.append(_cyl(i * 2.54, 0.0, 9.7, 0.45, 0.8, "#D4AF37"))
        tb.append(_cyl(i * 2.54, -17.78, 9.7, 0.45, 0.8, "#D4AF37"))
    _save(tb, "tb6612fng_module")

    # 3. LM2596 Buck Module (anchored to J_LM_OUTP @ (40.64, 24.13) -> center (19.05, -7.62))
    buck = [
        _box(0.0, -1.27, 0.0, 2.5, 5.08, 8.5, "#1E2024"),
        _box(0.0, -13.97, 0.0, 2.5, 5.08, 8.5, "#1E2024"),
        _box(38.10, -1.27, 0.0, 2.5, 5.08, 8.5, "#1E2024"),
        _box(38.10, -13.97, 0.0, 2.5, 5.08, 8.5, "#1E2024"),
        _box(19.05, -7.62, 8.5, 43.0, 21.0, 1.6, "#1D5FA7", "buck_pcb"),
        _box(18.56, -10.37, 10.1, 12.0, 12.0, 6.2, "#22252A", "inductor"),
        _cyl(32.56, -7.62, 10.1, 3.3, 6.8, "#B8C2CC", "cap_in"),
        _cyl(5.56, -7.62, 10.1, 3.3, 6.8, "#B8C2CC", "cap_out"),
        _box(18.56, -0.27, 10.1, 9.5, 4.4, 9.5, "#1E88E5", "trimpot"),
        _cyl(21.96, -0.27, 19.6, 1.0, 1.2, "#D4AF37", "trim_screw"),
    ]
    _save(buck, "lm2596_buck")

    # 4. Bulk electrolytic cap (Ø10 mm, centered)
    _save([
        _cyl(0.0, 0.0, 0.0, 4.9, 11.5, "#183D6E", "cap_body"),
        _cyl(0.0, 0.0, 11.5, 4.4, 0.5, "#C8D0D8", "cap_top"),
    ], "cap_bulk_10mm")

    # 5. J_BAT blue 5.08 mm 2-pin terminal (pad1=(0,0), pad2=(5.08,0))
    _save([
        _box(2.54, 0.0, 0.0, 9.6, 6.6, 9.8, "#1E78C8", "jbat_body"),
        _cyl(0.0, 0.0, 9.8, 1.6, 0.6, "#C8D0D8", "screw_1"),
        _cyl(5.08, 0.0, 9.8, 1.6, 0.6, "#C8D0D8", "screw_2"),
    ], "jbat_508")

    # 6. Yellow 5V enable jumper cap
    _save([
        _box(0.0, -1.27, 0.0, 2.5, 5.1, 6.0, "#F5C400", "jumper_cap"),
    ], "jumper_5v")

    # 7. Vertical pin headers (1x2, 1x3, 1x4)
    _save(make_header(2, h_pin=8.0), "hdr_1x2")
    _save(make_header(3, h_pin=8.0), "hdr_1x3")
    _save(make_header(4, h_pin=8.0), "hdr_1x4")

    # 8. SMD components (0603 R/C/LED, 0805 C, SOT-23 AO3401A, SMA SS34)
    _save([
        _box(0.0, 0.0, 0.0, 0.9, 0.85, 0.45, "#1C2026"),
        _box(-0.62, 0.0, 0.0, 0.36, 0.86, 0.47, "#C8D0D8"),
        _box(0.62, 0.0, 0.0, 0.36, 0.86, 0.47, "#C8D0D8"),
    ], "r0603")

    _save([
        _box(0.0, 0.0, 0.0, 0.9, 0.82, 0.65, "#9C7A54"),
        _box(-0.62, 0.0, 0.0, 0.36, 0.84, 0.67, "#C8D0D8"),
        _box(0.62, 0.0, 0.0, 0.36, 0.84, 0.67, "#C8D0D8"),
    ], "c0603")

    _save([
        _box(0.0, 0.0, 0.0, 1.3, 1.25, 0.95, "#9C7A54"),
        _box(-0.82, 0.0, 0.0, 0.40, 1.27, 0.97, "#C8D0D8"),
        _box(0.82, 0.0, 0.0, 0.40, 1.27, 0.97, "#C8D0D8"),
    ], "c0805")

    _save([
        _box(0.0, 0.0, 0.0, 1.0, 0.85, 0.65, "#E53935"),
        _box(-0.62, 0.0, 0.0, 0.36, 0.85, 0.62, "#C8D0D8"),
        _box(0.62, 0.0, 0.0, 0.36, 0.85, 0.62, "#C8D0D8"),
    ], "led0603_red")

    _save([
        _box(0.0, 0.0, 0.05, 2.9, 1.35, 1.0, "#1D2025"),
        _box(-0.95, -0.95, 0.0, 0.42, 0.58, 0.16, "#C8D0D8"),
        _box(0.95, -0.95, 0.0, 0.42, 0.58, 0.16, "#C8D0D8"),
        _box(0.0, 0.95, 0.0, 0.42, 0.58, 0.16, "#C8D0D8"),
    ], "sot23_ao3401a")

    _save([
        _box(0.0, 0.0, 0.08, 4.4, 2.6, 2.0, "#1C2026"),
        _box(-1.55, 0.0, 0.10, 0.25, 2.55, 2.02, "#C8D0D8"),  # cathode stripe
        _box(-2.25, 0.0, 0.0, 0.80, 1.45, 0.22, "#C8D0D8"),
        _box(2.25, 0.0, 0.0, 0.80, 1.45, 0.22, "#C8D0D8"),
    ], "sma_ss34")


if __name__ == "__main__":
    main()
