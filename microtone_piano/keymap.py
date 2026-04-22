# maps keys to pitches
import dearpygui.dearpygui as dpg
import json
from state import state

# Constants
REFERENCE_FREQ = 263.09212028971103 / (2.0**4)
STEPS_PER_OCTAVE = 31

DPG_KEY_MAP = {
    "A": dpg.mvKey_A,
    "B": dpg.mvKey_B,
    "C": dpg.mvKey_C,
    "D": dpg.mvKey_D,
    "E": dpg.mvKey_E,
    "F": dpg.mvKey_F,
    "G": dpg.mvKey_G,
    "H": dpg.mvKey_H,
    "I": dpg.mvKey_I,
    "J": dpg.mvKey_J,
    "K": dpg.mvKey_K,
    "L": dpg.mvKey_L,
    "M": dpg.mvKey_M,
    "N": dpg.mvKey_N,
    "O": dpg.mvKey_O,
    "P": dpg.mvKey_P,
    "Q": dpg.mvKey_Q,
    "R": dpg.mvKey_R,
    "S": dpg.mvKey_S,
    "T": dpg.mvKey_T,
    "U": dpg.mvKey_U,
    "V": dpg.mvKey_V,
    "W": dpg.mvKey_W,
    "X": dpg.mvKey_X,
    "Y": dpg.mvKey_Y,
    "Z": dpg.mvKey_Z,

    "0": dpg.mvKey_0,
    "1": dpg.mvKey_1,
    "2": dpg.mvKey_2,
    "3": dpg.mvKey_3,
    "4": dpg.mvKey_4,
    "5": dpg.mvKey_5,
    "6": dpg.mvKey_6,
    "7": dpg.mvKey_7,
    "8": dpg.mvKey_8,
    "9": dpg.mvKey_9,

    "[": dpg.mvKey_Open_Brace,
    "]": dpg.mvKey_Close_Brace,
    ",": dpg.mvKey_Comma,
    ".": dpg.mvKey_Period,

    ";": 609, # semicolon on ernest's laptop
}

# Helper Functions
def steps_to_freq(steps: int, reference: float = REFERENCE_FREQ) -> float:
    """Convert a number of 31 EDO steps from the reference frequency to Hz."""
    result = reference * (2.0 ** (steps / STEPS_PER_OCTAVE))
    return result

with open("keymapping.json") as f:
    keymapjson = json.load(f)
layouts = keymapjson["layouts"]

key_freq_map = {}
def refresh_key_freq_map():
    key_freq_map.clear()
    for keyname, step in layouts[state.current_keymap]["keys"].items():
        key_freq_map[ DPG_KEY_MAP[keyname] ] = steps_to_freq(step)

refresh_key_freq_map()

def key_to_freq(key: int) -> float | None:
    """Return the frequency for a given dpg keycode, or None if unmapped."""
    return key_freq_map.get(key, None)

def key_to_step(key: int) -> int | None:
    """Return the 31 EDO step for a given dpg keycode, or None if unmapped."""
    return key_freq_map.get(key, None)
