"""What people have in their hands. Each lies along +Z from where the hand holds it, and an umbrella stands along +Y."""
import math
import numpy as np
from .shapes import Material, Shape

STEEL = Material('gunmetal', colour=(0.06, 0.065, 0.07), rough=0.35, metal=0.9)
WOOD = Material('stock', colour=(0.2, 0.1, 0.05), rough=0.55)
CLOTHS = {'Umbrella': (0.018, 0.018, 0.022), 'UmbrellaGreen': (0.02, 0.055, 0.035), 'UmbrellaWine': (0.12, 0.018, 0.026)}

def umbrella(name, colour):
    """Up and open, leaning back over the head of whoever holds it: a crook, a stick, and eight ribs under the cloth."""
    cloth, inside = Material(name.lower(), colour=colour, rough=0.75), Material(name.lower() + ' inside', colour=tuple(c * 0.45 for c in colour), rough=0.9)
    s = Shape(); up = np.array((0.05, 1.0, -0.17)); up /= np.linalg.norm(up); aside = np.cross(up, (0, 0, 1.0)); aside /= np.linalg.norm(aside); ahead = np.cross(aside, up)
    at = lambda high, out, turn=0.0: up * high + (aside * math.cos(turn) + ahead * math.sin(turn)) * out
    s.rod(STEEL, at(-0.12, 0), at(0.86, 0), 0.006, 5); hook = [at(-0.12, 0)] + [at(-0.12 - 0.035 * math.sin(a), 0.035 - 0.035 * math.cos(a)) for a in (0.8, 1.6, 2.4, 3.1)]
    for a, b in zip(hook, hook[1:]): s.rod(WOOD, a, b, 0.011, 6)
    s.rod(WOOD, at(-0.12, 0), at(0.02, 0), 0.011, 6)
    # From the top to the rim; between two ribs the cloth is drawn in and up.
    rings, step = ((0.835, 0.0), (0.815, 0.17), (0.755, 0.34), (0.655, 0.5)), math.pi / 8
    point = lambda ring, k: at(rings[ring][0] + (0.012 * ring if k % 2 else 0.0), rings[ring][1] * (0.93 if k % 2 else 1.0), k * step)
    for k in range(16):
        for ring in range(3):
            a, b, c, d = point(ring + 1, k + 1), point(ring + 1, k), point(ring, k), point(ring, k + 1)
            out = (a + b + c + d) / 4 - up * 0.3; n = np.cross(b - a, c - a); n = n if n @ out > 0 else -n
            corners = (a, b, c, d) if np.cross(b - a, c - a) @ out > 0 else (b, a, d, c)
            s.quad(cloth, *corners); s.quad(inside, *(p - up * 0.004 for p in (corners[1], corners[0], corners[3], corners[2])))
        if k % 2 == 0:
            for ring in range(1, 3): s.rod(STEEL, point(ring, k) - up * 0.008, point(ring + 1, k) - up * 0.008, 0.003, 3)
    s.save('Weapons/' + name)

def make():
    for name, colour in CLOTHS.items(): umbrella(name, colour)
    s = Shape()      # A pistol of the army's pattern.
    s.box(STEEL, (-0.014, 0.0, -0.04), (0.014, 0.034, 0.17), 1.0); s.box(STEEL, (-0.012, -0.1, -0.035), (0.012, 0.005, 0.0), 1.0); s.box(WOOD, (-0.016, -0.09, -0.033), (0.016, -0.01, -0.003), 1.0)
    s.rod(STEEL, (0, -0.012, 0.015), (0, -0.03, 0.03), 0.004, 4); s.rod(STEEL, (0, 0.017, 0.17), (0, 0.017, 0.185), 0.007, 6); s.save('Weapons/Pistol')
    s = Shape()      # The gun with the drum.
    s.box(STEEL, (-0.02, 0.0, -0.1), (0.02, 0.05, 0.3), 1.0); s.rod(STEEL, (0, 0.03, 0.3), (0, 0.03, 0.56), 0.011, 8); s.lathe(STEEL, [(-0.03, 0.0), (-0.03, 0.085), (0.03, 0.085), (0.03, 0.0)], 14, (0, -0.07, 0.16), axis='x')
    s.box(WOOD, (-0.017, -0.11, -0.08), (0.017, 0.0, -0.04), 1.0); s.box(WOOD, (-0.017, -0.1, 0.3), (0.017, 0.0, 0.34), 1.0); s.box(WOOD, (-0.018, -0.07, -0.42), (0.018, 0.04, -0.1), 1.0); s.save('Weapons/Tommy')
    s = Shape()      # Two barrels, sawn short.
    for x in (-0.012, 0.012): s.rod(STEEL, (x, 0.02, 0.0), (x, 0.02, 0.5), 0.011, 8)
    s.box(STEEL, (-0.024, -0.005, -0.06), (0.024, 0.045, 0.06), 1.0); s.box(WOOD, (-0.02, -0.08, -0.3), (0.02, 0.03, -0.05), 1.0); s.box(WOOD, (-0.022, -0.02, 0.1), (0.022, 0.012, 0.3), 1.0); s.save('Weapons/Shotgun')
    s = Shape(); s.lathe(WOOD, [(-0.1, 0.0), (-0.1, 0.02), (-0.08, 0.016), (0.25, 0.02), (0.6, 0.033), (0.72, 0.03), (0.74, 0.0)], 10, axis='z'); s.save('Weapons/Bat')
