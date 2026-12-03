"""speak.py - says things out loud through the Pi's headphone jack (+2 sound bonus).

Uses espeak-ng (text to speech) and plays it with aplay. On a Mac it uses
the built-in "say" command instead, so testing works there too. Speaking
runs in the background so the rest of the program never waits for it.
"""

import shutil
import subprocess
import threading


def speak(text):
    threading.Thread(target=_speak, args=(text,), daemon=True).start()


def _speak(text):
    try:
        if shutil.which("espeak-ng"):
            tts = subprocess.Popen(["espeak-ng", "-s", "150", text, "--stdout"], stdout=subprocess.PIPE)
            subprocess.run(["aplay", "-q", "-D", "plughw:0,0"], stdin=tts.stdout, check=False)
        elif shutil.which("say"):
            subprocess.run(["say", text], check=False)
    except OSError as e:
        print(f"could not speak: {e}")
