# Mini-Sumo 3D Lab v3.0 — Simulador Interactivo, Banco de Pruebas & Calibración

Software 100% local y offline que combina:
- **3 robots con mallas convexas STL reales en MuJoCo 4.2.0**:
  - **V1 4WD**: `v1_body.glb` + **17 hulls convexos STL** (`assets/v1_col/`).
  - **V2 2WD Inclinado**: `v2_body.glb` + **15 hulls convexos STL** (`assets/v2_col/`).
  - **Mark 8.4 (SolidWorks 2025)**: `mark84_body.glb`, `mark84_wing_r.glb`, `mark84_wing_l.glb` + **14 hulls convexos STL** (`assets/mark84_col/`), rotación propia derecha (`det = +1.0`), **alas laterales articuladas sobre el eje `X`** (`15.82, -20.85 / +21.15, 20.40 mm`), acople de engranes `<equality>` (`θ_L = -θ_R`) y servo **MG90S real (`0.177 N·m` = `1.8 kg·cm`)**.
- **Física 3D real en MuJoCo 4.2.0** sobre Dohyo oficial Ø770 mm con prioridad real de fricción por compuesto (`dohyo_ring` `priority="0"`, llantas `priority="1"`).
- **Modelo eléctrico y térmico ODE acoplado a 1 kHz** (no SPICE): `VBAT_PROT`, `ESP_5V`, `I_BAT`, `I/canal TB6612FNG`, potencia `W`, torque `kg·cm`, `Slip %`, `RPM`, `T° TB6612FNG`, `T° AO3401A` y alarmas en vivo.

## Cómo abrirlo
1. Haz doble clic en [`INICIAR_SIMULADOR.bat`](INICIAR_SIMULADOR.bat).
   - En una PC nueva con Python 3.10+, crea `.venv` e instala `requirements.txt` (`mujoco`, `websockets`, `numpy`) automáticamente en el primer arranque.
2. Abre **`http://127.0.0.1:8765/?v=8`**.

## Modos disponibles
- **Combate**: `Autónomo (IA vs IA)`, manual **J1/J2** (`WASD`), **2 Jugadores** (`WASD` vs `Flechas`), `Prueba Libre J1`.
- **Banco de Pruebas (sin IA aleatoria)**:
  - **`Banco: Empuje Estático (N)`**: celda de carga virtual rígida (`mj_contactForce`) con lectura en **Newtons** sostenidos y pico.
  - **`Banco: Arranque 0–1 s`**: distancia (`mm`), velocidad pico, `pitch (°)` y corriente de arranque (`A`).
  - **`Banco: Despliegue Alas`**: obstáculo lateral derecho para validar el tope de torque real del MG90S.
- **Atajos**: **`Space`** despliega/pliega alas de Mark 8.4; **`CSV`** descarga `sumo_telemetria_mujoco.csv`.
- **Calibración Real de Banco**: sección desplegable en el panel izquierdo para sobrescribir `μ` medido, escala de masa en báscula, `R_a` del motor (`Ω`) y `R_int` de la LiPo (`Ω`), con descarga JSON de perfil.

## Benchmark automático por línea de comandos
```bash
python benchmark_lab.py
```
Genera `bench_results.csv` y `REPORTE_BANCO_PRUEBAS.md` probando los **3 robots × 6 compuestos** (18 corridas) más despliegue libre vs bloqueado de alas Mark 8.4.
