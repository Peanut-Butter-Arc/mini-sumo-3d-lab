#!/usr/bin/env python3
"""
Exports exact colored GLB 3D meshes from our Build123d CAD assemblies directly
into `sim_app/assets/` for the live interactive MuJoCo + Three.js simulator.

Output coordinates:
  - Exact MuJoCo robot-local Z-up frame in METERS:
      x_mj = (y_cad - y_com_cad) / 1000.0   (forward +X)
      y_mj = -x_cad / 1000.0                (left +Y)
      z_mj =  z_cad / 1000.0                (up +Z)
  - `rim_toothed.glb`: centered at (0,0,0) with spin axis along +Y, outer diameter 33.6 mm (0.0336 m),
    width 14.5 mm (0.0145 m), so Three.js scales it dynamically with user wheel diameter & width!
"""

from __future__ import annotations

import importlib.util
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


def _color_rgba(obj) -> tuple[int, int, int, int]:
    c = getattr(obj, "color", None)
    if c is None:
        return (160, 168, 178, 255)
    t = tuple(c)
    if len(t) >= 3:
        vals = [int(round(max(0.0, min(1.0, float(v))) * 255)) for v in t[:3]]
        return (vals[0], vals[1], vals[2], 255)
    return (160, 168, 178, 255)


def _material_for_label(label: str, rgba: tuple[int, int, int, int]) -> trimesh.visual.material.PBRMaterial:
    ll = (label or "").lower()
    metallic = 0.0
    rough = 0.55
    if any(k in ll for k in ("steel", "screw", "metal", "top", "cap")):
        metallic = 0.80
        rough = 0.25
    elif "yellow" in ll or "tt_motor" in ll:
        rough = 0.40
    elif "pcb" in ll or "tb6612" in ll or "lm2596" in ll:
        rough = 0.45
    return trimesh.visual.material.PBRMaterial(
        baseColorFactor=list(rgba),
        metallicFactor=metallic,
        roughnessFactor=rough,
    )


def _solid_to_trimesh(solid: Solid, label: str, rgba: tuple[int, int, int, int],
                      y_com_mm: float, deflection: float = 0.12) -> trimesh.Trimesh:
    with tempfile.NamedTemporaryFile(suffix=".stl", delete=False) as tf:
        tmp_path = Path(tf.name)
    try:
        export_stl(solid, str(tmp_path), tolerance=deflection, angular_tolerance=0.25)
        m = trimesh.load_mesh(str(tmp_path), force="mesh")
    finally:
        tmp_path.unlink(missing_ok=True)
    # Transform CAD (x_right, y_fwd, z_up) mm -> MuJoCo (x_fwd, y_left, z_up) m
    v = np.asarray(m.vertices, dtype=np.float64)
    vn = np.empty_like(v)
    vn[:, 0] = (v[:, 1] - y_com_mm) * 0.001
    vn[:, 1] = -v[:, 0] * 0.001
    vn[:, 2] = v[:, 2] * 0.001
    m.vertices = vn
    m.fix_normals()
    m.visual = trimesh.visual.TextureVisuals(material=_material_for_label(label, rgba))
    return m


def _flatten_solids(item, inherited_label: str = "", inherited_rgba=None) -> list[tuple[Solid, str, tuple[int, int, int, int]]]:
    lbl = getattr(item, "label", "") or inherited_label
    rgba = _color_rgba(item) if getattr(item, "color", None) is not None else (inherited_rgba or (160, 168, 178, 255))
    out = []
    if isinstance(item, Solid):
        out.append((item, lbl, rgba))
    elif isinstance(item, Compound):
        children = list(getattr(item, "children", [])) or list(item.solids())
        for ch in children:
            out.extend(_flatten_solids(ch, lbl, rgba))
    else:
        for s in item.solids():
            out.append((s, lbl, rgba))
    return out


def export_robot_body(assy: Compound, y_com_mm: float, out_name: str) -> None:
    scene = trimesh.Scene()
    idx = 0
    for ch in assy.children:
        lbl = getattr(ch, "label", "") or ""
        # Skip wheels (rendered & scaled dynamically in Three.js!)
        if lbl.startswith("rim_toothed_") or lbl.startswith("tire_silicon_"):
            continue
        for s, slbl, rgba in _flatten_solids(ch, lbl, _color_rgba(ch)):
            if s.volume < 0.1:
                continue
            tm = _solid_to_trimesh(s, slbl, rgba, y_com_mm, deflection=0.14)
            scene.add_geometry(tm, node_name=f"{slbl or 'part'}_{idx}", geom_name=f"g_{idx}")
            idx += 1
    out_path = ASSETS / out_name
    scene.export(str(out_path))
    print(f"Exported {out_name}: {idx} meshes, {out_path.stat().st_size} bytes")


def export_unit_rim(v1_mod) -> None:
    rim, _tire = v1_mod.build_silicone_wheel_pair(v1_mod.Y_REAR_AXLE, 1, "unit")
    with tempfile.NamedTemporaryFile(suffix=".stl", delete=False) as tf:
        tmp_path = Path(tf.name)
    try:
        export_stl(rim, str(tmp_path), tolerance=0.10, angular_tolerance=0.22)
        m = trimesh.load_mesh(str(tmp_path), force="mesh")
    finally:
        tmp_path.unlink(missing_ok=True)
    # Transform CAD rim centered at (X_mid, Y_REAR_AXLE, Z_AXLE) -> centered at (0,0,0), spin axis along +Y
    x_mid = v1_mod.X_WHEEL_IN + v1_mod.WHEEL_W / 2.0
    v = np.asarray(m.vertices, dtype=np.float64)
    vn = np.empty_like(v)
    vn[:, 0] = (v[:, 1] - v1_mod.Y_REAR_AXLE) * 0.001   # forward
    vn[:, 1] = -(v[:, 0] - x_mid) * 0.001                # spin axis Y
    vn[:, 2] = (v[:, 2] - v1_mod.Z_AXLE) * 0.001         # up
    m.vertices = vn
    m.fix_normals()
    m.visual = trimesh.visual.TextureVisuals(
        material=trimesh.visual.material.PBRMaterial(baseColorFactor=[34, 38, 44, 255], metallicFactor=0.15, roughnessFactor=0.55)
    )
    scene = trimesh.Scene([m])
    out_path = ASSETS / "rim_toothed.glb"
    scene.export(str(out_path))
    print(f"Exported rim_toothed.glb: extents={m.extents.round(4).tolist()} m, {out_path.stat().st_size} bytes")


def main() -> None:
    v1_mod = _load_module("sumo_v1_mod", ROOT / "cad" / "sumo_4wd_minisumo.py")
    export_robot_body(v1_mod.result, y_com_mm=45.213, out_name="v1_body.glb")
    export_unit_rim(v1_mod)

    v2_mod = _load_module("sumo_v2_mod", ROOT / "cad_v2_2wd" / "sumo_2wd_minisumo_v2.py")
    export_robot_body(v2_mod.result, y_com_mm=38.159, out_name="v2_body.glb")
    print("ALL GLB ASSETS READY.")


if __name__ == "__main__":
    main()
