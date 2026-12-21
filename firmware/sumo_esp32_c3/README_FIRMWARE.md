# Firmware ESP32-C3 SuperMini — Mini-Sumo V1 (4WD) y V2 (2WD Inclinado)

Firmware listo para cargar en la placa portadora **`sumo_4wd_v1`**. Incluye **todas las protecciones derivadas de nuestra simulación física y eléctrica**.

## 1. Protecciones incluidas
- **Rampa suave `180 ms` + *deadtime* `40 ms`** al cambiar de sentido: reduce el pico de inversión brusca en V1 de **`9.95 A` → `7.02 A`** (bajo el límite de `8.0 A` de `2× AO3401A`) y cuida los engranes plásticos TT.
- **Corte automático de batería LiPo 2S (`< 6.40 V`)** usando el divisor `R3=33 kΩ / R4=10 kΩ` en `GPIO0` (se ignora automáticamente cuando solo conectas USB en el banco `< 3.0 V`).
- **Watchdog Wi-Fi RC (`600 ms`)**: si se pierde la conexión del celular, el robot frena solo.
- **Límite de *stall* continuo**: `10 s` en V1 (cuida el `TB6612FNG` contra *thermal shutdown*) y `20 s` en V2 (2 canales en paralelo).

## 2. Seleccionar tu robot (`config.h`)
Abre [`config.h`](file:///c:/Users/Rulis/Downloads/PLACAS%20V2027/firmware/sumo_esp32_c3/config.h) y activa una sola línea:
```cpp
#define ROBOT_PROFILE_V2_2WD   // V2: 2WD Inclinado (canales TB6612 en paralelo)
// #define ROBOT_PROFILE_V1_4WD // V1: 4WD (4 motores TT)
```

## 3. Cómo cargar (Arduino IDE o PlatformIO)
### Arduino IDE
1. Instala **esp32 by Espressif Systems** en el Gestor de Tarjetas.
2. Selecciona **`ESP32C3 Dev Module`** y activa **`USB CDC On Boot: Enabled`**.
3. Abre [`sumo_esp32_c3.ino`](file:///c:/Users/Rulis/Downloads/PLACAS%20V2027/firmware/sumo_esp32_c3/sumo_esp32_c3.ino) y presiona **Subir**.

### PlatformIO
```powershell
cd "c:\Users\Rulis\Downloads\PLACAS V2027\firmware\sumo_esp32_c3"
pio run -t upload
pio device monitor -b 115200
```

## 4. Cómo controlarlo
- **Por Wi-Fi desde el celular o PC**: conéctate a la red **`MiniSumo-V2-2WD`** (o `MiniSumo-V1-4WD`), contraseña **`sumo2027`**, y abre **`http://192.168.4.1`**.
- **Por USB-C Serial (`115200 baud`)**: comandos `F`, `B`, `L`, `R`, `S`, `M <izq> <der>` (ej. `M 80 -80`), `RC`, `AUTO`, `STATUS`.

> **⚠️ Recordatorio de seguridad en banco:** calibra el módulo buck (`MP1584EN` o `LM2596`) exactamente a **`5.00–5.05 V`** con multímetro **ANTES** de colocar el jumper `J_5V_EN` y la ESP32-C3.
