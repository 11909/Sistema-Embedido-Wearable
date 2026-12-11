// Chip personalizado para Wokwi: imitación del sensor MAX30102 (pulsioxímetro).
// Wokwi no incluye este sensor, así que este chip responde por I2C en la
// dirección 0x57 como el real: registro PART_ID (0xFF) = 0x15 y FIFO de datos
// (0x07) con 6 bytes por muestra (3 de LED rojo y 3 de LED infrarrojo, 18 bits).
// La señal es una onda de pulso sintética cuya frecuencia se ajusta con el
// control "bpm" del chip, y a la que se le suma un artefacto de movimiento
// cuando el control "movimiento" es mayor que cero.

#include "wokwi-api.h"
#include <stdio.h>
#include <stdlib.h>

#define MAX30102_ADDR   0x57
#define REG_FIFO_WR_PTR 0x04
#define REG_OVF_COUNTER 0x05
#define REG_FIFO_RD_PTR 0x06
#define REG_FIFO_DATA   0x07
#define REG_MODE_CONFIG 0x09
#define REG_PART_ID     0xFF

typedef struct {
  uint8_t regs[256];
  uint8_t reg;          // registro apuntado
  bool    first_write;  // el primer byte escrito es la dirección del registro
  uint8_t fifo_byte;    // byte actual dentro de la muestra (0..5)
  uint8_t sample[6];    // muestra actual: rojo (3 bytes) + IR (3 bytes)
  uint32_t attr_bpm;
  uint32_t attr_mov;
  double  phase;        // fase del latido (0..1)
  double  mov_phase;    // fase del artefacto de movimiento
  uint64_t last_ns;
  uint32_t rng;
} chip_state_t;

static uint32_t next_rand(chip_state_t *c) {
  c->rng = c->rng * 1103515245u + 12345u;
  return (c->rng >> 16) & 0x7FFF;
}

// Forma de un pulso fotopletismográfico: subida rápida (sístole),
// bajada lenta con una muesca dicrótica. Devuelve 0..1.
static double ppg_shape(double p) {
  if (p < 0.15) {
    double x = p / 0.15;
    return x * x * (3 - 2 * x);
  }
  double y = 1.0 - (p - 0.15) / 0.85;   // bajada lineal 1 -> 0
  y = y * y;                              // curva
  if (p > 0.35 && p < 0.55) {             // muesca dicrótica
    double d = (p - 0.45) / 0.10;
    y += 0.12 * (1 - d * d);
  }
  return y;
}

// Onda triangular -1..1 (sin depender de math.h)
static double tri(double p) {
  p = p - (int)p;
  return p < 0.5 ? (4 * p - 1) : (3 - 4 * p);
}

static void make_sample(chip_state_t *c) {
  uint64_t now = get_sim_nanos();
  double dt = (now - c->last_ns) / 1e9;
  c->last_ns = now;
  if (dt > 1.0) dt = 1.0;

  double bpm = (double)attr_read(c->attr_bpm);
  if (bpm < 30) bpm = 30;
  c->phase += dt * bpm / 60.0;
  c->phase -= (int)c->phase;

  // artefacto de movimiento a ~2.8 Hz (cadencia de carrera ~170 pasos/min)
  double mov = (double)attr_read(c->attr_mov) / 100.0;   // 0..1
  c->mov_phase += dt * 2.83;
  c->mov_phase -= (int)c->mov_phase;

  double noise = ((double)next_rand(c) / 32767.0 - 0.5) * 60.0;
  double ir  = 52000.0 + 3000.0 * ppg_shape(c->phase) + 6000.0 * mov * tri(c->mov_phase) + noise;
  double red = 0.82 * ir;

  uint32_t r = (uint32_t)red & 0x3FFFF;
  uint32_t i = (uint32_t)ir  & 0x3FFFF;
  c->sample[0] = (r >> 16) & 0x03; c->sample[1] = (r >> 8) & 0xFF; c->sample[2] = r & 0xFF;
  c->sample[3] = (i >> 16) & 0x03; c->sample[4] = (i >> 8) & 0xFF; c->sample[5] = i & 0xFF;
}

static bool on_i2c_connect(void *user_data, uint32_t address, bool read) {
  chip_state_t *c = user_data;
  c->first_write = true;
  if (read && c->reg == REG_FIFO_DATA) {
    c->fifo_byte = 0;
    make_sample(c);
  }
  return true;
}

static uint8_t on_i2c_read(void *user_data) {
  chip_state_t *c = user_data;
  if (c->reg == REG_FIFO_DATA) {
    uint8_t v = c->sample[c->fifo_byte];
    c->fifo_byte++;
    if (c->fifo_byte >= 6) { c->fifo_byte = 0; make_sample(c); }
    return v;                      // el puntero no avanza en el FIFO
  }
  if (c->reg == REG_FIFO_WR_PTR) {  // siempre hay una muestra nueva lista
    uint8_t v = (c->regs[REG_FIFO_RD_PTR] + 1) & 0x1F;
    c->reg++;
    return v;
  }
  return c->regs[c->reg++];
}

static bool on_i2c_write(void *user_data, uint8_t data) {
  chip_state_t *c = user_data;
  if (c->first_write) {
    c->reg = data;
    c->first_write = false;
    if (data == REG_FIFO_DATA) { c->fifo_byte = 0; make_sample(c); }
    return true;
  }
  if (c->reg == REG_MODE_CONFIG && (data & 0x40)) data &= ~0x40;  // bit RESET se limpia solo
  if (c->reg != REG_PART_ID) c->regs[c->reg] = data;
  c->reg++;
  return true;
}

static void on_i2c_disconnect(void *user_data) {
  (void)user_data;
}

void chip_init(void) {
  chip_state_t *c = calloc(1, sizeof(chip_state_t));
  c->regs[REG_PART_ID] = 0x15;   // identificador del MAX30102
  c->regs[0xFE] = 0x03;          // REV_ID
  c->attr_bpm = attr_init("bpm", 75);
  c->attr_mov = attr_init("movimiento", 0);
  c->rng = 12345;
  c->last_ns = get_sim_nanos();

  const i2c_config_t cfg = {
    .user_data = c,
    .address = MAX30102_ADDR,
    .scl = pin_init("SCL", INPUT),
    .sda = pin_init("SDA", INPUT),
    .connect = on_i2c_connect,
    .read = on_i2c_read,
    .write = on_i2c_write,
    .disconnect = on_i2c_disconnect,
  };
  i2c_init(&cfg);
  printf("MAX30102 simulado listo en 0x57\n");
}
