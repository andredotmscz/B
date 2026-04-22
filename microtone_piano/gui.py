# Handles the creation and usage of GUI
import dearpygui.dearpygui as dpg
from state import state, Voice, Sushold
from keymap import key_to_freq
from config import RESOLUTION

active_keys = set()
current_octave = 4
current_sushold = Sushold.NONE

# Helper functions
def set_current_octave(new_octave):
    global current_octave
    current_octave = new_octave
    dpg.set_value("octave_slider", current_octave)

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

def on_octave_change(sender, value):
    set_current_octave(value)

# Keypress Handlers
def on_key_down(sender, key):

    # Keys to handle:
    # Exit key
    # Octave keys
    # Sustain key
    # Note keys

    # Exit key
    if key == dpg.mvKey_Escape:
        dpg.stop_dearpygui()

    # Octave keys
    octave_keys = [dpg.mvKey_1, dpg.mvKey_2, dpg.mvKey_3, dpg.mvKey_4, dpg.mvKey_5, dpg.mvKey_6]
    starting_octave = 1
    if key in octave_keys:
        for index, octave_key in enumerate(octave_keys):
            if key == octave_key:
                set_current_octave(starting_octave + index)


    # Sustain key
    global current_sushold
    if key == dpg.mvKey_LShift:
        if key not in active_keys:
            if current_sushold == Sushold.SUSTAIN:
                current_sushold = Sushold.NONE
                state.voice_release_set.add(key) # Release the sustained keys
            else:
                current_sushold = Sushold.SUSTAIN
                # Set all already pressed keys to new sushold and release key
                for voice in state.voices:
                    voice.sushold = Sushold.SUSTAIN
                    voice.release_key = dpg.mvKey_LShift

    # Hold key
    if key == dpg.mvKey_LControl:
        if key not in active_keys:
            if current_sushold == Sushold.HOLD:
                current_sushold = Sushold.NONE
                state.voice_release_set.add(key) # Release the held keys
            else:
                current_sushold = Sushold.HOLD
                # Set all already pressed keys to new sushold and release key
                for voice in state.voices:
                    voice.sushold = Sushold.HOLD
                    voice.release_key = dpg.mvKey_LControl

    if key not in active_keys:  # only triggers logic on first frame the key is seen
        active_keys.add(key)

        res = key_to_freq(key) 
        if res is not None:
            freq = res * (2.0**current_octave)
            sushold = Sushold.NONE
            release_key = key
            if (current_sushold == Sushold.SUSTAIN):
                sushold = Sushold.SUSTAIN
                release_key = dpg.mvKey_LShift

            state.voice_queue.put(Voice(freq, state.current_adsr, release_key, sushold))

def on_key_release(sender, key):
    # Exit key release should not do anything
    # Octave key release should not do anything
    # Note keys should release the sound
    freq = key_to_freq(key)
    active_keys.discard(key)


    if freq is not None:
        state.voice_release_set.add(key)

def setup_gui():
    dpg.create_context()
    dpg.create_viewport(title="Microtone Synth", width=RESOLUTION[0], height=RESOLUTION[1])
    dpg.setup_dearpygui()

    with dpg.handler_registry():
        dpg.add_key_press_handler(callback=on_key_down)
        dpg.add_key_release_handler(callback=on_key_release)

def start_gui():
    with dpg.window(label="Synth", width=1920, height=500):
        with dpg.group(horizontal=True):
            # Current Octave
            with dpg.child_window(label="Octave", width=500, height=300):
                dpg.add_slider_int(label="Octave Slider", tag="octave_slider", min_value=1, max_value=6, default_value=current_octave,
                                   callback=on_octave_change, width=300)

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
        dpg.maximize_viewport()
        dpg.start_dearpygui()

    dpg.destroy_context()