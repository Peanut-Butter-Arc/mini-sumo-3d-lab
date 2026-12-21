/**
 * SUMO 4WD V1 / V2 — Firmware ESP32-C3 SuperMini
 *
 * Incluye:
 *  1. Controlador de motores TB6612FNG no bloqueante con RAMPA SUAVE (180 ms)
 *     y TIEMPO MUERTO al invertir (40 ms) para proteger AO3401A y engranes TT.
 *  2. Monitor de batería LiPo 2S por ADC (GPIO0, divisor 33k/10k) con aviso
 *     y corte automático (< 6.40 V, ignorado cuando solo hay USB en banco).
 *  3. Punto de acceso Wi-Fi propio + Panel Web de control remoto en:
 *        http://192.168.4.1
 *     (modo RC Web, Autónomo Mini-Sumo y Paro de emergencia + telemetría JSON).
 *  4. Control simultáneo por USB-C Serial (115200 baud):
 *        F | B | L | R | S | M <-100..100> <-100..100> | RC | AUTO | STATUS
 *  5. Máquina de estados autónoma (5 s reglamentarios + evasión de borde
 *     TCRT5000 en GPIO1/GPIO2 + hook opcional para sensores VL53L0X por I2C).
 *
 * Compatible con Arduino-ESP32 v2.x y v3.x (PlatformIO o Arduino IDE).
 */

#include <Arduino.h>
#include <WiFi.h>
#include <WebServer.h>
#include <Wire.h>
#include "config.h"

// ── Compatibilidad LEDC Arduino-ESP32 v2.x / v3.x ────────────────────────
static void pwmInit(int pin, int ch) {
#if defined(ESP_ARDUINO_VERSION_MAJOR) && ESP_ARDUINO_VERSION_MAJOR >= 3
  (void)ch;
  ledcAttach(pin, PWM_FREQ_HZ, PWM_RES_BITS);
  ledcWrite(pin, 0);
#else
  ledcSetup(ch, PWM_FREQ_HZ, PWM_RES_BITS);
  ledcAttachPin(pin, ch);
  ledcWrite(ch, 0);
#endif
}

static void pwmSet(int pin, int ch, int duty) {
  duty = constrain(duty, 0, PWM_MAX_VAL);
#if defined(ESP_ARDUINO_VERSION_MAJOR) && ESP_ARDUINO_VERSION_MAJOR >= 3
  (void)ch;
  ledcWrite(pin, duty);
#else
  ledcWrite(ch, duty);
#endif
}

// ── Controlador de Motor con Rampa Suave + Deadtime al Invertir ──────────
class MotorChannel {
public:
  MotorChannel(int pinPwm, int pinIn1, int pinIn2, int ledcCh, int sign)
    : _pinPwm(pinPwm), _pinIn1(pinIn1), _pinIn2(pinIn2), _ch(ledcCh), _sign(sign) {}

  void begin() {
    pinMode(_pinIn1, OUTPUT);
    pinMode(_pinIn2, OUTPUT);
    digitalWrite(_pinIn1, LOW);
    digitalWrite(_pinIn2, LOW);
    pwmInit(_pinPwm, _ch);
  }

  void setTarget(float norm) { // -1.0 .. +1.0
    _target = constrain(norm * MAX_DUTY_SCALE, -1.0f, 1.0f);
  }

  void forceStop() {
    _target = 0.0f;
    _current = 0.0f;
    _deadtimeUntil = 0;
    applyHardware(0.0f);
  }

  void update(uint32_t nowMs) {
    if (_lastMs == 0) {
      _lastMs = nowMs;
      return;
    }
    uint32_t dtMs = nowMs - _lastMs;
    if (dtMs == 0) return;
    _lastMs = nowMs;

    if (nowMs < _deadtimeUntil) {
      applyHardware(0.0f);
      return;
    }

    const float maxStep = (float)dtMs / (float)RAMP_TIME_MS;
    const float prev = _current;
    float desired = _target;

    // Si cruza cero en sentido opuesto, primero frenamos a 0 y metemos deadtime
    if ((prev > 0.02f && desired < -0.02f) || (prev < -0.02f && desired > 0.02f)) {
      desired = 0.0f;
    }

    if (desired > _current) {
      _current = min(desired, _current + maxStep);
    } else if (desired < _current) {
      _current = max(desired, _current - maxStep);
    }

    if (fabsf(prev) > 0.02f && fabsf(_current) <= 0.02f &&
        ((prev > 0.0f && _target < -0.02f) || (prev < 0.0f && _target > 0.02f))) {
      _current = 0.0f;
      _deadtimeUntil = nowMs + REVERSE_DEADTIME_MS;
    }

    applyHardware(_current);
  }

  float current() const { return _current; }

private:
  void applyHardware(float val) {
    float v = val * (float)_sign;
    int duty = (int)roundf(fabsf(v) * (float)PWM_MAX_VAL);
    if (duty < 4) {
      digitalWrite(_pinIn1, LOW);
      digitalWrite(_pinIn2, LOW);
      pwmSet(_pinPwm, _ch, 0);
    } else if (v > 0.0f) {
      digitalWrite(_pinIn1, HIGH);
      digitalWrite(_pinIn2, LOW);
      pwmSet(_pinPwm, _ch, duty);
    } else {
      digitalWrite(_pinIn1, LOW);
      digitalWrite(_pinIn2, HIGH);
      pwmSet(_pinPwm, _ch, duty);
    }
  }

  int _pinPwm, _pinIn1, _pinIn2, _ch, _sign;
  float _target = 0.0f;
  float _current = 0.0f;
  uint32_t _lastMs = 0;
  uint32_t _deadtimeUntil = 0;
};

// ── Monitor de Batería LiPo 2S (R3=33k, R4=10k) ──────────────────────────
class BatteryMonitor {
public:
  void begin() {
    analogReadResolution(12);
    analogSetPinAttenuation(PIN_VBAT_ADC, ADC_11db);
    for (int i = 0; i < N_SAMPLES; i++) {
      _buf[i] = readRawVoltage();
    }
  }

  void update(uint32_t nowMs) {
    if (nowMs - _lastSampleMs < 20) return;
    _lastSampleMs = nowMs;
    _buf[_idx] = readRawVoltage();
    _idx = (_idx + 1) % N_SAMPLES;
    float sum = 0.0f;
    for (int i = 0; i < N_SAMPLES; i++) sum += _buf[i];
    _vBat = sum / (float)N_SAMPLES;
  }

  float voltage() const { return _vBat; }
  bool isUsbOnly() const { return _vBat < VBAT_USB_ONLY_V; }
  bool isLowWarn() const { return !isUsbOnly() && _vBat < VBAT_WARN_V; }
  bool isCutoff()  const { return !isUsbOnly() && _vBat < VBAT_CUTOFF_V; }

private:
  float readRawVoltage() const {
    float vAdc = (float)analogReadMilliVolts(PIN_VBAT_ADC) / 1000.0f;
    return vAdc * VBAT_DIVIDER_RATIO;
  }

  static constexpr int N_SAMPLES = 16;
  float _buf[N_SAMPLES] = {0};
  int _idx = 0;
  float _vBat = 0.0f;
  uint32_t _lastSampleMs = 0;
};

// ── Instancias y Estado Global ───────────────────────────────────────────
MotorChannel motorL(PIN_L_PWM, PIN_L_IN1, PIN_L_IN2, 0, LEFT_MOTOR_SIGN);
MotorChannel motorR(PIN_R_PWM, PIN_R_IN1, PIN_R_IN2, 1, RIGHT_MOTOR_SIGN);
BatteryMonitor battery;
WebServer server(80);

enum RobotMode : uint8_t { MODE_STOP = 0, MODE_RC = 1, MODE_AUTO = 2 };
enum AutoState : uint8_t { AUTO_WAIT_5S = 0, AUTO_SEARCH = 1, AUTO_ATTACK = 2, AUTO_EVADE_EDGE = 3 };

RobotMode mode = MODE_RC;
AutoState autoState = AUTO_WAIT_5S;
uint32_t autoStartMs = 0;
uint32_t evadeUntilMs = 0;
uint32_t lastCmdMs = 0;
uint32_t highDriveStartMs = 0;
bool stallCooldown = false;
float rcLeft = 0.0f, rcRight = 0.0f;
bool i2cSensorsOk = false;

int sensL = 0, sensR = 0;
bool lineL = false, lineR = false;

void setDrive(float l, float r) {
  motorL.setTarget(l);
  motorR.setTarget(r);
}

void setMode(RobotMode m) {
  mode = m;
  if (m == MODE_STOP) {
    rcLeft = 0.0f; rcRight = 0.0f;
    motorL.forceStop();
    motorR.forceStop();
  } else if (m == MODE_AUTO) {
    autoState = AUTO_WAIT_5S;
    autoStartMs = millis();
    setDrive(0, 0);
  }
  lastCmdMs = millis();
}

// ── Lectura Opcional VL53L0X (auto-detecta si está conectado al bus I2C) ──
bool probeI2C(uint8_t addr) {
  Wire.beginTransmission(addr);
  return Wire.endTransmission() == 0;
}

// ── Panel Web Embebido (móvil + PC, sin internet) ────────────────────────
static const char INDEX_HTML[] PROGMEM = R"HTML(
<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,user-scalable=no">
<title>Mini-Sumo ESP32-C3 Control</title>
<style>
  body{margin:0;background:#10141a;color:#eef2f6;font-family:system-ui,sans-serif;text-align:center;padding:14px}
  h2{margin:4px 0 8px;font-size:1.25rem}
  .card{background:#19202a;border:1px solid #2b3646;border-radius:12px;padding:12px;margin:10px auto;max-width:420px}
  .row{display:flex;gap:8px;justify-content:center;flex-wrap:wrap}
  button{background:#243142;color:#fff;border:1px solid #3c4f69;border-radius:10px;padding:12px 16px;font-size:1rem;font-weight:600;touch-action:manipulation;user-select:none}
  button:active{background:#00a896}
  .danger{background:#a52424;border-color:#e53935}
  .ok{background:#0f766e;border-color:#14b8a6}
  .pad{display:grid;grid-template-columns:repeat(3,86px);gap:10px;justify-content:center;margin:12px auto}
  .pad button{height:68px;font-size:1.2rem}
  .stat{display:flex;justify-content:space-between;font-size:0.92rem;padding:4px 6px;border-bottom:1px solid #242e3c}
  .badge{display:inline-block;padding:2px 8px;border-radius:99px;font-size:0.78rem;background:#263242}
  .warn{background:#b45309}.bad{background:#b91c1c}.good{background:#047857}
</style>
</head>
<body>
  <h2 id="title">Mini-Sumo ESP32-C3</h2>
  <div class="card">
    <div class="row">
      <button class="ok" onclick="setMode('rc')">RC Web</button>
      <button onclick="setMode('auto')">Autónomo (5s)</button>
      <button class="danger" onclick="setMode('stop')">PARO</button>
    </div>
  </div>
  <div class="card">
    <div class="pad">
      <div></div><button onpointerdown="go(1,1)" onpointerup="stop()" onpointercancel="stop()">▲</button><div></div>
      <button onpointerdown="go(-0.85,0.85)" onpointerup="stop()" onpointercancel="stop()">◄</button>
      <button class="danger" onclick="stop()">■</button>
      <button onpointerdown="go(0.85,-0.85)" onpointerup="stop()" onpointercancel="stop()">►</button>
      <div></div><button onpointerdown="go(-0.85,-0.85)" onpointerup="stop()" onpointercancel="stop()">▼</button><div></div>
    </div>
    <small>Mantén presionado para mover · Al soltar frena con rampa suave (180 ms)</small>
  </div>
  <div class="card">
    <div class="stat"><span>Batería LiPo 2S</span><strong id="vbat">-- V</strong></div>
    <div class="stat"><span>Modo</span><span class="badge" id="mode">--</span></div>
    <div class="stat"><span>Motor L / R</span><strong id="mot">0% / 0%</strong></div>
    <div class="stat"><span>Sensores Piso (L / R)</span><strong id="sens">-- / --</strong></div>
    <div class="stat"><span>Estado</span><span class="badge good" id="alr">OK</span></div>
  </div>
<script>
let holdTimer=null;
function sendCmd(l,r){fetch(`/api/cmd?l=${Math.round(l*100)}&r=${Math.round(r*100)}`).catch(()=>{});}
function go(l,r){clearInterval(holdTimer);sendCmd(l,r);holdTimer=setInterval(()=>sendCmd(l,r),150);}
function stop(){clearInterval(holdTimer);sendCmd(0,0);}
function setMode(m){clearInterval(holdTimer);fetch(`/api/mode?m=${m}`).catch(()=>{});}
setInterval(async()=>{
  try{
    const d=await(await fetch('/api/status')).json();
    title.textContent=d.name;
    vbat.textContent=d.vbat.toFixed(2)+' V'+(d.usb?' (USB)':'');
    mode.textContent=d.mode;
    mot.textContent=`${Math.round(d.l*100)}% / ${Math.round(d.r*100)}%`;
    sens.textContent=`${d.sl} / ${d.sr}`;
    alr.textContent=d.alert;
    alr.className='badge '+(d.alert==='OK'?'good':(d.alert.includes('BAJA')?'warn':'bad'));
  }catch(e){}
},250);
</script>
</body>
</html>
)HTML";

void setupWebServer() {
  server.on("/", HTTP_GET, []() {
    server.send_P(200, "text/html; charset=utf-8", INDEX_HTML);
  });
  server.on("/api/cmd", HTTP_GET, []() {
    if (mode != MODE_RC) mode = MODE_RC;
    float l = server.hasArg("l") ? server.arg("l").toFloat() / 100.0f : 0.0f;
    float r = server.hasArg("r") ? server.arg("r").toFloat() / 100.0f : 0.0f;
    rcLeft = constrain(l, -1.0f, 1.0f);
    rcRight = constrain(r, -1.0f, 1.0f);
    lastCmdMs = millis();
    server.send(200, "application/json", "{\"ok\":true}");
  });
  server.on("/api/mode", HTTP_GET, []() {
    String m = server.hasArg("m") ? server.arg("m") : "stop";
    if (m == "rc") setMode(MODE_RC);
    else if (m == "auto") setMode(MODE_AUTO);
    else setMode(MODE_STOP);
    server.send(200, "application/json", "{\"ok\":true}");
  });
  server.on("/api/status", HTTP_GET, []() {
    const char* modeStr = (mode == MODE_STOP) ? "PARO" : (mode == MODE_RC ? "RC" : "AUTO");
    const char* alertStr = battery.isCutoff() ? "CORTE_BAT" :
                           (battery.isLowWarn() ? "BAT_BAJA" :
                           (stallCooldown ? "ENFRIANDO_TB6612" : "OK"));
    char json[256];
    snprintf(json, sizeof(json),
             "{\"name\":\"%s\",\"vbat\":%.2f,\"usb\":%s,\"mode\":\"%s\",\"l\":%.2f,\"r\":%.2f,"
             "\"sl\":%d,\"sr\":%d,\"i2c\":%s,\"alert\":\"%s\"}",
             ROBOT_NAME, battery.voltage(), battery.isUsbOnly() ? "true" : "false",
             modeStr, motorL.current(), motorR.current(), sensL, sensR,
             i2cSensorsOk ? "true" : "false", alertStr);
    server.send(200, "application/json", json);
  });
  server.begin();
}

// ── Comandos USB-C Serial (115200 baud) ──────────────────────────────────
void handleSerial() {
  static char buf[64];
  static uint8_t len = 0;
  while (Serial.available()) {
    char c = (char)Serial.read();
    if (c == '\n' || c == '\r') {
      if (len == 0) continue;
      buf[len] = '\0';
      len = 0;
      String cmd(buf);
      cmd.trim();
      cmd.toUpperCase();
      if (cmd == "S" || cmd == "STOP") { setMode(MODE_STOP); Serial.println("OK STOP"); }
      else if (cmd == "RC")            { setMode(MODE_RC);   Serial.println("OK RC"); }
      else if (cmd == "AUTO")          { setMode(MODE_AUTO); Serial.println("OK AUTO 5s"); }
      else if (cmd == "F")             { mode = MODE_RC; rcLeft = 1.0f;  rcRight = 1.0f;  lastCmdMs = millis(); }
      else if (cmd == "B")             { mode = MODE_RC; rcLeft = -0.85f; rcRight = -0.85f; lastCmdMs = millis(); }
      else if (cmd == "L")             { mode = MODE_RC; rcLeft = -0.8f; rcRight = 0.8f;  lastCmdMs = millis(); }
      else if (cmd == "R")             { mode = MODE_RC; rcLeft = 0.8f;  rcRight = -0.8f; lastCmdMs = millis(); }
      else if (cmd.startsWith("M ")) {
        int l = 0, r = 0;
        if (sscanf(cmd.c_str() + 2, "%d %d", &l, &r) == 2) {
          mode = MODE_RC;
          rcLeft = constrain(l / 100.0f, -1.0f, 1.0f);
          rcRight = constrain(r / 100.0f, -1.0f, 1.0f);
          lastCmdMs = millis();
        }
      } else if (cmd == "STATUS") {
        Serial.printf("[%s] VBAT=%.2fV | L=%.2f R=%.2f | SL=%d SR=%d | I2C=%d\n",
                      ROBOT_NAME, battery.voltage(), motorL.current(), motorR.current(),
                      sensL, sensR, i2cSensorsOk ? 1 : 0);
      }
    } else if (len < sizeof(buf) - 1) {
      buf[len++] = c;
    }
  }
}

// ── Máquina de Estados Autónoma Mini-Sumo ────────────────────────────────
void updateAutonomous(uint32_t nowMs) {
  switch (autoState) {
    case AUTO_WAIT_5S:
      setDrive(0, 0);
      if (nowMs - autoStartMs >= AUTO_START_DELAY_MS) {
        autoState = AUTO_SEARCH;
      }
      break;

    case AUTO_EVADE_EDGE:
      if (nowMs >= evadeUntilMs) {
        autoState = AUTO_SEARCH;
      }
      break;

    case AUTO_SEARCH:
    case AUTO_ATTACK:
      // Prioridad #1: No salirse del Dohyo (línea blanca en TCRT5000)
      if (lineL || lineR) {
        autoState = AUTO_EVADE_EDGE;
        evadeUntilMs = nowMs + 380;
        if (lineL && !lineR) setDrive(-0.80f, -1.00f);
        else if (lineR && !lineL) setDrive(-1.00f, -0.80f);
        else setDrive(-0.90f, -0.90f);
        break;
      }
      // Si tienes VL53L0X conectado, aquí se conecta tu lectura de distancia (< 400 mm -> atacar 100%)
      // Búsqueda por defecto: giro lento buscando rival
      setDrive(0.42f, -0.42f);
      break;
  }
}

// ── Setup & Loop ─────────────────────────────────────────────────────────
void setup() {
  Serial.begin(115200);
  delay(200);

  motorL.begin();
  motorR.begin();
  battery.begin();

  pinMode(PIN_SENS_L, INPUT);
  pinMode(PIN_SENS_R, INPUT); // Strapping pin GPIO2: nunca usar pull-down fuerte

  Wire.begin(PIN_I2C_SDA, PIN_I2C_SCL, 400000);
  i2cSensorsOk = probeI2C(0x29); // Dirección por defecto VL53L0X

  WiFi.mode(WIFI_AP);
  WiFi.softAP(WIFI_AP_SSID, WIFI_AP_PASS);
  setupWebServer();

  Serial.printf("\n=== %s listo ===\n", ROBOT_NAME);
  Serial.printf("WiFi AP: %s | Pass: %s | Panel Web: http://192.168.4.1\n", WIFI_AP_SSID, WIFI_AP_PASS);
  Serial.printf("Rampa suave: %lums | Deadtime: %lums | Corte LiPo: %.2fV\n",
                (unsigned long)RAMP_TIME_MS, (unsigned long)REVERSE_DEADTIME_MS, VBAT_CUTOFF_V);
  Serial.println("Serial cmds: F, B, L, R, S, M <L> <R>, RC, AUTO, STATUS");
}

void loop() {
  const uint32_t nowMs = millis();

  server.handleClient();
  handleSerial();
  battery.update(nowMs);

  // Lectura de sensores de piso (TCRT5000)
  sensL = analogRead(PIN_SENS_L);
  sensR = analogRead(PIN_SENS_R);
  lineL = (sensL < FLOOR_WHITE_THRESHOLD);
  lineR = (sensR < FLOOR_WHITE_THRESHOLD);

  // Protección #1: Corte por batería LiPo 2S baja (< 6.40 V)
  if (battery.isCutoff()) {
    motorL.forceStop();
    motorR.forceStop();
    return;
  }

  // Protección #2: Límite térmico/stall continuo (protege TB6612FNG en V1)
  float maxMag = max(fabsf(motorL.current()), fabsf(motorR.current()));
  if (maxMag > 0.90f) {
    if (highDriveStartMs == 0) highDriveStartMs = nowMs;
    else if (nowMs - highDriveStartMs > STALL_LIMIT_MS) {
      stallCooldown = true;
    }
  } else {
    highDriveStartMs = 0;
    if (stallCooldown && maxMag < 0.05f) {
      static uint32_t coolStart = 0;
      if (coolStart == 0) coolStart = nowMs;
      else if (nowMs - coolStart > 2000) {
        stallCooldown = false;
        coolStart = 0;
      }
    }
  }

  if (stallCooldown) {
    setDrive(0, 0);
  } else if (mode == MODE_STOP) {
    setDrive(0, 0);
  } else if (mode == MODE_RC) {
    if (nowMs - lastCmdMs > CMD_WATCHDOG_MS) {
      rcLeft = 0.0f;
      rcRight = 0.0f;
    }
    setDrive(rcLeft, rcRight);
  } else if (mode == MODE_AUTO) {
    updateAutonomous(nowMs);
  }

  motorL.update(nowMs);
  motorR.update(nowMs);
}
