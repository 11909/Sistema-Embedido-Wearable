// lms_filter.h — Cancelación de artefactos de movimiento PPG con NLMS de 3 ejes
// Proyecto IoT: wearable para corredores (Arduino Nano ESP32 + MAX30102 + MPU-6050)
//
// Uso (a 50 Hz, dentro de tareaSensores):
//   static LmsPpg lms;
//   float limpio = lms.procesar(ir, ax_g, ay_g, az_g);   // ir: cuenta cruda; a*: en g
//
// Etapas: 1) pasa-banda 0.5–5 Hz (Butterworth orden 2 = 2 biquads, fs = 50 Hz)
//         sobre la PPG y cada eje,  2) NLMS con M retardos por eje (3*M pesos):
//         y = w'x,  e = d - y,  w <- w + mu*e*x/(eps + x'x)
// Costo: ~3*M*2 MAC + 8 biquads por muestra (M=16: ~100 MAC -> microsegundos en el S3).
#pragma once
#include <string.h>

namespace lmscfg {
// Nombres con prefijo k: el SDK del ESP32 define macros como EPS que chocarían.
constexpr int   kM   = 16;     // retardos por eje (16 / 50 Hz = 320 ms de memoria)
constexpr int   kC   = 3;      // canales de referencia: ax, ay, az
constexpr float kMu  = 0.02f;  // paso NLMS (estable para 0 < kMu < 2)
constexpr float kEps = 1e-3f;  // evita dividir entre 0 en reposo
constexpr float kAccEscala = 1.0f;  // ganancia de la referencia (aceleración en g)
}

// Biquad en forma directa II transpuesta
struct Biquad {
  float b0, b1, b2, a1, a2, z1, z2;
  Biquad(float b0_, float b1_, float b2_, float a1_, float a2_)
      : b0(b0_), b1(b1_), b2(b2_), a1(a1_), a2(a2_), z1(0), z2(0) {}
  float paso(float x) {
    float y = b0 * x + z1;
    z1 = b1 * x - a1 * y + z2;
    z2 = b2 * x - a2 * y;
    return y;
  }
};

// Pasa-banda Butterworth 0.5–5 Hz, orden 2, fs = 50 Hz
// (scipy.signal.butter(2, [0.5, 5], 'band', fs=50, output='sos'))
struct PasaBanda {
  Biquad s1 = Biquad(0.0564484623f, 0.1128969245f, 0.0564484623f, -1.2453222101f, 0.4903594152f);
  Biquad s2 = Biquad(1.0f, -2.0f, 1.0f, -1.9141410920f, 0.9186025925f);
  float paso(float x) { return s2.paso(s1.paso(x)); }
};

class LmsPpg {
 public:
  LmsPpg() { reiniciar(); }

  void reiniciar() {
    memset(w_, 0, sizeof(w_));
    memset(buf_, 0, sizeof(buf_));
    pot_ = 0; idx_ = 0;
  }

  // Devuelve la PPG limpia e(n) (ya sin DC). d_crudo: muestra IR del MAX30102.
  float procesar(float d_crudo, float ax, float ay, float az) {
    using namespace lmscfg;
    float d = bpPpg_.paso(d_crudo);
    float xs[kC] = {bpA_[0].paso(ax) * kAccEscala, bpA_[1].paso(ay) * kAccEscala,
                   bpA_[2].paso(az) * kAccEscala};
    // Buffer circular: sale la muestra más vieja, entra la nueva; la potencia
    // x'x se actualiza en O(1).
    for (int c = 0; c < kC; ++c) {
      float viejo = buf_[c][idx_];
      pot_ += xs[c] * xs[c] - viejo * viejo;
      buf_[c][idx_] = xs[c];
    }
    if (pot_ < 0) pot_ = 0;  // por redondeo
    // y = w' x   (x[c][k] = buf_[c][(idx_ - k) mod kM])
    float y = 0;
    for (int c = 0; c < kC; ++c)
      for (int k = 0; k < kM; ++k) y += w_[c][k] * buf_[c][(idx_ - k + kM) % kM];
    float e = d - y;
    float g = kMu * e / (kEps + pot_);
    for (int c = 0; c < kC; ++c)
      for (int k = 0; k < kM; ++k) w_[c][k] += g * buf_[c][(idx_ - k + kM) % kM];
    idx_ = (idx_ + 1) % kM;
    if (idx_ == 0) {  // cada kM muestras se recalcula x'x para que no acumule error
      pot_ = 0;
      for (int c = 0; c < kC; ++c)
        for (int k = 0; k < kM; ++k) pot_ += buf_[c][k] * buf_[c][k];
    }
    ultimoRuido_ = y;
    return e;
  }

  float ruidoEstimado() const { return ultimoRuido_; }   // y(n), útil para Modo Ingeniería
  const float* pesos() const { return &w_[0][0]; }

 private:
  PasaBanda bpPpg_, bpA_[lmscfg::kC];
  float w_[lmscfg::kC][lmscfg::kM];
  float buf_[lmscfg::kC][lmscfg::kM];
  float pot_ = 0, ultimoRuido_ = 0;
  int idx_ = 0;
};
