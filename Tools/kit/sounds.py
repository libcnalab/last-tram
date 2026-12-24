"""The noises of the game, made from nothing but numbers: engines, horns, shots, steps, bells, the rain."""
import wave
import numpy as np
from scipy import signal
from .project import ASSETS, sidecar, write_if_new

RATE = 22050
def t(seconds): return np.arange(int(seconds * RATE)) / RATE
def noise(seconds, seed=1): return np.random.default_rng(seed).standard_normal(int(seconds * RATE))
def band(x, low, high, order=2):
    if low and high: b, a = signal.butter(order, [low, high], 'bandpass', fs=RATE)
    elif low: b, a = signal.butter(order, low, 'highpass', fs=RATE)
    else: b, a = signal.butter(order, high, 'lowpass', fs=RATE)
    return signal.lfilter(b, a, x)
def fade(x, begin=0.005, end=0.02):
    x = x.copy(); a, b = int(begin * RATE), int(end * RATE)
    if a: x[:a] *= np.linspace(0, 1, a)
    if b: x[-b:] *= np.linspace(1, 0, b)
    return x
def loop(x, seconds=0.05):
    """So that its end goes over into its beginning."""
    n = int(seconds * RATE); w = np.linspace(0, 1, n); out = x[:-n].copy(); out[:n] = x[:n] * w + x[-n:] * (1 - w)
    return out
def save(name, x, volume=0.8, folder='Sounds'):
    x = np.asarray(x, float); x = x / max(np.abs(x).max(), 1e-9) * volume
    import io
    out = io.BytesIO()
    with wave.open(out, 'wb') as file:
        file.setnchannels(1); file.setsampwidth(2); file.setframerate(RATE); file.writeframes((x * 32767).astype('<i2').tobytes())
    path = ASSETS / folder / (name + '.wav'); write_if_new(path, out.getvalue()); sidecar(path, 'SoundEffect', 'CNA.SoundEffectImporter')

def engine(name, hertz, rough, seconds=1.2):
    """Four cylinders that fire one after another, a little unevenly, with the rattle of the valves over them. What is
    heard of an engine is not its lowest note, which a small loudspeaker cannot give, but the notes above it."""
    x = t(seconds); firing = round(hertz * 2 * seconds) / seconds; phase = (x * firing) % 1.0; beat = (np.floor(x * firing) % 4)
    tone = sum(np.sin(2 * np.pi * k * firing * x + k * 0.7) / k ** 0.85 for k in range(1, 15)) * (1 + 0.2 * np.sin(beat * 2.1))
    pulse = np.exp(-phase * 6) * np.sin(2 * np.pi * phase * 3.1)
    body = band(tone * 0.5 + pulse * 0.9 + rough * 0.35 * noise(seconds, 3) * (0.4 + np.exp(-phase * 5)), 70, 1800)
    save(name, loop(body + band(noise(seconds, 4), 2500, 6000) * 0.04 * rough, 0.08), 0.8)

def make():
    # A car's engine, when it stands; the game plays it higher the faster it turns.
    engine('engine', 34, 1.0); engine('engine_truck', 27, 1.6); engine('engine_fast', 44, 0.7)
    x = t(0.9); horn = (signal.sawtooth(2 * np.pi * 349 * x) + signal.sawtooth(2 * np.pi * 440 * x) * 0.8); save('horn', fade(band(horn, 200, 2600), 0.02, 0.08), 0.6)
    x = t(1.1); f = np.where(x < 0.45, 260 + 500 * x, 480 - 300 * (x - 0.45)); save('klaxon', fade(band(signal.sawtooth(2 * np.pi * np.cumsum(f) / RATE) * (1 + 0.5 * signal.square(2 * np.pi * 60 * x)), 250, 3000), 0.02, 0.1), 0.6)
    x = t(1.4); save('skid', loop(band(noise(1.4, 5), 900, 2600) * (0.7 + 0.3 * np.sin(2 * np.pi * 9 * x)) + 0.25 * np.sin(2 * np.pi * (1300 + 80 * np.sin(2 * np.pi * 5 * x)) * x)), 0.5)
    x = t(0.9); save('crash', fade(band(noise(0.9, 6), 60, 5000) * np.exp(-x * 7) + 0.8 * np.sin(2 * np.pi * 70 * x) * np.exp(-x * 14) + 0.3 * band(noise(0.9, 7), 3000, 9000) * np.exp(-((x - 0.12) ** 2) * 900), 0.001, 0.2))
    x = t(0.5); save('bump', fade(np.sin(2 * np.pi * 85 * x) * np.exp(-x * 22) + band(noise(0.5, 8), 100, 1500) * np.exp(-x * 30) * 0.6, 0.001, 0.1))
    x = t(0.45); save('door', fade(band(noise(0.45, 9), 80, 900) * np.exp(-x * 30) + 0.7 * np.sin(2 * np.pi * 120 * x) * np.exp(-x * 40) + 0.4 * band(noise(0.45, 10), 1500, 4000) * np.exp(-((x - 0.06) ** 2) * 6000), 0.001, 0.1))
    for name, seed, tone in (('step', 11, 1700), ('step2', 12, 1300), ('step_wood', 13, 600)):
        x = t(0.16); save(name, fade(band(noise(0.16, seed), 200, tone * 2) * np.exp(-x * 60) + 0.5 * np.sin(2 * np.pi * 150 * x) * np.exp(-x * 80), 0.001, 0.03), 0.45)
    x = t(0.28); save('punch', fade(np.sin(2 * np.pi * 95 * x) * np.exp(-x * 30) + band(noise(0.28, 14), 300, 2500) * np.exp(-x * 45), 0.001, 0.05))
    x = t(0.35); save('swing', fade(band(noise(0.35, 15), 500, 3000) * np.sin(np.pi * x / 0.35) ** 2, 0.02, 0.05), 0.35)
    def shot(name, seconds, crack, boom, tail, seed):
        x = t(seconds); a = band(noise(seconds, seed), 500, 9000) * np.exp(-x * crack); b = np.sin(2 * np.pi * (55 + 90 * np.exp(-x * 30)) * x) * np.exp(-x * boom); c = band(noise(seconds, seed + 1), 150, 1800) * np.exp(-x * tail) * 0.5
        save(name, fade(np.tanh((a + b * 1.2 + c) * 2.5), 0.0005, 0.1), 0.95)
    shot('pistol', 0.7, 55, 22, 7, 20); shot('revolver', 0.8, 45, 18, 6, 22); shot('shotgun', 1.1, 28, 12, 4.5, 24); shot('tommy', 0.42, 60, 28, 12, 26); shot('rifle', 1.2, 50, 16, 4, 28)
    x = t(0.5); save('ricochet', fade(np.sin(2 * np.pi * (3200 - 3600 * x) * x) * np.exp(-x * 9) * 0.6 + band(noise(0.5, 30), 3000, 8000) * np.exp(-x * 40), 0.001, 0.1), 0.4)
    x = t(0.25); save('reload', fade(band(noise(0.25, 31), 1500, 6000) * (np.exp(-x * 80) + 0.8 * np.exp(-((x - 0.14) ** 2) * 9000)), 0.001, 0.02), 0.5)
    x = t(0.12); save('empty', fade(band(noise(0.12, 32), 2000, 7000) * np.exp(-x * 120), 0.001, 0.02), 0.4)
    x = t(0.6); save('glass', fade(band(noise(0.6, 33), 3000, 10000) * np.exp(-x * 9) * (0.5 + 0.5 * signal.square(2 * np.pi * 37 * x * (1 + x))), 0.001, 0.2), 0.5)
    # The siren of 1931 is wound by hand: it comes up slowly and never stands still.
    x = t(4.0); f = 420 + 380 * (0.5 - 0.5 * np.cos(2 * np.pi * x / 4.0)); wail = signal.sawtooth(2 * np.pi * np.cumsum(f) / RATE, 0.6); save('siren', loop(band(wail + 0.5 * signal.sawtooth(2 * np.pi * np.cumsum(f * 1.5) / RATE), 300, 3500), 0.1), 0.5)
    x = t(0.7); save('whistle', fade(np.sin(2 * np.pi * 2350 * x + 1.5 * np.sin(2 * np.pi * 38 * x)) * (0.75 + 0.25 * np.sin(2 * np.pi * 38 * x)) + band(noise(0.7, 34), 2000, 5000) * 0.15, 0.02, 0.06), 0.4)
    x = t(1.3); bell = sum(np.sin(2 * np.pi * f * x) * np.exp(-x * d) * a for f, d, a in ((620, 3, 1), (1240, 4, 0.5), (1570, 6, 0.4), (2480, 8, 0.25), (3350, 10, 0.2)))
    ding = np.zeros(int(1.3 * RATE)); half = int(0.33 * RATE); ding += bell; ding[half:] += bell[:-half] * 0.9; save('bell', fade(ding, 0.001, 0.3), 0.5)
    x = t(2.0); save('tram', loop(band(noise(2.0, 35), 40, 600) * (0.7 + 0.3 * np.sin(2 * np.pi * 3.1 * x)) + 0.4 * np.sin(2 * np.pi * 180 * x) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.5 * x)) + band(noise(2.0, 36), 2500, 6000) * 0.05 * (np.sin(2 * np.pi * 1.5 * x) > 0.9), 0.15), 0.6)
    x = t(2.4); clack = np.zeros(len(x))
    for k in np.arange(0.1, 2.3, 0.6):
        for d in (0, 0.09): i = int((k + d) * RATE); n = int(0.08 * RATE); clack[i:i + n] += np.exp(-np.arange(n) / RATE * 60) * np.sin(2 * np.pi * 240 * np.arange(n) / RATE)
    save('train', loop(band(noise(2.4, 37), 30, 400) * 0.9 + clack * 1.2 + band(noise(2.4, 38), 1500, 5000) * 0.06, 0.2), 0.7)
    # What is always there: a town, and the rain on it.
    x = t(6.0); town = band(noise(6.0, 40), 60, 500) * 0.8 + band(noise(6.0, 41), 500, 2000) * 0.15 * (0.6 + 0.4 * np.sin(2 * np.pi * 0.21 * x)) + 0.08 * np.sin(2 * np.pi * 110 * x) * (0.5 + 0.5 * np.sin(2 * np.pi * 0.13 * x))
    save('town', loop(town, 0.5), 0.35)
    drops = band(noise(5.0, 42), 1500, 9000) * 0.5 + band(noise(5.0, 43), 300, 1500) * 0.5; rng = np.random.default_rng(44)
    for _ in range(260): i = rng.integers(0, len(drops) - 400); drops[i:i + 300] += np.exp(-np.arange(300) / 40.0) * rng.uniform(0.3, 1.2) * np.sin(np.arange(300) * rng.uniform(0.5, 1.4))
    save('rain', loop(drops, 0.4), 0.45)
    x = t(5.0); save('harbour', loop(band(noise(5.0, 45), 80, 700) * (0.55 + 0.45 * np.sin(2 * np.pi * 0.2 * x) ** 2) + band(noise(5.0, 46), 2000, 6000) * 0.04, 0.5), 0.3)
    save('rain', loop(band(noise(6.0, 52), 1800, 9000) * 0.5 + band(noise(6.0, 53), 300, 1200) * 0.25, 0.5), 0.35)
    x = t(5.0); save('night', loop(band(noise(5.0, 47), 60, 300) * 0.5 + 0.06 * np.sin(2 * np.pi * 4200 * x) * (signal.square(2 * np.pi * 13 * x) > 0) * (np.sin(2 * np.pi * 0.9 * x) > 0.3), 0.5), 0.25)
    x = t(0.06); save('click', fade(np.sin(2 * np.pi * 1200 * x) * np.exp(-x * 90), 0.001, 0.01), 0.3)
    x = t(0.5); save('goal', fade(sum(np.sin(2 * np.pi * f * (x - d)) * np.exp(-(x - d) * 9) * (x >= d) for f, d in ((660, 0), (880, 0.12), (1320, 0.24))), 0.002, 0.1), 0.35)
    x = t(1.2); save('failed', fade(sum(np.sin(2 * np.pi * f * (x - d)) * np.exp(-(x - d) * 4) * (x >= d) for f, d in ((330, 0), (294, 0.3), (220, 0.6))), 0.002, 0.2), 0.4)
    x = t(0.3); save('coin', fade(np.sin(2 * np.pi * 2100 * x) * np.exp(-x * 14) + np.sin(2 * np.pi * 3150 * x) * np.exp(-x * 18) * 0.6, 0.001, 0.05), 0.3)
