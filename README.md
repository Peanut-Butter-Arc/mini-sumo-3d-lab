# Mini-Sumo 3D Lab — Hardware, CAD, Firmware & Simulador MuJoCo 4.2.0

Ecosistema completo para diseñar, fabricar, programar y validar robots **Mini-Sumo de competencia (`≤ 100 × 100 mm`, `≤ 500 g`)**:

- **Instalador Windows nativo (`Mini-Sumo-3D-Lab-Setup-v3.5.0.exe`)**: **NO requiere Python**, **NO ejecuta `pip`**, cero ventanas `.bat` bloqueadas. Instala en `%LOCALAPPDATA%\Programs\MiniSumo3DLab` (sin pedir Administrador), crea accesos directos en **Escritorio / Menú Inicio**, incluye desinstalador, abre puertos aislados si hay una versión anterior ejecutándose, muestra tu **CPU/GPU/RAM** y usa GPU dedicada (`--force-high-performance-gpu`, `powerPreference: "high-performance"`).
- **Controles de Xbox reales (USB o Bluetooth)** vía `Gamepad API`: hasta **2 controles simultáneos**, modos **Arcade / Tank**, zona muerta ajustable, vibración háptica (rumble) y atajos (`A` Alas, `B` E-STOP, `X` Inversión, `Y` Round, `Start` Pausa).
- **Hardware Local (ESP32-C3 real)** vía `hardware_bridge.py`: **`pyserial` ya embebido** en el Setup para **USB-C Serial (`115200 baud`)** + **Wi-Fi AP (`http://192.168.4.1`)**, telemetría real (`VBAT`, `L/R %`, piso) y botón **`E-STOP`** (`Esc` / Xbox `B`).
- **Actualización `v3.5.0` — `V3 Arriba · DELTA` (Robótica Anáhuac Querétaro Stealth Edition)**:
  - Nuevo **blindaje sigiloso imprimible en 3D** (`cad_v3_2wd_brazos_arriba/build_delta_edition.py`, **`0` interferencias B-Rep**, `97.0 × 99.66 × 83.0 mm` cerrado): cúpula negro obsidiana faceteada que cubre `PCB V2`, `ESP32-C3`, `TB6612`, `JBAT`, `LiPo` y `MG90S`, branquias laterales, aletas de tiburón y colmillos naranja `#F95F00`, **brazos cortos obsidiana/naranja con guadañas de titanio (`-11 mm`, `-5.5 mm` atrás, `24.0 g`)** y **placa superior UV con el logo oficial `DELTA · Robótica Anáhuac Querétaro`** (textura `1024×1024` embebida en el GLB).
  - Mantiene **`498.0 g` reales exactos** en MuJoCo (`body=410.0 g + wings=24.0 g + wheels=64.0 g`, `52 g` frente + `36 g` atrás, `wt% = 64.0%`, `push = 15.41 / 10.09 N`). En duelos ida y vuelta (`P1`/`P2` invertidos, alas abiertas): **barre `2–0` a `Mark 8.4` (`2.55 / 2.67 s`)** y **`2–0` a `V3 Limpio` (`1.75 s`)**, empata `0–0–2` con `V3 Garras`; `V1` (`1.80 s`), `V2` (`2.07 s`) y `V3 Alas` (`5.23–5.98 s`) le ganan por el ligero aumento de CoM (`Z = 17.0 → 19.5 mm`) que introduce la coraza alta.
- **Peso real exacto (`498.0 g` en MuJoCo) y 7 robots con mallas convexas STL reales**:
  - **V1 (4WD, PCB V1, TT 1:48)**: `18 hulls`, `Ø32 × 16.0 mm` (`100.0 mm`, `498.0 g`, `58 g` acero frontal).
  - **V2 (2WD Inclinado 22°, PCB V1, TT 1:48)**: `16 hulls`, `Ø32 × 17.5 mm` (`100.0 mm`, `498.0 g`, `65 g` acero frontal).
  - **Mark 8.4 (SolidWorks 2025 — SIN MODIFICAR)**: rotación propia derecha (`det = +1.0`), **14 hulls convexos STL**, **2 alas laterales articuladas** sobre eje **`X`**, servo **MG90S real (`1.8 kg·cm`)** y `2× JSumo Core` (`457.0 g`).
  - **V3 2WD Limpio (`pcb_v2` `94×36 mm`, TT 1:48)**: cuña `20°` (`100.0 mm`, `498.0 g`, `72 g` acero frontal, filo `0.00 mm`).
  - **V3 2WD Alas (`pcb_v2` + `1× MG90S`, TT 1:48)**: 4 engranajes eje `Z`, `34.3 g` alas (`100.0 mm`, `498.0 g`, `28 g` frente + `38 g` atrás).
  - **V3 Arriba · DELTA (`pcb_v2` + `1× MG90S`, TT 1:48)**: coraza stealth Anáhuac Qro, `24.0 g` guadañas (`498.0 g`, `52 g` frente + `36 g` atrás, **`J1` por defecto**).
  - **V3 4WD Garras Largas (`pcb_v2` + `1× MG90S`, TT 1:48)**: 4 engranajes eje `Z`, garras `12.5 g` (`100.0 mm`, `498.0 g`, `56 g` acero frontal).
- **PCB V1 (`pcb/`, `86×74 mm`)** y **PCB V2 Compact doble cara (`pcb_v2/`, `94×36 mm`, `-46.8%` área, sin `LM2596` azul, bahía `MP1584EN`/`Mini-360`, 28 SMDs Basic en `Bottom`, DRC `0` errores)**, **moldes de silicón (`cad_llantas_silicon/`)**, **firmware ESP32-C3 (`firmware/`)**, **Banco de Pruebas repetible (`N`, arranque `0–1 s`, alas)**, **Calibración Real de Banco** y exportación **CSV**.

## Instalación rápida (Windows 10/11)

1. Ve a **Releases** y descarga **`Mini-Sumo-3D-Lab-Setup-v3.5.0.exe`**.
2. Ejecútalo (no requiere Python ni Administrador) y pulsa **Instalar**.
3. Abre **Mini-Sumo 3D Lab** desde tu Escritorio o Menú Inicio.
   - *(Tip para laptops con doble GPU — ej. AMD Radeon + NVIDIA RTX: en **Configuración de Windows → Sistema → Pantalla → Gráficos**, agrega `MiniSumo3DLab.exe` / `msedge.exe` en **Alto rendimiento** para forzar la GPU dedicada.)*

## Cómo compilar el Setup desde el código fuente
```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File sim_app\packaging\build_release_setup.ps1
```

## Nota de transparencia de ingeniería
- Motor mecánico: **MuJoCo 4.2.0** con mallas convexas STL reales de los 7 robots.
- Subsistema eléctrico/térmico: **ODE acoplada a 1 kHz** (no SPICE con parásitos).
- En **Mark 8.4**, 3 referencias externas ausentes (`DC_CoreMotor_Jsumo`, `MG90S`, `Tornillo_M3_12mm`) se estiman en `108 g` calibrables desde el panel **Calibración Real de Banco**.
