"""The music of the game, written by rule and played by numbers: a bass that walks, a piano that keeps time, brushes on
a drum, and a horn that says something over them. Nothing is recorded and nothing is quoted: twelve bars and a scale."""
import numpy as np
from scipy import signal
from .sounds import RATE, band, save

def tone(hertz, seconds, partials, decay, attack=0.004):
    t = np.arange(int(seconds * RATE)) / RATE; out = np.zeros(len(t))
    for k, (multiple, much) in enumerate(partials): out += much * np.sin(2 * np.pi * hertz * multiple * t) * np.exp(-t * decay * (1 + 0.35 * k))
    return out * np.minimum(t / attack, 1.0)
def pitch(midi): return 440.0 * 2 ** ((midi - 69) / 12)
def put(track, at, sound, gain=1.0):
    i = int(at * RATE) % len(track); n = min(len(sound), len(track) - i); track[i:i + n] += sound[:n] * gain
    if n < len(sound): track[:len(sound) - n] += sound[n:] * gain       # What still sounds at the end goes on at the beginning.

BASS = [(1, 1.0), (2, 0.5), (3, 0.22), (4, 0.08)]; PIANO = [(1, 1.0), (2, 0.6), (3, 0.3), (4, 0.16), (5, 0.08), (6, 0.04)]; HORN = [(1, 1.0), (2, 0.75), (3, 0.6), (4, 0.3), (5, 0.2), (6, 0.1)]
def blues(name, tempo, key, seed, minor=False, rounds=2, lead=True, hot=0.5):
    """Twelve bars, as often as `rounds` says, in a swing that leans on the second and fourth beat."""
    rng = np.random.default_rng(seed); beat = 60.0 / tempo; bars = 12 * rounds; track = np.zeros(int(bars * 4 * beat * RATE))
    steps = [0, 0, 0, 0, 5, 5, 0, 0, 7, 5, 0, 7]; third = 3 if minor else 4; scale = [0, 3, 5, 6, 7, 10, 12, 15] if minor or True else []
    swing = lambda eighth: (eighth // 2 + (0.64 if eighth % 2 else 0.0)) * beat
    last = key + 12
    for bar in range(bars):
        root = key + steps[bar % 12]; start = bar * 4 * beat; seventh = [root, root + third, root + 7, root + 10]
        # The bass walks: the root, up through the chord, and a step that leads into the next bar.
        walk = [root, root + third, root + 7, root + (10 if rng.random() < 0.5 else 9)] if rng.random() < 0.7 else [root, root + 7, root + 12, root + 7]
        walk[3] = key + steps[(bar + 1) % 12] + rng.choice([-1, 1, -2])
        for k, note in enumerate(walk): put(track, start + k * beat, tone(pitch(note - 24), beat * 1.05, BASS, 3.2), 0.55)
        # The piano: chords off the beat.
        for eighth in ([1, 3, 6] if bar % 2 == 0 else [0, 3, 5, 7]):
            if rng.random() < 0.82:
                for note in seventh[1:]: put(track, start + swing(eighth), tone(pitch(note), beat * 0.5, PIANO, 7.0), 0.11 + 0.05 * hot)
        # Brushes: a hiss on every beat, a tap between, harder on two and four.
        for k in range(4):
            n = int(beat * 0.5 * RATE); hiss = band(rng.standard_normal(n), 3500, 9000) * np.exp(-np.arange(n) / RATE * (14 if k % 2 else 22)); put(track, start + k * beat, hiss, 0.05 + (0.05 if k % 2 else 0.0))
            n = int(0.06 * RATE); tap = band(rng.standard_normal(n), 5000, 10000) * np.exp(-np.arange(n) / RATE * 70); put(track, start + swing(2 * k + 1), tap, 0.035)
        if hot > 0.7 and bar % 2 == 1: n = int(0.2 * RATE); thump = np.sin(2 * np.pi * 70 * np.arange(n) / RATE) * np.exp(-np.arange(n) / RATE * 22); put(track, start, thump, 0.35)
        # The horn: a phrase of a few notes of the blues scale, then a breath. It answers itself two bars later.
        if lead and bar % 4 != 3:
            at = rng.choice([0, 1, 2]); notes = rng.integers(3, 7)
            for _ in range(notes):
                step = rng.choice([-2, -1, -1, 1, 1, 2]); i = int(np.clip(np.searchsorted(scale, last - key - 12) + step, 0, len(scale) - 1)); last = key + 12 + scale[i]
                long = rng.choice([1, 1, 2, 3]); seconds = (swing(at + long) - swing(at)) * 0.92
                t = np.arange(int(seconds * RATE)) / RATE; bend = 1 + 0.006 * np.sin(2 * np.pi * 5.5 * t) * np.minimum(t * 4, 1)
                voice = sum(much * np.sin(2 * np.pi * np.cumsum(pitch(last) * multiple * bend) / RATE) for multiple, much in HORN) * np.minimum(t / 0.03, 1) * np.minimum((seconds - t) / 0.05, 1)
                put(track, start + swing(at), band(voice, 300, 2600), 0.07 + 0.03 * hot); at += long
                if at >= 8: break
    track = np.tanh(track * 1.6); room = np.zeros_like(track)       # A small room about it.
    for delay, much in ((0.031, 0.25), (0.047, 0.18), (0.083, 0.12)): room += np.roll(track, int(delay * RATE)) * much
    save(name, band(track + room, 40, 9000), 0.6, 'Music')

def make():
    blues('theme', 76, 50, 1, minor=True, rounds=1, hot=0.2)        # The menu: slow, in a minor key, late at night.
    blues('swing', 132, 53, 2, rounds=2, hot=0.6)                   # The Blue Heron on a good evening.
    blues('drive', 168, 55, 3, rounds=2, hot=0.9)                   # At the wheel.
    blues('trouble', 104, 45, 4, minor=True, rounds=1, lead=False, hot=1.0)   # When it comes to shooting.
