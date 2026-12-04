import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from scipy.optimize import curve_fit

# 1) Load calibration data
df = pd.read_csv("calibration_air.csv")

# 2) Extract columns
f = df["Frequency (Hz)"].values       # frequency in Hz
Vout = df["Amplitude"].values         # measured amplitude in volts
phase = df["Phase (deg)"].values      # phase in degrees (for reference)

# 3) LIS334ALH sensor parameters (±6g mode)
S  = 0.22             # sensitivity (V/g) 
# S = 0.66                # 2g mode

# 4) Convert voltage → acceleration → displacement
Ag     = Vout / S                # acceleration amplitude in g’s
a      = Ag * 9.81               # acceleration in m/s²
omega  = 2 * np.pi * f           # angular frequency (rad/s)
A_disp = np.abs(a) / (omega**2)  # displacement amplitude in meters

# 4b) SCALE TO NANOMETERS FOR FITTING
A_disp_nm = A_disp * 1e9         # nm

# 5b) MODEL IN NM
def A_model_nm(f, C_nm, gamma_sys, omega0):
    ω = 2 * np.pi * f
    return C_nm / np.sqrt((omega0**2 - ω**2)**2 + (gamma_sys * ω)**2)

# 6b) INITIAL GUESSES IN NM UNITS
omega0_guess = 2 * np.pi * f[np.argmax(A_disp_nm)]
gamma0_guess = 5.0
# at resonance A_max ≈ C_nm/(γ·ω0) ⇒ C_nm ≈ A_max·γ·ω0
C0_nm_guess = A_disp_nm.max() * gamma0_guess * omega0_guess

p0    = [C0_nm_guess, gamma0_guess, omega0_guess]
bounds= ([0, 0, 0], [np.inf, np.inf, np.inf])

# 7b) FIT
mask   = np.isfinite(A_disp_nm)
f_fit  = f[mask]
A_fit  = A_disp_nm[mask]

popt, pcov = curve_fit(A_model_nm, f_fit, A_fit,
                       p0=p0, bounds=bounds, maxfev=5000)
C_fit_nm, gamma_fit, omega0_fit = popt
f_res = omega0_fit / (2 * np.pi)

print(f"→ f₀ = {f_res:.3f} Hz, γ = {gamma_fit:.3f} rad/s, C = {C_fit_nm:.3e} nm·(rad/s)²")

# 8b) PLOT
plt.figure(figsize=(6,4))
plt.scatter(f, A_disp_nm, s=20, label="data (nm)")
fplot = np.linspace(f.min(), f.max(), 500)
plt.plot(fplot, A_model_nm(fplot, *popt), 'r--', lw=2, label="fit")
plt.axvline(f_res, ls='--', color='k', label=f"f₀={f_res:.3f} Hz")
plt.xlabel("Frequency (Hz)")
plt.ylabel("Displacement Amplitude (nm)")
plt.legend()
plt.grid(True)
plt.show()