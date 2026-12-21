# Mini-Sumo V3 — 2WD Inclinado con `pcb_v2` y Alas Engranadas (`1× MG90S`)

Evolución del Mini-Sumo **2WD inclinado** (`cad_v2_2wd/`, intacto) diseñada para aprovechar la placa compacta doble cara **`pcb_v2` (`94.0 × 36.0 mm`)**, reducir la altura total (`67.0 → 61.4 mm`) y liberar toda la nariz frontal para un **par de alas laterales de barrido** movidas por **1 solo servo `MG90S`** con un **tren de 4 engranajes involuta**.

---

## 1. Medidas y verificación B-Rep (`OpenCASCADE`)

| Pose | Ancho (`X`) | Largo (`Y`) | Alto (`Z`) | Notas |
| :--- | :---: | :---: | :---: | :--- |
| **Cerrado (`0°`, salida)** | **`97.00 mm`** | **`99.66 mm`** | **`61.40 mm`** | **Cumple caja `≤ 100 × 100 mm`** (`−5.6 mm` de altura vs V2) |
| **Abierto (`62°`, despliegue)** | **`132.85 mm`** | `112.8 mm` | `61.40 mm` | Pared frontal en `V` para bloquear flanqueos |

- **Auditoría exacta de interferencias:** verifica **`0` colisiones** (`0.00 mm³`) entre `pcb_v2`, `MP1584EN`, `C_BULK1/2`, los 2 motores TT inclinados `−6°`, las llantas traseras anchas de silicón (`Ø40 × 16 mm`), `MG90S`, los 4 engranajes `G1–G4`, la cuchilla frontal y ambas alas en pose cerrada y desplegada.
- **Montaje optimizado de `pcb_v2`:** inclinada **`20°`** sobre la zona media (`Y_centro = 48.0 mm`, barrenos `M3` `87 × 29 mm`) — **libre de las llantas traseras** (`Y ≤ 40.5 mm`) y colocando los `C_BULK1/2` **acostados (`90°`, `10 mm`)** por encima de las latas de los motores con holgura limpia.

---

## 2. Sistema de 1 servo + 4 engranajes + alas

- **Servo:** `1× MG90S` (piñonería metálica, `1.8 kg·cm @ 4.8 V`, conectado a `J_SERVO` de `pcb_v2` con buck **`MP1584EN`** + `C_BULK2 = 1000 µF`).
- **Tren de engranajes involuta imprimibles:**
  - Módulo `m = 1.0 mm`, `z = 12` dientes, ángulo de presión `20°`, holgura lateral `0.16 mm` (*backlash*), ancho `4.6 mm`.
  - Distancia entre centros: `CD = 12.0 mm` → ejes en **`X = -18, -6, +6, +18 mm`**, `Y = 85.0 mm`.
  - `G2` (`X = -6 mm`) se acopla al servo; `G1` y `G4` accionan las alas izquierda y derecha **en sentidos opuestos y sincronizados** (`−θ` / `+θ`).
  - **Fase de montaje:** alternar `15° / 0° / 15° / 0°`.
  - **Soporte a doble cortante (*double-shear*):** puente trasero en `C` con laterales 100% abiertos para permitir barrido libre de `0°` a `120°`.

---

## 3. Archivos en `cad_v3_2wd_alas/`

| Archivo | Uso |
| :--- | :--- |
| `sumo_2wd_v3_alas_stowed.step` | Ensamble cerrado (`97.0 × 99.7 × 61.4 mm`) |
| `sumo_2wd_v3_alas_deployed.step` | Ensamble con alas abiertas (`62°`, `132.9 mm` de ancho) |
| `print_chassis_2wd_v3.stl` | Chasis inclinado `20°` con puente en `C` y torres `M3` (`87 × 29 mm`) |
| `print_front_blade_v3.stl` | Cuchilla frontal con 2 patines (`Z = 0`) + filo metálico `3× M3` |
| `print_wing_left_v3.stl` / `print_wing_right_v3.stl` | Alas laterales de barrido |
| `print_gear_12t_m1.stl` | Imprimir **4×** (PETG/PLA+ al `100%` relleno, boquilla `0.4 mm`) |
| `views_stowed.png` / `views_deployed.png` / `section_cut.png` | Renders 4 vistas y corte interno |
| `sumo_2wd_v3_alas.py` | Script paramétrico generador (Build123d) |

> **Nota sobre capacitores y peso:** monta `C_BULK1/2` **acostados (`90°`)** bajo `U3` para mantener `10 mm` de altura libre bajo la PCB inclinada. Reutiliza las **2 llantas anchas de silicón `Ø40 × 16 mm`** de `cad_llantas_silicon/` y ajusta el lastre para quedar bajo **`500 g`**.
> **Regla de competencia:** cumple `100 × 100 mm` en pose cerrada (`0°`); verifica si tu categoría permite desplegar alas después de los 5 s iniciales.
