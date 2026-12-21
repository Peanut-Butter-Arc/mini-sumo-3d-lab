#!/usr/bin/env python3
"""
Converts SolidWorks-exported `mark84_assembly.STEP` (AP214) into a colored,
web-ready GLB mesh (`sim_app/assets/mark84_body.glb`) in exact MuJoCo Z-up
robot-local coordinates (meters), excluding wheels (rendered dynamically).

SolidWorks -> MuJoCo transform (det = +1, pure proper rotation):
  SW frame:  X_right (617.8..717.8, center=667.76), Y_up (floor=875.704), Z_fwd (1245.35..1341.96, com=1295.93)
  MJ frame:  x_mj =  (z_sw - 1295.93) * 0.001   (forward +X)
             y_mj = -(x_sw -  667.76) * 0.001   (left +Y)
             z_mj =  (y_sw -  875.704) * 0.001  (up +Z, floor = 0.000 m)
"""

from __future__ import annotations

import tempfile
from pathlib import Path

import numpy as np
import trimesh
from build123d import Shape, export_stl
from OCP.STEPCAFControl import STEPCAFControl_Reader
from OCP.TCollection import TCollection_ExtendedString
from OCP.TDataStd import TDataStd_Name
from OCP.TDocStd import TDocStd_Document
from OCP.TDF import TDF_Label, TDF_LabelSequence
from OCP.XCAFDoc import XCAFDoc_DocumentTool

STEP_PATH = Path(__file__).resolve().parent / "assets" / "mark84_export" / "mark84_assembly.STEP"
OUT_GLB = Path(__file__).resolve().parent / "assets" / "mark84_body.glb"

X_SW_CENTER = 667.76
Y_SW_FLOOR = 875.704
Z_SW_COM = 1295.926

# Authentic Mark 8.4 colors matching the SolidWorks viewport render (`working_copy_opened.png`)
PART_MATERIALS = {
    "armadura": (232, 111, 18, 255, 0.08, 0.45),   # Championship Orange
    "base_inferior": (42, 46, 52, 255, 0.05, 0.55),
    "base_tapa": (42, 46, 52, 255, 0.05, 0.55),
    "base_motores": (54, 59, 66, 255, 0.05, 0.55),
    "base_servo": (54, 59, 66, 255, 0.05, 0.55),
    "cuña": (68, 74, 84, 255, 0.35, 0.40),
    "navaja": (208, 216, 224, 255, 0.85, 0.24),     # Brushed stainless steel
    "cuchilla maquina": (196, 206, 216, 255, 0.82, 0.26),
    "cuchilla": (182, 192, 202, 255, 0.80, 0.28),
    "engrane": (88, 96, 108, 255, 0.65, 0.35),
    "pcb": (30, 109, 117, 255, 0.15, 0.42),         # Teal PCB visible through window
    "noyito": (200, 40, 40, 255, 0.08, 0.45),       # Red TB6612FNG breakout
    "bateria": (30, 107, 214, 255, 0.05, 0.50),     # Blue 2S LiPo
}


def pick_material(part_name: str) -> trimesh.visual.material.PBRMaterial:
    ln = part_name.lower()
    for key, (r, g, b, a, met, rough) in PART_MATERIALS.items():
        if key in ln:
            return trimesh.visual.material.PBRMaterial(
                baseColorFactor=[r, g, b, a],
                metallicFactor=met,
                roughnessFactor=rough,
            )
    return trimesh.visual.material.PBRMaterial(
        baseColorFactor=[120, 128, 138, 255],
        metallicFactor=0.2,
        roughnessFactor=0.5,
    )


def main() -> None:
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
    nm_attr = TDataStd_Name()

    scene = trimesh.Scene()
    added = 0
    for i in range(1, comps.Length() + 1):
        cl = comps.Value(i)
        rl = TDF_Label()
        st.GetReferredShape_s(cl, rl)
        rname = rl.FindAttribute(TDataStd_Name.GetID_s(), nm_attr) and nm_attr.Get().ToExtString() or f"part_{i}"

        # Exclude wheels (rendered dynamically by customizer in Three.js!)
        if "llanta" in rname.lower():
            sh_w = Shape(st.GetShape_s(cl))
            bb = sh_w.bounding_box()
            cx = (0.5 * (bb.min.Z + bb.max.Z) - Z_SW_COM) * 0.001
            cy = -(0.5 * (bb.min.X + bb.max.X) - X_SW_CENTER) * 0.001
            cz = (0.5 * (bb.min.Y + bb.max.Y) - Y_SW_FLOOR) * 0.001
            print(f"WHEEL SKIP {rname}: MJ center=({cx:.5f}, {cy:.5f}, {cz:.5f}) m | D={bb.size.Y:.2f} mm, W={bb.size.X:.2f} mm")
            continue

        sh = Shape(st.GetShape_s(cl))
        bb = sh.bounding_box()
        if any(k in rname.lower() for k in ("navaja", "cuña", "cuchilla maquina")):
            print(
                f"BLADE {rname}: MJ X[{(bb.min.Z-Z_SW_COM)*0.001:.4f}..{(bb.max.Z-Z_SW_COM)*0.001:.4f}] "
                f"Y[{-(bb.max.X-X_SW_CENTER)*0.001:.4f}..{-(bb.min.X-X_SW_CENTER)*0.001:.4f}] "
                f"Z[{(bb.min.Y-Y_SW_FLOOR)*0.001:.4f}..{(bb.max.Y-Y_SW_FLOOR)*0.001:.4f}]"
            )

        with tempfile.NamedTemporaryFile(suffix=".stl", delete=False) as tf:
            tmp = Path(tf.name)
        try:
            export_stl(sh, str(tmp), tolerance=0.20, angular_tolerance=0.35)
            tm = trimesh.load_mesh(str(tmp), force="mesh")
        finally:
            tmp.unlink(missing_ok=True)

        v = np.asarray(tm.vertices, dtype=np.float64)
        vn = np.empty_like(v)
        vn[:, 0] = (v[:, 2] - Z_SW_COM) * 0.001      # forward +X
        vn[:, 1] = -(v[:, 0] - X_SW_CENTER) * 0.001  # left +Y
        vn[:, 2] = (v[:, 1] - Y_SW_FLOOR) * 0.001    # up +Z
        tm.vertices = vn
        tm.fix_normals()
        # Mildly decimate super-dense STEP tessellations if huge
        if len(tm.faces) > 12000:
            print(f"  {rname}: {len(tm.faces)} tris (keeping full detail)")
        tm.visual = trimesh.visual.TextureVisuals(material=pick_material(rname))
        scene.add_geometry(tm, node_name=f"{rname}_{i}", geom_name=f"g_{i}")
        added += 1

    scene.export(str(OUT_GLB))
    total_tris = sum(len(g.faces) for g in scene.geometry.values())
    print(f"Exported {OUT_GLB.name}: {added} meshes, {total_tris} tris, {OUT_GLB.stat().st_size} bytes")
    print(f"GLB extents (m): {scene.extents.round(4).tolist()} | bounds={scene.bounds.round(4).tolist()}")


if __name__ == "__main__":
    main()
