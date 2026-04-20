import sys
import sounddevice as sd
import numpy as np
import dearpygui.dearpygui as dpg
from dataclasses import dataclass, field
import queue


start_idx = 0

from ADSR import ADSREnvelope, PRESETS, make_envelope # AI Written
import config
from keymap import key_to_freq, set_reference, transpose

# Global Constants
SAMPLERATE = config.SAMPLERATE
CHANNELS = config.CHANNELS
TREMOLO_DUTY_CYCLE = 0.5

# Global Variables
adsr = "piano"
active_keys = set()

# AUDIO HANDLING
@dataclass
class SynthState:
    vibrato_on: bool = False
    vibrato_freq: float = 4.0
    vibrato_depth: float = 10.0
    vibrato_phase: float = 0.0

    tremolo_on: bool = False
    tremolo_duration: float = 0.2
    tremolo_ramp_fraction: float = 0.05
    tremolo_phase: float = 0.0

    voices: list = field(default_factory=list)
    voice_queue: queue.Queue = field(default_factory=queue.Queue)
    voice_release_set: set = field(default_factory=set)

    recording: bool = False
    recording_audio: list = field(default_factory=list)
    recording_events: list = field(default_factory=list)

state = SynthState()

class Voice:
    def __init__(self, freq, ADSR_preset_name):
        self.freq = freq
        self.carrier_phase = 0.0
        self.adsr = make_envelope(ADSR_preset_name)

    def is_done(self):
        return self.adsr.is_done()

    def process(self, frames, vibrato_phases):
        carrier_increment = 2 * np.pi * self.freq / SAMPLERATE
        carrier_phases = self.carrier_phase + carrier_increment * np.arange(frames).reshape(-1, 1)
        self.carrier_phase = float(carrier_phases[-1, 0] + carrier_increment) % (2 * np.pi)

        envelope = self.adsr.process(frames).reshape(-1, 1)
        phase = carrier_phases
        if state.vibrato_on:
            phase -= (state.vibrato_depth / state.vibrato_freq) * np.cos(vibrato_phases)

        signal  = 1.0   * np.sin(phase)
        signal += 0.5   * np.sin(2 * phase)
        signal += 0.25  * np.sin(3 * phase)
        signal += 0.125 * np.sin(4 * phase)

        return envelope * signal
    
class Compressor:
    def __init__(self, threshold=0.3, ratio=4.0, attack=0.01, release=0.1, sample_rate=SAMPLERATE):
        self.threshold = threshold
        self.ratio = ratio
        self.attack_coef = np.exp(-1.0 / (attack * sample_rate))
        self.release_coef = np.exp(-1.0 / (release * sample_rate))
        self.envelope = 0.0

    def process(self, output):
        peak = float(np.max(np.abs(output)))
        if peak > self.envelope:
            self.envelope = self.attack_coef * self.envelope + (1 - self.attack_coef) * peak
        else:
            self.envelope = self.release_coef * self.envelope + (1 - self.release_coef) * peak

        if self.envelope > self.threshold:
            gain = self.threshold + (self.envelope - self.threshold) / self.ratio
            gain /= self.envelope
        else:
            gain = 1.0

        return output * gain

compressor = Compressor(attack=0.02, release=0.2, threshold=0.5, ratio=3.0)

def soft_square_phase(phase, on_fraction, ramp_fraction):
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

    # add new voices if they are meant to be added (not in release)
    while not state.voice_queue.empty():
        voice = state.voice_queue.get_nowait()
        if voice.freq in state.voice_release_set:
            voice.adsr.note_off()  # release immediately
            state.voice_release_set.discard(voice.freq)
        state.voices.append(voice)

    # release existing voices
    for voice in state.voices:
        if voice.freq in state.voice_release_set and not voice.adsr.is_done():
            voice.adsr.note_off()
    state.voice_release_set.clear()

    # tremolo
    tremolo_rate = 1.0 / state.tremolo_duration
    tremolo_increment = 2 * np.pi * tremolo_rate / SAMPLERATE
    tremolo_phases = state.tremolo_phase + tremolo_increment * np.arange(frames).reshape(-1, 1)
    state.tremolo_phase = float(tremolo_phases[-1, 0] + tremolo_increment) % (2 * np.pi)

    if state.tremolo_on:
        amp_arr = soft_square_phase(tremolo_phases, on_fraction=TREMOLO_DUTY_CYCLE, ramp_fraction=state.tremolo_ramp_fraction)
    else:
        amp_arr = np.ones((frames, 1))

    # vibrato
    vibrato_increment = 2 * np.pi * state.vibrato_freq / SAMPLERATE
    vibrato_phases = state.vibrato_phase + vibrato_increment * np.arange(frames).reshape(-1, 1)
    state.vibrato_phase = float(vibrato_phases[-1, 0] + vibrato_increment) % (2 * np.pi)

    # save count of voices
    n_voices = len(state.voices)

    # sum all voices
    output = np.zeros((frames, 1))
    for voice in state.voices:
        output += voice.process(frames, vibrato_phases)
    state.voices = [v for v in state.voices if not v.is_done()]

    output = compressor.process(output)  # even out dynamics
    output = np.tanh(output)

    outdata[:] = amp_arr * output

# GUI HANDLING

# GUI Handlers
def on_tremolo_duration_change(sender, value):
    state.tremolo_duration = value

def on_tremolo_toggle(sender, value):
    state.tremolo_on = value

def on_vibrato_frequency_change(sender, value):
    state.vibrato_freq = value

def on_vibrato_depth_change(sender, value):
    state.vibrato_depth = value

def on_vibrato_toggle(sender, value):
    state.vibrato_on = value

# Keypress Handlers
def on_key_down(sender, key):
    if key not in active_keys:  # only triggers logic on first frame the key is seen
        active_keys.add(key)
        freq = key_to_freq(key)
        if freq is not None:
            state.voice_queue.put(Voice(freq, adsr))

def on_key_release(sender, key):
    freq = key_to_freq(key)
    active_keys.discard(key)
    if freq is not None:
        state.voice_release_set.add(freq)

def main():
    dpg.create_context()
    dpg.create_viewport(title="Microtone Synth", width=config.RESOLUTION[0], height=config.RESOLUTION[1])
    dpg.setup_dearpygui()

    with dpg.handler_registry():
        dpg.add_key_press_handler(callback=on_key_down)
        dpg.add_key_release_handler(callback=on_key_release)

    with sd.OutputStream(samplerate=SAMPLERATE, channels=CHANNELS, dtype="float32", callback=audio_callback):
        with dpg.window(label="Synth", width=1920, height=500):
            with dpg.group(horizontal=True):
                # Tremolo
                with dpg.child_window(label="Tremolo", width=500, height=300):
                    # Tremolo Duration
                    dpg.add_slider_float(label="Tremolo Duration", tag="tremolo_duration_slider", default_value=state.tremolo_duration,
                                        min_value=0.05, max_value=2.0, callback=on_tremolo_duration_change, width=300)
                    
                    # Tremolo Toggle
                    dpg.add_checkbox(label="Tremolo Toggle", default_value=state.tremolo_on, callback=on_tremolo_toggle)

                # Vibrato
                with dpg.child_window(label="Vibrato", width=500, height=300):
                    # Vibrato Frequency
                    dpg.add_slider_float(label="Vibrato Frequency", tag="vibrato_frequency_slider", default_value=state.vibrato_freq,
                                        min_value=0.2, max_value=20.0, callback=on_vibrato_frequency_change, width=300)
                    
                    # Vibrato Depth
                    dpg.add_slider_float(label="Vibrato Depth", tag="vibrato_depth_slider", default_value=state.vibrato_depth,
                                        min_value=0, max_value=50.0, callback=on_vibrato_depth_change, width=300)

                    # Vibrato Toggle
                    dpg.add_checkbox(label="Vibrato Toggle", default_value=state.vibrato_on, callback=on_vibrato_toggle)
            

        dpg.show_viewport()
        dpg.toggle_viewport_fullscreen()
        dpg.start_dearpygui()

    dpg.destroy_context()

if __name__ == "__main__":
    main()
