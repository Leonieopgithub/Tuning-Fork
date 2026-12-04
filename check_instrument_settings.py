import time
from SR830 import SR830
from Rigol import Rigol

NORMAL_SR830_SN = "A9JSTXTQA"

lockin = SR830(serial_number=NORMAL_SR830_SN)
rigol = Rigol()

try:

    rigol.set_waveform(1, "SIN")
    rigol.set_frequency(1, 800.0)
    rigol.set_output(1, True)

    lockin.set_sine_out_amplitude(0.02)

    time.sleep(3)

    print("\n--- RIGOL SETTINGS ---")

    print("Frequency:", rigol.get_frequency(1))
    print("Waveform:", rigol.get_waveform(1))
    print("Output:", rigol.get_output_state(1))

    print("\n--- SR830 SETTINGS ---")

    print("Reference source:", lockin._write_read("FMOD?"))
    print("Reference frequency:", lockin._write_read("FREQ?"))
    print("Detection harmonic:", lockin._write_read("HARM?"))
    print("Time constant index:", lockin._write_read("OFLT?"))
    print("Filter slope index:", lockin._write_read("OFSL?"))
    print("Drive amplitude:", lockin._write_read("SLVL?"))
    print("Sensitivity index:", lockin._write_read("SENS?"))
    print("Instrument status:", lockin._write_read("LIAS?"))

    print("\n--- LIVE STATUS CHECK ---")

    for i in range(10):

        time.sleep(1)

        status = int(lockin._write_read("LIAS?"))
        amplitude = lockin.read_amplitude()
        frequency = lockin._write_read("FREQ?")

        print(
            f"Measurement {i+1}: "
            f"Status = {status} | "
            f"Amplitude = {amplitude:.6f} V | "
            f"Frequency = {frequency} Hz"
    )

finally:

    lockin.set_sine_out_amplitude(0.0)
    rigol.set_output(1, False)

    lockin.close()
    rigol.close()