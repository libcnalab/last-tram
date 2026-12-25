"""Port Merrow: seven blocks by six between the park hills and the harbour, with its streets, rails and the elevated railway.

East is +x, south is +z, metres. The streets lie on a grid; `LAYOUT` says what stands in each block.
"""
import json, math, random
import numpy as np
from . import docks, doorways, homes, signs, wares, windows
from .facades import BACKDOOR, BACKS, BARRED, HATCH, WINDOW, on_sheets, BAY, FLOOR, HIGH, STREET, WIDE
from .doorways import Doorway
from .shapes import Material, Shape

ROAD, WALK, KERB = 12.0, 4.0, 0.15           # The road between kerbs, the pavement on each side, and how high it is.
BLOCK_W, BLOCK_D = 28 * BAY, 20 * BAY        # Of the houses, from street to street.
STEP_X, STEP_Z = BLOCK_W + 2 * WALK + ROAD, BLOCK_D + 2 * WALK + ROAD
# The old town west of the Merrow; the river (V); the island between its two arms, with the tall houses of downtown, the
# hospital (O) and the garage (G); the East Channel (V); and what was built beyond it: homes to the north, works and
# their tenements to the south. The seven columns in the west are where the story is told: they stay as they are.
LAYOUT = ['HHPCHHR' 'V' 'DOD' 'V' 'HHPHHRH',
          'HSPPSRR' 'V' 'DDD' 'V' 'RSSRHHP',
          'RSDDSSR' 'V' 'SDS' 'V' 'SDSRRHH',
          'STDLDSY' 'V' 'DDD' 'V' 'SRWWRSR',
          'RBSSSRW' 'V' 'SGS' 'V' 'RWWWWRR',
          'WWWWWWW' 'V' 'WWW' 'V' 'WWWWWWW']
RIVERS = [i for i, kind in enumerate(LAYOUT[0]) if kind == 'V']      # The columns of blocks that are water: the Merrow, and the East Channel.
RIVER = RIVERS[0]
BRIDGES = {RIVERS[0]: {0, 2, 4}, RIVERS[1]: {1, 3, 5}}                # The streets, counted from the north, that cross each of them,
TUNNEL = (RIVERS[0], 3)                                               # and the one that goes under the Merrow: Market Street.
# Streets that were never cut through: between the crossing named and the one east of it there is a walk under trees
# and no road, so that the blocks north and south of it are one long block and a car has to go round. The town is not
# a sheet of squared paper everywhere. Only east of the Merrow: the old town is where the story is told.
GREENS = {(8, 1), (13, 2), (14, 2), (16, 1), (13, 5), (16, 4), (17, 4)}      # Not where a garage or a pump stands at the kerb.
EXITS = (1, 5, 13, 16)                       # The streets, counted from the west, that go on northwards out of the town.
PUMPS = {(5, 1): -1, (14, 2): 1}             # Blocks with petrol pumps at the kerb, on their north side or their south.
COLUMNS, ROWS = len(LAYOUT[0]), len(LAYOUT)
# How wide each column of blocks is, in bays of a house front. The old town, the waters and the island are as they
# were laid out, twenty-eight bays every one; what was built beyond the East Channel was built by whoever bought the
# land, and no two of its blocks are as wide as each other. Together they are as wide as seven of the old ones.
WIDTHS = [28] * 12 + [22, 34, 26, 30, 20, 36, 28]
assert len(WIDTHS) == COLUMNS and sum(WIDTHS) == 28 * COLUMNS
def block_w(i): return WIDTHS[i] * BAY       # Of the houses of column i, from street to street.
# The wards of the town, as its map letters them. Each has a tune of its own: Music/ward_NAME.wav.
WARDS = [('Old Town', 'oldtown'), ('Downtown', 'downtown'), ('The Harbour', 'harbour'), ('The Island', 'island'), ('Ashgrove', 'ashgrove'), ('The Works', 'works')]
def ward(i, j):
    """Which of `WARDS` the block in column i and row j belongs to; a water belongs to the bank west of it."""
    if i <= RIVERS[0]: return 2 if j >= 4 else 1 if j >= 2 else 0
    if i <= RIVERS[1]: return 3
    return 5 if j >= 3 else 4
def street_x(i): return sum(block_w(k) + 2 * WALK + ROAD for k in range(i))      # The middle of the street west of column i.
def street_z(j): return j * STEP_Z           # And of the one north of row j.
SIZE_X, SIZE_Z = street_x(COLUMNS), ROWS * STEP_Z
# Beyond the East Channel the streets are not straight. Everything there is laid out and built on a straight plan, as
# the rest of the town is, and then the whole quarter is bent at once: its houses, its kerbs, its lamps, what stops
# things and the ways cars and people take. `bend` says where a place of the plan lies in the town, `straight` the
# other way round; the game has the same two (Roads::bend, Roads::straight). At its edges nothing moves, so the
# bridges, the roads to the north and the quay meet it where they did.
BENT = (street_x(12) + 10.0, 6.0, street_x(COLUMNS) - 8.0, SIZE_Z - 6.0); SWAY = (19.0, 15.0)      # West, north, east, south; and how far a street that runs north, or east, leaves its line.
def bend(x, z):
    x, z = np.asarray(x, float), np.asarray(z, float); w, n, e, s = BENT; u, v = np.clip((x - w) / (e - w), 0, 1), np.clip((z - n) / (s - n), 0, 1)
    ease = lambda t: (lambda c: c * c * (3 - 2 * c))(np.clip(t, 0, 1))
    much = ease(u / 0.17) * ease((1 - u) / 0.17) * ease(v / 0.2) * ease((1 - v) / 0.2)
    return x + SWAY[0] * much * np.sin(2 * np.pi * v), z + SWAY[1] * much * np.sin(3 * np.pi * u)
def straight(x, z):
    px, pz = np.asarray(x, float), np.asarray(z, float)
    for _ in range(24): bx, bz = bend(px, pz); px, pz = px + (x - bx), pz + (z - bz)
    return px, pz
def is_bent(x, z, margin=0.0): return BENT[0] - margin < x < BENT[2] + margin and BENT[1] - margin < z < BENT[3] + margin
def turned(x, z):
    """By how many degrees what stands there turns with its street, to the left."""
    (ax, az), (bx, bz) = bend(x - 0.5, z), bend(x + 0.5, z); (cx, cz), (dx, dz) = bend(x, z - 0.5), bend(x, z + 0.5)
    return float(np.degrees(-math.atan2(bz - az, bx - ax) + math.atan2(dx - cx, dz - cz)) / 2)
def laid(x, z, turn=0.0):
    """Where something of the plan stands, and how it is turned."""
    if not is_bent(x, z): return x, z, turn
    bx, bz = bend(x, z); return round(float(bx), 3), round(float(bz), 3), round(turn + turned(x, z), 1)
def split(rows, axis, at):
    """Triangles, cut along the plane where this axis is `at`."""
    d = rows[:, :, axis] - at; d[np.abs(d) < 1e-4] = 0; across = (d.min(1) < 0) & (d.max(1) > 0)
    if not across.any(): return rows
    t, d = rows[across], d[across]; more = [rows[~across]]; zero = (d == 0).any(1)
    if zero.any():      # Through a corner: in two.
        a, da = t[zero], d[zero]; k = np.argmax(da == 0, 1); i = np.arange(len(a)); p, q, r = a[i, k], a[i, (k + 1) % 3], a[i, (k + 2) % 3]; dq, dr = da[i, (k + 1) % 3], da[i, (k + 2) % 3]
        m = q + (r - q) * (dq / (dq - dr))[:, None]; more += [np.stack((p, q, m), 1), np.stack((p, m, r), 1)]
    if (~zero).any():      # Through two sides: in three.
        a, da = t[~zero], d[~zero]; sign = np.sign(da); alone = np.argmax(sign != np.sign(sign.sum(1))[:, None], 1); i = np.arange(len(a)); p, q, r = a[i, alone], a[i, (alone + 1) % 3], a[i, (alone + 2) % 3]
        dp, dq, dr = da[i, alone], da[i, (alone + 1) % 3], da[i, (alone + 2) % 3]; pq = p + (q - p) * (dp / (dp - dq))[:, None]; pr = p + (r - p) * (dp / (dp - dr))[:, None]
        more += [np.stack((p, pq, pr), 1), np.stack((pq, q, r), 1), np.stack((pq, r, pr), 1)]
    return np.concatenate(more)
def bent(shape, every=9.0):
    """A shape of the plan as it lies in the town. It is cut along lines nine metres apart first, the same lines for all
    shapes: so what is long can bend, and two that met along an edge still do. What is small is left whole: over two and
    a half metres no street leaves a straight line by more than a few millimetres."""
    out = Shape(); out.shapes = shape.shapes; w, n, e, s = BENT
    for material, soups in shape.parts.items():
        rows = np.concatenate([np.hstack([p, nn, t]).reshape(-1, 3, 8) for p, nn, t in soups]); low, high = rows[:, :, :3].min(1), rows[:, :, :3].max(1)
        inside = (high[:, 0] > w) & (low[:, 0] < e) & (high[:, 2] > n) & (low[:, 2] < s); moved = rows[inside].copy()
        if len(moved):
            big = (np.ptp(moved[:, :, 0], 1) > 2.5) | (np.ptp(moved[:, :, 2], 1) > 2.5); small, moved = moved[~big], moved[big]
            for axis, a, b in ((0, w, e), (2, n, s)):
                for at in np.arange(math.ceil(a / every) * every, b, every): moved = split(moved, axis, at)
            moved = np.concatenate([small, moved])
            x, z = moved[:, :, 0].copy(), moved[:, :, 2].copy(); h = 0.05; (x0, z0), (x1, z1), (x2, z2), (x3, z3) = bend(x - h, z), bend(x + h, z), bend(x, z - h), bend(x, z + h)
            xx, zx, xz, zz = (x1 - x0) / (2 * h), (z1 - z0) / (2 * h), (x3 - x2) / (2 * h), (z3 - z2) / (2 * h); area = xx * zz - xz * zx; nx, nz = moved[:, :, 3].copy(), moved[:, :, 5].copy()
            moved[:, :, 3], moved[:, :, 5] = (zz * nx - zx * nz) / area, (-xz * nx + xx * nz) / area; long = np.linalg.norm(moved[:, :, 3:6], axis=2, keepdims=True); moved[:, :, 3:6] /= np.where(long > 0, long, 1)
            moved[:, :, 0], moved[:, :, 2] = bend(x, z)
        whole = np.concatenate([rows[~inside], moved]); out.parts[material] = [(whole[:, :, :3].reshape(-1, 3), whole[:, :, 3:6].reshape(-1, 3), whole[:, :, 6:].reshape(-1, 2))]
    return out
def bent_box(shape, material, low, high, every=9.0):
    """What stops things, bent: a box whose sides follow the street, and a lid. Its lid is flat, so only its outline is cut."""
    (x0, y0, z0), (x1, y1, z1) = low, high
    def along(a, b): return [a, *(v for v in np.arange(math.ceil(a / every) * every, b, every) if a + 0.5 < v < b - 0.5), b]
    xs, zs = along(x0, x1), along(z0, z1); ring = [(x, z1) for x in xs[:-1]] + [(x1, z) for z in zs[:0:-1]] + [(x, z0) for x in xs[:0:-1]] + [(x0, z) for z in zs[:-1]]      # Anticlockwise from above.
    ring = [tuple(float(v) for v in bend(*p)) for p in ring]; mx, mz = (float(v) for v in bend((x0 + x1) / 2, (z0 + z1) / 2))
    for (ax, az), (bx, bz) in zip(ring, ring[1:] + ring[:1]):
        shape.quad(material, (ax, y0, az), (bx, y0, bz), (bx, y1, bz), (ax, y1, az), 50.0); shape.soup(material, [(ax, y1, az), (bx, y1, bz), (mx, y1, mz)], [(0, 1, 0)] * 3, [(0, 0)] * 3)
LANE = 1.95                                  # From the middle of a street to that of a lane. One keeps right.
MAIN_X, MAIN_Z = {2, 5, 9, 13, 16}, {2, 3, 5}     # Streets of asphalt; the others have setts.
def walls(r): return street_x(r) + ROAD / 2 + WALK, street_x(r + 1) - ROAD / 2 - WALK      # The walls of a river, west and east.
RIVER_W, RIVER_E = walls(RIVER)
NORTH = -ROAD / 2 - WALK - 2                 # Where the town ends and the country begins.
def link(i, j):
    """What leads east from the crossing of street i with street j: - a street, B a bridge, T the way under the river, nothing over open water."""
    if i in RIVERS: return 'B' if j in BRIDGES[i] else 'T' if (i, j) == TUNNEL else ' '
    if (i, j) in GREENS: return ' '
    return 'T' if j == TUNNEL[1] and i in (TUNNEL[0] - 1, TUNNEL[0] + 1) else '-'
def above(i, j): return j == TUNNEL[1] and i in (TUNNEL[0], TUNNEL[0] + 1)      # A crossing that the tunnel passes under: nobody turns there into it or out of it.
def lands(west, east):
    """The stretches of land between the waters, from west to east."""
    out, at = [], west
    for r in RIVERS: w, e = walls(r); out.append((at, w)); at = e
    return out + [(at, east)]
def wet(x, margin=0.0): return any(w - margin < x < e + margin for w, e in map(walls, RIVERS))
RISE = 2.8                                   # How high a bridge stands over the street at its middle: a boat goes under it.
def hump(t): return RISE * 0.5 * (1 - math.cos(2 * math.pi * t))      # From bank to bank: level at both ends and at the top.

def ground(name, **more): return Material(name, 'Ground/' + name, **more)
_wall = {}
def wall(name):
    if name not in _wall: _wall[name] = Material(name, 'Facades/' + name)
    return _wall[name]
SIGNS = Material('signs', 'Signs')
GRAIN = {'setts': 1.9, 'tracks': 1.15}      # A stone of the street is as long as a hand and a half, not as an arm.
M = {n: ground(n, grain=GRAIN.get(n, 1.0)) for n in ('asphalt', 'setts', 'tracks', 'paving', 'slabs', 'yard', 'court', 'grass', 'gravel', 'roof', 'slate', 'tar', 'brick', 'brick2', 'stone', 'limestone', 'concrete', 'plaster', 'planks', 'steel', 'rust', 'iron', 'awning1', 'awning2', 'awning3', 'rock', 'mud', 'panel')}
RAIL = Material('rail', colour=(0.32, 0.31, 0.3), rough=0.35, metal=0.9)
BLACK = Material('blackened', colour=(0.035, 0.036, 0.04), rough=0.6, metal=0.4)
GILT = Material('gilt', colour=(0.55, 0.38, 0.14), rough=0.35, metal=0.9)
SEA = Material('sea', colour=(0.05, 0.085, 0.08), rough=0.14, shine=0.75)      # Its waves are the renderer's: see `waves` of the Model Renderer.
LAMPGLASS = Material('lampglass', colour=(0.9, 0.86, 0.74), rough=0.3, glow=(1.0, 0.78, 0.46))

class House:
    """Walls, a ledge, a roof. `x0..z1` from corner to corner; `open_` the sides that look at a street."""
    def __init__(self, s, x0, z0, x1, z1, open_, style, base, floors, side='brick', rng=None):
        self.s, self.box, self.open, self.style, self.base, self.floors, self.side, self.rng = s, (x0, z0, x1, z1), open_, style, base, floors, side, rng or random.Random(0)
        self.top = STREET + floors * FLOOR; self.pitched = False      # Whether `City.gable` puts tiles on it.
    def edges(self):
        x0, z0, x1, z1 = self.box
        return {'s': ((x0, z1), (x1, z1), (0, 1)), 'n': ((x1, z0), (x0, z0), (0, -1)), 'e': ((x1, z1), (x1, z0), (1, 0)), 'w': ((x0, z0), (x0, z1), (-1, 0))}
    def build(self, back='all'):
        s = self.s
        for name, (a, b, out) in self.edges().items():
            long = math.dist(a, b); p = lambda t, y, d=0.0: (a[0] + (b[0] - a[0]) * t + out[0] * d, y, a[1] + (b[1] - a[1]) * t + out[1] * d)
            if name in self.open:
                shift = 0 if long >= WIDE - 0.1 else (1 - long / WIDE) / 2 * 0
                u0, u1 = shift, shift + long / WIDE
                s.quad(wall(self.base), p(0, 0.0), p(1, 0.0), p(1, STREET), p(0, STREET), ((u0, 1), (u1, 1), (u1, 0), (u0, 0)))
                s.quad(wall(self.style), p(0, STREET), p(1, STREET), p(1, self.top), p(0, self.top), ((u0, 0), (u1, 0), (u1, -self.floors / 3), (u0, -self.floors / 3)))
            else:
                blind = back != 'all' and name not in back
                if blind: s.quad(M[self.side], p(0, 0), p(1, 0), p(1, self.top), p(0, self.top), 3.0)
                else:
                    self.back(name, long, p, out)
                    s.quad(wall(self.style), p(0, STREET), p(1, STREET), p(1, self.top), p(0, self.top), ((0, 0), (long / WIDE, 0), (long / WIDE, -self.floors / 3), (0, -self.floors / 3)))
        self.ledges(); self.roof()
        return self
    def back(self, name, long, p, out):
        """The ground floor towards the yard or a neighbour: bay by bay a window, a hatch, and a door where the yard is."""
        s = self.s
        if self.base.startswith('gates'): s.quad(wall(self.base), p(0, 0), p(1, 0), p(1, STREET), p(0, STREET), ((0, 1), (long / WIDE, 1), (long / WIDE, 0), (0, 0))); return
        if self.style not in BACKS: s.quad(M[self.side], p(0, 0), p(1, 0), p(1, STREET), p(0, STREET), 3.0); return
        r = random.Random(f'{self.box} {name}'); n = max(1, round(long / BAY)); yard = {'n': 's', 's': 'n', 'e': 'w', 'w': 'e'}[name] in self.open; door = r.randrange(n) if n < 3 else r.randrange(1, n - 1)
        for k in range(n):
            kind = BACKDOOR if yard and k == door else r.choice([BARRED, WINDOW, WINDOW, HATCH] if yard else [WINDOW, WINDOW, BARRED]); u0, u1, low, high = kind / 4, (kind + 1) / 4, 1.0, 0.0
            s.quad(wall('back_' + self.style), p(k / n, 0), p((k + 1) / n, 0), p((k + 1) / n, STREET), p(k / n, STREET), ((u0, low), (u1, low), (u1, high), (u0, high)))
        if not yard: return
        def block(material, t, wide, d0, d1, y0, y1, skip=''):
            a, b = np.array(p(t, y0, d0)), np.array(p(t, y1, d1)); w = np.array((abs(out[1]), 0, abs(out[0]))) * wide / 2; s.box(material, tuple(np.minimum(a, b) - w), tuple(np.maximum(a, b) + w), 2.0, skip)
        t = (door + 0.5) / n; block(M['concrete'], t, 1.5, 0.0, 0.42, KERB - 0.05, 0.2 + KERB * 0.4, 'b')
        e = 1 - 0.22 / long; s.rod(BLACK, p(e, 0.1, 0.09), p(e, self.top - 0.1, 0.09), 0.05, 5)      # From the gutter down.
        if self.style in ('white', 'green'):      # A porch, with a roof on two posts.
            block(M['planks'], t, 2.9, 0.0, 1.7, KERB - 0.05, 0.34, 'b'); block(M['planks'], t, 1.3, 1.7, 2.05, KERB - 0.05, 0.2, 'b'); q = 1.35 / long
            for side in (-q, q): block(M['plaster'], t + side, 0.11, 1.52, 1.63, 0.34, 2.72, 'tb')
            q = 1.6 / long; roof = [p(t - q, 2.68, 1.85), p(t + q, 2.68, 1.85), p(t + q, 3.3, 0.0), p(t - q, 3.3, 0.0)]; s.quad(M['roof'], *roof, 2.4); under = [np.array(v) - (0, 0.1, 0) for v in roof]; s.quad(M['planks'], under[1], under[0], under[3], under[2], 2.0); s.quad(M['plaster'], under[0], under[1], roof[1], roof[0], 2.0)
            for one, two in ((0, 3), (2, 1)): s.quad(M['plaster'], under[two], under[one], roof[one], roof[two], 2.0)
    def along(self, name, y, profile, material, metres=2.0, ends=True):
        """A ledge along one side: a profile of (out, up) from the wall."""
        a, b, out = self.edges()[name]; out3, way = np.array((out[0], 0, out[1])), np.array((b[0] - a[0], 0, b[1] - a[1])); long = np.linalg.norm(way); way = way / long
        order = 'sens'; corner = {'s': ('w', 'e'), 'n': ('e', 'w'), 'e': ('s', 'n'), 'w': ('n', 's')}[name]
        A, B = np.array((a[0], y, a[1])), np.array((b[0], y, b[1])); far = 0.0
        for (d0, h0), (d1, h1) in zip(profile, profile[1:]):
            grow = lambda d, k: d if corner[k] in self.open else 0.0
            p = [A - way * grow(d0, 0) + out3 * d0 + (0, h0, 0), B + way * grow(d0, 1) + out3 * d0 + (0, h0, 0), B + way * grow(d1, 1) + out3 * d1 + (0, h1, 0), A - way * grow(d1, 0) + out3 * d1 + (0, h1, 0)]
            run = math.hypot(d1 - d0, h1 - h0); self.s.quad(material, *p, ((0, -far / metres), (long / metres, -far / metres), (long / metres, -(far + run) / metres), (0, -(far + run) / metres))); far += run
        for k, end, away in ((0, A, -1), (1, B, 1)):
            if corner[k] in self.open: continue
            ring = [end + out3 * d + (0, h, 0) for d, h in profile] + [end + (0, profile[-1][1], 0), end + (0, profile[0][1], 0)]
            for i in range(1, len(ring) - 1):
                tri = (ring[0], ring[i], ring[i + 1]); n = way * away
                if np.dot(np.cross(tri[1] - tri[0], tri[2] - tri[0]), n) < 0: tri = (tri[0], tri[2], tri[1])
                self.s.soup(material, tri, [n] * 3, [(0, 0), (0.1, 0), (0.1, 0.1)])
    def ledges(self):
        r, top = self.rng, self.top; metal = {'stone': M['limestone'], 'tower': M['plaster'], 'cream': M['plaster'], 'white': M['plaster'], 'green': M['plaster'], 'works': M['concrete'], 'works2': M['concrete']}.get(self.style) or r.choice([M['limestone'], M['concrete'], BLACK, M['steel']])
        kind = 0 if self.style.startswith('works') else r.randrange(3)
        profile = [[(0, -0.5), (0.12, -0.5), (0.12, -0.3), (0.2, -0.25), (0.2, 0.0), (0.0, 0.0)],
                   [(0, -1.1), (0.1, -1.05), (0.1, -0.7), (0.22, -0.62), (0.3, -0.35), (0.62, -0.28), (0.68, -0.05), (0.68, 0.02), (0, 0.12)],
                   [(0, -0.9), (0.14, -0.86), (0.14, -0.5), (0.45, -0.4), (0.5, -0.12), (0.5, 0.0), (0.0, 0.1)]][kind]
        if self.pitched: kind, profile = 0, [(0, -1.02), (0.05, -1.0), (0.07, -0.62), (0.14, -0.56), (0.14, -0.4), (0.0, -0.4)]      # Below the eaves, not through them.
        for name in self.open:
            self.along(name, top, profile, metal)
            self.along(name, STREET, [(0, -0.12), (0.16, -0.08), (0.18, 0.06), (0, 0.16)], M['limestone'] if metal is BLACK else metal)
            if kind == 1:   # Brackets below it.
                a, b, out = self.edges()[name]; long = math.dist(a, b); n = max(2, round(long / 1.28))
                for i in range(n + 1):
                    t = min(max(i / n, 0.012), 0.988); x, z = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t; w = 0.09
                    lo = (min(x - w * abs(out[1]), x - w * abs(out[1]) + 0) if out[1] else min(x, x + out[0] * 0.42), top - 0.98, min(z - w * abs(out[0]), z) if out[0] else min(z, z + out[1] * 0.42))
                    hi = (x + w if out[1] else max(x, x + out[0] * 0.42), top - 0.32, z + w if out[0] else max(z, z + out[1] * 0.42))
                    self.s.box(metal, lo, hi, 2.0, 't')
    def roof(self):
        # Under tiles there is no parapet and no hut over the stairs. The dice are thrown all the same: what stands round the house comes of them.
        s, r = Shape() if self.pitched else self.s, self.rng; x0, z0, x1, z1 = self.box; top = self.top; wide = r.uniform(0.5, 1.0); y = top - 0.05
        s.flat(M['tar'], x0, z0, x1, z1, y, 5.0)
        t = 0.28; up = top + wide
        for box in (((x0, y, z0), (x1, up, z0 + t)), ((x0, y, z1 - t), (x1, up, z1)), ((x0, y, z0 + t), (x0 + t, up, z1 - t)), ((x1 - t, y, z0 + t), (x1, up, z1 - t))): s.box(M[self.side], *box, 3.0, 'b')
        w, d = x1 - x0, z1 - z0
        for _ in range(r.randint(1, 3)):          # Chimneys.
            x, z = r.uniform(x0 + 0.6, x1 - 1.4), r.choice([z0 + 0.3, z1 - 1.0]); h = up + r.uniform(0.6, 1.5); s.box(M['brick2'], (x, y, z), (x + 0.8, h, z + 0.6), 2.0, 'b'); s.box(M['concrete'], (x - 0.06, h, z - 0.06), (x + 0.86, h + 0.12, z + 0.66), 2.0)
        if w > 9 and d > 9:                       # The top of the stairs.
            x, z = x0 + w * r.uniform(0.3, 0.6), z0 + d * r.uniform(0.35, 0.55); s.box(M[self.side], (x, y, z), (x + 2.6, y + 2.5, z + 3.2), 3.0, 'bt'); s.box(M['tar'], (x - 0.15, y + 2.5, z - 0.15), (x + 2.75, y + 2.65, z + 3.35), 4.0, 'b')
            s.box(M['panel'], (x + 0.8, y, z + 3.2), (x + 1.7, y + 2.0, z + 3.24), 2.0, 'bn')
        if self.floors >= 4 and w > 9 and r.random() < 0.55: water_tank(s, x0 + w * r.choice([0.22, 0.78]), y, z0 + d * 0.3)

def water_tank(s, x, y, z):
    """Every city of those years had them on its roofs."""
    for dx in (-1, 1):
        for dz in (-1, 1): s.rod(BLACK, (x + dx, y, z + dz), (x + dx * 0.9, y + 3.0, z + dz * 0.9), 0.07, 4)
        s.rod(BLACK, (x + dx, y + 0.2, z - 1), (x + dx * 0.9, y + 2.8, z + 0.9), 0.03, 4); s.rod(BLACK, (x - 1, y + 0.2, z + dx), (x + 0.9, y + 2.8, z + dx * 0.9), 0.03, 4)
    s.box(M['planks'], (x - 1.3, y + 3.0, z - 1.3), (x + 1.3, y + 3.12, z + 1.3)); s.lathe(M['planks'], [(3.12, 1.45), (5.7, 1.35)], 14, (x, y, z), 1.8)
    for h in (3.4, 4.1, 4.8, 5.4): s.lathe(BLACK, [(h, 1.47), (h + 0.06, 1.47)], 14, (x, y, z))
    s.lathe(M['tar'], [(5.62, 1.62), (6.7, 0.0)], 14, (x, y, z), 2.0)

def board(s, name, middle, y, out, width, thick=0.12, both=False):
    """A sign flat on a wall whose outside is `out`; its middle at the wall."""
    high = width / signs.shape(name); ox, oz = out; tx, tz = oz, -ox     # To the right, seen from before it.
    if ox: tx, tz = 0, -ox
    if oz: tx, tz = oz, 0
    c = np.array((middle[0], y, middle[1])); t, o = np.array((tx, 0, tz)) * width / 2, np.array((ox, 0, oz)); up = np.array((0, high / 2, 0))
    f = c + o * thick; s.quad(SIGNS, f - t - up, f + t - up, f + t + up, f - t + up, signs.uv(name))
    lo, hi = np.minimum(c - t - up, f + t + up), np.maximum(c - t - up, f + t + up); s.box(BLACK, tuple(lo), tuple(hi - o * 0.004 * (1 if (o > 0).any() else 0) + np.minimum(o, 0) * 0 + (o < 0) * 0.0), 1.0, {(0, 1): 's', (0, -1): 'n', (1, 0): 'e', (-1, 0): 'w'}[out])
def blade(s, name, at, y, out, height, away=0.35):
    """A tall sign that stands out from a wall and is read from both sides."""
    w = height * signs.shape(name); o = np.array((out[0], 0, out[1]), float); a = np.array((at[0], y, at[1])) + o * away; b = a + o * w; side = np.array((out[1], 0, out[0]), float); side = np.abs(side) * 0.11; up = np.array((0, height, 0))
    for k in (1, -1):
        p, q = (a + side * k, b + side * k); n = side * k
        if np.dot(np.cross(q - p, up), n) < 0: p, q = q, p
        s.quad(SIGNS, p, q, q + up, p + up, signs.uv(name))
    lo, hi = np.minimum(a, b) - side, np.maximum(a, b) + side + up; skip = 'ew' if out[1] else 'ns'
    s.box(BLACK, tuple(lo), tuple(hi), 1.0, skip)
    for h in (0.15, 0.85): s.rod(BLACK, a - o * away + up * h, a + up * h, 0.035, 4)

def awning(s, cloth, a, b, out, y=3.5, reach=1.5, drop=0.75):
    a, b, o = np.array((a[0], 0, a[1])), np.array((b[0], 0, b[1])), np.array((out[0], 0, out[1])); w = np.linalg.norm(b - a); n = max(1, round(w / 1.6))
    top, low = np.array((0, y, 0)), np.array((0, y - drop, 0)); f = o * reach; hem = np.array((0, -0.22, 0))
    p = [a + f + low, b + f + low, b + top, a + top]; uv = ((0, 1), (n, 1), (n, 0), (0, 0))
    s.quad(cloth, *p, uv); s.quad(cloth, p[1], p[0], p[3], p[2], (uv[1], uv[0], uv[3], uv[2]))
    # What hangs down in front is cut round, a tongue to every stripe.
    tongues = n * 8; along = (p[1] - p[0]) / tongues; ahead = o
    for k in range(tongues):
        left = p[0] + along * k; cut = [(0.0, 0.0), (0.0, 0.62), (0.22, 0.92), (0.5, 1.0), (0.78, 0.92), (1.0, 0.62), (1.0, 0.0)]
        at = [left + along * u + hem * v for u, v in cut]; pic = [((k + u) / 8, 0.86 + 0.13 * v) for u, v in cut]
        for i in range(1, 6):
            tri, tex = [at[0], at[i], at[i + 1]], [pic[0], pic[i], pic[i + 1]]
            if np.dot(np.cross(tri[1] - tri[0], tri[2] - tri[0]), ahead) < 0: tri, tex = tri[::-1], tex[::-1]
            s.soup(cloth, tri, [ahead] * 3, tex); s.soup(cloth, tri[::-1], [-ahead] * 3, tex[::-1])
    # The arms that hold it out.
    for e in (a, b): s.rod(BLACK, e + f + low + (0, 0.01, 0), e + low * 1.0, 0.018, 4)
    for e, sign in ((a, -1), (b, 1)):
        t = (e + f + low, e + top, e + low * 1.0); d = (b - a) / w * sign
        for tri, nn in ((t, d), (t[::-1], -d)):
            if np.dot(np.cross(tri[1] - tri[0], tri[2] - tri[0]), nn) < 0: tri = tri[::-1]
            s.soup(cloth, tri, [nn] * 3, [(0, 1), (0, 0), (0.5, 0.5)])

def fire_escape(s, x, z, out, floors, wide=3.2):
    """Iron landings and ladders on the front of a tenement. `x, z` its middle, on the wall."""
    ox, oz = out; t, o = np.array((abs(oz), 0, abs(ox)), float), np.array((ox, 0, oz), float); c = np.array((x, 0, z)); deep = 1.15
    for f in range(floors):
        y = STREET + f * FLOOR + 0.34; base = c + (0, y, 0)
        lo, hi = np.minimum(base - t * wide / 2, base - t * wide / 2 + o * deep), np.maximum(base + t * wide / 2, base + t * wide / 2 + o * deep); s.box(BLACK, tuple(lo - (0, 0.05, 0)), tuple(hi), 1.0)
        for h in (0.5, 0.95):
            for p, q in ((base - t * wide / 2, base - t * wide / 2 + o * deep), (base - t * wide / 2 + o * deep, base + t * wide / 2 + o * deep), (base + t * wide / 2 + o * deep, base + t * wide / 2)): s.rod(BLACK, p + (0, h, 0), q + (0, h, 0), 0.018, 3)
        for k in range(9):
            p = base - t * wide / 2 + t * wide * k / 8 + o * deep; s.rod(BLACK, p, p + (0, 0.95, 0), 0.012, 3)
        if f + 1 < floors:
            e = 1 if f % 2 else -1
            for d in (0.35, 0.8): s.rod(BLACK, base + t * e * wide * 0.42 + o * d, base - t * e * wide * 0.18 + o * d + (0, FLOOR, 0), 0.03, 4)
            for k in range(1, 11):
                m = base + t * e * wide * (0.42 - 0.6 * k / 11) + (0, FLOOR * k / 11, 0); s.rod(BLACK, m + o * 0.35, m + o * 0.8, 0.018, 3)
    y = STREET + 0.34
    for d in (-0.2, 0.2): s.rod(BLACK, c + t * (wide * 0.3 + d) + o * (deep + 0.03) + (0, y - 1.7, 0), c + t * (wide * 0.3 + d) + o * (deep + 0.03) + (0, y + 0.9, 0), 0.02, 4)
    for k in range(8): s.rod(BLACK, c + t * (wide * 0.3 - 0.2) + o * (deep + 0.03) + (0, y - 1.6 + k * 0.3, 0), c + t * (wide * 0.3 + 0.2) + o * (deep + 0.03) + (0, y - 1.6 + k * 0.3, 0), 0.014, 3)

SHOP_SIGNS = ['bakery', 'tailor', 'drugs', 'books', 'grocer', 'hats', 'shoes', 'barber', 'pawn', 'butcher', 'radio', 'flowers', 'cigars', 'furniture', 'diner']
STYLES = {'R': ['red', 'brown', 'dark', 'red', 'yellow'], 'S': ['red', 'yellow', 'cream', 'brown', 'dark'], 'D': ['stone', 'tower', 'stone', 'cream'], 'H': ['white', 'green', 'cream', 'red'], 'W': ['works', 'works2']}
SIDES = {'red': 'brick', 'brown': 'brick2', 'dark': 'brick', 'yellow': 'brick2', 'cream': 'plaster', 'stone': 'stone', 'tower': 'plaster', 'white': 'plaster', 'green': 'plaster', 'works': 'brick', 'works2': 'brick2'}

class City:
    def __init__(self):
        self.places = {}      # Of those models that do not lie about the middle of the world.
        self.models, self.colliders, self.props, self.lamps, self.marks, self.signals = [], [], [], [], {}, []
        self.flocks = []      # Where pigeons are: x, y, z, and how far round it.
        self.held, self.joined = [], {}      # Models that `settle` saves: see `finish`.
        self.tunnel_lamps = []   # Lamps that burn by day too: where each hangs.
        self.doors = []          # Rooms one walks into: a `Doorway` for each, where its door is in the street.
        self.services = []  # Where money buys something: what, where, and how near one has to be.
        self.hides = []     # Houses as boxes one cannot see through: see `hiding`.
        self.slabs = []     # What stops things and is no box: triangles, three corners each, solid from the side they go round anticlockwise.
        self.sign = 0
    def origin(self, i, j): return street_x(i) + ROAD / 2 + WALK, j * STEP_Z + ROAD / 2 + WALK
    def solid(self, low, high): self.colliders.append(([round((a + b) / 2, 3) for a, b in zip(low, high)], [round(b - a, 3) for a, b in zip(low, high)]))
    def hiding(self):
        """The houses as what hides things: a hand within their walls, so that a sign on a wall is not taken for hidden by it; but where two
        stand side by side both reach to where they meet, or one would see through between them. @return Lower and upper corners."""
        for x0, z0, x1, z1, top in self.hides:
            inset = 0.3 if is_bent((x0 + x1) / 2, (z0 + z1) / 2) else 0.15
            def joined(at, axis, a, b):      # Whether other houses stand all along this side.
                spans = sorted((o[1 - axis], o[3 - axis]) for o in self.hides if min(abs(o[axis] - at), abs(o[axis + 2] - at)) < 0.02 and o != (x0, z0, x1, z1, top)); reach = a
                for low, high in spans: reach = max(reach, high) if low < reach + 0.02 else reach
                return reach > b - 0.02
            w, e, n, s = (0.0 if joined(at, axis, a, b) else inset for at, axis, a, b in ((x0, 0, z0, z1), (x1, 0, z0, z1), (z0, 1, x0, x1), (z1, 1, x0, x1)))
            low, high = (x0 + w, -0.6, z0 + n), (x1 - e, top - 0.15, z1 - s); door = next((d for d in self.doors if low[0] < d.x < high[0] and abs((z1 if d.out > 0 else z0) - d.z) < 0.3), None)
            if door is None: yield low, high; continue
            # One sees into a house by its door: round the passage behind it stand four boxes in place of one.
            a, b, c = door.x - door.wide / 2 - 0.1, door.x + door.wide / 2 + 0.1, door.z - door.out * (doorways.DEEP + 0.1)
            yield low, (a, high[1], high[2])
            yield (b, low[1], low[2]), high
            yield (a, door.high + 0.1, low[2]), (b, high[1], high[2])
            yield ((a, low[1], low[2]), (b, door.high + 0.1, c)) if door.out > 0 else ((a, low[1], c), (b, door.high + 0.1, high[2]))
    def slab(self, a, b, c, d, both=False):
        """Four corners of something flat that stops things: a deck one stands on, a railing one cannot walk through."""
        a, b, c, d = (tuple(round(float(v), 3) for v in p) for p in (a, b, c, d)); self.slabs += [(a, b, c), (a, c, d)]
        if both: self.slabs += [(a, c, b), (a, d, c)]
    def service(self, kind, x, z, reach=5.0): self.services.append((kind, round(x, 2), round(z, 2), reach))
    def prop(self, kind, x, z, turn=0, y=KERB): self.props.append((kind, round(x, 3), round(y, 3), round(z, 3), round(turn, 1)))
    def finish(self, shape, name):
        """A model of the town. The pieces of road and of pavement become one model each, and the blocks wait for
        `settle`: every material of every model is a draw of its own in every frame it is in sight."""
        shape = on_sheets(shape, name.startswith(('Block', 'Edge', 'Skyline', 'El', 'Station', 'TramWires')))
        for kind in ('Street', 'Walk'):
            if name.startswith(kind) and name != kind + 's': self.joined.setdefault(kind + 's', Shape()).add(shape); return
        if name.startswith(('Block', 'Edge')): self.held.append((shape, name)); return
        self.keep(shape, name)
    def keep(self, shape, name):
        if not name.startswith(('RiverWater', 'Skyline')) and name not in ('Land', 'Sea', 'River', 'Quay', 'TramTrack', 'TramWires', 'Tunnel'): shape = bent(shape)
        if not name.startswith('Solid'): shape.finer()
        shape.save('City/' + name); self.models.append(name)
    def pools(self):
        """The light each street lamp throws on the ground, as a picture laid under it: all of them one mesh, one draw.

        The renderer gives a mesh the one or two lamps nearest the eye, and the pavement of the whole town is one mesh:
        without these the ground under every other lamp down the street would be dark. Where a pool reaches over the
        kerb it goes down with it."""
        from PIL import Image
        n = 128; y, x = np.mgrid[0:n, 0:n]; far = np.hypot(x - n / 2 + 0.5, y - n / 2 + 0.5) / (n / 2); fall = np.clip(1 - far, 0, 1) ** 1.6
        rgba = np.zeros((n, n, 4)); rgba[..., :3] = (1.0, 0.72, 0.4); rgba[..., 3] = fall * 0.62
        from .pictures import store
        store('Sprites3D/pool.png', rgba, wrapMode='Clamp')
        light = Material('pool', 'Sprites3D/pool', colour=(0.0, 0.0, 0.0), rough=1.0, glow=(0.52, 0.32, 0.135), alpha='BLEND', ext='.png'); s = Shape(); half, reach = ROAD / 2, 6.8
        cuts_x = [e for i in range(COLUMNS + 1) for e in (street_x(i) - half, street_x(i) + half)]; cuts_z = [e for j in range(ROWS + 1) for e in (street_z(j) - half, street_z(j) + half)]
        for lx, lz in self.lamps:
            if wet(lx, 1.0): continue      # On a bridge the ground is not where these think it is.
            xs = [lx - reach] + [e for e in cuts_x if lx - reach < e < lx + reach] + [lx + reach]; zs = [lz - reach] + [e for e in cuts_z if lz - reach < e < lz + reach] + [lz + reach]
            for a, b in zip(xs, xs[1:]):
                for c, d in zip(zs, zs[1:]):
                    mx, mz = (a + b) / 2, (c + d) / 2; road = min(abs(mx - street_x(i)) for i in range(COLUMNS + 1)) < half or min(abs(mz - street_z(j)) for j in range(ROWS + 1)) < half; h = 0.025 if road else KERB + 0.025
                    if any(street_x(gi) + half < mx < street_x(gi + 1) - half and abs(mz - street_z(gj)) < half for gi, gj in GREENS): h = KERB + 0.045      # A walk under trees is as high as the pavement, and its grass a little higher.
                    uv = lambda px, pz: ((px - lx) / (2 * reach) + 0.5, (pz - lz) / (2 * reach) + 0.5)
                    s.quad(light, (a, h, d), (b, h, d), (b, h, c), (a, h, c), (uv(a, d), uv(b, d), uv(b, c), uv(a, c)), (0, 1, 0))
        bent(s).save('City/Pools')
    def settle(self):
        """Saves what `finish` held back. A block is some twenty materials and most of them a few triangles: an awning,
        a sign, a strip of slate. Of each such material the whole town has less than one house has of brick, so all
        of it is one mesh, `Details`, drawn whole: forty draws for the town where every block in sight had fifteen."""
        key = lambda m: (m.name, m.maps, tuple(m.colour), m.rough, m.metal, tuple(m.glow) if m.glow else None, m.alpha, m.two_sided, m.opacity)
        total = {}
        for shape, _ in self.held:
            for material, soups in shape.parts.items(): total[key(material)] = total.get(key(material), 0) + sum(len(p[0]) for p in soups) // 3
        details, one = Shape(), {}
        for shape, name in self.held:
            for material in list(shape.parts):
                if total[key(material)] > 10000 or material.alpha: continue
                details.parts.setdefault(one.setdefault(key(material), material), []).extend(shape.parts.pop(material))
            if shape.parts: self.keep(shape, name)
        self.held = []
        for name, shape in [('Details', details), *self.joined.items()]: self.keep(shape, name)
        self.joined = {}

    # --- houses -----------------------------------------------------------------------------------
    def next_sign(self): self.sign += 1; return SHOP_SIGNS[(self.sign * 7) % len(SHOP_SIGNS)]
    def house(self, s, kind, x0, z0, x1, z1, open_, rng, floors=None, style=None, base=None, back='all', trade=None, put_out=True):
        """@param trade What the shops in it sell, where whoever asks hangs the sign."""
        style = style or rng.choice(STYLES[kind])
        floors = floors or {'R': rng.randint(3, 4), 'S': rng.randint(2, 4), 'D': rng.randint(5, 9), 'H': 1, 'W': rng.randint(1, 2)}[kind]
        base = base or ({'R': 'homes', 'H': 'homes'}.get(kind) and {'red': 'homes1', 'brown': 'homes2', 'cream': 'homes3', 'dark': 'homes4', 'yellow': 'homes2', 'white': 'homes3', 'green': 'homes3'}[style]) or (f'gates{1 if style == "works" else 2}' if kind == 'W' else f'shops{rng.randint(1, 4)}')
        if kind == 'S' and rng.random() < 0.15 and style in ('red', 'brown', 'dark'): base = {'red': 'homes1', 'brown': 'homes2', 'dark': 'homes4'}[style]
        h = House(s, x0, z0, x1, z1, open_, style, base, floors, SIDES[style], rng); h.pitched = kind == 'H'; h.build(back)
        self.solid((x0, -1, z0), (x1, h.top + 1, z1)); self.hides.append((x0, z0, x1, z1, h.top))
        for name in open_:
            a, b, out = h.edges()[name]; long = math.dist(a, b); way = ((b[0] - a[0]) / long, (b[1] - a[1]) / long); at = lambda d: (a[0] + way[0] * d, a[1] + way[1] * d)
            if base.startswith('shops'):
                for k in range(int(long / (2 * BAY) + 0.01)):
                    m = at((k + 0.5) * 2 * BAY); o = (m[0] + out[0] * 0.02, m[1] + out[1] * 0.02)
                    sells = trade or SHOP_SIGNS[(self.sign * 7 + 5 * k + 3) % len(SHOP_SIGNS)]
                    if rng.random() < 0.85 and not trade: sells = self.next_sign(); board(s, sells, o, STREET - 0.745, out, 4.35, 0.1)
                    windows.hang(s, sells, at, out, k, long)
                    if put_out: wares.before(self, sells, at, out, k, random.Random(f'{x0} {z0} {name} {k}').random())
                    if rng.random() < 0.4: left = 0.4 if k % 2 == 0 else 1.6; awning(s, M[rng.choice(['awning1', 'awning2', 'awning3'])], at(k * 2 * BAY + left), at(k * 2 * BAY + left + 3.15), out, 3.24)
                if long / (2 * BAY) % 1 > 0.2: windows.hang(s, trade or SHOP_SIGNS[(self.sign * 7 + 2) % len(SHOP_SIGNS)], at, out, int(long / (2 * BAY)), long)      # Half a shop, cut by the corner.
                if rng.random() < 0.35 and floors > 2: q = at(rng.choice([0.4, long - 0.4])); blade(s, rng.choice(['rooms', 'eat', 'hotel']), q, STREET + 0.9, out, 4.6)
            if kind == 'R' and long > 9 and rng.random() < 0.6: m = at(round(long / BAY / 2) * BAY); fire_escape(s, *m, out, floors)
            if base.startswith('homes'):       # A stoop before each door.
                for k in range(int(long / WIDE + 0.3)):
                    if (k * 4 + 1.5) * BAY + 1 > long: continue
                    m = at((k * 4 + 1.5) * BAY); w = 0.95
                    for step in range(2):
                        reach = 0.75 - step * 0.35; lo = (m[0] - w * abs(out[1]) + min(0, out[0] * reach), KERB - 0.05, m[1] - w * abs(out[0]) + min(0, out[1] * reach)); hi = (m[0] + w * abs(out[1]) + max(0, out[0] * reach), KERB + 0.09 * (step + 1), m[1] + w * abs(out[0]) + max(0, out[1] * reach)); s.box(M['limestone'], lo, hi, 1.6, 'b')
                    if long > 4 * BAY - 0.1 or k > 0: homes.rail(s, BLACK, at, out, (k * 4 + 1.5) * BAY)
                    homes.before(self, at, out, (k * 4 + 1.5) * BAY, long, random.Random(f'{x0} {z0} {name} {k} home').random())
        blind = [n for n in 'nsew' if n not in open_]
        if floors >= 3 and blind and rng.random() < 0.4:
            name = rng.choice(blind); a, b, out = h.edges()[name]; long = math.dist(a, b)
            if long > 7: board(s, rng.choice(['soap', 'coal', 'cola', 'smokes']), ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2), h.top - 3.1, out, 6.2, 0.05)
        return h

    def rim(self, s, i, j, kind, rng, skip=()):
        """Houses round a block, with a yard in the middle. @param skip Places along the south side, in bays, that stay empty."""
        x, z = self.origin(i, j); deep = 5 * BAY; X, Z = x + block_w(i), z + BLOCK_D
        def split(total):
            left, parts = total, []
            while left > 0:
                n = rng.choice([4, 4, 5, 6]) if kind != 'D' else rng.choice([6, 8])
                n = left if left - n < 4 else n; parts.append(n); left -= n
            return parts
        for side, z0, z1 in (('n', z, z + deep), ('s', Z - deep, Z)):
            at = 0; parts = split(WIDTHS[i])
            for k, n in enumerate(parts):
                a, b = x + at * BAY, x + (at + n) * BAY; at += n
                if side == 's' and any(a < x + e * BAY - 0.1 and b > x + f * BAY + 0.1 for f, e in skip): continue
                self.house(s, kind, a, z0, b, z1, side + ('w' if k == 0 else '') + ('e' if k == len(parts) - 1 else ''), rng)
        for side, x0, x1 in (('w', x, x + deep), ('e', X - deep, X)):
            at, room = 0, 10; gap = rng.random() < 0.7       # A lane into the yard.
            for n in ([4, 5] if gap else [5, 5]):
                self.house(s, kind, x0, z + deep + at * BAY, x1, z + deep + (at + n) * BAY, side, rng); at += n + (1 if gap else 0)
        self.yard(s, x, z, rng, wide=block_w(i))
    def yard(self, s, x, z, rng, stuff=True, wide=BLOCK_W):
        s.flat(M['court'], x, z, x + wide, z + BLOCK_D, KERB, 6.0)
        if stuff:
            for _ in range(7):
                a, b = x + rng.uniform(15, wide - 15), z + rng.uniform(14.5, BLOCK_D - 14.5); self.prop(rng.choice(['crate', 'barrel', 'bin', 'crate2', 'barrels']), a, b, rng.uniform(0, 360))
            self.backyard(s, x + 5 * BAY, z + 5 * BAY, x + wide - 5 * BAY, z + BLOCK_D - 5 * BAY, random.Random(f'yard {x} {z}'))
    def backyard(self, s, x0, z0, x1, z1, rng):
        """Fences from the back walls some way into the yard, sheds against the walls, and washing on lines from a tall pole."""
        m, n = (z0 + z1) / 2, max(2, int((x1 - x0) / 11)); wide = (x1 - x0) / n
        def upright(a, b, high):      # Planks between posts.
            lo, hi = (min(a[0], b[0]) - 0.03, KERB, min(a[1], b[1]) - 0.03), (max(a[0], b[0]) + 0.03, KERB + high, max(a[1], b[1]) + 0.03); s.box(M['planks'], lo, hi, 1.9, 'b'); self.solid(lo, hi)
            for k in range(int(math.dist(a, b) / 2.2) + 1): t = min(k * 2.2 / math.dist(a, b), 1.0); x, z = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t; s.box(M['planks'], (x - 0.07, KERB, z - 0.07), (x + 0.07, KERB + high + 0.12, z + 0.07), 1.0, 'b')
        for back, way in ((z0, 1), (z1, -1)):
            for k in range(1, n):
                if rng.random() < 0.75: x = x0 + k * wide + rng.uniform(-1.5, 1.5); upright((x, back + way * 0.05), (x, back + way * rng.uniform(4.0, 6.5)), rng.uniform(1.6, 2.0))
            for k in range(n):
                if rng.random() < 0.55: self.shed(s, x0 + (k + rng.choice((0.25, 0.7))) * wide, back, way, rng)
        if z1 - z0 > 25.5 and z1 - z0 < 25.7:      # The lines are as long as from the pole to the walls.
            for k in range(1 if x1 - x0 < 34 else 2): self.prop(rng.choice(['washing', 'washing2']), x0 + (x1 - x0) * ((0.5,) if x1 - x0 < 34 else (0.27, 0.73))[k] + rng.uniform(-1, 1), m, 0)

    def shed(self, s, x, back, way, rng):
        """For tools, and for what else nobody throws away. @param back The wall it stands before. @param way Which way its door looks: 1 south, -1 north."""
        w, d, h = rng.uniform(2.0, 2.8), rng.uniform(1.6, 2.1), 2.15; near, far = back + way * 0.9, back + way * (0.9 + d); lo, hi = min(near, far), max(near, far)
        s.box(M['planks'], (x - w / 2, KERB, lo), (x + w / 2, KERB + h, hi), 1.9, 'tb'); s.box(M['panel'], (x - 0.4, KERB, far - 0.03 if way > 0 else far - 0.02), (x + 0.4, KERB + 1.85, far + 0.02 if way > 0 else far + 0.03), 1.4, 'b')
        up, down = KERB + h + 0.5, KERB + h - 0.02; roof = [(x - w / 2 - 0.15, down, far + way * 0.25), (x + w / 2 + 0.15, down, far + way * 0.25), (x + w / 2 + 0.15, up, near - way * 0.15), (x - w / 2 - 0.15, up, near - way * 0.15)]; roof = roof if way > 0 else [roof[1], roof[0], roof[3], roof[2]]
        s.quad(M['iron'], *roof, 1.6); s.quad(M['iron'], roof[1], roof[0], roof[3], roof[2], 1.6)
        for side in (-1, 1):      # What closes it between the wall and the slope of its roof.
            e = x + side * w / 2; tri = [(e, KERB + h, near), (e, KERB + h, far), (e, up, near)]; tri = tri if side * way < 0 else tri[::-1]; s.soup(M['planks'], tri, [(side, 0, 0)] * 3, [(q[2] / 1.9, -q[1] / 1.9) for q in tri])
        e = [(x - w / 2, KERB + h, near), (x + w / 2, KERB + h, near), (x + w / 2, up, near), (x - w / 2, up, near)]; s.quad(M['planks'], *(e if way < 0 else [e[1], e[0], e[3], e[2]]), 1.9)
        self.solid((x - w / 2, KERB, lo), (x + w / 2, KERB + h + 0.3, hi))
    def gardens(self, s, x0, z0, x1, z1, plots, rng):
        """Behind houses that stand alone: a fence between neighbours, beds of cabbages, a shed, washing. @param plots Where one garden ends and the next begins."""
        m = (z0 + z1) / 2; soil, green = M['mud'], Material('cabbage', colour=(0.075, 0.15, 0.05), rough=0.8)
        def pickets(a, b):
            n = max(2, round(math.dist(a, b) / 0.34)); d = np.subtract(b, a) / n
            for y in (0.3, 0.78): s.rod(M['planks'], (a[0], KERB + y, a[1]), (b[0], KERB + y, b[1]), 0.03, 4)
            for k in range(n + 1): x, z = np.add(a, d * k); post = k % 7 == 0; w = 0.05 if post else 0.022; s.box(M['planks'], (x - w, KERB, z - w), (x + w, KERB + (1.12 if post else 0.98), z + w), 1.0, 'b')
            self.solid((min(a[0], b[0]) - 0.05, KERB, min(a[1], b[1]) - 0.05), (max(a[0], b[0]) + 0.05, KERB + 1.0, max(a[1], b[1]) + 0.05))
        gate = rng.uniform(0.25, 0.7); edges = [x0, *plots, x1]
        for a, b in zip(edges, edges[1:]): g = a + (b - a) * gate; pickets((a, m), (g, m)); pickets((g + 1.3, m), (b, m))
        for x in plots:
            for wall_, way in ((z0, 1), (z1, -1)): pickets((x, wall_ + way * 0.4), (x, m - way * 0.02))
        for a, b in zip(edges, edges[1:]):
            for wall_, way in ((z0, 1), (z1, -1)):
                left = rng.random() < 0.5
                if rng.random() < 0.6 and b - a > 9: self.shed(s, a + 1.9 if left else b - 1.9, m, -way, rng)
                if rng.random() < 0.75 and b - a > 8:
                    w = min(4.2, (b - a) * 0.4); bx = (b - 0.8 - w) if left else a + 0.8; bz = wall_ + way * rng.uniform(4.5, 5.5); lo, hi = min(bz, bz + way * 3.0), max(bz, bz + way * 3.0); s.box(soil, (bx, KERB, lo), (bx + w, KERB + 0.09, hi), 1.4, 'b')
                    for row in range(4):
                        for k in range(int(w / 0.55)):
                            if rng.random() < 0.88: r = rng.uniform(0.12, 0.19); s.lathe(green, [(0.0, r * 0.5), (r * 0.7, r), (r * 1.3, r * 0.6), (r * 1.4, 0.0)], 6, (bx + 0.3 + k * 0.55, KERB + 0.08, lo + 0.38 + row * 0.74))
    def block(self, i, j):
        kind, rng = LAYOUT[j][i], random.Random(i * 31 + j * 977 + 5); s = Shape(); x, z = self.origin(i, j); X, Z = x + block_w(i), z + BLOCK_D
        if kind in 'RSD': self.rim(s, i, j, kind, rng)
        elif kind == 'H':        # Houses that stand alone, with a garden each.
            s.flat(M['grass'], x, z, X, Z, KERB, 5.0)
            for row, (z0, side) in enumerate(((z + 5, 'n'), (Z - 5 - 4 * BAY, 's'))):
                wide = 4 * BAY; count = max(2, int((X - x - 7.0 - wide) // 17.0) + 1); pitch = (X - x - 7.0 - wide) / (count - 1)      # As many as the block is wide enough for, evenly along it.
                for k in range(count):
                    x0 = x + 3.5 + k * pitch; style = rng.choice(STYLES['H'][:3]); w = 4 * BAY; h = self.house(s, 'H', x0, z0, x0 + w, z0 + 4 * BAY, side, rng, rng.choice([1, 1, 2]), style, back='nsew')
                    self.gable(s, h); d = 1.5 * BAY + x0 if side == 's' else x0 + w - 1.5 * BAY; e = Z if side == 's' else z
                    s.flat(M['slabs'], d - 0.8, min(z0 + (4 * BAY if side == 's' else 0), e), d + 0.8, max(z0 + (4 * BAY if side == 's' else 0), e), KERB + 0.02, 2.0)
                    for _ in range(2): self.prop(rng.choice(['tree', 'tree2', 'bush']), x0 + w + rng.uniform(2, 5), z0 + rng.uniform(0, 10), rng.uniform(0, 360))
            for zz in (z + 0.4, Z - 0.4): self.fence(s, x + 0.3, zz, X - 0.3, zz)
            self.gardens(s, x + 1.0, z + 5 + 4 * BAY, X - 1.0, Z - 5 - 4 * BAY, [x + 3.5 + wide + (k + 0.5) * pitch - wide / 2 for k in range(count - 1)], random.Random(f'garden {i} {j}'))
        elif kind == 'W':
            first, second = round(WIDTHS[i] * 11 / 28), round(WIDTHS[i] * 8 / 28)      # Three sheds side by side, as wide between them as the block.
            rows = [(x, first), (x + first * BAY + 1.6, second), (x + (first + second) * BAY + 3.2, WIDTHS[i] - first - second)]; names = ['cannery', 'storage', 'rourke']
            for k, (x0, n) in enumerate(rows):
                w = n * BAY; w = min(w, X - x0); h = self.house(s, 'W', x0, z, x0 + w, Z - (0 if k != 1 else 4 * BAY), 'ns' + ('w' if k == 0 else '') + ('e' if k == 2 else ''), rng); self.sawtooth(s, h, rng)
                board(s, names[(k + i) % 3], (x0 + w / 2, h.box[3] + 0.02), STREET + 0.1, (0, 1), 12.0, 0.24); board(s, names[(k + i) % 3], (x0 + w / 2, z - 0.02), STREET + 0.1, (0, -1), 12.0, 0.24)
                for front, looks in ((z, -1), (h.box[3], 1)): docks.along(self, x0 + 1.0, x0 + w - 1.0, front, looks, f'docks {x0} {front}')
            s.flat(M['court'], x, z, X, Z, KERB, 6.0)
            for _ in range(10): self.prop(rng.choice(['crate', 'barrel', 'crate2', 'barrels', 'crate']), rng.uniform(x + first * BAY + 2, x + (first + second - 1) * BAY), rng.uniform(Z - 9, Z - 1.5), rng.uniform(0, 360))
        elif kind == 'P': self.park(s, x, z, X, Z, rng, i, j)
        elif kind == 'C': self.church(s, x, z, X, Z, rng)
        elif kind == 'T': self.theatre(s, x, z, X, Z, rng, i, j)
        elif kind == 'L': self.precinct(s, x, z, X, Z, rng, i, j)
        elif kind == 'Y': self.depot(s, x, z, X, Z, rng)
        elif kind == 'B': self.heron(s, x, z, X, Z, rng, i, j)
        elif kind == 'O': self.hospital(s, x, z, X, Z, rng)
        elif kind == 'G': self.garage(s, x, z, X, Z, rng)
        elif kind == 'V': return      # Water: `river` makes all of it at once.
        if (i, j) in PUMPS: sgn = PUMPS[(i, j)]; self.pumps(s, (x + X) / 2, (Z + WALK) if sgn > 0 else (z - WALK), sgn)
        for d in self.doors:
            if x <= d.x <= X and z <= d.z <= Z: doorways.pierce(s, d.x - d.wide / 2, d.x + d.wide / 2, d.low, d.high, d.z - 0.05, d.z + 0.05)
        self.finish(s, f'Block{i:02d}{j:02d}')
    def pumps(self, s, cx, edge, sgn):
        """Two pumps at the kerb, as they stood before filling stations had yards of their own: one fills up from the street.
        @param edge Where the kerb is. @param sgn Which way the street lies: 1 to the south, -1 to the north."""
        red = Material('pump', colour=(0.5, 0.06, 0.04), rough=0.4, metal=0.3); glass = Material('pumpglass', colour=(0.9, 0.85, 0.7), rough=0.2, glow=(1.0, 0.85, 0.5)); z = edge - sgn * 0.9
        for px in (cx - 1.6, cx + 1.6):
            s.box(red, (px - 0.28, KERB, z - 0.22), (px + 0.28, KERB + 1.45, z + 0.22), 1.0, 'b'); s.lathe(glass, [(KERB + 1.45, 0.18), (KERB + 1.8, 0.26), (KERB + 2.1, 0.18), (KERB + 2.2, 0.0)], 10, (px, 0, z))
            s.box(BLACK, (px - 0.06, KERB + 0.5, z + sgn * 0.22), (px + 0.06, KERB + 1.2, z + sgn * 0.3), 1.0); self.solid((px - 0.3, KERB, z - 0.25), (px + 0.3, KERB + 2.0, z + 0.25))
        s.rod(BLACK, (cx, KERB, z), (cx, KERB + 3.7, z), 0.05, 6)
        for face in (1, -1): board(s, 'gas', (cx, z + face * 0.03), KERB + 3.15, (0, face), 1.5, 0.03)
        self.service('fuel', cx, edge + sgn * 2.6, 7.5); self.marks.setdefault('pumps' if cx < RIVER_W else 'pumpsEast', (cx, edge + sgn * 2.6))
    def hospital(self, s, x, z, X, Z, rng):
        """St. Bride's: two wings and, set back between them, the house with the door; a court before it, and a red cross over the door."""
        cx = (x + X) / 2; s.flat(M['slabs'], x, z, X, Z, KERB, 3.0); wing = 8 * BAY; front = z + 13 * BAY
        self.house(s, 'D', x, z, x + wing, z + 16 * BAY, 'nsw', rng, 4, 'cream', 'homes3'); self.house(s, 'D', X - wing, z, X, z + 16 * BAY, 'nse', rng, 4, 'cream', 'homes3')
        self.house(s, 'D', x + wing, z + BAY, X - wing, front, 'ns', rng, 5, 'stone', 'homes3')
        # A porch on four posts, with the name on it; the cross lit over it.
        white = Material('enamelwhite', colour=(0.82, 0.82, 0.78), rough=0.4); cross = Material('redcross', colour=(0.62, 0.04, 0.04), rough=0.4, glow=(0.9, 0.08, 0.06))
        for a in (-5.2, -1.8, 1.8, 5.2): s.lathe(M['limestone'], [(KERB, 0.3), (KERB + 0.3, 0.24), (KERB + 3.5, 0.2), (KERB + 3.6, 0.3)], 12, (cx + a, 0, front + 3.2), 2.0); self.solid((cx + a - 0.25, 0, front + 2.95), (cx + a + 0.25, 3.7, front + 3.45))
        s.box(M['limestone'], (cx - 6.2, KERB + 3.6, front), (cx + 6.2, KERB + 4.4, front + 3.7), 3.0); board(s, 'hospital', (cx, front + 3.7), KERB + 4.0, (0, 1), 8.6, 0.06)
        s.box(white, (cx - 1.5, 6.6, front + 0.05), (cx + 1.5, 9.6, front + 0.14), 1.0, 'n'); s.box(cross, (cx - 0.35, 7.0, front + 0.14), (cx + 0.35, 9.2, front + 0.2), 1.0, 'n'); s.box(cross, (cx - 1.1, 7.75, front + 0.14), (cx + 1.1, 8.45, front + 0.2), 1.0, 'n')
        for a in (-9.0, 9.0): self.prop('bench', cx + a, front + 6.0, 0); self.prop('tree2', cx + a * 1.9, Z - 6.0, rng.uniform(0, 360))
        self.marks['hospital'] = (cx, front + 5.0); self.doors.append(Doorway('Hospital', cx - BAY / 2, front, 1, 1.24, KERB + 0.18, 2.92, ('homes3', 1.5 * BAY)))      # The doctor is within.
    def garage(self, s, x, z, X, Z, rng):
        """Voss Auto Repair: a hall with three doors to Quay Street and pumps before it; behind it a yard, and along the
        street to the north a row of shops, the gunsmith's among them."""
        cx = (x + X) / 2; s.flat(M['court'], x, z, X, Z, KERB, 6.0); deep = 5 * BAY
        h = self.house(s, 'W', x + 5 * BAY, Z - 9 * BAY, X - 5 * BAY, Z, 'nsew', rng, 1, 'works', 'gates1'); self.sawtooth(s, h, rng); board(s, 'garage', (cx, Z + 0.02), STREET + 0.1, (0, 1), 12.0, 0.24)
        for k in range(8): self.prop(rng.choice(['tyre', 'barrel', 'crate', 'tyre']), rng.uniform(x + 2, x + 5 * BAY - 2), rng.uniform(Z - 9 * BAY, Z - 3), rng.uniform(0, 360))
        self.pumps(s, cx - 13.0, Z + WALK, 1); self.service('repair', cx + 12.0, Z + WALK + 2.6, 7.5); self.marks['garageVoss'] = (cx + 12.0, Z + WALK + 2.6)
        self.doors.append(Doorway('Workshop', cx + 20.5, Z, 1, 1.1, KERB, KERB + 2.2))      # A door for those who come on foot.
        # The row to the north: the gunsmith in the middle of it, his three windows side by side.
        at = 0
        for k, n in enumerate((6, 5, 6, 5, 6)):
            a, b = x + at * BAY, x + (at + n) * BAY; at += n; mine = k == 2
            hh = self.house(s, 'S', a, z, b, z + deep, 'n' + ('w' if k == 0 else '') + ('e' if k == 4 else ''), rng, 3 if mine else None, 'dark' if mine else None, 'homes4' if mine else None)
            if mine:
                board(s, 'guns', ((a + b) / 2, z - 0.02), STREET - 0.745, (0, -1), 9.0, 0.1); self.marks['gunsmith'] = (b - 1.5 * BAY, z - 2.0)
                self.doors.append(Doorway('Gunsmith', b - 1.5 * BAY, z, -1, 1.24, KERB + 0.18, 2.92, ('homes4', 1.5 * BAY)))      # What he sells, he sells over his counter.


    def gable(self, s, h):
        x0, z0, x1, z1 = h.box; y = h.top + 0.03; m = (z0 + z1) / 2; up = 3.4; e = 0.7
        for a, b, flip in ((z1 + e, m, False), (z0 - e, m, True)):
            d = y - e * up / (z1 - m); p = [(x0 - 0.5, d, a), (x1 + 0.5, d, a), (x1 + 0.5, y + up, b), (x0 - 0.5, y + up, b)]
            if flip: p = [p[1], p[0], p[3], p[2]]
            s.quad(M['roof'], *p, 2.4); q = [np.array(v) - (0, 0.14, 0) for v in p]; s.quad(M['planks'], q[1], q[0], q[3], q[2], 2.0); s.quad(M['plaster'], q[0], q[1], p[1], p[0], 2.0)
        for x, n in ((x0, -1), (x1, 1)):
            if h.style not in ('white', 'green'):
                t = [(x, y, z0), (x, y, z1), (x, y + up, m)]; t = t if n < 0 else t[::-1]
                s.soup(M['plaster'], t, [(n, 0, 0)] * 3, [(p[2] / 3, -p[1] / 3) for p in t]); continue
            # Boards like those below, of the part of their picture that has no window in it, and a window under the roof.
            cloth, strip, k, a = wall(h.style), 1.28, 0, (z1 - z0) / 2
            while k * strip < up - 0.01:
                lo, hi = k * strip, min((k + 1) * strip, up); ends = [(lo, a * (1 - lo / up)), (hi, a * (1 - hi / up))]; k += 1; f = lambda y0, half: ((x, y + y0, m - half * n * -1), (x, y + y0, m + half * n * -1))
                (c0, c1), (d0, d1) = f(*ends[0]), f(*ends[1]); uv = lambda p: ((p[2] - z0) / WIDE * -n, (4.0 - (p[1] - y - lo)) / (3 * FLOOR))
                for t in ((c0, c1, d1), (c0, d1, d0)):
                    if np.linalg.norm(np.cross(np.subtract(t[1], t[0]), np.subtract(t[2], t[0]))) > 1e-6: s.soup(cloth, t, [(n, 0, 0)] * 3, [uv(p) for p in t])
            w, low, high = 0.62, y + 0.5, y + 2.28; left, right = (m + w, m - w) if n > 0 else (m - w, m + w); u0, u1, v0, v1 = (0.5 * BAY - 0.64) / WIDE, (0.5 * BAY + 0.64) / WIDE, 2.63 / (3 * FLOOR), 0.62 / (3 * FLOOR)
            s.quad(cloth, (x + n * 0.03, low, left), (x + n * 0.03, low, right), (x + n * 0.03, high, right), (x + n * 0.03, high, left), ((u0, v0), (u1, v0), (u1, v1), (u0, v1)))
        s.box(M['brick2'], (x0 + 1.4, y, m - 0.9), (x0 + 2.2, y + up + 1.1, m - 0.2), 2.0, 'b')
    def fence(self, s, x0, z0, x1, z1, high=1.0):
        n = max(1, round(math.dist((x0, z0), (x1, z1)) / 2.4))
        for y in (0.25, high - 0.1): s.rod(BLACK, (x0, KERB + y, z0), (x1, KERB + y, z1), 0.02, 4)
        for k in range(n * 8 + 1):
            t = k / (n * 8); x, z = x0 + (x1 - x0) * t, z0 + (z1 - z0) * t; post = k % 8 == 0; s.rod(BLACK, (x, KERB, z), (x, KERB + high + (0.1 if post else 0), z), 0.035 if post else 0.011, 4 if post else 3)
    def sawtooth(self, s, h, rng):
        x0, z0, x1, z1 = h.box; n = int((x1 - x0 - 1) / 5); y = h.top
        for k in range(n):
            a = x0 + 0.6 + k * 5; b = a + 5; s.quad(M['iron'], (b, y, z1 - 1), (b, y, z0 + 1), (a, y + 2.2, z0 + 1), (a, y + 2.2, z1 - 1), 3.0); s.quad(wall('works'), (a, y, z0 + 1), (a, y, z1 - 1), (a, y + 2.2, z1 - 1), (a, y + 2.2, z0 + 1), ((0, 0.94), ((z1 - z0) / WIDE, 0.94), ((z1 - z0) / WIDE, 0.7), (0, 0.7)))
            for z, sgn in ((z0 + 1, -1), (z1 - 1, 1)):
                t = [(a, y, z), (b, y, z), (a, y + 2.2, z)]; t = t if sgn > 0 else t[::-1]; s.soup(M['iron'], t, [(0, 0, sgn)] * 3, [(p[0] / 3, -p[1] / 3) for p in t])

    # --- the places that have a name --------------------------------------------------------------
    def park(self, s, x, z, X, Z, rng, i, j):
        open_e, open_s = i == 2 and LAYOUT[j][3] == 'P', False
        s.flat(M['grass'], x, z, X, Z, KERB, 6.0); cx, cz = (x + X) / 2, (z + Z) / 2
        for a in (0, 90, 180, 270):
            c, d = math.cos(math.radians(a)), math.sin(math.radians(a)); far = (X - x) / 2 if a % 180 == 0 else (Z - z) / 2
            ox, oz = c * far, d * far; s.flat(M['gravel'], min(cx, cx + ox) - (1.4 if a % 180 else 0), min(cz, cz + oz) - (0 if a % 180 else 1.4), max(cx, cx + ox) + (1.4 if a % 180 else 0), max(cz, cz + oz) + (0 if a % 180 else 1.4), KERB + 0.02, 3.0)
        s.lathe(M['gravel'], [(KERB + 0.03, 8.0), (KERB + 0.031, 0.0)], 28, (cx, 0, cz), 3.0)
        if j == 1 and i == 2:      # A bandstand.
            s.lathe(M['limestone'], [(KERB, 4.2), (KERB + 0.7, 4.2), (KERB + 0.701, 0)], 8, (cx, 0, cz), 2.0)
            for k in range(8): a = (k + 0) * math.pi / 4; s.rod(M['plaster'], (cx + 3.7 * math.cos(a), KERB + 0.7, cz + 3.7 * math.sin(a)), (cx + 3.7 * math.cos(a), KERB + 3.6, cz + 3.7 * math.sin(a)), 0.09, 8)
            s.lathe(M['slate'], [(KERB + 3.5, 4.7), (KERB + 5.4, 0.9), (KERB + 5.9, 0.5), (KERB + 6.3, 0.0)], 8, (cx, 0, cz), 2.0); s.lathe(M['plaster'], [(KERB + 3.3, 4.55), (KERB + 3.55, 4.75)], 8, (cx, 0, cz)); self.solid((cx - 3, -1, cz - 3), (cx + 3, KERB + 0.7, cz + 3))
        else:                      # A fountain.
            s.lathe(M['stone'], [(KERB, 3.6), (KERB + 0.55, 3.6), (KERB + 0.6, 3.3), (KERB + 0.35, 3.2)], 20, (cx, 0, cz), 2.0); s.lathe(Material('water', colour=(0.05, 0.08, 0.08), rough=0.08), [(KERB + 0.4, 3.25), (KERB + 0.401, 0)], 20, (cx, 0, cz))
            s.lathe(M['stone'], [(KERB, 0.6), (KERB + 1.2, 0.35), (KERB + 1.6, 1.4), (KERB + 1.75, 1.45), (KERB + 1.7, 0.3), (KERB + 2.6, 0.2), (KERB + 2.9, 0.0)], 16, (cx, 0, cz), 1.5); self.solid((cx - 3, -1, cz - 3), (cx + 3, 1.2, cz + 3))
        for _ in range(26):
            a, b = rng.uniform(x + 3, X - 3), rng.uniform(z + 3, Z - 3)
            if abs(a - cx) < 3 or abs(b - cz) < 3 or math.hypot(a - cx, b - cz) < 10: continue
            self.prop(rng.choice(['tree', 'tree2', 'tree', 'bush']), a, b, rng.uniform(0, 360))
        for k in range(8):
            a = k * math.pi / 4 + 0.39; self.prop('bench', cx + 7.2 * math.cos(a), cz + 7.2 * math.sin(a), -math.degrees(a) - 90 + 180)
        for a, b, c, d in ((x + 0.3, z + 0.3, cx - 2, z + 0.3), (cx + 2, z + 0.3, X - 0.3, z + 0.3), (x + 0.3, Z - 0.3, cx - 2, Z - 0.3), (cx + 2, Z - 0.3, X - 0.3, Z - 0.3), (x + 0.3, z + 0.3, x + 0.3, cz - 2), (x + 0.3, cz + 2, x + 0.3, Z - 0.3), (X - 0.3, z + 0.3, X - 0.3, cz - 2), (X - 0.3, cz + 2, X - 0.3, Z - 0.3)): self.fence(s, a, b, c, d, 0.9)
        self.marks.setdefault('park', (cx, cz + 12)); self.flocks.append((cx + 1.0, KERB + 0.05, cz + 11.5, 4.5))

    def church(self, s, x, z, X, Z, rng):
        s.flat(M['grass'], x, z, X, Z, KERB, 6.0); cx = (x + X) / 2; w, z0, z1, h = 9.0, z + 9, Z - 13, 11.0; stone = M['stone']; dark = Material('stained', colour=(0.05, 0.06, 0.09), rough=0.15, glow=(0.35, 0.2, 0.08))
        s.box(stone, (cx - w, KERB, z0), (cx + w, h, z1), 3.0, 'tb'); up = 8.0; m = cx
        for sgn in (-1, 1):
            p = [(cx + sgn * (w + 0.5), h - 0.4, z1), (cx + sgn * (w + 0.5), h - 0.4, z0), (m, h + up, z0), (m, h + up, z1)]; p = p if sgn > 0 else [p[1], p[0], p[3], p[2]]; s.quad(M['slate'], *p, 2.5)
            for k in range(5):
                zz = z0 + 3.4 + k * (z1 - z0 - 6.8) / 4; px = cx + sgn * w; s.box(stone, (min(px, px + sgn * 1.1), KERB, zz + 1.6), (max(px, px + sgn * 1.1), h - 2, zz + 2.4), 2.0, 'b')
                self.pointed(s, dark, M['limestone'], px + sgn * 0.02, zz, (sgn, 0), 0.75, 3.0, 5.2)
        for zz, sgn in ((z0, -1), (z1, 1)):
            t = [(cx - w, h, zz), (cx + w, h, zz), (cx, h + up, zz)]; t = t if sgn > 0 else t[::-1]; s.soup(stone, t, [(0, 0, sgn)] * 3, [(p[0] / 3, -p[1] / 3) for p in t])
        t0, t1 = z1 - 0.5, z1 + 6.0; s.box(stone, (cx - 3.4, KERB, t0), (cx + 3.4, 25, t1), 3.0, 'tb'); s.box(M['limestone'], (cx - 3.7, 24.6, t0 - 0.3), (cx + 3.7, 25.2, t1 + 0.3), 2.0); mid = (t0 + t1) / 2
        s.lathe(M['slate'], [(25.2, 4.5), (41, 0.0)], 8, (cx, 0, mid), 2.5); s.rod(GILT, (cx, 40.6, mid), (cx, 43, mid), 0.06); s.rod(GILT, (cx - 0.6, 42.2, mid), (cx + 0.6, 42.2, mid), 0.06)
        for out, px, pz in (((0, 1), cx, t1), ((1, 0), cx + 3.4, mid), ((-1, 0), cx - 3.4, mid)): self.pointed(s, dark, M['limestone'], px + out[0] * 0.02, pz + out[1] * 0.02, out, 0.8, 17.5, 4.6)
        self.pointed(s, M['panel'], M['limestone'], cx, t1 + 0.02, (0, 1), 1.3, KERB + 0.4, 4.2); self.pointed(s, dark, M['limestone'], cx, t1 + 0.02, (0, 1), 0.8, 8, 4)
        for k in range(3): s.box(M['limestone'], (cx - 3 + k * 0.3, KERB, t1), (cx + 3 - k * 0.3, KERB + 0.15 * (k + 1), t1 + 1.8 - k * 0.5), 2.0, 'b')
        s.flat(M['slabs'], cx - 1.8, t1, cx + 1.8, Z, KERB + 0.02, 2.0); self.solid((cx - w, -1, z0), (cx + w, 20, z1)); self.solid((cx - 3.4, -1, t0), (cx + 3.4, 40, t1))
        for k in range(46):
            a, b = rng.choice([rng.uniform(x + 4, cx - 13), rng.uniform(cx + 13, X - 4)]), z + 5 + rng.randrange(12) * 3.3
            if k % 6 == 0: self.prop(rng.choice(['tree', 'tree2']), a + 1.2, b + 1.4, rng.uniform(0, 360)); continue
            t = rng.uniform(0.6, 1.0); s.box(M['stone'], (a - 0.35, KERB, b - 0.08), (a + 0.35, KERB + t, b + 0.08), 1.5, 'b')
        for a, b, c, d in ((x + 0.3, z + 0.3, X - 0.3, z + 0.3), (x + 0.3, z + 0.3, x + 0.3, Z - 0.3), (X - 0.3, z + 0.3, X - 0.3, Z - 0.3), (x + 0.3, Z - 0.3, cx - 2.4, Z - 0.3), (cx + 2.4, Z - 0.3, X - 0.3, Z - 0.3)): self.fence(s, a, b, c, d, 1.3)
        self.marks['church'] = (cx, Z - 3)
    def pointed(self, s, glass, stone, x, z, out, half, y, high):
        """A window with a pointed head and a frame of stone."""
        o, t = np.array((out[0], 0, out[1]), float), np.array((out[1], 0, -out[0]), float); c = np.array((x, y, z)); arc = [(half * math.cos(a), high * 0.68 + high * 0.32 * math.sin(a) ** 0.8) for a in np.linspace(0.001, math.pi - 0.001, 9)]
        for grow, d, m in ((1.28, 0.06, stone), (1.0, 0.09, glass)):
            ring = [(half * grow, -0.12 * (grow > 1)), *[(u * grow, v + (grow - 1) * half) for u, v in arc], (-half * grow, -0.12 * (grow > 1))]; pts = [c + t * u + (0, v, 0) + o * d for u, v in ring]; mid = c + (0, high * 0.45, 0) + o * d
            for a, b, (u0, v0), (u1, v1) in zip(pts, pts[1:] + pts[:1], ring, ring[1:] + ring[:1]):
                tri = (mid, a, b); uv = [(0, -high * 0.45 / 2), (u0 / 2, -v0 / 2), (u1 / 2, -v1 / 2)]
                if np.dot(np.cross(a - mid, b - mid), o) < 0: tri = (mid, b, a); uv = [uv[0], uv[2], uv[1]]
                s.soup(m, tri, [o] * 3, uv)

    def theatre(self, s, x, z, X, Z, rng, i, j):
        """The Orpheum, on the south side, with houses behind it."""
        cx = (x + X) / 2; w = 12 * BAY
        self.house(s, 'S', x, z, x + 14 * BAY, z + 6 * BAY, 'nw', rng, 3); self.house(s, 'S', x + 14 * BAY, z, X, z + 6 * BAY, 'ne', rng, 4)
        self.house(s, 'S', x, Z - 8 * BAY, cx - w / 2, Z, 'sw', rng, 3); self.house(s, 'S', cx + w / 2, Z - 8 * BAY, X, Z, 'se', rng, 3); self.yard(s, x, z, rng)
        z0, h = Z - 11 * BAY, 17.0; s.box(M['brick2'], (cx - w / 2, KERB, z0), (cx + w / 2, h, Z - 0.6), 3.0, 'tsb'); s.flat(M['tar'], cx - w / 2, z0, cx + w / 2, Z, h - 0.1, 4.0); s.box(M['limestone'], (cx - w / 2, KERB, Z - 0.6), (cx + w / 2, h + 1.2, Z), 3.0, 'nb'); self.solid((cx - w / 2, -1, z0), (cx + w / 2, h, Z))
        for k in range(7): a = cx - w / 2 + 1.6 + k * (w - 3.2) / 6; s.box(M['limestone'], (a - 0.45, 6.2, Z), (a + 0.45, h, Z + 0.35), 2.0, 'nb'); s.box(M['limestone'], (a - 0.55, h, Z), (a + 0.55, h + 2.0 + (1.6 if k in (2, 3, 4) else 0), Z + 0.45), 2.0, 'b')
        for k in range(6):
            a = cx - w / 2 + 1.6 + (k + 0.5) * (w - 3.2) / 6; s.quad(wall('tower'), (a - 1.0, 7, Z + 0.03), (a + 1.0, 7, Z + 0.03), (a + 1.0, 15.5, Z + 0.03), (a - 1.0, 15.5, Z + 0.03), ((0.05, 0), (0.2, 0), (0.2, -0.83), (0.05, -0.83)))
        y0, y1, d = 4.4, 6.0, 4.2; s.box(BLACK, (cx - 9, y0, Z), (cx + 9, y1, Z + d), 2.0, 's'); board(s, 'theatre', (cx, Z + d), (y0 + y1) / 2 + 0.1, (0, 1), 9.0, 0.08); board(s, 'theatre', (cx - 9, Z + d / 2), (y0 + y1) / 2, (-1, 0), 3.6, 0.05); board(s, 'theatre', (cx + 9, Z + d / 2), (y0 + y1) / 2, (1, 0), 3.6, 0.05)
        s.box(M['awning1'], (cx - 9, y0, Z + d), (cx + 9, y1, Z + d + 0.06), 4.0, 'n')
        bulbs = Material('bulbs', colour=(0.9, 0.8, 0.6), glow=(1.0, 0.8, 0.45))
        for a in range(19):
            for b in range(5): s.box(bulbs, (cx - 8.6 + a * 0.95, y0 - 0.09, Z + 0.4 + b * 0.85), (cx - 8.48 + a * 0.95, y0, Z + 0.52 + b * 0.85), 1.0, 't')
        for k in range(37): a = cx - 9 + k * 0.5; s.box(bulbs, (a - 0.05, y0 + 0.05, Z + d + 0.06), (a + 0.05, y0 + 0.15, Z + d + 0.14), 1.0); s.box(bulbs, (a - 0.05, y1 - 0.15, Z + d + 0.06), (a + 0.05, y1 - 0.05, Z + d + 0.14), 1.0)
        blade(s, 'orpheum', (cx - 9.6, Z + 0.3), 7.0, (0, 1), 10.0, 0.4)
        foyer = Material('foyer', colour=(0.55, 0.42, 0.26), rough=0.25, glow=(0.3, 0.19, 0.085))      # The light of the foyer behind its doors: warm, and no lamp to look into.
        for k in range(4): a = cx - 5.4 + k * 3.6; s.box(M['panel'], (a - 1.2, KERB, Z), (a + 1.2, 3.3, Z + 0.08), 2.0, 'nb'); s.box(GILT, (a - 1.3, 3.3, Z), (a + 1.3, 3.45, Z + 0.14), 1.0, 'n'); s.box(foyer, (a - 0.95, 0.9, Z + 0.08), (a - 0.12, 3.0, Z + 0.1), 1.0, 'n'); s.box(foyer, (a + 0.12, 0.9, Z + 0.08), (a + 0.95, 3.0, Z + 0.1), 1.0, 'n')
        for k, name in enumerate(('poster1', 'poster3', 'poster1', 'poster2')): board(s, name, ((cx - 13.6, cx - 11.6, cx + 11.6, cx + 13.6)[k], Z), 1.9, (0, 1), 1.3, 0.06)
        self.marks['orpheum'] = (cx, Z + 2.5)

    def precinct(self, s, x, z, X, Z, rng, i, j):
        cx = (x + X) / 2; w = 9 * BAY; self.house(s, 'D', x, z, x + 6 * BAY, Z, 'nsw', rng, 5, 'stone'); self.house(s, 'D', X - 6 * BAY, z, X, Z, 'nse', rng, 6, 'tower')
        z0 = z + 9; h = self.house(s, 'D', cx - w / 2 - BAY / 2, z0, cx + w / 2 + BAY / 2, Z - 7, 'ns', rng, 2, 'stone', 'homes3'); s.flat(M['slabs'], x, z, X, Z, KERB, 3.0); front = Z - 7
        for k in range(6): a = cx - 7.5 + k * 3; s.lathe(M['limestone'], [(KERB + 0.9, 0.62), (KERB + 1.2, 0.6), (KERB + 1.25, 0.5), (8.3, 0.42), (8.4, 0.6), (8.7, 0.62)], 14, (a, 0, front + 3.4), 2.0); self.solid((a - 0.4, 0, front + 3.0), (a + 0.4, 8, front + 3.8))
        s.box(M['limestone'], (cx - 8.8, 8.7, front), (cx + 8.8, 9.9, front + 4.2), 3.0); t = [(cx - 9, 9.9, front + 4.2), (cx + 9, 9.9, front + 4.2), (cx, 12.6, front + 4.2)]; s.soup(M['limestone'], t, [(0, 0, 1)] * 3, [(p[0] / 3, -p[1] / 3) for p in t])
        for a, b in (((cx + 9, 9.9), (cx, 12.6)), ((cx, 12.6), (cx - 9, 9.9))): s.quad(M['slate'], (a[0], a[1], front + 4.3), (a[0], a[1], front), (b[0], b[1], front), (b[0], b[1], front + 4.3), 2.0)
        for k in range(6): s.box(M['limestone'], (cx - 9 - k * 0.0, KERB, front), (cx + 9, KERB + 0.9 - k * 0.15, front + 4.2 + k * 0.35), 3.0, 'nb')
        self.solid((cx - 9, -1, front), (cx + 9, KERB + 0.45, front + 5.2)); board(s, 'police', (cx, front + 4.2), 9.3, (0, 1), 7.0, 0.08)
        for k in (-1, 1): s.lathe(BLACK, [(KERB, 0.2), (KERB + 0.3, 0.1), (KERB + 2.4, 0.07)], 8, (cx + k * 9.6, 0, front + 5.6)); s.lathe(Material('blueglass', colour=(0.2, 0.35, 0.7), rough=0.2, glow=(0.2, 0.45, 1.0)), [(KERB + 2.4, 0.1), (KERB + 2.6, 0.24), (KERB + 2.85, 0.2), (KERB + 2.95, 0)], 10, (cx + k * 9.6, 0, front + 5.6))
        self.marks['precinct'] = (cx, Z - 1)

    def depot(self, s, x, z, X, Z, rng):
        """Where the streetcars sleep: a long hall open to the west, and the yard before it."""
        s.flat(M['court'], x, z, X, Z, KERB, 6.0); x0, h = x + 24, 8.0; s.box(M['brick'], (x0, KERB, z + 1), (X, h, z + 1.6), 3.0, 'b'); s.box(M['brick'], (x0, KERB, Z - 1.6), (X, h, Z - 1), 3.0, 'b'); s.box(M['brick'], (X - 0.6, KERB, z + 1), (X, h, Z - 1), 3.0, 'b')
        s.quad(wall('works'), (X + 0.02, 1.5, Z - 1), (X + 0.02, 1.5, z + 1), (X + 0.02, 6, z + 1), (X + 0.02, 6, Z - 1), ((0, 0.97), (4.6, 0.97), (4.6, 0.68), (0, 0.68)))
        for face, zz in ((1, Z - 0.98), (-1, z + 0.98)): p = [(x0, 1.5, zz), (X, 1.5, zz), (X, 6, zz), (x0, 6, zz)]; p = p if face > 0 else [p[1], p[0], p[3], p[2]]; s.quad(wall('works'), *p, ((0, 0.97), (4.6, 0.97), (4.6, 0.68), (0, 0.68)))
        self.solid((x0, -1, z + 1), (X, h, z + 1.6)); self.solid((x0, -1, Z - 1.6), (X, h, Z - 1)); self.solid((X - 0.6, -1, z + 1), (X, h, Z - 1)); n = 4; d = (Z - z - 2) / n
        for k in range(n):
            a = z + 1 + k * d; m = a + d / 2
            for lo, hi, flip in ((a, m, False), (m, a + d, True)):
                p = [(x0 - 1, h, lo), (X, h, lo), (X, h + 3, hi), (x0 - 1, h + 3, hi)] if not flip else [(x0 - 1, h + 3, lo), (X, h + 3, lo), (X, h, hi), (x0 - 1, h, hi)]
                s.quad(M['iron'], p[3], p[2], p[1], p[0], 3.0); s.quad(M['planks'], *[np.array(q) - (0, 0.1, 0) for q in p], 2.0)
            for q in (x0, X): t = [(q, h, a), (q, h, a + d), (q, h + 3, m)]; t = t if q == x0 else t[::-1]; s.soup(M['brick'], t, [(-1 if q == x0 else 1, 0, 0)] * 3, [(p[2] / 3, -p[1] / 3) for p in t])
            for xx in range(int(x0) + 1, int(X) - 2, 9):
                if k: s.rod(M['steel'], (xx, KERB, a), (xx, h, a), 0.14, 8); self.solid((xx - 0.15, 0, a - 0.15), (xx + 0.15, h, a + 0.15))
                s.rod(M['steel'], (xx, h, a), (xx, h, a + d), 0.08, 4)
            for r in (-0.72, 0.72): s.box(RAIL, (x + 2, KERB, m + r - 0.035), (X - 3, KERB + 0.03, m + r + 0.035), 1.0, 'b')
            self.prop('hanginglamp', x0 + 8, m, 0, h - 1.4); self.prop('hanginglamp', x0 + 28, m, 0, h - 1.4)
        s.box(M['steel'], (x0 - 1.1, h - 0.9, z + 1), (x0 - 0.8, h + 0.1, Z - 1), 2.0); board(s, 'depot', (x0 - 1.1, (z + Z) / 2), h + 0.2, (-1, 0), 16.0, 0.2)
        self.house(s, 'W', x + 1, z + 1, x + 1 + 5 * BAY, z + 1 + 5 * BAY, 'nsw', rng, 1, 'works', 'homes1')
        for _ in range(12): self.prop(rng.choice(['crate', 'barrel', 'tyre', 'crate2', 'barrels']), rng.uniform(x0 + 2, X - 2), rng.choice([z + 2.6, Z - 2.8]), rng.uniform(0, 360))
        self.marks['depot'] = (x + 14, (z + Z) / 2)

    def heron(self, s, x, z, X, Z, rng, i, j):
        """The block of the Blue Heron: the bar on the north side, Voss's garage in the yard, a gate on the east side."""
        deep = 5 * BAY; self.house(s, 'S', x, z, x + 7 * BAY, z + deep, 'nw', rng, 3, 'dark'); bar = x + 7 * BAY; h = self.house(s, 'S', bar, z, bar + 8 * BAY, z + deep, 'n', rng, 3, 'brown', 'shops3'); self.house(s, 'S', bar + 8 * BAY, z, X, z + deep, 'ne', rng, 4, 'red')
        for side, x0, x1, parts in (('w', x, x + deep, [(0, 5), (5, 10)]), ('e', X - deep, X, [(0, 3.6), (6, 10)])):
            for a, b in parts: self.house(s, 'R', x0, z + deep + a * BAY, x1, z + deep + b * BAY, side, rng, 3, None, None)
        at = 0
        for n in (6, 5, 6, 6, 5): self.house(s, 'S', x + at * BAY, Z - deep, x + (at + n) * BAY, Z, 's' + ('w' if at == 0 else '') + ('e' if at + n == 28 else ''), rng); at += n
        m = bar + 4 * BAY; awning(s, Material('blueawning', 'Ground/velvet', colour=(0.2, 0.4, 1.0)), (m + 1.6, z), (m - 1.6, z), (0, -1), 3.5, 2.6, 0.5); board(s, 'heron', (m, z - 0.12), STREET + 0.75, (0, -1), 7.0, 0.15); blade(s, 'jazz', (bar + 0.5, z), STREET + 1.6, (0, -1), 5.0)
        self.yard(s, x, z, rng, False); gx0, gx1, gz0 = x + deep + 1, x + deep + 19, Z - deep - 11.0
        s.box(M['brick2'], (gx0, KERB, gz0), (gx1, 5.6, Z - deep), 3.0, 'nb'); s.flat(M['tar'], gx0, gz0, gx1, Z - deep, 5.62, 4.0); s.box(M['brick2'], (gx0, 3.8, gz0), (gx1, 6.4, gz0 + 0.4), 3.0, 'b')
        for a in (gx0, gx0 + 5.8, gx0 + 11.8, gx1 - 0.4): s.box(M['brick2'], (a, KERB, gz0), (a + 0.4, 3.8, gz0 + 0.4), 3.0, 'b')
        for a in (gx0 + 0.4, gx0 + 6.2): s.box(M['steel'], (a, KERB, gz0 + 0.12), (a + 5.4, 3.8, gz0 + 0.22), 2.0, 'b')
        board(s, 'garage', ((gx0 + gx1) / 2, gz0), 5.1, (0, -1), 7.5, 0.08); self.solid((gx0, -1, gz0), (gx1, 6, Z - deep))
        for k in range(6): self.prop(['barrel', 'tyre', 'crate', 'tyre', 'crate2', 'bin'][k], gx0 + 1 + k * 1.1, gz0 - 0.9, k * 50)
        for a, b in ((x + deep + 3, z + deep + 0.9), (x + deep + 5, z + deep + 1.2), (x + deep + 26, z + deep + 1.0)): self.prop('barrels', a, b, 20)
        gate = z + deep + 4.8 * BAY; self.marks.update(heron=(m, z - 2.6), yard=(x + deep + 24, z + deep + 8), garage=(gx0 + 9, gz0 - 5), gate=(X + 2, gate))

    # --- streets ----------------------------------------------------------------------------------
    def kerb(self, i, j):
        """The edge of the pavement round a block, with rounded corners: clockwise as seen from above, from its south-east."""
        half, r = ROAD / 2, 2.6; x0, z0, x1, z1 = street_x(i) + half, street_z(j) + half, street_x(i + 1) - half, street_z(j + 1) - half; ring = []
        for cx, cz, a0 in ((x1 - r, z1 - r, 0), (x0 + r, z1 - r, 90), (x0 + r, z0 + r, 180), (x1 - r, z0 + r, 270)): ring += [(cx + r * math.cos(math.radians(a0 + a)), cz + r * math.sin(math.radians(a0 + a))) for a in range(0, 91, 18)]
        return ring
    def streets(self):
        half = ROAD / 2
        for i in range(COLUMNS + 1):
            for j in range(ROWS + 1):      # The crossing at the north-west corner of block i, j, and the streets that go east and south from it.
                s = Shape(); x, z = street_x(i), street_z(j); mainx, mainz = i in MAIN_X, j in MAIN_Z; surface = M['asphalt' if mainx or mainz else 'setts']
                s.flat(surface, x - half, z - half, x + half, z + half, 0.0, 4.0)
                def street(ax0, az0, ax1, az1, paved): s.flat(M['asphalt' if paved else 'setts'], ax0, az0, ax1, az1, 0.0, 4.0)
                if i < COLUMNS and link(i, j) == '-': street(x + half, z - half, street_x(i + 1) - half, z + half, mainz)      # Over water there is a bridge or nothing, and Market Street goes under it: `river` and `tunnel` make those.
                if j < ROWS: street(x - half, z + half, x + half, z + STEP_Z - half, mainx)
                if i < COLUMNS and (i, j) in GREENS: self.green(s, x + half, z - half, street_x(i + 1) - half, z + half)
                self.finish(s, f'Street{i:02d}{j:02d}')
        for j in range(ROWS):              # Pavements round each block, with rounded corners.
            for i in range(COLUMNS):
                if LAYOUT[j][i] == 'V': continue      # The river has walks of its own.
                s = Shape(); x0, z0 = x, z = street_x(i) + half, street_z(j) + half; x1, z1 = street_x(i + 1) - half, street_z(j + 1) - half; r = 2.6; ring = self.kerb(i, j)
                stone = M['paving'] if LAYOUT[j][i] not in 'WRY' else M['slabs']; kerb = M['limestone']
                for di, dj in ((0, 0), (1, 0), (0, 1), (1, 1)):      # Beyond the rounded kerb the crossing goes on into the corner.
                    cx, cz = (x1 - r if di else x0), (z1 - r if dj else z0); s.flat(M['asphalt' if i + di in MAIN_X or j + dj in MAIN_Z else 'setts'], cx, cz, cx + r, cz + r, 0.0, 4.0)
                # The ring between the kerb and the houses, as strips to the block's edge.
                bx0, bz0 = self.origin(i, j); bx1, bz1 = bx0 + block_w(i), bz0 + BLOCK_D
                for (ax, az), (bx, bz) in zip(ring, ring[1:] + ring[:1]):
                    inside = lambda px, pz: (min(max(px, bx0), bx1), min(max(pz, bz0), bz1)); (cx, cz), (dx, dz) = inside(ax, az), inside(bx, bz)
                    p = [(ax, KERB, az), (bx, KERB, bz), (dx, KERB, dz), (cx, KERB, cz)]; uv = [(q[0] / 3, q[2] / 3) for q in p]
                    if (cx, cz) == (dx, dz): s.soup(stone, (p[0], p[2], p[1]), [(0, 1, 0)] * 3, [uv[0], uv[2], uv[1]])
                    else: s.quad(stone, p[1], p[0], p[3], p[2], (uv[1], uv[0], uv[3], uv[2]), (0, 1, 0))
                    n = np.array((bz - az, 0, ax - bx)); n = n / np.linalg.norm(n); long = math.dist((ax, az), (bx, bz))
                    edge = lambda q, d: (q[0] - n[0] * d, KERB + 0.004, q[1] - n[2] * d)
                    s.quad(kerb, (bx, -0.02, bz), (ax, -0.02, az), (ax, KERB + 0.004, az), (bx, KERB + 0.004, bz), ((0, 0.2), (long / 2, 0.2), (long / 2, 0), (0, 0)))
                    s.quad(kerb, (bx, KERB + 0.004, bz), (ax, KERB + 0.004, az), edge((ax, az), 0.22), edge((bx, bz), 0.22), ((0, 0.2), (long / 2, 0.2), (long / 2, 0), (0, 0)), (0, 1, 0))
                self.finish(s, f'Walk{i:02d}{j:02d}'); self.solid((x0, -1, z0), (x1, KERB, z1)); self.furniture(i, j, x0, z0, x1, z1)
        # A signal for each way into each crossing, at the kerb to the right of who comes: red over green, as they were then.
        for i in range(COLUMNS + 1):
            for j in range(ROWS + 1):
                for way, (dx, dz) in enumerate(((1, 0), (0, 1), (-1, 0), (0, -1))):
                    if not (0 <= i - dx <= COLUMNS and 0 <= j - dz <= ROWS): continue      # Nobody comes from there.
                    if dz == 0 and link(min(i, i - dx), j) == ' ': continue                  # Nor over the water.
                    if above(i, j): continue                                                 # And where the tunnel passes under a street the two do not meet.
                    rx, rz = -dz, dx; reach = ROAD / 2 + 1.1
                    self.signals.append((i, j, way, street_x(i) - dx * reach + rx * reach, street_z(j) - dz * reach + rz * reach, math.degrees(math.atan2(dx, dz))))
        # What is seen between and beyond.
        # The ground itself, land by land; open where Market Street goes down into the tunnel and comes up out of it.
        zc = street_z(TUNNEL[1]); south = SIZE_Z + half + 16
        for a, b in lands(-half - 300, SIZE_X + half + 300):
            cuts = sorted((max(c, a), min(d, b)) for c, d in self.cuts() if d > a and c < b)
            if not cuts: self.solid((a, -1, NORTH), (b, 0, south)); continue
            self.solid((a, -1, NORTH), (b, 0, zc - half)); self.solid((a, -1, zc + half), (b, 0, south)); at = a
            for c, d in cuts:
                if c > at: self.solid((at, -1, zc - half), (c, 0, zc + half))
                at = d
            if at < b: self.solid((at, -1, zc - half), (b, 0, zc + half))
    def green(self, s, x0, z0, x1, z1):
        """Where a street was never cut through: paving as high as the pavements on both sides of it, a strip of grass down
        the middle, trees along the grass, benches and lamps. One walks here; nobody drives."""
        rng = random.Random(int(x0) * 7 + int(z0)); mid = (z0 + z1) / 2; lawn = 3.2
        s.flat(M['paving'], x0, z0, x1, mid - lawn, KERB, 3.0); s.flat(M['paving'], x0, mid + lawn, x1, z1, KERB, 3.0); s.flat(M['grass'], x0 + 3.0, mid - lawn, x1 - 3.0, mid + lawn, KERB + 0.02, 4.0)
        for x in (x0, x1 - 3.0): s.flat(M['paving'], x, mid - lawn, x + 3.0, mid + lawn, KERB, 3.0)
        for x, out in ((x0, -1), (x1, 1)):      # The kerb where it meets the crossing, seen from the road.
            a, b = ((x, 0, z1), (x, 0, z0)) if out < 0 else ((x, 0, z0), (x, 0, z1)); s.quad(M['paving'], a, b, (b[0], KERB, b[2]), (a[0], KERB, a[2]), 2.0)
        self.solid((x0, -1, z0), (x1, KERB, z1)); self.flocks.append(((x0 + x1) / 2, KERB, (mid + lawn + z1) / 2, 3.0))
        for k, x in enumerate(np.arange(x0 + 9.0, x1 - 8.0, 10.5)):
            self.prop('streettree' if k % 2 else 'streettree2', x, mid + (lawn - 0.9) * (1 if k % 2 else -1), rng.uniform(0, 360))
        for x, turn in ((x0 + (x1 - x0) * 0.3, 0), (x0 + (x1 - x0) * 0.7, 180)):
            z = mid - lawn - 0.7 if turn == 0 else mid + lawn + 0.7; self.prop('bench', x, z, turn)
        for x in (x0 + (x1 - x0) * 0.25, x0 + (x1 - x0) * 0.75): self.prop('lamp', x, mid, 0); self.lamps.append((x, mid))

    def furniture(self, i, j, x0, z0, x1, z1):
        """What stands at the kerb: lamps, hydrants, letter boxes, trees, benches."""
        rng = random.Random(i * 17 + j * 3 + 1); edge = 0.55; kind = LAYOUT[j][i]
        for k in range(3):
            x = x0 + (x1 - x0) * (k + 0.5) / 3 - 9; self.prop('lamp', x, z0 + edge, 0); self.prop('lamp', x + 14, z1 - edge, 180); self.lamps += [(x, z0 + edge), (x + 14, z1 - edge)]
        for k in range(2):
            z = z0 + (z1 - z0) * (k + 0.5) / 2 - 6; self.prop('lamp', x0 + edge, z, 90); self.prop('lamp', x1 - edge, z + 9, 270); self.lamps += [(x0 + edge, z), (x1 - edge, z + 9)]
        self.prop('hydrant', x0 + 6, z1 - 0.7, rng.uniform(0, 360)); self.prop('mailbox', x1 - 4.4, z0 + 0.8, 180); self.prop('bin', x0 + 5, z0 + 0.8, 0)
        if kind in 'SDTBL': self.prop('newsstand', x1 - 9.5, z1 - 1.0, 180); self.prop('bench', x0 + 30, z0 + 0.9, 0)
        if kind in 'HRCSP':
            for k in range(int((x1 - x0 - 19.0) / 14.5) + 1):      # As many as there is room for: no two columns of blocks are as wide.
                if rng.random() < 0.6: self.prop(rng.choice(['streettree', 'streettree2']), x0 + 9 + k * 14.5, z0 + 0.9, rng.uniform(0, 360))
                if rng.random() < 0.6: self.prop(rng.choice(['streettree', 'streettree2']), x0 + 13 + k * 14.5, z1 - 0.9, rng.uniform(0, 360))
        if kind in 'RW':
            for k in range(3): self.prop(rng.choice(['bin', 'crate', 'barrel']), x0 + rng.uniform(8, x1 - x0 - 5), rng.choice([z0 + WALK - 0.5, z1 - WALK + 0.5]), rng.uniform(0, 360))

    # --- rails ------------------------------------------------------------------------------------
    @staticmethod
    def ring(x0, z0, x1, z1, r, step=9):
        """A loop with round corners, clockwise as seen from above: along the north side to the east first."""
        points = []
        for cx, cz, a0 in ((x1 - r, z0 + r, 270), (x1 - r, z1 - r, 0), (x0 + r, z1 - r, 90), (x0 + r, z0 + r, 180)):
            points += [(cx + r * math.cos(math.radians(a0 + a)), cz + r * math.sin(math.radians(a0 + a))) for a in np.arange(0, 90.01, step)]
        return points
    @staticmethod
    def even(points, step):
        """The same loop with points at even distances."""
        p = [np.array(q, float) for q in points]; p.append(p[0]); far = np.cumsum([0] + [np.linalg.norm(b - a) for a, b in zip(p, p[1:])]); n = max(4, round(far[-1] / step))
        return [tuple(np.interp(far[-1] * k / n, far, [q[c] for q in p]) for c in range(len(p[0]))) for k in range(n)]
    TRAM = (2, 3, 6, 5); EL = (1, 2, 5, 4)      # Streets west, north, east and south of each loop.
    def tram(self):
        w, n, e, so = self.TRAM; loop = self.ring(street_x(w) + LANE, street_z(n) + LANE, street_x(e) - LANE, street_z(so) - LANE, 9.0, 10); self.tram_path = loop
        pieces = [loop[k:k + 12] for k in range(0, len(loop), 11)]; closed = loop + loop[:2]
        s = Shape(); path = [(x, 0, z) for x, z in loop]
        s.sweep(M['tracks'], path, [(-1.25, 0.012), (1.25, 0.012)], True, 2.4)
        for r in (-0.72, 0.72): s.sweep(RAIL, path, [(r - 0.04, 0.02), (r + 0.04, 0.02)], True, 1.0)
        self.finish(s, 'TramTrack'); s = Shape(); wire = [(x, 6.1, z) for x, z in loop]; s.sweep(BLACK, wire, [(-0.012, 0), (0.0, 0.02), (0.012, 0)], True); s.sweep(BLACK, wire, [(0.012, 0), (0.0, -0.01), (-0.012, 0)], True)
        for x, z in self.even(loop, 34):        # Posts for the wire, at the nearer kerb.
            sides = [(abs(x - street_x(i)), 'x', street_x(i)) for i in range(COLUMNS + 1)] + [(abs(z - street_z(j)), 'z', street_z(j)) for j in range(ROWS + 1)]; _, axis, middle = min(sides)
            d = ROAD / 2 + 0.35
            if axis == 'x': q = (middle + d * (1 if x > middle else -1), z)
            else: q = (x, middle + d * (1 if z > middle else -1))
            if min(abs(q[0] - street_x(i)) for i in range(COLUMNS + 1)) < 9 and min(abs(q[1] - street_z(j)) for j in range(ROWS + 1)) < 9: continue
            s.rod(M['steel'], (*q[:1], KERB, q[1]), (q[0], 7.0, q[1]), 0.09, 8); s.rod(M['steel'], (q[0], 6.6, q[1]), (x, 6.35, z), 0.04, 5); s.rod(BLACK, (x, 6.35, z), (x, 6.1, z), 0.015, 3); self.solid((q[0] - 0.12, 0, q[1] - 0.12), (q[0] + 0.12, 7, q[1] + 0.12))
        self.finish(s, 'TramWires')
    EL_DECK = 6.4
    def elevated(self):
        w, n, e, so = self.EL; loop = self.ring(street_x(w), street_z(n), street_x(e), street_z(so), 14.0, 9); self.el_path = loop; y = self.EL_DECK; steel = M['steel']
        dense = self.even(loop, 11.5); path3 = [(x, y, z) for x, z in loop]
        quarter = len(loop) // 4
        for q in range(4):                      # A side of the loop, and the corner after it, make a model.
            s = Shape(); part = [loop[(q * quarter - 1 + k) % len(loop)] for k in range(quarter + 1)]; p = [(a, y, b) for a, b in part]
            for a in (-2.3, 2.3): s.sweep(steel, p, [(a - 0.16, 0), (a - 0.16, -1.0), (a + 0.16, -1.0), (a + 0.16, 0), (a - 0.16, 0)][::-1], False, 2.0)
            for a in (-3.0, 3.0): s.sweep(M['planks'], p, [(a - 0.45, 0.12), (a + 0.45, 0.12)][::1], False, 2.0); s.sweep(M['planks'], p, [(a + 0.45, 0.06), (a - 0.45, 0.06)], False, 2.0)
            for g in (-0.72, 0.72): s.sweep(RAIL, p, [(g - 0.05, 0.16), (g - 0.05, 0.3), (g + 0.05, 0.3), (g + 0.05, 0.16)], False, 1.0)
            for a in (-3.4, 3.4): s.sweep(steel, p, [(a - 0.03, 1.15), (a + 0.03, 1.15), (a + 0.03, 1.08), (a - 0.03, 1.08), (a - 0.03, 1.15)], False, 1.0); s.sweep(steel, p, [(a - 0.02, 0.62), (a + 0.02, 0.62), (a + 0.02, 0.57), (a - 0.02, 0.57), (a - 0.02, 0.62)], False, 1.0)
            far = [np.array(v) for v in p]; total = np.cumsum([0] + [np.linalg.norm(b - a) for a, b in zip(far, far[1:])])
            at = lambda d: np.array([np.interp(d, total, [f[c] for f in far]) for c in range(3)])
            d = 0.0
            while d < total[-1] - 0.05:         # Sleepers, open between: the light falls through onto the street.
                c = at(d); ahead = at(min(d + 0.2, total[-1])) - at(max(d - 0.2, 0)); ahead /= np.linalg.norm(ahead); r = np.array((-ahead[2], 0, ahead[0])); h = 0.11
                a, b = c - r * 2.5, c + r * 2.5; top, low = np.array((0, 0.16, 0)), np.array((0, 0.0, 0)); u, v = ahead * h, -ahead * h
                s.quad(M['planks'], a + v + top, b + v + top, b + u + top, a + u + top, 2.0, (0, 1, 0)); s.quad(M['planks'], b + v + low, a + v + low, a + u + low, b + u + low, 2.0, (0, -1, 0)); s.quad(M['planks'], a + u + low, a + u + top, b + u + top, b + u + low, 2.0); s.quad(M['planks'], b + v + low, b + v + top, a + v + top, a + v + low, 2.0)
                if round(d / 0.62) % 4 == 0:
                    for k in (-3.4, 3.4): m = c + r * k; s.rod(steel, m + (0, -0.05, 0), m + (0, 1.12, 0), 0.035, 4)
                d += 0.62
            self.finish(s, f'El{q}')
        s = Shape(); self.el_posts = []
        for k, (x, z) in enumerate(dense):      # Two posts at the kerbs carry each beam.
            a, b = np.array(dense[k - 1]), np.array(dense[(k + 1) % len(dense)]); way = (b - a) / np.linalg.norm(b - a); r = np.array((-way[1], way[0]))
            near = min(math.hypot(x - street_x(i), z - street_z(j)) for i in range(COLUMNS + 1) for j in range(ROWS + 1)); half = ROAD / 2 + 0.45
            if near < 9.5: continue             # Not in the middle of a crossing.
            for sgn in (-1, 1):
                q = np.array((x, z)) + r * half * sgn; s.box(steel, (q[0] - 0.19, KERB, q[1] - 0.19), (q[0] + 0.19, y - 1.0, q[1] + 0.19), 2.0, 'b'); s.box(M['concrete'], (q[0] - 0.42, -0.02, q[1] - 0.42), (q[0] + 0.42, KERB + 0.42, q[1] + 0.42), 2.0, 'b')
                self.solid((q[0] - 0.42, -1, q[1] - 0.42), (q[0] + 0.42, y, q[1] + 0.42)); i2 = np.array((x, z)) + r * (half - 1.7) * sgn; s.rod(steel, (q[0], y - 2.6, q[1]), (i2[0], y - 1.2, i2[1]), 0.08, 4)
            A, B = np.array((x, y - 1.35, z)) - np.array((r[0], 0, r[1])) * (half + 0.2), np.array((x, y - 1.35, z)) + np.array((r[0], 0, r[1])) * (half + 0.2); w3 = np.array((way[0], 0, way[1])) * 0.17; up = np.array((0, 0.62, 0))
            s.quad(steel, B + w3 - up * 0.3, A + w3 - up * 0.3, A + w3 + up * 0.6, B + w3 + up * 0.6, 2.0); s.quad(steel, A - w3 - up * 0.3, B - w3 - up * 0.3, B - w3 + up * 0.6, A - w3 + up * 0.6, 2.0); s.quad(steel, A + w3 - up * 0.3, B + w3 - up * 0.3, B - w3 - up * 0.3, A - w3 - up * 0.3, 2.0)
        self.finish(s, 'ElPosts')
        stops = [(street_x(3) - STEP_X / 2 + 2, street_z(n)), (street_x(2) - STEP_X / 2 + 2, street_z(so))]
        # The track carries whoever steps down on to it from a platform: sleepers and planks are a floor, seven metres over
        # the street, and the hand rails along it are there to be leant on. Where a platform is, the rail is not.
        walk = self.even(loop, 6.0); top = y + 0.16
        for k, (ax, az) in enumerate(walk):
            bx, bz = walk[(k + 1) % len(walk)]; way = np.array((bx - ax, bz - az)); way /= np.linalg.norm(way); rx, rz = -way[1] * 3.45, way[0] * 3.45
            self.slab((ax + rx, top, az + rz), (ax - rx, top, az - rz), (bx - rx, top, bz - rz), (bx + rx, top, bz + rz), True)
            if any(abs((ax + bx) / 2 - sx) < 26 and abs((az + bz) / 2 - sz) < 8 for sx, sz in stops): continue
            for sgn in (-1, 1): self.slab((ax + rx * sgn, top, az + rz * sgn), (bx + rx * sgn, top, bz + rz * sgn), (bx + rx * sgn, top + 1.15, bz + rz * sgn), (ax + rx * sgn, top + 1.15, az + rz * sgn), True)
        self.station('StationUnion', 'station', stops[0], 'n'); self.station('StationOrpheum', 'station2', stops[1], 's')
    def station(self, name, sign, at, where):
        """Platforms on both sides of the track, with a roof, and stairs down to the pavement."""
        s = Shape(); x, z = at; y = self.EL_DECK + 0.95; long = 44.0; steel, wood = M['steel'], M['planks']
        for sgn in (-1, 1):
            z0, z1 = sorted((z + sgn * 1.75, z + sgn * 5.2)); s.box(wood, (x - long / 2, y - 0.2, z0), (x + long / 2, y, z1), 2.0); self.solid((x - long / 2, y - 0.4, z0), (x + long / 2, y, z1)); outer = z + sgn * 5.2; self.solid((x - long / 2, y, outer - 0.06), (x + long / 2, y + 1.2, outer + 0.06))
            for k in range(12):
                a = x - long / 2 + 1 + k * (long - 2) / 11; s.box(steel, (a - 0.09, y, outer - 0.12 - 0.09 * sgn), (a + 0.09, y + 3.4, outer + 0.12 - 0.09 * sgn), 2.0, 'b'); s.rod(steel, (a, y + 3.3, outer), (a, y + 3.15, z + sgn * 2.1), 0.06, 4); s.rod(steel, (a, y + 2.4, outer), (a, y + 3.2, outer - sgn * 1.1), 0.04, 4)
                if k % 3 == 1: self.prop('hanginglamp', a, z + sgn * 3.4, 0, y + 1.9)
            for k in range(4): s.box(steel, (x - long / 2, y - 1.6 - 0 * k, outer - 0.1), (x + long / 2, y - 0.2, outer + 0.1), 2.0, 'b')
            hi, lo = y + 3.55, y + 3.2; p = [(x - long / 2 - 0.5, hi, outer + sgn * 0.5), (x + long / 2 + 0.5, hi, outer + sgn * 0.5), (x + long / 2 + 0.5, lo, z + sgn * 1.6), (x - long / 2 - 0.5, lo, z + sgn * 1.6)]
            top, under = (p, [p[1], p[0], p[3], p[2]]) if sgn > 0 else ([p[1], p[0], p[3], p[2]], p); s.quad(M['iron'], *top, 3.0); s.quad(wood, *[np.array(q) - (0, 0.08, 0) for q in under], 2.0)
            q = [(x - long / 2, y, outer), (x + long / 2, y, outer), (x + long / 2, y + 1.2, outer), (x - long / 2, y + 1.2, outer)]; s.quad(M['panel'], *q, 2.0); s.quad(M['panel'], q[1], q[0], q[3], q[2], 2.0)
            for k in (-1, 0, 1): board(s, sign, (x + k * 13, outer - sgn * 0.05), y + 1.9, (0, -sgn), 3.2, 0.06)
            for k in range(4): a = x - 15 + k * 10; s.box(wood, (a - 1, y + 0.42, outer - sgn * 0.75 - 0.2), (a + 1, y + 0.48, outer - sgn * 0.75 + 0.2), 2.0); s.box(steel, (a - 0.9, y, outer - sgn * 0.75 - 0.15), (a - 0.8, y + 0.42, outer - sgn * 0.75 + 0.15), 1.0); s.box(steel, (a + 0.8, y, outer - sgn * 0.75 - 0.15), (a + 0.9, y + 0.42, outer - sgn * 0.75 + 0.15), 1.0)
            steps = 40; foot = z + sgn * (ROAD / 2 + 1.55); half = 0.95; run = 11.6; e = x - sgn * long / 2; d = -sgn        # Stairs along the pavement, from the end of the platform.
            s.box(wood, (min(e, e + d * 1.4), y - 0.2, min(z + sgn * 3.2, foot + sgn * half)), (max(e, e + d * 1.4), y, max(z + sgn * 3.2, foot + sgn * half)), 2.0); self.solid((min(e, e + d * 1.4), y - 0.4, min(z + sgn * 3.2, foot + sgn * half)), (max(e, e + d * 1.4), y, max(z + sgn * 3.2, foot + sgn * half)))
            # Rails round the landing, but where the stairs come up and where one steps on to the platform: it is seven metres down.
            def rail(ax, az, bx, bz):
                self.solid((min(ax, bx) - 0.04, y, min(az, bz) - 0.04), (max(ax, bx) + 0.04, y + 1.1, max(az, bz) + 0.04)); n = max(1, round(math.dist((ax, az), (bx, bz)) / 1.2))
                for high in (0.5, 1.0): s.rod(steel, (ax, y + high, az), (bx, y + high, bz), 0.025, 4)
                for k in range(n + 1): t = k / n; s.rod(steel, (ax + (bx - ax) * t, y, az + (bz - az) * t), (ax + (bx - ax) * t, y + 1.0, az + (bz - az) * t), 0.025, 4)
            inner, outer_ = z + sgn * 3.2, foot + sgn * half
            rail(e, z + sgn * 5.2, e, outer_); rail(e + d * 1.4, inner, e + d * 1.4, foot - sgn * half); rail(e, outer_, e + d * 1.4, outer_); rail(e, inner, e + d * 1.4, inner)
            for k in range(steps):
                a = e + d * (1.4 + run * k / steps); b = e + d * (1.4 + run * (k + 1) / steps); h = y - (y - KERB) * (k + 1) / steps
                s.box(wood, (min(a, b), h - 0.05, foot - half), (max(a, b), h, foot + half), 2.0); self.solid((min(a, b), h - 0.3, foot - half), (max(a, b), h, foot + half))
            for side in (-half, half):
                a, b = np.array((e + d * 1.4, y, foot + side)), np.array((e + d * (1.4 + run), KERB, foot + side)); s.rod(steel, a + (0, 0.95, 0), b + (0, 0.95, 0), 0.03, 5); w3 = np.array((0, 0.32, 0)); s.quad(steel, a - w3, b - w3, b, a, 2.0); s.quad(steel, b - w3, a - w3, a, b, 2.0)
                for k in range(9): c = a + (b - a) * k / 8; s.rod(steel, c, c + (0, 0.95, 0), 0.025, 4)
            for k in (0.35, 0.75):
                c = e + d * (1.4 + run * k); h = y - (y - KERB) * k - 0.4
                for side in (-half, half): s.box(steel, (c - 0.08, KERB, foot + side - 0.08), (c + 0.08, h, foot + side + 0.08), 2.0, 'b')
            self.marks.setdefault(name + ('N' if sgn < 0 else 'S'), (e + d * (1.4 + run + 1.5), foot))
        self.finish(s, name)

    # --- the edge of the world --------------------------------------------------------------------
    def river(self):
        """The Merrow and the East Channel, each between two walls of stone with a walk along each, and the bridges over them."""
        s = Shape()
        for k, r in enumerate(RIVERS): water = Shape(); self.channel(s, water, r); self.finish(water, f'RiverWater{k}')      # Each by itself: from between them one sees neither.
        self.finish(s, 'River')
    def channel(self, s, water, r):
        half = ROAD / 2; xw, xe = walls(r); north, south = -half - WALK, SIZE_Z + half; stone, cap, paving, steel = M['stone'], M['limestone'], M['paving'], M['steel']
        s.quad(stone, (xw, -4, south + 16), (xw, -4, NORTH - 40), (xw, KERB, NORTH - 40), (xw, KERB, south + 16), 4.0); s.quad(stone, (xe, -4, NORTH - 40), (xe, -4, south + 16), (xe, KERB, south + 16), (xe, KERB, NORTH - 40), 4.0)
        crossed = sorted(BRIDGES[r])
        def between(least, most, gaps):
            """The stretches from least to most that no gap takes away."""
            out, at = [], least
            for a, b in sorted(gaps):
                if a > at: out.append((at, min(a, most)))
                at = max(at, b)
            if at < most: out.append((at, most))
            return [(a, b) for a, b in out if b - a > 0.05]
        roads = [(street_z(j) - half, street_z(j) + half) for j in crossed]; decks = [(street_z(j) - half - WALK, street_z(j) + half + WALK) for j in crossed]
        for a, b, kerb in ((street_x(r) + half, xw, 'w'), (xe, street_x(r + 1) - half, 'e')):
            for z0, z1 in between(north, south, roads):          # The walk: paving at the height of a pavement, a kerb to the street.
                s.flat(paving, a, z0, b, z1, KERB, 3.0); self.solid((a, -1, z0), (b, KERB, z1)); x = a if kerb == 'w' else b
                p = [(x, -0.02, z0), (x, -0.02, z1), (x, KERB + 0.004, z1), (x, KERB + 0.004, z0)]; s.quad(cap, *(p if kerb == 'w' else [p[1], p[0], p[3], p[2]]), 2.0)
            for j in crossed:                                    # The road from the street to where the bridge begins, and the kerbs along it.
                zc = street_z(j); s.flat(M['asphalt' if j in MAIN_Z else 'setts'], a, zc - half, b, zc + half, 0.0, 4.0)
                s.quad(cap, (a, -0.02, zc - half), (b, -0.02, zc - half), (b, KERB + 0.004, zc - half), (a, KERB + 0.004, zc - half), 2.0); s.quad(cap, (b, -0.02, zc + half), (a, -0.02, zc + half), (a, KERB + 0.004, zc + half), (b, KERB + 0.004, zc + half), 2.0)
            wall = xw if kerb == 'w' else xe
            for z0, z1 in between(NORTH - 40, south + 16, [(z0 + 0.4, z1 - 0.4) for z0, z1 in decks]):   # And a parapet over the water, as high as one's belt.
                lo, hi = (wall - 0.35, wall) if kerb == 'w' else (wall, wall + 0.35); s.box(cap, (lo, KERB, z0), (hi, KERB + 1.0, z1), 2.0, 'b'); self.solid((lo, KERB, z0), (hi, KERB + 1.0, z1))
            for z in np.arange(north + 14, south - 6, 26.0):
                if all(abs(z - street_z(j)) > half + WALK + 3 for j in crossed): x = wall - 1.1 if kerb == 'w' else wall + 1.1; self.prop('lamp', x, float(z), 90 if kerb == 'w' else 270); self.lamps.append((x, float(z)))
        long = xe - xw; n = 18; thick = 0.72
        for j in crossed:
            # A bridge rises to its middle, so that the boats of the river go under it: level where it leaves the bank,
            # level at the top, and nowhere steeper than a lorry likes.
            zc = street_z(j); iron = r == RIVER and j == crossed[len(crossed) // 2]; road = M['asphalt' if j in MAIN_Z else 'setts']
            xs = [xw + long * k / n for k in range(n + 1)]; ys = [hump(k / n) for k in range(n + 1)]
            for (x0, y0), (x1, y1) in zip(zip(xs, ys), zip(xs[1:], ys[1:])):
                s.quad(road, (x0, y0, zc + half), (x1, y1, zc + half), (x1, y1, zc - half), (x0, y0, zc - half), 4.0)
                s.quad(stone, (x0, y0 - thick, zc - half - WALK), (x1, y1 - thick, zc - half - WALK), (x1, y1 - thick, zc + half + WALK), (x0, y0 - thick, zc + half + WALK), 4.0)
                self.slab((x0, y0, zc - half), (x0, y0, zc + half), (x1, y1, zc + half), (x1, y1, zc - half), True)
                for sgn in (-1, 1):
                    za, zb = sorted((zc + sgn * half, zc + sgn * (half + WALK))); out = zc + sgn * (half + WALK); inner = out - sgn * 0.4; k0, k1 = y0 + KERB, y1 + KERB
                    s.quad(paving, (x0, k0, zb), (x1, k1, zb), (x1, k1, za), (x0, k0, za), 3.0); self.slab((x0, k0, za), (x0, k0, zb), (x1, k1, zb), (x1, k1, za), True)
                    def face(z, lo0, lo1, hi0, hi1, looks, material, metres=2.0):      # A wall along the bridge that looks north (-1) or south (1).
                        p = [(x0, lo0, z), (x1, lo1, z), (x1, hi1, z), (x0, hi0, z)]; s.quad(material, *(p if looks > 0 else [p[1], p[0], p[3], p[2]]), metres)
                    face(zc + sgn * half, y0 - 0.02, y1 - 0.02, k0 + 0.004, k1 + 0.004, -sgn, cap)                      # The kerb,
                    face(inner, k0, k1, k0 + 1.0, k1 + 1.0, -sgn, cap); face(out, y0 - thick, y1 - thick, k0 + 1.0, k1 + 1.0, sgn, stone, 4.0)      # the parapet from within and the side of the bridge from without,
                    lo, hi = sorted((inner, out)); s.quad(cap, (x0, k0 + 1.0, hi), (x1, k1 + 1.0, hi), (x1, k1 + 1.0, lo), (x0, k0 + 1.0, lo), 2.0)      # and its top.
                    self.slab((x0, k0, inner), (x1, k1, inner), (x1, k1 + 1.0, inner), (x0, k0 + 1.0, inner), True)
            for sgn in (-1, 1):
                out = zc + sgn * (half + WALK)
                for t in (0.08, 0.5, 0.92): x = xw + long * t; self.prop('lamp', x, out - sgn * 1.0, 0 if sgn > 0 else 180, KERB + hump(t)); self.lamps.append((x, out - sgn * 1.0))
                if iron:      # The middle one of the Merrow is of iron: an arch on either side of the roadway, and what hangs from it.
                    za = zc + sgn * (half + 0.25); last = None
                    for k in range(17):
                        t = k / 16; x = xw + 2 + (long - 4) * t; top = KERB + 0.4 + 11.0 * 4 * t * (1 - t) + hump(t)
                        if last: s.rod(steel, last, (x, top, za), 0.16, 6)
                        if 0 < k < 16: s.rod(steel, (x, KERB + hump(t), za), (x, top, za), 0.05, 4)
                        last = (x, top, za)
            for t in (1 / 3, 2 / 3): x = xw + long * t; s.box(stone, (x - 1.4, -5, zc - half - WALK - 0.8), (x + 1.4, hump(t) - thick + 0.05, zc + half + WALK + 0.8), 3.0, 'tb')
            if iron:
                for k in range(1, 8): t = k / 8; x = xw + 2 + (long - 4) * t; y = KERB + 0.4 + 11.0 * 4 * t * (1 - t) + hump(t); s.rod(steel, (x, y, zc - half - 0.25), (x, y, zc + half + 0.25), 0.07, 4)
            self.marks[f'Bridge{j}' if r == RIVER else f'Bridge{j}East'] = ((xw + xe) / 2, zc)
        water.flat(SEA, xw, NORTH - 40, xe, south + 16.5, -0.55, 8.0)

    def cuts(self):
        """Where Market Street lies open below the ground, on its way down into the tunnel and up out of it: from where to where."""
        r = TUNNEL[0]; half = ROAD / 2
        return [(street_x(r - 1) + half + WALK, street_x(r) - half - WALK - 1.0), (street_x(r + 1) + half + WALK + 1.0, street_x(r + 2) - half - WALK)]
    def tunnel(self):
        """Market Street goes under the Merrow: down between walls from the crossing before the embankment, under the
        embankment and the river in a tube of concrete, and up again on the island."""
        r, j = TUNNEL; zc = street_z(j); half = ROAD / 2; s = Shape(); deep, high = 5.7, 3.8; stone, cap, concrete, road = M['stone'], M['limestone'], M['concrete'], M['asphalt']
        (xa, pw), (pe, xb) = self.cuts(); xw, xe = walls(r)      # Where it begins to go down, the two mouths, and where it is up again; level under the water.
        def floor(x):
            t = (x - xa) / (xw - xa) if x < xw else (xb - x) / (xb - xe) if x > xe else 1.0
            return -deep * 0.5 * (1 - math.cos(math.pi * min(max(t, 0.0), 1.0)))
        def roofed(x): return pw - 0.01 <= x <= pe + 0.01
        marks = sorted(set([xa, pw, xw, xe, pe, xb] + list(np.arange(xa, xb, 5.0))))
        for x0, x1 in zip(marks, marks[1:]):
            if x1 - x0 < 0.01: continue
            f0, f1 = floor(x0), floor(x1); inside = roofed((x0 + x1) / 2); c0, c1 = (f0 + high, f1 + high) if inside else (KERB, KERB); wall = concrete if inside else stone
            s.quad(road, (x0, f0, zc + half), (x1, f1, zc + half), (x1, f1, zc - half), (x0, f0, zc - half), 4.0); self.slab((x0, f0, zc - half), (x0, f0, zc + half), (x1, f1, zc + half), (x1, f1, zc - half), True)
            for sgn in (-1, 1):      # The walls, seen from the roadway.
                z = zc + sgn * half; p = [(x0, f0, z), (x1, f1, z), (x1, c1, z), (x0, c0, z)]; s.quad(wall, *(p if sgn < 0 else [p[1], p[0], p[3], p[2]]), 3.0); self.slab(*p, True)
            if inside: s.quad(concrete, (x0, c0, zc - half), (x1, c1, zc - half), (x1, c1, zc + half), (x0, c0, zc + half), 3.0)      # The roof, from below.
        # A lamp every dozen metres under the roof: it burns by day too.
        for x in np.arange(pw + 5.0, pe - 2.0, 12.0): y = floor(x) + high; s.box(LAMPGLASS, (x - 0.5, y - 0.12, zc - 0.25), (x + 0.5, y - 0.02, zc + 0.25), 1.0, 't'); self.tunnel_lamps.append((round(float(x), 2), round(y - 0.5, 2), zc))
        for (a, b), mouth, looks in (((xa, pw), pw, -1), ((pe, xb), pe, 1)):
            # Along the open way down a parapet on either side, and one across over the mouth, where the street above goes on.
            for sgn in (-1, 1): lo, hi = sorted((zc + sgn * half, zc + sgn * (half - 0.35))); s.box(cap, (a, KERB, lo), (b, KERB + 1.0, hi), 2.0, 'b'); self.solid((a, KERB, lo), (b, KERB + 1.0, hi))
            lo, hi = sorted((mouth, mouth - looks * 0.4)); s.box(cap, (lo, KERB, zc - half), (hi, KERB + 1.0, zc + half), 2.0, 'b'); self.solid((lo, KERB, zc - half), (hi, KERB + 1.0, zc + half))
            top = floor(mouth) + high; p = [(mouth, top, zc - half), (mouth, top, zc + half), (mouth, KERB, zc + half), (mouth, KERB, zc - half)]; s.quad(concrete, *(p if looks < 0 else [p[1], p[0], p[3], p[2]]), 3.0)
            board(s, 'tunnel', (mouth + looks * 0.02, zc), (top + KERB) / 2 + 0.1, (looks, 0), 9.0, 0.06)
            # And the street on top of the mouth, as far as the crossing: one walks over it.
            x0, x1 = sorted((mouth, street_x(r if looks < 0 else r + 1) + looks * half)); s.flat(M['setts'], x0, zc - half, x1, zc + half, 0.0, 4.0)
        s.flat(M['setts'], street_x(r - 1) + half, zc - half, xa, zc + half, 0.0, 4.0); s.flat(M['setts'], xb, zc - half, street_x(r + 2) - half, zc + half, 0.0, 4.0)
        self.marks.update(TunnelWest=(xa - 2.0, zc), TunnelEast=(xb + 2.0, zc)); self.finish(s, 'Tunnel')

    def around(self):
        s, rng, half = Shape(), random.Random(99), ROAD / 2; W, D = SIZE_X, SIZE_Z; quay = D + half + 16; banks = lands(-400, W + 400)
        for a, b in banks:
            s.flat(M['setts'], max(a, -half - 30), D + half, min(b, W + half + 30), quay, 0.0, 4.0); s.quad(M['stone'], (a, -4, quay), (b, -4, quay), (b, 0.0, quay), (a, 0.0, quay), 4.0); s.box(M['limestone'], (a, 0, quay - 0.6), (b, 0.28, quay), 2.0, 'b')
            self.solid((a, -4, quay - 0.6), (b, 1.2, quay + 0.4))
        for k in range(int((W - 8) // 16.4)):
            x = 8 + k * 16.4
            if not wet(x, 2): s.lathe(BLACK, [(0, 0.2), (0.5, 0.15), (0.6, 0.26), (0.72, 0.2), (0.74, 0)], 8, (x, 0, quay - 1.2))
        for k in range(int(W // 210) + 1):      # Piers of planks.
            x = 110 + k * 210
            if wet(x, 30) or wet(x + 14, 30): continue
            s.box(M['planks'], (x, -0.5, quay), (x + 14, 0.0, quay + 70), 3.0); self.solid((x, -2, quay), (x + 14, 0, quay + 70))
            for a in range(10):
                for b in (0.4, 13.6): s.lathe(M['planks'], [(-4, 0.25), (0.7, 0.22), (0.72, 0)], 7, (x + b, 0, quay + 3 + a * 7), 1.0)
        self.finish(s, 'Quay'); s = Shape()
        # The ground under everything, land by land; but not over the two ways down into the tunnel, which lie below it
        # and would be hidden by it from whoever looks down into them.
        zc = street_z(TUNNEL[1])
        for a, b in lands(-1600, W + 1600):
            cuts = sorted((max(c, a), min(d, b)) for c, d in self.cuts() if d > a and c < b)
            if not cuts: s.flat(M['yard'], a, NORTH, b, quay - 0.3, -0.05, 6.0); continue
            s.flat(M['yard'], a, NORTH, b, zc - half, -0.05, 6.0); s.flat(M['yard'], a, zc + half, b, quay - 0.3, -0.05, 6.0); at = a
            for c, d in cuts:
                if c > at: s.flat(M['yard'], at, zc - half, c, zc + half, -0.05, 6.0)
                at = d
            if at < b: s.flat(M['yard'], at, zc - half, b, zc + half, -0.05, 6.0)
        self.finish(s, 'Land'); s = Shape(); 
        for k, (a, b) in enumerate(zip(np.linspace(-900, W + 900, 7)[:-1], np.linspace(-900, W + 900, 7)[1:])): s.flat(Material(f'sea{k}', colour=SEA.colour, rough=SEA.rough, shine=SEA.shine), float(a), quay, float(b), D + 1500, -0.55, 8.0)      # In pieces, each of which fades into the sky behind it.
        self.finish(s, 'Sea')
        # To the north the town ends at a pavement, and the streets that go on leave it there; to the west and the east
        # streets go on with houses that nobody can reach.
        s = Shape(); gaps = [(street_x(i) - half, street_x(i) + half) for i in EXITS] + [(street_x(r) + half, street_x(r + 1) - half) for r in RIVERS]; at = -half - WALK
        for a, b in sorted(gaps) + [(W + half + WALK, 1e9)]:
            if a > at: s.box(M['slabs'], (at, -0.05, -half - WALK), (a, KERB, -half), 3.0, 'b'); self.solid((at, -1, -half - WALK), (a, KERB, -half))
            at = max(at, b)
        for i in EXITS: s.flat(M['asphalt'], street_x(i) - half, NORTH, street_x(i) + half, -half, 0.0, 4.0)
        self.finish(s, 'EdgeNorth')
        for name, outer in (('West', [(-half - WALK - 14, k * 22 - 60, 14, 22) for k in range(25)]), ('East', [(W + half + WALK, k * 22 - 60, 14, 22) for k in range(25)])):
            s = Shape()
            for x, z, w, d in outer:
                n = round(d / BAY) * BAY; style = rng.choice(STYLES['R'] + ['cream', 'works2'])
                House(s, x, z, x + 14, z + n, {'West': 'e', 'East': 'w'}[name], style, rng.choice(['homes1', 'homes2', 'homes4', 'shops2', 'gates2']), rng.randint(2, 5), SIDES[style], rng).build('')
            x0, x1 = (-half - WALK, -half) if name == 'West' else (W + half, W + half + WALK); s.box(M['slabs'], (x0, -0.05, -20), (x1, KERB, D + half), 3.0, 'b'); self.solid((x0, -1, -20), (x1, KERB, D + half)); e = x0 - 1 if name == 'West' else x1; self.solid((e, -1, -60), (e + 1, 20, D + 80))
            self.finish(s, 'Edge' + name)
        towers = {'W': Shape(), 'E': Shape()}    # Towers far behind, that the haze takes half of. Those of each side by themselves: a box round both would hold every lamp of the town.
        for _ in range(60):
            a = rng.uniform(-0.1, 1.25); side = rng.choice('WE'); far = rng.uniform(60, 260); s = towers[side]
            x, z = {'W': (-60 - far, a * D * 0.8), 'E': (W + 60 + far, a * D * 0.8)}[side]; w, d = rng.randint(6, 12) * BAY, rng.randint(6, 10) * BAY; f = rng.randint(4, 9)
            style = rng.choice(['stone', 'tower', 'brown', 'dark', 'yellow']); House(s, x, z, x + w, z + d, 'nsew', style, 'homes4', f, SIDES[style], rng).build()
        for side, s in towers.items(): self.finish(s, 'Skyline' + side)

    def build(self):
        from . import marks      # Which looks into this module itself.
        for j in range(ROWS):
            for i in range(COLUMNS): self.block(i, j)
        self.streets(); self.river(); self.tunnel(); self.tram(); self.elevated(); self.around(); self.pools(); self.settle(); marks.lay(self)
        for kind, x, y, z, _ in self.props:      # Nothing stands where cars drive.
            i, j = min(range(COLUMNS + 1), key=lambda k: abs(street_x(k) - x)), min(range(ROWS + 1), key=lambda k: abs(street_z(k) - z)); west = sum(x > street_x(k) for k in range(COLUMNS + 1)) - 1
            inside = -ROAD / 2 < x < SIZE_X + ROAD / 2 and -ROAD / 2 < z < SIZE_Z + ROAD / 2 and y < 1.5; paved = 0 <= west < COLUMNS and link(west, j) == '-' and (west, j) not in GREENS
            if inside and (abs(x - street_x(i)) < ROAD / 2 - 0.1 or paved and abs(z - street_z(j)) < ROAD / 2 - 0.1): raise SystemExit(f'a {kind} stands in the road, by the crossing {i}, {j}: {x}, {z}')
        return self
