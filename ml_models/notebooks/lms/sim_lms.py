"""
Simulación del filtro adaptativo LMS / NLMS para cancelar artefactos de
movimiento en la señal PPG (MAX30102) usando el acelerómetro MPU-6050.

Proyecto IoT - Wearable para corredores (ESCOM-IPN)

Uso:  python3 sim_lms.py            -> genera figuras y tabla de resultados
      python3 sim_lms.py --csv f.csv -> usa datos reales: columnas t,ppg_ir,ax,ay,az[,hr_ref]
"""
import argparse, json, os
import numpy as np
from scipy import signal
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

FS = 50.0                   # Hz, igual que tareaSensores del firmware
OUT = os.path.dirname(os.path.abspath(__file__))
rng = np.random.default_rng(7)

# ----------------------------------------------------------------------------
# 1. Señales sintéticas
# ----------------------------------------------------------------------------
def perfil(t):
    """FC (lpm) y cadencia (ppm) a lo largo de la sesión: reposo, calentamiento,
    intervalos Z2/Z3 y un tramo donde la FC cruza la cadencia."""
    hr = np.interp(t, [0, 30, 60, 120, 150, 210, 240, 300],
                      [80, 85, 120, 140, 155, 150, 172, 168])
    cad = np.interp(t, [0, 30, 40, 300], [0, 0, 165, 170])
    return hr, cad

def generar(T=300.0):
    t = np.arange(0, T, 1 / FS)
    hr, cad = perfil(t)
    # --- Señal cardíaca limpia s(n): fundamental + 2º armónico (onda dicrota)
    ph = 2 * np.pi * np.cumsum(hr / 60) / FS
    s = np.sin(ph) + 0.35 * np.sin(2 * ph + 0.8)
    s *= 1 + 0.1 * np.sin(2 * np.pi * 0.25 * t)          # respiración (AM)
    # --- Acelerómetro: braceo a cadencia/2 e impacto a la cadencia
    corriendo = (cad > 0).astype(float)
    ph_paso = 2 * np.pi * np.cumsum(cad / 60) / FS
    ph_brazo = ph_paso / 2
    imp = np.maximum(np.sin(ph_paso), 0) ** 6            # golpe de la zancada
    ax = corriendo * (1.0 * np.sin(ph_brazo) + 0.2 * np.sin(2 * ph_brazo + 1))
    ay = corriendo * (0.6 * np.sin(ph_brazo + 0.7) + 0.8 * imp)
    az = 1.0 + corriendo * (1.2 * imp + 0.3 * np.sin(ph_brazo + 2.0))  # 1 g de gravedad
    A = np.vstack([ax, ay, az]) + 0.02 * rng.standard_normal((3, len(t)))
    # --- Artefacto r(n): camino desconocido (FIR con retardo) + leve no linealidad
    h = [np.r_[np.zeros(3), signal.windows.hann(6)] * g for g in (1.4, -0.9, 1.1)]
    Ad = A - A.mean(axis=1, keepdims=True)
    r = sum(signal.lfilter(h[k], 1, Ad[k]) for k in range(3))
    r = r + 0.15 * r ** 2
    r *= 3.0 / (np.std(r[corriendo > 0]) + 1e-9) * np.std(s)   # artefacto ~3x la señal
    deriva = 4 * np.sin(2 * np.pi * 0.02 * t) + 2 * t / T       # línea base / presión
    d = s + r + deriva + 0.05 * rng.standard_normal(len(t))
    return dict(t=t, d=d, A=A, s=s, hr=hr, cad=cad)

# ----------------------------------------------------------------------------
# 2. Pre-procesamiento: pasa-banda 0.5-5 Hz (Butterworth orden 2 -> 2 biquads)
# ----------------------------------------------------------------------------
SOS = signal.butter(2, [0.5, 5.0], btype="band", fs=FS, output="sos")

def bp(x):
    return signal.sosfilt(SOS, x)

# ----------------------------------------------------------------------------
# 3. Filtros adaptativos
# ----------------------------------------------------------------------------
def lms(d, X, M, alpha):
    """LMS de Widrow-Hoff (regla del documento): w <- w + 2*alpha*e*x.
    X: (C, N) canales de referencia; vector de entrada = M retardos de cada canal."""
    C, N = X.shape
    w = np.zeros(C * M); buf = np.zeros((C, M)); e = np.zeros(N)
    for n in range(N):
        buf = np.roll(buf, 1, axis=1); buf[:, 0] = X[:, n]
        x = buf.ravel()
        e[n] = d[n] - w @ x
        w += 2 * alpha * e[n] * x
    return e, w

def nlms(d, X, M, mu, eps=1e-3, leak=0.0):
    """NLMS: w <- (1-leak)*w + mu*e*x / (eps + x'x).  Estable para 0 < mu < 2."""
    C, N = X.shape
    w = np.zeros(C * M); buf = np.zeros((C, M)); e = np.zeros(N)
    for n in range(N):
        buf = np.roll(buf, 1, axis=1); buf[:, 0] = X[:, n]
        x = buf.ravel()
        e[n] = d[n] - w @ x
        w = (1 - leak) * w + (mu / (eps + x @ x)) * e[n] * x
    return e, w

# ----------------------------------------------------------------------------
# 4. Estimación de FC por espectro (ventana 8 s, salto 2 s) con seguimiento
# ----------------------------------------------------------------------------
def fc_espectral(x, win=8.0, hop=2.0, nfft=4096, rango=(0.7, 3.5), track=20.0):
    W, H = int(win * FS), int(hop * FS)
    f = np.fft.rfftfreq(nfft, 1 / FS)
    band = (f >= rango[0]) & (f <= rango[1])
    est, tc, prev = [], [], None
    for i in range(0, len(x) - W, H):
        seg = x[i:i + W] * np.hanning(W)
        P = np.abs(np.fft.rfft(seg, nfft)) ** 2
        m = band.copy()
        if prev is not None:                       # buscar cerca de la FC previa
            m &= np.abs(f * 60 - prev) <= track
            if not m.any(): m = band
        bpm = f[m][np.argmax(P[m])] * 60
        prev = bpm; est.append(bpm); tc.append((i + W / 2) / FS)
    return np.array(tc), np.array(est)

def metricas(sig, data, t0=60.0):
    tc, est = fc_espectral(sig)
    ref = np.interp(tc, data["t"], data["hr"])
    k = tc >= t0                                   # evaluar ya convergido y corriendo
    err = est[k] - ref[k]
    return dict(mae=float(np.mean(np.abs(err))),
                pct5=float(np.mean(np.abs(err) <= 5) * 100)), (tc, est, ref)

# ----------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--csv"); a = ap.parse_args()
    if a.csv:
        raw = np.genfromtxt(a.csv, delimiter=",", names=True)
        data = dict(t=raw["t"], d=raw["ppg_ir"], A=np.vstack([raw["ax"], raw["ay"], raw["az"]]),
                    s=None, hr=raw["hr_ref"] if "hr_ref" in raw.dtype.names else None)
    else:
        data = generar()
    t = data["t"]
    d = bp(data["d"])
    Xa = np.vstack([bp(a) for a in data["A"]])
    Xa /= np.std(Xa[:, int(60 * FS):]) + 1e-9          # escala ~1 (en firmware: g)
    mag = bp(np.linalg.norm(data["A"], axis=0))[None, :]
    mag /= np.std(mag[:, int(60 * FS):]) + 1e-9

    res = {}
    if data["s"] is None:
        print("CSV cargado: ejecutar diseño final"); e, _ = nlms(d, Xa, 16, 0.02)
        np.savetxt(os.path.join(OUT, "salida_lms.csv"), np.c_[t, d, e], delimiter=",",
                   header="t,d_bp,e_lms", comments=""); return
    s_bp = bp(data["s"]); k = t >= 60
    def snr(x): return 10 * np.log10(np.var(s_bp[k]) / np.var(x[k] - s_bp[k]))

    # --- Barrido de orden M y paso mu (NLMS, 3 ejes)
    Ms, mus = [4, 8, 12, 16, 24, 32], [0.002, 0.005, 0.01, 0.02, 0.05, 0.1, 0.3]
    grid = np.zeros((len(Ms), len(mus)))
    for i, M in enumerate(Ms):
        for j, mu in enumerate(mus):
            e, _ = nlms(d, Xa, M, mu)
            grid[i, j] = snr(e)
    print("SNR (dB) tras NLMS 3 ejes  filas=M, columnas=mu")
    print("      " + " ".join(f"{m:>7}" for m in mus))
    for i, M in enumerate(Ms):
        print(f"M={M:<3} " + " ".join(f"{v:7.2f}" for v in grid[i]))

    # --- Comparación de variantes
    M, MU = 16, 0.02
    lam = np.linalg.eigvalsh(np.cov(np.array([np.roll(mag[0], i) for i in range(M)])[:, k])).max()
    alpha = 0.1 / lam                                  # 10% del límite 1/lambda_max
    variantes = {
        "Sin LMS (solo pasa-banda)": d,
        "LMS magnitud |a| (M=16)": lms(d, mag, M, alpha)[0],
        "LMS 3 ejes (M=16)": lms(d, Xa, M, 0.1 / (3 * M))[0],
        "NLMS 3 ejes (M=16, mu=0.02)": nlms(d, Xa, M, MU)[0],
    }
    tabla = []
    for nom, x in variantes.items():
        m, _ = metricas(x, data)
        mse = float(np.mean((x[k] - s_bp[k]) ** 2))
        tabla.append(dict(variante=nom, snr_db=round(snr(x), 2), mse=round(mse, 4),
                          mae_bpm=round(m["mae"], 2), pct_5bpm=round(m["pct5"], 1)))
    print(f"\nlambda_max (magnitud, M={M}) = {lam:.3f}  ->  alpha = {alpha:.4f}")
    for r in tabla: print(r)
    json.dump(dict(tabla=tabla, grid=grid.tolist(), Ms=Ms, mus=mus, lambda_max=lam,
                   alpha=alpha), open(os.path.join(OUT, "resultados.json"), "w"), indent=1)

    # --- Figuras
    e = variantes["NLMS 3 ejes (M=16, mu=0.02)"]
    fig, ax = plt.subplots(3, 1, figsize=(10, 8), sharex=False)
    z = (t >= 120) & (t <= 126)
    ax[0].plot(t[z], d[z], color="#999", lw=1, label="PPG cruda (pasa-banda) d(n)")
    ax[0].plot(t[z], s_bp[z], color="#2a7", lw=1.5, label="Señal cardíaca real s(n)")
    ax[0].plot(t[z], e[z], color="#c33", lw=1.2, ls="--", label="Salida NLMS e(n)")
    ax[0].set_title("Señal en el tiempo (t = 120-126 s, corriendo)"); ax[0].legend(fontsize=8)
    ax[0].set_xlabel("t (s)")
    f, Pd = signal.welch(d[t >= 90], FS, nperseg=1024); _, Pe = signal.welch(e[t >= 90], FS, nperseg=1024)
    ax[1].semilogy(f * 60, Pd, color="#999", label="Antes de LMS")
    ax[1].semilogy(f * 60, Pe, color="#c33", label="Después de NLMS")
    ax[1].set_xlim(30, 300); ax[1].set_ylim(1e-4, None); ax[1].set_xlabel("Frecuencia (lpm)")
    ax[1].set_title("Espectro (Welch, t > 90 s)"); ax[1].legend(fontsize=8)
    for nom, col in [("Sin LMS (solo pasa-banda)", "#999"), ("NLMS 3 ejes (M=16, mu=0.02)", "#c33")]:
        _, (tc, est, ref) = metricas(variantes[nom], data)
        ax[2].plot(tc, est, ".", color=col, ms=4, label=nom)
    ax[2].plot(tc, ref, color="#2a7", lw=2, label="FC real")
    ax[2].plot(t, data["cad"], color="#36c", lw=1, ls=":", label="Cadencia (ppm)")
    ax[2].set_ylim(40, 260); ax[2].set_xlabel("t (s)"); ax[2].set_ylabel("lpm")
    ax[2].set_title("Frecuencia cardíaca estimada"); ax[2].legend(fontsize=7, ncol=2)
    fig.tight_layout(); fig.savefig(os.path.join(OUT, "fig_lms_resultados.png"), dpi=130)

    fig, ax = plt.subplots(figsize=(7, 4))
    for i, M in enumerate(Ms): ax.semilogx(mus, grid[i], "o-", label=f"M = {M}")
    ax.set_xlabel("Paso de adaptación mu (NLMS)"); ax.set_ylabel("SNR de salida (dB)")
    ax.set_title("Barrido de orden y paso de adaptación"); ax.grid(alpha=.3); ax.legend(fontsize=8)
    fig.tight_layout(); fig.savefig(os.path.join(OUT, "fig_barrido_M_mu.png"), dpi=130)

    # curva de aprendizaje
    e0, _ = nlms(d, Xa, M, MU)
    err2 = signal.lfilter(np.ones(250) / 250, 1, (e0 - s_bp) ** 2)
    fig, ax = plt.subplots(figsize=(7, 3.2))
    ax.semilogy(t, err2, color="#c33"); ax.axvspan(30, 40, color="#36c", alpha=.15, label="Empieza a correr (30-40 s)")
    ax.set_xlabel("t (s)"); ax.set_ylabel("(e - s)^2 promedio 5 s"); ax.legend(fontsize=8)
    ax.set_title("Curva de aprendizaje NLMS (M=16, mu=0.02)"); fig.tight_layout()
    fig.savefig(os.path.join(OUT, "fig_curva_aprendizaje.png"), dpi=130)

if __name__ == "__main__":
    main()
