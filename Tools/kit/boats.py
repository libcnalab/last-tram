"""What goes on the water: a tug that pushes smoke up the Merrow, the coal barge behind it, and the steamer of the lake."""
import math
import numpy as np
from . import city
from .shapes import Material, Shape

HULL = Material('hull', colour=(0.03, 0.035, 0.04), rough=0.6, metal=0.3)
RED = Material('bottom', colour=(0.3, 0.05, 0.04), rough=0.7)
DECK = Material('deck', 'Ground/planks')
HOUSE = Material('deckhouse', colour=(0.55, 0.5, 0.4), rough=0.6)
WHITE = Material('steamerwhite', colour=(0.72, 0.72, 0.68), rough=0.5)
PANE = Material('pane', colour=(0.04, 0.05, 0.06), rough=0.1, glow=(0.9, 0.75, 0.45))
FUNNEL = Material('funnel', colour=(0.025, 0.025, 0.03), rough=0.5, metal=0.4)
BAND = Material('funnelband', colour=(0.5, 0.08, 0.05), rough=0.5)
COAL = Material('coal', colour=(0.012, 0.012, 0.014), rough=0.9)
BRASS = Material('brass', colour=(0.55, 0.4, 0.15), rough=0.3, metal=0.9)

def hull(s, long, wide, deck, bow=0.28, stern=0.12, side=HULL, top=DECK, n=14):
    """A hull that lies along z with its bow at -z: pointed before, round behind, a deck on it. The water is at nought.
    @param bow, stern How much of its length each takes to come in."""
    def half(t):      # How wide it is, from the bow (0) to the stern (1).
        if t < bow: return wide / 2 * max(math.sin(math.pi / 2 * t / bow), 0.0) ** 0.7
        if t > 1 - stern: return wide / 2 * max(math.cos(math.pi / 2 * (t - (1 - stern)) / stern), 0.0) ** 0.5
        return wide / 2
    rows = [(-long / 2 + long * k / n, half(k / n)) for k in range(n + 1)]
    for (z0, w0), (z1, w1) in zip(rows, rows[1:]):
        for sgn in (-1, 1):
            p = [(sgn * w0, -0.9, z0), (sgn * w1, -0.9, z1), (sgn * w1, deck, z1), (sgn * w0, deck, z0)]; s.quad(side, *(p if sgn < 0 else [p[1], p[0], p[3], p[2]]), 2.0)
            q = [(sgn * w0, deck, z0), (sgn * w1, deck, z1), (sgn * w1 * 0.94, deck + 0.35, z1), (sgn * w0 * 0.94, deck + 0.35, z0)]; s.quad(side, *(q if sgn < 0 else [q[1], q[0], q[3], q[2]]), 2.0)      # The bulwark,
            s.quad(side, *([q[3], q[2], q[1], q[0]] if sgn < 0 else [q[2], q[3], q[0], q[1]]), 2.0)                                                                                                    # seen from the deck too.
        s.quad(top, (-w0, deck, z0), (-w1, deck, z1), (w1, deck, z1), (w0, deck, z0), 2.0)
    return rows

def funnel(s, x, z, base, high, radius):
    s.lathe(FUNNEL, [(base, radius * 1.1), (base + high * 0.55, radius), (base + high * 0.56, radius * 1.02)], 12, (x, 0, z)); s.lathe(BAND, [(base + high * 0.56, radius * 1.02), (base + high * 0.78, radius * 1.02)], 12, (x, 0, z))
    s.lathe(FUNNEL, [(base + high * 0.78, radius * 1.02), (base + high, radius), (base + high, radius * 0.8), (base + high - 0.3, radius * 0.8)], 12, (x, 0, z))

def cabin(s, x0, z0, x1, z1, base, top, wall=HOUSE, panes=True):
    s.box(wall, (x0, base, z0), (x1, top, z1), 2.0, 'b'); s.box(DECK, (x0 - 0.15, top, z0 - 0.15), (x1 + 0.15, top + 0.08, z1 + 0.15), 2.0)
    if not panes: return
    y0, y1 = base + (top - base) * 0.5, base + (top - base) * 0.85
    for z in np.arange(z0 + 0.5, z1 - 0.9, 1.3):
        for x, sgn in ((x0, -1), (x1, 1)): p = [(x + sgn * 0.01, y0, z), (x + sgn * 0.01, y0, z + 0.8), (x + sgn * 0.01, y1, z + 0.8), (x + sgn * 0.01, y1, z)]; s.quad(PANE, *(p if sgn < 0 else [p[1], p[0], p[3], p[2]]), 1.0)

def tug():
    """A river tug: low, broad, all engine, with a wheelhouse that goes under the bridges of Port Merrow by a hand's breadth."""
    s = Shape(); hull(s, 15.0, 4.6, 0.7); s.box(RED, (-2.0, -0.92, -6.0), (2.0, -0.9, 6.0), 2.0)
    cabin(s, -1.5, -2.6, 1.5, 3.4, 0.7, 1.75); cabin(s, -1.15, -4.4, 1.15, -2.6, 0.7, 2.25); funnel(s, 0.0, 1.2, 1.75, 1.15, 0.42)
    s.rod(FUNNEL, (0, 2.3, -3.5), (0, 3.0, -3.5), 0.04, 5); s.lathe(BRASS, [(2.25, 0.12), (2.5, 0.16), (2.55, 0.0)], 8, (0.6, 0, -3.2))
    for sgn in (-1, 1): s.lathe(Material('fender', colour=(0.1, 0.07, 0.04), rough=0.9), [(-0.3, 0.0), (-0.2, 0.3), (0.5, 0.3), (0.6, 0.0)], 8, (sgn * 2.35, 0, 2.0)); s.lathe(Material('fender', colour=(0.1, 0.07, 0.04), rough=0.9), [(-0.3, 0.0), (-0.2, 0.3), (0.5, 0.3), (0.6, 0.0)], 8, (sgn * 2.35, 0, -1.5))
    s.box(HULL, (-0.3, 0.7, 5.6), (0.3, 1.25, 6.2), 1.0)      # The bitt the tow is made fast to.
    s.save('Boats/Tug')

def barge():
    """What the tug has in tow: a hold full of coal for the gas works."""
    s = Shape(); hull(s, 22.0, 6.0, 0.55, bow=0.14, stern=0.06, n=12)
    s.box(HULL, (-2.4, 0.55, -8.0), (2.4, 0.95, 8.2), 2.0, 'b')      # The coaming of the hold, and the heaps in it.
    for k, z in enumerate(np.arange(-6.4, 7.0, 2.6)): s.lathe(COAL, [(0.9, 2.3), (1.4 + 0.2 * (k % 2), 1.5), (1.9 + 0.15 * (k % 3), 0.5), (2.0 + 0.15 * (k % 3), 0.0)], 9, (0.3 * (-1) ** k, 0, float(z)))
    cabin(s, -1.2, 8.6, 1.2, 10.2, 0.55, 2.0); s.save('Boats/Barge')

def steamer():
    """The steamer of the lake: two decks of white paint and brass, twice a day to the far shore and back."""
    s = Shape(); hull(s, 46.0, 9.0, 1.4, bow=0.22, stern=0.14, side=WHITE, n=18); s.box(RED, (-3.5, -0.92, -18.0), (3.5, -0.9, 19.0), 2.0)
    cabin(s, -3.6, -13.0, 3.6, 16.0, 1.4, 3.9, WHITE); cabin(s, -3.0, -11.0, 3.0, 12.0, 3.98, 6.3, WHITE); cabin(s, -2.0, -14.5, 2.0, -11.0, 3.98, 6.6, WHITE)
    for z in (-3.0, 4.0): funnel(s, 0.0, z, 6.3, 4.2, 0.85)
    for z in (-17.0, 18.5): s.rod(FUNNEL, (0, 1.4, z), (0, 9.5, z), 0.07, 6)
    for sgn in (-1, 1):      # Rails round the upper deck, and the boats that hang over it.
        for y in (4.4, 4.9): s.rod(WHITE, (sgn * 3.55, y, -13.0), (sgn * 3.55, y, 16.0), 0.03, 4)
        for z in (-6.0, 6.0): s.box(WHITE, (sgn * 3.2 - 0.6, 5.0, z - 2.2), (sgn * 3.2 + 0.6, 5.7, z + 2.2), 1.0)
    s.save('Boats/Steamer')

def rounds():
    """Where each of them goes, round and round: up one side of the water and down the other, between the piers of the
    bridges; and the steamer in a long loop off the quay."""
    out = {}; south = city.SIZE_Z + city.ROAD / 2 + 16
    for name, r in (('Merrow', city.RIVERS[0]), ('Channel', city.RIVERS[1])):
        xw, xe = city.walls(r); mid = (xw + xe) / 2; lane = 5.6; top, foot = city.NORTH - 26.0, south + 120.0; pts = []
        pts += [(mid + lane, z) for z in np.arange(foot, top, -12.0)]                                                                    # Up the river on the right,
        pts += [(mid + lane * math.cos(a), top - lane * math.sin(a)) for a in np.linspace(0, math.pi, 9)]                                # round above the last bridge,
        pts += [(mid - lane, z) for z in np.arange(top, foot, 12.0)]                                                                     # down again,
        pts += [(mid - lane * math.cos(a), foot + 2.2 * lane * math.sin(a)) for a in np.linspace(0, math.pi, 9)]                         # and round in the lake.
        out[name] = pts
    cx, cz = city.SIZE_X / 2, south + 330.0
    out['Lake'] = [(cx + 760.0 * math.cos(a), cz + 150.0 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 96, endpoint=False)]
    return out

def make(): tug(); barge(); steamer()
