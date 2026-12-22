# Mini-Sumo 3D Lab — Hardware, CAD, Firmware & Simulador MuJoCo 4.2.0

Ecosistema completo para diseñar, fabricar, programar y validar robots **Mini-Sumo de competencia (`≤ 100 × 100 mm`, `≤ 500 g`)**:

- **Instalador Windows nativo (`Mini-Sumo-3D-Lab-Setup-v3.9.0.exe`)**: **NO requiere Python**, **NO ejecuta `pip`**, cero ventanas `.bat` bloqueadas. Instala en `%LOCALAPPDATA%\Programs\MiniSumo3DLab` (sin pedir Administrador), crea accesos directos en **Escritorio / Menú Inicio**, incluye desinstalador, abre puertos aislados si hay una versión anterior ejecutándose, muestra tu **CPU/GPU/RAM** y usa GPU dedicada (`--force-high-performance-gpu`, `powerPreference: "high-performance"`).
- **Controles de Xbox reales (USB o Bluetooth)** vía `Gamepad API`: hasta **2 controles simultáneos**, modos **Arcade / Tank**, zona muerta ajustable, vibración háptica (rumble) y atajos (`A` Alas, `B` E-STOP, `X` Inversión, `Y` Round, `Start` Pausa).
- **Hardware Local (ESP32-C3 real)** vía `hardware_bridge.py`: **`pyserial` ya embebido** en el Setup para **USB-C Serial (`115200 baud`)** + **Wi-Fi AP (`http://192.168.4.1`)**, telemetría real (`VBAT`, `L/R %`, piso) y botón **`E-STOP`** (`Esc` / Xbox `B`).
- **Actualización `v3.9.0` — Potencias, Drivers y Componentes Reales en los 15 Robots**:
  - **Nuevo selector y solver de Driver / Puente H (`DRIVER_PRESETS`)**: **`Cytron MDDRC5`** (`R_drv=0.08 Ω`, `5 A/20 A`, `R_th=24 °C/W`), **`L298N BJT`** (`−2.2 V` caída Darlington real, `R_drv=0.35 Ω`), **`2× DRV8871DDA`** (`0.56 Ω`, `3.6 A/ch`), **`TB6612FNG`** (`0.50 Ω`, `1.2 A`) y **`2× TB6612FNG` paralelo** (`0.25 Ω`). La telemetría ahora muestra dinámicamente `T° MDDRC5`, `T° L298N`, `T° DRV8871` o `T° TB6612`.
  - **Nuevos presets de motor y batería derivados de datasheet/BOM reales**: **`Cytron GM25 12V 580 RPM`** (`0.95 Ω`, `k_e=0.185`, `strip=1.80 N·m`), **`JSumo Core 6V 400 RPM`** (`1.88 Ω`, `k_e=0.128`), **`LiPo 3S 11.8 V`** (`Cytron` oficial), **`LiPo 2S + XL6009 Boost 8.0 V`** (`RoboSumo` de Manuel).
  - **Modelos 3D mejorados con componentes documentados**: `RoboSumo` reconstruido fiel a sus fotos/DXF reales (**MDF 5.5 mm**, `PIC16F877A`, cristal `4 MHz`, `TB6612`, `XL6009`, `HC-05` vertical, `3× QTR-1RC`, pala con 3 tornillos, **`SLT20 33×20`**); `Cytron` (**`MDDRC5` + bornes + `3S LiPo` + `2× GM25` + base cobre + `Ø32×22 mm` oficial `21.5 g/par`**); `mini-Kaisei` (**`BluePill` + 9 sensores + `DRV8871` + bandera**); `Soldado Raso` (**`3× VL53L0X` + `2× QRE1113` + `ESP32`**); `ZePequeno` (**`2× IR` + `DIP-4` + botón + LED**); `GEAR 2024` (**`L298N` disipador + `2× MG996R` + `ESP32` + buzzer**); `ATANI` (`Nano` + `TB6612` + `N20`); `Dodeca` (`FlySky iBus` + antena + `TB6612`).
  - **Osciloscopio ampliado (`0–18 A`, `0–14 V`)** para mostrar picos `3S + GM25` (`85.8 W` pico normal, `181.2 W` inversión instantánea sin rampa).
  - **Transparencia total en UI**: cada robot muestra su lista `hw_summary` y nota de fidelidad (marcando explícitamente con `*` cualquier pieza que el repo original no publica).
  - **Duelos reales `v3.9.0` de `DELTA APEX GT3` vs 8 Comunidad (MuJoCo 4.2.0, alas abiertas)**: **`16W – 0L – 0D`** (`Cytron` acelera a `551 RPM` en `0.33 s`, pero su `wheel-hop` con `0 ms` rampa y la cuña alta de `25 mm` de `DELTA` lo levantan hasta `−58.9°` en `2.27 s`).
- **Actualización `v3.8.0` — 15 Robots (`7` propios + `8` proyectos externos de GitHub) + Fix `load_cell_wall`**:
  - Se añadieron **3 modelos con STL CAD real** (`Cytron MDDRC5`, `AT4NI ATANI`, `JLukas Dodecaedro`) y **5 perfiles representativos basados en firmware/docs** (`GEAR 2024`, `RoboSumo SLT20`, `Soldado Raso`, `ZePequeno`, `mini-Kaisei`), con filtros **`Todos (15)` / `Propios (7)` / `Comunidad (8)`**, preset eléctrico **`MG996R 360°`** y atribución/licencia visible en el selector.
  - Se corrigió una junta numérica en `z = 0.000` de `load_cell_wall` en `bench_push` (pared enterrada `-30..+90 mm`) que amplificaba picos de navajas ultra-finas (`0.00–0.45 mm`), dejando fuerzas reales y limpias (`4.95–20.17 N` en los **15 robots**, `m_ui == m_mj <= 498.0 g`).
  - **Duelos reales de `DELTA APEX GT3` vs 8 Comunidad (ida y vuelta, alas abiertas)**: **`14W – 2L – 0D`** (`2–0` vs 7 oponentes, **`0–2` vs `Cytron MDDRC5`** por mayor velocidad `JSumo Core` + pala baja de `1.7 mm` en `1.15 s`).
- **Actualización `v3.7.0` — `DELTA APEX GT3` (Pesos Reales Fijos + Cuña Alta + `0` Hits B-Rep)**:
  - **Pesos COTS reales congelados** (sin inflar ni encoger componentes): `2× TT Amarillo 1:48` = **`58.0 g`**, `LiPo 2S` = **`50.0 g`**, `PCB V2` = **`~35 g`**, `MG90S + 4 engranes` = **`19.0 g`**, `navaja` = **`10.5 g`**, `coraza 1.2 mm` = **`22.0 g`**, `brazos/guadañas` = **`22.0 g`**, `llantas Ø32×17.5` = **`64.0 g`** → **`157.0 g` de lastre real de acero en el piso (`45.0 g` frente + `112.0 g` atrás = `498.0 g` exactos!)**.
  - **Cuña frontal alta restaurada (`25.0 mm`)** + **cola GT3 integrada en el chasis** (2 turbinas hexagonales *afterburner* naranjas, difusor inferior de 5 canales, alerón transversal GT3 y puerto USB-C/switch) + **logo `DELTA` en relieve 3D real imprimible** (`print_delta_apex_shell_with_3d_logo.stl`, `9,352` tris).
  - **`0` interferencias B-Rep en `97` pares** (`0°/30°/60°/90°` + llantas reales `Ø32 × 17.5 mm` + cola GT3 + cuña alta).
  - **Duelos reales ida y vuelta (`P1`/`P2` invertidos, alas abiertas, `498.0 g`)**: **`DELTA APEX`: `7W – 1L – 4D`** — **`2–0` vs `V1` (`1.9 s`)**, **`2–0` vs `V2` (`1.9 s`)**, **`2–0` vs `V3 Limpio` (`1.9 s`)**, `0–0–2` vs `V3 Alas` y `V3 Garras`, y **`1–1` vs `Mark 8.4` (`457 g`, `JSumo Core`)** (`CoM = (+0.4, 17.2) mm`, `wt% = 68.7%`, `push = 8.03 N` pico / `5.42 N` sostenido sin junta `z=0`).
- **Peso real exacto (`498.0 g` en MuJoCo) y 7 robots con mallas convexas STL reales**:
  - **V1 (4WD, PCB V1, TT 1:48)**: `18 hulls`, `Ø32 × 16.0 mm` (`100.0 mm`, `498.0 g`, `58 g` acero frontal).
  - **V2 (2WD Inclinado 22°, PCB V1, TT 1:48)**: `16 hulls`, `Ø32 × 17.5 mm` (`100.0 mm`, `498.0 g`, `65 g` acero frontal).
  - **Mark 8.4 (SolidWorks 2025 — SIN MODIFICAR)**: rotación propia derecha (`det = +1.0`), **14 hulls convexos STL**, **2 alas laterales articuladas** sobre eje **`X`**, servo **MG90S real (`1.8 kg·cm`)** y `2× JSumo Core` (`457.0 g`).
  - **V3 2WD Limpio (`pcb_v2` `94×36 mm`, TT 1:48)**: cuña `20°` (`100.0 mm`, `498.0 g`, `72 g` acero frontal, filo `0.00 mm`).
  - **V3 2WD Alas (`pcb_v2` + `1× MG90S`, TT 1:48)**: 4 engranajes eje `Z`, `34.3 g` alas (`100.0 mm`, `498.0 g`, `28 g` frente + `38 g` atrás).
  - **DELTA APEX · v3.7 (`pcb_v2` + `1× MG90S`, TT 1:48)**: pesos COTS fijos, `45/112 g` acero, cuña alta `25 mm`, cola GT3 y logo 3D (`498.0 g`, **`J1` por defecto**).
  - **V3 4WD Garras Largas (`pcb_v2` + `1× MG90S`, TT 1:48)**: 4 engranajes eje `Z`, garras `12.5 g` (`100.0 mm`, `498.0 g`, `56 g` acero frontal).
- **PCB V1 (`pcb/`, `86×74 mm`)** y **PCB V2 Compact doble cara (`pcb_v2/`, `94×36 mm`, `-46.8%` área, sin `LM2596` azul, bahía `MP1584EN`/`Mini-360`, 28 SMDs Basic en `Bottom`, DRC `0` errores)**, **moldes de silicón (`cad_llantas_silicon/`)**, **firmware ESP32-C3 (`firmware/`)**, **Banco de Pruebas repetible (`N`, arranque `0–1 s`, alas)**, **Calibración Real de Banco** y exportación **CSV**.

## Proyectos de Comunidad Integrados (`v3.9.0`, `sim_app/import_external_repos.py`)

| Robot | Repositorio | Tipo de modelo | Licencia | Hardware / Potencia (`v3.9.0`) | Ancho / Peso | `Ppk` (`bench`) | vs `DELTA APEX` |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Cytron 500g** | [CytronTechnologies/mddrc5](https://github.com/CytronTechnologies/mddrc5) | **STL Real** (`+90° Z`) | Sin licencia explícita | `MDDRC5` + `3S 11.8V` + `2× GM25 12V` + `Ø32×22` Al+Sil | `99.0 mm / 498 g` | **`85.8 W`** (`7.64 A`) | `2W–0L` (`2.3–2.5 s`) |
| **ATANI** | [AT4NI/Mini-Sumo](https://github.com/AT4NI/Mini-Sumo) | **STL Real** (`AT2_3_ANT`) | Sin licencia explícita | `Nano` + `TB6612` + `2S*` + `2× N20*` | `97.0 mm / 498 g` | `17.7 W` (`2.28 A`) | `2W–0L` (`1.9 s`) |
| **Dodeca** | [jlukas1001/mini-sumo](https://github.com/jlukas1001/mini-sumo) | **STL Real** (`chasis+tapas`) | Sin licencia explícita | `iBus` + `TB6612` + `2S*` + `2× Core*` + `Ø35×13.5` | `99.0 mm / 498 g` | `30.0 W` (`3.96 A`) | `2W–0L` (`2.0 s`) |
| **GEAR 2024** | [celiobenj/mini-sumo-robot-2024](https://github.com/celiobenj/mini-sumo-robot-2024) | Perfil FW/Docs | Sin licencia explícita | `ESP32` + **`L298N (−2.2V)`** + `2× MG996R 360°` + buzzer | `96.0 mm / 496 g` | `7.4 W` (`0.94 A`) | `2W–0L` (`1.6 s`) |
| **RoboSumo** | [ManuelLopezB/RoboSumo](https://github.com/ManuelLopezB/RoboSumo) | DXF/Foto Ref. (MDF) | Sin licencia explícita | `PIC16F877A` + `TB6612` + **`2S+XL6009`** + `Core 6V 400` + `SLT20` | `99.0 mm / 498 g` | `25.0 W` (`3.43 A`) | `2W–0L` (`2.0 s`) |
| **Soldado** | [mastromauro/SoldadoRaso](https://github.com/mastromauro/SoldadoRaso) | Perfil FW/Docs | Sin licencia explícita | `ESP32` + `3× VL53L0X` + `2× QRE1113` + `TB6612*` + `N20*` | `97.0 mm / 496 g` | `16.1 W` (`2.08 A`) | `2W–0L` (`2.2 s`) |
| **ZePequeno** | [MinervaBots/ZePequeno](https://github.com/MinervaBots/ZePequeno) | Perfil FW/Docs | Sin licencia explícita | `2× IR` + `2× Edge` + `DIP-4` + `TB6612*` + `N20*` | `98.0 mm / 496 g` | `17.6 W` (`2.27 A`) | `2W–0L` (`1.9 s`) |
| **mini-Kaisei** | [Raiden-Team/mini-Kaisei-BluePill-legacy](https://github.com/Raiden-Team/mini-Kaisei-BluePill-legacy) | Perfil FW/Docs | **MIT** | `BluePill` + **`DRV8871*`** + `9× Dist` + `4× Línea` + bandera | `99.0 mm / 498 g` | `25.1 W` (`3.23 A`) | `2W–0L` (`2.0 s`) |

> **Nota de licencias y fidelidad:** `*` indica componentes no publicados en el repositorio original (estimados y calibrables desde el panel *Calibración Real*). 7 de los 8 repos externos no incluyen archivo de licencia (`Sin licencia explícita`); solo `mini-Kaisei-BluePill-legacy` declara licencia **MIT**.

## Instalación rápida (Windows 10/11)

1. Ve a **Releases** y descarga **`Mini-Sumo-3D-Lab-Setup-v3.9.0.exe`**.
2. Ejecútalo (no requiere Python ni Administrador) y pulsa **Instalar**.
3. Abre **Mini-Sumo 3D Lab** desde tu Escritorio o Menú Inicio.
   - *(Tip para laptops con doble GPU — ej. AMD Radeon + NVIDIA RTX: en **Configuración de Windows → Sistema → Pantalla → Gráficos**, agrega `MiniSumo3DLab.exe` / `msedge.exe` en **Alto rendimiento** para forzar la GPU dedicada.)*

## Cómo compilar el Setup desde el código fuente
```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File sim_app\packaging\build_release_setup.ps1
```

## Nota de transparencia de ingeniería
- Motor mecánico: **MuJoCo 4.2.0** con mallas convexas STL reales de los 15 robots (`7` propios + `3` STL externos + `5` perfiles FW/Docs).
- Subsistema eléctrico/térmico: **ODE acoplada a 1 kHz** (no SPICE con parásitos).
- En **Mark 8.4**, 3 referencias externas ausentes (`DC_CoreMotor_Jsumo`, `MG90S`, `Tornillo_M3_12mm`) se estiman en `108 g` calibrables desde el panel **Calibración Real de Banco**.
