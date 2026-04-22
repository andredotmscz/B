# Contains all shared data between gui.py and audio.py

import queue
from dataclasses import dataclass, field
import numpy as np
from ADSR import make_envelope # AI Written
from config import SAMPLERATE
from timbre import TIMBRES
from enum import Enum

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

    current_adsr: str = "original"
    current_timbre: str = "sine"
    current_keymap: str = "default" # MUST CALL keymap.refresh_key_freq_map() on change

class Sushold(Enum):
    NONE = 0
    SUSTAIN = 1
    HOLD = 2

class Voice:
    def __init__(self, freq, preset_name, release_key, sushold):
        self.release_key = release_key
        self.freq = freq
        self.carrier_phase = 0.0
        self.adsr = make_envelope(preset_name)
        self.sushold = sushold

    def is_done(self):
        return self.adsr.is_done()

    def process(self, frames, vibrato_phases):
        envelope = self.adsr.process(frames).reshape(-1, 1)

        if state.vibrato_on:
            vibrato = np.sin(vibrato_phases).reshape(-1, 1)
            freq = self.freq * (1.0 + state.vibrato_depth * vibrato)
        else:
            freq = np.full((frames, 1), self.freq)

        carrier_increment = 2 * np.pi * freq / SAMPLERATE

        base = self.carrier_phase
        increments = carrier_increment * np.arange(frames).reshape(-1, 1)
        carrier_phases = base + increments

        # always safe scalar extraction
        self.carrier_phase = float(
            (carrier_phases[-1, 0] + carrier_increment[-1, 0]) % (2 * np.pi)
        )

        phase = carrier_phases
        signal = TIMBRES[state.current_timbre].normalised_synthesise(phase)

        return envelope * signal

class Compressor:
    def __init__(self, threshold=0.3, ratio=4.0, attack=0.01, release=0.1, sample_rate=SAMPLERATE):
        self.threshold = threshold
        self.ratio = ratio
        self.attack_coef = np.exp(-1.0 / (attack * sample_rate))
        self.release_coef = np.exp(-1.0 / (release * sample_rate))
        self.envelope = 0.0

    def process(self, output):
        for i in range(len(output)):
            x = abs(output[i])

            # envelope follower
            if x > self.envelope:
                self.envelope = self.attack_coef * self.envelope + (1 - self.attack_coef) * x
            else:
                self.envelope = self.release_coef * self.envelope + (1 - self.release_coef) * x

            # gain computation
            if self.envelope > self.threshold:
                gain = self.threshold + (self.envelope - self.threshold) / self.ratio
                gain /= self.envelope
            else:
                gain = 1.0

            output[i] *= gain

        return output

# State
state = SynthState()
compressor = Compressor(attack=0.01, release=0.12, threshold=0.55, ratio=3.0)