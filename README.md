# Sistema-Embedido-Wearable

Sistema embebido wearable IoT de bajo costo con filtrado adaptativo LMS y predicción de zonas cardíacas mediante redes neuronales NARX para el entrenamiento de corredores.

**ESCOM-IPN — IoT Embedded Systems**

[![Simular en Wokwi](https://img.shields.io/badge/Simular_en-Wokwi-0a7d8c?style=for-the-badge&logo=espressif&logoColor=white)](https://wokwi.com/projects/483147641770660865)

## Arquitectura

| Capa | Componente | Carpeta |
|------|------------|---------|
| Edge | Wearable (Arduino Nano ESP32 + MAX30102 + MPU-6050) | [`hardware/`](hardware/), [`firmware/`](firmware/) |
| Fog / Gateway | App móvil (BLE, GPS, TTS, red NARX) | [`mobile_app/`](mobile_app/) |
| Cloud | Backend REST y base de datos | [`cloud_api/`](cloud_api/) |

## Estructura del repositorio

```
.
├── hardware/      Esquemáticos y PCB (KiCad), Gerbers, BOM, simulaciones SPICE y modelos 3D de la carcasa
├── firmware/      Código C/C++ del wearable: drivers I2C, Hardware Timers, filtro LMS, BLE 5.0 GATT y OTA
│   └── simulacion_wokwi/   Firmware de prueba y circuito para la simulación en Wokwi
├── ml_models/     Datasets, notebooks Python/MATLAB (análisis LMS, entrenamiento NARX) y pesos exportados
├── mobile_app/    Aplicación móvil: módulos BLE, GPS, TTS, interfaz y Modo Ingeniería
├── cloud_api/     Backend REST, esquemas de base de datos y scripts de despliegue
├── docs/          Manual de usuario, hojas de datos y figuras
└── tests/         Pruebas y resultados experimentales (plan de validación)
```

## Estado actual

- [x] Diseño de hardware en KiCad y simulación SPICE
- [x] Firmware de prueba simulado en Wokwi (`firmware/simulacion_wokwi`)
- [x] Filtro adaptativo LMS: diseño, simulación e integración en el firmware (`firmware/lms`, `ml_models/notebooks/lms`)
- [ ] Validación del filtro LMS con datos reales
- [ ] Servidor BLE GATT, Hardware Timer del metrónomo y OTA
- [ ] Red NARX y aplicación móvil
- [ ] Backend en la nube
- [ ] Validación experimental

## Integrantes

- Aparicio Arenas Víctor Eduardo
- Mendez Rosales Miguel Angel
- Nuñez Moreno Angel Gabriel
- Quecholac Flores Miguel Angel
