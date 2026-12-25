"""What stands before the houses people live in: ash cans, a pram, somebody's bicycle, geraniums, and the iron rail of the
steps. Without them a street of homes was a street of walls. In the same colours, and one small picture, as the wares."""
import math, random
import numpy as np
from .shapes import Shape
from .wares import DARK, GOLD, IRON, LEAF, TIN, WHITE, WOOD, _m, ball, box, prism

def ashcans(rng):
    """Two of zinc: one with its lid on, and one that is fuller than it should be, its lid against the wall."""
    s = Shape(); zinc = _m('zinc', (0.27, 0.28, 0.285), 0.5, 0.7); ash = _m('ash', (0.12, 0.11, 0.105), 0.95)
    for x, z in ((-0.3, 0.33), (0.31, 0.38)):
        s.lathe(zinc, [(0.0, 0.0), (0.0, 0.195), (0.05, 0.205), (0.21, 0.215), (0.225, 0.226), (0.24, 0.217), (0.43, 0.232), (0.445, 0.243), (0.46, 0.234), (0.62, 0.245), (0.635, 0.258), (0.65, 0.246)], 14, (x, 0, z))
        for side in (-1, 1): s.rod(IRON, (x + side * 0.25, 0.5, z - 0.06), (x + side * 0.27, 0.45, z), 0.009, 4); s.rod(IRON, (x + side * 0.27, 0.45, z), (x + side * 0.25, 0.5, z + 0.06), 0.009, 4)
    s.lathe(zinc, [(0.615, 0.262), (0.655, 0.264), (0.685, 0.2), (0.7, 0.0)], 14, (-0.3, 0, 0.33)); s.rod(IRON, (-0.37, 0.7, 0.33), (-0.23, 0.7, 0.33), 0.014, 5)
    ball(s, ash, (0.31, 0.6, 0.38), 0.21, 9, 0.6)
    for k in range(4): a = k * 1.7; box(s, (WOOD, WHITE, DARK, WOOD)[k], (0.31 + math.cos(a) * 0.1 - 0.05, 0.66, 0.38 + math.sin(a) * 0.1 - 0.04), (0.31 + math.cos(a) * 0.1 + 0.06, 0.74 + 0.03 * k, 0.38 + math.sin(a) * 0.1 + 0.04), 'b')
    # The lid: a plate that leans, on its edge.
    ring = [(0.68 + math.cos(a) * 0.262, 0.262 + math.sin(a) * 0.255, 0.1 - math.sin(a) * 0.05) for a in (2 * math.pi * k / 14 for k in range(14))]; top = np.array((0.68, 0.27, 0.15)); far = np.array((0.68, 0.262, 0.09))
    for a, b in zip(ring, ring[1:] + ring[:1]): s.soup(zinc, [a, b, top], [np.array((0, 0.18, 0.98))] * 3, [(0, 0)] * 3); s.soup(zinc, [b, a, far], [np.array((0, 0, -1.0))] * 3, [(0, 0)] * 3)
    return s

def wheel(s, put, z, y, r, x=0.0, spokes=8, thick=0.014, sides=16):
    """A wheel of wire, that rolls towards z. @param put Where a point of the thing lies when it leans."""
    rubber = _m('rubber', (0.025, 0.024, 0.023), 0.85); at = lambda a, q: put(x, y + math.sin(a) * q, z + math.cos(a) * q)
    for k in range(sides): a, b = 2 * math.pi * k / sides, 2 * math.pi * (k + 1) / sides; s.rod(rubber, at(a, r), at(b, r), thick, 5)
    for k in range(spokes): a = 2 * math.pi * (k + 0.5) / spokes; s.rod(TIN, at(a, 0.0), at(a, r - thick), 0.0035, 3)
    s.rod(TIN, put(x - 0.03, y, z), put(x + 0.03, y, z), 0.018, 6)

def pram(rng):
    """A perambulator of the better sort, with its hood up and nobody in it that one can see."""
    s = Shape(); blue, cloth, dark = _m('pram', (0.02, 0.03, 0.075), 0.3), _m('hood', (0.03, 0.032, 0.04), 0.75), _m('within', (0.012, 0.012, 0.014), 0.95); put = lambda x, y, z: (x, y, z)
    prism(s, blue, [(-0.27, 0.45), (0.27, 0.45), (0.44, 0.56), (0.5, 0.8), (-0.5, 0.8), (-0.44, 0.56)], 0.2); box(s, TIN, (-0.21, 0.79, -0.51), (0.21, 0.815, 0.51))
    prism(s, cloth, [(-0.5, 0.815), (-0.02, 0.815)] + [(-0.12 + 0.4 * math.cos(a), 0.815 + 0.4 * math.sin(a)) for a in (math.radians(v) for v in (68, 90, 112, 135, 158, 176))], 0.205)
    s.quad(dark, (-0.17, 0.83, -0.005), (0.17, 0.83, -0.005), (0.17, 1.12, 0.026), (-0.17, 1.12, 0.026), 1.0); s.quad(WHITE, (-0.17, 0.822, 0.0), (-0.17, 0.822, 0.46), (0.17, 0.822, 0.46), (0.17, 0.822, 0.0), 1.0); ball(s, WHITE, (0, 0.83, 0.1), 0.13, 8, 0.5)
    for z, r in ((-0.3, 0.215), (0.3, 0.19)):
        for x in (-0.235, 0.235): wheel(s, put, z, r, r, x, 7, 0.011, 14)
        s.rod(IRON, (-0.235, r, z), (0.235, r, z), 0.01, 5)
    for x in (-0.17, 0.17):      # The springs, and what it is pushed by.
        for a, b in (((-0.3, 0.215), (-0.36, 0.34)), ((-0.36, 0.34), (-0.1, 0.42)), ((0.3, 0.19), (0.36, 0.34)), ((0.36, 0.34), (0.1, 0.42))): s.rod(TIN, (x, a[1], a[0]), (x, b[1], b[0]), 0.009, 4)
        s.rod(TIN, (x, 0.74, -0.49), (x, 0.99, -0.74), 0.011, 5)
    s.rod(WHITE, (-0.21, 0.99, -0.74), (0.21, 0.99, -0.74), 0.017, 6); return Shape().add(s, at=(0, 0, 0.42), degrees=90)

def bicycle(rng):
    """It leans on the wall by its saddle and its bar."""
    s = Shape(); paint = _m('cycle', (0.09, 0.02, 0.018), 0.35); lean = math.radians(9)
    put = lambda x, y, z: (x * math.cos(lean) + y * math.sin(lean), y * math.cos(lean) - x * math.sin(lean), z)
    for z in (-0.53, 0.53): wheel(s, put, z, 0.335, 0.325, 0.0, 10)
    bar = lambda a, b, r=0.014, m=paint: s.rod(m, put(*a), put(*b), r, 6)
    crank, seat, head, neck = (0, 0.3, -0.08), (0, 0.8, -0.22), (0, 0.84, 0.32), (0, 0.7, 0.365)
    bar(crank, seat); bar(seat, head); bar(crank, neck); bar(head, neck, 0.018)
    for x in (-0.045, 0.045): bar((x, 0.335, -0.53), (x * 0.3, 0.3, -0.08), 0.008); bar((x, 0.335, -0.53), (x * 0.3, 0.77, -0.215), 0.007); bar((x, 0.335, 0.53), (x, 0.66, 0.385), 0.01)
    bar(seat, (0, 0.92, -0.255), 0.011, TIN); bar(head, (0, 0.96, 0.285), 0.011, TIN); bar((-0.24, 0.97, 0.2), (-0.1, 0.99, 0.31), 0.011, TIN); bar((-0.1, 0.99, 0.31), (0.1, 0.99, 0.31), 0.011, TIN); bar((0.1, 0.99, 0.31), (0.24, 0.97, 0.2), 0.011, TIN)
    for x in (-1, 1): bar((x * 0.245, 0.97, 0.2), (x * 0.25, 0.968, 0.09), 0.016, DARK); bar((x * 0.06, 0.3 + x * 0.12, -0.08 + x * 0.1), (x * 0.16, 0.3 + x * 0.12, -0.08 + x * 0.1), 0.014, DARK)
    bar((0.02, 0.3, -0.08), (0.03, 0.3, -0.08), 0.085, TIN); bar((0, 0.925, -0.39), (0, 0.935, -0.12), 0.034, DARK); bar((0, 0.93, -0.4), (0, 0.93, -0.32), 0.062, DARK)
    return Shape().add(s, at=(0, 0, 0.235), degrees=90)

def geraniums(rng):
    """Three pots of them, as somebody on the ground floor puts out in April."""
    s = Shape(); clay = _m('clay', (0.3, 0.105, 0.05), 0.85); soil = _m('soil', (0.03, 0.02, 0.014), 0.95); reds = [_m(f'ger{k}', c, 0.8) for k, c in enumerate(((0.5, 0.02, 0.03), (0.62, 0.05, 0.05), (0.6, 0.18, 0.2)))]
    for x, z, h in ((-0.34, 0.2, 0.25), (0.02, 0.24, 0.3), (0.36, 0.19, 0.22)):
        s.lathe(clay, [(0, h * 0.42), (h * 0.8, h * 0.58), (h * 0.8, h * 0.66), (h, h * 0.68), (h, h * 0.58)], 11, (x, 0, z)); s.lathe(soil, [(h * 0.94, h * 0.6), (h * 0.95, 0.0)], 9, (x, 0, z))
        for k in range(10): a = k * 2.4; q = h * 0.62 * math.sqrt(k / 10); ball(s, LEAF[k % 3], (x + math.cos(a) * q, h * 1.25 + rng.uniform(-0.03, 0.06), z + math.sin(a) * q), rng.uniform(0.05, 0.075), 6, 0.7)
        for k in range(6): a = k * 2.4 + 0.8; q = h * 0.66 * math.sqrt((k + 0.4) / 6); y = h * 1.7 + rng.uniform(-0.02, 0.08); ball(s, reds[(k + int(x * 10)) % 3], (x + math.cos(a) * q, y, z + math.sin(a) * q), rng.uniform(0.034, 0.048), 6, 0.8)
    return s

# What there is, how often, and how wide, high and deep it is for whoever walks into it.
THINGS = {'ashcans': (0.3, (1.1, 0.75, 0.6)), 'geraniums': (0.24, (0.95, 0.5, 0.4)), 'bicycle': (0.16, (1.7, 1.0, 0.45)), 'pram': (0.08, (1.2, 1.1, 0.6))}
MAKERS = [ashcans, geraniums, bicycle, pram]

def before(town, at, out, door, long, chance):
    """@param at A point of the front, so many metres from its beginning. @param door Where in it a door is. @param chance Between nought and one, for this door."""
    turn = {(0, 1): 0, (1, 0): 90, (0, -1): 180, (-1, 0): 270}[tuple(int(v) for v in out)]; rng = random.Random(chance)
    for name, (often, size) in THINGS.items():
        if chance >= often: chance -= often; continue
        d = door + rng.choice((-1, 1)) * (1.35 + size[0] / 2 + rng.uniform(0, 0.35))
        if 0.9 < d < long - 0.9: p = at(d); town.prop(name, p[0] + out[0] * 0.04, p[1] + out[1] * 0.04, turn)
        return

def rail(s, black, at, out, door):
    """The iron on both sides of the steps before a door: two posts, a bar for the hand that curls at its end, and one below."""
    for side in (-0.9, 0.9):
        p = at(door + side); put = lambda d, y: (p[0] + out[0] * d, 0.15 + y, p[1] + out[1] * d)
        s.rod(black, put(0.68, 0.0), put(0.68, 0.86), 0.017, 5); s.rod(black, put(0.0, 1.02), put(0.68, 0.86), 0.021, 5); s.rod(black, put(0.0, 0.42), put(0.68, 0.28), 0.011, 4)
        s.rod(black, put(0.68, 0.86), put(0.8, 0.82), 0.021, 5); s.rod(black, put(0.8, 0.82), put(0.78, 0.74), 0.018, 5)
        for d in (0.17, 0.34, 0.51): s.rod(black, put(d, 0.42 - 0.206 * d), put(d, 1.02 - 0.235 * d), 0.008, 3)
