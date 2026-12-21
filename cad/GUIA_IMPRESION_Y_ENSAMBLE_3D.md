# Mini-Sumo 4WD — Guía de Impresión 3D y Ensamble (`10 × 10 cm`)

Ensamble CAD paramétrico 3D diseñado en **`build123d` / OpenCASCADE** para cumplir con la categoría **Mini-Sumo estándar (máx. 100 × 100 mm, 500 g)** integrando la PCB **`sumo_4wd_v1`** de la Fase 1.

---

## 1. Verificación dimensional y de ensamble (OpenCASCADE)

| Parámetro | Valor | Límite Mini-Sumo | Estado |
| :--- | :---: | :---: | :---: |
| Ancho total (`X`, de rueda a rueda / cuchilla) | **97.0 mm** | ≤ 100.0 mm | ✅ Cumple (3.0 mm margen) |
| Largo total (`Y`, defensa trasera → filo cuchilla) | **98.5 mm** | ≤ 100.0 mm | ✅ Cumple (1.5 mm margen) |
| Altura total (`Z`, suelo → cara sup. PCB) | **82.6 mm** | Libre | ✅ |
| Holgura bajo chasis | **4.0 mm** | — | ✅ |
| Filo delantero de la cuchilla | **0.8 mm** sobre el piso (~35°) | — | ✅ |
| Interferencias / colisiones (12 sólidos) | **0 colisiones** | 0 | ✅ `interference_free` |
| Conectividad mecánica | **1 componente** (0 piezas flotantes) | 1 | ✅ `mechanically_connected` |
| Validez B-Rep (`gemcad_check_step`) | **12 / 12 sólidos válidos**, 0 shells abiertas | 12 / 12 | ✅ `passed` |

---

## 2. Archivos CAD en `cad/`

| Archivo | Descripción |
| :--- | :--- |
| `sumo_4wd_minisumo_assembly.step` | Ensamble completo a color (12 sólidos) para abrir en CAD o visor 3D |
| `sumo_4wd_minisumo_assembly.stl` | Malla completa del robot ensamblado |
| `print_chassis_main.stl` | **Pieza imprimible 1:** chasis principal + bahía LiPo + contrapesos + torres PCB |
| `print_front_blade_wedge.stl` | **Pieza imprimible 2:** cuchilla / cuña delantera completa (97.0 mm) |
| `print_wheel_weighted_40mm.stl` | **Pieza imprimible 3 (imprimir ×4):** llanta Ø40 × 14.5 mm con **+0.15 mm** de tolerancia FDM en el eje plano del motor TT y 6 huecos para tuercas M6 |
| `sumo_4wd_minisumo_assembly_views.png` | Vista ortográfica + isométrica de 4 paneles |
| `sumo_4wd_minisumo_assembly_section_views.png` | Corte transversal `YZ` mostrando motores, batería LiPo 2S, túnel de lastre y altura de la PCB |
| `sumo_4wd_minisumo.py` | Script paramétrico generador (`build123d`) |

---

## 3. Configuración recomendada de impresión 3D (FDM)

- **Material:** **PLA+** o **PETG** (el PETG resiste mejor impactos secos en combates de sumo).
- **Altura de capa:** `0.20 mm` (boquilla `0.4 mm`).
- **Perímetros / paredes:** `4` (1.6 mm sólidos para aguantar choques).
- **Relleno (infill):**
  - `chassis_main`: **40% gyroid**
  - `front_blade_wedge`: **60–80%** (mayor rigidez y peso al frente)
  - `wheel_weighted_40mm` (×4): **60–100%**
- **Soportes:**
  - `print_chassis_main.stl`: **sí, solo en voladizos** (debajo de los 4 brazos superiores que sostienen la PCB en `Z = 74–81 mm` y el techo del túnel inferior de lastre).
  - `print_front_blade_wedge.stl`: imprimir con la **base plana trasera apoyada** o en orientación natural (casi sin soportes).
  - `print_wheel_weighted_40mm.stl` (×4): imprimir **con la cara exterior hacia arriba** (los 6 huecos hexagonales M6 mirando hacia arriba → **sin soportes**).

---

## 4. Tornillería, agarre y distribución de peso (objetivo ~490 g)

### Peso en las llantas (máxima tracción y empuje)
- **24× tuercas hexagonales de acero M6** (6 por llanta, encajadas a presión/pegamento epóxico en los 6 bolsillos de Ø26 mm BCD de cada `wheel_weighted_40mm`).
  - Aportan aprox. **~60 g** concentrados directamente en las 4 ruedas para aumentar la fuerza normal sin sobrecargar los ejes.
- **8× O-rings / ligas de silicona** (2 por llanta, colocados en las 2 ranuras radiales de `2.5 × 1.5 mm`) o bandas de goma/silicón antideslizante cortadas de guante o cámara.
- **4× tornillos M2.5 × 8–10 mm** para fijar cada rueda al centro del eje del motor TT.

### Lastre bajo en el chasis (centro de gravedad mínimo)
- **Túnel central inferior** (`X ∈ [-10, +10] mm`, `Y ∈ [12, 68] mm`, `Z ∈ [5.5, 12.0] mm`, debajo de la bandeja de la LiPo 2S): ideal para barras de plomo, láminas de acero o monedas/tuercas pegadas con silicón caliente o epóxico.
- **2× cavidades laterales entre ejes** (`X ∈ [±12.2, ±31.0] mm`, `Y ∈ [36.75, 53.25] mm`): ideales para más contrapeso justo en el centro longitudinal del robot.

### Cuchilla delantera y PCB
- **3× tornillos M3 × 10 mm + tuercas** para fijar `front_blade_wedge` al frente del chasis (`Y = 79.75 mm`).
- **Opcional — filo metálico:** 3× barrenos avellanados M3 (`X = -32, 0, +32 mm`, `Y = 93.0 mm`) para atornillar una lámina de acero inoxidable o navaja de cutter sin filo lateral como cuchilla rasante.
- **4× tornillos M3 × 8–10 mm** para fijar la PCB **`sumo_4wd_v1`** (`77.0 × 65.0 mm` entre centros) en las 4 torres superiores (`Z = 81.0 mm`, con `3.0 mm` de luz libre sobre los motores TT).
- **8× tornillos M3 × 10 mm** (2 por motor TT) en las paredes laterales exteriores.
- **Sensores listos:**
  - Frente de la cuchilla: **2× puertos `VL53L0X`** (`X = ±17.5 mm`, `Z = 21.5 mm`) conectados a `J_I2C1` y `J_I2C2`.
  - Piso delantero del chasis: **2× ventanas** (`X = ±6.0 mm`, `Y = 74.8 mm`) para sensores de línea/borde (`SENS_L`, `SENS_R`).

---

## 5. Orden sugerido de armado

1. Encaja y pega **6 tuercas M6** en cada una de las 4 llantas; coloca los 8 O-rings/bandas de silicona.
2. Inserta los **4 motores TT amarillos** verticalmente en las 4 cunas (eje hacia afuera por los barrenos de Ø10 mm) y sujétalos con tornillos M3.
3. Coloca el **lastre** en el túnel inferior (debajo de la bandeja de batería) y en los 2 bolsillos laterales entre ejes; pesa el conjunto completo para quedar entre **470 g y 495 g** con batería y PCB.
4. Monta las **4 llantas** sobre los ejes TT y asegura con tornillo central M2.5.
5. Atornilla la **cuchilla delantera** con 3× M3 y monta los sensores `VL53L0X` / sensores de piso.
6. Coloca la **batería LiPo 2S** en la bandeja central (`Z = 14 mm`) con velcro o cincho.
7. Pasa los cables hacia arriba, atornilla la **PCB `sumo_4wd_v1`** en las 4 torres M3 y conecta `FL`, `RL`, `FR`, `RR`, `J_BAT` y sensores siguiendo [PINOUT_Y_ARMADO.md](../pcb/PINOUT_Y_ARMADO.md).
