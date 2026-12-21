# Mini-Sumo V3 — 4WD con `pcb_v2` y Garras Engranadas (`1× MG90S`)

Evolución del Mini-Sumo **4WD** (`cad/`, intacto) diseñada específicamente para aprovechar la nueva placa compacta doble cara **`pcb_v2` (`94.0 × 36.0 mm`)** y liberar todo el frente para un **sistema de garras dentadas** movido por **1 solo servo `MG90S`** mediante un **tren de 4 engranajes involuta**.

---

## 1. Medidas y verificación B-Rep (`OpenCASCADE`)

| Pose | Ancho (`X`) | Largo (`Y`) | Alto (`Z`) | Notas |
| :--- | :---: | :---: | :---: | :--- |
| **Cerrado (`0°`, salida)** | **`97.00 mm`** | **`99.67 mm`** | `95.00 mm` | **Cumple caja `≤ 100 × 100 mm`** (brazos `54 mm` plegados atrás) |
| **Abierto (`72°`, captura)** | **`152.38 mm`** | `117.62 mm` | `95.00 mm` | Boca amplia para rodear al oponente más chico |
| **Sujetando (`106°`, agarre)** | **`128.13 mm`** | **`131.04 mm`** | `95.00 mm` | **5 dientes** por garra que enganchan y jalan hacia la cuchilla |

- **Auditoría exacta de interferencias:** **`0` colisiones** (`0.00 mm³`) en las 21 parejas críticas (`pcb_v2`, `MP1584EN`, `C_BULK1/2`, 4 motores TT, `MG90S`, 4 engranajes `G1–G4`, cuchilla, llantas y garras en cerrado/abierto/sujetando).
- **Por qué encaja perfecto `pcb_v2`:** la placa `94 × 36 mm` va centrada en `Y = 49.0 mm` (girada `180°` en `Z`), de modo que `MP1584EN` y **`C_BULK1/2`** caen justo en el **hueco vacío central de `25.0 mm`** (`Y = 32.5..57.5 mm`) entre las latas de los motores delanteros y traseros, con `≥ 4.0 mm` de holgura.

---

## 2. Sistema de 1 servo + 4 engranajes + garras

- **Servo:** `1× MG90S` (piñonería metálica, `1.8 kg·cm @ 4.8 V`, alimentado desde `J_SERVO` de `pcb_v2` usando el buck **`MP1584EN`** + `C_BULK2 = 1000 µF`).
- **Tren de engranajes involuta imprimibles:**
  - Módulo `m = 1.0 mm`, `z = 12` dientes, ángulo de presión `20°`, holgura lateral `0.16 mm` (*backlash*), ancho `4.6 mm`.
  - Distancia entre centros: `CD = 12.0 mm` → ejes en **`X = -18, -6, +6, +18 mm`**, `Y = 88.2 mm`.
  - `G2` (`X = -6 mm`) va acoplado al eje del `MG90S`; `G1` y `G4` giran **en sentidos opuestos y sincronizados** (`+θ` / `−θ`).
  - **Fase de montaje:** alternar `15° / 0° / 15° / 0°` (`G1` y `G3` desfasados medio paso respecto a `G2` y `G4`).
  - **Soporte a doble cortante (*double-shear*):** puente trasero en `C` con ejes `M3` (`Ø3 mm`) que atraviesan la tapa superior para que los impactos frontales no rompan el eje del servo.

---

## 3. Archivos en `cad_v3_4wd_garras/`

| Archivo | Uso |
| :--- | :--- |
| `sumo_4wd_v3_garras_stowed.step` | Ensamble cerrado (`97.0 × 99.7 mm`) |
| `sumo_4wd_v3_garras_open.step` | Ensamble con garras abiertas (`68°`) |
| `sumo_4wd_v3_garras_clamped.step` | Ensamble sujetando (`102°`) |
| `print_chassis_4wd_v3.stl` | Chasis principal con puente en `C` y torres `M3` (`87 × 29 mm`) |
| `print_front_blade_v3.stl` | Cuchilla frontal (reutiliza filo de acero + 3× `M3`) |
| `print_claw_left_v3.stl` / `print_claw_right_v3.stl` | Garras curvas dentadas |
| `print_gear_12t_m1.stl` | Imprimir **4×** (en PETG/PLA+ al `100%` relleno, boquilla `0.4 mm`) |
| `views_stowed.png` / `views_open.png` / `views_clamped.png` / `section_cut.png` | Renders 4 vistas y corte interno |
| `sumo_4wd_v3_garras.py` | Script paramétrico generador (Build123d) |

> **Nota sobre llantas y peso:** reutiliza las **4 llantas de silicón Ø40 × 14.5 mm** de `cad_llantas_silicon/`. Ajusta lastre (tuercas `M5`/`M6` o plomos) para no exceder **`500 g`** totales (suma ~`35–45 g` por el `MG90S`, engranajes, pines `M3` y garras).
> **Regla de competencia:** en la mayoría de torneos Mini-Sumo el robot debe entrar en `100 × 100 mm` al inicio (cumple en `0°`) y el despliegue está permitido tras los 5 s iniciales; verifica el reglamento de tu categoría antes de competir.
