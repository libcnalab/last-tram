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
# Who says something over the band: a horn, a clarinet (the odd partials, and it holds its note), a guitar (plucked, and
# gone at once) or a fiddle (every partial, a slow bow and a wide tremble).
VOICES = {'horn': (HORN, 0.03, 0.0, 0.006, (300, 2600)), 'clarinet': ([(1, 1.0), (3, 0.55), (5, 0.28), (7, 0.12), (9, 0.05)], 0.04, 0.0, 0.004, (200, 3200)),
          'guitar': ([(1, 1.0), (2, 0.55), (3, 0.4), (4, 0.22), (5, 0.14), (6, 0.08)], 0.003, 5.5, 0.002, (150, 4200)), 'fiddle': ([(k, 1.0 / k) for k in range(1, 9)], 0.07, 0.0, 0.011, (250, 4500))}
def blues(name, tempo, key, seed, minor=False, rounds=2, lead=True, hot=0.5, voice='horn', comp='piano'):
    """Twelve bars, as often as `rounds` says, in a swing that leans on the second and fourth beat.

    @param voice Who leads: see `VOICES`. @param comp Who keeps time under it: a piano off the beat, or a guitar that
    chops every beat and harder the second and fourth, as the bands of the time with no drummer did."""
    partials, attack, fall, tremble, heard = VOICES[voice]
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
        if comp == 'guitar':
            for k in range(4):
                for n, note in enumerate(seventh): put(track, start + k * beat + 0.006 * n, tone(pitch(note - 12 if n == 0 else note), beat * 0.45, VOICES['guitar'][0], 20.0 if k % 2 else 13.0, 0.002), (0.085 if k % 2 else 0.06) + 0.03 * hot)
        else:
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
                t = np.arange(int(seconds * RATE)) / RATE; bend = 1 + tremble * np.sin(2 * np.pi * 5.5 * t) * np.minimum(t * 4, 1)
                said = sum(much * np.sin(2 * np.pi * np.cumsum(pitch(last) * multiple * bend) / RATE) for multiple, much in partials) * np.minimum(t / attack, 1) * np.minimum((seconds - t) / 0.05, 1) * np.exp(-t * fall)
                put(track, start + swing(at), band(said, *heard), (0.07 + 0.03 * hot) * (1.5 if voice == 'guitar' else 1.0)); at += long
                if at >= 8: break
    track = np.tanh(track * 1.6); room = np.zeros_like(track)       # A small room about it.
    for delay, much in ((0.031, 0.25), (0.047, 0.18), (0.083, 0.12)): room += np.roll(track, int(delay * RATE)) * much
    save(name, band(track + room, 40, 9000), 0.6, 'Music')

def make():
    blues('theme', 76, 50, 1, minor=True, rounds=1, hot=0.2)        # The menu: slow, in a minor key, late at night.
    blues('swing', 132, 53, 2, rounds=2, hot=0.6)                   # The Blue Heron on a good evening.
    blues('drive', 168, 55, 3, rounds=2, hot=0.9)                   # At the wheel.
    blues('trouble', 104, 45, 4, minor=True, rounds=1, lead=False, hot=1.0)   # When it comes to shooting.
    # A tune for each ward of the town, as the town it takes after had: one knows where one is with one's eyes shut.
    blues('ward_oldtown', 118, 52, 11, rounds=2, hot=0.3, voice='clarinet')                      # Old Town: a clarinet, at a walk.
    blues('ward_downtown', 176, 55, 12, rounds=3, hot=0.8, voice='guitar', comp='guitar')        # Downtown: two guitars in a hurry.
    blues('ward_harbour', 92, 45, 13, minor=True, rounds=1, hot=0.4, voice='horn')               # The harbour: a horn, slow, in a minor key.
    blues('ward_island', 138, 58, 14, rounds=2, hot=0.5, voice='fiddle', comp='guitar')          # The Island: a fiddle over a guitar, for those with money.
    blues('ward_ashgrove', 104, 60, 15, rounds=2, hot=0.2, voice='guitar', comp='piano')         # Ashgrove: a guitar picked on a porch.
    blues('ward_works', 150, 43, 16, minor=True, rounds=2, hot=1.0, voice='clarinet', comp='guitar')   # The Works: low, minor and driven.
