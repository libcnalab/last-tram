"""Rooms one goes into. The first is the Blue Heron: a bar that is not one, behind a shop that sells nothing."""
import math, random
from . import signs
from .city import BLACK, GILT, SIGNS, board
from .shapes import Material, Shape

WIDE, DEEP, HIGH = 15.0, 9.6, 3.5        # The room: x from 0 to WIDE (east), z from 0 to DEEP (south).
def g(name, **more): return Material(name, 'Ground/' + name, **more)

class Heron:
    """@ivar seats Where somebody can sit: x, z and the heading they look. @ivar lamps Where light hangs."""
    def __init__(self):
        self.s, self.solid, self.seats, self.lamps, self.stand = Shape(), Shape(), [], [], {}
        self.plain = Material('solid', colour=(1.0, 0.2, 0.8))
    def box(self, material, low, high, metres=1.5, skip='', solid=True):
        self.s.box(material, low, high, metres, skip)
        if solid: self.solid.box(self.plain, low, high, 50.0)
    def chair(self, x, z, heading, wood):
        s = Shape(); s.box(wood, (-0.21, 0.42, -0.21), (0.21, 0.46, 0.21), 1.0)
        for a in (-0.19, 0.19):
            for b in (-0.19, 0.19): s.box(wood, (a - 0.02, 0, b - 0.02), (a + 0.02, 0.42 if b > 0 else 0.92, b + 0.02), 1.0, 'b')
        s.box(wood, (-0.21, 0.66, -0.215), (0.21, 0.9, -0.185), 1.0)
        self.s.add(s, at=(x, 0, z), degrees=heading); self.seats.append((x, z, heading))
    def table(self, x, z, wood, rng, chairs=3):
        self.s.lathe(wood, [(0.0, 0.3), (0.04, 0.3), (0.06, 0.06), (0.7, 0.05), (0.72, 0.5), (0.76, 0.5), (0.76, 0.0)], 14, (x, 0, z), 1.0); self.solid.box(self.plain, (x - 0.4, 0, z - 0.4), (x + 0.4, 0.76, z + 0.4), 50.0)
        first = rng.uniform(0, 360)
        for k in range(chairs):
            a = math.radians(first + k * 360 / chairs); cx, cz = x + 0.86 * math.sin(a), z + 0.86 * math.cos(a)
            self.chair(cx, cz, math.degrees(a) + 180, wood)      # A chair's back is to -Z; it looks at the table.
        for _ in range(rng.randint(1, 3)): self.bottle(x + rng.uniform(-0.3, 0.3), 0.76, z + rng.uniform(-0.3, 0.3), rng, glass=rng.random() < 0.6)
    def bottle(self, x, y, z, rng, glass=False):
        colour = rng.choice([(0.12, 0.2, 0.1), (0.25, 0.14, 0.05), (0.08, 0.1, 0.12), (0.3, 0.25, 0.1)]); m = Material(f'bottle{int(colour[0] * 100)}', colour=colour, rough=0.15)
        if glass: self.s.lathe(Material('tumbler', colour=(0.5, 0.35, 0.15), rough=0.1), [(0.0, 0.03), (0.09, 0.035), (0.09, 0.0)], 7, (x, y, z)); return
        self.s.lathe(m, [(0.0, 0.035), (0.17, 0.035), (0.21, 0.013), (0.28, 0.013), (0.28, 0.0)], 7, (x, y, z))
    def build(self):
        s, rng = self.s, random.Random(31); floor, panel, paper, oak, leather = g('floor'), g('panel'), Material('wallpaper', 'Ground/plaster', colour=(0.16, 0.24, 0.19)), g('oak'), g('leather')
        s.flat(floor, 0, 0, WIDE, DEEP, 0.0, 2.2); s.flat(Material('ceiling', 'Ground/plaster', colour=(0.22, 0.2, 0.17)), 0, 0, WIDE, DEEP, HIGH, 3.0, up=False)
        self.solid.box(self.plain, (-1, -1, -1), (WIDE + 1, 0, DEEP + 1), 50.0)
        for (a, b, out) in (((0, 0), (WIDE, 0), (0, 1)), ((WIDE, 0), (WIDE, DEEP), (-1, 0)), ((WIDE, DEEP), (0, DEEP), (0, -1)), ((0, DEEP), (0, 0), (1, 0))):
            for y0, y1, m, metres in ((0, 1.25, panel, 1.6), (1.25, HIGH, paper, 2.6)): s.quad(m, (a[0], y0, a[1]), (b[0], y0, b[1]), (b[0], y1, b[1]), (a[0], y1, a[1]), metres)
            t = (b[0] - a[0], b[1] - a[1]); lo = (min(a[0], b[0]) - (0.3 if out[0] > 0 else 0), 0, min(a[1], b[1]) - (0.3 if out[1] > 0 else 0)); hi = (max(a[0], b[0]) + (0.3 if out[0] < 0 else 0), HIGH, max(a[1], b[1]) + (0.3 if out[1] < 0 else 0))
            self.solid.box(self.plain, lo, hi, 50.0)
        s.box(oak, (0, 1.22, 0), (WIDE, 1.3, 0.05), 2.0, 'n'); s.box(oak, (0, 1.22, DEEP - 0.05), (WIDE, 1.3, DEEP), 2.0, 's')
        # The counter along the north wall, the shelves behind it with the mirror, the stools before it.
        self.box(oak, (2.2, 0, 1.5), (10.2, 1.05, 2.1), 1.4); self.box(panel, (2.1, 1.05, 1.42), (10.3, 1.11, 2.2), 1.6); s.box(GILT, (2.2, 0.16, 2.1), (10.2, 0.2, 2.24), 1.0)
        self.box(oak, (2.6, 0, 0.05), (9.8, 0.95, 0.5), 1.4); s.box(Material('mirror', colour=(0.05, 0.06, 0.06), rough=0.3, metal=0.5), (3.0, 1.2, 0.05), (9.4, 2.7, 0.08), 1.0, 'n')
        for shelf in (1.25, 1.7, 2.15):
            s.box(oak, (3.0, shelf - 0.03, 0.08), (9.4, shelf, 0.34), 1.4)
            for k in range(30): self.bottle(3.15 + k * 0.21 + rng.uniform(-0.03, 0.03), shelf, 0.2 + rng.uniform(-0.04, 0.04), rng)
        for k in range(7):
            x = 2.9 + k * 1.1; s.lathe(BLACK, [(0, 0.2), (0.03, 0.2), (0.05, 0.03), (0.72, 0.03)], 8, (x, 0, 2.75)); s.lathe(leather, [(0.72, 0.17), (0.78, 0.19), (0.8, 0.0)], 10, (x, 0, 2.75)); self.seats.append((x, 2.75, 180))
        for k in range(5): self.bottle(3.0 + k * 1.6, 1.11, 1.8, rng, glass=k % 2 == 0)
        # Tables in the middle of the room.
        for x, z in ((3.4, 5.2), (6.0, 6.3), (8.6, 5.0), (5.0, 8.0), (10.6, 7.4)): self.table(x, z, oak, rng)
        # Booths along the south wall.
        for k in range(3):
            x = 1.2 + k * 2.6
            # Not solid: who sits there stands in them, as far as the room knows.
            for a in (x, x + 1.5): self.box(leather, (a, 0, DEEP - 1.3), (a + 0.5, 0.46, DEEP - 0.1), 0.8, solid=False); self.box(leather, (a if a == x else a + 0.38, 0.46, DEEP - 1.3), ((a + 0.12) if a == x else a + 0.5, 1.2, DEEP - 0.1), 0.8, solid=False)
            self.box(oak, (x + 0.62, 0.7, DEEP - 1.25), (x + 1.38, 0.76, DEEP - 0.15), 1.0); self.seats += [(x + 0.3, DEEP - 0.7, 90), (x + 1.7, DEEP - 0.7, -90)]
        # A low stage in the east, a piano on it, a curtain behind.
        self.box(floor, (WIDE - 3.4, 0, 3.0), (WIDE - 0.05, 0.3, 7.6), 1.6)
        self.box(BLACK, (WIDE - 1.1, 0.3, 3.4), (WIDE - 0.4, 1.55, 5.0), 1.0); s.box(Material('ivory', colour=(0.85, 0.82, 0.7), rough=0.4), (WIDE - 1.36, 1.02, 3.5), (WIDE - 1.1, 1.06, 4.9), 1.0); self.box(BLACK, (WIDE - 1.9, 0.3, 3.9), (WIDE - 1.5, 0.78, 4.5), 1.0)
        s.box(Material('curtain', 'Ground/velvet', colour=(1.6, 0.5, 0.5)), (WIDE - 0.12, 0.3, 3.0), (WIDE - 0.05, HIGH, 7.6), 1.2, 'e')
        s.rod(BLACK, (WIDE - 2.6, 0.3, 6.2), (WIDE - 2.6, 1.75, 6.2), 0.015, 5); s.lathe(BLACK, [(1.75, 0.045), (1.86, 0.05), (1.9, 0.0)], 8, (WIDE - 2.6, 0, 6.2)); s.lathe(BLACK, [(0.3, 0.16), (0.33, 0.02)], 8, (WIDE - 2.6, 0, 6.2))
        self.stand.update(stage=(WIDE - 2.6, 0.3, 6.7, -90), piano=(WIDE - 1.75, 0.3, 4.2, -90))
        # Two doors: the one to the shop in front, in the west wall; the one to the yard, in the south wall near the stage.
        for name, low, high, face in (('front', (0.02, 0, 3.4), (0.1, 2.2, 4.5), 'w'), ('back', (11.6, 0, DEEP - 0.1), (12.7, 2.2, DEEP - 0.02), 's')):
            s.box(g('panel', colour=(0.6, 0.5, 0.45)), low, high, 1.2); grow = 0.1
            s.box(oak, tuple(v - (grow if i != 1 else 0) for i, v in enumerate(low)), (high[0] + grow, high[1] + grow, high[2] + grow), 1.2, 'b' + ('e' if face == 'w' else 'n'))
        self.stand.update(front=(0.9, 0.0, 3.95, 90), back=(12.15, 0.0, DEEP - 0.9, 0), boss=(8.6, 0, 5.0), bar=(6.2, 0.0, 1.0, 0), hobbs=(9.7, 0.0, 2.9, 200))
        # Pictures and bills on the walls, and lamps over the tables and the counter.
        for k, (name, x) in enumerate((('poster1', 1.4), ('cola', 12.2), ('smokes', 13.9))): board(s, name, (x, 0.06), 2.2, (0, 1), 1.3 if name == 'poster1' else 1.9, 0.03)
        board(s, 'heron', (WIDE / 2, DEEP - 0.06), 2.75, (0, -1), 3.6, 0.04)
        shade = Material('shade', colour=(0.1, 0.25, 0.14), rough=0.4, two_sided=True); bulb = Material('bulb', colour=(1.0, 0.9, 0.7), glow=(1.0, 0.8, 0.5))
        for x, z in ((4.0, 1.9), (8.2, 1.9), (3.4, 5.2), (8.6, 5.0), (6.0, 7.2), (10.6, 7.4), (2.5, 8.6), (WIDE - 2.4, 5.4)):
            s.rod(BLACK, (x, HIGH, z), (x, 2.55, z), 0.008, 3); s.lathe(shade, [(2.4, 0.28), (2.52, 0.1), (2.56, 0.03)], 10, (x, 0, z)); s.lathe(bulb, [(2.4, 0.05), (2.46, 0.06), (2.5, 0.0)], 8, (x, 0, z)); self.lamps.append((x, 2.3, z))
        s.save('Rooms/Heron'); self.solid.save('Rooms/HeronSolid')
        return self
