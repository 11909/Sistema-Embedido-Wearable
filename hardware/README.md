# Hardware: proyecto KiCad 7

Arduino Nano ESP32 + MAX30102 + MPU-6050, con batería LiPo, cargador TP4056, LDO de 3.3 V, buzzer pasivo y motor háptico.

## Estructura

| Carpeta | Contenido |
|---------|-----------|
| [`kicad/`](kicad/) | Proyecto KiCad: `wearable_runners.kicad_pro` (ábrelo con KiCad 7 o superior), esquemático (hoja A3), PCB, símbolos propios (`Wearable.kicad_sym` + `sym-lib-table`), archivos de Freerouting (`.dsn` / `.ses`), `esquematico.pdf` y `vista_pcb.png` |
| [`gerbers/`](gerbers/) | Gerbers + taladros Excellon (`gerbers_wearable_runners.zip`, listo para JLCPCB o PCBWay) y reporte del DRC |
| [`bom/`](bom/) | Lista de materiales (CSV) |
| [`spice/`](spice/) | Dos esquemáticos para el simulador SPICE de KiCad, con sus modelos (`modelos.lib`) y resultados |
| [`scripts/`](scripts/) | Scripts Python (API `pcbnew`) que generan el esquemático, la PCB y las simulaciones a partir de una sola definición del circuito (`design.py`) y verifican el netlist |
| `carcasa_3d/` | Modelos 3D de la carcasa (STL/STEP) — pendiente |

> Los archivos de `kicad/` deben quedarse juntos: `sym-lib-table` busca `Wearable.kicad_sym` en la carpeta del proyecto (`${KIPRJMOD}`). Lo mismo para cada simulación de `spice/` y su `modelos.lib`.

> Los scripts tienen rutas de salida absolutas del entorno donde se generaron (`OUT`, `FPDIR`, `SYMDIR`); ajústalas antes de volver a correrlos.

## Asignación de pines (Nano ESP32)

| Señal | Pin | Notas |
|---|---|---|
| SDA / SCL | A4 / A5 | Bus I2C compartido por MAX30102 (0x57) y MPU-6050 (0x68, AD0 a GND) |
| Buzzer pasivo | D9 | PWM (LEDC) |
| Motor háptico | D6 | Base del 2N2222 a través de R3 = 1 kΩ |
| Botón | D2 | A GND; usar `INPUT_PULLUP` |
| INT MAX30102 | D3 | Opcional |
| INT MPU-6050 | D4 | Opcional (detección de doble golpe) |
| Batería | A0 | Divisor 100k/100k: Vadc = Vbat / 2 |

## Alimentación

LiPo 3.7 V → TP4056 (carga por USB-C y protección) → interruptor SW1 → LDO AP2112K-3.3 → pin 3V3 del Nano.

El pin VIN del Nano ESP32 necesita de 6 a 21 V, por eso la alimentación entra por 3V3. **No conectes el USB del Nano y la batería al mismo tiempo**: el LDO y el regulador interno del Nano quedarían en paralelo. Para programar el Nano, apaga SW1.

## Simulación SPICE (carpeta `spice/`)

Para correrlas en KiCad: abre el `.kicad_sch`, ve a **Inspeccionar → Simulador** y presiona **Ejecutar**. Los modelos (2N2222, 1N4148 y el modelo de comportamiento del AP2112) están en `modelos.lib`.

**1. `sim_bateria_ldo_adc`**: barrido DC de la batería de 3.0 a 4.2 V con 120 mA de carga.
- La salida del LDO se mantiene en 3.25 V mientras la batería esté arriba de ~3.3 V. Abajo de eso sigue a la batería: con 3.0 V entrega 2.96 V, justo en el límite del ESP32-S3. El firmware debe avisar o entrar en *deep sleep* antes de eso.
- Lectura del ADC en A0:

| Batería | Voltaje en A0 | Cuentas ADC |
|---|---|---|
| 3.0 V | 1.50 V | ≈ 1861 |
| 3.7 V | 1.85 V | ≈ 2295 |
| 4.2 V | 2.10 V | ≈ 2605 |

Las cuentas son las ideales (12 bits, referencia de 3.3 V). El ADC del ESP32 no es lineal; es mejor usar `analogReadMilliVolts()`.

**2. `sim_motor_haptico`**: transitorio con el GPIO encendiendo el motor 10 ms cada 20 ms.
- Con el motor encendido: unos 89 mA y V<sub>CE</sub> ≈ 0.15 V (el 2N2222 está saturado; la corriente de base es de unos 2.6 mA).
- Al apagar, el diodo flyback limita el colector a unos 4.6 V (VBAT + 0.9 V).
- **Sin el diodo**, el modelo da un pico de unos 277 V. El 2N2222 real soporta 40 V entre colector y emisor (V<sub>CEO</sub>), así que se dañaría. Esto justifica el diodo D1.

## Estado del PCB

- **Ruteo:** hecho con Freerouting 1.9; la señal BUZZER se ruteó a mano por el borde superior. Todas las pistas son de 0.3 mm; eso alcanza para ~0.7 A en cobre de 1 oz, más que el consumo del wearable.
- **DRC:** 0 conexiones pendientes y 0 errores eléctricos (separación, cortos). Solo quedan avisos cosméticos de serigrafía:
  - el contorno del USB del Nano sobresale del borde, a propósito, para poder conectar el cable;
  - dos referencias de componentes encimadas con su propio dibujo.
- **El reporte de esta corrida** (`gerbers/wearable_runners_drc.rpt`) muestra también avisos de "library not included"; salen solo porque se generó sin las tablas de librerías. En tu KiCad no aparecen.

## Antes de mandar a fabricar

1. **Antena:** comprueba en la hoja de datos del Nano ESP32 que la zona libre de cobre "ANT" coincide con la antena del NORA-W106. Se marcó en el extremo opuesto al USB-C.
2. **Módulos:** los módulos (TP4056, MAX30102, GY-521, buzzer) se conectan con tiras de pines de 2.54 mm. Comprueba que el orden de pines coincida con tus módulos, porque cambia entre fabricantes.
3. **Motor de 3 V a 4.2 V:** con la batería llena el motor recibe hasta 4.2 V. Si se calienta, agrega una resistencia de 10 Ω en serie o limita el ciclo de trabajo por PWM.
4. **DRC en KiCad:** ábrelo y corre el DRC una vez (*Inspeccionar → Verificador de reglas de diseño*). Si mueves algo, presiona B para volver a rellenar los planos.
