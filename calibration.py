from AnalysisFunctions import fit_resonance
import time
import pandas as pd
import numpy as np
from rigol_dg1022 import RigolDG

from PIE625 import PIE625
from mitutoyo import Mitutoyo
from SR830 import SR830
import PLL

#leo

def calibrateAir(
    ctrlNormal: SR830,
    ctrlShear: SR830,
    freqGen: RigolDG,
    freqNormalRange: list[int | float] = [789.5, 794.5],
    freqShearRange: list[int | float] = [452.6, 457.6],
    delay: int | float = 1.0,
    denseHalfwidth=3.0,
    denseStep=0.1,
    fitMaxFev=5000,
    progress_callback=None,
    accelerometer_sensitivity=0.22,
    rms=True,
) -> dict:

    # ========================================================
    # 1. INITIAL RESONANCE SEARCH (PLL)
    # ========================================================

    optNormal, optShear = PLL.PLL2x1D(
        ctrlNormal,
        ctrlShear,
        freqGen,
        freqNormalRange,
        freqShearRange,
        delay=delay,
        points=[20, 7],
        iterations=20,
        Kp=1 / (4 * np.pi),
        tolerance=(0.1 / 180) * np.pi,
        progress_callback=progress_callback,
    )

    print("STEP 3: PLL2x1D finished")
    print("optNormal =", optNormal)
    print("optShear =", optShear)

    fNormal = optNormal[0]

    # ========================================================
    # 2. DEFINE DENSE FREQUENCY SWEEP
    # ========================================================

    numPts = int(
        round((2 * denseHalfwidth) / denseStep)
    ) + 1

    freqsDenseNormal = np.linspace(
        fNormal - denseHalfwidth,
        fNormal + denseHalfwidth,
        numPts
    )

    ampsDenseNormal = np.empty_like(freqsDenseNormal)
    phasesDenseNormal = np.empty_like(freqsDenseNormal)

    # ========================================================
    # 3. MEASURE FREQUENCY RESPONSE
    # ========================================================

    print("STEP 4: starting dense sweep")

    for i, f in enumerate(freqsDenseNormal):

        freqGen.set_frequency(1, f)

        time.sleep(delay)

        amplitude = ctrlNormal.readAmplitude()
        phase = ctrlNormal.readPhase()

        ampsDenseNormal[i] = amplitude
        phasesDenseNormal[i] = phase

        if progress_callback is not None:

            progress_callback(
                "dense_sweep",
                i + 1,
                len(freqsDenseNormal),
                f,
                amplitude,
                phase,
            )

        print(
            f"[CAL] Dense sweep: "
            f"f={f:.3f} Hz, "
            f"A={amplitude:.6f} V, "
            f"phase={phase:.2f} deg"
        )

    print("STEP 5: dense sweep finished")

    # ========================================================
    # 4. PHYSICAL OSCILLATOR FIT
    # ========================================================

    print("STEP 6: starting physical oscillator fit")

    fit_result = fit_resonance(
        frequency=freqsDenseNormal,
        voltage=ampsDenseNormal,
        sensitivity=accelerometer_sensitivity,
        rms=rms,
        gamma_guess=5.0
    )

    # Extract fitted physical parameters

    f0Normal = fit_result["f0"]
    CNormal = fit_result["C"]
    gammaNormal = fit_result["gamma"]
    QNormal = fit_result["Q"]

    # ========================================================
    # 5. PRINT RESULTS
    # ========================================================

    print("\n" + "=" * 55)
    print("AIR CALIBRATION RESULTS - NORMAL MODE")
    print("=" * 55)

    print(
        f"Accelerometer sensitivity: "
        f"{accelerometer_sensitivity:.3f} V/g"
    )

    print(f"RMS to peak conversion: {rms}")

    print(
        f"\nArgmax frequency: "
        f"{fit_result['peak_frequency']:.6f} Hz"
    )

    print(
        f"Fitted natural frequency: "
        f"{f0Normal:.6f} "
        f"+/- {fit_result['f0_std']:.6f} Hz"
    )

    print(
        f"Frequency difference: "
        f"{f0Normal - fit_result['peak_frequency']:+.6f} Hz"
    )

    print(
        f"\nDriving constant C: "
        f"{CNormal:.6e} "
        f"+/- {fit_result['C_std']:.6e} m/s^2"
    )

    print(
        f"System damping gamma: "
        f"{gammaNormal:.6f} "
        f"+/- {fit_result['gamma_std']:.6f} s^-1"
    )

    print(f"Q-factor: {QNormal:.3f}")

    print(f"Fit R-squared: {fit_result['R2']:.6f}")

    print("=" * 55)

    # Set frequency generator to fitted natural frequency

    freqGen.set_frequency(1, round(f0Normal, 6))

    # ========================================================
    # 6. RETURN RESULTS
    # ========================================================

    return {

        # Original keys for GUI compatibility

        "f0": f0Normal,
        "C": CNormal,
        "gamma": gammaNormal,
        "frequencies": freqsDenseNormal,
        "amplitudes": ampsDenseNormal,
        "phases": phasesDenseNormal,

        # Additional physical results

        "omega0": fit_result["omega0"],
        "Q": QNormal,
        "R2": fit_result["R2"],
        "peak_frequency": fit_result["peak_frequency"],

        # Fit uncertainties

        "f0_std": fit_result["f0_std"],
        "C_std": fit_result["C_std"],
        "gamma_std": fit_result["gamma_std"],

        # Converted and fitted data

        "fit_frequencies": fit_result["frequencies"],
        "displacement": fit_result["displacement"],
        "fitted_displacement": fit_result["fitted_displacement"],

        # Calibration settings

        "accelerometer_sensitivity": accelerometer_sensitivity,
        "rms": rms,
    }

def calibrateDistance(
    ctrlNormal: SR830,
    z_stage: PIE625,
    height_dev: Mitutoyo,
    start_V=10.0,
    max_V=110.0,
    step_V=1.0,
    amp_fraction=0.05,
    delay=0.5,
):
    """


    Make sure to put the normal mode on resonance with a fitting amplitude.
    """

    print(f"\n[DIST] Moving Z-stage to {start_V} V for probe touch...")
    z_stage.absolute_voltage(start_V)
    time.sleep(1)
    input("Adjust probe to surface and back off, then press Enter.")

    A0 = ctrlNormal.readAmplitude()

    print(f"[DIST] Baseline A0 = {A0:.6f}")

    threshold = amp_fraction * A0
    maxPoints = int((max_V - start_V) / step_V) + 1
    amplitudes, heights = maxPoints * [0.0], maxPoints * [0.0]
    voltages = np.linspace(start_V, max_V, maxPoints, endpoint=True)

    for i, voltage in enumerate(voltages):
        z_stage.absolute_voltage(voltage)
        time.sleep(delay)

        A = ctrlNormal.readAmplitude()
        h = height_dev.measurement()

        print(f"[DIST] Approach V={voltage:.1f} → A={A:.6f}, h={h:.3f}")

        amplitudes[i] = A
        heights[i] = h

        if np.isfinite(A) and A < threshold:
            print(
                f"[DIST] Threshold reached at V={voltage:.1f} V; contact established."
            )

            voltages = voltages[: i + 1]
            amplitudes = amplitudes[: i + 1]
            heights = heights[: i + 1]
            break

    input("Zero the height gauge at contact point, then press Enter.")

    print("[DIST] Retracting from contact back to start...")
    amplitudesRetract, heightsRetract = len(voltages) * [0.0], len(voltages) * [0.0]
    voltagesRetract = np.flip(
        np.linspace(start_V, voltages[-1], len(voltages), endpoint=True)
    )

    for i, voltage in enumerate(voltagesRetract):
        z_stage.absolute_voltage(voltage)
        time.sleep(delay)
        A = ctrlNormal.readAmplitude()
        h = height_dev.measurement()
        print(f"[DIST] Retract V={voltage:.1f} → A={A:.6f}, h={h:.3f}")
        amplitudesRetract[i] = A
        heightsRetract[i] = h

    voltages = np.concatenate((voltages, voltagesRetract))
    amplitudes = np.concatenate((amplitudes, amplitudesRetract))
    heights = np.concatenate((heights, heightsRetract))

    df = pd.DataFrame(
        {"z_voltage": voltages, "amplitude": amplitudes, "height_mm": heights}
    )

    return df

