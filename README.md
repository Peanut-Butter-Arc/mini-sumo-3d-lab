# Mini-Sumo 3D Lab — Hardware, CAD, Firmware & Simulador MuJoCo 4.2.0

Ecosistema completo para diseñar, fabricar, programar y validar robots **Mini-Sumo de competencia (`≤ 100 × 100 mm`, `≤ 500 g`)**:

- **Instalador Windows nativo (`Mini-Sumo-3D-Lab-Setup-v3.2.0.exe`, ~46 MB)**: **NO requiere Python**, **NO ejecuta `pip`**, cero ventanas `.bat` bloqueadas. Instala en `%LOCALAPPDATA%\Programs\MiniSumo3DLab` (sin pedir Administrador), crea accesos directos en **Escritorio / Menú Inicio**, incluye desinstalador, muestra tu **CPU/GPU/RAM** y abre una ventana de escritorio dedicada acelerada por GPU (`--force-high-performance-gpu`, `powerPreference: "high-performance"`).
- **Controles de Xbox reales (USB o Bluetooth)** vía `Gamepad API`: hasta **2 controles simultáneos**, modos **Arcade / Tank**, zona muerta ajustable, vibración háptica (rumble) y atajos (`A` Alas, `B` E-STOP, `X` Inversión, `Y` Round, `Start` Pausa).
- **Hardware Local (ESP32-C3 real)** vía `hardware_bridge.py`: **`pyserial` ya embebido** en el Setup para **USB-C Serial (`115200 baud`)** + **Wi-Fi AP (`http://192.168.4.1`)**, telemetría real (`VBAT`, `L/R %`, piso) y botón **`E-STOP`** (`Esc` / Xbox `B`).
- **3 robots con mallas convexas STL reales en MuJoCo 4.2.0**:
  - **V1 (4WD)**: **17 hulls convexos STL** (`500 g`).
  - **V2 (2WD Inclinado 22°)**: **15 hulls convexos STL** (`496 g`).
  - **Mark 8.4 (SolidWorks 2025)**: rotación propia derecha (`det = +1.0`), **14 hulls convexos STL**, **2 alas laterales articuladas** sobre eje **`X`**, tren de engranes acoplado (`θ_L = -θ_R`) y servo **MG90S real (`1.8 kg·cm`)** (`457 g`).
- **PCB 2 capas JLCPCB / EasyEDA (`pcb/`)**, **moldes de silicón (`cad_llantas_silicon/`)**, **firmware ESP32-C3 (`firmware/`)**, **Banco de Pruebas repetible (`N`, arranque `0–1 s`, alas)**, **Calibración Real de Banco** y exportación **CSV**.

## Instalación rápida (Windows 10/11)

1. Ve a **Releases** y descarga **`Mini-Sumo-3D-Lab-Setup-v3.2.0.exe`**.
2. Ejecútalo (no requiere Python ni Administrador) y pulsa **Instalar**.
3. Abre **Mini-Sumo 3D Lab** desde tu Escritorio o Menú Inicio.
   - *(Tip para laptops con doble GPU — ej. AMD Radeon + NVIDIA RTX: en **Configuración de Windows → Sistema → Pantalla → Gráficos**, agrega `MiniSumo3DLab.exe` / `msedge.exe` en **Alto rendimiento** para forzar la GPU dedicada.)*

## Cómo compilar el Setup desde el código fuente
```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File sim_app\packaging\build_release_setup.ps1
```

## Nota de transparencia de ingeniería
- Motor mecánico: **MuJoCo 4.2.0** con mallas convexas STL reales de los 3 robots.
- Subsistema eléctrico/térmico: **ODE acoplada a 1 kHz** (no SPICE con parásitos).
- En **Mark 8.4**, 3 referencias externas ausentes (`DC_CoreMotor_Jsumo`, `MG90S`, `Tornillo_M3_12mm`) se estiman en `108 g` calibrables desde el panel **Calibración Real de Banco**.
