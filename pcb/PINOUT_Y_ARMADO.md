# SUMO 4WD V1 — Guía de Pinout, JLCPCB, EasyEDA y Armado

Placa portadora multipropósito (**86.0 × 74.0 mm**, 2 capas, FR4 1.6 mm, 1 oz Cu, esquinas R=2.5 mm) diseñada para entrar dentro de un **Mini-Sumo estándar (máx. 10 × 10 cm)** y servir también para robots RC, autónomos, seguidores de línea o proyectos con ESP32-C3.

- **Ensamblaje SMT (JLCPCB Basic Parts):** 28 componentes SMD en **9 códigos LCSC Basic** (0 piezas Extended, sin costo extra de feeder).
- **Verificación KiCad DRC:** `0 errores`, `0 redes sin conectar (unconnected)`, `0 silk_over_copper` (solo avisos benignos de librería personalizada para footprints creados a medida).

---

## 1. Archivos generados en `pcb/`

| Archivo | Uso |
| :--- | :--- |
| `sumo_4wd_v1.kicad_pcb` | Archivo maestro de la PCB (importable en **KiCad** y **EasyEDA**) |
| `sumo_4wd_v1.kicad_pro` | Reglas de diseño JLCPCB 2 capas |
| `sumo_4wd_v1_gerbers.zip` | Gerbers + perforaciones Excellon listos para subir a **JLCPCB** |
| `jlcpcb_bom.csv` | Lista de materiales SMD (9 códigos **Basic** de LCSC) |
| `jlcpcb_cpl.csv` | Coordenadas Pick & Place (capa `Top`, origen esquina inferior izquierda) |
| `bom_soldar_a_mano.csv` | Lista de headers y módulos que soldarás manualmente |
| `sumo_4wd_v1_pcb.step` | Modelo 3D STEP de la PCB para ensamblar en el chasis CAD |
| `sumo_4wd_v1_pcb_3d.png` | Vista renderizada superior de la placa |
| `generate_sumo_pcb.py` | Script paramétrico generador (por si luego deseas editar medidas/rutas) |

---

## 2. Pinout completo — `ESP32-C3 SuperMini` (`U1`)

Vista superior con el puerto **USB-C hacia arriba** (`USB-C ^` en la serigrafía). Separación entre filas: **15.24 mm (0.60")**, paso **2.54 mm**.

### Lado izquierdo (pines 1–8, arriba → abajo)
| Pin | GPIO | Señal en PCB | Conectado a | Notas |
| :-: | :--- | :--- | :--- | :--- |
| 1 | `GPIO5` | `L_PWM` | `U2` `PWMA` + `PWMB` (con pull-down `R5` 10 kΩ) | Velocidad lado izquierdo (4WD) |
| 2 | `GPIO6` | `L_IN1` | `U2` `AIN1` + `BIN1` | Dirección lado izquierdo |
| 3 | `GPIO7` | `L_IN2` | `U2` `AIN2` + `BIN2` | Dirección lado izquierdo |
| 4 | `GPIO8` | `I2C_SDA` | `J_I2C1`, `J_I2C2` (pull-up `R8` 4.7 kΩ a 3.3 V) | Strapping seguro en HIGH |
| 5 | `GPIO9` | `I2C_SCL` | `J_I2C1`, `J_I2C2` (pull-up `R9` 4.7 kΩ a 3.3 V) | Strapping seguro en HIGH (botón BOOT) |
| 6 | `GPIO10` | `R_PWM` | `U3` `PWMA` + `PWMB` (con pull-down `R6` 10 kΩ) | Velocidad lado derecho (4WD) |
| 7 | `GPIO20` | `AUX1_RX` | `R12` (1 kΩ) → `J_RC_AUX1` pin 3 (`RC_SIG`) | Receptor RC (iBUS/PPM/UART) |
| 8 | `GPIO21` | `SERVO_PWM` | `J_SERVO` pin 3 (`S`) | Servo / actuador / señal auxiliar |

### Lado derecho (pines 16–9, arriba → abajo)
| Pin | GPIO | Señal en PCB | Conectado a | Notas |
| :-: | :--- | :--- | :--- | :--- |
| 16 | `5V` | `ESP_5V` | Cátodo de `D3` (`SS34`) + `C3`/`C9` | Protegido contra retorno hacia USB-C |
| 15 | `GND` | `GND` | Plano de tierra `F.Cu` + `B.Cu` | Tierra común |
| 14 | `3V3` | `+3V3` | `U2`/`U3` `VCC`, `J_I2C1/2`, `J_SENS_L/R`, pull-ups | Salida 3.3 V del regulador de la ESP32 |
| 13 | `GPIO4` | `R_IN2` | `U3` `AIN2` + `BIN2` | Dirección lado derecho |
| 12 | `GPIO3` | `R_IN1` | `U3` `AIN1` + `BIN1` | Dirección lado derecho |
| 11 | `GPIO2` | `SENS_R` | `J_SENS_R` pin 3 (`SR`) | Sensor piso derecho (strapping: sin pull-down) |
| 10 | `GPIO1` | `SENS_L` | `J_SENS_L` pin 3 (`SL`) | Sensor piso izquierdo (`ADC1_CH1`) |
| 9 | `GPIO0` | `VBAT_ADC` | Divisor `R3` (33 kΩ) / `R4` (10 kΩ) + `C5` (100 nF) | Lectura de batería LiPo 2S (`ADC1_CH0`) |

### Fórmula para medir batería LiPo 2S (`GPIO0`)
Con `R3 = 33 kΩ` y `R4 = 10 kΩ`:
$$V_{\text{ADC}} = V_{\text{BAT}} \times \frac{10}{33 + 10} \approx V_{\text{BAT}} \times 0.2326$$
- Con **8.4 V** (LiPo 2S cargada): `V_ADC ≈ 1.95 V` (seguro para `ESP32-C3`).
- Con **6.4 V** (límite mínimo recomendado 2S): `V_ADC ≈ 1.49 V`.

En código Arduino/ESP-IDF:
```cpp
float v_adc = analogReadMilliVolts(0) / 1000.0f;
float v_bat = v_adc * 4.30f; // (33k + 10k) / 10k
```

---

## 3. Bahía de reguladores anidada (instala SOLO UNO)

Ubicada en el centro-derecha de la placa (serigrafía `LM2596/MP1584/M360`).
El flujo es **DERECHA → IZQUIERDA**: `5V OUT+ <- IN+ VBAT` y `GND OUT- <- IN- GND`.

| Módulo | Headers | Separación horizontal (IN ↔ OUT) | Notas |
| :--- | :--- | :--- | :--- |
| **LM2596** (grande) | Externos `J_LM_*` (4× 1×2) | **38.10 mm** | Regulador clásico azul |
| **MP1584EN** (mini) | Medios `J_MP_*` (4× 1×2) | **17.78 mm** | Módulo compacto de 2 pines por esquina |
| **Mini-360** (micro) | Internos `J_M360_*` (4 pines) | **12.70 mm** | 1 pin `+` y 1 pin `-` por lado |

> **⚠️ ADVERTENCIA OBLIGATORIA ANTES DE CERRAR `J_5V_EN`:**
> 1. **NO** pongas el jumper en `J_5V_EN` ni conectes la ESP32 la primera vez.
> 2. Conecta la LiPo 2S en `J_BAT` (`BAT+` / `BAT-`) y enciende el interruptor en `J_SW`.
> 3. Mide con multímetro el voltaje en el pin `OUT+` del regulador (o el pin superior de `J_5V_EN` respecto a `GND`).
> 4. Gira el potenciómetro del regulador hasta leer exactamente **`5.00 V`** (rango seguro: 4.90–5.10 V).
> 5. Apaga `J_SW`, coloca el jumper en `J_5V_EN` y **ahora sí** monta la `ESP32-C3 SuperMini` y los `TB6612FNG`.

---

## 4. Importar en EasyEDA (si quieres editarla)

1. Abre **EasyEDA** (Standard o Pro).
2. Ve a **`File → Import → KiCad...`**.
3. Selecciona `pcb/sumo_4wd_v1.kicad_pcb`.
4. Verifica las capas (`TopLayer`, `BottomLayer`, `TopSilkLayer`, `BoardOutline`) y confirma la vista previa.
5. Si cambias pistas o footprints, vuelve a correr DRC antes de exportar Gerbers.

---

## 5. Subir a JLCPCB (Fabricación + Ensamblaje SMT)

1. Entra a **jlcpcb.com → Order now**.
2. Sube **`sumo_4wd_v1_gerbers.zip`** (`2 layers`, `1.6 mm`, `1 oz`, color de máscara a elección).
3. Activa **`PCB Assembly`**:
   - Selecciona **`Economic`** (montaje solo en capa **`Top`**).
   - Cantidad sugerida: `5` PCBs (2 o 5 ensambladas).
4. En el paso de **BOM & CPL**:
   - Sube **`jlcpcb_bom.csv`** como BOM.
   - Sube **`jlcpcb_cpl.csv`** como CPL.
5. Verifica en el listado que los **9 componentes** aparezcan como **`Basic`** (0 Extended):
   - `C14663` (100 nF 0603 ×6)
   - `C15850` (10 µF 0805 ×5)
   - `C15127` (AO3401A SOT-23-3 ×2 — protección de polaridad inversa)
   - `C8678` (SS34 SMA ×1 — diodo anti-retorno USB/5V)
   - `C2286` (LED rojo 0603 ×2 — indicadores `VBAT` y `5V`)
   - `C25779` (33 kΩ 0603 ×2)
   - `C25804` (10 kΩ 0603 ×5)
   - `C23162` (4.7 kΩ 0603 ×2)
   - `C21190` (1 kΩ 0603 ×3)
6. **Revisión visual obligatoria en el visor 3D de JLCPCB:** revisa la orientación del punto de **pin 1 / cátodo** en `Q1`, `Q2` (AO3401A), `D3` (SS34) y `D1`, `D2` (LEDs rojos). Si JLCPCB gira algún SOT-23 o diodo 90°/180°, ajústalo con el botón *Rotate* en el visor antes de pagar.

---

## 6. Checklist de soldadura manual

Cuando recibas la placa ensamblada, sigue este orden (consulta también `bom_soldar_a_mano.csv`):

1. **Capacitores electrolíticos** `C_BULK1` y `C_BULK2` (470 µF–1000 µF ≥ 16 V, diámetro 10 mm, paso 5 mm). **Respeta polaridad `+` / `-`**.
2. **Bornera `J_BAT`** (paso 5.08 mm) e interruptor `J_SW`.
3. **Headers del regulador** (solo los del módulo que vayas a usar: `J_LM_*`, `J_MP_*` o `J_M360_*`).
4. **Jumper de calibración `J_5V_EN`** (header macho 1×2; **sin poner el capuchón todavía**).
5. **Sockets hembra** para `U1` (2× 1×8), `U2` (2× 1×8) y `U3` (2× 1×8). Usa un módulo insertado temporalmente como guía para que los pines queden perfectamente paralelos antes de soldar.
   - *Nota:* Los sockets `U2`/`U3` tienen separación entre filas de **17.78 mm (0.70")** para módulos TB6612FNG rojos tipo SparkFun y clones estándar.
6. **Conectores de motores** `FL`, `RL`, `FR`, `RR` (4× 1×2).
7. **Headers de expansión** `J_I2C1`, `J_I2C2`, `J_SENS_L`, `J_SENS_R`, `J_SERVO`, `J_RC_AUX1`, `J_STBY`.
   - *Nota:* `J_STBY` es un kill-switch opcional. Abierto = motores habilitados (pull-up `R7` 10 kΩ). Puentear a `GND` = motores en standby.

---

## 7. Próximo paso — Fase 2: Chasis CAD 3D Mini-Sumo 4WD (10 × 10 cm)

Una vez que confirmes que esta PCB te sirve (o si quieres algún ajuste antes de pedirla), pasamos a diseñar el **chasis CAD 3D** para Mini-Sumo estándar (máx. 10 × 10 cm, 500 g):
- Montaje compacto para **4 motores TT amarillos** (vertical / escalonado para caber en 10×10 cm).
- **4 llantas con peso** (ej. Ø40 mm con ranuras para plomos/tuercas o aro metálico) y máxima tracción.
- **Pala/cuña delantera** al ras del piso.
- **Cuna de montaje M3** con los 4 barrenos exactos de esta PCB (`H1–H4`: `77 × 65 mm` entre centros) y hueco para la **LiPo 2S** lo más abajo posible.
