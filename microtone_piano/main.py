import sys
import sounddevice as sd
import numpy as np
import dearpygui.dearpygui as dpg

start_idx = 0

from ADSR import ADSREnvelope, PRESETS # AI Written
import config

# Global Constants
SAMPLERATE = config.SAMPLERATE
CHANNELS = config.CHANNELS
TREMOLO_DUTY_CYCLE = 0.5

# Global Variables
adsr = PRESETS["piano"]



class SynthState:
    tremolo_duration = 0.2
    tremolo_ramp_fraction = 0.2 # amount of time spent ramping relative to total tremolo cycle
    tremolo_phase = 0 # phase accumulation in radians

    vibrato_freq = 4
    vibrato_depth = 0 # Hz deviation +- Hz

state = SynthState()

# AUDIO HANDLING
def soft_square_phase(phase, on_fraction, ramp_fraction, period):
    """Compute soft square from explicit phase [0, 2pi] instead of time."""
    t_in_period = (phase % (2 * np.pi)) / (2 * np.pi)  # normalise to [0, 1]
    on_duration = on_fraction
    ramp = min(ramp_fraction, on_duration / 2)

    ramp_up   = t_in_period < ramp
    fully_on  = (t_in_period >= ramp) & (t_in_period < on_duration - ramp)
    ramp_down = (t_in_period >= on_duration - ramp) & (t_in_period < on_duration)

    amp = np.zeros_like(phase)
    amp += (t_in_period / ramp)                          * ramp_up
    amp += 1.0                                           * fully_on
    amp += (on_duration - t_in_period) / ramp            * ramp_down

    return amp

# Audio Callback
def audio_callback(outdata, frames, time, status):
    if status:
        print(status, file=sys.stderr)
    global start_idx
    t = (start_idx + np.arange(frames)) / SAMPLERATE
    t = t.reshape(-1, 1)

    freq = 440.0

    tremolo_rate = 1.0 / state.tremolo_duration
    phase_increment = 2 * np.pi * tremolo_rate / SAMPLERATE
    tremolo_phases = state.tremolo_phase + phase_increment * np.arange(frames).reshape(-1, 1)
    state.tremolo_phase = float(tremolo_phases[-1, 0] + phase_increment) % (2 * np.pi)

    amp_arr = soft_square_phase(tremolo_phases, on_fraction = TREMOLO_DUTY_CYCLE, ramp_fraction=state.tremolo_ramp_fraction, period=state.tremolo_duration)
    
    phase = 2 * np.pi * freq * t - (state.vibrato_depth / state.vibrato_freq) * np.cos(2 * np.pi * state.vibrato_freq * t)

    # ADSR
    envelope = adsr.process(frames).reshape(-1, 1)
    outdata[:] = envelope * amp_arr * np.sin(phase)

    start_idx += frames





# GUI HANDLING
def on_tremolo_duration_change(sender, value):
    state.tremolo_duration = value

def main():
    dpg.create_context()
    dpg.create_viewport(title="Microtone Synth", width=config.RESOLUTION[0], height=config.RESOLUTION[1])
    dpg.setup_dearpygui()

    with sd.OutputStream(samplerate=SAMPLERATE, channels=CHANNELS, dtype="float32", callback=audio_callback):
        with dpg.window(label="Synth"):
            dpg.add_slider_float(label="Tremolo Duration", tag="tremolo_duration_slider", default_value=state.tremolo_duration,
                                 min_value=0.05, max_value=2.0, callback=on_tremolo_duration_change)

        dpg.show_viewport()
        dpg.toggle_viewport_fullscreen()
        dpg.start_dearpygui()

    dpg.destroy_context()

if __name__ == "__main__":
    main()
