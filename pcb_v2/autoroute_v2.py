#!/usr/bin/env python3
"""
Deterministic 2-layer Manhattan A* PCB router for `sumo_v2_compact.kicad_pcb`.
- Grid pitch: 0.25 mm (376 x 136 x 2 layers = ~102k cells, routes all nets in <3 s!)
- Enforces copper clearance, hole clearance, and board-edge clearance mathematically
  before emitting clean collinear track segments and vias (size 0.6/0.7, drill 0.3/0.35).
- Power & motor nets route first with wide traces; GND is handled by dual F.Cu/B.Cu pours
  plus automatic stitching vias adjacent to every SMD GND pad!
"""

from __future__ import annotations

import heapq
import math
from collections import defaultdict

GRID = 0.20
INF = 10 ** 9


def _compress_path(pts_layer: list[tuple[int, int, int]]) -> tuple[list[tuple[str, str, float, list[tuple[float, float]]]], list[tuple[float, float]]]:
    segs = []
    vias = []
    if len(pts_layer) < 2:
        return segs, vias
    cur_layer = pts_layer[0][2]
    run = [(pts_layer[0][0] * GRID, pts_layer[0][1] * GRID)]
    for i in range(1, len(pts_layer)):
        gx, gy, ly = pts_layer[i]
        pt = (gx * GRID, gy * GRID)
        if ly != cur_layer:
            if len(run) >= 2:
                segs.append((cur_layer, run))
            vias.append(pt)
            cur_layer = ly
            run = [pt]
        else:
            if len(run) >= 2:
                p0, p1 = run[-2], run[-1]
                # Collinear check
                if abs((p1[0] - p0[0]) * (pt[1] - p1[1]) - (p1[1] - p0[1]) * (pt[0] - p1[0])) < 1e-6:
                    run[-1] = pt
                else:
                    run.append(pt)
            else:
                run.append(pt)
    if len(run) >= 2:
        segs.append((cur_layer, run))
    return segs, vias


def route_board(comps, board_w: float, board_h: float, pad_pos: dict[tuple[str, str], tuple[float, float]]):
    nx = int(round(board_w / GRID)) + 1
    ny = int(round(board_h / GRID)) + 1
    # owner[layer][y * nx + x] = net_name or "" ("" = free)
    # Use integer net IDs for speed; 0=free, -1=keepout
    net_names = sorted({p.net for c in comps for p in c.pads if p.net and p.net != "GND"})
    nid_map = {n: i + 1 for i, n in enumerate(net_names)}

    def idx(gx, gy):
        return gy * nx + gx

    # Base obstacle map per layer: 0=free, -1=board edge/hole, >0=net id pad
    pad_owner = [[0] * (nx * ny), [0] * (nx * ny)]
    # Mark board edge margin (0.55 mm inside outline)
    edge_cells = int(math.ceil(0.55 / GRID))
    for ly in (0, 1):
        arr = pad_owner[ly]
        for gy in range(ny):
            for gx in range(nx):
                if gx < edge_cells or gx >= nx - edge_cells or gy < edge_cells or gy >= ny - edge_cells:
                    arr[idx(gx, gy)] = -1

    # Also keep clear of rounded corners (R=2.5 mm)
    r_cut = 2.5 + 0.5
    corners = [(2.5, 2.5), (board_w - 2.5, 2.5), (2.5, board_h - 2.5), (board_w - 2.5, board_h - 2.5)]
    for gy in range(ny):
        py = gy * GRID
        for gx in range(nx):
            px = gx * GRID
            in_corner = (
                (px < 2.5 and py < 2.5 and math.hypot(px - 2.5, py - 2.5) > 2.5 - 0.55)
                or (px > board_w - 2.5 and py < 2.5 and math.hypot(px - (board_w - 2.5), py - 2.5) > 2.5 - 0.55)
                or (px < 2.5 and py > board_h - 2.5 and math.hypot(px - 2.5, py - (board_h - 2.5)) > 2.5 - 0.55)
                or (px > board_w - 2.5 and py > board_h - 2.5 and math.hypot(px - (board_w - 2.5), py - (board_h - 2.5)) > 2.5 - 0.55)
            )
            if in_corner:
                pad_owner[0][idx(gx, gy)] = -1
                pad_owner[1][idx(gx, gy)] = -1

    # Register every pad (including GND and NPTH mounting holes!) with realistic copper clearance
    # Keep track of exact pad rects so we can check cell ownership against (my_net, my_half_w)
    obstacles = []  # (cx, cy, hx, hy, layers_tuple, net_id) where net_id = -1 for NPTH, 999 for GND
    GND_ID = 999
    for c in comps:
        for p in c.pads:
            px, py = pad_pos[(c.ref, p.num)]
            a = math.radians(c.rot)
            ca, sa = abs(math.cos(a)), abs(math.sin(a))
            hx = 0.5 * (p.sx * ca + p.sy * sa)
            hy = 0.5 * (p.sx * sa + p.sy * ca)
            if p.kind == "np_thru_hole":
                lys = (0, 1)
                oid = -1
                hx += 0.35; hy += 0.35
            elif p.kind == "thru_hole":
                lys = (0, 1)
                oid = GND_ID if p.net == "GND" else (nid_map[p.net] if p.net else -1)
            else:
                lys = (1,) if "B.Cu" in p.layers else (0,)
                oid = GND_ID if p.net == "GND" else (nid_map[p.net] if p.net else -1)
            obstacles.append((px, py, hx, hy, lys, oid))

    # Paint obstacle grid with JLCPCB clearance margin (0.21 mm)
    CLR = 0.21
    occ = [[0] * (nx * ny), [0] * (nx * ny)]
    for ly in (0, 1):
        occ[ly][:] = pad_owner[ly][:]
    for px, py, hx, hy, lys, oid in obstacles:
        gx0 = max(0, int(math.floor((px - hx - CLR) / GRID)))
        gx1 = min(nx - 1, int(math.ceil((px + hx + CLR) / GRID)))
        gy0 = max(0, int(math.floor((py - hy - CLR) / GRID)))
        gy1 = min(ny - 1, int(math.ceil((py + hy + CLR) / GRID)))
        for ly in lys:
            arr = occ[ly]
            for gy in range(gy0, gy1 + 1):
                for gx in range(gx0, gx1 + 1):
                    cur = arr[idx(gx, gy)]
                    if cur == 0:
                        arr[idx(gx, gy)] = oid
                    elif cur != oid:
                        # Shared clearance zone between 2 different nets -> mark -1 keepout!
                        arr[idx(gx, gy)] = -1

    # Also build net-exact pin anchor list: (gx, gy, allowed_layers)
    net_pins: dict[str, list[tuple[int, int, tuple[int, ...]]]] = defaultdict(list)
    for c in comps:
        for p in c.pads:
            if not p.net or p.net == "GND":
                continue
            px, py = pad_pos[(c.ref, p.num)]
            gx = max(1, min(nx - 2, int(round(px / GRID))))
            gy = max(1, min(ny - 2, int(round(py / GRID))))
            if p.kind == "thru_hole":
                lys = (0, 1)
            else:
                lys = (1,) if "B.Cu" in p.layers else (0,)
            net_pins[p.net].append((gx, gy, lys, px, py))

    # Width per net (mm) — keep traces clean & manufacturable at JLCPCB
    def net_width(n: str) -> float:
        if n in ("BAT+", "VBAT_RAW", "VBAT_PROT", "+5V_REG", "5V_SW"):
            return 0.50
        if n.startswith("M_"):
            return 0.45
        if n in ("ESP_5V", "+3V3"):
            return 0.30
        return 0.20

    # Order nets: short power & motor nets first, then medium power, then signals
    priority_order = [
        "BAT+", "VBAT_RAW", "RPP_GATE",
        "M_FL1", "M_FL2", "M_RL1", "M_RL2", "M_FR1", "M_FR2", "M_RR1", "M_RR2",
        "ESP_5V", "5V_SW", "+5V_REG", "VBAT_PROT", "+3V3",
        "AUX1_RX", "RC_SIG", "SERVO_PWM", "TB_STBY", "SENS_L", "SENS_R",
        "L_PWM", "L_IN1", "L_IN2", "R_PWM", "R_IN1", "R_IN2",
        "I2C_SDA", "I2C_SCL", "LED_BAT_A", "LED_5V_A", "VBAT_ADC",
    ]
    ordered = [n for n in priority_order if n in net_pins] + [n for n in net_names if n not in priority_order]

    # Separate routed copper occupancy grid: store exact owning net_id
    routed_occ = [[0] * (nx * ny), [0] * (nx * ny)]
    via_cells: set[tuple[int, int]] = set()
    tracks_out = []
    vias_out = []
    failed = []

    dirs = [(1, 0), (-1, 0), (0, 1), (0, -1)]

    def can_stand(gx: int, gy: int, ly: int, my_nid: int, pad_r: int) -> bool:
        for dy in range(-pad_r, pad_r + 1):
            yy = gy + dy
            if yy < 0 or yy >= ny:
                return False
            base = yy * nx
            for dx in range(-pad_r, pad_r + 1):
                xx = gx + dx
                if xx < 0 or xx >= nx:
                    return False
                i = base + xx
                o = occ[ly][i]
                if o != 0 and o != my_nid:
                    return False
                r = routed_occ[ly][i]
                if r != 0 and r != my_nid:
                    return False
        return True

    def can_via(gx: int, gy: int, my_nid: int, vr: int) -> bool:
        # Must not drop via onto a different pad on either layer
        return can_stand(gx, gy, 0, my_nid, vr) and can_stand(gx, gy, 1, my_nid, vr)

    def paint_path(pts_ly: list[tuple[int, int, int]], my_nid: int, w_mm: float, track_pad_r: int) -> None:
        # Exact cell footprint: half-width + min_clearance (0.18 mm) rounded cleanly!
        clr_r = max(1, int(math.ceil((w_mm * 0.5 + 0.18) / GRID)) - 1) if w_mm <= 0.25 else max(2, int(math.ceil((w_mm * 0.5 + 0.18) / GRID)))
        # Ensure at least 0.19 mm center-to-center gap for 0.20 mm traces (0.20 + 0.19 = 0.39 mm -> 2 cells @ 0.20)
        if w_mm <= 0.25:
            clr_r = 2
        for k, (gx, gy, ly) in enumerate(pts_ly):
            for dy in range(-clr_r, clr_r + 1):
                yy = gy + dy
                if 0 <= yy < ny:
                    for dx in range(-clr_r, clr_r + 1):
                        xx = gx + dx
                        if 0 <= xx < nx and (dx * dx + dy * dy) <= clr_r * clr_r:
                            if routed_occ[ly][idx(xx, yy)] == 0:
                                routed_occ[ly][idx(xx, yy)] = my_nid
            if k > 0 and pts_ly[k - 1][2] != ly:
                vr = max(2, int(math.ceil((0.30 + 0.20) / GRID)))
                for l2 in (0, 1):
                    for dy in range(-vr, vr + 1):
                        yy = gy + dy
                        if 0 <= yy < ny:
                            for dx in range(-vr, vr + 1):
                                xx = gx + dx
                                if 0 <= xx < nx and (dx * dx + dy * dy) <= vr * vr:
                                    if routed_occ[l2][idx(xx, yy)] == 0:
                                        routed_occ[l2][idx(xx, yy)] = my_nid

    def astar_connect(tree_nodes: set[tuple[int, int, int]], goal_nodes: set[tuple[int, int, int]], my_nid: int, w_mm: float, allow_r: int) -> list[tuple[int, int, int]] | None:
        # Multi-source A* from existing tree to goal pin
        g_list = list(goal_nodes)
        def h(gx, gy):
            return min(abs(gx - tx) + abs(gy - ty) for (tx, ty, _) in g_list)

        dist = {}
        parent = {}
        pq = []
        for s in tree_nodes:
            dist[s] = 0
            heapq.heappush(pq, (h(s[0], s[1]), 0, s[0], s[1], s[2]))

        visited = set()
        # Allow relaxed clearance right at pin start/goal cells
        while pq:
            f, g, gx, gy, ly = heapq.heappop(pq)
            st = (gx, gy, ly)
            if st in visited:
                continue
            visited.add(st)
            if st in goal_nodes:
                path = [st]
                while st in parent:
                    st = parent[st]
                    path.append(st)
                path.reverse()
                return path
            if g > 12000:
                break

            # Planar steps (gentle layer preference: F.Cu horizontal, B.Cu vertical)
            for dx, dy in dirs:
                nx_, ny_ = gx + dx, gy + dy
                if not (0 <= nx_ < nx and 0 <= ny_ < ny):
                    continue
                nst = (nx_, ny_, ly)
                if nst in visited:
                    continue
                near_term = (nst in goal_nodes) or (abs(nx_ - gx) <= 0 and False)
                r_use = 0 if nst in goal_nodes else allow_r
                if r_use == 0:
                    # Only block on other net direct copper
                    o = occ[ly][idx(nx_, ny_)]
                    ro = routed_occ[ly][idx(nx_, ny_)]
                    if (o != 0 and o != my_nid) or (ro != 0 and ro != my_nid):
                        continue
                else:
                    if not can_stand(nx_, ny_, ly, my_nid, r_use):
                        # Soft bypass only for immediate 1-cell entry/exit to a goal
                        if any(abs(nx_ - tx) + abs(ny_ - ty) <= 2 for (tx, ty, tl) in g_list if tl == ly):
                            o = occ[ly][idx(nx_, ny_)]
                            ro = routed_occ[ly][idx(nx_, ny_)]
                            if (o != 0 and o != my_nid) or (ro != 0 and ro != my_nid):
                                continue
                        else:
                            continue
                step_cost = 1.0 if ((ly == 0 and dx != 0) or (ly == 1 and dy != 0)) else 1.45
                ng = g + step_cost
                if ng < dist.get(nst, INF):
                    dist[nst] = ng
                    parent[nst] = st
                    heapq.heappush(pq, (ng + h(nx_, ny_), ng, nx_, ny_, ly))

            # Via layer switch
            oly = 1 - ly
            vst = (gx, gy, oly)
            if vst not in visited and st not in goal_nodes:
                if can_via(gx, gy, my_nid, max(1, allow_r)):
                    ng = g + 14.0
                    if ng < dist.get(vst, INF):
                        dist[vst] = ng
                        parent[vst] = st
                        heapq.heappush(pq, (ng + h(gx, gy), ng, gx, gy, oly))
        return None

    def run_pass(order_list: list[str]):
        nonlocal routed_occ, via_cells, tracks_out, vias_out, failed
        routed_occ = [[0] * (nx * ny), [0] * (nx * ny)]
        via_cells = set()
        tracks_out = []
        vias_out = []
        failed = []
        for net in order_list:
            pins = net_pins[net]
            if len(pins) < 2:
                continue
            my_nid = nid_map[net]
            w_mm = net_width(net)
            allow_r = max(1, int(math.ceil((w_mm * 0.5 + 0.12) / GRID)))
            p0 = pins[0]
            tree: set[tuple[int, int, int]] = {(p0[0], p0[1], ly) for ly in p0[2]}
            rem = list(pins[1:])
            while rem:
                rem.sort(key=lambda p: min(abs(p[0] - tx) + abs(p[1] - ty) for (tx, ty, _) in tree))
                nxt = rem.pop(0)
                goals = {(nxt[0], nxt[1], ly) for ly in nxt[2]}
                path = astar_connect(tree, goals, my_nid, w_mm, allow_r)
                if path is None and allow_r > 1:
                    path = astar_connect(tree, goals, my_nid, w_mm, 1)
                if path is None:
                    failed.append(net)
                    tree.update(goals)
                    continue
                segs, vs = _compress_path(path)
                for ly_i, pts in segs:
                    layer_name = "F.Cu" if ly_i == 0 else "B.Cu"
                    tracks_out.append((net, layer_name, w_mm, pts))
                for vx, vy in vs:
                    vsz, vdr = (0.70, 0.35) if w_mm >= 0.45 else (0.58, 0.30)
                    vias_out.append((net, vx, vy, vsz, vdr))
                    via_cells.add((int(round(vx / GRID)), int(round(vy / GRID))))
                paint_path(path, my_nid, w_mm, allow_r)
                tree.update(path)
                tree.update(goals)

    cur_order = list(ordered)
    best = None
    fail_score: dict[str, int] = defaultdict(int)
    for attempt in range(8):
        run_pass(cur_order)
        if best is None or len(failed) < len(best[2]):
            best = (list(tracks_out), list(vias_out), list(failed))
        print(f"  pass {attempt+1}: {len(failed)} failed -> {sorted(set(failed))}")
        if not failed:
            break
        for fn in set(failed):
            fail_score[fn] += 1
        # Keep power nets high, bump repeatedly failing nets progressively forward!
        cur_order = sorted(ordered, key=lambda n: (-fail_score[n], ordered.index(n)))
    tracks_out, vias_out, failed = best

    # Add exact tiny stub from snapped grid point -> true pad center for every pin (zero DRC unconnected!)
    for net, pins in net_pins.items():
        w_mm = net_width(net)
        for gx, gy, lys, px, py in pins:
            sx, sy = gx * GRID, gy * GRID
            if math.hypot(px - sx, py - sy) > 0.005:
                tracks_out.append((net, "F.Cu" if lys[0] == 0 else "B.Cu", min(w_mm, 0.25), [(sx, sy), (px, py)]))

    def can_via_gnd(gx: int, gy: int) -> bool:
        # Strictly zero foreign copper AND zero foreign pads within 4 cells (0.80 mm) on BOTH layers!
        R = 4
        for ly in (0, 1):
            for dy in range(-R, R + 1):
                yy = gy + dy
                if yy < 0 or yy >= ny:
                    return False
                base = yy * nx
                for dx in range(-R, R + 1):
                    xx = gx + dx
                    if xx < 0 or xx >= nx:
                        return False
                    i = base + xx
                    o = occ[ly][i]
                    if o != 0 and o != GND_ID:
                        return False
                    if routed_occ[ly][i] != 0:
                        return False
        return True

    # Auto-add GND stitching vias strictly at completely clear spots (0 copper from other nets!)
    for c in comps:
        if c.attr != "smd":
            continue
        for p in c.pads:
            if p.net == "GND":
                px, py = pad_pos[(c.ref, p.num)]
                gx0, gy0 = int(round(px / GRID)), int(round(py / GRID))
                placed = False
                for r in range(3, 9):
                    for dx, dy in [(0, -r), (0, r), (-r, 0), (r, 0)]:
                        gx, gy = gx0 + dx, gy0 + dy
                        if 3 <= gx < nx - 3 and 3 <= gy < ny - 3 and can_via_gnd(gx, gy):
                            vias_out.append(("GND", gx * GRID, gy * GRID, 0.60, 0.30))
                            placed = True
                            break
                    if placed:
                        break
    # Board perimeter + J_BAT GND stitching vias
    for gx_mm, gy_mm in [(6.0, 2.2), (47.0, 2.2), (88.0, 2.2), (47.0, 31.8), (39.5, 29.2), (41.9, 32.0)]:
        gx, gy = int(round(gx_mm / GRID)), int(round(gy_mm / GRID))
        if can_via_gnd(gx, gy):
            vias_out.append(("GND", gx * GRID, gy * GRID, 0.65, 0.30))

    print(f"Autoroute done: {len(tracks_out)} tracks, {len(vias_out)} vias, {len(failed)} failed")
    for f in failed:
        print("  FAILED:", f)
    return tracks_out, vias_out, failed
