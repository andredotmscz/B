from state import state, compressor, Sushold
import numpy as np
from config import SAMPLERATE
import sys

# Constants
TREMOLO_DUTY_CYCLE = 0.5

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
        if voice.release_key in state.voice_release_set:
            voice.adsr.note_off()  # release immediately
            state.voice_release_set.discard(voice.release_key)
        state.voices.append(voice)

    # release existing voices
    for voice in state.voices:
        if voice.release_key in state.voice_release_set and not voice.adsr.is_done():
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

    if n_voices > 0:
        output *= 1.0 / np.sqrt(n_voices)

    output = np.tanh(output)
    output = compressor.process(output)  # even out dynamics

    outdata[:] = amp_arr * output