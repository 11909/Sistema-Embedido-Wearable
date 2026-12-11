"""
Escenario de Wokwi (sección 11 y anexo 12.4/12.6 del documento final).

Reproduce en Python la señal del chip simulado max30102.chip.c y el detector de
latidos de tareaSensores (sketch.ino), y compara la FC leída:
  a) como está el firmware de prueba (sin LMS)
  b) con lms_filter.h antes del detector (NLMS 3 ejes, M=16, mu=0.02)
El MPU-6050 de Wokwi no se mueve, así que la referencia de movimiento es la
misma onda triangular de 2.83 Hz del chip, con una fase distinta (el filtro no
conoce la fase: la aprende).
"""
import os, sys
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sim_lms import nlms, bp, FS

OUT = os.path.dirname(os.path.abspath(__file__))

def ppg_shape(p):                         # igual que en max30102.chip.c
    if p < 0.15:
        x = p / 0.15; return x * x * (3 - 2 * x)
    y = (1.0 - (p - 0.15) / 0.85) ** 2
    if 0.35 < p < 0.55:
        d = (p - 0.45) / 0.10; y += 0.12 * (1 - d * d)
    return y

def tri(p):
    p = p - int(p); return 4 * p - 1 if p < 0.5 else 3 - 4 * p

def chip(bpm, mov, T=60.0, seed=1):
    rng = np.random.default_rng(seed)
    n = int(T * FS); t = np.arange(n) / FS
    ir = np.array([52000 + 3000 * ppg_shape((bpm / 60 * ti) % 1)
                   + 6000 * mov * tri(2.83 * ti) + rng.uniform(-30, 30) for ti in t])
    ref = np.array([tri(2.83 * ti + 0.37) for ti in t])          # aceleración sintética (g)
    A = np.vstack([ref * mov, np.zeros(n), np.ones(n)])          # ax, ay, az (1 g de gravedad)
    return t, ir, A

def detector(ac_signal, quitar_linea_base=True):
    """Puerto del detector de tareaSensores: umbral adaptativo, refractario 300 ms,
    promedio de los últimos 4 intervalos. Devuelve la FC en cada muestra."""
    dcIR = 0.0; acPrev = 0.0; umbral = 300.0; tUlt = 0
    inter = [0.0] * 4; nInt = 0; fc = np.zeros(len(ac_signal))
    for k, x in enumerate(ac_signal):
        ahora = int(k * 1000 / FS)
        if quitar_linea_base:
            if dcIR == 0: dcIR = x
            dcIR += (x - dcIR) / 25.0; ac = x - dcIR
        else:
            ac = x
        umbral = 0.95 * umbral + 0.05 * (abs(ac) * 0.6 + 50)
        if acPrev < umbral <= ac and ahora - tUlt > 300:
            if tUlt: inter[nInt % 4] = ahora - tUlt; nInt += 1
            tUlt = ahora
        acPrev = ac
        if nInt >= 2:
            m = min(nInt, 4); fc[k] = 60000.0 / (sum(inter[:m]) / m)
        if ahora - tUlt > 3000: fc[k] = 0
        if k and fc[k] == 0 and nInt >= 2 and ahora - tUlt <= 3000: fc[k] = fc[k - 1]
    return fc

def main():
    print(f"{'FC real':>8} {'mov':>5} | {'sin LMS (min-max)':>20} | {'con LMS (min-max)':>20}")
    filas = []
    for bpm in (75, 150, 185):
        for mov in (0.0, 0.5, 1.0):
            t, ir, A = chip(bpm, mov)
            e, _ = nlms(bp(ir), np.vstack([bp(a) for a in A]), 16, 0.02)
            fa = detector(ir)                         # firmware actual
            fb = detector(e, quitar_linea_base=False) # LMS -> detector
            k = t >= 30                               # últimos 30 s (filtro ya convergido)
            ra, rb = (fa[k].min(), fa[k].max()), (fb[k].min(), fb[k].max())
            filas.append((bpm, mov, ra, rb))
            print(f"{bpm:8d} {mov:5.1f} | {ra[0]:8.1f} - {ra[1]:8.1f}   | {rb[0]:8.1f} - {rb[1]:8.1f}")
            if bpm == 75 and mov == 1.0:
                fig, ax = plt.subplots(2, 1, figsize=(9, 5.5))
                z = (t >= 40) & (t <= 46)
                ax[0].plot(t[z], bp(ir)[z], color="#999", label="IR del chip (pasa-banda), movimiento 100 %")
                ax[0].plot(t[z], e[z], color="#c33", label="Salida del LMS")
                ax[0].set_xlabel("t (s)"); ax[0].set_ylabel("cuentas"); ax[0].legend(fontsize=8)
                ax[0].set_title("Escenario Wokwi: pulso de 75 lpm + artefacto de 2.83 Hz")
                ax[1].plot(t, fa, color="#999", label="Detector del firmware sin LMS")
                ax[1].plot(t, fb, color="#c33", label="Detector con LMS")
                ax[1].axhline(75, color="#2a7", ls="--", label="FC real (75 lpm)")
                ax[1].set_ylim(0, 200); ax[1].set_xlabel("t (s)"); ax[1].set_ylabel("lpm")
                ax[1].legend(fontsize=8); fig.tight_layout()
                fig.savefig(os.path.join(OUT, "fig_wokwi_lms.png"), dpi=130)
    return filas

if __name__ == "__main__":
    main()
