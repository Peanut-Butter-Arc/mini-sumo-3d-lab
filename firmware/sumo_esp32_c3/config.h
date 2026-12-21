#pragma once
/**
 * SUMO 4WD V1 / V2 — Configuración de hardware y seguridad
 * Placa portadora: sumo_4wd_v1 (ESP32-C3 SuperMini + 2x TB6612FNG + LiPo 2S)
 *
 * Selecciona el perfil de tu robot comentando/descomentando abajo:
 */
#define ROBOT_PROFILE_V2_2WD   // V2: 2 motores traseros (2 canales TB6612 en paralelo por motor)
// #define ROBOT_PROFILE_V1_4WD // V1: 4 motores TT (1 canal TB6612 por motor)

// ── Pinout exacto de la PCB `sumo_4wd_v1` ────────────────────────────────
static constexpr int PIN_L_PWM    = 5;   // U2 PWMA + PWMB (pull-down R5 10k)
static constexpr int PIN_L_IN1    = 6;   // U2 AIN1 + BIN1
static constexpr int PIN_L_IN2    = 7;   // U2 AIN2 + BIN2

static constexpr int PIN_R_PWM    = 10;  // U3 PWMA + PWMB (pull-down R6 10k)
static constexpr int PIN_R_IN1    = 3;   // U3 AIN1 + BIN1
static constexpr int PIN_R_IN2    = 4;   // U3 AIN2 + BIN2

static constexpr int PIN_I2C_SDA  = 8;   // J_I2C1 / J_I2C2 (pull-up R8 4.7k a 3V3)
static constexpr int PIN_I2C_SCL  = 9;   // J_I2C1 / J_I2C2 (pull-up R9 4.7k a 3V3)

static constexpr int PIN_VBAT_ADC = 0;   // Divisor R3=33k / R4=10k + C5 100nF (ADC1_CH0)
static constexpr int PIN_SENS_L   = 1;   // J_SENS_L (TCRT5000 izquierdo)
static constexpr int PIN_SENS_R   = 2;   // J_SENS_R (TCRT5000 derecho, strapping!)

static constexpr int PIN_RC_RX    = 20;  // J_RC_AUX1 (vía R12 1k)
static constexpr int PIN_SERVO    = 21;  // J_SERVO

// Polaridad de motores (pon -1 si un motor gira al revés)
static constexpr int LEFT_MOTOR_SIGN  = 1;
static constexpr int RIGHT_MOTOR_SIGN = 1;

// ── PWM (20 kHz silencioso para TB6612FNG) ───────────────────────────────
static constexpr uint32_t PWM_FREQ_HZ = 20000;
static constexpr uint8_t  PWM_RES_BITS = 8;
static constexpr int      PWM_MAX_VAL  = 255;

// ── Protecciones derivadas de la simulación MuJoCo + eléctrica ───────────
// Inversión brusca (+100% -> -100%) en V1 generaba pico de 9.95 A (>8 A AO3401A)
// y torque de 2.42–2.64 kg·cm (>1.63 kg·cm de engranes plásticos TT).
static constexpr uint32_t RAMP_TIME_MS         = 180;   // Rampa 0 -> 100% (ms)
static constexpr uint32_t REVERSE_DEADTIME_MS  = 40;    // Pausa al cruzar cero
static constexpr uint32_t CMD_WATCHDOG_MS      = 600;   // Paro de seguridad si se pierde WiFi RC

// Límite de batería LiPo 2S (R3=33k, R4=10k -> factor 4.30)
static constexpr float VBAT_DIVIDER_RATIO = 4.30f;
static constexpr float VBAT_USB_ONLY_V    = 3.00f;  // <3V = conectado solo por USB en banco
static constexpr float VBAT_WARN_V        = 6.80f;  // Alerta batería baja (3.40 V/celda)
static constexpr float VBAT_CUTOFF_V      = 6.40f;  // Corte de motores (3.20 V/celda)

#ifdef ROBOT_PROFILE_V1_4WD
  static constexpr const char* ROBOT_NAME       = "MiniSumo V1 4WD";
  static constexpr const char* WIFI_AP_SSID     = "MiniSumo-V1-4WD";
  static constexpr uint32_t    STALL_LIMIT_MS   = 10000; // V1 TB6612 se calienta rápido (109-119°C @ 30s)
  static constexpr float       MAX_DUTY_SCALE   = 0.95f;
#else
  static constexpr const char* ROBOT_NAME       = "MiniSumo V2 2WD";
  static constexpr const char* WIFI_AP_SSID     = "MiniSumo-V2-2WD";
  static constexpr uint32_t    STALL_LIMIT_MS   = 20000; // V2 en paralelo solo ~50°C @ 30s
  static constexpr float       MAX_DUTY_SCALE   = 1.00f;
#endif

static constexpr const char* WIFI_AP_PASS = "sumo2027";  // Mín. 8 caracteres
static constexpr int FLOOR_WHITE_THRESHOLD = 1200;       // Ajustar según TCRT5000 y dohyo
static constexpr uint32_t AUTO_START_DELAY_MS = 5000;    // Regla oficial Mini-Sumo (5 s)
