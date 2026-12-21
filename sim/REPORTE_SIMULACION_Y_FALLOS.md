# Reporte Completo: PCB Armada 3D, Cuchilla de Acero, Simulación Física MuJoCo y Análisis de Fallos Eléctricos

> **Trazabilidad / Proveniencia de los datos (estricta):**
> - **Geometría, envolventes, CoM e interferencias**: medidos directamente con **Build123d / OpenCASCADE (`STEP` / `STL`)**.
> - **Cálculos analíticos de potencia, divisor ADC, I2C y filtro RC**: ejecutados con **`gemcad_power_and_spice_calc`**.
> - **Dinámica rígida 3D, contacto de cuchillas, fricción de llantas de silicón, vuelcos y empuje**: simulados con **MuJoCo 4.2.0** (`dt = 0.5 ms`, `noslip_iterations = 8`, ambos robots ajustados a **`500.0 g`** exactos).
> - **Voltajes, amperajes, transitorios de inversión (*plugging*), brownout y calentamiento**: solucionador **Kirchhoff / ODE acoplado a 1 kHz** con actualización exponencial implícita (`C_BULK1` + ESR + inductancia `L_a` de motor + `TB6612FNG` + `2× AO3401A` + `Buck` + `SS34`). *(Nota: `ngspice` CLI no está instalado en este Windows; por ello las ondas transitorias provienen de este solucionador ODE acoplado y no se presentan como salida de Ngspice.)*
> - **Parámetros eléctricos/térmicos de componentes**: valores típicos de *datasheet* (`TB6612FNG`, `AO3401A`, `SS34`, `LM2596`, `MP1584EN`, motor amarillo TT `1:48`, LiPo 2S 30C).

---

## 1. Resumen de Modelos 3D Actualizados (PCB Armada + Cuchilla Metálica)

Todos los ensambles se mantienen **estrictamente dentro del reglamento Mini-Sumo (`≤ 100.0 × 100.0 mm` en planta)**:

| Modelo | Dimensiones (`X × Y × Z`) | Sólidos | Verificación OpenCASCADE | Archivos |
|---|---|---|---|---|
| **PCB Armada (`sumo_4wd_v1`)** | `86.00 × 74.00 × 22.40 mm` | `50` | `0` colisiones (`1,225` pares), `1` componente conectado, `watertight = True` | [`sumo_4wd_v1_populated_3d.step`](file:///c:/Users/Rulis/Downloads/PLACAS%20V2027/pcb/sumo_4wd_v1_populated_3d.step) · [`_views.png`](file:///c:/Users/Rulis/Downloads/PLACAS%20V2027/pcb/sumo_4wd_v1_populated_3d_views.png) |
| **V1 — 4WD + PCB + Cuchilla Acero** | `97.00 × 99.67 × 103.40 mm` | `69` | `0` colisiones (**`2,346 / 2,346` pares**), `1` componente conectado, `spatial_audit_passed = True`, CoM `Z = 32.30 mm` | [`sumo_4wd_minisumo_assembly.step`](file:///c:/Users/Rulis/Downloads/PLACAS%20V2027/cad/sumo_4wd_minisumo_assembly.step) · [`_views.png`](file:///c:/Users/Rulis/Downloads/PLACAS%20V2027/cad/sumo_4wd_minisumo_assembly_views.png) · [`_section_views.png`](file:///c:/Users/Rulis/Downloads/PLACAS%20V2027/cad/sumo_4wd_minisumo_assembly_section_views.png) |
| **V2 — 2WD Inclinado + PCB + Cuchilla Acero** | `97.00 × 99.66 × 68.22 mm` | `63` | `0` colisiones en auditoría parcial (`578/1,953` pares), CoM `Z = 22.29 mm` (`10.0 mm` más bajo que V1) | [`sumo_2wd_minisumo_v2_assembly.step`](file:///c:/Users/Rulis/Downloads/PLACAS%20V2027/cad_v2_2wd/sumo_2wd_minisumo_v2_assembly.step) · [`_views.png`](file:///c:/Users/Rulis/Downloads/PLACAS%20V2027/cad_v2_2wd/sumo_2wd_minisumo_v2_assembly_views.png) · [`_section_views.png`](file:///c:/Users/Rulis/Downloads/PLACAS%20V2027/cad_v2_2wd/sumo_2wd_minisumo_v2_assembly_section_views.png) |

**Detalles de la cuchilla de acero (`steel_blade_edge`, `0.8 mm` inoxidable biselada):**
- **V1 (4WD)**: rampa `34.4°`, filo de acero hasta **`Y = 99.67 mm`**, altura del filo **`Z = 0.22 mm`**, fijada con **3× tornillos M3 avellanados** perpendiculares a la rampa en `X = -32, 0, +32 mm`.
- **V2 (2WD Inclinado)**: rampa **`32.4°`** (más suave), filo de acero hasta **`Y = 99.66 mm`**, altura del filo **`Z = 0.18 mm`** (`0.04 mm` más bajo que V1), fijada con **3× tornillos M3 avellanados** que libran por `3.0 mm` los patines delanteros (`X = ±26 mm`).

**Módulos montados en la PCB 3D (`cad_common/sumo_hardware_3d.py`):**
`ESP32-C3 SuperMini` (USB-C hacia atrás, escudo RF y antena), `2× TB6612FNG` rojos sobre headers hembra 2.54 mm, módulo buck `LM2596` azul (inductor, 2 capacitores, trimpot azul con tornillo de latón), `C_BULK1`/`C_BULK2` (Ø10×12 mm), bornera `J_BAT` azul 5.08 mm, jumper amarillo `J_5V_EN`, headers `J_SW`, `J_M_*`, `J_I2C1/2`, `J_SENS_L/R`, `J_SERVO`, `J_RC_AUX1`, `J_STBY` y siluetas SMD de potencia (`Q1/Q2 AO3401A`, `D3 SS34`, `D1/D2`).

---

## 2. Auditoría Analítica de Etapa de Potencia (`gemcad_power_and_spice_calc`)

| Bloque | Parámetros Evaluados | Resultado Verificado | Estado |
|---|---|---|---|
| **Buck `LM2596` (`150 kHz`, `η=82%`)** | `V_in = 6.4–8.4 V`, `V_out = 5.0 V`, `I_max = 0.8 A`, `C_out = 470 µF` | `D_max = 95.3%` @ `6.4 V` (margen muy justo en *dropout*), rizado `14.8 mVpp`, `L_rec = 38.1 µH` | ⚠️ Ajustado con batería baja |
| **Buck `MP1584EN` (`1.5 MHz`, `η=88%`)** | `V_in = 6.4–8.4 V`, `V_out = 5.0 V`, `I_max = 0.8 A`, `C_out = 470 µF` | `D_max = 88.8%` @ `6.4 V` (mayor margen), rizado `14.4 mVpp`, `droop` transitorio `0.12 mV` | ✅ Recomendado |
| **Divisor Batería `R3/R4` (`33k / 10k ±1%`)** | `@ 8.4 V` / `@ 6.4 V` | `1.946 V` (`1.916–1.976 V`) / `1.481 V` (`1.458–1.504 V`), error máx `1.55%`, `I_q = 195 µA` | ✅ OK (ADC ≤ 2.5 V) |
| **Pull-ups I2C `R8/R9` (`4.7 kΩ`)** | `3.3 V`, `C_bus = 60 pF`, `400 kHz` Fast Mode | `t_rise = 238.9 ns` (`< 300 ns`), `I_sink = 0.617 mA` (`R_max = 5.9 kΩ`) | ✅ Pasa 400 kHz |
| **Filtro RC `C_BULK1` (`1000 µF`, `ESR = 80 mΩ`)** | `R_ser = 110 mΩ`, `I_load = 4.0 A` | `f_corte = 1,533 Hz`, `Q = 0.50` (amortiguamiento crítico, `0 dB` peaking), caída DC = `440 mV` | ✅ Estabilidad ideal |

---

## 3. Resultados de Simulación de Combate 3D (MuJoCo 4.2.0 — `500.0 g vs 500.0 g`)

**Gráficas generadas:**
- Fotogramas 3D del combate: [`combat_snapshots_v1_vs_v2.png`](file:///c:/Users/Rulis/Downloads/PLACAS%20V2027/sim/combat_snapshots_v1_vs_v2.png)
- Dinámica física (posición, *pitch*, elevación, torque): [`sim_fisica_v1_vs_v2.png`](file:///c:/Users/Rulis/Downloads/PLACAS%20V2027/sim/sim_fisica_v1_vs_v2.png)
- Voltajes, corrientes y choque de inversión (*plugging*): [`sim_electrica_voltajes_corrientes.png`](file:///c:/Users/Rulis/Downloads/PLACAS%20V2027/sim/sim_electrica_voltajes_corrientes.png)
- Matriz térmica y de *brownout*: [`sim_failure_matrix.png`](file:///c:/Users/Rulis/Downloads/PLACAS%20V2027/sim/sim_failure_matrix.png)
- Datos crudos JSON: [`sim_results.json`](file:///c:/Users/Rulis/Downloads/PLACAS%20V2027/sim/sim_results.json)

### Veredicto del Combate Directo (`4.5 s`, Dohyo Ø770 mm, LiPo 2S `8.0 V`, `MP1584EN`)

| Métrica | **V1 — 4WD (4 motores TT)** | **V2 — 2WD Inclinado (2 motores TT + ch. paralelo)** | Ventaja |
|---|---|---|---|
| Masa total en MuJoCo | `500.1 g` | `500.0 g` | Empate exacto |
| Altura de Centro de Masa (CAD) | `32.30 mm` | **`22.29 mm`** (`-31%`) | **V2** |
| Posición final `X` en Dohyo (`±385 mm`) | **`-380.5 mm`** (colgado al borde) | `-279.2 mm` (avanzando) | **V2 gana el empuje** |
| Elevación máx. / Pitch máx. | `6.98 mm` / **`-41.65°`** (vuelco en borde) | `12.76 mm` / `24.36°` | **V2 más estable** |
| **Corriente pico de batería `I_bat`** | `4.88 A` | **`2.25 A`** (`-54%`) | **V2** |
| **Voltaje mínimo `VBAT_PROT`** | `7.47 V` | **`7.76 V`** | **V2** |
| **Voltaje mínimo `ESP_5V` (tras `SS34`)** | `4.65 V` (`0` brownouts) | `4.65 V` (`0` brownouts) | Empate |
| **Corriente pico por motor** | `1.33 A` | `1.23 A` | **V2** |
| **Corriente pico por canal `TB6612FNG`** | **`1.33 A`** (> `1.2 A` cont. ⚠️) | **`0.61 A`** (`51%` del límite ✅) | **V2** |
| **Torque pico por motor en empuje** | `0.130 N·m` (`1.33 kg·cm`) | `0.120 N·m` (`1.23 kg·cm`) | Ambos < `1.63 kg·cm` |

**¿Por qué ganó V2 (2WD Inclinado) en el combate a `500 g`?**
1. Su **centro de gravedad `10 mm` más bajo** (`22.3 mm` vs `32.3 mm`) y su masa cargada atrás dan máxima tracción normal a sus **2 llantas anchas de silicón (`16.0 mm`)** con menos de la mitad de consumo eléctrico.
2. Su **cuchilla de acero a `32.4°` y `0.18 mm`** mantiene contacto favorable y tras el choque inicial lleva a V1 hasta el borde blanco (`-380.5 mm`), donde el centro de masa alto de V1 se inclina `-41.6°` y pierde apoyo.
3. Eléctricamente, conectar **2 canales en paralelo por motor en `TB6612FNG`** reduce la caída resistiva del puente H a la mitad (`0.25 Ω` vs `0.50 Ω`) y baja la disipación térmica por chip drásticamente.

---

## 4. Tabla de Voltajes, Amperajes, Temperatura y Matriz de Fallos

### A. Choque de Inversión Brusca (`Plugging`: `+100% → -100%` @ `8.4 V` recién cargada)

| Caso | `I_bat` pico | `I_motor` pico | Torque pico (`kg·cm`) | `VBAT_PROT` mín. | Riesgo |
|---|---|---|---|---|---|
| **V1 brusca (sin rampa)** | **`9.95 A`** ⚠️ | `2.43 A` | **`0.238 N·m` (`2.42 kg·cm`)** ⚠️ | `7.32 V` | **Supera `8.0 A` de `2× AO3401A` y rompe engranes TT (> `1.63 kg·cm`)** |
| **V2 brusca (sin rampa)** | `5.54 A` ✅ | `2.64 A` | **`0.259 N·m` (`2.64 kg·cm`)** ⚠️ | `7.80 V` | Electrónica segura, pero **alto riesgo de barrer engranes plásticos TT** |
| **V1 con rampa suave `180 ms` + `40 ms` deadtime** | **`7.02 A`** ✅ | `1.72 A` | `0.169 N·m` (`1.72 kg·cm`) | `7.64 V` | **Baja el pico `-29%`**, protege MOSFETs y reduce estrés mecánico |

### B. Bloqueo Total Continuo (`Stall` `30 s`, sin movimiento)

| Escenario | `I_bat` | `I/ch TB6612` | `VBAT_PROT` | `ESP_5V` mín. | `T_MOS` (30 s) | `T_TB6612` (30 s) | `T_Motor` (30 s) | Brownout |
|---|---|---|---|---|---|---|---|---|
| **V1 \| LiPo 2S `8.4 V` llena + MP1584** | `5.77 A` | **`1.41 A`** ⚠️ | `7.77 V` | `4.65 V` | `64.4 °C` | **`119.1 °C`** ⚠️ | `46.2 °C` | No |
| **V1 \| LiPo 2S `8.0 V` + MP1584** | `5.49 A` | **`1.33 A`** ⚠️ | `7.40 V` | `4.65 V` | `60.6 °C` | **`109.6 °C`** ⚠️ | `44.1 °C` | No |
| **V2 \| LiPo 2S `8.0 V` + MP1584** | `3.06 A` | `0.73 A` ✅ | `7.67 V` | `4.65 V` | `36.2 °C` | **`50.2 °C`** ✅ | `47.8 °C` | No |
| **V1 \| LiPo 2S `6.6 V` baja + LM2596** | `4.41 A` | `1.05 A` | `5.97 V` | **`4.10 V`** ⚠️ | `48.1 °C` | `77.6 °C` | `36.9 °C` | Al límite (`+0.10 V`) |
| **V1 \| LiPo 2S `6.6 V` baja + MP1584** | `4.40 A` | `1.05 A` | `5.97 V` | **`4.60 V`** ✅ | `48.0 °C` | `77.6 °C` | `36.9 °C` | No (`+0.60 V`) |
| **V2 \| LiPo 2S `6.6 V` baja + MP1584** | `2.51 A` | `0.58 A` | `6.24 V` | `4.65 V` | `32.5 °C` | `41.1 °C` | `39.5 °C` | No |
| **V1 \| 18650 baratas (`Rint=0.35Ω`) + LM2596** | `4.08 A` | `0.96 A` | `5.51 V` | **`3.61 V`** ❌ | `44.7 °C` | `69.0 °C` | `34.9 °C` | **SÍ (1 reinicio)** |
| **V2 \| 18650 baratas (`Rint=0.35Ω`) + MP1584** | `2.48 A` | `0.57 A` | `6.17 V` | `4.65 V` | `32.4 °C` | `40.6 °C` | `39.1 °C` | No |
| **V1 \| Sin `C_BULK1` + LiPo `7.4 V` + LM2596** | `4.96 A` | `1.19 A` | `6.69 V` | `4.65 V` | `54.1 °C` | `92.7 °C` | `40.3 °C` | No (pero ruido alto) |

---

## 5. Análisis de Modos de Fallo (FMEA) y Soluciones Concretas

| # | Subsistema / Fallo | Umbral Simulado | Quién falla primero | Mitigación Recomendada (Hardware / Firmware) |
|---|---|---|---|---|
| 1 | **Barrido de engranes plásticos TT `1:48`** | `> 1.63 kg·cm` (`0.16 N·m`) | Ambos en inversión brusca (`2.42–2.64 kg·cm`) | **Firmware**: prohibir inversión `+100% → -100%` instantánea; usar **rampa suave `≥ 180 ms`**. **Hardware (opcional)**: usar TT de **engrane metálico** o `1:120`. |
| 2 | **Sobrecorriente en `2× AO3401A` (protección inversa)** | `8.0 A` combinados | **V1** en inversión brusca (`9.95 A`) | Usar **rampa de aceleración/inversión `≥ 180 ms`** (baja el pico a `7.02 A`). V2 nunca pasa de `5.54 A`. |
| 3 | **Calentamiento / *Thermal Shutdown* del `TB6612FNG`** | `1.2 A/ch` cont. / `155 °C` | **V1** (`1.33–1.41 A/ch`, **`119 °C` en 30 s** @ `8.4 V`) | No mantener *stall* > `10–15 s` seguidos; en **V2** usar obligatoriamente los **2 canales en paralelo por motor** (`50 °C` @ `8.0 V`). |
| 4 | **Reinicio por *Brownout* del `ESP32-C3`** | `ESP_5V < 4.0 V` | **V1 + 18650 baratas + `LM2596`** (`3.61 V` ❌) y al límite con LiPo baja `6.6 V` (`4.10 V`) | Usar **LiPo 2S ≥ 25C** (nunca 18650 genéricas de alta `R_int`), preferir **`MP1584EN`** sobre `LM2596` (`+0.50 V` de margen extra) y soldar **`C_BULK1 = 1000 µF`**. |
| 5 | **Vuelco / elevación de trompa en borde** | `Pitch -41.6°` en `X = -380.5 mm` | **V1** (CoM `32.3 mm`) | **V2** ya resuelve este punto con CoM `22.3 mm` (`-31%`). En V1, añadir lastre bajo en la bandeja inferior y mantener la cuchilla de acero pegada al suelo. |
| 6 | **Margen justo de `LM2596` @ `6.4 V`** | `D_max = 95.3%` | Configuraciones con `LM2596` | Calibrar el buck exactamente a **`5.05–5.10 V`** (con el jumper `J_5V_EN` quitado) para compensar los `0.35 V` del diodo `SS34` y dar margen al LDO de `3.3 V`. |
