"""Beasts: cows and horses on the pasture, a dog, hens in the yard, pigeons on the squares.

Each is made of a few pieces that turn at their joints: a body, a neck, a head, four legs or two, a tail, wings. The game
(`Source/Animal.cpp`) moves them; there are no bones and no animations. All look to +Z, as people do.
"""
import math
import numpy as np
from .shapes import Material, Shape, together
from .project import ASSETS

HIDES = {'cow': 'Country/cow', 'cow2': 'Country/cow2', 'horse': 'Country/horse', 'dog': 'Country/dog'}
SWATCHES = {'hoof': (0.1, 0.085, 0.07), 'horn': (0.62, 0.56, 0.44), 'pink': (0.62, 0.36, 0.32), 'black': (0.02, 0.018, 0.016), 'mane': (0.05, 0.035, 0.025), 'white': (0.78, 0.76, 0.7), 'nose': (0.07, 0.055, 0.05), 'tan': (0.4, 0.24, 0.11)}
HIDE = 0.86      # So much of the picture, from its top, is hide; under it lie the plain colours.

def pictures():
    """A hide for each kind: patches with soft edges, hair that lies along them, and a row of plain colours below."""
    from scipy import ndimage
    from .pictures import store
    n = 512; y, x = np.mgrid[0:n, 0:n]; rng = np.random.default_rng(90)
    field = lambda s, seed: (lambda a: (a - a.mean()) / a.std())(ndimage.gaussian_filter(np.random.default_rng(seed).standard_normal((n, n)), s, mode='wrap'))
    hair = field((5, 1.0), 3) * 0.035; edge = field(3, 4) * 0.12
    def made(name, ground, patch, share, size, seed):
        spots = np.clip((field(size, seed) + edge - share) * 9, 0, 1)[..., None]; colour = (np.array(ground) * (1 - spots) + np.array(patch) * spots) * (1 + hair[..., None] + 0.05 * field(40, seed + 1)[..., None])
        for k, value in enumerate(SWATCHES.values()): colour[int(HIDE * n) + 6:, k * n // len(SWATCHES):(k + 1) * n // len(SWATCHES)] = value
        store(HIDES[name] + '.jpg', colour, quality=88)
    made('cow', (0.74, 0.72, 0.66), (0.045, 0.04, 0.036), 0.1, (44, 40), 11); made('cow2', (0.36, 0.2, 0.11), (0.72, 0.68, 0.6), 1.05, (36, 34), 12)
    made('horse', (0.24, 0.115, 0.055), (0.19, 0.085, 0.04), 0.6, (50, 50), 13); made('dog', (0.74, 0.7, 0.62), (0.3, 0.17, 0.08), -0.15, (42, 48), 14)

class Beast:
    """Hulls put round lines, on one hide."""
    def __init__(self, kind): self.m = Material('hide-' + kind, HIDES[kind], rough=0.85); self.s = Shape()
    def swatch(self, name): k = list(SWATCHES).index(name); return lambda i, j: ((k + 0.5) / len(SWATCHES), (HIDE + 1) / 2)
    def hull(self, stations, around=12, along='z', colour=None, shift=0.0, metres=1.6, bottom=0.0):
        """@param stations (t, x, y, half width, up, down) along z; or, along 'y', (t, x, z, half width, before, behind). @param colour A swatch in place of the hide."""
        rows = []
        for t, cx, c, w, a, b in stations:
            row = []
            for k in range(around):
                q = 2 * math.pi * k / around; si, co = math.sin(q), math.cos(q); squeeze = 1.0 - bottom * max(0.0, -co) ** 2 * 0.5
                row.append((cx + w * si * squeeze, c + (a if co > 0 else b) * co, t) if along == 'z' else (cx + w * si, t, c + (a if co > 0 else b) * co))
            rows.append(row)
        far = [math.dist(rows[i][0], rows[0][0]) for i in range(len(rows))]
        uv = self.swatch(colour) if colour else (lambda i, j: (shift + abs((j / around * 2) % 2 - 1) * 0.5, min(max(far[i] / metres + shift, 0.01), 0.99) * HIDE * 0.98))
        self.s.grid(self.m, rows, close=True, uv=uv); return self
    def ball(self, colour, at, size):
        """A small egg: an eye, a nostril, an ear."""
        n = 5; rows = [[(at[0] + size[0] * math.sin(a) * math.cos(b), at[1] + size[1] * math.cos(a), at[2] + size[2] * math.sin(a) * math.sin(b)) for b in np.linspace(0, 2 * math.pi, 7)[:-1]] for a in np.linspace(0.001, math.pi - 0.001, n)]
        self.s.grid(self.m, rows, close=True, uv=self.swatch(colour) if colour else (lambda i, j: (0.3, 0.3))); return self
    def save(self, name): self.s.save('Beasts/' + name)

def leg(kind, name, high, thick, back, foot, paw=False, thigh=1.0):
    """From its joint at the origin down to the ground. @param back How far the hock stands behind the line of the leg: nought for a foreleg."""
    b = Beast(kind); r = thick
    b.hull([(high * 0.2, 0, 0, r * 0.7 * thigh, r * 0.9 * thigh, r * 1.0 * thigh), (0.0, 0, 0, r * 1.15 * thigh, r * 1.7 * thigh, r * 1.7 * thigh), (-high * 0.22, 0, back * 0.1, r * 0.95 * thigh, r * 1.35 * thigh, r * 1.4 * thigh), (-high * 0.42, 0, -back * 0.5, r * 0.62, r * 0.75, r * 0.85),
            (-high * 0.52, 0, -back, r * 0.62, r * 0.7, r * 0.75), (-high * 0.62, 0, -back * 0.8, r * 0.44, r * 0.46, r * 0.5), (-high * 0.84, 0, -back * 0.45, r * 0.42, r * 0.44, r * 0.46), (-high * 0.9, 0, -back * 0.35, r * 0.55, r * 0.62, r * 0.55)], 8, 'y', shift=0.21, metres=1.2)
    if paw: b.hull([(-high * 0.9, 0, -back * 0.35, r * 0.55, r * 0.62, r * 0.55), (-high * 0.96, 0, 0, foot, foot * 1.7, foot), (-high, 0, 0, foot, foot * 1.8, foot), (-high, 0, 0, 0.001, 0.001, 0.001)], 8, 'y', shift=0.21)
    else: b.hull([(-high * 0.9, 0, -back * 0.35, r * 0.55, r * 0.62, r * 0.55), (-high, 0, 0.0, foot, foot * 1.35, foot), (-high, 0, 0, 0.001, 0.001, 0.001)], 8, 'y', 'hoof')
    b.save(name)

def cow(kind, name):
    b = Beast(kind)      # The body: hips that stand out, a belly that hangs, a back as level as a table.
    b.hull([(-0.93, 0, 1.12, 0.01, 0.01, 0.01), (-0.92, 0, 1.1, 0.15, 0.15, 0.24), (-0.84, 0, 1.08, 0.23, 0.23, 0.36), (-0.62, 0, 1.03, 0.28, 0.31, 0.4), (-0.35, 0, 0.98, 0.31, 0.34, 0.42), (0.0, 0, 0.95, 0.345, 0.36, 0.44), (0.32, 0, 0.96, 0.32, 0.36, 0.42), (0.58, 0, 1.0, 0.25, 0.34, 0.4), (0.76, 0, 1.03, 0.18, 0.28, 0.34), (0.88, 0, 1.06, 0.1, 0.18, 0.2), (0.9, 0, 1.06, 0.01, 0.01, 0.01)], 14, metres=2.1, bottom=0.35)
    b.ball('pink', (0, 0.6, -0.42), (0.13, 0.12, 0.17))
    for x in (-0.05, 0.05):
        for z in (-0.5, -0.36): b.ball('pink', (x, 0.48, z), (0.016, 0.045, 0.016))
    b.save(name + 'Body')
    b = Beast(kind); b.hull([(-0.14, 0, -0.04, 0.17, 0.2, 0.28), (0.06, 0, 0.02, 0.145, 0.18, 0.26), (0.3, 0, 0.1, 0.11, 0.14, 0.18), (0.5, 0, 0.17, 0.095, 0.12, 0.13), (0.58, 0, 0.19, 0.01, 0.01, 0.01)], 10, shift=0.4); b.save(name + 'Neck')      # From the withers to the poll.
    b = Beast(kind)      # The head: along z too, its joint at the poll.
    b.hull([(-0.06, 0, 0.0, 0.01, 0.01, 0.01), (-0.04, 0, 0.0, 0.1, 0.08, 0.09), (0.06, 0, 0.0, 0.115, 0.085, 0.13), (0.18, 0, -0.02, 0.1, 0.08, 0.12), (0.32, 0, -0.05, 0.07, 0.06, 0.075)], 10, shift=0.1, metres=1.0)
    b.hull([(0.32, 0, -0.05, 0.07, 0.06, 0.075), (0.42, 0, -0.065, 0.075, 0.06, 0.065), (0.47, 0, -0.07, 0.06, 0.045, 0.05), (0.49, 0, -0.07, 0.01, 0.01, 0.01)], 10, colour='pink' if kind == 'cow2' else 'nose')
    for x in (-1, 1):
        b.ball('black', (x * 0.095, 0.03, 0.13), (0.018, 0.02, 0.026)); b.ball(None, (x * 0.18, 0.02, 0.0), (0.085, 0.035, 0.03)); b.s.rod(b.m, (x * 0.07, 0.06, -0.01), (x * 0.13, 0.12, 0.02), 0.018, 5)
    b.save(name + 'Head')
    leg(kind, name + 'LegF', 0.72, 0.085, 0.0, 0.055); leg(kind, name + 'LegH', 0.78, 0.09, 0.09, 0.055, thigh=1.35)
    b = Beast(kind); b.hull([(0.02, 0, 0, 0.03, 0.03, 0.03), (-0.35, 0, -0.03, 0.018, 0.018, 0.018), (-0.6, 0, -0.04, 0.014, 0.014, 0.014)], 6, 'y'); b.hull([(-0.6, 0, -0.04, 0.02, 0.02, 0.02), (-0.72, 0, -0.045, 0.035, 0.035, 0.035), (-0.85, 0, -0.05, 0.005, 0.005, 0.005)], 6, 'y', 'black' if kind == 'cow' else 'white'); b.save(name + 'Tail')

def horse():
    k, name = 'horse', 'Horse'; b = Beast(k)
    b.hull([(-0.86, 0, 1.22, 0.01, 0.01, 0.01), (-0.84, 0, 1.2, 0.16, 0.17, 0.22), (-0.7, 0, 1.2, 0.25, 0.27, 0.32), (-0.45, 0, 1.18, 0.27, 0.29, 0.32), (-0.15, 0, 1.15, 0.27, 0.25, 0.32), (0.2, 0, 1.14, 0.27, 0.26, 0.36), (0.48, 0, 1.17, 0.24, 0.31, 0.36), (0.68, 0, 1.2, 0.18, 0.28, 0.32), (0.82, 0, 1.22, 0.11, 0.18, 0.2), (0.85, 0, 1.22, 0.01, 0.01, 0.01)], 14, bottom=0.2); b.save(name + 'Body')
    b = Beast(k); b.hull([(-0.12, 0, -0.06, 0.15, 0.22, 0.26), (0.06, 0, 0.06, 0.12, 0.18, 0.24), (0.26, 0, 0.26, 0.09, 0.13, 0.18), (0.44, 0, 0.45, 0.075, 0.1, 0.13), (0.54, 0, 0.54, 0.01, 0.01, 0.01)], 10, shift=0.4)
    b.hull([(-0.16, 0, 0.12, 0.02, 0.06, 0.02), (0.02, 0, 0.24, 0.025, 0.07, 0.05), (0.2, 0, 0.4, 0.025, 0.06, 0.06), (0.4, 0, 0.56, 0.02, 0.05, 0.05), (0.5, 0, 0.6, 0.005, 0.01, 0.01)], 6, colour='mane'); b.save(name + 'Neck')
    b = Beast(k); b.hull([(-0.06, 0, 0.0, 0.01, 0.01, 0.01), (-0.04, 0, 0.0, 0.08, 0.075, 0.09), (0.08, 0, -0.01, 0.095, 0.075, 0.15), (0.22, 0, -0.03, 0.075, 0.07, 0.11), (0.4, 0, -0.07, 0.05, 0.055, 0.06)], 10, shift=0.1)
    b.hull([(0.4, 0, -0.07, 0.05, 0.055, 0.06), (0.5, 0, -0.09, 0.055, 0.05, 0.055), (0.55, 0, -0.1, 0.045, 0.035, 0.04), (0.57, 0, -0.1, 0.01, 0.01, 0.01)], 10, colour='nose')
    b.hull([(0.05, 0, 0.078, 0.016, 0.004, 0.01), (0.2, 0, 0.045, 0.022, 0.004, 0.01), (0.34, 0, 0.0, 0.012, 0.004, 0.01)], 6, colour='white')
    for x in (-1, 1): b.ball('black', (x * 0.08, 0.02, 0.13), (0.016, 0.02, 0.026)); b.ball(None, (x * 0.05, 0.12, -0.03), (0.024, 0.075, 0.02))
    b.save(name + 'Head'); leg(k, name + 'LegF', 0.92, 0.08, 0.0, 0.055); leg(k, name + 'LegH', 0.98, 0.085, 0.1, 0.055, thigh=1.45)
    b = Beast(k); b.hull([(0.03, 0, 0, 0.03, 0.03, 0.03), (-0.1, 0, -0.06, 0.045, 0.045, 0.045), (-0.4, 0, -0.09, 0.06, 0.05, 0.05), (-0.75, 0, -0.08, 0.035, 0.03, 0.03), (-0.85, 0, -0.07, 0.004, 0.004, 0.004)], 7, 'y', 'mane'); b.save(name + 'Tail')

def dog():
    k, name = 'dog', 'Dog'; b = Beast(k)
    b.hull([(-0.36, 0, 0.47, 0.01, 0.01, 0.01), (-0.35, 0, 0.46, 0.055, 0.06, 0.08), (-0.27, 0, 0.45, 0.085, 0.085, 0.11), (-0.1, 0, 0.45, 0.085, 0.08, 0.09), (0.08, 0, 0.43, 0.1, 0.1, 0.13), (0.22, 0, 0.43, 0.095, 0.11, 0.14), (0.31, 0, 0.45, 0.06, 0.08, 0.09), (0.33, 0, 0.46, 0.01, 0.01, 0.01)], 10, metres=1.1); b.save(name + 'Body')
    b = Beast(k); b.hull([(-0.05, 0, -0.02, 0.06, 0.07, 0.09), (0.06, 0, 0.07, 0.05, 0.055, 0.075), (0.15, 0, 0.16, 0.045, 0.045, 0.06), (0.19, 0, 0.19, 0.005, 0.005, 0.005)], 8, shift=0.55); b.save(name + 'Neck')
    b = Beast(k); b.hull([(-0.06, 0, 0.0, 0.005, 0.005, 0.005), (-0.045, 0, 0.0, 0.05, 0.045, 0.05), (0.02, 0, 0.005, 0.06, 0.055, 0.055), (0.075, 0, -0.01, 0.045, 0.04, 0.045), (0.1, 0, -0.022, 0.03, 0.026, 0.028), (0.175, 0, -0.03, 0.024, 0.02, 0.024), (0.195, 0, -0.03, 0.004, 0.004, 0.004)], 8, shift=0.05, metres=0.7); b.ball('nose', (0, -0.015, 0.19), (0.012, 0.01, 0.01))
    for x in (-1, 1): b.ball('black', (x * 0.033, 0.018, 0.072), (0.008, 0.009, 0.01)); b.ball('tan', (x * 0.062, 0.005, -0.012), (0.014, 0.05, 0.03))
    b.save(name + 'Head'); leg(k, name + 'LegF', 0.4, 0.038, 0.0, 0.024, True); leg(k, name + 'LegH', 0.43, 0.04, 0.05, 0.024, True, 1.4)
    b = Beast(k); b.hull([(0.0, 0, 0, 0.018, 0.018, 0.018), (0.12, 0, -0.08, 0.016, 0.016, 0.016), (0.24, 0, -0.11, 0.012, 0.012, 0.012), (0.3, 0, -0.1, 0.002, 0.002, 0.002)], 6, 'y'); b.save(name + 'Tail')

def bird(name, long, plumage, tail, neck, head, beak, legs, comb=None, bars=None):
    """A bird of a given length, at rest: its wings lie on it. @param plumage, tail, neck, head, beak, legs Colours."""
    mat = lambda c, r=0.8: Material('p%02x%02x%02x' % tuple(int(v * 255) for v in c), colour=c, rough=r); L = long; hen = comb is not None
    def egg(s, m, at, size, n=6, around=8, tilt=0.0):
        co, si = math.cos(tilt), math.sin(tilt); rows = []
        for a in np.linspace(0.001, math.pi - 0.001, n): rows.append([(lambda x, y, z: (at[0] + x, at[1] + y * co + z * si, at[2] + z * co - y * si))(size[0] * math.sin(a) * math.cos(q), size[1] * math.sin(a) * math.sin(q), -size[2] * math.cos(a)) for q in np.linspace(0, 2 * math.pi, around + 1)[:-1]])
        s.grid(m, rows, close=True)
    y = L * (0.52 if hen else 0.34); s = Shape(); egg(s, mat(plumage), (0, y, 0), (L * 0.2, L * (0.21 if hen else 0.17), L * 0.36), 7, 9, 0.22 if hen else 0.12)
    for x in (-1, 1):
        egg(s, mat(plumage if not bars else tuple(v * 0.92 for v in plumage)), (x * L * 0.155, y + L * 0.04, -L * 0.05), (L * 0.06, L * 0.12, L * 0.3), 5, 7, 0.08)
        if bars:
            for q in (-0.14, -0.05): egg(s, mat(bars), (x * L * 0.172, y + L * 0.02, L * q), (L * 0.05, L * 0.105, L * 0.018), 4, 6, 0.3)
    if hen:      # Its tail stands up, in a fan.
        for a in (-0.35, 0.0, 0.35): egg(s, mat(tail), (math.sin(a) * L * 0.1, y + L * 0.27, -L * 0.36), (L * 0.03, L * 0.2, L * 0.09), 5, 6, -0.7)
    else: s.quad(mat(tail), (-L * 0.07, y + L * 0.02, -L * 0.28), (L * 0.07, y + L * 0.02, -L * 0.28), (L * 0.11, y - L * 0.01, -L * 0.6), (-L * 0.11, y - L * 0.01, -L * 0.6)); s.quad(mat(tail), (-L * 0.11, y - L * 0.02, -L * 0.6), (L * 0.11, y - L * 0.02, -L * 0.6), (L * 0.07, y, -L * 0.28), (-L * 0.07, y, -L * 0.28))
    s.save('Beasts/' + name + 'Body')
    s = Shape(); up = L * (0.34 if hen else 0.22); egg(s, mat(neck, 0.45 if bars else 0.8), (0, up * 0.35, L * 0.03), (L * 0.085, up * 0.62, L * 0.09), 5, 7); egg(s, mat(head), (0, up, L * 0.09), (L * 0.062, L * 0.066, L * 0.08), 5, 7)
    s.lathe(mat(beak), [(0.0, L * 0.022), (L * 0.09, 0.0)], 5, (0, up - L * 0.01, L * 0.155), axis='z')
    for x in (-1, 1): egg(s, mat((0.02, 0.018, 0.016), 0.3), (x * L * 0.055, up + L * 0.012, L * 0.115), (L * 0.01, L * 0.013, L * 0.013), 4, 5)
    if hen: s.box(mat(comb), (-L * 0.008, up + L * 0.05, L * 0.04), (L * 0.008, up + L * 0.115, L * 0.15)); egg(s, mat(comb), (0, up - L * 0.075, L * 0.15), (L * 0.014, L * 0.04, L * 0.016), 4, 5)
    s.save('Beasts/' + name + 'Neck')
    s = Shape(); high = y - L * 0.14; m = mat(legs); s.rod(m, (0, 0.01, 0), (0, -high, 0), L * 0.013, 4)
    for a in (-0.5, 0.0, 0.5): s.rod(m, (0, -high + L * 0.012, 0), (math.sin(a) * L * 0.11, -high + L * 0.008, math.cos(a) * L * 0.11), L * 0.01, 3)
    s.rod(m, (0, -high + L * 0.012, 0), (0, -high + L * 0.008, -L * 0.07), L * 0.01, 3); s.save('Beasts/' + name + 'LegF')
    for side, x in (('L', 1), ('R', -1)):      # A wing spread out, its joint at the shoulder: the inner half, and the feathers.
        s = Shape(); a, b = mat(plumage), mat(bars or tail); top = [(0, 0, L * 0.12), (x * L * 0.42, L * 0.02, L * 0.16), (x * L * 0.86, 0, -L * 0.02), (x * L * 0.72, 0, -L * 0.2), (x * L * 0.36, 0, -L * 0.2), (0, 0, -L * 0.18)]
        for m, (i, j, k, l) in ((a, (0, 1, 4, 5)), (b, (1, 2, 3, 4))): q = [top[c] for c in (i, j, k, l)]; s.quad(m, *q); s.quad(m, *(np.subtract(p, (0, 0.004, 0)) for p in q[::-1]))
        s.save('Beasts/' + name + 'Wing' + side)
    return y, high

def models():
    pictures(); cow('cow', 'Cow'); cow('cow2', 'Cow2'); horse(); dog()
    with together('Palettes/Birds'):
        bird('Hen', 0.4, (0.15, 0.045, 0.018), (0.02, 0.018, 0.016), (0.22, 0.08, 0.025), (0.2, 0.065, 0.022), (0.62, 0.46, 0.2), (0.62, 0.45, 0.14), (0.6, 0.03, 0.02))
        bird('Hen2', 0.4, (0.6, 0.57, 0.5), (0.45, 0.42, 0.37), (0.62, 0.59, 0.52), (0.62, 0.59, 0.52), (0.62, 0.46, 0.2), (0.62, 0.45, 0.14), (0.6, 0.03, 0.02))
        bird('Pigeon', 0.32, (0.12, 0.13, 0.16), (0.045, 0.05, 0.065), (0.03, 0.075, 0.06), (0.055, 0.062, 0.085), (0.1, 0.09, 0.085), (0.3, 0.05, 0.035), None, (0.018, 0.02, 0.026))

# What each is made of: its piece, where its joint is, and the piece it hangs on.
FOUR = lambda front, hind, wide, back: [('LegFL', 'LegF', (wide, front[0], front[1])), ('LegFR', 'LegF', (-wide, front[0], front[1])), ('LegHL', 'LegH', (wide * back, hind[0], hind[1])), ('LegHR', 'LegH', (-wide * back, hind[0], hind[1]))]
PIECES = {'Cow': (FOUR((0.72, 0.5), (0.78, -0.68), 0.16, 1.1), (0, 1.1, 0.72), (0, 0.19, 0.52), (0, 1.27, -0.92)),
          'Horse': (FOUR((0.92, 0.5), (0.98, -0.62), 0.13, 1.1), (0, 1.27, 0.66), (0, 0.55, 0.5), (0, 1.33, -0.84)),
          'Dog': (FOUR((0.4, 0.2), (0.43, -0.26), 0.055, 1.05), (0, 0.49, 0.25), (0, 0.19, 0.17), (0, 0.5, -0.34))}
BOX = {'Cow': ([0.62, 1.4, 1.95], [0, 0.72, 0.0]), 'Horse': ([0.5, 1.5, 1.75], [0, 0.78, 0.0])}
SEEN = {'Cow': 260.0, 'Horse': 260.0, 'Dog': 90.0, 'Hen': 60.0, 'Pigeon': 80.0}

def put(s, kind, at, turn, parent, title, look=None, size=1.0, **more):
    """Sets one into a scene. @param look Another skin of the same beast."""
    from .scenes import Asset
    skin = look or kind; seen = SEEN[kind]; part = lambda name, piece, where, on, shown=True: s.add(name, where, parent=on, enabled=shown, ModelRenderer={'model': Asset(f'Models/Beasts/{skin}{piece}.glb'), 'drawDistance': seen, 'castShadows': kind in BOX or kind == 'Dog'})
    root = s.add(title, at, turn=turn, parent=parent, scale=size, ModelRenderer={'model': Asset(f'Models/Beasts/{skin}Body.glb'), 'drawDistance': seen}, G_Animal={'kind': kind, **more}, **({'BoxCollider': {'size': BOX[kind][0], 'center': BOX[kind][1]}} if kind in BOX else {}))
    if kind in PIECES:
        legs, neck, head, tail = PIECES[kind]
        for name, piece, where in legs: part(name, piece, where, root)
        part('Head', 'Head', head, part('Neck', 'Neck', neck, root)); part('Tail', 'Tail', tail, root)
    else:
        L = 0.4 if kind == 'Hen' else 0.32; y = L * (0.52 if kind == 'Hen' else 0.34); high = y - L * 0.14; part('Neck', 'Neck', (0, y + L * 0.1, L * 0.24), root)
        for side, x in (('L', 1), ('R', -1)): part('Leg' + side, 'LegF', (x * L * 0.08, high, 0), root); part('Wing' + side, 'Wing' + side, (x * L * 0.12, y + L * 0.1, L * 0.04), root, False)
    dark = {'Cow': (1.35, 1.0, 2.5), 'Horse': (1.2, 1.0, 2.3), 'Dog': (0.45, 1.0, 0.95)}.get(kind)
    if dark: from .prefabs import shade; shade(s, root, (0, 0.03, 0), dark, 45.0 if kind in BOX else 25.0)
    voice = {'Cow': 'moo', 'Dog': 'bark', 'Hen': 'cluck', 'Pigeon': 'flutter'}.get(kind)
    if voice: s.add('Call', (0, 0.6 if kind in BOX else 0.2, 0), parent=root, AudioSource={'clip': Asset(f'Sounds/{voice}.wav'), 'is3D': True, 'volume': 0.7 if kind in ('Cow', 'Dog') else 0.4})
    return root
