#!/usr/bin/env python3
"""
Converts `delta_logo_src.png` into watertight 3D-printable embossed relief meshes
(black crest outline layer + raised white lion/DELTA lettering layer) using
`contourpy` + `shapely` + `trimesh.creation.extrude_polygon` (manifold3d engine!).
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import trimesh
from contourpy import contour_generator
from PIL import Image, ImageFilter
from scipy.ndimage import binary_closing, binary_opening
from shapely.geometry import MultiPolygon, Polygon
from shapely.ops import unary_union


def _mask_to_polygons(mask: np.ndarray, scale_mm: float, cx: float, cy: float, simplify_mm: float = 0.06, min_area_mm2: float = 0.12) -> list[Polygon]:
    """Trace binary mask (H, W) into clean nested Shapely Polygons (with real holes!)."""
    # Pad 1 pixel False border so all contours close strictly!
    pad = np.pad(mask.astype(np.float32), 2, mode="constant", constant_values=0.0)
    cg = contour_generator(z=pad)
    # Use filled() or lines(0.5); lines(0.5) gives exact closed loops!
    loops = cg.lines(0.5)
    raw_polys: list[Polygon] = []
    for arr in loops:
        if len(arr) < 4:
            continue
        # contourpy returns (x=col, y=row)
        xs = (arr[:, 0] - 2.0 - cx) * scale_mm
        ys = -(arr[:, 1] - 2.0 - cy) * scale_mm  # +Y = top of logo!
        pts = np.column_stack([xs, ys])
        if np.linalg.norm(pts[0] - pts[-1]) > 1e-6:
            pts = np.vstack([pts, pts[0]])
        p = Polygon(pts)
        if not p.is_valid:
            p = p.buffer(0)
        if p.is_empty:
            continue
        geoms = list(p.geoms) if isinstance(p, MultiPolygon) else [p]
        for g in geoms:
            if g.area >= min_area_mm2:
                raw_polys.append(g)

    if not raw_polys:
        return []

    # Sort largest-first and compute exact even-odd containment (XOR) so holes inside D, E, A, lion eye work perfectly!
    raw_polys.sort(key=lambda p: p.area, reverse=True)
    # Compute nesting depth using representative_point
    depths = []
    for i, p in enumerate(raw_polys):
        pt = p.representative_point()
        d = 0
        for j in range(i):
            if raw_polys[j].contains(pt):
                d += 1
        depths.append(d)

    # Combine with symmetric difference / exact difference by depth
    solid = MultiPolygon([])
    # Build per-depth unions
    max_d = max(depths)
    res = None
    for d in range(max_d + 1):
        layer = [raw_polys[i] for i in range(len(raw_polys)) if depths[i] == d]
        if not layer:
            continue
        u = unary_union(layer)
        res = u if res is None else res.symmetric_difference(u)

    if res is None or res.is_empty:
        return []
    res = res.simplify(simplify_mm, preserve_topology=True).buffer(0)
    out = list(res.geoms) if isinstance(res, MultiPolygon) else [res]
    return [g for g in out if g.area >= min_area_mm2 and not g.is_empty]


def _extrude_polys(polys: list[Polygon], z0: float, height: float) -> trimesh.Trimesh:
    meshes = []
    for p in polys:
        try:
            m = trimesh.creation.extrude_polygon(p, height=height, engine="manifold")
        except Exception:
            try:
                m = trimesh.creation.extrude_polygon(p, height=height, engine="earcut")
            except Exception:
                continue
        if len(m.faces) == 0:
            continue
        m.apply_translation([0.0, 0.0, z0])
        m.fix_normals()
        meshes.append(m)
    if not meshes:
        return trimesh.Trimesh()
    comb = trimesh.util.concatenate(meshes)
    return comb


def build_delta_logo_relief(
    src_png: Path,
    target_width_mm: float = 54.0,
    z_black: float = 0.0,
    h_black: float = 1.0,
    h_white: float = 1.2,
    upscale: int = 3,
) -> tuple[trimesh.Trimesh, trimesh.Trimesh, float, float]:
    """
    Returns (black_crest_mesh, white_detail_mesh, actual_w_mm, actual_h_mm) centered at (0,0) in local XY (mm).
    - +Y local = top of lion spikes
    - -Y local = "ROBÓTICA ANÁHUAC QUERÉTARO" banner bottom
    - +Z local = relief height extruded upward!
    """
    im = Image.open(src_png).convert("RGBA")
    bg = Image.new("RGBA", im.size, (249, 95, 0, 255))
    bg.alpha_composite(im)
    rgb = bg.convert("RGB")
    arr0 = np.array(rgb)
    # Tight crop around non-orange crest
    r0, g0, b0 = arr0[:, :, 0].astype(int), arr0[:, :, 1].astype(int), arr0[:, :, 2].astype(int)
    is_fg0 = ~((r0 > 180) & (g0 > 45) & (g0 < 145) & (b0 < 70))
    ys, xs = np.where(is_fg0)
    pad_px = 6
    x0, x1 = max(0, int(xs.min()) - pad_px), min(arr0.shape[1], int(xs.max()) + pad_px)
    y0, y1 = max(0, int(ys.min()) - pad_px), min(arr0.shape[0], int(ys.max()) + pad_px)
    crop = rgb.crop((x0, y0, x1, y1))

    uw, uh = crop.size[0] * upscale, crop.size[1] * upscale
    up = crop.resize((uw, uh), Image.Resampling.LANCZOS).filter(ImageFilter.GaussianBlur(radius=0.8))
    arr = np.array(up)
    r, g, b = arr[:, :, 0].astype(int), arr[:, :, 1].astype(int), arr[:, :, 2].astype(int)

    # Layer 1: full crest silhouette (both white & black pixels -> crisp outer badge!)
    is_orange = (r > 175) & (g > 40) & (g < 150) & (b < 80)
    mask_crest = binary_closing(~is_orange, iterations=2)
    mask_crest = binary_opening(mask_crest, iterations=1)

    # Layer 2: raised white lion + "DELTA" + subtext details
    mask_white = (r > 185) & (g > 185) & (b > 185)
    mask_white = binary_closing(mask_white, iterations=1)
    mask_white = binary_opening(mask_white, iterations=1)

    # Also build black inner recess (crest minus white) so in 3D the dark outline wraps tightly around white!
    scale_mm = target_width_mm / max(x1 - x0, 1) / upscale
    cx, cy = uw * 0.5, uh * 0.5
    actual_w = (x1 - x0) * upscale * scale_mm
    actual_h = (y1 - y0) * upscale * scale_mm

    polys_crest = _mask_to_polygons(mask_crest, scale_mm, cx, cy, simplify_mm=0.05, min_area_mm2=0.50)
    polys_white = _mask_to_polygons(mask_white, scale_mm, cx, cy, simplify_mm=0.04, min_area_mm2=0.08)

    m_black = _extrude_polys(polys_crest, z0=z_black, height=h_black)
    m_white = _extrude_polys(polys_white, z0=z_black + h_black, height=h_white)
    return m_black, m_white, actual_w, actual_h


if __name__ == "__main__":
    d = Path(__file__).resolve().parent
    mb, mw, aw, ah = build_delta_logo_relief(d / "delta_logo_src.png", target_width_mm=52.0, z_black=0.0, h_black=1.0, h_white=1.1)
    print(f"LOGO 3D RELIEF: {aw:.1f} x {ah:.1f} mm | black={len(mb.faces)} tris (wt={mb.is_watertight}) | white={len(mw.faces)} tris (wt={mw.is_watertight})")
    mb.export(str(d / "test_logo_black.stl"))
    mw.export(str(d / "test_logo_white.stl"))
    # Render crisp top-down shaded check image!
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection
    fig = plt.figure(figsize=(7, 5.5), facecolor="#F95F00")
    ax = fig.add_subplot(111, projection="3d", facecolor="#F95F00")
    for m, col in ((mb, "#14171D"), (mw, "#FFFFFF")):
        tris = m.vertices[m.faces]
        ax.add_collection3d(Poly3DCollection(tris, facecolor=col, edgecolor="none", linewidths=0))
    ax.set_xlim(-30, 30); ax.set_ylim(-24, 24); ax.set_zlim(0, 8)
    ax.set_box_aspect([60, 48, 8])
    ax.view_init(elev=58, azim=-90)
    ax.set_axis_off()
    fig.tight_layout(pad=0.2)
    fig.savefig(str(d / "delta_logo_3d_check.png"), dpi=140, facecolor="#F95F00")
    print("Saved delta_logo_3d_check.png")
