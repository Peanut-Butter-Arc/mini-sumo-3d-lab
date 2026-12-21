# Mini-Sumo 2WD Trasero Inclinado — V2 (`cad_v2_2wd/`)

Versión **de competencia con silueta de cuña inclinada a `22.0°`** (como los Mini-Sumo profesionales), usando **solo 2 motores TT traseros inclinados `-6.0°` hacia el piso** (la versión **V1 4WD** permanece intacta en `../cad/`).

---

## 1. Comparación V1 (4WD) vs V2 (2WD Cuña Inclinada)

| Característica | **V1 — 4WD (`cad/`)** | **V2 — 2WD Inclinado (`cad_v2_2wd/`)** |
| :--- | :---: | :---: |
| Silueta | Caja vertical 4WD | **Cuña continua inclinada a `22.0°`** |
| Motores amarillos TT | 4 (verticales) | **2 traseros (inclinados `-6.0°` nariz abajo)** |
| Ancho × Largo | `97.0 × 98.5 mm` | **`97.0 × 98.5 mm`** (≤ 100×100 mm) |
| Altura máxima (cola → nariz) | `82.6 mm` | **`60.0 mm` (nariz baja ~`28.5 mm`)** |
| Centro de gravedad (Z) | `30.1 mm` | **`20.5 mm` (-32% más bajo)** |
| Llantas con contrapeso | 4× `Ø40 × 14.5 mm` (2 O-rings) | **2× extra-anchas `Ø40 × 16.0 mm` (3 O-rings)** |
| Apoyo delantero | Ruedas delanteras | **2 patines integrados en la cuchilla (`Z = 0.0 mm`)** |
| Filo de cuchilla delantera | `0.8 mm` sobre el suelo | **`0.5 mm`** + carenado superior integrado |
| Compatibilidad con PCB `sumo_4wd_v1` | ✅ Horizontal (`77 × 65 mm`) | ✅ **Inclinada `22.0°` (`77 × 65 mm` exacto)** |

---

## 2. Verificación real OpenCASCADE (`gemcad_check_step`)

- **Dimensiones:** **`97.0 mm` (ancho) × `98.5 mm` (largo) × `60.0 mm` (alto)** — cumple `≤ 100 × 100 mm`.
- **Sólidos válidos:** **8 / 8**, `0` shells abiertas, `0` defectos B-Rep.
- **Interferencias:** **`0` colisiones** (`interference_free: true`, `max_interference_volume_mm3: 0.0`).
- **Conectividad:** **`1` solo ensamble conectado** (`0` piezas flotantes, `0` near-miss gaps).

---

## 3. Archivos generados en `cad_v2_2wd/`

| Archivo | Uso |
| :--- | :--- |
| `sumo_2wd_minisumo_v2_assembly.step` | Ensamble 3D a color (8 sólidos) |
| `sumo_2wd_minisumo_v2_assembly.stl` | Malla completa del ensamble |
| `print_chassis_2wd_v2.stl` | **Imprimir ×1:** chasis cuña `22°` con faldones laterales, cunas `-6°` para motores TT y 4 barrenos M3 exactos para la PCB |
| `print_front_blade_v2.stl` | **Imprimir ×1:** cuchilla delantera 97 mm con 2 patines, carenado superior + 2 puertos `VL53L0X` |
| `print_wheel_wide_40mm_v2.stl` | **Imprimir ×2:** llanta ancha `Ø40 × 16.0 mm` (**+0.15 mm** tolerancia FDM en eje TT, 6 tuercas M6, 3 ranuras O-ring) |
| `sumo_2wd_minisumo_v2_assembly_views.png` | Vista 4 paneles (frente, planta, lateral inclinada, isométrica) |
| `sumo_2wd_minisumo_v2_assembly_section_views.png` | Corte transversal `YZ` mostrando motores `-6°`, LiPo y PCB a `22°` |
| `sumo_2wd_minisumo_v2.py` | Script paramétrico `build123d` |

---

## 4. Ventajas de la geometría inclinada V2

1. **Desvía ataques frontales:** si otro sumo te golpea por delante, la rampa continua de la cuchilla y la PCB inclinada a `22°` lo hacen resbalar hacia arriba en vez de chocar contra una pared plana.
2. **Más empuje y estabilidad:** los motores TT inclinados `-6°` llevan la masa del motor y la batería bien abajo (`CG Z = 20.5 mm`).
3. **Misma PCB `sumo_4wd_v1`:** los 4 barrenos M3 de las torres inclinadas coinciden coaxialmente (`77.0 × 65.0 mm`). Une **`FL`+`RL`** en paralelo al motor izquierdo y **`FR`+`RR`** en paralelo al motor derecho para obtener **2.4 A continuos / 6.4 A pico por motor**.

---

## 5. Impresión 3D y lastre recomendado

- **Material:** PETG o PLA+, capa `0.20 mm`, **4 perímetros**, `40%` relleno gyroid en chasis y `60–80%` en cuchilla y llantas.
- **Soportes:** solo debajo de los dos voladizos traseros del chasis (`Z = 46–55 mm`). Las llantas se imprimen con los 6 huecos M6 hacia arriba (**sin soportes**).
- **Peso en llantas y lastre (objetivo 475–495 g):**
  - **12× tuercas M6** (6 por rueda trasera ≈ ~30 g) + **6× O-rings** (3 por rueda).
  - **Lámina de acero o plomo** detrás de las cajas TT y en el piso delantero/bajo los cilindros de motor para lograr un balance aproximado **70% atrás / 30% al frente**.
  - **Opcional:** atornilla una lámina fina de acero inoxidable en los 3 barrenos M3 del frente (`Y = 93 mm`) como filo metálico.
