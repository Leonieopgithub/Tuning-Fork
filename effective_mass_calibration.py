"""
EFFECTIVE MASS CALIBRATION
==========================

Purpose
-------
Determine the effective mass m0 and effective stiffness k of the normal
tuning-fork resonance mode by mass loading.

The calibration follows the procedure described in the tuning-fork thesis.
Small known masses are added to the free probe/prong, and the resonance
frequency is measured for each applied load.

Theory
------
For the loaded oscillator:

    omega_0^2 = k / (m0 + m1)

where:

    omega_0 = 2*pi*f0
    f0      = measured resonance frequency [Hz]
    k       = effective stiffness [N/m]
    m0      = effective mass of the unloaded system [kg]
    m1      = known added mass [kg]

Rearranging gives:

    1 / omega_0^2 = m1/k + m0/k

Therefore, plotting

    y = 1 / omega_0^2

against

    x = m1

should produce a straight line:

    y = slope*x + intercept

with:

    slope     = 1/k
    intercept = m0/k

and therefore:

    k  = 1/slope
    m0 = intercept/slope


Masses available
----------------
Individual interchangeable masses:

    mass A = 1.013 g
    mass B = 1.028 g
    mass C = 1.048 g
    mass D = 1.056 g

Each mass is mounted individually at approximately the same position on
the threaded probe. The masses are exchanged rather than stacked, so that
the centre-of-mass position and mass distribution change as little as
possible between measurements.

Measurement sequence:

    Load 0: no additional mass = 0.000 g
    Load 1: mass A             = 1.013 g
    Load 2: mass B             = 1.028 g
    Load 3: mass C             = 1.048 g
    Load 4: mass D             = 1.056 g
    Load 5: no additional mass = 0.000 g (drift check)

Each configuration is measured three times.

After all loaded measurements, the masses are removed and the unloaded
resonance frequency is measured three more times. This final zero-load
measurement is used as a drift / reproducibility check and is not
automatically included in the mass-loading fit.


Experimental considerations / discussion points
------------------------------------------------
1. The masses are attached to the threaded probe. They should be mounted as
   consistently as possible and as close as possible to the same effective
   position on the oscillating structure.

2. Adding mass should reduce the resonance frequency. If the resonance
   frequency unexpectedly increases, or changes discontinuously, first check
   the mechanical setup, contact conditions, mounting, bolts, probe position,
   etc. Do not immediately interpret this as a physical mass-loading effect.

3. The calibration assumes that the effective stiffness k itself does not
   change when the masses are added. The added weights should therefore not
   alter clamping or boundary conditions.

4. Three repeated resonance measurements are performed for every mass to
   estimate measurement repeatability.

5. The final zero-mass measurement is compared with the initial zero-mass
   measurement. A significant difference indicates drift or a change in the
   mechanical setup and should be investigated before accepting the
   calibration.

6. The thesis gives a theoretical effective-mass estimate of approximately
   7.2 g for the first bending mode, while an earlier experimental calibration
   gave approximately 7.9 g. These values are useful sanity checks, but the
   experimentally fitted value should not be forced to agree with them.

Output
------
The script calculates and saves:

    - mean resonance frequency for every load;
    - standard deviation between repeated measurements;
    - angular resonance frequency omega_0;
    - 1 / omega_0^2;
    - linear fit of 1 / omega_0^2 versus added mass;
    - effective stiffness k;
    - effective mass m0;
    - R^2 of the linear fit;
    - difference between initial and final zero-load resonance frequency.

The final zero-load point is treated as a drift check rather than an
additional calibration point.
"""

import os
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt


# ============================================================
# SETTINGS
# ============================================================

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))

OUTPUT_CSV = os.path.join(
    SCRIPT_DIR,
    "effective_mass_calibration_results.csv"
)

OUTPUT_PLOT = os.path.join(
    SCRIPT_DIR,
    "effective_mass_calibration_fit.png"
)

N_REPEATS = 3


# Individual known masses [g]
MASS_A_G = 1.013
MASS_B_G = 1.028
MASS_C_G = 1.048
MASS_D_G = 1.056


# Progressive loading sequence
LOAD_CONFIGURATIONS = [
    {
        "name": "zero_initial",
        "description": "No added mass",
        "mass_g": 0.000,
        "use_for_fit": True,
    },
    {
        "name": "mass_A",
        "description": "Mass A",
        "mass_g": MASS_A_G,
        "use_for_fit": True,
    },
    {
        "name": "mass_B",
        "description": "Mass B",
        "mass_g": MASS_B_G,
        "use_for_fit": True,
    },
    {
        "name": "mass_C",
        "description": "Mass C",
        "mass_g": MASS_C_G ,
        "use_for_fit": True,
    },
    {
        "name": "mass_D",
        "description": "Mass D",
        "mass_g": MASS_D_G ,
        "use_for_fit": True,
    },
    {
        "name": "zero_final",
        "description": "All masses removed - drift check",
        "mass_g": 0.000,
        "use_for_fit": False,
    },
]


# ============================================================
# MEASUREMENT INPUT
# ============================================================

def collect_measurements():
    """
    Ask the user to enter the measured resonance frequency for every
    mass configuration.

    The actual resonance sweep is currently performed separately.
    """

    measurements = []

    print("\n" + "=" * 70)
    print("EFFECTIVE MASS CALIBRATION")
    print("=" * 70)

    for config in LOAD_CONFIGURATIONS:

        print("\n" + "-" * 70)
        print(f"Configuration: {config['description']}")
        print(f"Added mass:   {config['mass_g']:.3f} g")
        print("-" * 70)

        for repeat in range(1, N_REPEATS + 1):

            while True:

                try:
                    frequency = float(
                        input(
                            f"Enter resonance frequency for "
                            f"repeat {repeat}/{N_REPEATS} [Hz]: "
                        )
                    )

                    if frequency <= 0:
                        print("Frequency must be larger than zero.")
                        continue

                    break

                except ValueError:
                    print("Please enter a numerical value.")

            measurements.append(
                {
                    "configuration": config["name"],
                    "description": config["description"],
                    "added_mass_g": config["mass_g"],
                    "added_mass_kg": config["mass_g"] / 1000,
                    "repeat": repeat,
                    "frequency_Hz": frequency,
                    "use_for_fit": config["use_for_fit"],
                }
            )

    return pd.DataFrame(measurements)


# ============================================================
# CALCULATIONS
# ============================================================

def calculate_summary(df):

    summary = (
        df.groupby(
            [
                "configuration",
                "description",
                "added_mass_g",
                "added_mass_kg",
                "use_for_fit",
            ],
            sort=False
        )
        .agg(
            mean_frequency_Hz=("frequency_Hz", "mean"),
            std_frequency_Hz=("frequency_Hz", "std"),
            n=("frequency_Hz", "count"),
        )
        .reset_index()
    )

    # Angular frequency
    summary["omega_rad_s"] = (
        2 * np.pi * summary["mean_frequency_Hz"]
    )

    # Quantity used for linear fit
    summary["inverse_omega_squared_s2"] = (
        1 / summary["omega_rad_s"] ** 2
    )

    return summary


def fit_effective_mass(summary):

    fit_data = summary[summary["use_for_fit"]].copy()

    x = fit_data["added_mass_kg"].to_numpy()
    y = fit_data["inverse_omega_squared_s2"].to_numpy()

    # Linear fit:
    # y = slope*x + intercept
    slope, intercept = np.polyfit(x, y, 1)

    predicted = slope * x + intercept

    # R²
    ss_res = np.sum((y - predicted) ** 2)
    ss_tot = np.sum((y - np.mean(y)) ** 2)

    r_squared = 1 - ss_res / ss_tot

    # From theory:
    # slope = 1/k
    stiffness_N_m = 1 / slope

    # intercept = m0/k
    # therefore m0 = intercept/slopefault
    effective_mass_kg = intercept / slope
    effective_mass_g = effective_mass_kg * 1000

    return {
        "slope": slope,
        "intercept": intercept,
        "R_squared": r_squared,
        "stiffness_N_m": stiffness_N_m,
        "effective_mass_kg": effective_mass_kg,
        "effective_mass_g": effective_mass_g,
    }


# ============================================================
# DRIFT CHECK
# ============================================================

def check_zero_load_drift(summary):

    initial = summary.loc[
        summary["configuration"] == "zero_initial",
        "mean_frequency_Hz"
    ].iloc[0]

    final = summary.loc[
        summary["configuration"] == "zero_final",
        "mean_frequency_Hz"
    ].iloc[0]

    difference = final - initial

    relative_difference_percent = (
        difference / initial * 100
    )

    return initial, final, difference, relative_difference_percent


# ============================================================
# PLOT
# ============================================================

def plot_fit(summary, fit_results):

    fit_data = summary[summary["use_for_fit"]].copy()

    x_kg = fit_data["added_mass_kg"].to_numpy()
    y = fit_data["inverse_omega_squared_s2"].to_numpy()

    # Use grams on x-axis because this is easier to read experimentally
    x_g = x_kg * 1000

    x_fit_kg = np.linspace(
        0,
        x_kg.max() * 1.05,
        200
    )

    y_fit = (
        fit_results["slope"] * x_fit_kg
        + fit_results["intercept"]
    )

    plt.figure(figsize=(7, 5))

    plt.scatter(
        x_g,
        y,
        label="Measured data"
    )

    plt.plot(
        x_fit_kg * 1000,
        y_fit,
        label="Linear fit"
    )

    plt.xlabel(r"Added mass $m_1$ (g)", fontsize=12)
    plt.ylabel(r"$\frac{1}{\omega_0^2}$ (s$^2$)", fontsize=12)
    plt.title("Effective mass calibration", fontsize=14)

    plt.grid(True, alpha=0.4)
    plt.legend()

    textstr = (
        rf"$m_0 = {fit_results['effective_mass_g']:.2f}$ g" "\n"
        rf"$k = {fit_results['stiffness_N_m']:.2e}$ N/m" "\n"
        rf"$R^2 = {fit_results['R_squared']:.5f}$"
)

    plt.gca().text(
        0.04, 0.82,
        textstr,
        transform=plt.gca().transAxes,
        fontsize=12,
        verticalalignment="top",
        bbox=dict(boxstyle="round",edgecolor="grey",alpha=0.8))

    plt.tight_layout()

    plt.savefig(
        OUTPUT_PLOT,
        dpi=300
    )

    plt.show()


# ============================================================
# RESULTS
# ============================================================

def print_results(summary, fit_results):

    print("\n" + "=" * 70)
    print("MEASUREMENT SUMMARY")
    print("=" * 70)

    for _, row in summary.iterrows():

        print(
            f"\n{row['description']}"
            f"\n  Added mass = {row['added_mass_g']:.3f} g"
            f"\n  Mean f0    = {row['mean_frequency_Hz']:.6f} Hz"
            f"\n  Std f0     = {row['std_frequency_Hz']:.6f} Hz"
        )

    print("\n" + "=" * 70)
    print("CALIBRATION RESULT")
    print("=" * 70)

    print(
        f"\nEffective mass m0 = "
        f"{fit_results['effective_mass_g']:.3f} g"
    )

    print(
        f"Effective stiffness k = "
        f"{fit_results['stiffness_N_m']:.3f} N/m"
    )

    print(
        f"Linear-fit R² = "
        f"{fit_results['R_squared']:.6f}"
    )


def print_drift_check(summary):

    (
        initial,
        final,
        difference,
        relative_difference_percent,
    ) = check_zero_load_drift(summary)

    print("\n" + "=" * 70)
    print("ZERO-LOAD DRIFT CHECK")
    print("=" * 70)

    print(
        f"\nInitial zero-load f0 = {initial:.6f} Hz"
    )

    print(
        f"Final zero-load f0   = {final:.6f} Hz"
    )

    print(
        f"Difference           = {difference:+.6f} Hz"
    )

    print(
        f"Relative difference  = "
        f"{relative_difference_percent:+.4f} %"
    )

    print(
        "\nThe final zero-load measurement is not included "
        "in the mass-loading fit."
    )

    print(
        "If this difference is large compared with the repeatability "
        "of the measurements, investigate mechanical or thermal drift "
        "before accepting the calibration."
    )


# ============================================================
# MAIN
# ============================================================

def main():

    df = collect_measurements()

    summary = calculate_summary(df)

    fit_results = fit_effective_mass(summary)

    print_results(
        summary,
        fit_results
    )

    print_drift_check(summary)

    plot_fit(
        summary,
        fit_results
    )

    # Save every individual measurement
    df.to_csv(
        OUTPUT_CSV,
        index=False
    )

    print(
        f"\nRaw measurements saved to:\n{OUTPUT_CSV}"
    )

    print(
        f"\nCalibration plot saved to:\n{OUTPUT_PLOT}"
    )


if __name__ == "__main__":
    main()