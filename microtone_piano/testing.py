from keymap import steps_to_freq
import numpy as np
for name, step in [("C4",0),("E4",10),("G4",18),("A4",23),("C5",31)]:
    freq = steps_to_freq(step)
    just = {"C4":261.63,"E4":327.03,"G4":392.44,"A4":440.0,"C5":523.25}
    cents_off = 1200 * np.log2(freq / just[name])
    print(f"{name}: {freq:.2f}Hz ({cents_off:+.1f} cents from just)")