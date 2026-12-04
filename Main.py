import numpy as np
from rigol_dg1022 import RigolDG
from time import time

from pi_e_625 import pi_e_625
from mitutoyo import mitutoyo
from measurements import frequencyDependence, viscosity1D
from newsfa import sfa
from calibration import calibrateAir, calibrateDistance

def main(findNorm = True) -> None:
    ctrlNormal: sfa = sfa(SN="A9JSTXTQA")
    ctrlShear: sfa = sfa(SN="A9TQAG5OA")
    freqGen: RigolDG = RigolDG()
    zStage = pi_e_625()
    hDev = mitutoyo()

    freqGen.set_waveform(1, "SIN")
    freqGen.set_waveform(2, "SIN")
    freqGen.set_output(1, True)
    freqGen.set_output(2, True)

    # optNormal, optShear = calibrateAir(ctrlNormal, ctrlShear, freqGen, [799, 800], [458, 459])
    # print(optNormal)
    # print(optShear)
    # optNormal = [np.float64(799.5412980409583), np.float64(1390.7325160957575), np.float64(6.963078750138976)]
    # optShear = [np.float64(458.70261956321445), np.float64(48.603663454507775), np.float64(5.278350087259625)]
    optNormal = [np.float64(799.3488829103336), np.float64(6976.641174505155), np.float64(7.645621752414921)]
    optShear = [np.float64(458.7629170376331), np.float64(48.032203795935565), np.float64(4.913146052740965)]
    freqGen.set_frequency(1, optNormal[0])
    freqGen.set_frequency(2, optShear[0])
    freqGen.set_output(2, False)
    # distanceCalibration = calibrateDistance(ctrlNormal, zStage, hDev, start_V=10, max_V=110)
    if np.random.randint(0,1):
        input("\nLadies and gents, this is the moment you've waited for\n")
        print("(Whoa)")
    else:
        input("\nIt's now time for the moment you've been waiting for!\n")
        print("Tam\nTam\nTamteramtam\n...")
    # freqGen.set_amplitude(1, 20)
    #vis = viscosity1D(ctrlNormal, freqGen, zStage, hDev, optNormal[0], Kp=4/np.pi, pll_tol=(0.1/180)*np.pi)
    # print(vis)

    # fNormalMin = 795
    # fNormalMax = 825

    # fShearMin = 450
    # fShearMax = 480

    # resolution = 0.001

    # if findNorm:
    #     freqs = np.linspace(
    #         fShearMin,
    #         fShearMax,
    #         int((fShearMax - fShearMin) / resolution + 1),
    #         endpoint=True,
    #     )
    #     frequencyDependence(
    #         ctrlNormal,
    #         ctrlShear,
    #         freqGen,
    #         fNormalMin,
    #         fNormalMax,
    #         freqs,
    #     )
    # else:
    #     freqs = np.flip(np.linspace(
    #         fNormalMin,
    #         fNormalMax,
    #         int((fNormalMax - fNormalMin) / resolution + 1),
    #         endpoint=True,
    #     ))
    #     frequencyDependence(
    #         ctrlNormal, ctrlShear, freqGen, fShearMin, fShearMax, freqs, findNorm=False, Kp=1/(4*np.pi), iterations=20
    #     )
    
    freqGen.set_output(1, False)
    freqGen.set_output(2, False)
    freqGen.close()

    ctrlNormal.close()
    ctrlShear.close()

    hDev.close()
    zStage.close()
    

if __name__ == "__main__":
    t1 = time()

    # main()
    main(False)
    
    print(f"Took: {time()-t1}s")
