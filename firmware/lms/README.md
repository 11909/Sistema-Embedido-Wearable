# Filtro adaptativo LMS (firmware)

`lms_filter.h`: módulo C++ de un solo archivo, sin memoria dinámica, que cancela el ruido por movimiento de la señal PPG del MAX30102 usando los 3 ejes del MPU-6050 como referencia.

- Pasa-banda Butterworth 0.5–5 Hz (2 biquads) sobre la PPG y cada eje.
- NLMS con 16 retardos por eje (48 pesos), μ = 0.02, ε = 1e-3.
- ~100 multiplicaciones y sumas + 8 biquads por muestra a 50 Hz.

## Uso (dentro de `tareaSensores`, a 50 Hz)

```cpp
#include "lms_filter.h"
static LmsPpg lms;

// ir: muestra IR del MAX30102; ax, ay, az: aceleración en g
float ppgLimpia = lms.procesar((float)ir, ax, ay, az);
// ppgLimpia ya viene sin línea base: pasarla al detector de latidos.
// lms.ruidoEstimado() -> ruido y(n), para el Modo Ingeniería (cruda vs filtrada).
// lms.reiniciar() si el sensor pierde contacto con la piel.
```

Ya está integrado en [`../simulacion_wokwi/sketch.ino`](../simulacion_wokwi/sketch.ino). Wokwi necesita los archivos en una sola carpeta, así que allá hay una copia de este archivo: si cambias uno, copia el cambio al otro.

Diseño, simulación y resultados: [`ml_models/notebooks/lms/`](../../ml_models/notebooks/lms/). Prueba en PC: [`tests/lms/`](../../tests/lms/).
