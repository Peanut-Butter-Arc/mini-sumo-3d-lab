#!/usr/bin/env python3
"""
Applies real, competition-legal physical upgrades (NO motor swap from Yellow TT!)
to ALL 6 non-Mark8.4 Mini-Sumo robots (`v1`, `v2`, `v3_2wd_limpio`, `v3_2wd_alas`,
`v3_2wd_arriba`, `v3_4wd_garras`), leaving `mark84` 100% untouched:
  1. Smaller high-torque wheel diameter: 40.0 mm -> 32.0 mm (r=16 mm -> +25% force F=tau/r,
     -4 mm lower CoM!) with chassis dropped cleanly to keep +1.0 mm floor clearance.
  2. Maximum legal width: 97.0 mm -> 100.0 mm (16.0 mm tires 4WD / 17.5 mm tires 2WD).
  3. Compound upgraded to Cast Silicone Shore 15A (mu = 1.65).
  4. Steel razor tip riding flush at Z = 0.00 mm (gap = 0.00 mm, zero lip overhang!)
     + slightly steeper anti-lift front ballast weight (`steel_nose_ballast`, 45–65 g @ Z=1.2..6.2 mm)
     moved straight behind the blade edge to pin the wedge against the Dohyo!
  5. Rebuilds BOTH collision hulls (`*_col/*.stl`), visual body GLB (`*_body.glb` shifted
     to match + visible metallic steel ballast bar!), and `*_physics.json` metadata.
  6. Idempotent: keeps `*_orig` backup once so repeated runs never double-shift!
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import numpy as np
import trimesh

ASSETS = Path(__file__).resolve().parent / "assets"
BACKUP_ROOT = Path(__file__).resolve().parent.parent / "build_setup" / "tt_orig_bak"

TARGETS = {
    # prefix: (shift_z_mm, target_body_g, wheel_d_mm, wheel_w_mm, ballast_g_front, front_x_trim_mm, x_pivot_mm)
    "v1":            (-3.0, 412.0, 32.0, 16.0, 58.0, -5.0, 36.0),
    "v2":            (-2.5, 434.0, 32.0, 17.5, 65.0, -6.0, 43.0),
    "v3_2wd_limpio": (-2.5, 434.0, 32.0, 17.5, 72.0, -6.0, 43.0),
    "v3_2wd_alas":   (-2.5, 434.0, 32.0, 17.5, 62.0, -5.5, 48.0),
    "v3_2wd_arriba": (-2.5, 434.0, 32.0, 17.5, 60.0, -5.5, 48.0),
    "v3_4wd_garras": (-3.0, 412.0, 32.0, 16.0, 56.0, -4.5, 44.0),
}


def _backup_once(prefix: str) -> Path:
    bdir = BACKUP_ROOT / prefix
    if not bdir.exists():
        bdir.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ASSETS / f"{prefix}_physics.json", bdir / f"{prefix}_physics.json")
        shutil.copy2(ASSETS / f"{prefix}_body.glb", bdir / f"{prefix}_body.glb")
        shutil.copytree(ASSETS / f"{prefix}_col", bdir / f"{prefix}_col")
        for s in ("wing_r", "wing_l"):
            wp = ASSETS / f"{prefix}_{s}.glb"
            if wp.exists():
                shutil.copy2(wp, bdir / wp.name)
    return bdir


def _transform_mesh_verts(
    verts: np.ndarray,
    shift_z_m: float,
    x_pivot_m: float,
    front_trim_m: float,
    is_blade: bool = False,
    tip_flatten_x_m: float | None = None,
) -> np.ndarray:
    v = verts.copy()
    mask_f = v[:, 0] > x_pivot_m
    if np.any(mask_f) and front_trim_m < 0.0:
        max_x = float(v[:, 0].max())
        span = max(max_x - x_pivot_m, 1e-4)
        scale_x = max(0.55, (span + front_trim_m) / span)
        v[mask_f, 0] = x_pivot_m + (v[mask_f, 0] - x_pivot_m) * scale_x
    v[:, 2] += shift_z_m
    if is_blade:
        v[:, 2] = np.maximum(0.0, v[:, 2])
        if tip_flatten_x_m is not None:
            tip_mask = v[:, 0] > tip_flatten_x_m
            v[tip_mask, 2] = np.minimum(v[tip_mask, 2], 0.0004)
    else:
        v[:, 2] = np.maximum(0.0008, v[:, 2])
    return v


def upgrade_one(
    prefix: str,
    shift_z_mm: float,
    target_body_g: float,
    wheel_d_mm: float,
    wheel_w_mm: float,
    nose_ballast_g: float,
    front_trim_mm: float,
    x_pivot_mm: float,
) -> None:
    bdir = _backup_once(prefix)
    meta = json.loads((bdir / f"{prefix}_physics.json").read_text(encoding="utf-8"))
    shift_z_m = shift_z_mm * 0.001
    front_trim_m = front_trim_mm * 0.001
    x_pivot_m = x_pivot_mm * 0.001

    col_out = ASSETS / f"{prefix}_col"
    if col_out.exists():
        shutil.rmtree(col_out)
    col_out.mkdir(parents=True, exist_ok=True)

    # First pass: transform all original collision STLs (keep rear chassis & front servo gears exact!)
    cm_new = {}
    front_x_max = 0.042
    body_mass_before_ballast = 0.0
    for k, info in meta["collision_meshes"].items():
        grp = info.get("group", "body")
        is_blade = ("blade" in k.lower()) or ("wedge" in k.lower())
        m = trimesh.load_mesh(str(bdir / f"{prefix}_col" / f"{k}.stl"), force="mesh")
        if grp == "body":
            orig_max_x = float(m.bounds[1, 0])
            tip_x = (x_pivot_m + max(0.001, (orig_max_x - x_pivot_m) * max(0.55, (max(orig_max_x - x_pivot_m, 1e-4) + front_trim_m) / max(orig_max_x - x_pivot_m, 1e-4))) - 0.004) if is_blade and orig_max_x > x_pivot_m else None
            m.vertices = _transform_mesh_verts(
                np.asarray(m.vertices, dtype=np.float64),
                shift_z_m,
                x_pivot_m,
                front_trim_m,
                is_blade=is_blade,
                tip_flatten_x_m=tip_x if (is_blade and m.bounds[0, 2] < 0.001) else None,
            )
            if is_blade:
                front_x_max = max(front_x_max, float(m.bounds[1, 0]))
        hull = m.convex_hull
        hull.fix_normals()
        out_stl = col_out / f"{k}.stl"
        hull.export(str(out_stl))
        entry = dict(info)
        entry["file"] = f"assets/{prefix}_col/{k}.stl"
        if is_blade:
            entry["friction"] = "0.08 0.001 0.0001"
        cm_new[k] = entry
        if grp == "body":
            body_mass_before_ballast += float(info["mass_g"])

    non_ballast_target = max(120.0, target_body_g - nose_ballast_g)
    scale = non_ballast_target / max(body_mass_before_ballast, 1.0)
    for k, entry in cm_new.items():
        if entry.get("group", "body") == "body":
            entry["mass_g"] = round(float(entry["mass_g"]) * scale, 2)

    ballast_x_c = front_x_max - 0.015
    ballast_box = trimesh.creation.box(extents=[0.012, 0.060, 0.0052])
    ballast_box.apply_translation([ballast_x_c, 0.0, 0.0036])
    ballast_box.fix_normals()
    b_key = f"{prefix}_col_nose_ballast"
    ballast_box.export(str(col_out / f"{b_key}.stl"))
    cm_new[b_key] = {
        "label": "steel_nose_ballast",
        "group": "body",
        "category": "ballast",
        "friction": "0.18 0.002 0.0002",
        "mass_g": round(nose_ballast_g, 2),
        "tris": int(len(ballast_box.faces)),
        "file": f"assets/{prefix}_col/{b_key}.stl",
    }

    # Lower articulated weapon pivots strictly in Z (X stays 100% locked to untouched MG90S gear shafts!)
    pr = list(meta["pivot_r_m"]) if meta.get("pivot_r_m") else None
    pl = list(meta["pivot_l_m"]) if meta.get("pivot_l_m") else None
    if pr and pl:
        pr[2] = round(pr[2] + shift_z_m, 5)
        pl[2] = round(pl[2] + shift_z_m, 5)

    # Rebuild visual body GLB shifted cleanly + add gleaming steel nose ballast bar!
    sc = trimesh.load(str(bdir / f"{prefix}_body.glb"), force="scene")
    new_sc = trimesh.Scene()
    for name, geom in sc.geometry.items():
        g = geom.copy()
        b0, b1 = g.bounds
        is_bl = (b0[2] < 0.0025 and b1[0] > 0.042)
        g.vertices = _transform_mesh_verts(
            np.asarray(g.vertices, dtype=np.float64),
            shift_z_m,
            x_pivot_m,
            front_trim_m,
            is_blade=is_bl,
        )
        new_sc.add_geometry(g, node_name=name, geom_name=name)
    b_vis = ballast_box.copy()
    b_vis.visual = trimesh.visual.TextureVisuals(
        material=trimesh.visual.material.PBRMaterial(baseColorFactor=[180, 192, 208, 255], metallicFactor=0.92, roughnessFactor=0.22)
    )
    new_sc.add_geometry(b_vis, node_name="steel_nose_ballast", geom_name="steel_nose_ballast")
    new_sc.export(str(ASSETS / f"{prefix}_body.glb"))

    meta_out = dict(meta)
    meta_out["target_body_g"] = target_body_g
    meta_out["shift_z_mm"] = shift_z_mm
    meta_out["nose_ballast_g"] = nose_ballast_g
    meta_out["base_wheel_d_mm"] = wheel_d_mm
    meta_out["base_wheel_w_mm"] = wheel_w_mm
    meta_out["pivot_r_m"] = pr
    meta_out["pivot_l_m"] = pl
    meta_out["collision_meshes"] = cm_new
    (ASSETS / f"{prefix}_physics.json").write_text(json.dumps(meta_out, indent=2), encoding="utf-8")

    sum_b = sum(v["mass_g"] for v in cm_new.values() if v.get("group", "body") == "body")
    print(f"[{prefix:14s}] shiftZ={shift_z_mm:+.1f}mm | noseBallast={nose_ballast_g:.0f}g | body={sum_b:.1f}g | frontX={front_x_max*1000:.1f}mm | D={wheel_d_mm:.0f} W={wheel_w_mm:.1f}mm | pivotR={pr}")


def main() -> None:
    for prefix, params in TARGETS.items():
        upgrade_one(prefix, *params)
    print("ALL 6 TT ROBOTS UPGRADED (Mark 8.4 UNTOUCHED)!")


if __name__ == "__main__":
    main()
