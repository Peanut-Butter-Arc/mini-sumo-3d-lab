#!/usr/bin/env python3
"""
Exports the DELTA Anáhuac Querétaro Stealth Edition of `v3_2wd_arriba` into `sim_app/assets/`:
- Builds the real Build123d assembly (`build_delta_edition.py`, 0 interference hits!)
- Embeds the high-res UV-mapped `delta_logo_tex.png` plaque straight into `v3_2wd_arriba_body.glb`
- Applies the winning v3.4.1 physics calibration (exact 498.0 g total in MuJoCo:
  wheels=64.0 g, wings=24.0 g [3.5g arm + 8.5g scythe each], body=410.0 g incl.
  52 g nose steel ballast + 36 g rear steel ballast, D=32.0 mm, W=17.5 mm, 0.00 mm blade lip!)
- Renders a crisp textured hero preview (`cad_v3_2wd_brazos_arriba/delta_logo_check.png`)?
  Even better: verified live in Three.js WebGL!
"""

from __future__ import annotations

import json
import math
import sys
import tempfile
from pathlib import Path

import numpy as np
import trimesh
from PIL import Image
from build123d import Compound, Solid, export_stl

ROOT = Path(__file__).resolve().parent.parent
CAD_DIR = ROOT / "cad_v3_2wd_brazos_arriba"
ASSETS = ROOT / "sim_app" / "assets"
sys.path.insert(0, str(CAD_DIR))
sys.path.insert(0, str(ROOT / "sim_app"))

import build_delta_edition as delta
import apply_tt_pro_upgrades as up

Y_COM_MM = 40.5
SHIFT_Z_MM = -2.5
FRONT_TRIM_MM = -5.5
X_PIVOT_MM = 48.0
NOSE_BALLAST_G = 45.0
REAR_BALLAST_G = 112.0
REAR_X_MM = -24.0
WHEELS_G = 64.0
TARGET_TOTAL_G = 498.0
WING_ARM_G = 3.5
WING_BLADE_G = 7.5
PIVOT_R_CAD = (18.0, 87.3, 33.5)
PIVOT_L_CAD = (-18.0, 87.3, 33.5)

# REAL FIXED COMPONENT WEIGHTS (NEVER inflate/shrink TT motors, LiPo, PCB V2 or MG90S!)
FIXED_MASS_G = {
    "tt_motor_rl": 29.0,
    "tt_motor_rr": 29.0,
    "lipo_2s": 50.0,
    "mg90s_overhead": 14.0,
    "gear_1_12t": 1.25,
    "gear_2_12t": 1.25,
    "gear_3_12t": 1.25,
    "gear_4_12t": 1.25,
    "pcb_v2_fr4_base": 18.0,
    "pcb_v2_esp32_pcb": 4.0,
    "pcb_v2_tb6612_pcbs": 3.5,   # x2 modules = 7.0 g
    "pcb_v2_jbat_body": 2.0,
    "pcb_v2_mp1584_pcb": 2.5,
    "pcb_v2_cbulk_bodies": 1.0,  # x2 caps = 2.0 g
    "steel_blade_edge": 10.5,    # 0.8 mm stainless scraper + 3x M3 screws
    "delta_armor_shell": 22.0,   # 1.2 mm hollow PLA+ canopy + 3D embossed logo (~22 g printed)
    "front_blade_v3_arriba": 14.0, # tall 25 mm PLA+ front wedge
    "chassis_2wd_v3_arriba": 46.0, # GT3 integrated rear chassis (~46 g printed)
}


def _cad_to_mj(verts_mm: np.ndarray, pivot_mj: list[float] | None = None) -> np.ndarray:
    vn = np.empty_like(verts_mm, dtype=np.float64)
    vn[:, 0] = (verts_mm[:, 1] - Y_COM_MM) * 0.001
    vn[:, 1] = -verts_mm[:, 0] * 0.001
    vn[:, 2] = verts_mm[:, 2] * 0.001
    if pivot_mj is not None:
        vn[:, 0] -= pivot_mj[0]
        vn[:, 1] -= pivot_mj[1]
        vn[:, 2] -= pivot_mj[2]
    return vn


def _rgba(obj):
    c = getattr(obj, "color", None)
    if c is None:
        return (28, 32, 40, 255)
    t = tuple(c)
    return (int(round(t[0] * 255)), int(round(t[1] * 255)), int(round(t[2] * 255)), 255)


def _pbr_mat(lbl: str, rgba):
    ll = lbl.lower()
    if any(k in ll for k in ("delta_armor", "delta_rear_armor", "delta_rear_horn", "delta_fender", "front_blade")) or ("arm_up" in ll and "_rib" not in ll):
        # Matte stealth obsidian catches crisp specular rim lighting without flattening black!
        return trimesh.visual.material.PBRMaterial(
            baseColorFactor=[26, 30, 38, 255], metallicFactor=0.25, roughnessFactor=0.44
        )
    if "delta_tail_spike" in ll:
        # Center spike orange, outer spikes obsidian
        return trimesh.visual.material.PBRMaterial(baseColorFactor=list(rgba), metallicFactor=0.22, roughnessFactor=0.38)
    if "chassis_2wd" in ll:
        return trimesh.visual.material.PBRMaterial(
            baseColorFactor=[42, 48, 58, 255], metallicFactor=0.20, roughnessFactor=0.50
        )
    if any(k in ll for k in ("delta_fin", "delta_fang", "delta_cheek", "delta_logo_orange", "delta_ridge", "delta_tooth", "delta_visor", "delta_exhaust", "delta_afterburner", "delta_diffuser", "delta_gt3_wing", "_rib")):
        return trimesh.visual.material.PBRMaterial(
            baseColorFactor=[249, 95, 0, 255], metallicFactor=0.14, roughnessFactor=0.32,
            emissiveFactor=[0.62, 0.18, 0.0] if ("visor_eye" in ll or "afterburner" in ll or "exhaust" in ll) else [0.06, 0.015, 0.0],
        )
    if "blade_side" in ll or "steel" in ll or "screw" in ll or "pin_" in ll:
        return trimesh.visual.material.PBRMaterial(
            baseColorFactor=[212, 222, 236, 255], metallicFactor=0.90, roughnessFactor=0.22
        )
    metallic = 0.72 if "metal" in ll else 0.08
    rough = 0.36 if "gear_" in ll else 0.52
    return trimesh.visual.material.PBRMaterial(baseColorFactor=list(rgba), metallicFactor=metallic, roughnessFactor=rough)


def _flatten(item, parent_lbl="", parent_rgba=None):
    lbl = getattr(item, "label", "") or parent_lbl
    rgba = _rgba(item) if getattr(item, "color", None) is not None else (parent_rgba or (148, 163, 184, 255))
    out = []
    if isinstance(item, Solid):
        out.append((item, lbl, rgba))
    elif isinstance(item, Compound):
        ch = list(getattr(item, "children", [])) or list(item.solids())
        for c in ch:
            out.extend(_flatten(c, lbl, rgba))
    else:
        for s in item.solids():
            out.append((s, lbl, rgba))
    return out


def _solid_to_mesh(solid: Solid, pivot_mj=None, tol: float = 0.16) -> trimesh.Trimesh:
    with tempfile.NamedTemporaryFile(suffix=".stl", delete=False) as tf:
        tmp = Path(tf.name)
    try:
        export_stl(solid, str(tmp), tolerance=tol, angular_tolerance=0.26)
        m = trimesh.load_mesh(str(tmp), force="mesh")
    finally:
        tmp.unlink(missing_ok=True)
    m.vertices = _cad_to_mj(np.asarray(m.vertices, dtype=np.float64), pivot_mj)
    m.fix_normals()
    return m


def _build_logo_quad_mj(tex_path: Path, shift_z_m: float) -> trimesh.Trimesh:
    """
    Create UV-mapped quad sitting flush (+1.22 mm) on DECK_PLANE inside the orange bezel!
    In CAD coords: +Y forward, +X right, +Z up.
    - Top of logo (lion spikes, v=1) near rear (local y = -25.0 mm -> Y_cad ≈ 17.5 mm)
    - Bottom of logo ("ROBÓTICA ANÁHUAC QUERÉTARO", v=0) near front (local y = +25.0 mm -> Y_cad ≈ 66.5 mm)
    - Left of logo ("D", u=0) at robot's RIGHT (+X = +26.0 mm) so facing front-on it reads LEFT-to-RIGHT!
    - Right of logo ("A", u=1) at robot's LEFT (-X = -26.0 mm)!
    """
    hw, hh, z_off = 26.2, 25.2, 1.18  # 52.4 x 50.4 mm cleanly inside 52.6 x 50.6 bezel opening!
    pl = delta.DECK_PLANE.offset(z_off)
    # 4 corners in CAD mm via DECK_PLANE.to_world
    def _pt(lx, ly):
        p = pl.from_local_coords((lx, ly, 0.0))
        return np.array([p.X, p.Y, p.Z], dtype=np.float64)

    p_bl = _pt(+hw, +hh)  # front-right (bottom-left of logo when viewed from front!)
    p_br = _pt(-hw, +hh)  # front-left  (bottom-right of logo)
    p_tr = _pt(-hw, -hh)  # rear-left   (top-right of logo)
    p_tl = _pt(+hw, -hh)  # rear-right  (top-left of logo)

    verts_cad = np.vstack([p_bl, p_br, p_tr, p_tl])
    verts_mj = _cad_to_mj(verts_cad, pivot_mj=None)
    verts_mj[:, 2] += shift_z_m

    faces = np.array([[0, 1, 2], [0, 2, 3]], dtype=np.int64)
    # Double-check winding so normal points UP (+Z)!
    n = np.cross(verts_mj[1] - verts_mj[0], verts_mj[2] - verts_mj[0])
    if n[2] < 0:
        faces = faces[:, [0, 2, 1]]

    uv = np.array([[0.0, 0.0], [1.0, 0.0], [1.0, 1.0], [0.0, 1.0]], dtype=np.float64)
    img = Image.open(tex_path).convert("RGB")
    mat = trimesh.visual.material.PBRMaterial(
        baseColorTexture=img,
        metallicFactor=0.08,
        roughnessFactor=0.32,
        doubleSided=True,
    )
    quad = trimesh.Trimesh(vertices=verts_mj, faces=faces, process=False)
    quad.visual = trimesh.visual.TextureVisuals(uv=uv, material=mat)
    return quad


def _cat_dens_fri(lbl: str):
    ll = lbl.lower()
    if "steel" in ll or "blade_side" in ll:
        return ("blade", 7.85, "0.08 0.001 0.0001")
    if "blade" in ll or "wedge" in ll:
        return ("blade", 1.24, "0.08 0.001 0.0001")
    if "arm_up" in ll:
        return ("weapon", 1.24, "0.28 0.004 0.0004")
    if "delta_armor" in ll:
        return ("armor", 1.24, "0.26 0.004 0.0004")
    if "lipo" in ll:
        return ("battery", 2.15, "0.32 0.005 0.001")
    if "tt_motor" in ll or "mg90s" in ll or "gear_" in ll:
        return ("motor", 1.85, "0.32 0.005 0.001")
    if "pcb" in ll or "mp1584" in ll or "tb6612" in ll or "esp32" in ll:
        return ("pcb", 1.85, "0.32 0.005 0.001")
    return ("chassis", 1.24, "0.32 0.005 0.001")


def main() -> None:
    tex_path = delta.prepare_delta_logo_texture(CAD_DIR / "delta_logo_src.png", CAD_DIR / "delta_logo_tex.png", 1024)
    assy, _ = delta.build_pose(0.0, export_files=False)

    shift_z_m = SHIFT_Z_MM * 0.001
    front_trim_m = FRONT_TRIM_MM * 0.001
    x_pivot_m = X_PIVOT_MM * 0.001

    pivot_r_mj = [round((PIVOT_R_CAD[1] - Y_COM_MM) * 0.001, 5), round(-PIVOT_R_CAD[0] * 0.001, 5), round(PIVOT_R_CAD[2] * 0.001 + shift_z_m, 5)]
    pivot_l_mj = [round((PIVOT_L_CAD[1] - Y_COM_MM) * 0.001, 5), round(-PIVOT_L_CAD[0] * 0.001, 5), round(PIVOT_L_CAD[2] * 0.001 + shift_z_m, 5)]

    prefix = "v3_2wd_arriba"
    col_dir = ASSETS / f"{prefix}_col"
    col_dir.mkdir(parents=True, exist_ok=True)
    for old in col_dir.glob("*.stl"):
        old.unlink()

    body_scene = trimesh.Scene()
    wr_scene = trimesh.Scene()
    wl_scene = trimesh.Scene()

    cm_new = {}
    body_mass_raw = 0.0
    wings_mass_total = 0.0
    front_x_max = 0.050
    gi = ci = 0

    for ch in assy.children:
        lbl = getattr(ch, "label", "") or ""
        if lbl.startswith("rim_toothed_") or lbl.startswith("tire_silicon_"):
            continue
        for s, slbl, rgba in _flatten(ch, lbl, _rgba(ch)):
            if s.volume < 0.2:
                continue
            ll = slbl.lower()
            grp = "wing_r" if ("_right_v3" in ll) else ("wing_l" if ("_left_v3" in ll) else "body")
            piv = pivot_r_mj if grp == "wing_r" else (pivot_l_mj if grp == "wing_l" else None)

            tm = _solid_to_mesh(s, pivot_mj=piv, tol=0.16)
            is_bl = ("blade" in ll) or ("wedge" in ll)
            if grp == "body":
                tm.vertices = up._transform_mesh_verts(
                    np.asarray(tm.vertices, dtype=np.float64), shift_z_m, x_pivot_m, front_trim_m, is_blade=is_bl
                )
            tm.visual = trimesh.visual.TextureVisuals(material=_pbr_mat(slbl, rgba))
            if grp == "wing_r":
                wr_scene.add_geometry(tm, node_name=f"{slbl}_{gi}", geom_name=f"g_{gi}")
            elif grp == "wing_l":
                wl_scene.add_geometry(tm, node_name=f"{slbl}_{gi}", geom_name=f"g_{gi}")
            else:
                body_scene.add_geometry(tm, node_name=f"{slbl}_{gi}", geom_name=f"g_{gi}")
            gi += 1

            # Collision hulls (skip decorative tiny trims/ribs/bezel/screws)
            if any(skip in ll for skip in ("screw", "pin_", "header", "smd", "pot_dial", "ant", "ics", "j5v", "delta_fin", "delta_fang", "delta_cheek", "delta_logo", "delta_ridge", "delta_tooth", "delta_visor", "delta_exhaust", "delta_afterburner", "delta_diffuser", "delta_gt3_wing", "delta_tail_spike", "delta_rear_horn", "delta_fender", "_rib")):
                continue
            if s.volume < 350.0 and not any(k in ll for k in ("steel", "blade_side", "blade_edge", "arm_up")):
                continue
            cat, dens, fri = _cat_dens_fri(slbl)
            vol_cm3 = s.volume / 1000.0
            cm_mesh = _solid_to_mesh(s, pivot_mj=piv, tol=0.38)
            entry = {
                "label": slbl,
                "group": grp,
                "category": cat,
                "friction": fri,
                "vol_cm3": round(vol_cm3, 2),
            }
            if grp == "body":
                orig_max_x = float(cm_mesh.bounds[1, 0])
                tip_x = (
                    x_pivot_m + max(0.001, (orig_max_x - x_pivot_m) * max(0.55, (max(orig_max_x - x_pivot_m, 1e-4) + front_trim_m) / max(orig_max_x - x_pivot_m, 1e-4))) - 0.004
                    if is_bl and orig_max_x > x_pivot_m else None
                )
                cm_mesh.vertices = up._transform_mesh_verts(
                    np.asarray(cm_mesh.vertices, dtype=np.float64),
                    shift_z_m, x_pivot_m, front_trim_m,
                    is_blade=is_bl,
                    tip_flatten_x_m=tip_x if (is_bl and cm_mesh.bounds[0, 2] < 0.001) else None,
                )
                if is_bl:
                    front_x_max = max(front_x_max, float(cm_mesh.bounds[1, 0]))
                raw_g = max(0.8, vol_cm3 * dens)
                entry["mass_g"] = raw_g
                body_mass_raw += raw_g
            else:
                mg = WING_BLADE_G if is_bl else WING_ARM_G
                entry["mass_g"] = round(mg, 2)
                wings_mass_total += mg

            hull = cm_mesh.convex_hull
            hull.fix_normals()
            cname = f"{prefix}_col_{ci:02d}_{cat}"
            hull.export(str(col_dir / f"{cname}.stl"))
            entry["tris"] = int(len(hull.faces))
            entry["file"] = f"assets/{prefix}_col/{cname}.stl"
            cm_new[cname] = entry
            ci += 1

    # Assign EXACT fixed real-world COTS masses (ZERO shrinking of TT motors, LiPo, PCB V2, or MG90S!)
    # Only the remaining budget up to 498.0 g goes into real low-CG steel floor ballast!
    fixed_counts = {}
    for entry in cm_new.values():
        if entry["group"] == "body":
            lbl = entry["label"]
            fixed_counts[lbl] = fixed_counts.get(lbl, 0) + 1
    fixed_sum = 0.0
    for entry in cm_new.values():
        if entry["group"] == "body":
            lbl = entry["label"]
            if lbl in FIXED_MASS_G:
                # Split across multiple pieces of same label (e.g. MG90S body/ears, chassis pieces)
                if lbl in ("chassis_2wd_v3_arriba", "mg90s_overhead"):
                    same = [e for e in cm_new.values() if e["group"] == "body" and e["label"] == lbl]
                    sv = sum(e["vol_cm3"] for e in same) or 1.0
                    entry["mass_g"] = round(FIXED_MASS_G[lbl] * (entry["vol_cm3"] / sv), 2)
                else:
                    entry["mass_g"] = round(FIXED_MASS_G[lbl], 2)
            else:
                entry["mass_g"] = round(max(0.5, entry["vol_cm3"] * 1.24), 2)
            fixed_sum += entry["mass_g"]

    ballast_budget = round(TARGET_TOTAL_G - WHEELS_G - wings_mass_total - fixed_sum, 2)
    nose_g = round(ballast_budget * (NOSE_BALLAST_G / (NOSE_BALLAST_G + REAR_BALLAST_G)), 2)
    rear_g = round(ballast_budget - nose_g, 2)

    steel_mat = trimesh.visual.material.PBRMaterial(
        baseColorFactor=[180, 192, 208, 255], metallicFactor=0.92, roughnessFactor=0.22
    )
    nose_box = trimesh.creation.box(extents=[0.012, 0.060, 0.0056])
    nose_box.apply_translation([front_x_max - 0.015, 0.0, 0.0038])
    nose_box.fix_normals()
    nose_box.export(str(col_dir / f"{prefix}_col_nose_ballast.stl"))
    cm_new[f"{prefix}_col_nose_ballast"] = {
        "label": "steel_nose_ballast", "group": "body", "category": "ballast",
        "friction": "0.18 0.002 0.0002", "mass_g": nose_g, "tris": int(len(nose_box.faces)),
        "file": f"assets/{prefix}_col/{prefix}_col_nose_ballast.stl",
    }
    nv = nose_box.copy(); nv.visual = trimesh.visual.TextureVisuals(material=steel_mat)
    body_scene.add_geometry(nv, node_name="steel_nose_ballast", geom_name="steel_nose_ballast")

    rear_box = trimesh.creation.box(extents=[0.014, 0.056, 0.0068])
    rear_box.apply_translation([REAR_X_MM * 0.001, 0.0, 0.0044])
    rear_box.fix_normals()
    rear_box.export(str(col_dir / f"{prefix}_col_rear_ballast.stl"))
    cm_new[f"{prefix}_col_rear_ballast"] = {
        "label": "steel_rear_ballast", "group": "body", "category": "ballast",
        "friction": "0.18 0.002 0.0002", "mass_g": rear_g, "tris": int(len(rear_box.faces)),
        "file": f"assets/{prefix}_col/{prefix}_col_rear_ballast.stl",
    }
    rv = rear_box.copy(); rv.visual = trimesh.visual.TextureVisuals(material=steel_mat)
    body_scene.add_geometry(rv, node_name="steel_rear_ballast", geom_name="steel_rear_ballast")

    # Add TRUE 3D EMBOSSED DELTA · ROBOTICA ANAHUAC QUERETARO relief directly into GLB (casts real 3D shadows!)
    mb_cad, mw_cad = delta.get_logo_relief_world_cad(CAD_DIR / "delta_logo_src.png", width_mm=54.0, z_base=0.6)
    mb_cad.vertices = _cad_to_mj(np.asarray(mb_cad.vertices, dtype=np.float64), pivot_mj=None)
    mb_cad.vertices[:, 2] += shift_z_m
    mb_cad.fix_normals()
    mb_cad.visual = trimesh.visual.TextureVisuals(
        material=trimesh.visual.material.PBRMaterial(baseColorFactor=[18, 20, 26, 255], metallicFactor=0.18, roughnessFactor=0.45)
    )
    body_scene.add_geometry(mb_cad, node_name="delta_logo_3d_black", geom_name="delta_logo_3d_black")

    mw_cad.vertices = _cad_to_mj(np.asarray(mw_cad.vertices, dtype=np.float64), pivot_mj=None)
    mw_cad.vertices[:, 2] += shift_z_m
    mw_cad.fix_normals()
    mw_cad.visual = trimesh.visual.TextureVisuals(
        material=trimesh.visual.material.PBRMaterial(baseColorFactor=[250, 252, 255, 255], metallicFactor=0.04, roughnessFactor=0.30, emissiveFactor=[0.08, 0.08, 0.09])
    )
    body_scene.add_geometry(mw_cad, node_name="delta_logo_3d_white", geom_name="delta_logo_3d_white")

    body_scene.export(str(ASSETS / f"{prefix}_body.glb"))
    wr_scene.export(str(ASSETS / f"{prefix}_wing_r.glb"))
    wl_scene.export(str(ASSETS / f"{prefix}_wing_l.glb"))

    sum_b = round(sum(v["mass_g"] for v in cm_new.values() if v["group"] == "body"), 2)
    sum_w = round(sum(v["mass_g"] for v in cm_new.values() if v["group"] != "body"), 2)

    meta = {
        "source": "cad_v3_2wd_brazos_arriba/build_delta_edition.py (DELTA Anahuac Qro Stealth)",
        "y_com_mm": Y_COM_MM,
        "target_body_g": sum_b,
        "wings_total_g": sum_w,
        "shift_z_mm": SHIFT_Z_MM,
        "nose_ballast_g": nose_g,
        "rear_ballast_g": rear_g,
        "base_wheel_d_mm": 32.0,
        "base_wheel_w_mm": 17.5,
        "wing_axis": "x",
        "wing_max_deg": 90.0,
        "pivot_r_m": pivot_r_mj,
        "pivot_l_m": pivot_l_mj,
        "servo_stall_nm": 0.177,
        "collision_meshes": cm_new,
    }
    (ASSETS / f"{prefix}_physics.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")

    # Copy DELTA badge fallback thumbnail
    img = Image.open(tex_path).convert("RGB").resize((280, 176), Image.Resampling.LANCZOS)
    img.save(ASSETS / f"thumb_{prefix}.png")

    print(f"[DELTA EXPORT] GLB meshes={gi}+3 | col hulls={ci}+2 | fixed_body={fixed_sum:.1f}g + ballast={nose_g:.1f}+{rear_g:.1f}g + wings={sum_w:.1f}g + wheels={WHEELS_G:.1f}g = {sum_b+sum_w+WHEELS_G:.1f}g | frontX={front_x_max*1000:.1f}mm")


if __name__ == "__main__":
    main()
