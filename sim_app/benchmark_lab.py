#!/usr/bin/env python3
"""
Headless repeatable Lab Testbench CLI for Mini-Sumo 3D Lab (MuJoCo 4.2.0).
Runs ALL 3 robots (V1 4WD, V2 2WD, Mark 8.4) across ALL 6 tire compounds with zero AI randomness:
  1. Static Load-Cell Push Force Test (`bench_push`, 1.2 s) -> steady & peak Newtons, I_BAT, Vprot, Slip%
  2. Straight Launch Acceleration Test (`bench_accel`, 0.5 s & 1.0 s) -> distance (mm), peak speed, pitch
  3. Mark 8.4 Wing Deployment Obstruction Test (`bench_wings`, 0.6 s) -> wing angle & MG90S torque
Exports `bench_results.csv` and `REPORTE_BANCO_PRUEBAS.md`.
"""

from __future__ import annotations

import csv
import sys
from pathlib import Path

APP_DIR = Path(__file__).resolve().parent
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

import server


def run_benchmark() -> None:
    eng = server.SumoSimEngine()
    rows = []

    for arch in ("v1", "v2", "mark84"):
        for comp in ("pla_smooth", "tpu_95a", "rubber_oring", "silicone_30a", "silicone_20a", "silicone_15a"):
            # Test 1: Static Load-Cell Push (1.2 s)
            eng.mode = "bench_push"
            eng.cfg1 = server.make_cfg_for_archetype(arch)
            eng.cfg1.compound = comp
            eng.cfg2 = server.make_cfg_for_archetype("v2")
            eng.wings_open = True
            eng.rebuild(reset_score=True)
            push_samples = []
            for k in range(48):  # 48 * 0.025 = 1.2 s
                st = eng.step_frame(0.025)
                if k >= 20:
                    push_samples.append(st["push_force_n"])
            push_steady = sum(push_samples) / max(len(push_samples), 1)
            push_peak = st["push_peak_n"]
            t1 = st["p1"]["tel"]

            # Test 2: Straight Launch Acceleration (0.5 s & 1.0 s)
            eng.mode = "bench_accel"
            eng.rebuild(reset_score=True)
            d_05 = 0.0
            max_pitch = 0.0
            max_ibat = 0.0
            for k in range(40):  # 1.0 s
                st_a = eng.step_frame(0.025)
                max_pitch = max(max_pitch, abs(st_a["pitch_deg"]))
                max_ibat = max(max_ibat, st_a["p1"]["tel"]["i_bat"])
                if k == 19:
                    d_05 = st_a["dist_mm"]
            d_10 = st_a["dist_mm"]

            rows.append({
                "robot": server.ROBOT_SPECS[arch]["short"],
                "arch": arch,
                "compound": comp,
                "mu": server.TIRE_COMPOUNDS[comp]["mu"],
                "mass_g": round(eng.cfg1.total_mass_g(), 1),
                "push_steady_N": round(push_steady, 2),
                "push_peak_N": round(push_peak, 2),
                "push_slip_pct": t1["slip_pct"],
                "push_ibat_A": t1["i_bat"],
                "push_vprot_V": t1["v_prot"],
                "accel_05s_mm": round(d_05, 1),
                "accel_10s_mm": round(d_10, 1),
                "accel_peak_ibat_A": round(max_ibat, 2),
                "max_pitch_deg": round(max_pitch, 1),
            })
            print(f"{arch:6s} | {comp:12s} | μ={server.TIRE_COMPOUNDS[comp]['mu']:.2f} | push={push_steady:5.2f}N (pk {push_peak:5.2f}N) | 0.5s={d_05:5.1f}mm | Ipk={max_ibat:4.2f}A")

    # Test 3: Mark 8.4 Wing deployment (free vs blocked by right obstacle)
    wing_notes = []
    for lbl, mode_w in [("Libre (sin obstáculo)", "solo_p1"), ("Bloqueada (obstáculo derecho)", "bench_wings")]:
        eng.mode = mode_w
        eng.cfg1 = server.make_cfg_for_archetype("mark84")
        eng.wings_open = True
        eng.rebuild(reset_score=True)
        max_tau = 0.0
        max_lat_mm = 0.0
        for _ in range(24):  # 0.6 s
            sw = eng.step_frame(0.025)
            max_tau = max(max_tau, sw["p1"]["tel"]["wing_tau_kgcm"])
            max_lat_mm = max(max_lat_mm, abs(sw["p1"]["pos"][1]) * 1000.0)
        wing_notes.append(f"- **{lbl}**: ángulo final = `{sw['p1']['tel']['wing_deg']}°`, desplazamiento lateral por reacción sólida = **`{max_lat_mm:.1f} mm`**, torque servo pico = `{max_tau:.2f} kg·cm` (`ncon={sw['ncon']}`)")

    csv_path = APP_DIR / "bench_results.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    md = [
        "# Reporte de Banco de Pruebas — Mini-Sumo 3D Lab (MuJoCo 4.2.0)",
        "",
        "Ensayos repetibles **sin IA aleatoria** usando mallas convexas STL reales de los 3 CAD (`V1`: 17 hulls, `V2`: 15 hulls, `Mark 8.4`: 14 hulls + 2 alas articuladas con servo MG90S `1.8 kg·cm`).",
        "",
        "> Nota de modelo: motor/batería/puente H usan ODE acoplada a 1 kHz (no SPICE con parásitos). Calibra `μ`, masa en báscula, `R_a` y `R_int` en el panel del simulador con tus mediciones reales.",
        "",
        "## 1. Empuje estático (celda de carga virtual) y arranque 0–1.0 s",
        "",
        "| Robot | Compuesto | μ | Masa (g) | Empuje sostenido (N) | Pico (N) | Slip (%) | I_BAT (A) | VPROT (V) | 0.5 s (mm) | 1.0 s (mm) | Pitch máx (°) |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for r in rows:
        md.append(
            f"| {r['robot']} | {r['compound']} | {r['mu']:.2f} | {r['mass_g']:.1f} | **{r['push_steady_N']:.2f}** | {r['push_peak_N']:.2f} | {r['push_slip_pct']:.0f} | {r['push_ibat_A']:.2f} | {r['push_vprot_V']:.2f} | {r['accel_05s_mm']:.1f} | {r['accel_10s_mm']:.1f} | {r['max_pitch_deg']:.1f} |"
        )
    md += ["", "## 2. Despliegue físico de alas Mark 8.4 (MG90S real 0.177 N·m)", ""] + wing_notes
    (APP_DIR / "REPORTE_BANCO_PRUEBAS.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"Saved {csv_path.name} and REPORTE_BANCO_PRUEBAS.md ({len(rows)} runs).")


if __name__ == "__main__":
    run_benchmark()
