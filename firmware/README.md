# Firmware

Código fuente C/C++ del wearable (Arduino IDE 2 / ESP-IDF) para el Arduino Nano ESP32 (ESP32-S3).

| Carpeta | Contenido |
|---------|-----------|
| [`simulacion_wokwi/`](simulacion_wokwi/) | Firmware de prueba con FreeRTOS y filtro LMS, y circuito para Wokwi |
| [`lms/`](lms/) | Implementación embebida del filtro adaptativo LMS (cancelación de ruido por movimiento) |
| `src/` | Firmware de producción: drivers I2C, Hardware Timers (metrónomo), servidor BLE 5.0 GATT y OTA |

## Simulación en Wokwi

[![Simular en Wokwi](https://img.shields.io/badge/Simular_en-Wokwi-0a7d8c?style=for-the-badge&logo=espressif&logoColor=white)](https://wokwi.com/projects/483147641770660865)

Wokwi no incluye el Arduino Nano ESP32, así que se usa una ESP32-S3-DevKitC-1 con los mismos GPIO que el esquemático de KiCad. El MAX30102 se simula con un chip personalizado (Chips API) y el BLE se sustituye por el monitor serial.

Para correrla, crea un proyecto de ESP32-S3 en [wokwi.com](https://wokwi.com) y agrega los cinco archivos (en un proyecto que ya exista: reemplaza `sketch.ino` y agrega `lms_filter.h` con **+ → New file**):

| Archivo | Descripción |
|---------|-------------|
| `sketch.ino` | Firmware de prueba (5 tareas de FreeRTOS: sensores, metrónomo, alertas, botón y reporte) con el filtro LMS en `tareaSensores` |
| `lms_filter.h` | Filtro adaptativo LMS (copia de [`lms/lms_filter.h`](lms/lms_filter.h)) |
| `diagram.json` | Circuito |
| `max30102.chip.c` | Chip simulado del MAX30102 (I2C 0x57, onda de pulso sintética) |
| `max30102.chip.json` | Pines y controles del chip (frecuencia cardiaca y artefacto de movimiento) |

### Probar el filtro LMS

1. Inicia la simulación y sube el control **Artefacto de movimiento** del chip MAX30102 al 100 %.
2. En unos 10–20 s el monitor serial debe volver a mostrar la frecuencia cardiaca configurada.
3. Para comparar, pon `#define USAR_LMS 0` y repite: sin filtro, la frecuencia cardiaca se engancha al artefacto (75 lpm se lee arriba de 130 lpm).

Constantes al inicio de `sketch.ino`:

| Constante | Valor | Uso |
|-----------|-------|-----|
| `USAR_LMS` | `1` | `0` = detector original sin filtro |
| `WOKWI_REF_SINTETICA` | `1` | El MPU-6050 de Wokwi no se mueve, así que se suma un braceo sintético de 2.83 Hz (la frecuencia del artefacto del chip). **Poner en `0` en el wearable real.** |

Además del filtro, el firmware promedia 2 muestras en el FIFO del MAX30102 (50 muestras/s, igual que el lazo) y activa el filtro paso bajo de 10 Hz del MPU-6050, para que la PPG y la aceleración lleguen alineadas.

### Pines

| Señal | Nano ESP32 | GPIO ESP32-S3 |
|-------|-----------|---------------|
| SDA | A4 | 11 |
| SCL | A5 | 12 |
| Buzzer | D9 | 18 |
| Motor háptico | D6 | 9 |
| Botón | D2 | 5 |
| INT MAX30102 | D3 | 6 |
| INT MPU-6050 | D4 | 7 |
| Batería | A0 | 1 |

> Este firmware de prueba no incluye todavía la red NARX, el servidor BLE GATT ni el Hardware Timer del metrónomo.
