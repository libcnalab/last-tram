"""How a mouth moves to what it says: taken from the sound of each line, twenty times a second.

Two things of a voice show on a mouth. How far it is open goes with how loud the vowels are and how high the first
band of them lies: "ah" is loud and open, "mm" is neither. How wide it is goes with the second band: high in "ee", where
the corners are drawn apart, low in "oo", where they come together. Letters are not guessed, and need not be: at two
metres nobody reads lips, but everybody sees when a mouth goes on after the words have stopped.
"""
import wave
import numpy as np
from scipy import ndimage
from .project import ASSETS

STEP = 0.05
CODE = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/'      # One letter for eight kinds of open by eight kinds of wide.
def shapes(name):
    """@param name Of a sound below Assets/Voices. @return How open and how wide the mouth is, from 0 to 1, for each twentieth of a second."""
    with wave.open(str(ASSETS / 'Voices' / (name + '.wav'))) as file: x = np.frombuffer(file.readframes(file.getnframes()), '<i2').astype(np.float32) / 32768; rate = file.getframerate()
    n = int(0.045 * rate); count = int(np.ceil(len(x) / rate / STEP)) + 1; window = np.hanning(n); f = np.fft.rfftfreq(n * 2, 1 / rate); x = np.pad(x, (n, 2 * n + rate // 10))
    frames = np.stack([x[int(k * STEP * rate) + n // 2:][:n] * window for k in range(count)]); power = np.abs(np.fft.rfft(frames, n * 2)) ** 2
    band = lambda low, high: power[:, (f >= low) & (f < high)].sum(1)
    voice, hiss = band(120, 3400), band(4000, 8000); loud = np.sqrt(voice); loud = loud / max(np.percentile(loud, 92), 1e-6)
    low = (f >= 220) & (f < 1000); first = (power[:, low] * f[low]).sum(1) / np.maximum(power[:, low].sum(1), 1e-9)      # Where the first band lies: 300 Hz in "ee" and "oo", 700 in "ah".
    high_ = (f >= 900) & (f < 2700); second = (power[:, high_] * f[high_]).sum(1) / np.maximum(power[:, high_].sum(1), 1e-9)
    said = loud > 0.12
    def spread(v):
        if said.sum() < 4: return np.full(len(v), 0.5)
        a, b = np.percentile(v[said], (8, 92)); return np.clip((v - a) / max(b - a, 1e-6), 0, 1)
    open_ = np.clip(loud, 0, 1) ** 0.7 * (0.45 + 0.55 * spread(first)); wide = spread(second); hissing = hiss > voice * 0.8
    open_[hissing] = np.minimum(open_[hissing], 0.22); wide[hissing] = np.maximum(wide[hissing], 0.65)      # "s" is said through closed teeth.
    open_[~said] = 0; wide[~said] = 0.45
    return open_, ndimage.gaussian_filter1d(wide, 0.7)
def written(name):
    open_, wide = shapes(name); return ''.join(CODE[int(round(a * 7)) * 8 + int(round(b * 7))] for a, b in zip(open_, wide)).rstrip(CODE[3] + CODE[4])

def export(lines):
    """@param lines For each spoken line the name it has in the game, and that of its sound."""
    out = ['// SPDX-License-Identifier: MIT', '// Written by Tools/make.py from the sounds in Assets/Voices: how a mouth moves to each spoken line. See Tools/kit/lips.py.', '#pragma once', '', 'namespace Lips', '{',
           '    /** @brief Seconds from one letter to the next. */', f'    inline constexpr float kStep = {STEP}f;',
           f'    /** @brief Of each letter its place in this row is eight times how open the mouth is, and how wide. */', f'    inline constexpr const char* kCode = "{CODE}";',
           '    struct Line { const char* name; const char* shapes; };', '    /** @brief In the order of their names. */', '    inline constexpr Line kLines[] = {']
    out += [f'        {{"{name}", "{written(sound)}"}},' for name, sound in sorted(lines)]
    return '\n'.join(out + ['    };', '}', ''])
