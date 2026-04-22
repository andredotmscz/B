from dataclasses import dataclass, field
import numpy as np

@dataclass
class Harmonic:
    multiple: float  # frequency multiplier relative to fundamental
    amplitude: float # relative amplitude 0.0 to 1.0

@dataclass  
class Timbre:
    harmonics: list[Harmonic] = field(default_factory=list)

    def synthesise(self, phase: np.ndarray) -> np.ndarray:
        """Given a carrier phase array, sum all harmonics."""
        output = np.zeros_like(phase)
        for h in self.harmonics:
            output += h.amplitude * np.sin(h.multiple * phase)
        return output

    @property
    def total_amplitude(self):
        return sum(h.amplitude for h in self.harmonics)

    def normalised_synthesise(self, phase: np.ndarray) -> np.ndarray:
        """Synthesise and normalise so total amplitude stays at 1.0."""
        output = self.synthesise(phase)
        total = self.total_amplitude
        if total > 0:
            output /= total
        return output
    
TIMBRES = {
    "sine": Timbre([
        Harmonic(1, 1.0),
    ]),
    "saw": Timbre([
        Harmonic(1, 1.0),
        Harmonic(2, 0.5),
        Harmonic(3, 0.333),
        Harmonic(4, 0.25),
        Harmonic(5, 0.2),
        Harmonic(6, 0.166),
        Harmonic(7, 0.143),
        Harmonic(8, 0.125),
    ]),
    "square": Timbre([
        Harmonic(1, 1.0),
        Harmonic(3, 0.333),
        Harmonic(5, 0.2),
        Harmonic(7, 0.143),
        Harmonic(9, 0.111),
    ]),
    "triangle": Timbre([
        Harmonic(1, 1.0),
        Harmonic(3, 0.111),
        Harmonic(5, 0.04),
        Harmonic(7, 0.02),
    ]),
    "organ": Timbre([
        Harmonic(1, 1.0),
        Harmonic(2, 0.8),
        Harmonic(3, 0.6),
        Harmonic(4, 0.4),
        Harmonic(5, 0.2),
    ]),
    "bell": Timbre([
        Harmonic(1,    1.0),
        Harmonic(2.76, 0.6),  # inharmonic partials give bell its character
        Harmonic(5.4,  0.3),
        Harmonic(7.13, 0.1),
    ]),
}