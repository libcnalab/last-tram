"""What stands and hangs before the shops of Port Merrow: a grocer's stand, a florist's pails, a barber's pole, a boot
as long as an arm over the cobbler's door. None of it has a picture; the colours of all of it are one small one."""
import math, random
import numpy as np
from .shapes import Material, Palette, Shape

def _m(name, colour, rough=0.7, metal=0.0, glow=None, **more): return Material(name, colour=colour, rough=rough, metal=metal, glow=glow, **more)
WOOD, DARK, IRON, GOLD, WHITE, TIN = _m('w1', (0.17, 0.095, 0.045)), _m('w2', (0.07, 0.035, 0.018)), _m('w3', (0.03, 0.032, 0.035), 0.5, 0.6), _m('w4', (0.78, 0.52, 0.16), 0.28, 0.85), _m('w5', (0.46, 0.43, 0.35), 0.5), _m('w6', (0.42, 0.44, 0.45), 0.4, 0.8)
LEAF = [_m(f'leaf{k}', c) for k, c in enumerate(((0.035, 0.085, 0.022), (0.05, 0.115, 0.03), (0.024, 0.06, 0.018)))]

def ball(s, material, at, r, sides=7, flat=1.0):
    n = 4 if r > 0.07 else 3; s.lathe(material, [(-r * flat * math.cos(math.pi * k / n), max(r * math.sin(math.pi * k / n), 0.0)) for k in range(n + 1)], sides, at)
def box(s, material, low, high, skip=''): s.box(material, low, high, 1.0, skip)
def tilted(centre, size, lean):
    """A place on a board that leans to the street: (across, along the slope, out of it) to where that is."""
    a = math.radians(lean); y, z = np.array((0, math.sin(a), -math.cos(a))), np.array((0, math.cos(a), math.sin(a)))
    return lambda u, v, w: np.asarray(centre, float) + np.array((u, 0, 0)) + y * v + z * w
def slab(s, material, put, u0, u1, v0, v1, w0, w1):
    """A box on such a board."""
    c = {(i, j, k): put((u0, u1)[i], (v0, v1)[j], (w0, w1)[k]) for i in (0, 1) for j in (0, 1) for k in (0, 1)}
    for q in (((0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)), ((1, 0, 0), (0, 0, 0), (0, 1, 0), (1, 1, 0)), ((0, 0, 0), (0, 0, 1), (0, 1, 1), (0, 1, 0)), ((1, 0, 1), (1, 0, 0), (1, 1, 0), (1, 1, 1)), ((0, 1, 1), (1, 1, 1), (1, 1, 0), (0, 1, 0)), ((0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1))): s.quad(material, *(c[p] for p in q), 1.0)

# Everything stands with its back to the wall at z = 0 and looks out to +z, its foot at y = 0.
def fruitstand(rng):
    s = Shape(); fruit = [((0.5, 0.05, 0.03), 0.042), ((0.75, 0.5, 0.05), 0.04), ((0.8, 0.28, 0.03), 0.045), ((0.22, 0.4, 0.06), 0.042), ((0.55, 0.12, 0.06), 0.036), ((0.3, 0.06, 0.12), 0.034), ((0.16, 0.32, 0.06), 0.075), ((0.42, 0.24, 0.12), 0.045)]
    for x in (-0.92, 0.92): box(s, DARK, (x - 0.03, 0, 0.72), (x + 0.03, 0.5, 0.78), 'b'); box(s, DARK, (x - 0.03, 0, 0.1), (x + 0.03, 0.95, 0.16), 'b')
    put = tilted((0, 0.55, 0.78), None, 28); order = list(range(8)); rng.shuffle(order)
    for row in range(2):
        for k in range(4):
            u, v, (colour, r) = -0.93 + k * 0.47, 0.02 + row * 0.4, fruit[order[row * 4 + k]]
            slab(s, WOOD, put, u, u + 0.45, v, v + 0.37, 0.0, 0.03); slab(s, WOOD, put, u, u + 0.45, v, v + 0.02, 0.03, 0.12); slab(s, WOOD, put, u, u + 0.02, v + 0.02, v + 0.37, 0.03, 0.12); slab(s, WOOD, put, u + 0.43, u + 0.45, v + 0.02, v + 0.37, 0.03, 0.12)
            step = r * 1.95; n, m = int(0.4 / step), int(0.34 / step)
            for i in range(n):
                for j in range(m): tint = rng.choice((0.8, 1.0, 1.15)); ball(s, _m('fruit', tuple(c * tint for c in colour), 0.45), put(u + 0.03 + step * (i + 0.5), v + 0.03 + step * (j + 0.5), 0.07 + r * 0.5 + rng.uniform(0, 0.02)), r, 6)
    box(s, WOOD, (-0.95, 0.12, 0.1), (0.95, 0.16, 0.7))
    for x in (-0.6, 0.0, 0.58): s.lathe(_m('sack', (0.2, 0.145, 0.08), 0.95), [(0.16, 0.17), (0.3, 0.2), (0.44, 0.17), (0.47, 0.16)], 9, (x, 0, 0.42)); ball(s, _m('spud', (0.17, 0.1, 0.045), 0.9), (x, 0.46, 0.42), 0.15, 8, 0.45)
    return s
def flowers(rng):
    s = Shape(); hues = [(0.55, 0.03, 0.04), (0.75, 0.5, 0.55), (0.8, 0.6, 0.08), (0.75, 0.72, 0.62), (0.3, 0.1, 0.4), (0.8, 0.3, 0.1)]; rng.shuffle(hues)
    box(s, WOOD, (-0.95, 0.0, 0.08), (0.95, 0.44, 0.42), 'b'); box(s, WOOD, (-0.95, 0.0, 0.42), (0.95, 0.2, 0.74), 'b')
    for k in range(7):
        back = k < 4; x, y, z = (-0.72 + k * 0.48, 0.44, 0.25) if back else (-0.6 + (k - 4) * 0.6, 0.2, 0.58); colour = hues[k % 6]
        s.lathe(TIN, [(0, 0.075), (0.22, 0.105), (0.225, 0.112), (0.215, 0.1), (0.14, 0.09)], 9, (x, y, z))
        for i in range(9): a = i * 2.4; q = 0.13 * math.sqrt(i / 9); ball(s, LEAF[i % 3], (x + math.cos(a) * q, y + 0.27 + rng.uniform(0, 0.05), z + math.sin(a) * q), 0.055, 5)
        for i in range(11): a = i * 2.4 + 1; q = 0.17 * math.sqrt((i + 0.5) / 11); ball(s, _m(f'b{k % 6}{i % 3}', tuple(c * (0.8, 1.0, 1.15)[i % 3] for c in colour), 0.8), (x + math.cos(a) * q, y + 0.38 + rng.uniform(-0.03, 0.05) - q * 0.3, z + math.sin(a) * q), rng.uniform(0.032, 0.045), 6, 0.8)
    return s
def bookstall(rng):
    s = Shape(); put = tilted((0, 0.7, 0.62), None, 14)
    for x in (-0.8, 0.8):
        for z in (0.12, 0.56): box(s, DARK, (x - 0.025, 0, z - 0.025), (x + 0.025, 0.72, z + 0.025), 'b')
    slab(s, WOOD, put, -0.88, 0.88, 0.0, 0.56, -0.03, 0.0)
    for a in (0.0, 0.54): slab(s, WOOD, put, -0.88, 0.88, a, a + 0.02, 0.0, 0.1)
    for a in (-0.88, 0.86): slab(s, WOOD, put, a, a + 0.02, 0.02, 0.54, 0.0, 0.1)
    for v in (0.04, 0.29):
        u = -0.84
        while u < 0.8:
            w, h = rng.uniform(0.025, 0.05), rng.uniform(0.15, 0.2); c = rng.choice([(0.28, 0.05, 0.04), (0.05, 0.1, 0.18), (0.06, 0.14, 0.07), (0.36, 0.28, 0.15), (0.16, 0.07, 0.12), (0.07, 0.07, 0.08)]); slab(s, _m(f'v{c}', c, 0.7), put, u, u + w, v, v + 0.23, 0.0, h * 0.7); u += w + 0.003
    for k in range(3): box(s, WHITE, (-0.72 + k * 0.52, 0.18, 0.2), (-0.36 + k * 0.52, 0.18 + rng.uniform(0.1, 0.22), 0.48), 'b')
    box(s, WOOD, (-0.85, 0.14, 0.12), (0.85, 0.18, 0.56)); return s
def _bush(s, rng, middle, radius):
    """Clipped to a ball: twigs on cards that lie round a dark heart, each a little off its own way."""
    twigs = Material('box', 'Ground/leaves', colour=(0.42, 0.56, 0.42), ext='.png', alpha='MASK', rough=1.0, shine=0.0); n = 64
    s.lathe(LEAF[2], [(-math.cos(math.pi * k / 7) * radius * 0.8, math.sin(math.pi * k / 7) * radius * 0.8) for k in range(8)], 10, middle)
    for k in range(n):      # Evenly over a ball: along a spiral from its foot to its top.
        y = 1 - 2 * (k + 0.5) / n; around = k * 2.39996; flat = math.sqrt(1 - y * y); out = np.array((flat * math.cos(around), y, flat * math.sin(around)))
        face = out + np.array([rng.uniform(-0.42, 0.42) for _ in range(3)]); face /= np.linalg.norm(face); u = np.cross((0.02, 1.0, 0.03), face); u /= np.linalg.norm(u); v = np.cross(face, u); turn = rng.uniform(0, 6.28)
        u, v = u * math.cos(turn) + v * math.sin(turn), v * math.cos(turn) - u * math.sin(turn); h = radius * rng.uniform(0.36, 0.46); at = middle + out * radius * rng.uniform(0.82, 0.95); corners = [at - u * h - v * h, at + u * h - v * h, at + u * h + v * h, at - u * h + v * h]
        normals = [c - middle for c in corners]; normals = [m / np.linalg.norm(m) for m in normals]; uv = [(0, 1), (1, 1), (1, 0), (0, 0)]; s.soup(twigs, [corners[i] for i in (0, 1, 2, 0, 2, 3)], [normals[i] for i in (0, 1, 2, 0, 2, 3)], [uv[i] for i in (0, 1, 2, 0, 2, 3)])
def planters(rng):
    """Two box trees in tubs, one on either side of a window."""
    s = Shape()
    for x in (-1.35, 1.35):
        s.lathe(DARK, [(0, 0.15), (0.32, 0.19), (0.33, 0.2), (0.3, 0.17)], 10, (x, 0, 0.32)); s.lathe(IRON, [(0.08, 0.165), (0.11, 0.17)], 10, (x, 0, 0.32)); s.lathe(DARK, [(0.285, 0.175), (0.3, 0.0)], 10, (x, 0, 0.32)); s.lathe(WOOD, [(0.3, 0.02), (0.75, 0.018)], 5, (x, 0, 0.32))
        _bush(s, rng, np.array((x, 0.94, 0.32)), 0.27)
    return s
def chairs(rng):
    """What did not fit into the furniture shop: two chairs and a small table with a lamp on it."""
    s = Shape(); cloth = _m('seat', (0.18, 0.03, 0.025), 0.95)
    for x, turn in ((-0.62, 16), (0.62, -16)):
        s.place((x, 0, 0.42), turn)
        for a in (-0.2, 0.2): box(s, DARK, (a - 0.02, 0, 0.17), (a + 0.02, 0.43, 0.21), 'b'); box(s, DARK, (a - 0.02, 0, -0.21), (a + 0.02, 0.98, -0.17), 'b')
        box(s, DARK, (-0.23, 0.4, -0.22), (0.23, 0.45, 0.22)); box(s, cloth, (-0.2, 0.45, -0.17), (0.2, 0.49, 0.19), 'b')
        for y in (0.6, 0.76, 0.9): box(s, DARK, (-0.2, y, -0.205), (0.2, y + 0.06, -0.18))
    s.place(); s.lathe(DARK, [(0, 0.16), (0.03, 0.15), (0.05, 0.03), (0.55, 0.025), (0.57, 0.24), (0.6, 0.24), (0.601, 0.0)], 12, (0, 0, 0.36)); s.lathe(GOLD, [(0.6, 0.07), (0.63, 0.02), (0.86, 0.018)], 8, (0, 0, 0.36)); s.lathe(_m('shade', (0.55, 0.42, 0.25), 0.9), [(0.84, 0.17), (1.06, 0.09), (1.061, 0.0)], 12, (0, 0, 0.36)); return s
def milkcans(rng):
    s = Shape()
    for x, z, h in ((-0.3, 0.3, 0.66), (0.08, 0.26, 0.66), (0.42, 0.36, 0.5)): s.lathe(TIN, [(0, 0.15), (h * 0.62, 0.155), (h * 0.76, 0.09), (h * 0.9, 0.09), (h * 0.93, 0.12), (h, 0.11), (h + 0.02, 0.0)], 11, (x, 0, z))
    box(s, WOOD, (-0.95, 0, 0.12), (-0.5, 0.28, 0.44), 'b'); return s

def washday(rng):
    """A pole as tall as three floors in the middle of a yard, and lines from it to the windows on either side, with what was washed today."""
    s = Shape(); s.rod(DARK, (0, 0, 0), (0, 10.4, 0), 0.11, 7); linen = [_m('l0', (0.34, 0.33, 0.3), 0.95), _m('l1', (0.38, 0.36, 0.3), 0.95), _m('l2', (0.11, 0.15, 0.23), 0.95), _m('l3', (0.23, 0.06, 0.05), 0.95), _m('l4', (0.26, 0.19, 0.1), 0.95), _m('l5', (0.12, 0.13, 0.16), 0.95)]
    for k in range(9): s.rod(IRON, (-0.2, 1.4 + k, 0), (0.2, 1.4 + k, 0), 0.014, 3)
    def cloth(m, x, z0, z1, y0, y1, low):
        """A piece that hangs from the line, blown a little to one side. Seen from both."""
        n = max(2, round((z1 - z0) / 0.2)); blown = rng.uniform(-0.25, 0.25); fold = [(-1) ** k * rng.uniform(0.02, 0.055) for k in range(n + 1)]; hem = [rng.uniform(-0.03, 0.03) for _ in range(n + 1)]
        top = [np.array((x + fold[k] * 0.25, y0 + (y1 - y0) * k / n - (0.03 if 0 < k < n else 0), z0 + (z1 - z0) * k / n)) for k in range(n + 1)]; foot = [np.array((x + blown + fold[k], low + hem[k], z0 + (z1 - z0) * k / n)) for k in range(n + 1)]
        for k in range(n): s.quad(m, foot[k], foot[k + 1], top[k + 1], top[k], 1.0); s.quad(m, foot[k + 1], foot[k], top[k], top[k + 1], 1.0)
    for way in (-1, 1):
        for y in (5.55, 8.95):
            x = rng.uniform(-0.12, 0.12); far = 12.7; line = lambda t: y - 0.55 * 4 * t * (1 - t); at = [line(k / 10) for k in range(11)]
            for k in range(10): s.rod(IRON, (x, at[k], way * far * k / 10), (x, at[k + 1], way * far * (k + 1) / 10), 0.008, 3)
            if rng.random() < 0.12: continue
            z = rng.uniform(0.8, 2.0)
            while z < far - 1.6:
                kind = rng.random(); m = rng.choice(linen); w = 1.5 if kind < 0.3 else 0.62 if kind < 0.65 else 0.42; e = z + w; Y = lambda q: line(q / far) - 0.005; ends = sorted((way * z, way * e)); y0, y1 = Y(abs(ends[0])), Y(abs(ends[1]))
                if kind < 0.3: cloth(linen[0], x, *ends, y0, y1, min(y0, y1) - rng.uniform(1.0, 1.35))                                 # A sheet.
                elif kind < 0.65:      # A shirt, hung by its hem: the arms hang down.
                    low = min(y0, y1) - 0.72; cloth(m, x, *ends, y0, y1, low)
                    for q, turn in ((ends[0], -1), (ends[1], 1)): cloth(m, x + 0.02, *sorted((q, q + turn * 0.15)), low + 0.2, low + 0.2, low - 0.32)
                elif kind < 0.85:      # Trousers, by their legs.
                    half = (ends[0] + ends[1]) / 2; low = min(y0, y1) - 0.95; cloth(m, x, ends[0], half - 0.02, y0, y0, low); cloth(m, x, half + 0.02, ends[1], y1, y1, low)
                else: cloth(m, x, *ends, y0, y1, min(y0, y1) - 0.5)
                z = e + rng.uniform(0.12, 0.7) + (0.25 if kind < 0.65 else 0)
    return s
def washing(rng): return washday(rng)
def washing2(rng): return washday(rng)

# --- signs without words, out over the pavement: the wall at z = 0, the thing 0.75 metres from it, and the iron that holds it 3.32 up.
def bracket(s, y=3.32):
    s.rod(IRON, (0, y, 0), (0, y, 1.0), 0.016, 5); s.rod(IRON, (0, y - 0.45, 0), (0, y, 0.45), 0.011, 4); box(s, IRON, (-0.03, y - 0.5, 0), (0.03, y + 0.06, 0.012))
def hung(s, top, *z): [s.rod(IRON, (0, 3.32, a), (0, top, a), 0.006, 3) for a in z]
def prism(s, material, outline, half):
    """A thick board cut to an outline that bulges everywhere. @param outline Pairs of (z, y), going round so that the inside is to the left when one looks along +x."""
    for (z0, y0), (z1, y1) in zip(outline, outline[1:] + outline[:1]): s.quad(material, (half, y0, z0), (half, y1, z1), (-half, y1, z1), (-half, y0, z0), 1.0)
    for x, order in ((half, 1), (-half, -1)):
        ring = [(x, y, z) for z, y in outline][::-order]
        for k in range(1, len(ring) - 1): s.soup(material, [ring[0], ring[k], ring[k + 1]], [(order, 0, 0)] * 3, [(0, 0)] * 3)
def boot(rng):
    s = Shape(); bracket(s); hung(s, 3.16, 0.62, 0.82); red = _m('boot', (0.13, 0.035, 0.015), 0.35)
    prism(s, red, [(0.6, 2.62), (0.84, 2.62), (0.87, 2.86), (0.88, 3.16), (0.58, 3.16), (0.61, 2.84)], 0.085)
    prism(s, red, [(0.62, 2.58), (1.12, 2.58), (1.17, 2.63), (1.15, 2.71), (1.04, 2.76), (0.85, 2.84), (0.62, 2.84)], 0.088)
    box(s, DARK, (-0.1, 2.55, 0.8), (0.1, 2.585, 1.18)); box(s, DARK, (-0.095, 2.5, 0.585), (0.095, 2.6, 0.72)); box(s, GOLD, (-0.092, 3.11, 0.575), (0.092, 3.17, 0.885)); return s
def hat(rng):
    s = Shape(); bracket(s); hung(s, 3.1, 0.75); felt, band = _m('felt', (0.05, 0.05, 0.055), 0.6), _m('band', (0.45, 0.05, 0.05), 0.6)
    s.lathe(felt, [(2.72, 0.0), (2.72, 0.33), (2.75, 0.36), (2.77, 0.33), (2.77, 0.2), (3.06, 0.215), (3.1, 0.2), (3.1, 0.0)], 16, (0, 0, 0.75)); s.lathe(band, [(2.78, 0.208), (2.86, 0.212)], 16, (0, 0, 0.75)); return s
def balls(rng):
    s = Shape(); bracket(s); s.rod(IRON, (0, 3.2, 0.53), (0, 3.2, 0.97), 0.012, 5); hung(s, 3.2, 0.75)
    for z, y in ((0.55, 2.98), (0.95, 2.98), (0.75, 2.76)): s.rod(IRON, (0, 3.2, z), (0, y + 0.1, z), 0.007, 3); s.lathe(GOLD, [(-0.13 * math.cos(math.pi * k / 7), max(0.13 * math.sin(math.pi * k / 7), 0)) for k in range(8)], 14, (0, y, z))
    return s
def mortar(rng):
    s = Shape(); bracket(s); hung(s, 3.02, 0.6, 0.9); s.lathe(GOLD, [(2.6, 0.0), (2.6, 0.14), (2.64, 0.13), (2.68, 0.09), (2.74, 0.13), (3.0, 0.2), (3.03, 0.215), (3.02, 0.18), (2.95, 0.0)], 14, (0, 0, 0.75)); s.rod(GOLD, (0.02, 2.92, 0.72), (0.12, 3.2, 0.56), 0.028, 7); return s
def pretzel(rng):
    s = Shape(); bracket(s); hung(s, 3.16, 0.75); crust = _m('crust', (0.24, 0.085, 0.02), 0.4)
    knot = [(-math.sin(3 * a) * 0.035, 2.88 + (math.cos(a) - 2 * math.cos(2 * a)) * -0.095, 0.75 + (math.sin(a) + 2 * math.sin(2 * a)) * 0.105) for a in (2 * math.pi * k / 40 for k in range(41))]
    for a, b in zip(knot, knot[1:]): s.rod(crust, a, b, 0.042, 7)
    return s
def pole(rng):
    """The barber's, on the wall beside his door."""
    s = Shape(); z = 0.2; paint = [_m('p1', (0.55, 0.03, 0.03), 0.3), WHITE, _m('p2', (0.04, 0.08, 0.32), 0.3), WHITE]
    for y in (1.42, 2.42): box(s, IRON, (-0.02, y, 0), (0.02, y + 0.03, z))
    s.lathe(TIN, [(1.3, 0.0), (1.34, 0.05), (1.4, 0.1), (1.46, 0.085)], 12, (0, 0, z)); s.lathe(TIN, [(2.4, 0.085), (2.46, 0.1), (2.52, 0.06)], 12, (0, 0, z)); s.lathe(_m('globe', (0.8, 0.76, 0.62), 0.3, 0.0, (0.75, 0.62, 0.4)), [(2.5, 0.05), (2.55, 0.095), (2.64, 0.1), (2.71, 0.06), (2.73, 0.0)], 12, (0, 0, z))
    rows, sides = 12, 16
    for j in range(rows):
        y0, y1 = 1.45 + 0.96 * j / rows, 1.45 + 0.96 * (j + 1) / rows
        for i in range(sides):      # Each stripe climbs by leaning its edges.
            lean = 2 * math.pi / sides * 1.0; a0, a1 = 2 * math.pi * i / sides + j * lean, 2 * math.pi * (i + 1) / sides + j * lean; p = lambda a, y: (math.sin(a) * 0.075, y, z + math.cos(a) * 0.075)
            s.quad(paint[i * 4 // sides], p(a0, y0), p(a1, y0), p(a1 + lean, y1), p(a0 + lean, y1), 1.0)
    return s

# What a shop has before its window and what over its door; and how wide, high and deep what stands there is, for whoever walks into it.
STANDS = {'grocer': ('fruitstand', (2.0, 1.1, 0.85)), 'flowers': ('flowers', (2.0, 0.9, 0.8)), 'books': ('bookstall', (1.8, 0.95, 0.65)), 'furniture': ('chairs', (1.8, 1.0, 0.7)), 'diner': ('planters', None), 'tailor': ('planters', None), 'hats': ('planters', None), 'butcher': ('milkcans', None), 'bakery': ('milkcans', None)}
OVER = {'shoes': 'boot', 'hats': 'hat', 'pawn': 'balls', 'drugs': 'mortar', 'bakery': 'pretzel', 'barber': 'pole'}
MAKERS = [fruitstand, flowers, bookstall, chairs, planters, milkcans, boot, hat, balls, mortar, pretzel, pole, washing, washing2]

def make(kinds):
    from . import docks, homes
    docks.make(kinds)
    palette = Palette('Palettes/Wares'); made = {f.__name__: palette.flatten(f(random.Random(f.__name__))) for f in MAKERS + homes.MAKERS}; palette.write()
    for name, shape in made.items():
        shape.save('Props/' + name.capitalize()); size = next((b for n, b in STANDS.values() if n == name), None)
        if name in homes.THINGS: size = homes.THINGS[name][1]
        if name.startswith('washing'): size = (0.3, 10.4, 0.3)
        kinds[name] = (f'Models/Props/{name.capitalize()}.glb', size, 120 if name.startswith('washing') else 75 if name in OVER.values() else 65)
def before(town, sells, at, out, shop, chance):
    """@param at A point of the front, so many metres from its beginning. @param chance Between nought and one, for this shop: not everybody puts his goods out."""
    from .facades import BAY
    turn = {(0, 1): 0, (1, 0): 90, (0, -1): 180, (-1, 0): 270}[tuple(int(v) for v in out)]; begin = shop * 2 * BAY; first = shop % 2 == 0
    def put(kind, d, off): p = at(begin + d); town.prop(kind, p[0] + out[0] * off, p[1] + out[1] * off, turn)
    if sells in STANDS and chance < 0.7:
        put(STANDS[sells][0], 1.98 if first else 3.15, 0.04)
    if sells in OVER: put(OVER[sells], (4.92 if first else 0.2) if sells == 'barber' else 4.19 if first else 0.99, 0.0)
