# Firmware

Código fuente C/C++ del wearable (Arduino IDE 2 / ESP-IDF) para el Arduino Nano ESP32 (ESP32-S3).

| Carpeta | Contenido |
|---------|-----------|
| [`simulacion_wokwi/`](simulacion_wokwi/) | Firmware de prueba con FreeRTOS y circuito para Wokwi |
| [`lms/`](lms/) | Implementación embebida del filtro adaptativo LMS (cancelación de ruido por movimiento) |
| `src/` | Firmware de producción: drivers I2C, Hardware Timers (metrónomo), servidor BLE 5.0 GATT y OTA |

## Simulación en Wokwi

[![Simular en Wokwi](https://img.shields.io/badge/Simular_en-Wokwi-0a7d8c?style=for-the-badge&logo=espressif&logoColor=white)](https://wokwi.com/projects/ID_DEL_PROYECTO)

Wokwi no incluye el Arduino Nano ESP32, así que se usa una ESP32-S3-DevKitC-1 con los mismos GPIO que el esquemático de KiCad. El MAX30102 se simula con un chip personalizado (Chips API) y el BLE se sustituye por el monitor serial.

Para correrla, crea un proyecto de ESP32-S3 en [wokwi.com](https://wokwi.com) y agrega los cuatro archivos:

| Archivo | Descripción |
|---------|-------------|
| `sketch.ino` | Firmware de prueba (5 tareas de FreeRTOS: sensores, metrónomo, alertas, botón y reporte) |
| `diagram.json` | Circuito |
| `max30102.chip.c` | Chip simulado del MAX30102 (I2C 0x57, onda de pulso sintética) |
| `max30102.chip.json` | Pines y controles del chip (frecuencia cardiaca y artefacto de movimiento) |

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

> Este firmware de prueba no incluye el filtro LMS ni la red NARX; valida el hardware, el bus I2C y la lógica de alertas.
