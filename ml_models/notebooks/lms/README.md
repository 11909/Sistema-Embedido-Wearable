# Filtro adaptativo LMS: cancelación de ruido por movimiento

Desarrolla la sección **6.1 (Etapa 1: Filtro LMS)** y el objetivo **OE3**; los resultados están en la sección 12 de `Proyecto_IoT.docx`.

## 1. Archivos

| Archivo | Para qué sirve |
|---|---|
| `sim_lms.py` | Simulación en Python: genera una carrera sintética de 5 min, aplica el filtro, barre el orden M y el paso μ, compara variantes y genera las figuras. |
| `sim_wokwi.py` | Reproduce el escenario de Wokwi (chip MAX30102 simulado + detector de latidos de `tareaSensores`) con y sin LMS. |
| `fig_*.png`, `resultados.json` | Resultados de la simulación. |
| [`firmware/lms/lms_filter.h`](../../../firmware/lms/lms_filter.h) | Módulo C++ para el ESP32-S3 (pasa-banda + NLMS de 3 ejes). |
| [`firmware/simulacion_wokwi/`](../../../firmware/simulacion_wokwi/) | Firmware de prueba con el LMS ya integrado, listo para Wokwi. |
| [`tests/lms/`](../../../tests/lms/) | Prueba en PC de `lms_filter.h` contra los mismos datos sintéticos. |

## 2. Diseño

### 2.1 Modelo de la señal

- d(n): PPG infrarroja cruda del MAX30102 = s(n) (pulso) + r(n) (artefacto por zancada) + deriva de línea base.
- x(n): referencia de movimiento del MPU-6050.
- y(n) = wᵀ(n)·x(n) es el ruido estimado; e(n) = d(n) − y(n) es la PPG limpia.

### 2.2 Diagrama de bloques

```
MAX30102 (IR, 50 Hz) ─► Pasa-banda 0.5–5 Hz ─► d(n) ─────────────(+)──► e(n) ─► detector de latidos / FFT ─► BPM ─► BLE ─► NARX
                                                                   ▲ (−)
MPU-6050 ax,ay,az ───► Pasa-banda 0.5–5 Hz ─► líneas de retardo ─► FIR adaptativo w (3×16) ─► y(n)
                                                       ▲                    │
                                                       └── actualización NLMS ◄── e(n)
```

### 2.3 Parámetros

| Parámetro | Valor | Justificación |
|---|---|---|
| Frecuencia de muestreo | 50 Hz | La de `tareaSensores`. Cubre hasta 5 Hz (300 lpm) y el 2º armónico de la cadencia (≈ 3 Hz). |
| Pre-filtro | Butterworth pasa-banda 0.5–5 Hz, orden 2 (2 biquads) en PPG **y** acelerómetro | Quita la DC de la PPG y la gravedad del acelerómetro. Sin esto, λ_max es enorme y el LMS no converge. |
| Referencia | **3 ejes por separado** (ax, ay, az) | La magnitud ‖a‖ pierde el signo y la fase del braceo: el error de BPM sigue en ~67 lpm. Con 3 ejes baja a < 1 lpm. |
| Orden M | 16 retardos por eje (48 pesos) | 320 ms de memoria. Con M ≤ 8 el SNR cae; arriba de 16 no mejora de forma consistente y converge más lento. |
| Algoritmo | **NLMS** | α(n) = μ / (2(ε + xᵀx)): estable para 0 < μ < 2 sin importar la intensidad de la carrera. |
| Paso μ | 0.02 | Mejor punto del barrido (`fig_barrido_M_mu.png`). Converge en ~20 s. |
| ε | 1e-3 | Evita dividir entre cero en reposo. |
| Costo | ~100 MAC + 8 biquads por muestra | Microsegundos en el ESP32-S3; no afecta al metrónomo. |

```
x(n) = [ax(n) … ax(n−15), ay(n) … ay(n−15), az(n) … az(n−15)]ᵀ   (48×1, ya filtrado)
y(n) = wᵀ(n)·x(n)
e(n) = d(n) − y(n)
w(n+1) = w(n) + μ·e(n)·x(n) / (ε + xᵀ(n)·x(n))
```

### 2.4 Resultados (t > 60 s, corriendo a 165–170 ppm)

| Variante | SNR salida | MSE | Error medio BPM | Ventanas con error ≤ 5 lpm |
|---|---|---|---|---|
| Sin LMS (solo pasa-banda) | −9.7 dB | 4.86 | 67.4 lpm | 0 % |
| LMS con magnitud ‖a‖ | −3.7 dB | 1.23 | 67.4 lpm | 0 % |
| LMS con 3 ejes (α fijo) | 1.8 dB | 0.35 | 0.8 lpm | 96.6 % |
| **NLMS 3 ejes, M = 16, μ = 0.02** | **5.2 dB** | **0.16** | **0.3 lpm** | **100 %** |

El código C++ (`lms_filter.h`) con los mismos datos da SNR = 5.27 dB (Python: 5.24 dB).

**Limitación:** cuando la FC se acerca a la cadencia (172 lpm contra 170 ppm desde t = 240 s), parte del pulso se parece a la referencia y el filtro lo atenúa un poco. El estimador de BPM con seguimiento lo compensa. Los datos sintéticos no sustituyen a la prueba de campo.

### 2.5 Escenario de Wokwi (`sim_wokwi.py`, últimos 30 s de 60 s)

| FC real | Movimiento | Sin LMS | Con LMS |
|---|---|---|---|
| 75 | 0 % | 75.0 | 74.5 – 75.5 |
| 75 | 100 % | 133.3 – 173.9 | 74.5 – 75.5 |
| 150 | 100 % | 164.4 – 176.5 | 148.1 – 151.9 |
| 185 | 100 % | 136.4 – 173.9 | 148.1 – 187.5 (92 % del tiempo dentro de ±5 lpm) |

## 3. Cómo probarlo

Rutas relativas a la raíz del repositorio.

### Simulación en la PC

```bash
pip install numpy scipy matplotlib
python ml_models/notebooks/lms/sim_lms.py      # tabla del barrido M × μ, variantes y figuras
python ml_models/notebooks/lms/sim_wokwi.py    # escenario de Wokwi y fig_wokwi_lms.png
```

### El código de firmware en la PC

```bash
cd tests/lms
python exportar_datos.py
g++ -O2 -std=c++17 -I../../firmware/lms test_lms.cpp -o test_lms
./test_lms datos_sinteticos.csv salida_cpp.csv
```
Esperado: `SNR antes del LMS: -9.66 dB` y `SNR despues (C++): 5.27 dB`.

### En Wokwi

Ver [`firmware/README.md`](../../../firmware/README.md#simulación-en-wokwi).

### Datos reales (valida OE3 y la Tabla 4)

1. Grabar a 50 Hz un CSV con columnas `t,ppg_ir,ax,ay,az,hr_ref`, donde `hr_ref` es la lectura de una banda de pecho comercial.
2. Hacer al menos: 2 min de reposo, 5 min de trote y 5 min de carrera (guardar en `ml_models/datasets/`).
3. `python ml_models/notebooks/lms/sim_lms.py --csv sesion.csv` genera `salida_lms.csv` con la señal antes y después del filtro.
4. Calcular el BPM con `fc_espectral()` y compararlo contra `hr_ref`. Criterio de éxito: MSE menor que sin filtro y error ≤ ±5 lpm.
5. Si el error es alto, ajustar primero μ (0.01–0.05) y luego M (12–24).
