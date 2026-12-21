#!/usr/bin/env python3
"""
Exports real per-part convex-hull collision STL meshes + B-Rep mass/COM JSON
directly from our Build123d CAD assemblies (`cad/sumo_4wd_minisumo.py` and
`cad_v2_2wd/sumo_2wd_minisumo_v2.py`) into `sim_app/assets/v1_col/` and
`sim_app/assets/v2_col/` — bringing V1 & V2 to the exact same Solid/B-Rep
fidelity as Mark 8.4 in MuJoCo 4.2.0!
"""

from __future__ import annotations

import importlib.util
import json
import sys
import tempfile
from pathlib import Path

import numpy as np
import trimesh
from build123d import Compound, Solid, export_stl

ROOT = Path(__file__).resolve().parent.parent
ASSETS = Path(__file__).resolve().parent / "assets"


def _load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, str(path))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def _solid_to_mj_hull(solid: Solid, y_com_mm: float, out_path: Path) -> trimesh.Trimesh:
    with tempfile.NamedTemporaryFile(suffix=".stl", delete=False) as tf:
        tmp = Path(tf.name)
    try:
        export_stl(solid, str(tmp), tolerance=0.40, angular_tolerance=0.45)
        m = trimesh.load_mesh(str(tmp), force="mesh")
    finally:
        tmp.unlink(missing_ok=True)
    v = np.asarray(m.vertices, dtype=np.float64)
    vn = np.empty_like(v)
    vn[:, 0] = (v[:, 1] - y_com_mm) * 0.001
    vn[:, 1] = -v[:, 0] * 0.001
    vn[:, 2] = v[:, 2] * 0.001
    m.vertices = vn
    hull = m.convex_hull
    hull.fix_normals()
    hull.export(str(out_path))
    return hull


def _flatten(item, parent_lbl: str = ""):
    lbl = getattr(item, "label", "") or parent_lbl
    out = []
    if isinstance(item, Solid):
        out.append((item, lbl))
    elif isinstance(item, Compound):
        children = list(getattr(item, "children", [])) or list(item.solids())
        for ch in children:
            out.extend(_flatten(ch, lbl))
    else:
        for s in item.solids():
            out.append((s, lbl))
    return out


def _assign_group_and_mass(label: str, vol_cm3: float, is_v2: bool) -> tuple[str, float, str]:
    ll = label.lower()
    # Returns (category, density_g_cm3, friction_str)
    if "steel" in ll or "blade_edge" in ll or "knife" in ll:
        return ("blade", 7.85, "0.15 0.002 0.0002")
    if "blade" in ll or "wedge" in ll or "cowl" in ll:
        return ("blade", 1.24, "0.16 0.002 0.0002")
    if "skid" in ll:
        return ("skid", 1.24, "0.16 0.002 0.0002")
    if "lipo" in ll or "batt" in ll:
        return ("battery", 2.15, "0.32 0.005 0.001")
    if "tt_motor" in ll or "motor" in ll or "gear" in ll:
        return ("motor", 1.85, "0.32 0.005 0.001")
    if "pcb" in ll or "tb6612" in ll or "lm2596" in ll or "esp" in ll or "header" in ll:
        return ("pcb", 1.85, "0.32 0.005 0.001")
    if "ballast" in ll or "weight" in ll:
        return ("ballast", 7.85, "0.32 0.005 0.001")
    return ("chassis", 1.24 if not is_v2 else 1.24, "0.32 0.005 0.001")


def export_robot_col(mod_name: str, mod_path: Path, y_com_mm: float, prefix: str, target_body_g: float, is_v2: bool) -> None:
    mod = _load_module(mod_name, mod_path)
    out_dir = ASSETS / f"{prefix}_col"
    out_dir.mkdir(parents=True, exist_ok=True)
    # Clean old STLs if re-running
    for old in out_dir.glob("*.stl"):
        old.unlink()

    buckets = {"chassis": [], "blade": [], "skid": [], "motor": [], "battery": [], "pcb": [], "ballast": []}
    raw_items = []
    for ch in mod.result.children:
        lbl = getattr(ch, "label", "") or ""
        if lbl.startswith("rim_toothed_") or lbl.startswith("tire_silicon_"):
            continue
        for s, slbl in _flatten(ch, lbl):
            if s.volume < 2.0:  # skip tiny fasteners/pins as separate collision hulls
                continue
            raw_items.append((s, slbl))

    # Build clean per-part collision hulls ONLY for major structural parts:
    # keep individual blade / steel edge / motors / battery / chassis / pcb deck hulls
    exported = {}
    idx = 0
    raw_mass_total = 0.0
    for s, slbl in raw_items:
        ll = slbl.lower()
        # Skip tiny PCB SMD components for collision (PCB plate covers them cleanly)
        if any(skip in ll for skip in ("screw", "nut", "pin", "header", "cap_", "res_", "led_", "ic_", "diode", "smd")):
            continue
        # Only take main structural hulls (skip ultra-small decorative parts < 400 mm3 unless steel blade/skid)
        if s.volume < 400.0 and not any(k in ll for k in ("steel", "blade_edge", "skid")):
            continue
        vol_cm3 = s.volume / 1000.0
        cat, dens, fri = _assign_group_and_mass(slbl, vol_cm3, is_v2)
        m_g = max(0.5, vol_cm3 * dens)
        raw_mass_total += m_g
        cname = f"{prefix}_col_{idx:02d}_{cat}"
        hull = _solid_to_mj_hull(s, y_com_mm, out_dir / f"{cname}.stl")
        exported[cname] = {
            "label": slbl,
            "category": cat,
            "friction": fri,
            "vol_cm3": round(vol_cm3, 2),
            "raw_mass_g": round(m_g, 2),
            "tris": int(len(hull.faces)),
            "file": f"assets/{prefix}_col/{cname}.stl",
            "z_min_mm": round(float(hull.bounds[0, 2] * 1000.0), 2),
            "z_max_mm": round(float(hull.bounds[1, 2] * 1000.0), 2),
        }
        idx += 1

    # Scale relative masses so structural assembly matches real weighed target_body_g (excluding wheels)
    scale = target_body_g / max(raw_mass_total, 1.0)
    scaled_sum = 0.0
    for k, info in exported.items():
        info["mass_g"] = round(info["raw_mass_g"] * scale, 2)
        scaled_sum += info["mass_g"]

    meta = {
        "source": f"{mod_path.parent.name}/{mod_path.name} (Build123d B-Rep)",
        "y_com_mm": y_com_mm,
        "target_body_g": target_body_g,
        "raw_brep_est_g": round(raw_mass_total, 1),
        "mass_scale_factor": round(scale, 3),
        "scaled_body_sum_g": round(scaled_sum, 2),
        "collision_meshes": exported,
    }
    (ASSETS / f"{prefix}_physics.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(f"[{prefix}] exported {len(exported)} convex hulls | raw={raw_mass_total:.1f}g -> scaled={scaled_sum:.1f}g (target {target_body_g:.1f}g)")
    for k, v in exported.items():
        print(f"   {k:<22s} | {v['label']:<28s} | tris={v['tris']:3d} | m={v['mass_g']:5.1f}g | Z[{v['z_min_mm']:5.2f},{v['z_max_mm']:5.2f}]")


def main() -> None:
    export_robot_col("sumo_v1_mod", ROOT / "cad" / "sumo_4wd_minisumo.py", y_com_mm=45.213, prefix="v1", target_body_g=408.0, is_v2=False)
    export_robot_col("sumo_v2_mod", ROOT / "cad_v2_2wd" / "sumo_2wd_minisumo_v2.py", y_com_mm=38.159, prefix="v2", target_body_g=440.0, is_v2=True)
    print("V1 & V2 CONVEX COLLISION EXPORT DONE.")


if __name__ == "__main__":
    main()
