import numpy as np
from enum import Enum, auto
import json
from pathlib import Path
from dataclasses import dataclass

from config import SAMPLERATE, CHANNELS

'''
Contains all the ADSR classes, and loads the ADSR presets
'''

class ADSRStage(Enum):
    ATTACK = auto()
    DECAY = auto()
    SUSTAIN = auto()
    RELEASE = auto()
    DONE = auto()

class ADSREnvelope:
    def __init__(self, attack, decay, sustain_level, release):
        """
        attack, decay, release: duration in seconds
        sustain_level: amplitude level 0.0 to 1.0
        """
        self.attack_samples = int(attack * SAMPLERATE)
        self.decay_samples = int(decay * SAMPLERATE)
        self.sustain_level = sustain_level
        self.release_samples = int(release * SAMPLERATE)

        self.stage = ADSRStage.ATTACK
        self.stage_idx = 0  # samples elapsed within current stage

    def note_off(self):
        """Call this when the key is released."""
        if self.stage != ADSRStage.DONE:
            self.stage = ADSRStage.RELEASE
            self.stage_idx = 0

    def is_done(self):
        return self.stage == ADSRStage.DONE

    def process(self, frames):
        """Returns an envelope array of length `frames` with values in [0, 1]."""
        envelope = np.zeros(frames)
        idx = 0

        while idx < frames and self.stage != ADSRStage.DONE:
            remaining = frames - idx

            if self.stage == ADSRStage.ATTACK:
                n = min(remaining, self.attack_samples - self.stage_idx)
                t = (self.stage_idx + np.arange(n)) / self.attack_samples
                envelope[idx:idx + n] = t
                self.stage_idx += n
                idx += n
                if self.stage_idx >= self.attack_samples:
                    self.stage = ADSRStage.DECAY
                    self.stage_idx = 0

            elif self.stage == ADSRStage.DECAY:
                n = min(remaining, self.decay_samples - self.stage_idx)
                t = (self.stage_idx + np.arange(n)) / self.decay_samples
                envelope[idx:idx + n] = 1.0 - (1.0 - self.sustain_level) * t
                self.stage_idx += n
                idx += n
                if self.stage_idx >= self.decay_samples:
                    self.stage = ADSRStage.SUSTAIN
                    self.stage_idx = 0

            elif self.stage == ADSRStage.SUSTAIN:
                envelope[idx:idx + remaining] = self.sustain_level
                idx += remaining

            elif self.stage == ADSRStage.RELEASE:
                n = min(remaining, self.release_samples - self.stage_idx)
                t = (self.stage_idx + np.arange(n)) / self.release_samples
                envelope[idx:idx + n] = self.sustain_level * (1.0 - t)
                self.stage_idx += n
                idx += n
                if self.stage_idx >= self.release_samples:
                    self.stage = ADSRStage.DONE
                    self.stage_idx = 0

        return envelope
    

@dataclass
class ADSRValues:
    attack: float
    decay: float
    sustain_level: float
    release: float
 
    def load(self) -> ADSREnvelope:
        return ADSREnvelope(**vars(self))
 
 # Load Presets
with open(Path(__file__).parent / "PresetData/ADSRpresets.json") as f:
    PRESETS = json.load(f)

# Generate new ADSR
def make_envelope(preset_name: str) -> ADSREnvelope:
    return ADSREnvelope(**PRESETS[preset_name])