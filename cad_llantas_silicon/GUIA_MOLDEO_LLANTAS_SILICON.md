# Llantas de Goma / Silicón Colado y Moldes de 3 Piezas (V1 + V2)

Sistema **imprimible en 3D sin soportes** para fabricar tus propias llantas de competencia (**Ø40.0 mm**, elastómero **Shore 20A–30A**) directamente compatibles con **ambos robots Mini-Sumo**:

- **V1 — 4WD (`14.5 mm` de ancho):** encaja directo en [cad/](../cad/) (`print_wheel_weighted_40mm.stl` queda reemplazable).
- **V2 — 2WD Inclinado (`16.0 mm` de ancho):** encaja directo en [cad_v2_2wd/](../cad_v2_2wd/) (`print_wheel_wide_40mm_v2.stl` queda reemplazable).

---

## 1. Verificación real OpenCASCADE (`gemcad_check_step`)

| Kit | Ensamble | Ancho | Volumen silicón / llanta | Peso silicón (~1.1 g/cm³) | Auditoría B-Rep / Colisiones |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **V1 (4WD)** | `v1_4wd_silicone_wheel_mold_assembly.step` | **14.5 mm** | `5.78 cm³` | **~6.4 g** | ✅ `5/5` válidos, `0` colisiones, `1` comp. |
| **V2 (2WD)** | `v2_2wd_silicone_wheel_mold_assembly.step` | **16.0 mm** | `6.34 cm³` | **~7.0 g** | ✅ `5/5` válidos, `0` colisiones, `1` comp. |

**Seguridad de paredes alrededor de las 6 tuercas M5 (en ambos rines):**
- Pared exterior hacia la raíz del diente: **`1.07 mm`**
- Rayos / separación entre bolsillos M5: **`1.60 mm`**
- Pared interior hacia el eje plano TT: **`2.90 mm`**

---

## 2. Qué archivos STL imprimir (0 soportes)

### Para **V1 — 4WD (`Ø40.0 × 14.5 mm`)**
- [v1_print_rim_14_5mm.stl](v1_print_rim_14_5mm.stl) → imprimir **×4** (ya incluye **`+0.15 mm`** de tolerancia FDM en el eje plano del motor TT)
- [v1_print_mold_base_14_5mm.stl](v1_print_mold_base_14_5mm.stl) → imprimir **×1** (ya incluye **`-0.10 mm`** en el centrador TT para desmoldar fácil)
- [v1_print_mold_shell_half_14_5mm.stl](v1_print_mold_shell_half_14_5mm.stl) → imprimir **×2** (las dos mitades son idénticas)

### Para **V2 — 2WD Inclinado (`Ø40.0 × 16.0 mm`)**
- [v2_print_rim_16_0mm.stl](v2_print_rim_16_0mm.stl) → imprimir **×2** (con **`+0.15 mm`** de tolerancia FDM en eje TT)
- [v2_print_mold_base_16_0mm.stl](v2_print_mold_base_16_0mm.stl) → imprimir **×1** (con **`-0.10 mm`** en el centrador TT)
- [v2_print_mold_shell_half_16_0mm.stl](v2_print_mold_shell_half_16_0mm.stl) → imprimir **×2**

### Parámetros FDM recomendados
- **Rines:** **PETG** o **PLA+**, capa `0.20 mm`, **4 perímetros**, relleno `60–100%`, **sin soportes** (caras con los 6 huecos M5 hacia arriba).
- **Moldes (base + 2 mitades):** **PLA** o **PETG**, capa `0.16–0.20 mm` (mejor acabado exterior de la banda), **3–4 perímetros**, `25–30%` relleno, **sin soportes**.

---

## 3. Cómo vaciar las llantas paso a paso

### Elastómeros recomendados (dureza **Shore 20A–30A**)
- **Mejor agarre de torneo:** poliuretano **VytaFlex 20 / 30** o silicón de platino **Dragon Skin 20 / 30** (también sirve **silicón RTV-2** bicomponente Shore 20A–30A).
- **Cantidad total a mezclar:**
  - Para **4 llantas V1 (`14.5 mm`)**: ~**30 g** (incluye ~20% extra para mermas).
  - Para **2 llantas V2 (`16.0 mm`)**: ~**18 g**.
- **Opción económica casera:** silicón RTV neutro de cartucho (sin fungicida) compactado poco a poco con espátula húmeda en agua jabonosa dentro del molde bien aceitado.

### Procedimiento
1. **Aplica desmoldante** (spray de silicón seco, vaselina muy fina o cera) en el interior de las 2 mitades del molde y sobre la base. **NO pongas desmoldante en los dientes del rin** (al contrario: límpialos con alcohol isopropílico para máxima adherencia).
2. **Ensambla el molde:** encaja las 2 mitades dentro del anillo guía de la base y apriétalas con **2 tornillos M3 × 16 mm + tuerca** en las orejas laterales.
3. **Coloca el rin:** encaja `toothed_rim` sobre el perno central de doble plano de la base (queda centrado al milímetro y sella el barreno para que no se escape el silicón).
   - *Tip:* los **12 dientes + 12 canales radiales + ranura central de 3.2 mm** traban la goma contra giro y contra despegado lateral.
4. **Mezcla y vacía despacio:** vierte en un solo punto fino alrededor de la cavidad de **3.0 mm** entre el rin y el molde hasta quedar al ras de la cara superior del rin (`2.0 mm` debajo del labio del molde).
5. **Saca burbujas:** da pequeños golpecitos a la base contra la mesa durante 1–2 minutos (o cámara de vacío si tienes).
6. **Cura completo:** respeta el tiempo de la ficha técnica (normalmente 4–24 h según la marca).
7. **Desmolde sin desgarros:** quita los 2 tornillos M3, separa las dos mitades lateralmente y saca la llanta del perno central. Recorta cualquier rebaba fina con navaja.
8. **Instala el contrapeso:** presiona/pega **6 tuercas hexagonales de acero M5** en cada rin (24 tuercas en V1, 12 tuercas en V2).
9. **Limpieza antes de pelear:** pasa **cinta adhesiva (masking tape)** por la banda de goma antes de cada round para quitar el polvo del dohyo — recupera todo el agarre pegajoso al instante.
