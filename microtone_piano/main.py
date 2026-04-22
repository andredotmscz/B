import sounddevice as sd

from gui import setup_gui, start_gui
from config import SAMPLERATE, CHANNELS
from audio import audio_callback

def main():
    setup_gui()
    with sd.OutputStream(samplerate=SAMPLERATE, channels=CHANNELS, dtype="float32", callback=audio_callback):
        start_gui()

if __name__ == "__main__":
    main()