#!/usr/bin/env python3
"""
Exports all 4 V3 Mini-Sumo CAD designs (`v3_2wd_limpio`, `v3_2wd_alas`,
`v3_2wd_arriba`, `v3_4wd_garras`) into `sim_app/assets/` with:
  - Full-color PBR GLB body meshes (`*_body.glb`)
  - Optional articulated weapon GLBs (`*_wing_r.glb`, `*_wing_l.glb`) centered at pivot!
  - Real per-part convex-hull collision STL meshes (`*_col/*.stl`)
  - Exact mass/COM/pivot/range JSON metadata (`*_physics.json`)
  - Clean fallback PNG thumbnails (`thumb_*.png`) rendered via offscreen matplotlib

CAD (mm, +X right, +Y fwd, +Z up) -> MuJoCo (m, +X fwd, +Y left, +Z up):
  x_mj = (y_cad - y_com_mm) * 0.001
  y_mj = -x_cad * 0.001
  z_mj =  z_cad * 0.001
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
ASSETS.mkdir(parents=True, exist_ok=True)


def _load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, str(path))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def _cad_to_mj(verts_mm: np.ndarray, y_com_mm: float, pivot_mj: tuple[float, float, float] | None = None) -> np.ndarray:
    vn = np.empty_like(verts_mm, dtype=np.float64)
    vn[:, 0] = (verts_mm[:, 1] - y_com_mm) * 0.001
    vn[:, 1] = -verts_mm[:, 0] * 0.001
    vn[:, 2] = verts_mm[:, 2] * 0.001
    if pivot_mj is not None:
        vn[:, 0] -= pivot_mj[0]
        vn[:, 1] -= pivot_mj[1]
        vn[:, 2] -= pivot_mj[2]
    return vn


def _color_rgba(obj) -> tuple[int, int, int, int]:
    c = getattr(obj, "color", None)
    if c is None:
        return (148, 163, 184, 255)
    try:
        t = tuple(c)
        return (int(round(t[0] * 255)), int(round(t[1] * 255)), int(round(t[2] * 255)), 255)
    except Exception:
        return (148, 163, 184, 255)


def _mat(label: str, rgba: tuple[int, int, int, int]):
    ll = label.lower()
    metallic = 0.78 if any(k in ll for k in ("steel", "screw", "metal", "blade_side", "pin_")) else 0.08
    rough = 0.28 if metallic > 0.5 else (0.42 if any(k in ll for k in ("gear", "tt_motor", "mg90s")) else 0.55)
    return trimesh.visual.material.PBRMaterial(baseColorFactor=list(rgba), metallicFactor=metallic, roughnessFactor=rough)


def _flatten(item, parent_lbl: str = "", parent_rgba=None):
    lbl = getattr(item, "label", "") or parent_lbl
    rgba = _color_rgba(item) if getattr(item, "color", None) is not None else (parent_rgba or (148, 163, 184, 255))
    out = []
    if isinstance(item, Solid):
        out.append((item, lbl, rgba))
    elif isinstance(item, Compound):
        children = list(getattr(item, "children", [])) or list(item.solids())
        for ch in children:
            out.extend(_flatten(ch, lbl, rgba))
    else:
        for s in item.solids():
            out.append((s, lbl, rgba))
    return out


def _solid_to_mesh(solid: Solid, y_com_mm: float, pivot_mj=None, tol: float = 0.16) -> trimesh.Trimesh:
    with tempfile.NamedTemporaryFile(suffix=".stl", delete=False) as tf:
        tmp = Path(tf.name)
    try:
        export_stl(solid, str(tmp), tolerance=tol, angular_tolerance=0.28)
        m = trimesh.load_mesh(str(tmp), force="mesh")
    finally:
        tmp.unlink(missing_ok=True)
    m.vertices = _cad_to_mj(np.asarray(m.vertices, dtype=np.float64), y_com_mm, pivot_mj)
    m.fix_normals()
    return m


def _classify(lbl: str, weapon_l_keys: tuple[str, ...], weapon_r_keys: tuple[str, ...]) -> str:
    ll = lbl.lower()
    if any(k in ll for k in weapon_r_keys):
        return "wing_r"
    if any(k in ll for k in weapon_l_keys):
        return "wing_l"
    return "body"


def _cat_dens_fri(lbl: str) -> tuple[str, float, str]:
    ll = lbl.lower()
    if "steel" in ll or "blade_side" in ll:
        return ("blade", 7.85, "0.15 0.002 0.0002")
    if "blade" in ll or "wedge" in ll:
        return ("blade", 1.24, "0.16 0.002 0.0002")
    if "wing" in ll or "claw" in ll or "arm_up" in ll:
        return ("weapon", 1.24, "0.28 0.004 0.0004")
    if "lipo" in ll:
        return ("battery", 2.15, "0.32 0.005 0.001")
    if "tt_motor" in ll or "mg90s" in ll or "gear_" in ll:
        return ("motor", 1.85, "0.32 0.005 0.001")
    if "pcb" in ll or "mp1584" in ll or "tb6612" in ll or "esp32" in ll:
        return ("pcb", 1.85, "0.32 0.005 0.001")
    return ("chassis", 1.24, "0.32 0.005 0.001")


def export_one(
    prefix: str,
    mod_path: Path,
    y_com_mm: float,
    target_body_g: float,
    has_wings: bool = False,
    weapon_r_keys: tuple[str, ...] = (),
    weapon_l_keys: tuple[str, ...] = (),
    pivot_r_cad: tuple[float, float, float] | None = None,
    pivot_l_cad: tuple[float, float, float] | None = None,
    wing_axis: str | None = None,
    wing_max_deg: float = 0.0,
    servo_stall_nm: float = 0.177,
    thumb_src: Path | None = None,
) -> None:
    mod = _load_module(f"exp_{prefix}", mod_path)
    if hasattr(mod, "build_pose"):
        assy, _ = mod.build_pose(0.0, export_files=False)
    else:
        assy, _ = mod.build_assembly(export_files=False)

    pivot_r_mj = None
    pivot_l_mj = None
    if has_wings and pivot_r_cad and pivot_l_cad:
        pivot_r_mj = [
            round((pivot_r_cad[1] - y_com_mm) * 0.001, 5),
            round(-pivot_r_cad[0] * 0.001, 5),
            round(pivot_r_cad[2] * 0.001, 5),
        ]
        pivot_l_mj = [
            round((pivot_l_cad[1] - y_com_mm) * 0.001, 5),
            round(-pivot_l_cad[0] * 0.001, 5),
            round(pivot_l_cad[2] * 0.001, 5),
        ]

    body_scene = trimesh.Scene()
    wr_scene = trimesh.Scene()
    wl_scene = trimesh.Scene()
    col_dir = ASSETS / f"{prefix}_col"
    col_dir.mkdir(parents=True, exist_ok=True)
    for old in col_dir.glob("*.stl"):
        old.unlink()

    col_meta = {}
    raw_mass_total = 0.0
    gi = 0
    ci = 0

    for ch in assy.children:
        lbl = getattr(ch, "label", "") or ""
        if lbl.startswith("rim_toothed_") or lbl.startswith("tire_silicon_"):
            continue
        for s, slbl, rgba in _flatten(ch, lbl, _color_rgba(ch)):
            if s.volume < 0.2:
                continue
            grp = _classify(slbl, weapon_l_keys, weapon_r_keys) if has_wings else "body"
            piv = pivot_r_mj if grp == "wing_r" else (pivot_l_mj if grp == "wing_l" else None)

            tm = _solid_to_mesh(s, y_com_mm, pivot_mj=piv, tol=0.16)
            tm.visual = trimesh.visual.TextureVisuals(material=_mat(slbl, rgba))
            if grp == "wing_r":
                wr_scene.add_geometry(tm, node_name=f"{slbl}_{gi}", geom_name=f"g_{gi}")
            elif grp == "wing_l":
                wl_scene.add_geometry(tm, node_name=f"{slbl}_{gi}", geom_name=f"g_{gi}")
            else:
                body_scene.add_geometry(tm, node_name=f"{slbl}_{gi}", geom_name=f"g_{gi}")
            gi += 1

            # Convex hull collision mesh for major structural parts & weapons
            ll = slbl.lower()
            if any(skip in ll for skip in ("screw", "pin_", "header", "smd", "pot_dial", "ant", "ics", "j5v")):
                continue
            if s.volume < 350.0 and not any(k in ll for k in ("steel", "blade_side", "blade_edge", "wing_", "claw_", "arm_up")):
                continue
            cat, dens, fri = _cat_dens_fri(slbl)
            vol_cm3 = s.volume / 1000.0
            m_g = max(0.8, vol_cm3 * dens)
            raw_mass_total += m_g
            hull = _solid_to_mesh(s, y_com_mm, pivot_mj=piv, tol=0.38).convex_hull
            hull.fix_normals()
            cname = f"{prefix}_col_{ci:02d}_{cat}"
            hull.export(str(col_dir / f"{cname}.stl"))
            col_meta[cname] = {
                "label": slbl,
                "group": grp,
                "category": cat,
                "friction": fri,
                "vol_cm3": round(vol_cm3, 2),
                "raw_mass_g": round(m_g, 2),
                "tris": int(len(hull.faces)),
                "file": f"assets/{prefix}_col/{cname}.stl",
            }
            ci += 1

    body_scene.export(str(ASSETS / f"{prefix}_body.glb"))
    if has_wings:
        wr_scene.export(str(ASSETS / f"{prefix}_wing_r.glb"))
        wl_scene.export(str(ASSETS / f"{prefix}_wing_l.glb"))

    scale = target_body_g / max(raw_mass_total, 1.0)
    scaled_sum = 0.0
    for info in col_meta.values():
        info["mass_g"] = round(info["raw_mass_g"] * scale, 2)
        scaled_sum += info["mass_g"]

    meta = {
        "source": f"{mod_path.parent.name}/{mod_path.name} (Build123d B-Rep)",
        "y_com_mm": y_com_mm,
        "target_body_g": target_body_g,
        "raw_brep_est_g": round(raw_mass_total, 1),
        "mass_scale_factor": round(scale, 3),
        "scaled_body_sum_g": round(scaled_sum, 2),
        "wing_axis": wing_axis,
        "wing_max_deg": wing_max_deg,
        "pivot_r_m": pivot_r_mj,
        "pivot_l_m": pivot_l_mj,
        "servo_stall_nm": servo_stall_nm,
        "collision_meshes": col_meta,
    }
    (ASSETS / f"{prefix}_physics.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")

    # Crop isometric quadrant from rendered PNG as instant fallback thumbnail
    if thumb_src and thumb_src.exists():
        from PIL import Image
        im = Image.open(thumb_src).convert("RGB")
        w, h = im.size
        crop = im.crop((w // 2 + 40, h // 2 + 30, w - 40, h - 20)).resize((280, 176), Image.Resampling.LANCZOS)
        crop.save(ASSETS / f"thumb_{prefix}.png")

    print(f"[{prefix}] GLB meshes={gi} | col hulls={ci} | raw={raw_mass_total:.1f}g -> {scaled_sum:.1f}g | wings={has_wings} axis={wing_axis}")


def main() -> None:
    export_one(
        prefix="v3_2wd_limpio",
        mod_path=ROOT / "cad_v3_2wd_limpio" / "sumo_2wd_v3_limpio.py",
        y_com_mm=38.2,
        target_body_g=405.0,
        has_wings=False,
        thumb_src=ROOT / "cad_v3_2wd_limpio" / "views_limpio.png",
    )
    export_one(
        prefix="v3_2wd_alas",
        mod_path=ROOT / "cad_v3_2wd_alas" / "sumo_2wd_v3_alas.py",
        y_com_mm=39.5,
        target_body_g=438.0,
        has_wings=True,
        weapon_r_keys=("wing_right_v3",),
        weapon_l_keys=("wing_left_v3",),
        pivot_r_cad=(18.0, 85.0, 31.8),
        pivot_l_cad=(-18.0, 85.0, 31.8),
        wing_axis="z",
        wing_max_deg=62.0,
        thumb_src=ROOT / "cad_v3_2wd_alas" / "views_deployed.png",
    )
    export_one(
        prefix="v3_2wd_arriba",
        mod_path=ROOT / "cad_v3_2wd_brazos_arriba" / "sumo_2wd_v3_brazos_arriba.py",
        y_com_mm=40.5,
        target_body_g=442.0,
        has_wings=True,
        weapon_r_keys=("arm_up_right_v3", "blade_side_right_v3"),
        weapon_l_keys=("arm_up_left_v3", "blade_side_left_v3"),
        pivot_r_cad=(18.0, 87.3, 33.5),
        pivot_l_cad=(-18.0, 87.3, 33.5),
        wing_axis="x",
        wing_max_deg=90.0,
        thumb_src=ROOT / "cad_v3_2wd_brazos_arriba" / "views_deployed.png",
    )
    export_one(
        prefix="v3_4wd_garras",
        mod_path=ROOT / "cad_v3_4wd_garras" / "sumo_4wd_v3_garras.py",
        y_com_mm=45.2,
        target_body_g=415.0,
        has_wings=True,
        weapon_r_keys=("claw_right_v3",),
        weapon_l_keys=("claw_left_v3",),
        pivot_r_cad=(18.0, 88.2, 46.7),
        pivot_l_cad=(-18.0, 88.2, 46.7),
        wing_axis="z",
        wing_max_deg=106.0,
        thumb_src=ROOT / "cad_v3_4wd_garras" / "views_open.png",
    )
    print("ALL V3 SIM ASSETS EXPORTED!")


if __name__ == "__main__":
    main()
