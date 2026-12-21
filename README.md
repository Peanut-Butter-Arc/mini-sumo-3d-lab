# Mini-Sumo 3D Lab — Hardware, CAD, Firmware & Simulador MuJoCo 4.2.0

Ecosistema completo para diseñar, fabricar, programar y validar robots **Mini-Sumo de competencia (`≤ 100 × 100 mm`, `≤ 500 g`)**:

- **PCB 2 capas lista para JLCPCB / EasyEDA** (`pcb/`) con protección **AO3401A**, doble **TB6612FNG**, **ESP32-C3 SuperMini**, `C_BULK1` y huellas duales (**MP1584EN / LM2596**), `0` errores DRC y renders 3D en **KiCad 10** (`pcb/kicad_renders/`).
- **Modelos 3D paramétricos Build123d** (`cad/`, `cad_v2_2wd/`, `cad_llantas_silicon/`):
  - **V1 (4WD)**: **17 mallas convexas STL** reales (`500 g`).
  - **V2 (2WD Inclinado 22°)**: **15 mallas convexas STL** reales (`496 g`).
  - **Moldes de 3 piezas** para llantas de silicón Shore 15A/20A/30A.
- **Mark 8.4 (SolidWorks 2025)** (`sim_app/assets/mark84_*`): rotación propia derecha (`det = +1.0`), **14 mallas convexas STL**, **2 alas laterales articuladas** sobre eje **`X`** (`15.82, -20.85 / +21.15, 20.40 mm`), engranes acoplados (`θ_L = -θ_R`) y servo **MG90S real (`1.8 kg·cm`)** (`457 g`).
- **Simulador interactivo offline (`sim_app/`, v3.1.0)**:
  - **Controles de Xbox reales (USB / Bluetooth)** vía `Gamepad API`: hasta **2 controles simultáneos**, modos **Arcade / Tank**, zona muerta ajustable, indicador visual de stick, **vibración háptica (rumble)** en choques y atajos (`A` Alas, `B` E-STOP, `X` Inversión, `Y` Round, `LB/RB` Arcade/Tank, `Start` Pausa).
  - **Hardware Local (ESP32-C3 real)** vía **`hardware_bridge.py`**: conecta tu robot físico por **USB Serial (`115200 baud`, `pyserial`)** o **Wi-Fi AP (`http://192.168.4.1`, sin dependencias extra)**, envía tus comandos de **Xbox / WASD** en vivo (`20 Hz`), lee telemetría real (`VBAT`, `L/R`, sensores de piso) e incluye **`E-STOP`** (`Esc` / Xbox `B`).
  - **Banco de Pruebas repetible** (Celda de Carga virtual en N, Arranque 0–1 s, Despliegue Alas), **Calibración Real de Banco** y exportación **CSV**.
- **Firmware ESP32-C3 SuperMini (`firmware/sumo_esp32_c3/`)**: rampa suave `180 ms`, deadtime `40 ms`, monitor LiPo 2S, Wi-Fi AP (`http://192.168.4.1`), USB-C Serial y máquina autónoma.

## Descarga rápida (Windows 10/11)

1. Ve a **Releases** y descarga **`Mini-Sumo-3D-Lab-v3.1.0-win64.zip`**.
2. Descomprímelo en cualquier carpeta.
3. Haz doble clic en **`INICIAR_SIMULADOR.bat`** — en el primer inicio crea `.venv`, instala `mujoco`, `websockets`, `numpy` y `pyserial` automáticamente y abre **`http://127.0.0.1:8765/?v=9`**.

> Requiere **Python 3.10+** instalado en Windows (con *"Add python.exe to PATH"*). Three.js va empaquetado offline en `vendor/`.

## Nota de transparencia de ingeniería
- Motor mecánico: **MuJoCo 4.2.0** con mallas convexas STL reales de los 3 robots.
- Subsistema eléctrico/térmico: **ODE acoplada a 1 kHz** (no SPICE con parásitos de MOSFET/PCB).
- En **Mark 8.4**, 3 referencias externas ausentes (`DC_CoreMotor_Jsumo`, `MG90S`, `Tornillo_M3_12mm`) se estiman en `108 g` calibrables desde el panel **Calibración Real de Banco**.
