"""Those who speak in the game: each line is said by Piper (MIT) with a voice of its libritts_r model (CC BY 4.0), once, and kept.

The voices are taken from ~/deps/piper-voices and spoken with ~/deps/venvs/piper; what is said is in Assets/Voices.
"""
import hashlib, subprocess, wave
import numpy as np
from scipy import signal
from .project import ASSETS, DEPS, sidecar

PIPER = DEPS / 'venvs' / 'piper' / 'bin' / 'piper'; MODEL = DEPS / 'piper-voices' / 'en_US-libritts_r-medium.onnx'
# Who: the speaker of the model, how slowly they speak, and what they are called under the picture.
CAST = {'Emil': (21, 1.0, 'Emil'), 'Emil38': (21, 1.14, ''), 'Nico': (28, 0.96, 'Nico'), 'Leo': (36, 1.0, 'Leo'), 'Marchetti': (27, 1.16, 'Mr. Marchetti'), 'Silas': (26, 1.15, 'Silas Crane'),
        'Hobbs': (48, 1.05, 'Old Hobbs'), 'Petey': (35, 0.94, 'Petey'), 'Clara': (4, 1.02, 'Clara'), 'Ada': (9, 1.04, 'Miss Lindqvist'), 'Rourke': (31, 1.06, 'Rourke'), 'Pike': (42, 1.04, 'Inspector Pike'),
        'Farmer': (51, 1.05, 'Mr. Ashdown'), 'Baker': (44, 1.0, 'Mr. Winters'), 'Tailor': (70, 1.08, 'Mr. Rosen'), 'Druggist': (55, 1.0, 'Mr. Doyle'), 'Cop': (32, 1.0, 'Officer'), 'Thug': (53, 1.0, "Rourke's man"), 'Barman': (6, 1.0, 'Barman'), 'Driver': (7, 1.0, 'Driver')}

def say(who, words):
    """@return The name of the sound below Assets/Voices, and how long it lasts."""
    speaker, slow, _ = CAST[who]; name = f'{who.lower()}_{hashlib.sha1((who + words).encode()).hexdigest()[:10]}'; path = ASSETS / 'Voices' / (name + '.wav')
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True); raw = path.with_suffix('.raw.wav')
        subprocess.run([str(PIPER), '-m', str(MODEL), '-s', str(speaker), '--length-scale', str(slow), '-f', str(raw)], input=words.encode(), capture_output=True, check=True)
        with wave.open(str(raw)) as file: x = np.frombuffer(file.readframes(file.getnframes()), '<i2').astype(float) / 32768; rate = file.getframerate()
        raw.unlink()
        # As from a throat and not from a wire: a little of the highs off, the loud parts held, the ends soft.
        b, a = signal.butter(2, [70, 7000], 'bandpass', fs=rate); x = signal.lfilter(b, a, x); x = np.tanh(x * 1.6 / max(np.abs(x).max(), 1e-6)) * 0.8
        n = int(0.01 * rate); x[:n] *= np.linspace(0, 1, n); x[-n:] *= np.linspace(1, 0, n)
        with wave.open(str(path), 'wb') as file: file.setnchannels(1); file.setsampwidth(2); file.setframerate(rate); file.writeframes((x * 32767).astype('<i2').tobytes())
    sidecar(path, 'SoundEffect', 'CNA.SoundEffectImporter')
    with wave.open(str(path)) as file: return name, file.getnframes() / file.getframerate()
