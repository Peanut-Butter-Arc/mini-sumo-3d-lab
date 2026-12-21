# Mini-Sumo V3 — 2WD Brazos Arriba + Cuchillas Laterales (`1× MG90S`)

Mini-Sumo **2WD inclinado** (`20°`) con **`pcb_v2` (`94.0 × 36.0 mm`)** y un **tren de 4 engranajes involuta en eje longitudinal `Y`** (`m = 1.0, z = 12, CD = 12 mm`) accionado por **`1× MG90S`**: los brazos arrancan **verticalmente hacia arriba** dentro de la caja `10 × 10 cm` y al activarse abren **2 cuchillas laterales biseladas** hasta **`152.0 mm` de ancho**.

| Pose | Ancho (`X`) | Largo (`Y`) | Alto (`Z`) |
| :--- | :---: | :---: | :---: |
| **Cerrado (`0°`, salida)** | **`97.00 mm`** | **`99.66 mm`** | `91.50 mm` |
| **Desplegado (`90°`, cuchillas)** | **`152.00 mm`** | **`99.66 mm`** | `64.17 mm` |

- **Servo:** `1× MG90S` montado longitudinalmente (`J_SERVO` de `pcb_v2` con buck `MP1584EN` + `C_BULK2 = 1000 µF`).
- **Archivos:** `sumo_2wd_v3_arriba_stowed.step`, `sumo_2wd_v3_arriba_deployed.step`, STLs imprimibles (`print_chassis_2wd_v3_arriba.stl`, `print_front_blade_v3_arriba.stl`, `print_arm_left_up.stl`, `print_arm_right_up.stl`, `print_side_blade_left.stl`, `print_side_blade_right.stl`, `print_gear_12t_m1.stl` ×4), y renders (`views_stowed.png`, `views_deployed.png`, `section_cut.png`).
