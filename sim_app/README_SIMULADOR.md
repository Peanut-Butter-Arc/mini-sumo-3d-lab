# Mini-Sumo 3D Lab v3.2.0 — Desktop Setup, GPU Acelerada, Xbox & ESP32-C3

## Opción recomendada (sin Python ni `.bat`)
Descarga y ejecuta **`Mini-Sumo-3D-Lab-Setup-v3.2.0.exe`** desde **Releases**:
- Instala **`MiniSumo3DLab.exe`** (PyInstaller + **MuJoCo 4.2.0** + **NumPy** + **WebSockets** + **`pyserial`** + **Three.js v0.170.0 offline**) en `%LOCALAPPDATA%\Programs\MiniSumo3DLab` sin pedir permisos de Administrador.
- Arranca en **~2 segundos**, espera a `/health == 200` (nunca abre pestañas en blanco/bloqueadas), auto-asigna puertos libres si `8765/8766` están ocupados y se mantiene vivo mientras exista conexión WebSocket activa.
- Abre ventana nativa dedicada (`--app=` con `--force-high-performance-gpu`, `--use-angle=d3d11`, `powerPreference: "high-performance"`) y muestra la **GPU WebGL + FPS en vivo** en la barra superior.

## Opción desde código fuente
Ejecuta `python sim_app/launcher.py` (o `INICIAR_SIMULADOR.bat`, ya sin `pip >nul` silencioso).

## Funciones principales
- **3 robots con colisiones convexas STL reales**: **V1 4WD** (17 hulls), **V2 2WD Inclinado** (15 hulls), **Mark 8.4 SolidWorks** (14 hulls + 2 alas articuladas con servo **MG90S real `1.8 kg·cm`**).
- **Controles de Xbox reales** (USB/Bluetooth, hasta 2 simultáneos, `Arcade`/`Tank`, zona muerta, vibración háptica y botones `A/B/X/Y/LB/RB/Start`).
- **Hardware Local (`hardware_bridge.py`)**: controla tu **ESP32-C3 real** por **USB Serial (`115200`, `pyserial` integrado)** o **Wi-Fi AP (`192.168.4.1`)**, con `E-STOP` (`Esc` o Xbox `B`).
- **Banco de Pruebas repetible** (`Empuje Estático N`, `Arranque 0–1 s`, `Despliegue Alas`), **Calibración Real** y exportación **`CSV`**.
- **Benchmark CLI**: `python benchmark_lab.py` (18 corridas + prueba de alas).
