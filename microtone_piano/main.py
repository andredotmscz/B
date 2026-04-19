import sys
import sounddevice as sd
import numpy as np

SAMPLERATE = 44100
start_idx = 0

from ADSR_ai import ADSREnvelope # AI Written

'''
adsr = ADSREnvelope(
    attack=0.3,
    decay=0.6,
    sustain_level=1,
    release=0.6,
    sample_rate=SAMPLERATE
)
'''
adsr = ADSREnvelope(
    attack=0.9, # 0.001s to 2s
    decay=0.9, # 0.005s to 2s
    sustain_level=0.9, # 0.0s to 1.0s
    release=0.9, # 0.01s to 5s
    sample_rate=SAMPLERATE
)

def soft_square(t, on_duration, off_duration, ramp_time):

    ramp_time = min(ramp_time, on_duration / 2)

    period = on_duration + off_duration
    phase = t % period

    ramp_up   = (phase < ramp_time)
    fully_on  = (phase >= ramp_time) & (phase < on_duration - ramp_time)
    ramp_down = (phase >= on_duration - ramp_time) & (phase < on_duration)
    fully_off = (phase >= on_duration)

    amp = np.zeros_like(t)
    amp += (phase / ramp_time)                          * ramp_up
    amp += 1.0                                          * fully_on
    amp += (on_duration - phase) / ramp_time            * ramp_down
    # fully_off contributes 0, no term needed

    return amp

def callback(outdata, frames, time, status):
    if status:
        print(status, file=sys.stderr)
    global start_idx
    t = (start_idx + np.arange(frames)) / SAMPLERATE
    t = t.reshape(-1, 1)

    freq = 440.0

    tremolo_on_duration = 0.08
    tremolo_off_duration = 0.1

    amp_arr = soft_square(t, tremolo_on_duration, tremolo_off_duration, ramp_time=0.005)
    #amp_arr = np.ones((frames, 1))

    vibrato_freq = 4
    vibrato_depth = 10 # Hz deviation +- Hz
    phase = 2 * np.pi * freq * t - (vibrato_depth / vibrato_freq) * np.cos(2 * np.pi * vibrato_freq * t)

    # ADSR
    envelope = adsr.process(frames).reshape(-1, 1)
    outdata[:] = envelope * amp_arr * np.sin(phase)

    start_idx += frames

def main():
    with sd.OutputStream(channels=1, callback=callback, samplerate=SAMPLERATE):
        print('#' * 80)
        print('press Return to quit')
        print('#' * 80)
        input()

if __name__ == "__main__":
    main()
