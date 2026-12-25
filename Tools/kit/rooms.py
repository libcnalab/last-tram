"""Rooms one goes into. The first is the Blue Heron: a bar that is not one, behind a shop that sells nothing."""
import math, random
from . import doorways, signs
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

# --- rooms of the town one walks into from the street ------------------------------------------------------------
class Room:
    """A room of four walls with a door in its south wall: what is seen, what stops one, where lamps hang, where
    somebody stands, and what is sold where. x from 0 to `wide` (east), z from 0 to `deep` (south); the door is in the
    middle of the south wall, and whoever comes in stands before it and looks north.

    @ivar people Who is there: a figure, a name, x, z, the heading, and how they stand.
    @ivar sold What money buys there: a kind of service, x, z, and how near one has to be."""
    def __init__(self, name, wide, deep, high=3.3, paper=(0.5, 0.5, 0.46), floor='floor', panel='panel'):
        self.name, self.wide, self.deep, self.high, self.paper = name, wide, deep, high, paper
        self.s, self.solid, self.lamps, self.people, self.sold = Shape(), Shape(), [], [], []
        self.plain = Material('solid', colour=(1.0, 0.2, 0.8)); s = self.s
        wall = Material('wall' + name, 'Ground/plaster', colour=paper); low = g(panel)
        s.flat(g(floor), 0, 0, wide, deep, 0.0, 2.2); s.flat(Material('ceiling', 'Ground/plaster', colour=(0.3, 0.29, 0.26)), 0, 0, wide, deep, high, 3.0, up=False)
        self.solid.box(self.plain, (-1, -1, -1), (wide + 1, 0, deep + 1), 50.0); self.solid.box(self.plain, (-1, high, -1), (wide + 1, high + 1, deep + 1), 50.0)
        for (a, b, out) in (((0, 0), (wide, 0), (0, 1)), ((wide, 0), (wide, deep), (-1, 0)), ((wide, deep), (0, deep), (0, -1)), ((0, deep), (0, 0), (1, 0))):
            for y0, y1, m, metres in ((0, 1.1, low, 1.6), (1.1, high, wall, 2.6)): s.quad(m, (a[0], y0, a[1]), (b[0], y0, b[1]), (b[0], y1, b[1]), (a[0], y1, a[1]), metres)
            lo = (min(a[0], b[0]) - (0.3 if out[0] > 0 else 0), 0, min(a[1], b[1]) - (0.3 if out[1] > 0 else 0)); hi = (max(a[0], b[0]) + (0.3 if out[0] < 0 else 0), high, max(a[1], b[1]) + (0.3 if out[1] < 0 else 0))
            self.solid.box(self.plain, lo, hi, 50.0)
        # Where the door is one came in by (see `doorways`), and the place before it.
        m = wide / 2; w, h = doorways.ROOM; doorways.pierce(s, m - w / 2, m + w / 2, 0.0, h, deep - 0.05, deep + 0.05)
        self.door = (m, deep - 0.45); self.entry = (m, deep - 1.3)
    def box(self, material, low, high, metres=1.5, skip='', solid=True):
        self.s.box(material, low, high, metres, skip)
        if solid: self.solid.box(self.plain, low, high, 50.0)
    def lamp(self, x, z):
        shade = Material('shade', colour=(0.1, 0.25, 0.14), rough=0.4, two_sided=True); bulb = Material('bulb', colour=(1.0, 0.9, 0.7), glow=(1.0, 0.8, 0.5)); top = self.high
        self.s.rod(BLACK, (x, top, z), (x, top - 0.9, z), 0.008, 3); self.s.lathe(shade, [(top - 1.05, 0.28), (top - 0.93, 0.1), (top - 0.89, 0.03)], 10, (x, 0, z)); self.s.lathe(bulb, [(top - 1.05, 0.05), (top - 0.99, 0.06), (top - 0.95, 0.0)], 8, (x, 0, z))
        self.lamps.append((x, top - 0.45, z))      # Higher than its bulb: what stands right under a point of light is white with it.
    def save(self): self.s.save('Rooms/' + self.name); self.solid.save('Rooms/' + self.name + 'Solid'); return self

def hospital():
    """St. Bride's, as far as a patient who can walk gets: a desk with a sister behind it, a bench to wait on, and beyond a
    screen the first beds of a ward."""
    r = Room('Hospital', 13.0, 9.0, 3.4, (0.62, 0.66, 0.62), 'floor'); s = r.s; oak = g('oak'); white = Material('enamelwhite', colour=(0.56, 0.56, 0.53), rough=0.4); linen = Material('linen', colour=(0.52, 0.52, 0.49), rough=0.9)
    r.box(oak, (4.2, 0, 2.6), (8.8, 1.05, 3.2), 1.4); r.box(white, (4.1, 1.05, 2.5), (8.9, 1.1, 3.3), 1.6)                         # The desk,
    s.box(white, (5.9, 1.9, 0.04), (7.1, 3.1, 0.08), 1.0, 'n'); cross = Material('redcross', colour=(0.62, 0.04, 0.04), rough=0.4, glow=(0.4, 0.03, 0.02))
    s.box(cross, (6.36, 2.05, 0.08), (6.64, 2.95, 0.11), 1.0, 'n'); s.box(cross, (6.05, 2.36, 0.08), (6.95, 2.64, 0.11), 1.0, 'n')    # the cross on the wall behind it,
    for x in (0.5, 10.4): r.box(oak, (x, 0.4, 6.2), (x + 2.1, 0.46, 6.7), 1.0); r.box(oak, (x, 0, 6.2), (x + 0.08, 0.4, 6.7), 1.0, 'b'); r.box(oak, (x + 2.02, 0, 6.2), (x + 2.1, 0.4, 6.7), 1.0, 'b')    # benches,
    for k, x in enumerate((0.4, 3.0, 9.0, 11.2)):                                                                                   # and beds along the north wall, a screen between the ward and the desk.
        if 3.5 < x < 9.0: continue
        r.box(white, (x, 0.35, 0.3), (x + 1.0, 0.5, 2.3), 1.0); r.box(linen, (x + 0.02, 0.5, 0.32), (x + 0.98, 0.62, 2.28), 1.0, solid=False); s.box(linen, (x + 0.12, 0.62, 0.4), (x + 0.88, 0.72, 0.85), 1.0)
        for a in (x, x + 0.94):
            for b in (0.3, 2.24): s.box(white, (a, 0, b), (a + 0.06, 0.95 if b < 1 else 0.6, b + 0.06), 1.0, 'b')
    for x in (2.2, 10.6): r.box(linen, (x, 0.15, 0.3), (x + 0.04, 1.9, 2.5), 1.2)
    for x, z in ((3.0, 2.0), (6.5, 4.6), (10.0, 2.0), (6.5, 7.4)): r.lamp(x, z)
    r.people += [('Nurse', 'Sister', 6.5, 2.05, 0, 'Wait'), ('Man4', 'Patient', 1.55, 6.9, 180, 'Sad')]
    r.sold.append(('doctor', 6.5, 3.9, 2.2))
    return r.save()

def gunsmith():
    """Harlow & Son: a counter across the room, racks on the wall behind it, and what the law lets a man sell."""
    r = Room('Gunsmith', 9.0, 6.5, 3.2, (0.3, 0.34, 0.26), 'floor'); s = r.s; oak = g('oak'); steel = Material('gunsteel', colour=(0.1, 0.1, 0.11), rough=0.35, metal=0.8); stock = Material('stock', 'Ground/oak', colour=(0.7, 0.5, 0.35))
    r.box(oak, (0.6, 0, 2.2), (8.4, 1.0, 2.8), 1.4); r.box(g('panel'), (0.5, 1.0, 2.1), (8.5, 1.05, 2.9), 1.6)
    s.box(oak, (0.8, 1.2, 0.05), (8.2, 2.7, 0.12), 1.4, 'n')                                                                          # The board behind, and what hangs on it:
    for k in range(7):                                                                                                               # long guns, each on two pegs,
        x = 1.2 + k * 1.05; s.rod(steel, (x - 0.42, 2.3 - (k % 2) * 0.5, 0.2), (x + 0.2, 2.3 - (k % 2) * 0.5, 0.2), 0.018, 5); s.box(stock, (x + 0.18, 2.24 - (k % 2) * 0.5, 0.17), (x + 0.5, 2.34 - (k % 2) * 0.5, 0.23), 1.0)
    for k in range(6): x = 1.4 + k * 1.2; s.box(steel, (x, 1.4, 0.14), (x + 0.2, 1.46, 0.18), 1.0); s.box(stock, (x + 0.02, 1.3, 0.14), (x + 0.08, 1.42, 0.18), 1.0)      # and pistols below them.
    for x in (1.6, 4.5, 7.4): s.box(Material('caseglass', colour=(0.1, 0.13, 0.13), rough=0.05, alpha='BLEND', opacity=0.3, two_sided=True), (x - 0.6, 1.05, 2.2), (x + 0.6, 1.3, 2.8), 1.0, 'b')
    for k in range(5): r.box(g('panel'), (0.3, 0, 3.6 + k * 0.5), (0.9, 0.3 + (k % 3) * 0.12, 4.0 + k * 0.5), 1.0, solid=k == 0)             # Boxes of rounds by the wall.
    for x, z in ((2.5, 1.2), (6.5, 1.2), (4.5, 4.4)): r.lamp(x, z)
    r.people.append(('Man6', 'Harlow', 4.5, 1.5, 0, 'Wait'))
    r.sold += [('pistol', 1.6, 3.5, 1.3), ('shotgun', 4.5, 3.5, 1.3), ('tommy', 7.4, 3.5, 1.3)]
    return r.save()

def workshop():
    """Voss's, from the inside: a bench with a vice, drums and tyres, a chassis up on blocks, and Voss."""
    r = Room('Workshop', 12.0, 8.5, 3.8, (0.4, 0.38, 0.34), 'yard', 'brick'); s = r.s; oak = g('oak'); iron = Material('workiron', colour=(0.08, 0.08, 0.085), rough=0.5, metal=0.6); rubber = Material('rubber', colour=(0.03, 0.03, 0.032), rough=0.9)
    r.box(oak, (0.4, 0.82, 0.3), (5.2, 0.9, 1.1), 1.4)
    for x in (0.45, 5.07): r.box(oak, (x, 0, 0.35), (x + 0.08, 0.82, 1.05), 1.0, 'b')
    s.box(iron, (1.2, 0.9, 0.5), (1.5, 1.1, 0.8), 1.0); s.box(iron, (2.6, 0.9, 0.45), (3.4, 0.96, 0.9), 1.0)                                # The vice, and a plate with what was on the car last.
    for k in range(5): s.rod(iron, (0.7 + k * 0.3, 1.5, 0.06), (0.7 + k * 0.3, 2.0, 0.06), 0.015, 4)                                         # Spanners on the wall.
    # A chassis on four blocks: two rails, the axles, an engine, and no body yet.
    for x in (7.4, 8.8): r.box(iron, (x, 0.75, 2.2), (x + 0.1, 0.85, 6.2), 1.0)
    for z in (2.6, 5.7):
        s.rod(iron, (7.0, 0.7, z), (9.3, 0.7, z), 0.05, 6)
        for x in (7.0, 9.3): s.lathe(rubber, [(-0.08, 0.0), (-0.08, 0.36), (0.08, 0.36), (0.08, 0.0)], 12, (x, 0.7, z), axis='x')
    for x in (7.25, 8.95):
        for z in (3.2, 5.1): r.box(oak, (x - 0.15, 0, z - 0.15), (x + 0.15, 0.75, z + 0.15), 1.0, 'b')
    r.box(iron, (7.75, 0.85, 2.4), (8.55, 1.45, 3.5), 1.0); s.lathe(iron, [(1.45, 0.06), (1.9, 0.06)], 6, (8.15, 0, 2.7))
    for k in range(4): s.lathe(rubber, [(k * 0.17, 0.0), (k * 0.17, 0.36), (k * 0.17 + 0.16, 0.36), (k * 0.17 + 0.16, 0.0)], 12, (11.2, 0, 1.0))      # Tyres in a pile,
    r.solid.box(r.plain, (10.8, 0, 0.6), (11.6, 0.7, 1.4), 50.0)
    for x, z in ((10.6, 6.8), (11.3, 6.4), (10.5, 7.6)): s.lathe(Material('drum', colour=(0.12, 0.2, 0.16), rough=0.5, metal=0.5), [(0.0, 0.0), (0.0, 0.29), (0.88, 0.29), (0.88, 0.0)], 12, (x, 0, z)); r.solid.box(r.plain, (x - 0.3, 0, z - 0.3), (x + 0.3, 0.88, z + 0.3), 50.0)
    for x, z in ((2.8, 1.6), (8.2, 4.2), (4.0, 5.6), (10.0, 2.0)): r.lamp(x, z)
    r.people.append(('Man1', 'Voss', 5.9, 3.6, 120, 'Wait'))
    return r.save()

def make(): return {'Hospital': hospital(), 'Gunsmith': gunsmith(), 'Workshop': workshop()}
