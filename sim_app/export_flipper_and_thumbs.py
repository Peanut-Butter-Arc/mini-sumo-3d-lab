#!/usr/bin/env python3
"""
1. Re-exports `mark84_body.glb` WITHOUT the vertical flipper blades/gears (11,13,15,16)
   and exports `mark84_flipper.glb` centered at exact hinge pivot (0.0158, 0.0, 0.0205) m
   so Three.js smoothly animates Mark 8.4's MG90S servo blade drop at combat start!
2. Renders 3 crisp studio-shaded PNG thumbnails (`thumb_v1.png`, `thumb_v2.png`, `thumb_mark84.png`)
   directly from the real GLB meshes for the upgraded visual Character Selector cards.
"""

from __future__ import annotations

import tempfile
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import trimesh
from build123d import Shape, export_stl
from matplotlib.collections import PolyCollection
from OCP.STEPCAFControl import STEPCAFControl_Reader
from OCP.TCollection import TCollection_ExtendedString
from OCP.TDataStd import TDataStd_Name
from OCP.TDocStd import TDocStd_Document
from OCP.TDF import TDF_Label, TDF_LabelSequence
from OCP.XCAFDoc import XCAFDoc_DocumentTool

ASSETS = Path(__file__).resolve().parent / "assets"
STEP_PATH = ASSETS / "mark84_export" / "mark84_assembly.STEP"

X_SW_CENTER = 667.76
Y_SW_FLOOR = 875.704
Z_SW_COM = 1295.926
HINGE_MJ = np.array([0.0158, 0.0, 0.0205], dtype=np.float64)

PART_MATERIALS = {
    "armadura": (232, 111, 18, 255, 0.08, 0.45),
    "base_inferior": (42, 46, 52, 255, 0.05, 0.55),
    "base_tapa": (42, 46, 52, 255, 0.05, 0.55),
    "base_motores": (54, 59, 66, 255, 0.05, 0.55),
    "base_servo": (54, 59, 66, 255, 0.05, 0.55),
    "cuña": (68, 74, 84, 255, 0.35, 0.40),
    "navaja": (212, 220, 228, 255, 0.85, 0.24),
    "cuchilla maquina": (196, 206, 216, 255, 0.82, 0.26),
    "cuchilla": (182, 192, 202, 255, 0.80, 0.28),
    "engrane": (96, 106, 120, 255, 0.65, 0.35),
    "pcb": (30, 109, 117, 255, 0.15, 0.42),
    "noyito": (200, 40, 40, 255, 0.08, 0.45),
    "bateria": (30, 107, 214, 255, 0.05, 0.50),
}


def pick_material(name: str):
    ln = name.lower()
    for key, (r, g, b, a, met, rough) in PART_MATERIALS.items():
        if key in ln:
            return trimesh.visual.material.PBRMaterial(
                baseColorFactor=[r, g, b, a], metallicFactor=met, roughnessFactor=rough
            )
    return trimesh.visual.material.PBRMaterial(baseColorFactor=[120, 128, 138, 255], metallicFactor=0.2, roughnessFactor=0.5)


def export_mark84_split() -> None:
    doc = TDocStd_Document(TCollection_ExtendedString("MDTV-XCAF"))
    reader = STEPCAFControl_Reader()
    reader.SetColorMode(True)
    reader.SetNameMode(True)
    reader.ReadFile(str(STEP_PATH))
    reader.Transfer(doc)
    st = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())
    roots = TDF_LabelSequence()
    st.GetFreeShapes(roots)
    comps = TDF_LabelSequence()
    st.GetComponents_s(roots.Value(1), comps)
    nm = TDataStd_Name()

    body_scene = trimesh.Scene()
    flip_scene = trimesh.Scene()

    for i in range(1, comps.Length() + 1):
        cl = comps.Value(i)
        rl = TDF_Label()
        st.GetReferredShape_s(cl, rl)
        rname = rl.FindAttribute(TDataStd_Name.GetID_s(), nm) and nm.Get().ToExtString() or f"part_{i}"
        ln = rname.lower()
        if "llanta" in ln:
            continue

        is_flipper = ("engrane" in ln) or (ln == "cuchilla")
        sh = Shape(st.GetShape_s(cl))
        with tempfile.NamedTemporaryFile(suffix=".stl", delete=False) as tf:
            tmp = Path(tf.name)
        try:
            export_stl(sh, str(tmp), tolerance=0.20, angular_tolerance=0.35)
            tm = trimesh.load_mesh(str(tmp), force="mesh")
        finally:
            tmp.unlink(missing_ok=True)

        v = np.asarray(tm.vertices, dtype=np.float64)
        vn = np.empty_like(v)
        vn[:, 0] = (v[:, 2] - Z_SW_COM) * 0.001
        vn[:, 1] = -(v[:, 0] - X_SW_CENTER) * 0.001
        vn[:, 2] = (v[:, 1] - Y_SW_FLOOR) * 0.001
        if is_flipper:
            vn -= HINGE_MJ
        tm.vertices = vn
        tm.fix_normals()
        tm.visual = trimesh.visual.TextureVisuals(material=pick_material(rname))

        if is_flipper:
            flip_scene.add_geometry(tm, node_name=f"{rname}_{i}", geom_name=f"f_{i}")
        else:
            body_scene.add_geometry(tm, node_name=f"{rname}_{i}", geom_name=f"b_{i}")

    body_scene.export(str(ASSETS / "mark84_body.glb"))
    flip_scene.export(str(ASSETS / "mark84_flipper.glb"))
    print(f"mark84_body.glb: {len(body_scene.geometry)} parts | mark84_flipper.glb: {len(flip_scene.geometry)} parts")


def _geom_rgb(m: trimesh.Trimesh) -> np.ndarray:
    mat = getattr(m.visual, "material", None)
    if mat is not None and getattr(mat, "baseColorFactor", None) is not None:
        c = np.asarray(mat.baseColorFactor[:3], dtype=float)
        if c.max() > 1.5:
            c /= 255.0
        return np.clip(c, 0.0, 1.0)
    return np.array([0.6, 0.65, 0.7])


def render_thumb(glb_entries: list[tuple[Path, np.ndarray, float]], wheels: list[tuple[float, float, float, float, float, str]],
                 out_path: Path, bg: str = "#111824") -> None:
    """Fast studio-shaded isometric thumbnail using exact GLB meshes + painted wheels."""
    all_tris = []
    all_cols = []

    def add_mesh(mesh: trimesh.Trimesh, rgb: np.ndarray, offset: np.ndarray | None = None, rot_y: float = 0.0):
        verts = np.asarray(mesh.vertices, dtype=np.float64).copy()
        if abs(rot_y) > 1e-6:
            c, s = np.cos(rot_y), np.sin(rot_y)
            R = np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
            verts = verts @ R.T
        if offset is not None:
            verts += offset
        faces = np.asarray(mesh.faces)
        tris = verts[faces]
        # Decimate very dense meshes for crisp fast thumbnailing
        if len(tris) > 6000:
            step = max(1, len(tris) // 5000)
            tris = tris[::step]
        all_tris.append(tris)
        all_cols.append(np.tile(rgb, (len(tris), 1)))

    for p, off, ry in glb_entries:
        sc = trimesh.load(str(p), force="scene")
        for g in sc.geometry.values():
            add_mesh(g, _geom_rgb(g), offset=off, rot_y=ry)

    for wx, wy, wz, d_m, w_m, col_hex in wheels:
        cyl = trimesh.creation.cylinder(radius=d_m * 0.5, height=w_m, sections=24)
        # Rotate cylinder Z -> Y
        R = trimesh.transformations.rotation_matrix(np.pi / 2, [1, 0, 0])
        cyl.apply_transform(R)
        rgb = np.array([int(col_hex[i:i+2], 16) / 255.0 for i in (1, 3, 5)])
        add_mesh(cyl, rgb, offset=np.array([wx, wy, wz]))

    tris = np.concatenate(all_tris, axis=0)
    cols = np.concatenate(all_cols, axis=0)

    # Isometric hero view from front-right-above (shows blade + PCB + tires!)
    az = np.radians(38.0)
    el = np.radians(24.0)
    cam_dir = np.array([np.cos(el) * np.cos(az), np.cos(el) * np.sin(az), np.sin(el)])
    up = np.array([0.0, 0.0, 1.0])
    right = np.cross(up, cam_dir)
    right /= np.linalg.norm(right)
    cam_up = np.cross(cam_dir, right)

    # Project vertices & compute Lambert shading
    p2x = tris @ right
    p2y = tris @ cam_up
    depth = (tris @ cam_dir).mean(axis=1)

    v1 = tris[:, 1] - tris[:, 0]
    v2 = tris[:, 2] - tris[:, 0]
    nrm = np.cross(v1, v2)
    nl = np.linalg.norm(nrm, axis=1, keepdims=True) + 1e-12
    nrm /= nl
    # Flip backfaces facing camera
    flip = (nrm @ cam_dir) < 0
    nrm[flip] *= -1.0

    light1 = np.array([0.55, 0.45, 0.70]); light1 /= np.linalg.norm(light1)
    light2 = np.array([-0.6, -0.3, 0.5]); light2 /= np.linalg.norm(light2)
    shade = 0.28 + 0.62 * np.clip(nrm @ light1, 0, 1) + 0.24 * np.clip(nrm @ light2, 0, 1)
    face_rgb = np.clip(cols * shade[:, None], 0.0, 1.0)

    # Painter sort back -> front
    order = np.argsort(depth)
    polys = np.stack([p2x[order], p2y[order]], axis=-1)
    fcols = face_rgb[order]

    fig, ax = plt.subplots(figsize=(3.2, 2.2), dpi=130)
    fig.patch.set_facecolor(bg)
    ax.set_facecolor(bg)
    coll = PolyCollection(polys, facecolors=fcols, edgecolors="none", antialiased=False)
    ax.add_collection(coll)

    xmin, xmax = p2x.min(), p2x.max()
    ymin, ymax = p2y.min(), p2y.max()
    cx, cy = 0.5 * (xmin + xmax), 0.5 * (ymin + ymax)
    span = max(xmax - xmin, (ymax - ymin) * 1.45) * 0.56
    ax.set_xlim(cx - span, cx + span)
    ax.set_ylim(cy - span / 1.45, cy + span / 1.45)
    ax.set_aspect("equal")
    ax.axis("off")
    fig.subplots_adjust(left=0, right=1, top=1, bottom=0)
    fig.savefig(str(out_path), facecolor=bg)
    plt.close(fig)
    print(f"Rendered {out_path.name} ({out_path.stat().st_size} bytes)")


def main() -> None:
    export_mark84_split()
    render_thumb(
        [(ASSETS / "v1_body.glb", np.zeros(3), 0.0)],
        [
            (0.0213, +0.04125, 0.020, 0.040, 0.0145, "#00a896"),
            (-0.0217, +0.04125, 0.020, 0.040, 0.0145, "#00a896"),
            (0.0213, -0.04125, 0.020, 0.040, 0.0145, "#00a896"),
            (-0.0217, -0.04125, 0.020, 0.040, 0.0145, "#00a896"),
        ],
        ASSETS / "thumb_v1.png",
        bg="#1a161c",
    )
    render_thumb(
        [(ASSETS / "v2_body.glb", np.zeros(3), 0.0)],
        [
            (-0.0177, +0.0405, 0.020, 0.040, 0.0160, "#00a896"),
            (-0.0177, -0.0405, 0.020, 0.040, 0.0160, "#00a896"),
        ],
        ASSETS / "thumb_v2.png",
        bg="#101d21",
    )
    render_thumb(
        [
            (ASSETS / "mark84_body.glb", np.zeros(3), 0.0),
            (ASSETS / "mark84_flipper.glb", HINGE_MJ, 0.35),
        ],
        [
            (-0.03558, +0.0378, 0.015, 0.030, 0.0216, "#00a896"),
            (-0.03558, -0.0378, 0.015, 0.030, 0.0216, "#00a896"),
        ],
        ASSETS / "thumb_mark84.png",
        bg="#1e1712",
    )


if __name__ == "__main__":
    main()
