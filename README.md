# Mini-Sumo 3D Lab — Hardware, CAD, Firmware & Simulador MuJoCo 4.2.0

Ecosistema completo para diseñar, fabricar, programar y validar robots **Mini-Sumo de competencia (`≤ 100 × 100 mm`, `≤ 500 g`)**:

- **Instalador Windows nativo (`Mini-Sumo-3D-Lab-Setup-v3.6.0.exe`)**: **NO requiere Python**, **NO ejecuta `pip`**, cero ventanas `.bat` bloqueadas. Instala en `%LOCALAPPDATA%\Programs\MiniSumo3DLab` (sin pedir Administrador), crea accesos directos en **Escritorio / Menú Inicio**, incluye desinstalador, abre puertos aislados si hay una versión anterior ejecutándose, muestra tu **CPU/GPU/RAM** y usa GPU dedicada (`--force-high-performance-gpu`, `powerPreference: "high-performance"`).
- **Controles de Xbox reales (USB o Bluetooth)** vía `Gamepad API`: hasta **2 controles simultáneos**, modos **Arcade / Tank**, zona muerta ajustable, vibración háptica (rumble) y atajos (`A` Alas, `B` E-STOP, `X` Inversión, `Y` Round, `Start` Pausa).
- **Hardware Local (ESP32-C3 real)** vía `hardware_bridge.py`: **`pyserial` ya embebido** en el Setup para **USB-C Serial (`115200 baud`)** + **Wi-Fi AP (`http://192.168.4.1`)**, telemetría real (`VBAT`, `L/R %`, piso) y botón **`E-STOP`** (`Esc` / Xbox `B`).
- **Actualización `v3.6.0` — `DELTA APEX` (Cuerpo Completo Agresivo + Logo 3D Imprimible)**:
  - **Logo `DELTA · Robótica Anáhuac Querétaro` en relieve 3D real *watertight*** (`cad_v3_2wd_brazos_arriba/delta_logo_3d.py`): fundido en `print_delta_apex_shell_with_3d_logo.stl` (`9,352` tris) y también por capas para impresión multicolor/AMS (`print_delta_logo_black_layer.stl`, `print_delta_logo_white_layer.stl`).
  - **Cuerpo completo blindado (`0` interferencias B-Rep, `97.0 × 99.66 × 81.5 mm` cerrado)**: techo `-1.7 mm` más bajo, **cola trasera blindada con turbinas naranja, cresta con cuernos y 3 púas**, **ojos furiosos en V**, **6 colmillos frontales** sobre el filo `0.00 mm`, guardabarros sobre las llantas, **brazos raptor curvos con 3 garras naranjas** y **guadañas dentadas de titanio**.
  - **Física real verificada (`498.0 g` exactos en MuJoCo 4.2.0, `TT 1:48`)**: `CoM = (+3.0, 18.9) mm`, `wt% = 64.6%`, `push = 12.50 / 9.96 N`. Duelos ida y vuelta (`P1`/`P2` invertidos, alas abiertas): **`2–0` vs `Mark 8.4` (`2.47 / 2.57 s`)**, **`2–0` vs `V1` (`1.80 s`)**, `0–0–2` vs `V3 Alas` y `V3 Garras`; `V2` (`4.70 s`) y `V3 Limpio` (`2.07 s`) ganan por su CoM ligeramente más bajo.
- **Peso real exacto (`498.0 g` en MuJoCo) y 7 robots con mallas convexas STL reales**:
  - **V1 (4WD, PCB V1, TT 1:48)**: `18 hulls`, `Ø32 × 16.0 mm` (`100.0 mm`, `498.0 g`, `58 g` acero frontal).
  - **V2 (2WD Inclinado 22°, PCB V1, TT 1:48)**: `16 hulls`, `Ø32 × 17.5 mm` (`100.0 mm`, `498.0 g`, `65 g` acero frontal).
  - **Mark 8.4 (SolidWorks 2025 — SIN MODIFICAR)**: rotación propia derecha (`det = +1.0`), **14 hulls convexos STL**, **2 alas laterales articuladas** sobre eje **`X`**, servo **MG90S real (`1.8 kg·cm`)** y `2× JSumo Core` (`457.0 g`).
  - **V3 2WD Limpio (`pcb_v2` `94×36 mm`, TT 1:48)**: cuña `20°` (`100.0 mm`, `498.0 g`, `72 g` acero frontal, filo `0.00 mm`).
  - **V3 2WD Alas (`pcb_v2` + `1× MG90S`, TT 1:48)**: 4 engranajes eje `Z`, `34.3 g` alas (`100.0 mm`, `498.0 g`, `28 g` frente + `38 g` atrás).
  - **DELTA APEX · Anáhuac (`pcb_v2` + `1× MG90S`, TT 1:48)**: coraza completa + logo 3D imprimible, cola con púas, ojos en V, colmillos y guadañas dentadas (`24.0 g`, `498.0 g`, **`J1` por defecto**).
  - **V3 4WD Garras Largas (`pcb_v2` + `1× MG90S`, TT 1:48)**: 4 engranajes eje `Z`, garras `12.5 g` (`100.0 mm`, `498.0 g`, `56 g` acero frontal).
- **PCB V1 (`pcb/`, `86×74 mm`)** y **PCB V2 Compact doble cara (`pcb_v2/`, `94×36 mm`, `-46.8%` área, sin `LM2596` azul, bahía `MP1584EN`/`Mini-360`, 28 SMDs Basic en `Bottom`, DRC `0` errores)**, **moldes de silicón (`cad_llantas_silicon/`)**, **firmware ESP32-C3 (`firmware/`)**, **Banco de Pruebas repetible (`N`, arranque `0–1 s`, alas)**, **Calibración Real de Banco** y exportación **CSV**.

## Instalación rápida (Windows 10/11)

1. Ve a **Releases** y descarga **`Mini-Sumo-3D-Lab-Setup-v3.6.0.exe`**.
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
