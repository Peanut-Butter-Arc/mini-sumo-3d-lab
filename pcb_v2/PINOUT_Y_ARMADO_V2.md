# SUMO V2 COMPACT (94 × 36 mm) — Guía de Pinout, JLCPCB y Armado Doble Cara

Placa portadora compacta **doble cara** en formato barra (**94.0 × 36.0 mm**, 2 capas, FR4 1.6 mm, 1 oz Cu, esquinas R=2.5 mm), inspirada en el ancho de la PCB de **Mark 8.4 (95.0 mm)**. Se elimina el regulador azul grande (`LM2596`) para aprovechar **arriba y abajo**, conservando el **100% de las funciones eléctricas de la V1** (sin modificar `pcb/`).

- **Reducción de área:** `3,384 mm²` vs `6,364 mm²` de la V1 (**−46.8%**).
- **Ensamblaje SMT (JLCPCB Basic Parts, cara `Bottom`):** 28 componentes SMD en **9 códigos LCSC Basic** (0 piezas Extended, 1 sola cara Económica).
- **Verificación KiCad 10 DRC (`--refill-zones`):** **`0 errores`**, **`0 redes sin conectar`**, **`0 silk_over_copper`** (solo 55 avisos benignos de librerías personalizadas: `lib_footprint_mismatch: 51`, `lib_footprint_issues: 4`).

---

## 1. Comparativa: V1 vs Mark 8.4 vs V2 Compact

| Parámetro | V1 (`pcb/`) | PCB Mark 8.4 (ref. STEP) | **V2 Compact (`pcb_v2/`)** |
| :--- | :--- | :--- | :--- |
| Dimensiones | 86.0 × 74.0 mm | 95.0 × 26.25 mm | **94.0 × 36.0 mm** |
| Área | 6,364 mm² | 2,494 mm² | **3,384 mm² (−46.8% vs V1)** |
| Distribución | 1 cara (todo arriba) | Barra compacta | **Doble cara (`Top` módulos / `Bottom` buck + caps + SMD)** |
| Reguladores soportados | `LM2596` (azul) / `MP1584EN` / `Mini-360` | Integrado / compacto | **Solo `MP1584EN` o `Mini-360`** (sin `LM2596` azul) |
| Módulos `Top` | `ESP32-C3` + `2× TB6612FNG` | Barra control | `U2` (`TB6612 L`) \| `U1` (`ESP32-C3`) \| `U3` (`TB6612 R`) |
| Barrenos `M3` (4×) | 77.0 × 65.0 mm | 90.0 mm (ancho) | **87.0 × 29.0 mm** (`X = 3.5 / 90.5`, `Y = 3.5 / 32.5`) |
| SMD JLCPCB Basic | 28 pzas (9 LCSC, `Top`) | N/A | **28 pzas (9 LCSC, `Bottom` Economic)** |
| Ruteo | 2 capas | N/A | 2 capas A* (`672` segmentos, `90` vías, `34` redes) |
| DRC KiCad | 0 errores / 0 sin conectar | N/A | **0 errores / 0 sin conectar / 0 `silk_over_copper`** |

---

## 2. Archivos en `pcb_v2/`

| Archivo | Uso |
| :--- | :--- |
| `sumo_v2_compact.kicad_pcb` | Archivo maestro con zonas rellenas (importable en **KiCad 8/10** y **EasyEDA**) |
| `sumo_v2_compact.kicad_pro` | Reglas de diseño JLCPCB 2 capas (`min_clearance 0.18 mm`, vía mín. `0.50/0.30 mm`) |
| `sumo_v2_compact_drc.json` | Reporte DRC oficial de KiCad 10 (`0` errores, `0` sin conectar) |
| `sumo_v2_compact_gerbers.zip` | Gerbers + perforaciones Excellon + mapa de taladros listos para **JLCPCB** |
| `jlcpcb_bom.csv` | Lista SMT con los **9 códigos LCSC Basic** (28 piezas) |
| `jlcpcb_cpl.csv` | Pick & Place con `Layer = Bottom` (origen esquina inferior izquierda) |
| `kicad_bottom_cpl_check.csv` | Exportación `.pos` directa de KiCad 10 (`--side back`) para cruce/referencia |
| `bom_soldar_a_mano.csv` | Checklist de 23 componentes THT a soldar a mano (17 `Top` + 6 `Bottom`) |
| `sumo_v2_compact_populated_3d.step` | Modelo 3D STEP poblado para revisar holguras en SolidWorks / CAD del chasis |
| `kicad_renders/` | Renders raytraced (`kicad_top.png`, `kicad_bottom.png`, `kicad_iso_front.png`, `kicad_iso_rear.png`) y SVGs de capas |
| `3dmodels/` | 15 modelos STEP (incluyendo `mp1584en_buck.step` de `22 × 17 × 4 mm`) |
| `generate_sumo_pcb_v2.py` | Generador paramétrico maestro |
| `autoroute_v2.py` | Ruteador Manhattan A* determinístico de 2 capas |

---

## 3. Pinout completo — `ESP32-C3 SuperMini` (`U1`)

Vista superior con el **USB-C hacia arriba** (`USB-C ^`). Separación entre filas: **15.24 mm (0.60")**, paso **2.54 mm**. Mantiene el mismo pinout que la V1 para que el firmware `firmware/sumo_esp32_c3/` funcione **sin cambios**.

### Lado izquierdo (pines 1–8, arriba → abajo)
| Pin | GPIO | Señal en PCB | Conectado a | Notas |
| :-: | :--- | :--- | :--- | :--- |
| 1 | `GPIO5` | `L_PWM` | `U2` `PWMA` + `PWMB` (pull-down `R5` 10 kΩ) | Velocidad lado izquierdo (4WD) |
| 2 | `GPIO6` | `L_IN1` | `U2` `AIN1` + `BIN1` | Dirección lado izquierdo |
| 3 | `GPIO7` | `L_IN2` | `U2` `AIN2` + `BIN2` | Dirección lado izquierdo |
| 4 | `GPIO8` | `I2C_SDA` | `J_I2C1`, `J_I2C2` (pull-up `R8` 4.7 kΩ a 3.3 V) | Bus I2C |
| 5 | `GPIO9` | `I2C_SCL` | `J_I2C1`, `J_I2C2` (pull-up `R9` 4.7 kΩ a 3.3 V) | Bus I2C (botón BOOT) |
| 6 | `GPIO10` | `R_PWM` | `U3` `PWMA` + `PWMB` (pull-down `R6` 10 kΩ) | Velocidad lado derecho (4WD) |
| 7 | `GPIO20` | `AUX1_RX` | `R12` (1 kΩ) → `J_RC_AUX1` pin 3 (`R`) | Receptor RC (iBUS/PPM/UART) |
| 8 | `GPIO21` | `SERVO_PWM` | `J_SERVO` pin 3 (`S`) | Servo / actuador / señal auxiliar |

### Lado derecho (pines 16–9, arriba → abajo)
| Pin | GPIO | Señal en PCB | Conectado a | Notas |
| :-: | :--- | :--- | :--- | :--- |
| 16 | `5V` | `ESP_5V` | Cátodo de `D3` (`SS34`) + `C3`/`C9` | Protegido contra retorno al USB-C |
| 15 | `GND` | `GND` | Planos `F.Cu` + `B.Cu` (cosidos con vías) | Tierra común |
| 14 | `3V3` | `+3V3` | `U2`/`U3` `VCC`, `J_I2C1/2`, `J_SENS_L/R`, pull-ups | Salida 3.3 V de la ESP32 |
| 13 | `GPIO4` | `R_IN2` | `U3` `AIN2` + `BIN2` | Dirección lado derecho |
| 12 | `GPIO3` | `R_IN1` | `U3` `AIN1` + `BIN1` | Dirección lado derecho |
| 11 | `GPIO2` | `SENS_R` | `J_SENS_R` pin 3 (`SR`) | Sensor piso derecho |
| 10 | `GPIO1` | `SENS_L` | `J_SENS_L` pin 3 (`SL`) | Sensor piso izquierdo (`ADC1_CH1`) |
| 9 | `GPIO0` | `VBAT_ADC` | Divisor `R3` (33 kΩ) / `R4` (10 kΩ) + `C5` (100 nF) | Lectura LiPo 2S (`ADC1_CH0`) |

### Medición de batería LiPo 2S (`GPIO0`)
$$V_{\text{ADC}} = V_{\text{BAT}} \times \frac{10}{33 + 10} \approx V_{\text{BAT}} \times 0.2326$$
- `8.4 V` (llena) → `1.95 V` en ADC; `6.4 V` (límite mínimo) → `1.49 V`.
- Código: `float v_bat = (analogReadMilliVolts(0) / 1000.0f) * 4.30f;`

---

## 4. Bahía inferior de 2 bucks (`J_MP_*`, bajo `U2`)

Ubicada en la **cara inferior (`B.Cu`)**, dentro del recuadro punteado `MP1584EN / MINI-360` (`5V OUT <- IN VBAT`). **Instala SOLO UNO de los dos módulos (no ambos a la vez):**

| Módulo | Pines usados (en `J_MP_OUTP/N` y `J_MP_INP/N`) | Separación horizontal (OUT ↔ IN) | Separación vertical (+ ↔ −) |
| :--- | :--- | :--- | :--- |
| **`MP1584EN`** (22 × 17 mm) | Pines **externos** (`X = 8.89` y `26.67 mm`) | **17.78 mm** | 7.62 mm |
| **`Mini-360`** (17 × 11 mm) | Pines **internos** (`X = 11.43` y `24.13 mm`) | **12.70 mm** | 7.62 mm |

> **⚠️ ADVERTENCIA OBLIGATORIA ANTES DE CERRAR `J_5V_EN` (`5V!`):**
> 1. **NO** coloques el jumper en `J_5V_EN` ni insertes la `ESP32-C3` la primera vez.
> 2. Conecta la LiPo 2S en `J_BAT` (`B−` / `B+`) y cierra el interruptor en `J_SW` (`SW`).
> 3. Mide con multímetro el voltaje en `OUT+` del buck (o pin izquierdo de `J_5V_EN`) respecto a `GND`.
> 4. Ajusta el potenciómetro hasta leer **`5.00 V`** (rango seguro `4.90–5.10 V`).
> 5. Apaga `J_SW`, coloca el jumper en `J_5V_EN` y **entonces sí** monta la `ESP32-C3` y los dos `TB6612FNG`.

---

## 5. Subir a JLCPCB (Fabricación + Economic SMT en `Bottom`)

1. Entra a **jlcpcb.com → Order now**.
2. Sube **`sumo_v2_compact_gerbers.zip`** (`2 layers`, `1.6 mm`, `1 oz Cu`).
3. Activa **`PCB Assembly`** → **`Economic`** → selecciona ensamblaje solo en capa **`Bottom`** (`1` sola cara, sin costo de doble cara SMT).
4. Sube **`jlcpcb_bom.csv`** (BOM) y **`jlcpcb_cpl.csv`** (CPL).
5. Confirma que los **9 códigos LCSC** aparezcan como **`Basic`** (0 Extended, 28 piezas en total):
   - `C14663` — 100 nF 0603 ×6 (`C1–C6`)
   - `C15850` — 10 µF 0805 ×5 (`C7–C11`)
   - `C15127` — AO3401A SOT-23-3 ×2 (`Q1`, `Q2` — protección polaridad inversa)
   - `C8678` — SS34 SMA ×1 (`D3` — diodo anti-retorno USB/5V)
   - `C2286` — LED rojo 0603 ×2 (`D1` VBAT, `D2` 5V)
   - `C25779` — 33 kΩ 0603 ×2 (`R1`, `R3`)
   - `C25804` — 10 kΩ 0603 ×5 (`R2`, `R4–R7`)
   - `C23162` — 4.7 kΩ 0603 ×2 (`R8`, `R9` — pull-ups I2C)
   - `C21190` — 1 kΩ 0603 ×3 (`R10–R12`)
6. **Revisión visual obligatoria en el visor 3D de JLCPCB:** confirma la alineación y rotación de pin 1 / cátodo en `Q1`, `Q2` (AO3401A), `D3` (SS34) y `D1`, `D2` (LEDs rojos), y verifica que la coordenada X de la cara `Bottom` coincida con los pads (si tu perfil de JLCPCB espera el espejo KiCad, usa `kicad_bottom_cpl_check.csv` como referencia visual).

---

## 6. Checklist de armado doble cara (soldadura manual)

Como `U2` y `U3` van por **`Top`** y el buck + capacitores bulk van justo debajo por **`Bottom`**, sigue exactamente este orden para evitar cortos y problemas de altura:

1. **Sockets de `U1`, `U2` y `U3` (`Top`):** suéldalos primero con un módulo insertado para alinear las filas (`U1`: 15.24 mm; `U2`/`U3`: 17.78 mm).
   - **CRÍTICO:** corta **totalmente al ras** las puntas que sobresalen por `Bottom` bajo `U2` y `U3`, y revisa que no queden picos de soldadura.
2. **Aislamiento con cinta Kapton (`Bottom` bajo `U2` y `U3`):** coloca una tira de **cinta Kapton** cubriendo los pads rasurados de `U2` (el `MP1584EN` mide `17 mm` de ancho y queda justo entre las filas de `U2`, separadas `17.78 mm` centro a centro) y bajo `U3` antes de montar `C_BULK1/2`.
3. **Regulador buck (`Bottom`, `J_MP_*`):** elige **uno** (`MP1584EN` en los pines externos o `Mini-360` en los internos) y usa pines rectos cortos (`~3–4 mm` de separación a la placa para librar los pads rasurados y dejar aire hacia el potenciómetro).
4. **Capacitores electrolíticos `C_BULK1` y `C_BULK2` (`Bottom`, bajo `U3`):** 470 µF–1000 µF ≥ 16 V, Ø10 mm, paso 5 mm. **Respeta polaridad `+` / `-`** marcada en la serigrafía inferior. (Si tu chasis es muy bajito, también puedes montarlos **acostados 90°** con un punto de silicón caliente.)
5. **Bornera `J_BAT`** (5.08 mm), interruptor **`J_SW`** (`SW`), jumper **`J_5V_EN`** (`5V!`, **sin capuchón todavía**).
6. **Conectores de motores y expansión (`Top`):** `FL`, `RL`, `FR`, `RR`, `SL`, `SR`, `ST` (`J_STBY` abierto = motores habilitados), `J_I2C1`, `J_I2C2`, `J_SERVO`, `J_RC_AUX1`.
7. **Calibra `5.00 V`** según la sección 4 antes de cerrar `J_5V_EN` y enchufar la `ESP32-C3` y los `TB6612FNG`.

---

## 7. Importar en EasyEDA o regenerar

- **EasyEDA:** `File → Import → KiCad...` → selecciona `pcb_v2/sumo_v2_compact.kicad_pcb`. Verifica que `TopLayer`, `BottomLayer`, `BottomSilkLayer` y `BoardOutline` coincidan antes de editar.
- **Regenerar desde script:**
  ```powershell
  python pcb_v2\generate_sumo_pcb_v2.py
  & "C:\Program Files\KiCad\10.0\bin\kicad-cli.exe" pcb drc --refill-zones --save-board --format json --output pcb_v2\sumo_v2_compact_drc.json pcb_v2\sumo_v2_compact.kicad_pcb
  ```
