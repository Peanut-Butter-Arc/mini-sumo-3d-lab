# Mini-Sumo 3D Lab — Hardware, CAD, Firmware & Simulador MuJoCo 4.2.0

Ecosistema completo para diseñar, fabricar, programar y validar robots **Mini-Sumo de competencia (`≤ 100 × 100 mm`, `≤ 500 g`)**:

- **PCB 2 capas lista para JLCPCB / EasyEDA** (`pcb/`) con protección de polaridad inversa **AO3401A**, doble **TB6612FNG** por headers, **ESP32-C3 SuperMini**, `C_BULK1` y huellas duales para regulador buck (**MP1584EN / LM2596**), `0` errores DRC y renders 3D fotorrealistas en **KiCad 10** (`pcb/kicad_renders/`).
- **Modelos 3D paramétricos Build123d** (`cad/`, `cad_v2_2wd/`, `cad_llantas_silicon/`):
  - **V1 (4WD)**: 4× motores TT amarillos, PCB armada, cuchilla de acero y **17 mallas convexas STL** de colisión.
  - **V2 (2WD Inclinado 22°)**: chasis cuña de CoM bajo, 2 canales TB6612 en paralelo y **15 mallas convexas STL**.
  - **Moldes de 3 piezas** para colar llantas de silicón Shore 15A/20A/30A.
- **Mark 8.4 (SolidWorks 2025)** (`sim_app/assets/mark84_*`): importado con rotación propia derecha (`det = +1.0`, sin espejo), **14 mallas convexas STL**, **2 alas laterales articuladas** sobre sus ejes reales **`X`** (`15.82, -20.85 / +21.15, 20.40 mm`), tren de engranes acoplado (`θ_L = -θ_R`) y servo **MG90S real (`1.8 kg·cm`)**.
- **Simulador interactivo offline (`sim_app/`)**: **MuJoCo 4.2.0** + modelo eléctrico/térmico ODE acoplado a `1 kHz` + **Three.js v0.170.0** offline, selector visual de personajes, personalizador de llantas/hardware, **Banco de Pruebas repetible** (Celda de Carga virtual en N, Arranque 0–1 s y Despliegue de Alas), **Calibración real de banco** y exportación **CSV**.
- **Firmware ESP32-C3 SuperMini (`firmware/sumo_esp32_c3/`)**: rampa suave `180 ms`, deadtime `40 ms`, monitor ADC LiPo 2S, control Wi-Fi AP (`http://192.168.4.1`), USB-C Serial y máquina autónoma.

## Descarga rápida (Windows 10/11)

1. Ve a **Releases** y descarga **`Mini-Sumo-3D-Lab-v3.0.0-win64.zip`** (~3 MB).
2. Descomprímelo en cualquier carpeta.
3. Haz doble clic en **`INICIAR_SIMULADOR.bat`** — en el primer inicio crea `.venv`, instala `mujoco`, `websockets` y `numpy` automáticamente y abre **`http://127.0.0.1:8765/?v=8`**.

> Requiere **Python 3.10+** instalado en Windows (con *"Add python.exe to PATH"*). No necesita conexión a internet después de la primera instalación (Three.js va empaquetado localmente en `vendor/`).

## Estructura del repositorio

| Carpeta | Contenido |
|---|---|
| `pcb/` | Proyecto KiCad 10, Gerbers/BOM/CPL, modelos STEP y renders en `kicad_renders/` |
| `cad/` | Mini-Sumo **V1 4WD** (Build123d + STEP/STL) |
| `cad_v2_2wd/` | Mini-Sumo **V2 2WD Inclinado 22°** (Build123d + STEP/STL) |
| `cad_common/` | Hardware 3D compartido (PCB poblada, cuchilla de acero) |
| `cad_llantas_silicon/` | Moldes de 3 piezas para llantas de silicón |
| `firmware/sumo_esp32_c3/` | Código Arduino / PlatformIO para ESP32-C3 SuperMini |
| `sim/` | Simulación de combate y análisis de fallos (`REPORTE_SIMULACION_Y_FALLOS.md`) |
| `sim_app/` | Simulador interactivo 3D, exportadores de mallas convexas, `benchmark_lab.py` y `REPORTE_BANCO_PRUEBAS.md` |

## Nota de transparencia de ingeniería
- El motor mecánico es **MuJoCo 4.2.0** con mallas convexas STL reales extraídas de los B-Rep de los 3 robots (`V1`, `V2`, `Mark 8.4`).
- El subsistema eléctrico/térmico (LiPo 2S, AO3401A, buck, `C_BULK1`, TB6612FNG, motores) es una **ODE acoplada a 1 kHz** (no SPICE con parásitos de MOSFET/PCB).
- En **Mark 8.4**, 3 referencias externas ausentes (`DC_CoreMotor_Jsumo`, `MG90S`, `Tornillo_M3_12mm`) se representan como `108 g` estimados; puedes calibrar masa real en báscula, `μ` real del Dohyo, `R_a` y `R_int` desde el panel **Calibración Real de Banco**.
