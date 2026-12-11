# Pruebas

Resultados del plan de validación experimental.

| Subsistema | Criterio de éxito |
|------------|-------------------|
| Metrónomo de cadencia | Error de periodo < 1 ms bajo carga BLE |
| Filtro LMS | Reducción del MSE y error promedio ≤ ±5 BPM |
| Red NARX | Bajo RMSE; Re(τ) y Rue(τ) dentro del intervalo de confianza del 95 % |
| Energía y autonomía | ≥ 3–4 h de entrenamiento activo; Deep Sleep ~7 µA |
| Sistema completo (campo) | Alertas preventivas exitosas, estabilidad BLE y usabilidad |

| Carpeta | Contenido |
|---------|-----------|
| [`lms/`](lms/) | Prueba en PC de `firmware/lms/lms_filter.h` contra los datos sintéticos de la simulación (esperado: SNR de -9.66 a 5.27 dB) |
| `firmware/` | Pruebas del firmware |
| `resultados_experimentales/` | Mediciones y resultados de campo |
