# Mini-Sumo 3D Lab — Hardware, CAD, Firmware & Simulador MuJoCo 4.2.0

Ecosistema completo para diseñar, fabricar, programar y validar robots **Mini-Sumo de competencia (`≤ 100 × 100 mm`, `≤ 500 g`)**:

- **Instalador Windows nativo (`Mini-Sumo-3D-Lab-Setup-v3.4.0.exe`)**: **NO requiere Python**, **NO ejecuta `pip`**, cero ventanas `.bat` bloqueadas. Instala en `%LOCALAPPDATA%\Programs\MiniSumo3DLab` (sin pedir Administrador), crea accesos directos en **Escritorio / Menú Inicio**, incluye desinstalador, muestra tu **CPU/GPU/RAM** y abre una ventana de escritorio dedicada acelerada por GPU (`--force-high-performance-gpu`, `powerPreference: "high-performance"`).
- **Controles de Xbox reales (USB o Bluetooth)** vía `Gamepad API`: hasta **2 controles simultáneos**, modos **Arcade / Tank**, zona muerta ajustable, vibración háptica (rumble) y atajos (`A` Alas, `B` E-STOP, `X` Inversión, `Y` Round, `Start` Pausa).
- **Hardware Local (ESP32-C3 real)** vía `hardware_bridge.py`: **`pyserial` ya embebido** en el Setup para **USB-C Serial (`115200 baud`)** + **Wi-Fi AP (`http://192.168.4.1`)**, telemetría real (`VBAT`, `L/R %`, piso) y botón **`E-STOP`** (`Esc` / Xbox `B`).
- **Actualización `v3.4.0` — Mejoras TT Amarillos Pro (sin cambiar motores ni tocar `Mark 8.4`)**:
  - Aplicado a los **6 robots propios** (`v1`, `v2`, `v3_2wd_limpio`, `v3_2wd_alas`, `v3_2wd_arriba`, `v3_4wd_garras`): llantas **`Ø32.0 mm`** (`+25%` fuerza `F = τ / r`, chasis bajado `-2.5 / -3.0 mm`), ancho legal máximo **`100.0 mm`** (`16.0 mm` 4WD / `17.5 mm` 2WD), compuesto **Silicón Shore 15A (`μ = 1.65`)**, navaja frontal a ras **`0.00 mm`** (`μ = 0.08`), voladizo recortado (`-4.5` a `-6.0 mm`) y barra baja de **lastre frontal de acero (`56–72 g` en `Z = 1.0–6.2 mm`)** — todos **`498.0 g`**.
  - **Duelos reales MuJoCo 4.2.0 (`TT 1:48` vs `Mark 8.4 JSumo Core` intacto con alas abiertas)**: ganan **`V1` (`3.35 s`, `30.05 N` pico)**, **`V2` (`1.65 s`, `24.95 N`)**, **`V3 Limpio` (`1.60 s`, `17.23 N`)**, **`V3 Arriba` (`2.62 s`, `12.38 N`)** y **`V3 Alas` (`2.45 s` con alas plegadas en choque inicial)**; `V3 Garras` gana contra `Mark 8.4` cerrado (`2.92 s`), pero aún pierde con alas/garras abiertas al golpear arriba (`Z = 36–40 mm`).
- **7 robots con mallas convexas STL reales en MuJoCo 4.2.0**:
  - **V1 (4WD, PCB V1, TT 1:48)**: `18 hulls`, `Ø32 × 16.0 mm` (`100.0 mm`, `498 g`, `58 g` lastre frontal).
  - **V2 (2WD Inclinado 22°, PCB V1, TT 1:48)**: `16 hulls`, `Ø32 × 17.5 mm` (`100.0 mm`, `498 g`, `65 g` lastre frontal).
  - **Mark 8.4 (SolidWorks 2025 — SIN MODIFICAR)**: rotación propia derecha (`det = +1.0`), **14 hulls convexos STL**, **2 alas laterales articuladas** sobre eje **`X`**, servo **MG90S real (`1.8 kg·cm`)** y `2× JSumo Core` (`457 g`).
  - **V3 2WD Limpio (`pcb_v2` `94×36 mm`, TT 1:48)**: cuña `20°` (`100.0 mm`, `498 g`, `72 g` acero frontal, filo `0.00 mm`).
  - **V3 2WD Alas (`pcb_v2` + `1× MG90S`, TT 1:48)**: 4 engranajes eje `Z`, alas hasta `133 mm` (`100.0 mm`, `498 g`, `62 g` acero frontal).
  - **V3 2WD Brazos Arriba (`pcb_v2` + `1× MG90S`, TT 1:48)**: 4 engranajes eje `Y`, cuchillas laterales hasta `152 mm` (`100.0 mm`, `498 g`, `60 g` acero frontal).
  - **V3 4WD Garras Largas (`pcb_v2` + `1× MG90S`, TT 1:48)**: 4 engranajes eje `Z` + garras `54 mm` (`100.0 mm`, `498 g`, `56 g` acero frontal).
- **PCB V1 (`pcb/`, `86×74 mm`)** y **PCB V2 Compact doble cara (`pcb_v2/`, `94×36 mm`, `-46.8%` área, sin `LM2596` azul, bahía `MP1584EN`/`Mini-360`, 28 SMDs Basic en `Bottom`, DRC `0` errores)**, **moldes de silicón (`cad_llantas_silicon/`)**, **firmware ESP32-C3 (`firmware/`)**, **Banco de Pruebas repetible (`N`, arranque `0–1 s`, alas)**, **Calibración Real de Banco** y exportación **CSV**.

## Instalación rápida (Windows 10/11)

1. Ve a **Releases** y descarga **`Mini-Sumo-3D-Lab-Setup-v3.4.0.exe`**.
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
