# Mini-Sumo 3D Lab v3.1.0 — Xbox, Hardware Local, Banco de Pruebas & MuJoCo 4.2.0

Software 100% local y offline que une:
- **3 robots con mallas convexas STL reales en MuJoCo 4.2.0**:
  - **V1 4WD**: `v1_body.glb` + **17 hulls convexos STL** (`500 g`).
  - **V2 2WD Inclinado**: `v2_body.glb` + **15 hulls convexos STL** (`496 g`).
  - **Mark 8.4 (SolidWorks 2025)**: `mark84_body.glb`, `mark84_wing_r.glb`, `mark84_wing_l.glb` + **14 hulls convexos STL** (`457 g`), rotación propia (`det = +1.0`), alas laterales sobre eje **`X`**, engranes acoplados (`θ_L = -θ_R`) y servo **MG90S real (`1.8 kg·cm`)**.
- **Controles de Xbox reales (USB / Bluetooth)** sin instalar drivers:
  - Soporta **2 controles Xbox simultáneos** (`J1` y `J2` en modo `2 Jugadores`).
  - Alterna **Arcade / Tank** (`LB/RB` o botón), ajusta zona muerta (`DZ`) y siente **vibración háptica (rumble)** en impactos y `E-STOP`.
  - Botones: **`A`** Alas Mark 8.4 · **`B`** `E-STOP` · **`X`** Choque Inversión · **`Y`** Nuevo Round · **`Start`** Pausa · **`LT/RT`** Reversa/Avance.
- **Hardware Local (`hardware_bridge.py`) — controla tu robot real ESP32-C3**:
  - Compatible directamente con `firmware/sumo_esp32_c3/sumo_esp32_c3.ino` (sin reflashear):
    - **Wi-Fi AP** (`http://192.168.4.1`, cero dependencias extra).
    - **USB-C Serial** (`115200 baud`, usa `pyserial`; se instala automáticamente con `INICIAR_SIMULADOR.bat`).
  - Envía los comandos de **Xbox / WASD** a `20 Hz` (por debajo del watchdog de `600 ms` del firmware), lee telemetría real (`VBAT`, `L/R`, sensores de piso) y ofrece paro de emergencia **`E-STOP`** (`Esc` o Xbox `B`).
- **Banco de Pruebas repetible** (`Empuje Estático N`, `Arranque 0–1 s`, `Despliegue Alas`), **Calibración Real de Banco** y exportación **`CSV`**.

## Cómo abrirlo
1. Haz doble clic en [`INICIAR_SIMULADOR.bat`](INICIAR_SIMULADOR.bat).
2. Se abre **`http://127.0.0.1:8765/?v=9`**.
3. Para usar tu control de Xbox, conéctalo por USB o Bluetooth y **presiona cualquier botón** con la ventana del navegador activa.

## Benchmark automático CLI
```bash
python benchmark_lab.py
```
Genera `bench_results.csv` y `REPORTE_BANCO_PRUEBAS.md` (18 corridas + despliegue de alas Mark 8.4).
