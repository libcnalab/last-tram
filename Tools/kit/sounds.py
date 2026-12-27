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

def engine(name, cylinders, firing, rough, seconds=2.4, deep=1.0):
    """An engine as one hears it beside the bonnet, at about fourteen hundred turns a minute: two loops, the one of an
    engine that only turns, the other of one that is given petrol. The game plays both, lower and higher with the
    turns, and goes over from one to the other with the foot.

    What one hears is the exhaust: every cylinder that fires knocks once on the pipe, which rings for a moment at its
    own note and at several above it, and spits; no two knocks are alike. Over that the valves tick and the air is
    drawn in. Most of it lies between two hundred and a thousand Hertz, where a small loudspeaker still speaks: what
    is below a hundred it does not give at all, and the game plays this an octave lower when the engine idles.

    @param firing Knocks a second. @param rough How unevenly it runs: an old four more than a new eight.
    @param deep Below one for a pipe that sounds lower: a lorry."""
    rng = np.random.default_rng(len(name) * 7 + cylinders); n = int(seconds * RATE); count = round(firing * seconds); period = n / count
    def strokes(ring, damp, partials, jitter, spit):
        """The knocks themselves, and what each spits: both go round with the loop."""
        out, env = np.zeros(n + int(0.25 * RATE)), np.zeros(n + int(0.25 * RATE)); m = int(0.22 * RATE); x = np.arange(m) / RATE
        for k in range(count):
            # Each cylinder has its own temper, the same at every turn; and each knock a little luck of its own.
            temper = 1.0 + rough * 0.22 * np.sin(1.7 * (k % cylinders) + 0.6) + rng.normal(0, 0.07 * rough)
            at = int(k * period + rng.normal(0, jitter * period)) % n; note = ring * (1.0 + 0.04 * np.sin(2.3 * (k % cylinders)))
            knock = sum(weight * np.sin(2 * np.pi * note * times * x + 0.4 * i) * np.exp(-x * damp * (1.0 + 0.45 * i)) for i, (times, weight) in enumerate(partials))
            out[at:at + m] += temper * knock; env[at:at + m] += temper * np.exp(-x * 55.0)
        out[:len(out) - n] += out[n:]; env[:len(env) - n] += env[n:]      # What rang on past the end rings on at the beginning: it is a loop.
        return out[:n] + spit * band(rng.standard_normal(n), 350, 2600) * env[:n]
    x = np.arange(n) / RATE; phase = (x * firing) % 1.0
    ring = (112.0 + 6.0 * cylinders) * deep
    breath = band(rng.standard_normal(n), 300, 2400) * (0.35 + 0.65 * np.exp(-phase * 5.0))                    # The air drawn in, with every stroke.
    ticks = band(rng.standard_normal(n), 2600, 6500) * (np.exp(-((phase - 0.5) ** 2) * 900) + 0.4 * np.exp(-phase * 40))   # Valves and tappets.
    idle = strokes(ring, 30.0, ((1.0, 1.0), (2.02, 0.7), (3.1, 0.5), (4.3, 0.32), (5.7, 0.2)), 0.02 * rough, 0.5) + 0.12 * rough * breath + 0.06 * rough * ticks
    load = strokes(ring * 1.06, 20.0, ((1.0, 1.0), (2.02, 0.9), (3.1, 0.75), (4.3, 0.55), (5.7, 0.4), (7.2, 0.25)), 0.012 * rough, 1.1) + 0.3 * breath + 0.06 * ticks
    def finish(wave, drive):
        wave = band(wave, 90, 5000); wave -= wave.mean(); wave /= np.sqrt((wave ** 2).mean()) + 1e-9      # No lean to one side, and of one loudness whatever went in.
        wave = np.tanh(wave * drive); return loop(wave - wave.mean(), 0.12)                               # Held, not clipped; and its end goes over into its beginning.
    save(name, finish(idle, 0.45), 0.7); save(name + '_load', finish(load, 0.6), 0.85)

def make():
    # A car's engine, when it stands; the game plays it higher the faster it turns.
    engine('engine', 4, 46.0, 1.0); engine('engine_six', 6, 70.0, 0.6); engine('engine_truck', 4, 38.0, 1.5, deep=0.82); engine('engine_fast', 8, 92.0, 0.45)
    # The starter that turns it over, and catches.
    x = t(0.9); whirr = signal.sawtooth(2 * np.pi * np.cumsum(120 + 60 * np.minimum(x / 0.6, 1)) / RATE) * (0.6 + 0.4 * np.sin(2 * np.pi * 11 * x)); save('starter', fade(band(whirr, 200, 2400) * np.minimum(1.0, (0.9 - x) * 6), 0.01, 0.1), 0.35)
    # A car that goes up: the thump one feels, the roar that follows it, and what comes down afterwards.
    x = t(2.6); thump = np.sin(2 * np.pi * np.cumsum(30 + 60 * np.exp(-x * 9)) / RATE) * np.exp(-x * 4.5); roar = band(noise(2.6, 60), 40, 1400) * np.exp(-x * 2.6) + band(noise(2.6, 61), 1400, 7000) * np.exp(-x * 9) * 0.7
    rng = np.random.default_rng(62); bits = np.zeros(len(x))
    for _ in range(26): i = rng.integers(int(0.25 * RATE), len(x) - 900); m = 800; bits[i:i + m] += np.exp(-np.arange(m) / 90.0) * rng.uniform(0.1, 0.5) * np.sin(np.arange(m) * rng.uniform(0.3, 1.2))
    save('boom', fade(np.tanh((thump * 1.6 + roar * 1.3 + bits * 0.5) * 2.2), 0.0005, 0.5), 0.98)
    x = t(0.9); horn = (signal.sawtooth(2 * np.pi * 349 * x) + signal.sawtooth(2 * np.pi * 440 * x) * 0.8); save('horn', fade(band(horn, 200, 2600), 0.02, 0.08), 0.95)      # As loud as anything in the game: a horn is to be heard over one's own engine.
    x = t(1.1); f = np.where(x < 0.45, 260 + 500 * x, 480 - 300 * (x - 0.45)); save('klaxon', fade(band(signal.sawtooth(2 * np.pi * np.cumsum(f) / RATE) * (1 + 0.5 * signal.square(2 * np.pi * 60 * x)), 250, 3000), 0.02, 0.1), 0.95)
    x = t(1.4); save('skid', loop(band(noise(1.4, 5), 900, 2600) * (0.7 + 0.3 * np.sin(2 * np.pi * 9 * x)) + 0.25 * np.sin(2 * np.pi * (1300 + 80 * np.sin(2 * np.pi * 5 * x)) * x)), 0.5)
    x = t(0.9); save('crash', fade(band(noise(0.9, 6), 60, 5000) * np.exp(-x * 7) + 0.8 * np.sin(2 * np.pi * 70 * x) * np.exp(-x * 14) + 0.3 * band(noise(0.9, 7), 3000, 9000) * np.exp(-((x - 0.12) ** 2) * 900), 0.001, 0.2))
    # A rail that breaks: three cracks close together, each a bang of splinters, and the hollow knock of what falls.
    x = t(0.8); parts = sum(weight * band(noise(0.8, 60 + k), 500, 6500) * np.exp(-np.maximum(x - at, 0) * 60) * (x >= at) for k, (at, weight) in enumerate(((0.0, 1.0), (0.045, 0.7), (0.11, 0.8))))
    save('snap', fade(parts + sum(0.35 * np.sin(2 * np.pi * note * (x - at)) * np.exp(-np.maximum(x - at, 0) * 26) * (x >= at) for note, at in ((310, 0.0), (240, 0.17), (370, 0.29), (205, 0.42))), 0.001, 0.15))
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
    # A steam engine: four strokes to a turn of its wheels, one of them always the strongest, and what hisses between them.
    x = t(2.05); beat = x * 8.0; k = np.floor(beat); phase = beat - k; hard = np.array((1.0, 0.72, 0.86, 0.68))[k.astype(int) % 4]
    save('steam', loop((band(noise(2.05, 80), 120, 1500) * np.exp(-phase * 5.5) * 1.3 + np.sin(2 * np.pi * 88 * x) * np.exp(-phase * 9) * 0.9) * hard + band(noise(2.05, 81), 2500, 7000) * 0.06, 0.05), 0.8)
    # Its whistle: five notes at once, long, long, short, long, as before every road it comes to.
    x = t(6.4); wind = np.zeros_like(x)
    for begin, long in ((0.0, 1.35), (1.75, 1.35), (3.45, 0.45), (4.2, 2.0)):
        u = x - begin; on = np.clip(u / 0.09, 0, 1) * np.clip((long - u) / 0.22, 0, 1) * (u > 0) * (u < long); bend = 1.0 - 0.035 * np.exp(-np.clip(u, 0, 9) * 14) - 0.05 * np.clip((u - long + 0.25) / 0.25, 0, 1)
        note = sum(w * np.sin(2 * np.pi * f * np.cumsum(bend) / RATE) for f, w in ((311, 1.0), (370, 0.9), (415, 0.8), (494, 0.75), (622, 0.5), (988, 0.12))); wind += on * (note + 0.7 * band(noise(6.4, 82), 500, 4000))
    save('steamwhistle', fade(wind, 0.01, 0.3), 0.85)
    # The bell at a crossing, a little more than two strokes a second.
    x = t(2.2); strike = np.zeros_like(x)
    for k in range(5): u = x - k * 0.44; strike += (u >= 0) * sum(w * np.sin(2 * np.pi * f * u) * np.exp(-np.clip(u, 0, 9) * d) for f, w, d in ((1180, 1.0, 7), (1790, 0.6, 9), (2960, 0.45, 13), (4300, 0.25, 20)))
    save('crossingbell', strike, 0.55)
    # A tug: the slow beat of one big cylinder, and the steam it lets go with each.
    x = t(2.4); beat = (x * 2.5) % 1.0; save('tug', loop(band(noise(2.4, 70), 50, 500) * np.exp(-beat * 5) * 1.2 + np.sin(2 * np.pi * 62 * x) * np.exp(-beat * 9) + band(noise(2.4, 71), 1500, 5000) * np.exp(-((beat - 0.1) ** 2) * 160) * 0.25, 0.2), 0.6)
    # What is always there: a town, and the rain on it.
    x = t(6.0); town = band(noise(6.0, 40), 60, 500) * 0.8 + band(noise(6.0, 41), 500, 2000) * 0.15 * (0.6 + 0.4 * np.sin(2 * np.pi * 0.21 * x)) + 0.08 * np.sin(2 * np.pi * 110 * x) * (0.5 + 0.5 * np.sin(2 * np.pi * 0.13 * x))
    save('town', loop(town, 0.5), 0.35)
    drops = band(noise(5.0, 42), 1500, 9000) * 0.5 + band(noise(5.0, 43), 300, 1500) * 0.5; rng = np.random.default_rng(44)
    for _ in range(260): i = rng.integers(0, len(drops) - 400); drops[i:i + 300] += np.exp(-np.arange(300) / 40.0) * rng.uniform(0.3, 1.2) * np.sin(np.arange(300) * rng.uniform(0.5, 1.4))
    save('rain', loop(drops, 0.4), 0.45)
    # A car goes into the water: a blow, what is thrown up and comes down again, and the air that bubbles out of it.
    x = t(2.6); rng = np.random.default_rng(97); gurgle = np.zeros_like(x)
    for _ in range(46):
        n = int(rng.uniform(0.04, 0.11) * RATE); u = np.arange(n) / n; i = int(rng.uniform(0.55, 2.4) * RATE)
        if i + n < len(x): gurgle[i:i + n] += np.sin(2 * np.pi * np.cumsum(rng.uniform(170, 420) * (1 + 0.8 * u)) / RATE) * np.sin(np.pi * u) ** 2 * rng.uniform(0.2, 0.6)
    save('splash', fade(band(noise(2.6, 98), 40, 260) * np.exp(-x * 7) * 1.6 + band(noise(2.6, 99), 500, 6000) * (np.exp(-x * 4.5) + 0.35 * np.exp(-((x - 0.75) / 0.3) ** 2)) * 0.8 + gurgle * 0.3, 0.003, 0.5), 0.8)
    # Thunder: a crack, and what the clouds and the streets make of it for five seconds.
    x = t(5.5); rng = np.random.default_rng(90); roll = sum(a * np.exp(-((x - at) / wide) ** 2) for at, wide, a in ((0.12, 0.1, 1.0), (0.5, 0.3, 0.8), (1.25, 0.45, 0.65), (2.1, 0.5, 0.42), (3.2, 0.8, 0.22)))
    save('thunder', fade(band(noise(5.5, 91), 28, 160) * roll * 1.6 + band(noise(5.5, 92), 150, 900) * roll * np.exp(-x * 1.5) * 0.7 + band(noise(5.5, 93), 900, 5000) * np.exp(-((x - 0.08) / 0.05) ** 2) * 0.35, 0.004, 1.2), 0.8)
    x = t(5.0); save('harbour', loop(band(noise(5.0, 45), 80, 700) * (0.55 + 0.45 * np.sin(2 * np.pi * 0.2 * x) ** 2) + band(noise(5.0, 46), 2000, 6000) * 0.04, 0.5), 0.3)
    save('rain', loop(band(noise(6.0, 52), 1800, 9000) * 0.5 + band(noise(6.0, 53), 300, 1200) * 0.25, 0.5), 0.35)
    x = t(5.0); save('night', loop(band(noise(5.0, 47), 60, 300) * 0.5 + 0.06 * np.sin(2 * np.pi * 4200 * x) * (signal.square(2 * np.pi * 13 * x) > 0) * (np.sin(2 * np.pi * 0.9 * x) > 0.3), 0.5), 0.25)
    # Out of town: wind in the firs that comes and goes, and birds that have something to say now and then.
    x = t(14.0); wind = band(noise(14.0, 48), 150, 900) * (0.45 + 0.55 * np.sin(2 * np.pi * x / 7.0) ** 2) + band(noise(14.0, 49), 1500, 5000) * 0.03; birds = np.zeros_like(x); rng = np.random.default_rng(50)
    for _ in range(26):
        at = rng.uniform(0.2, 13.0); tone = rng.uniform(2400, 4600); notes = rng.integers(2, 6)
        for k in range(notes):
            n = int(0.07 * RATE); u = np.arange(n) / n; i = int((at + k * rng.uniform(0.09, 0.14)) * RATE)
            if i + n < len(birds): birds[i:i + n] += np.sin(2 * np.pi * np.cumsum(tone * (1 + rng.uniform(-0.25, 0.3) * u)) / RATE) * np.sin(np.pi * u) ** 2 * rng.uniform(0.25, 0.6)
    save('country', loop(wind * 0.6 + birds * 0.22, 0.5), 0.3)
    # Beasts. A throat is a buzz through a pipe that rings at two or three notes of its own, and the mouth opens and shuts them.
    def throat(pitch, rings, breath, seed):
        buzz = signal.sawtooth(2 * np.pi * np.cumsum(pitch) / RATE) + breath * np.random.default_rng(seed).standard_normal(len(pitch)); return sum(band(buzz, f / (1 + w), f * (1 + w)) * a for f, w, a in rings)
    x = t(1.9); u = x / 1.9; pitch = (105 + 48 * np.sin(np.pi * np.minimum(u * 1.25, 1.0)) - 20 * np.maximum(u - 0.7, 0)) * (1 + 0.012 * np.sin(2 * np.pi * 5.5 * x)); opens = np.clip((u - 0.12) * 5, 0, 1) * np.clip((1.0 - u) * 4, 0, 1)
    save('moo', fade(throat(pitch, ((260, 0.35, 1.0), (520, 0.25, 0.6)), 0.15, 60) * np.minimum(u * 8, 1) + throat(pitch, ((640, 0.2, 1.1), (1050, 0.2, 0.5)), 0.2, 61) * opens, 0.05, 0.35), 0.6)
    x = t(0.2); u = x / 0.2; save('bark', fade(np.tanh(throat(430 * (1 + 0.45 * np.sin(np.pi * np.minimum(u * 1.6, 1))) * (1 - 0.35 * u), ((620, 0.35, 1.0), (1250, 0.3, 0.9), (2500, 0.3, 0.35)), 0.8, 62) * 1.6) * np.exp(-u * 2.6), 0.004, 0.07), 0.7)
    cluck = np.zeros(int(1.5 * RATE)); rng = np.random.default_rng(63)
    for k, at in enumerate((0.0, 0.24, 0.45, 0.62, 1.0)):
        x = t(0.09 if k < 4 else 0.3); u = x / x[-1]; note = throat((540 + 140 * np.sin(np.pi * u) + (170 * u if k == 4 else 0)) * rng.uniform(0.94, 1.06), ((900, 0.3, 1.0), (1900, 0.25, 0.6)), 0.3, 64 + k) * np.sin(np.pi * u) ** 0.7; i = int(at * RATE); cluck[i:i + len(note)] += note[:len(cluck) - i] * (1.0 if k < 4 else 0.7)
    save('cluck', fade(cluck, 0.004, 0.05), 0.4)
    x = t(1.5); flaps = np.maximum(0, np.sin(2 * np.pi * np.cumsum(11.5 - 2.5 * x / 1.5) / RATE)) ** 3; save('flutter', fade((band(noise(1.5, 70), 350, 2400) * flaps + band(noise(1.5, 71), 2500, 7000) * flaps ** 2 * 0.35) * np.exp(-x * 1.3), 0.005, 0.3), 0.45)
    x = t(0.06); save('click', fade(np.sin(2 * np.pi * 1200 * x) * np.exp(-x * 90), 0.001, 0.01), 0.3)
    x = t(0.5); save('goal', fade(sum(np.sin(2 * np.pi * f * (x - d)) * np.exp(-(x - d) * 9) * (x >= d) for f, d in ((660, 0), (880, 0.12), (1320, 0.24))), 0.002, 0.1), 0.35)
    x = t(1.2); save('failed', fade(sum(np.sin(2 * np.pi * f * (x - d)) * np.exp(-(x - d) * 4) * (x >= d) for f, d in ((330, 0), (294, 0.3), (220, 0.6))), 0.002, 0.2), 0.4)
    x = t(0.3); save('coin', fade(np.sin(2 * np.pi * 2100 * x) * np.exp(-x * 14) + np.sin(2 * np.pi * 3150 * x) * np.exp(-x * 18) * 0.6, 0.001, 0.05), 0.3)
