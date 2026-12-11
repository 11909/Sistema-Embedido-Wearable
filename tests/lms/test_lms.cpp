// Prueba en PC del módulo de firmware lms_filter.h con datos en CSV.
// Compilar:  g++ -O2 -std=c++17 -I../../firmware/lms test_lms.cpp -o test_lms
// Ejecutar:  ./test_lms datos_sinteticos.csv salida_cpp.csv
#include <cstdio>
#include <cmath>
#include <vector>
#include "lms_filter.h"

int main(int argc, char** argv) {
  const char* in = argc > 1 ? argv[1] : "datos_sinteticos.csv";
  const char* out = argc > 2 ? argv[2] : "salida_cpp.csv";
  FILE* f = fopen(in, "r"); if (!f) { perror(in); return 1; }
  FILE* g = fopen(out, "w"); fprintf(g, "t,e_lms,s_real_bp\n");
  char hdr[256]; if (!fgets(hdr, sizeof hdr, f)) return 1;
  LmsPpg lms; PasaBanda bpRef;
  double t, d, ax, ay, az, s, hr; double se = 0, sn = 0, sd = 0; long n = 0;
  PasaBanda bpD;
  while (fscanf(f, "%lf,%lf,%lf,%lf,%lf,%lf,%lf", &t, &d, &ax, &ay, &az, &s, &hr) == 7) {
    float e = lms.procesar(d, ax, ay, az);
    float sb = bpRef.paso(s), db = bpD.paso(d);
    fprintf(g, "%.3f,%.6f,%.6f\n", t, e, sb);
    if (t >= 60) { se += sb * sb; sn += (e - sb) * (e - sb); sd += (db - sb) * (db - sb); ++n; }
  }
  printf("muestras evaluadas (t>=60 s): %ld\n", n);
  printf("SNR antes del LMS : %6.2f dB\n", 10 * log10(se / sd));
  printf("SNR despues (C++) : %6.2f dB\n", 10 * log10(se / sn));
  fclose(f); fclose(g); return 0;
}
