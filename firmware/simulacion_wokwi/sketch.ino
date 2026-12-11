/*
  Wearable IoT para Runners - firmware de prueba para la simulación en Wokwi
  ESCOM-IPN, IoT Embedded Systems

  Wokwi no tiene el Arduino Nano ESP32, así que se usa una ESP32-S3-DevKitC-1,
  que lleva el mismo microcontrolador (ESP32-S3). Los GPIO son los mismos a los
  que van conectados los pines del Nano ESP32 en el esquemático de KiCad:

    Señal          Nano ESP32   GPIO ESP32-S3
    SDA            A4           11
    SCL            A5           12
    Buzzer         D9           18
    Motor háptico  D6            9
    Botón          D2            5
    INT MAX30102   D3            6
    INT MPU-6050   D4            7
    Batería        A0            1

  Tareas de FreeRTOS:
    tareaSensores  (50 Hz)  lee el MAX30102 y el MPU-6050 por I2C, detecta
                            latidos (frecuencia cardiaca) y pasos (cadencia)
    tareaMetronomo          hace sonar el buzzer a la cadencia objetivo
    tareaAlertas            vibra el motor si la frecuencia cardiaca sale de la zona
    tareaBoton              cambia la cadencia objetivo (160 / 170 / 180 ppm)
    tareaReporte   (1 Hz)   lee la batería e imprime el estado por Serial
                            (en el dispositivo real esto se envía por BLE)
*/

#include <Arduino.h>
#include <Wire.h>

// ---------------- Pines ----------------
#define PIN_SDA      11
#define PIN_SCL      12
#define PIN_BUZZER   18
#define PIN_MOTOR     9
#define PIN_BOTON     5
#define PIN_VBAT      1

// ---------------- Direcciones I2C ----------------
#define MAX30102_ADDR 0x57
#define MPU6050_ADDR  0x68

// ---------------- Parámetros ----------------
#define FS_HZ            50      // frecuencia de muestreo
#define ZONA_MIN_LPM    100      // zona de entrenamiento (frecuencia cardiaca)
#define ZONA_MAX_LPM    170
#define VBAT_BAJA       3.30f    // fin de la regulación del LDO (ver simulación SPICE)

// ---------------- Estado compartido ----------------
typedef struct {
  float    fc_lpm;        // frecuencia cardiaca
  float    cadencia_ppm;  // pasos por minuto
  float    acel_g;        // magnitud de la aceleración
  uint32_t ir;            // última lectura del LED infrarrojo
  bool     max_ok, mpu_ok;
} Estado;

static Estado estado = {0};
static SemaphoreHandle_t mtxEstado;
static SemaphoreHandle_t mtxI2C;
static volatile uint16_t cadenciaObjetivo = 170;

// ---------------- I2C ----------------
static void i2cEscribir(uint8_t dir, uint8_t reg, uint8_t val) {
  Wire.beginTransmission(dir);
  Wire.write(reg);
  Wire.write(val);
  Wire.endTransmission();
}

static bool i2cLeer(uint8_t dir, uint8_t reg, uint8_t *buf, uint8_t n) {
  Wire.beginTransmission(dir);
  Wire.write(reg);
  if (Wire.endTransmission(false) != 0) return false;
  if (Wire.requestFrom((int)dir, (int)n) != n) return false;
  for (uint8_t i = 0; i < n; i++) buf[i] = Wire.read();
  return true;
}

static bool iniciarMAX30102() {
  uint8_t id = 0;
  if (!i2cLeer(MAX30102_ADDR, 0xFF, &id, 1) || id != 0x15) return false;
  i2cEscribir(MAX30102_ADDR, 0x09, 0x40);   // reset
  delay(10);
  i2cEscribir(MAX30102_ADDR, 0x08, 0x10);   // FIFO: rollover
  i2cEscribir(MAX30102_ADDR, 0x09, 0x03);   // modo SpO2 (rojo + IR)
  i2cEscribir(MAX30102_ADDR, 0x0A, 0x27);   // 100 muestras/s, 18 bits
  i2cEscribir(MAX30102_ADDR, 0x0C, 0x24);   // corriente LED rojo
  i2cEscribir(MAX30102_ADDR, 0x0D, 0x24);   // corriente LED IR
  return true;
}

static bool iniciarMPU6050() {
  uint8_t id = 0;
  if (!i2cLeer(MPU6050_ADDR, 0x75, &id, 1) || id != 0x68) return false;
  i2cEscribir(MPU6050_ADDR, 0x6B, 0x00);    // salir de reposo
  i2cEscribir(MPU6050_ADDR, 0x1C, 0x10);    // acelerómetro +-8 g
  return true;
}

// ---------------- Tarea: sensores ----------------
void tareaSensores(void *p) {
  // detección de latidos
  float dcIR = 0, acPrev = 0, umbral = 300;
  uint32_t tUltLatido = 0;
  float intervalos[4] = {0};
  uint8_t nInt = 0;
  // detección de pasos
  float dcAcel = 1.0f;
  bool arriba = false;
  uint32_t tUltPaso = 0;
  float intervPaso = 0;

  TickType_t ultimo = xTaskGetTickCount();
  for (;;) {
    uint8_t b[6];
    uint32_t ahora = millis();
    float fc = -1, cad = -1, acel = -1;
    uint32_t ir = 0;

    xSemaphoreTake(mtxI2C, portMAX_DELAY);
    bool okMax = i2cLeer(MAX30102_ADDR, 0x07, b, 6);
    uint8_t a[6];
    bool okMpu = i2cLeer(MPU6050_ADDR, 0x3B, a, 6);
    xSemaphoreGive(mtxI2C);

    // ---- MAX30102: latidos ----
    if (okMax) {
      ir = ((uint32_t)(b[3] & 0x03) << 16) | ((uint32_t)b[4] << 8) | b[5];
      if (dcIR == 0) dcIR = ir;
      dcIR += (ir - dcIR) / 25.0f;              // línea base (paso bajo)
      float ac = ir - dcIR;                      // componente pulsátil
      umbral = 0.95f * umbral + 0.05f * (fabsf(ac) * 0.6f + 50);
      // latido = cruce ascendente del umbral, periodo refractario de 300 ms
      if (acPrev < umbral && ac >= umbral && ahora - tUltLatido > 300) {
        if (tUltLatido) {
          intervalos[nInt % 4] = ahora - tUltLatido;
          nInt++;
        }
        tUltLatido = ahora;
      }
      acPrev = ac;
      if (nInt >= 2) {
        uint8_t n = nInt < 4 ? nInt : 4;
        float s = 0;
        for (uint8_t i = 0; i < n; i++) s += intervalos[i];
        fc = 60000.0f / (s / n);
      }
      if (ahora - tUltLatido > 3000) fc = 0;    // sin pulso (sin contacto)
    }

    // ---- MPU-6050: pasos ----
    if (okMpu) {
      int16_t ax = (a[0] << 8) | a[1], ay = (a[2] << 8) | a[3], az = (a[4] << 8) | a[5];
      float gx = ax / 4096.0f, gy = ay / 4096.0f, gz = az / 4096.0f;   // +-8 g
      acel = sqrtf(gx * gx + gy * gy + gz * gz);
      dcAcel += (acel - dcAcel) / 50.0f;
      float d = acel - dcAcel;
      if (!arriba && d > 0.25f && ahora - tUltPaso > 250) {
        arriba = true;
        if (tUltPaso) intervPaso = ahora - tUltPaso;
        tUltPaso = ahora;
      } else if (arriba && d < 0.05f) {
        arriba = false;
      }
      cad = (intervPaso > 0 && ahora - tUltPaso < 2000) ? 60000.0f / intervPaso : 0;
    }

    xSemaphoreTake(mtxEstado, portMAX_DELAY);
    estado.max_ok = okMax;
    estado.mpu_ok = okMpu;
    if (okMax) { estado.ir = ir; if (fc >= 0) estado.fc_lpm = fc; }
    if (okMpu) { estado.acel_g = acel; estado.cadencia_ppm = cad; }
    xSemaphoreGive(mtxEstado);

    vTaskDelayUntil(&ultimo, pdMS_TO_TICKS(1000 / FS_HZ));
  }
}

// ---------------- Tarea: metrónomo ----------------
void tareaMetronomo(void *p) {
  for (;;) {
    tone(PIN_BUZZER, 2000, 30);                 // clic de 30 ms a 2 kHz
    vTaskDelay(pdMS_TO_TICKS(60000UL / cadenciaObjetivo));
  }
}

// ---------------- Tarea: alertas hápticas ----------------
void tareaAlertas(void *p) {
  for (;;) {
    xSemaphoreTake(mtxEstado, portMAX_DELAY);
    float fc = estado.fc_lpm;
    xSemaphoreGive(mtxEstado);

    int pulsos = 0;
    if (fc > ZONA_MAX_LPM) pulsos = 3;          // demasiado alta: 3 vibraciones
    else if (fc > 0 && fc < ZONA_MIN_LPM) pulsos = 1;  // por debajo de la zona: 1

    for (int i = 0; i < pulsos; i++) {
      digitalWrite(PIN_MOTOR, HIGH);
      vTaskDelay(pdMS_TO_TICKS(150));
      digitalWrite(PIN_MOTOR, LOW);
      vTaskDelay(pdMS_TO_TICKS(150));
    }
    vTaskDelay(pdMS_TO_TICKS(2000));
  }
}

// ---------------- Tarea: botón ----------------
void tareaBoton(void *p) {
  const uint16_t opciones[3] = {160, 170, 180};
  uint8_t idx = 1;
  bool anterior = HIGH;
  for (;;) {
    bool actual = digitalRead(PIN_BOTON);
    if (anterior == HIGH && actual == LOW) {    // flanco de bajada = pulsación
      idx = (idx + 1) % 3;
      cadenciaObjetivo = opciones[idx];
      Serial.printf(">> Cadencia objetivo: %u pasos/min\n", cadenciaObjetivo);
      vTaskDelay(pdMS_TO_TICKS(200));           // antirrebote
    }
    anterior = actual;
    vTaskDelay(pdMS_TO_TICKS(20));
  }
}

// ---------------- Tarea: reporte ----------------
void tareaReporte(void *p) {
  for (;;) {
    int cuentas = analogRead(PIN_VBAT);                              // 0..4095 (12 bits)
    float vbat = 2.0f * cuentas * 3.3f / 4095.0f;                    // divisor R1/R2 = 1/2

    xSemaphoreTake(mtxEstado, portMAX_DELAY);
    Estado e = estado;
    xSemaphoreGive(mtxEstado);

    const char *zona = "sin pulso";
    if (e.fc_lpm > ZONA_MAX_LPM) zona = "ALTA -> vibracion x3";
    else if (e.fc_lpm >= ZONA_MIN_LPM) zona = "en zona";
    else if (e.fc_lpm > 0) zona = "baja -> vibracion x1";

    Serial.printf("[%6.1f s] FC: %5.1f lpm (%s) | Cadencia: %5.1f ppm (meta %u) | Acel: %4.2f g | Bat: %4.2f V (ADC %d)%s\n",
                  millis() / 1000.0f, e.fc_lpm, zona, e.cadencia_ppm, cadenciaObjetivo,
                  e.acel_g, vbat, cuentas, vbat < VBAT_BAJA ? " BATERIA BAJA" : "");
    if (!e.max_ok) Serial.println("   ! MAX30102 sin respuesta");
    if (!e.mpu_ok) Serial.println("   ! MPU-6050 sin respuesta");

    vTaskDelay(pdMS_TO_TICKS(1000));
  }
}

void setup() {
  Serial.begin(115200);
  pinMode(PIN_MOTOR, OUTPUT);
  digitalWrite(PIN_MOTOR, LOW);
  pinMode(PIN_BOTON, INPUT_PULLUP);
  analogReadResolution(12);

  Wire.begin(PIN_SDA, PIN_SCL, 400000);
  mtxEstado = xSemaphoreCreateMutex();
  mtxI2C = xSemaphoreCreateMutex();

  Serial.println("Wearable IoT para Runners - simulacion Wokwi");
  bool okMax = iniciarMAX30102();
  bool okMpu = iniciarMPU6050();
  Serial.printf("MAX30102: %s | MPU-6050: %s\n", okMax ? "OK" : "NO ENCONTRADO", okMpu ? "OK" : "NO ENCONTRADO");

  xTaskCreate(tareaSensores,  "Sensores",  4096, NULL, 3, NULL);
  xTaskCreate(tareaAlertas,   "Alertas",   2048, NULL, 2, NULL);
  xTaskCreate(tareaMetronomo, "Metronomo", 2048, NULL, 2, NULL);
  xTaskCreate(tareaBoton,     "Boton",     2048, NULL, 1, NULL);
  xTaskCreate(tareaReporte,   "Reporte",   4096, NULL, 1, NULL);
}

void loop() {
  vTaskDelay(portMAX_DELAY);   // todo el trabajo lo hacen las tareas
}
