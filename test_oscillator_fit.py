import numpy as np
import matplotlib.pyplot as plt

from AnalysisFunctions import (
    oscillator_amplitude,
    fit_resonance
)


# ============================================================
# KNOWN PHYSICAL PARAMETERS
# ============================================================

f0_true = 800.0
gamma_true = 7.7
C_true = 3.2

sensitivity = 0.22

omega0_true = 2 * np.pi * f0_true


# ============================================================
# GENERATE SYNTHETIC MEASUREMENT DATA
# ============================================================

frequencies = np.linspace(797, 803, 121)

displacement = oscillator_amplitude(
    frequencies,
    C_true,
    gamma_true,
    omega0_true
)

omega = 2 * np.pi * frequencies

# Displacement -> acceleration
acceleration = displacement * omega**2

# Acceleration -> simulated RMS voltage
voltage = (
    acceleration * sensitivity
    / (9.80665 * np.sqrt(2))
)


# ============================================================
# FIT SYNTHETIC DATA
# ============================================================

result = fit_resonance(
    frequencies,
    voltage,
    sensitivity=sensitivity,
    rms=True
)


# ============================================================
# RESULTS
# ============================================================

print("\n--- OSCILLATOR FIT VALIDATION ---")

print(f"True f0:   {f0_true:.6f} Hz")
print(f"Fitted f0: {result['f0']:.6f} Hz")

print(f"\nTrue gamma:   {gamma_true:.6f} s^-1")
print(f"Fitted gamma: {result['gamma']:.6f} s^-1")

print(f"\nTrue C:   {C_true:.6f} m/s²")
print(f"Fitted C: {result['C']:.6f} m/s²")

print(f"\nQ-factor: {result['Q']:.3f}")
print(f"R²: {result['R2']:.9f}")

print(
    f"Argmax frequency: "
    f"{result['peak_frequency']:.6f} Hz"
)


# ============================================================
# PLOT
# ============================================================

plt.figure(figsize=(8, 5))

plt.scatter(
    frequencies,
    displacement * 1e9,
    label="Synthetic data",
    s=15
)

plt.plot(
    result["frequencies"],
    result["fitted_displacement"] * 1e9,
    "--",
    label="Oscillator fit"
)

plt.axvline(
    result["f0"],
    color="black",
    linestyle=":",
    label="Fitted natural frequency"
)

plt.xlabel("Frequency (Hz)")
plt.ylabel("Displacement amplitude (nm)")
plt.title("Oscillator model validation")
plt.legend()
plt.grid(True)
plt.tight_layout()
plt.show()