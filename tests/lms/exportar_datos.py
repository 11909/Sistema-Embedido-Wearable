"""Genera datos_sinteticos.csv (t, ppg_ir, ax, ay, az, s_real, hr_real) con el
mismo modelo de sim_lms.py, para probar el módulo C++ en la PC."""
import os, sys, numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "ml_models", "notebooks", "lms"))
from sim_lms import generar
D = generar()
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "datos_sinteticos.csv")
np.savetxt(out, np.c_[D["t"], D["d"], D["A"].T, D["s"], D["hr"]], delimiter=",", fmt="%.6f",
           header="t,ppg_ir,ax,ay,az,s_real,hr_real", comments="")
print("escrito", out)
