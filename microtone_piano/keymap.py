# maps keys to pitches, currently with a set keymapping only
import dearpygui.dearpygui as dpg

REFERENCE_FREQ = 263.09212028971103
STEPS_PER_OCTAVE = 31

def steps_to_freq(steps: int, reference: float = REFERENCE_FREQ) -> float:
    """Convert a number of 31 EDO steps from the reference frequency to Hz."""
    result = reference * (2.0 ** (steps / STEPS_PER_OCTAVE))
    print(steps, result)
    return result

KEY_STEP_MAP = {
    # row 1
    dpg.mvKey_Q:             0,
    dpg.mvKey_W:             1,
    dpg.mvKey_E:             2,
    dpg.mvKey_R:             3,
    dpg.mvKey_T:             4,
    dpg.mvKey_Y:             5,
    dpg.mvKey_U:             6,
    dpg.mvKey_I:             7,
    dpg.mvKey_O:             8,
    dpg.mvKey_P:             9,
    dpg.mvKey_Open_Brace:    10,
    dpg.mvKey_Close_Brace:   11,

    # row 2
    dpg.mvKey_A:             12,
    dpg.mvKey_S:             13,
    dpg.mvKey_D:             14,
    dpg.mvKey_F:             15,
    dpg.mvKey_G:             16,
    dpg.mvKey_H:             17,
    dpg.mvKey_J:             18,
    dpg.mvKey_K:             19,
    dpg.mvKey_L:             20,
    601:     21, # semicolon on ernest's laptop
    596:    22, # apostrophe on ernest's laptop

    # row 3
    dpg.mvKey_Z:             23,
    dpg.mvKey_X:             24,
    dpg.mvKey_C:             25,
    dpg.mvKey_V:             26,
    dpg.mvKey_B:             27,
    dpg.mvKey_N:             28,
    dpg.mvKey_M:             29,
    dpg.mvKey_Comma:         30,
    dpg.mvKey_Period:         31,
}

# precompute freq for each key
KEY_FREQ_MAP = {key: steps_to_freq(step) for key, step in KEY_STEP_MAP.items()}

def key_to_freq(key: int) -> float | None:
    """Return the frequency for a given dpg keycode, or None if unmapped."""
    return KEY_FREQ_MAP.get(key, None)

def key_to_step(key: int) -> int | None:
    """Return the 31 EDO step for a given dpg keycode, or None if unmapped."""
    return KEY_STEP_MAP.get(key, None)

def set_reference(freq: float):
    """Update the reference frequency and recompute all key frequencies."""
    global REFERENCE_FREQ
    REFERENCE_FREQ = freq
    for key, step in KEY_STEP_MAP.items():
        KEY_FREQ_MAP[key] = steps_to_freq(step, freq)

def transpose(steps: int):
    """Shift all keys up or down by a number of 31 EDO steps."""
    for key in KEY_STEP_MAP:
        KEY_STEP_MAP[key] += steps
    for key, step in KEY_STEP_MAP.items():
        KEY_FREQ_MAP[key] = steps_to_freq(step)