import numpy as np
import matplotlib.pyplot as plt
import pandas as pd

# fit amplitude
def A(f,k,m,c,F0):
    omega_0 = np.sqrt(k/m)
    ksi = c/(2*np.sqrt(m*k))
    omega = 2*np.pi*f
    return F0/(m*np.sqrt((2*omega*omega_0*ksi)**2+(omega_0**2-omega**2)**2))


def A(f,ksi,omega_0,A0):
    omega = 2*np.pi*f
    return A0/(np.sqrt((2*omega*omega_0*ksi)**(2)+(omega_0**(2)-omega**(2))**(2)))

def gauss(x, H, A, x0, sigma):
    return H + A * np.exp(-(x - x0) ** 2 / (2 * sigma ** 2))


# fit phase
def phase(f,f0,ksi,offset=0):
    print(f0)
    return np.arctan((2*f*f0*ksi)/(f**2 - f0**2)) + offset

# calcualte displacment in nm from amplitude in volts
import numpy as np

# Calculate displacement in nm from amplitude in volts
def calcX(V, f):
    X = []
    for v, freq in zip(V, f):
        X.append(((v * np.sqrt(2)) * 9.80665 * 10 ** 9) / (0.22 * (2 * np.pi * freq) ** 2))
    return X

# ============================================================
# IMPROVED PHYSICAL ANALYSIS FUNCTIONS
# ============================================================

from scipy.optimize import curve_fit


# ------------------------------------------------------------
# 1. Voltage to acceleration
# ------------------------------------------------------------

def voltage_to_acceleration(voltage, sensitivity, rms=True):
    """
    Convert accelerometer voltage [V] to acceleration [m/s²].

    sensitivity: accelerometer sensitivity [V/g]
    rms: True if the measured voltage is an RMS value.
    """

    voltage = np.asarray(voltage, dtype=float)

    if not np.isfinite(sensitivity) or sensitivity <= 0:
        raise ValueError("Sensitivity must be positive.")

    g = 9.80665

    # Convert RMS amplitude to peak amplitude
    factor = np.sqrt(2) if rms else 1.0

    acceleration = np.abs(voltage) * factor * g / sensitivity

    return acceleration


# ------------------------------------------------------------
# 2. Voltage to displacement
# ------------------------------------------------------------

def voltage_to_displacement(frequency, voltage, sensitivity,
                            rms=True):
    """
    Convert accelerometer voltage [V] to displacement [m].
    """

    frequency = np.asarray(frequency, dtype=float)

    if np.any(~np.isfinite(frequency) | (frequency <= 0)):
        raise ValueError("Frequencies must be finite and positive.")

    acceleration = voltage_to_acceleration(
        voltage,
        sensitivity,
        rms
    )

    omega = 2 * np.pi * frequency

    displacement = acceleration / omega**2

    return displacement


# ------------------------------------------------------------
# 3. Damped harmonic oscillator model
# ------------------------------------------------------------

def oscillator_amplitude(f, C, gamma, omega0):
    """
    Calculate the theoretical displacement amplitude [m].

    f:       driving frequency [Hz]
    C:       driving force per effective mass [m/s²]
    gamma:   damping factor [1/s]
    omega0:  natural angular frequency [rad/s]
    """

    omega = 2 * np.pi * np.asarray(f, dtype=float)

    return C / np.sqrt(
        (omega0**2 - omega**2)**2
        + (gamma * omega)**2
    )


# ------------------------------------------------------------
# 4. Quality factor
# ------------------------------------------------------------

def calculate_q_factor(f0, gamma):
    """
    Calculate the dimensionless quality factor.
    """

    omega0 = 2 * np.pi * f0

    return omega0 / gamma


# ------------------------------------------------------------
# 5. Resonance fitting
# ------------------------------------------------------------

def fit_resonance(
    frequency,
    voltage,
    sensitivity,
    rms=True,
    gamma_guess=5.0
):
    """
    Fit the damped harmonic oscillator model to measured
    accelerometer voltage data.

    Returns the fitted physical parameters, uncertainties,
    fit quality and displacement data.
    """

    f = np.asarray(frequency, dtype=float)
    V = np.asarray(voltage, dtype=float)

    if f.ndim != 1 or f.shape != V.shape:
        raise ValueError("Frequency and voltage arrays must match.")

    # Remove invalid measurement points
    mask = (
        np.isfinite(f)
        & np.isfinite(V)
        & (f > 0)
        & (V >= 0)
    )

    f = f[mask]
    V = V[mask]

    if np.unique(f).size < 5:
        raise ValueError("Not enough valid frequency points.")

    if not np.isfinite(gamma_guess) or gamma_guess <= 0:
        raise ValueError("Gamma guess must be positive.")

    # Convert voltage to displacement
    A_disp = voltage_to_displacement(
        f,
        V,
        sensitivity,
        rms
    )

    # Scale displacement for numerical stability
    scale = np.max(A_disp)

    if scale <= 0:
        raise ValueError("No valid amplitude signal.")

    A_scaled = A_disp / scale

    # Determine initial resonance estimate
    peak_index = np.argmax(A_disp)

    if peak_index in (np.argmin(f), np.argmax(f)):
        raise ValueError("Resonance peak lies at sweep boundary.")

    f0_guess = f[peak_index]

    omega0_guess = 2 * np.pi * f0_guess

    C_guess_scaled = gamma_guess * omega0_guess

    p0 = [
        C_guess_scaled,
        gamma_guess,
        omega0_guess
    ]

    bounds = (
        [0, 1e-12, 2 * np.pi * f.min()],
        [np.inf, np.inf, 2 * np.pi * f.max()]
    )

    # Fit oscillator model
    popt, pcov = curve_fit(
        oscillator_amplitude,
        f,
        A_scaled,
        p0=p0,
        bounds=bounds,
        x_scale="jac",
        maxfev=10000
    )

    C_scaled, gamma, omega0 = popt

    # Convert back to SI units
    C = C_scaled * scale

    f0 = omega0 / (2 * np.pi)

    # Fit uncertainties
    uncertainties = np.sqrt(np.diag(pcov))

    C_std = uncertainties[0] * scale
    gamma_std = uncertainties[1]
    f0_std = uncertainties[2] / (2 * np.pi)

    # Calculate fitted displacement
    A_fitted = oscillator_amplitude(
        f,
        C,
        gamma,
        omega0
    )

    # Calculate R²
    ss_res = np.sum((A_disp - A_fitted)**2)

    ss_tot = np.sum(
        (A_disp - np.mean(A_disp))**2
    )

    R2 = 1 - ss_res / ss_tot if ss_tot > 0 else np.nan

    # Quality factor
    Q = calculate_q_factor(f0, gamma)

    # Original peak detection method
    peak_frequency = f[np.argmax(V)]

    return {
        "f0": f0,
        "omega0": omega0,
        "C": C,
        "gamma": gamma,
        "Q": Q,
        "f0_std": f0_std,
        "C_std": C_std,
        "gamma_std": gamma_std,
        "R2": R2,
        "peak_frequency": peak_frequency,
        "frequencies": f,
        "voltage": V,
        "displacement": A_disp,
        "fitted_displacement": A_fitted
    }