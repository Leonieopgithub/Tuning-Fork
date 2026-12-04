"""
Test communication with the Mitutoyo height gauge.

No automatic stage movement is performed.
"""

#leonie

import time
import numpy as np

from mitutoyo import Mitutoyo


def main():

    with Mitutoyo() as gauge:

        print("\nDevice information:")
        print(gauge.info())

        print("\nStarting height measurements...")
        print("Press Ctrl+C to stop.\n")

        start_time = time.monotonic()

        try:

            while True:

                height = gauge.measurement()

                elapsed = time.monotonic() - start_time

                if np.isfinite(height):

                    print(
                        f"Time: {elapsed:8.2f} s | "
                        f"Height: {height:.6f}"
                    )

                else:

                    print("Invalid height measurement.")

                time.sleep(0.5)

        except KeyboardInterrupt:

            print("\nMeasurement stopped.")


if __name__ == "__main__":
    main()