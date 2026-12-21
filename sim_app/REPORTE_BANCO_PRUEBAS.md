# Reporte de Banco de Pruebas — Mini-Sumo 3D Lab (MuJoCo 4.2.0)

Ensayos repetibles **sin IA aleatoria** usando mallas convexas STL reales de los 3 CAD (`V1`: 17 hulls, `V2`: 15 hulls, `Mark 8.4`: 14 hulls + 2 alas articuladas con servo MG90S `1.8 kg·cm`).

> Nota de modelo: motor/batería/puente H usan ODE acoplada a 1 kHz (no SPICE con parásitos). Calibra `μ`, masa en báscula, `R_a` y `R_int` en el panel del simulador con tus mediciones reales.

## 1. Empuje estático (celda de carga virtual) y arranque 0–1.0 s

| Robot | Compuesto | μ | Masa (g) | Empuje sostenido (N) | Pico (N) | Slip (%) | I_BAT (A) | VPROT (V) | 0.5 s (mm) | 1.0 s (mm) | Pitch máx (°) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| V1 4WD | pla_smooth | 0.35 | 500.0 | **1.76** | 11.28 | 94 | 1.55 | 7.83 | 174.5 | 401.1 | 0.0 |
| V1 4WD | tpu_95a | 0.65 | 500.0 | **3.39** | 11.45 | 94 | 1.89 | 7.79 | 175.3 | 401.9 | 0.0 |
| V1 4WD | rubber_oring | 0.95 | 500.0 | **5.33** | 11.77 | 97 | 2.42 | 7.74 | 175.3 | 401.9 | 0.0 |
| V1 4WD | silicone_30a | 1.25 | 500.0 | **7.43** | 12.08 | 92 | 2.09 | 7.77 | 175.3 | 401.9 | 0.0 |
| V1 4WD | silicone_20a | 1.45 | 500.0 | **9.21** | 12.25 | 83 | 2.62 | 7.72 | 175.3 | 401.8 | 0.0 |
| V1 4WD | silicone_15a | 1.65 | 500.0 | **11.55** | 12.87 | 96 | 3.14 | 7.66 | 175.2 | 401.8 | 0.0 |
| V2 2WD | pla_smooth | 0.35 | 496.0 | **1.34** | 7.29 | 100 | 0.79 | 7.91 | 168.6 | 396.2 | 0.2 |
| V2 2WD | tpu_95a | 0.65 | 496.0 | **2.40** | 6.32 | 98 | 1.27 | 7.86 | 172.2 | 399.4 | 0.1 |
| V2 2WD | rubber_oring | 0.95 | 496.0 | **3.45** | 6.48 | 97 | 1.38 | 7.85 | 172.2 | 399.4 | 0.1 |
| V2 2WD | silicone_30a | 1.25 | 496.0 | **4.50** | 6.57 | 95 | 1.44 | 7.84 | 172.2 | 399.3 | 0.1 |
| V2 2WD | silicone_20a | 1.45 | 496.0 | **5.06** | 6.78 | 97 | 1.48 | 7.84 | 172.2 | 399.3 | 0.1 |
| V2 2WD | silicone_15a | 1.65 | 496.0 | **5.78** | 8.00 | 98 | 1.53 | 7.83 | 172.2 | 399.2 | 0.1 |
| Mark 8.4 | pla_smooth | 0.35 | 457.0 | **1.20** | 6.24 | 100 | 1.58 | 7.83 | 227.0 | 556.6 | 2.5 |
| Mark 8.4 | tpu_95a | 0.65 | 457.0 | **2.16** | 12.66 | 97 | 1.88 | 7.80 | 249.8 | 578.9 | 2.4 |
| Mark 8.4 | rubber_oring | 0.95 | 457.0 | **3.14** | 11.67 | 100 | 1.78 | 7.81 | 250.2 | 579.4 | 2.4 |
| Mark 8.4 | silicone_30a | 1.25 | 457.0 | **4.11** | 12.62 | 100 | 2.30 | 7.75 | 250.1 | 579.2 | 2.4 |
| Mark 8.4 | silicone_20a | 1.45 | 457.0 | **4.75** | 12.81 | 100 | 1.98 | 7.79 | 250.1 | 579.1 | 2.4 |
| Mark 8.4 | silicone_15a | 1.65 | 457.0 | **5.35** | 27.63 | 100 | 2.66 | 7.71 | 250.1 | 579.0 | 2.4 |

## 2. Despliegue físico de alas Mark 8.4 (MG90S real 0.177 N·m)

- **Libre (sin obstáculo)**: ángulo final = `90.1°`, desplazamiento lateral por reacción sólida = **`0.0 mm`**, torque servo pico = `1.80 kg·cm` (`ncon=12`)
- **Bloqueada (obstáculo derecho)**: ángulo final = `90.1°`, desplazamiento lateral por reacción sólida = **`33.3 mm`**, torque servo pico = `1.80 kg·cm` (`ncon=12`)
