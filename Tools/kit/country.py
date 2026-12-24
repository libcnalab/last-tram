"""The country north of Port Merrow: hills, a lake, woods, a road that goes round, a farm, a filling station.

Two kilometres square. The ground is a sheet of squares eight metres wide, cut into pieces so that only those before
the camera are drawn; the road lies on it and the ground is laid up to the road.
"""
import math, random
import numpy as np
from scipy import ndimage
from . import city, props, signs
from .city import BLACK, M, SIGNS, board
from .shapes import Material, Shape

CELL, SIDE = 8.0, 256          # Metres a square, squares a side.
SIZE = CELL * SIDE
PIECE = 16                      # Squares a side of a piece of ground.
WATER = -0.5
ROAD = 7.0
FARM, STATION = (150, 46.0), (430, 24.0)       # Which point of the road each is at, and how far to its right.
PADS = (FARM, STATION)
# Where the land lies in the world: its southern edge is the northern edge of the town, and the town in the middle of it.
OX, OZ = city.SIZE_X / 2 - SIZE / 2, city.NORTH - SIZE
RIVER_X = (city.RIVER_W + city.RIVER_E) / 2 - OX          # Where the river leaves the land for the town, in the land's own measure,
EXITS = [city.street_x(i) - OX for i in city.EXITS]        # and where the streets of the town become roads.
LAKE = (SIZE * 0.47, SIZE * 0.52)

def river_path():
    """The Merrow: out of the lake at its southern shore, southwards in two easy bends, into the town."""
    knots = np.array([(LAKE[0] + 60, LAKE[1] + 170), (LAKE[0] + 80, LAKE[1] + 330), (RIVER_X - 70, 1540), (RIVER_X - 20, 1760), (RIVER_X, 1930), (RIVER_X, SIZE + 90)], float); out = []
    for k in range(len(knots) - 1):
        a, b, c, d = knots[max(k - 1, 0)], knots[k], knots[k + 1], knots[min(k + 2, len(knots) - 1)]
        for t in np.linspace(0, 1, 30, endpoint=False): out.append(0.5 * ((2 * b) + (-a + c) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (-a + 3 * b - 3 * c + d) * t ** 3))
    return np.array(out + [knots[-1]])
def river_half(z): return 16.0 + 20.0 * np.clip((z - 1300.0) / 600.0, 0, 1)      # Half its width: a stream at the lake, a river at the town.

def heights(seed=31):
    """The land before the road: rolling, higher to the north-west, a basin with the lake to the south-east."""
    rng = np.random.default_rng(seed); n = SIDE + 1; h = np.zeros((n, n))
    for size, metres in ((40, 15.0), (18, 5.5), (8, 1.6), (3.5, 0.4)):      # How wide a rise is, in squares, and how high it stands.
        wave = ndimage.gaussian_filter(rng.standard_normal((n, n)), size, mode='reflect'); h += wave / wave.std() * metres
    z, x = np.mgrid[0:n, 0:n] / SIDE
    h += (0.5 - x) * 14 + (0.5 - z) * 8 + 24
    lake = np.exp(-(((x - 0.47) / 0.17) ** 2 + ((z - 0.52) / 0.15) ** 2)); h -= lake * 62      # In the middle of what the road goes round.
    return h

def road_path():
    """A loop of about four kilometres, round the middle of the land, never the same way for long."""
    rng = random.Random(8); points = []
    for k in range(14):
        a = 2 * math.pi * k / 14; r = SIZE * (0.3 + 0.07 * math.sin(a * 3 + 1) + rng.uniform(-0.03, 0.03))
        points.append((SIZE * 0.47 + r * math.cos(a) * 1.05, SIZE * 0.5 + r * math.sin(a) * 0.92))
    p = np.array(points); out = []
    for i in range(len(p)):      # Through all of them, softly.
        a, b, c, d = p[i - 1], p[i], p[(i + 1) % len(p)], p[(i + 2) % len(p)]
        for t in np.linspace(0, 1, 40, endpoint=False):
            out.append(0.5 * ((2 * b) + (-a + c) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (-a + 3 * b - 3 * c + d) * t ** 3))
    out = np.array(out); far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(np.vstack([out, out[:1]]), axis=0), axis=1))]); n = int(far[-1] / 5.0)
    closed = np.vstack([out, out[:1]]); return np.stack([np.interp(np.arange(n) * far[-1] / n, far, closed[:, c]) for c in range(2)], 1)

class Country:
    def __init__(self):
        self.h = heights(); self.path = road_path(); self.models, self.things, self.solids, self.marks, self.pads = [], [], [], {}, []
        n = SIDE + 1; gz, gx = np.mgrid[0:n, 0:n] * CELL
        # Towards the town the land comes down to the level of its streets; and the river cuts its bed through all of it.
        from scipy.spatial import cKDTree
        south = np.clip((gz - (SIZE - 200.0)) / 160.0, 0, 1); south = south * south * (3 - 2 * south); self.h = self.h * (1 - south) + (-0.02) * south
        self.river = river_path(); away, _ = cKDTree(self.river).query(np.stack([gx.ravel(), gz.ravel()], 1)); self.wet = away.reshape(n, n) - river_half(gz)
        bank = np.clip(self.wet / 34.0, 0, 1); bank = bank * bank * (3 - 2 * bank); bed = -3.2; self.h = np.where(self.h > bed, bed + (self.h - bed) * bank, self.h); carved = self.h.copy()
        # How far each corner of the ground is from the road, and how high the road is there.
        at = np.clip((self.path / CELL).astype(int), 0, SIDE); raw = self.h[at[:, 1], at[:, 0]]
        level = ndimage.uniform_filter1d(np.maximum(raw, 2.2), 31, mode='wrap'); self.level = level
        # The roads out of the town: from where each of its streets ends, northwards to the road round the lake.
        self.ways = []
        for ex in EXITS:
            southern = np.where(self.path[:, 1] > LAKE[1] + 200)[0]; to = int(southern[np.argmin(np.hypot(self.path[southern, 0] - ex, self.path[southern, 1] - (SIZE - 330)))]); end = self.path[to]
            knots = np.array([(ex, SIZE + 8), (ex, SIZE - 60), (ex + (end[0] - ex) * 0.35, SIZE - 60 + (end[1] - SIZE + 60) * 0.5), tuple(end)], float); line = []
            for k in range(len(knots) - 1):
                a, b, c, d = knots[max(k - 1, 0)], knots[k], knots[k + 1], knots[min(k + 2, len(knots) - 1)]
                for t in np.linspace(0, 1, 40, endpoint=False): line.append(0.5 * ((2 * b) + (-a + c) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (-a + 3 * b - 3 * c + d) * t ** 3))
            line = np.array(line + [knots[-1]]); far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]); count = int(far[-1] / 5.0)
            line = np.stack([np.interp(np.linspace(0, far[-1], count), far, line[:, c]) for c in range(2)], 1); far = np.linspace(0, far[-1], count)
            cell = np.clip((line / CELL).astype(int), 0, SIDE); high_ = ndimage.uniform_filter1d(np.maximum(self.h[cell[:, 1], cell[:, 0]], 0.3), 15, mode='nearest')
            town = np.clip((far - 20.0) / 90.0, 0, 1); join = np.clip((far[-1] - far) / 50.0, 0, 1); high_ = (high_ * town) * join + level[to] * (1 - join)
            self.ways.append((line, high_, to))
        for i, aside in PADS:          # Level ground, as high as the road beside it, where something is built.
            a, b = self.path[i - 1], self.path[i + 1]; way = (b - a) / np.linalg.norm(b - a); x, z = self.path[i] + np.array((-way[1], way[0])) * aside
            w = np.clip((70.0 - np.hypot(gx - x, gz - z)) / 26.0, 0, 1); w = w * w * (3 - 2 * w); self.h = level[i] * w + self.h * (1 - w); self.pads.append((float(x), float(z)))
        every = np.vstack([self.path] + [line for line, _, _ in self.ways]); levels = np.concatenate([level] + [high_ for _, high_, _ in self.ways])
        self.roads = cKDTree(every); near, which = self.roads.query(np.stack([gx.ravel(), gz.ravel()], 1)); near = near.reshape(n, n); high = levels[which].reshape(n, n)
        share = np.clip((near - 9.0) / 26.0, 0, 1); share = share * share * (3 - 2 * share)
        self.h = high * (1 - share) + self.h * share - (near < 9.0) * 0.12; self.near = near
        # But not where the river is: there the road goes over on a bridge, and the water under it.
        self.h = np.where(self.wet < 6.0, carved, self.h)
        reach, _ = cKDTree(self.river).query(self.path); self.bridge = [i for i in range(len(self.path)) if reach[i] < river_half(self.path[i, 1]) + 7.0]
    def height(self, x, z):
        fx, fz = np.clip(x / CELL, 0, SIDE - 1e-3), np.clip(z / CELL, 0, SIDE - 1e-3); i, j = int(fx), int(fz); u, v = fx - i, fz - j; h = self.h
        return float(h[j, i] * (1 - u) * (1 - v) + h[j, i + 1] * u * (1 - v) + h[j + 1, i] * (1 - u) * v + h[j + 1, i + 1] * u * v)
    def save(self, shape, name): shape.save('Country/' + name); self.models.append(name)

    def ground(self):
        gy, gx = np.gradient(self.h, CELL); steep = np.hypot(gx, gy); rng = np.random.default_rng(4)
        woods = ndimage.gaussian_filter(rng.standard_normal(self.h.shape), 9, mode='reflect'); woods /= woods.std(); self.woods = woods
        for pj in range(SIDE // PIECE):
            for pi in range(SIDE // PIECE):
                s = Shape(); used = False
                for j in range(pj * PIECE, (pj + 1) * PIECE):
                    for i in range(pi * PIECE, (pi + 1) * PIECE):
                        hs = [self.h[j, i], self.h[j, i + 1], self.h[j + 1, i + 1], self.h[j + 1, i]]
                        if max(hs) < WATER - 3: continue
                        slope = max(steep[j, i], steep[j + 1, i + 1]); low = min(hs)
                        field = (i // 11 * 7 + j // 8 * 13) % 10        # Strips of land, each sown with one thing.
                        kind = 'rock' if slope > 0.55 else 'mud' if low < -0.25 else 'forest' if woods[j, i] > 0.35 else 'wheat' if field < 2 and slope < 0.16 else 'plough' if field == 2 and slope < 0.16 else 'meadow' if (i // 3 + j // 5) % 7 else 'grass'
                        p = [(i * CELL, hs[0], j * CELL), ((i + 1) * CELL, hs[1], j * CELL), ((i + 1) * CELL, hs[2], (j + 1) * CELL), (i * CELL, hs[3], (j + 1) * CELL)]
                        nrm = []
                        for (a, b) in ((j, i), (j, i + 1), (j + 1, i + 1), (j + 1, i)): v = np.array((-gx[a, b], 1.0, -gy[a, b])); nrm.append(v / np.linalg.norm(v))
                        uv = [(q[0] / 5.0, q[2] / 5.0) for q in p]
                        s.soup(ground(kind), [p[k] for k in (0, 3, 2, 0, 2, 1)], [nrm[k] for k in (0, 3, 2, 0, 2, 1)], [uv[k] for k in (0, 3, 2, 0, 2, 1)]); used = True
                if used: self.save(s, f'Ground{pi:02d}{pj:02d}')
        s = Shape(); s.flat(Material('lake', colour=(0.03, 0.07, 0.08), rough=0.07), -600, -600, SIZE + 600, SIZE + 600, WATER, 8.0); self.save(s, 'Lake')
        s = Shape(); mid = SIZE / 2; rows = []          # Hills that close the view all round: one sheet, higher the farther it is.
        for r, base, more in ((SIZE * 0.7, -3.0, 0.0), (SIZE * 0.9, 22.0, 30.0), (SIZE * 1.15, 70.0, 70.0), (SIZE * 1.5, 150.0, 110.0)):
            rows.append([(mid + r * math.cos(a), base + more * (0.5 + 0.5 * math.sin(a * 5 + r * 0.01) * math.cos(a * 3)) * min(1.0, (abs(a - 1.5 * math.pi) < 1.9) + 0.0 + max(0.0, 1 - (abs(a - 1.5 * math.pi) - 1.9) * 3)), mid + r * math.sin(a)) for a in np.linspace(0.5 * math.pi + 0.55, 2.5 * math.pi - 0.55, 60)])
        s.grid(ground('forest'), rows, 60.0, inside=(mid, -90000, mid))
        self.save(s, 'Hills')

    def road(self):
        """The road itself, in pieces of a hundred metres: gravel, with a crown, and shoulders that go down to the ground."""
        n = len(self.path); step = 20
        for k in range(0, n, step):
            idx = [(k + i) % n for i in range(step + 1)]; s = Shape(); rows = []
            for i in idx:
                a, b = self.path[i - 1], self.path[(i + 1) % n]; way = (b - a) / np.linalg.norm(b - a); r = np.array((-way[1], way[0])); y = self.level[i]
                rows.append([(self.path[i, 0] + r[0] * d, y + up, self.path[i, 1] + r[1] * d) for d, up in ((-ROAD / 2 - 2.2, -0.5), (-ROAD / 2, 0.0), (-1.2, 0.07), (1.2, 0.07), (ROAD / 2, 0.0), (ROAD / 2 + 2.2, -0.5))])
            rows = np.array(rows); s.grid(Material('dirt', 'Ground/dirt', rough=1.0), rows[:, 1:5], 4.0, inside=(SIZE / 2, -9000, SIZE / 2)); s.grid(ground('mud'), rows[:, 0:2], 4.0, inside=(SIZE / 2, -9000, SIZE / 2)); s.grid(ground('mud'), rows[:, 4:6], 4.0, inside=(SIZE / 2, -9000, SIZE / 2))
            self.save(s, f'Road{k // step:03d}')
        dirt = Material('dirt', 'Ground/dirt', rough=1.0)
        for k, (line, high_, _) in enumerate(self.ways):
            s = Shape(); rows = []
            for i in range(len(line)):
                a, b = line[max(i - 1, 0)], line[min(i + 1, len(line) - 1)]; way = (b - a) / np.linalg.norm(b - a); r = np.array((-way[1], way[0])); y = high_[i] + 0.01
                rows.append([(line[i, 0] + r[0] * d, y + up, line[i, 1] + r[1] * d) for d, up in ((-ROAD / 2 - 2.2, -0.5), (-ROAD / 2, 0.0), (-1.2, 0.07), (1.2, 0.07), (ROAD / 2, 0.0), (ROAD / 2 + 2.2, -0.5))])
            rows = np.array(rows); s.grid(dirt, rows[:, 1:5], 4.0, inside=(SIZE / 2, -9000, SIZE / 2)); s.grid(ground('mud'), rows[:, 0:2], 4.0, inside=(SIZE / 2, -9000, SIZE / 2)); s.grid(ground('mud'), rows[:, 4:6], 4.0, inside=(SIZE / 2, -9000, SIZE / 2))
            self.save(s, f'Way{k}')
        # Where the road round the lake comes to the river: beams under it, piles in the water, a rail on either side.
        s = Shape(); wood = M['planks']
        for i in self.bridge:
            a, b = self.path[i - 1], self.path[(i + 1) % n]; way = (b - a) / np.linalg.norm(b - a); r = np.array((-way[1], way[0])); y = self.level[i]; x, z = self.path[i]
            for side in (-1, 1):
                p = np.array((x, 0, z)) + np.array((r[0], 0, r[1])) * side * (ROAD / 2 + 0.25); q = np.array((self.path[(i + 1) % n][0], 0, self.path[(i + 1) % n][1])) + np.array((r[0], 0, r[1])) * side * (ROAD / 2 + 0.25)
                s.rod(wood, p + (0, y, 0), p + (0, y + 1.0, 0), 0.07, 5)
                if (i + 1) % n in self.bridge:
                    for up in (0.5, 0.98): s.rod(wood, p + (0, y + up, 0), q + (0, self.level[(i + 1) % n] + up, 0), 0.05, 4)
                    s.rod(wood, p + (0, y - 0.25, 0), q + (0, self.level[(i + 1) % n] - 0.25, 0), 0.16, 4)
                if i % 2 == 0: s.rod(wood, p + (0, -4.0, 0), p + (0, y - 0.1, 0), 0.16, 6)
        if self.bridge: self.save(s, 'RoadBridge')
        # Poles with a wire along it, on the outer side.
        s = Shape(); last = None
        for i in range(0, n, 9):
            a, b = self.path[i - 1], self.path[(i + 1) % n]; way = (b - a) / np.linalg.norm(b - a); r = np.array((-way[1], way[0])); x, z = self.path[i] + r * (ROAD / 2 + 3.2); y = self.height(x, z)
            s.rod(M['planks'], (x, y - 0.3, z), (x, y + 7.0, z), 0.11, 6); s.rod(M['planks'], (x - way[0] * 0.9, y + 6.5, z - way[1] * 0.9), (x + way[0] * 0.9, y + 6.5, z + way[1] * 0.9), 0.05, 4)
            top = np.array((x, y + 6.6, z))
            if last is not None and np.linalg.norm(top - last) < 80:
                for side in (-0.8, 0.8):
                    o = np.array((way[0], 0, way[1])) * side; sag = (top + last) / 2 - (0, 0.5, 0)
                    s.rod(BLACK, last + o, sag + o, 0.012, 3); s.rod(BLACK, sag + o, top + o, 0.012, 3)
            last = top; self.solids.append(((x, y + 3.0, z), (0.3, 6.0, 0.3)))
        self.save(s, 'Poles')

    def spot(self, i, aside):
        """A place beside the road: at its point i, so far to the right of one who drives on. @return x, y, z in the land's own measure, and the heading along the road."""
        n = len(self.path); a, b = self.path[(i - 1) % n], self.path[(i + 1) % n]; way = (b - a) / np.linalg.norm(b - a); r = np.array((-way[1], way[0])); x, z = self.path[i % n] + r * aside
        return float(x), self.height(x, z), float(z), math.degrees(math.atan2(-way[0], -way[1]))
    def place(self, i, aside):
        """The same, as the world has it: where a scene puts something."""
        x, y, z, heading = self.spot(i, aside); return x + OX, y, z + OZ, heading

    def woods_and_fields(self):
        """Trees: near the road each is a thing of its own, which one can run into; the woods beyond stand in one model
        for each piece of land, plain firs of a few dozen triangles, thousands of them."""
        rng = random.Random(12); count = 0; far = {}
        for _ in range(60000):
            x, z = rng.uniform(30, SIZE - 30), rng.uniform(30, SIZE - 30); i, j = int(x / CELL), int(z / CELL); y = self.height(x, z); near = self.near[j, i]
            if near < 30: near = float(self.roads.query((x, z))[0])      # Near a road the distance is asked of the road itself, not of a corner of the ground eight metres off.
            if near < 11 or y < 0.8 or z > SIZE - 26: continue
            if any(math.hypot(x - px, z - pz) < 46 for px, pz in self.pads): continue
            dense = self.woods[j, i]; field = (i // 11 * 7 + j // 8 * 13) % 10 < 3
            if rng.random() > (0.5 if dense > 0.35 else 0.0 if field else 0.05 if dense > -0.4 else 0.008): continue
            if near < 70 and count < 2600:
                kind = rng.choice(['pine', 'pine', 'pine2', 'tree', 'tree2']) if dense > 0.35 else rng.choice(['tree', 'tree2', 'bush', 'pine'])
                self.things.append((kind, x, y - 0.1, z, rng.uniform(0, 360), rng.uniform(0.8, 1.35), bool(near < 26))); count += 1
            else: far.setdefault((int(x // (CELL * PIECE)), int(z // (CELL * PIECE))), []).append((x, y - 0.2, z, rng.uniform(0, 2 * math.pi), rng.uniform(8.0, 17.0), rng.random()))
        # One fir, a unit high; then all of a piece at once.
        one = Shape(); bark, green, pale = Material('bark', 'Ground/bark'), Material('needles', 'Ground/needles', rough=0.9), Material('needles2', 'Ground/needles', colour=(1.5, 1.6, 0.9), rough=0.9)
        one.lathe(bark, [(0.0, 0.022), (0.5, 0.012)], 4, metres=0.1); one.lathe(green, [(0.14, 0.2), (0.4, 0.08), (0.4, 0.15), (0.68, 0.05), (0.68, 0.1), (1.0, 0.004)], 6, metres=0.16)
        parts = {m: [np.vstack([p[k] for p in soups]) for k in range(3)] for m, soups in one.parts.items()}; total = 0
        for (pi, pj), trees in sorted(far.items()):
            s = Shape(); t = np.array(trees); c, sn = np.cos(t[:, 3])[:, None], np.sin(t[:, 3])[:, None]; tall = t[:, 4][:, None]; total += len(trees)
            for group, light in ((t[:, 5] < 0.7, False), (t[:, 5] >= 0.7, True)):
                if not group.any(): continue
                for m, (P, N, U) in parts.items():
                    turn = lambda V: np.stack([V[None, :, 0] * c[group] + V[None, :, 2] * sn[group], np.broadcast_to(V[None, :, 1], (int(group.sum()), len(V))), -V[None, :, 0] * sn[group] + V[None, :, 2] * c[group]], 2)
                    points = turn(P) * tall[group][:, :, None] * np.array((1.25, 1.0, 1.25)) + t[group][:, None, :3]
                    s.soup(pale if light and m is green else m, points.reshape(-1, 3), turn(N).reshape(-1, 3), np.tile(U, (int(group.sum()), 1)))
            self.save(s, f'Woods{pi:02d}{pj:02d}')
        self.trees = total
        # Fences along the road where fields lie beside it, and hay in the fields.
        s = Shape(); n = len(self.path); wood = M['planks']
        for side in (-1, 1):
            last = None
            for i in range(0, n, 1):
                a, b = self.path[i - 1], self.path[(i + 1) % n]; way = (b - a) / np.linalg.norm(b - a); x, z = self.path[i] + np.array((-way[1], way[0])) * side * (ROAD / 2 + 5.5); gi, gj = int(x / CELL), int(z / CELL)
                fenced = (gi // 11 * 7 + gj // 8 * 13) % 10 < 3 and self.woods[gj, gi] <= 0.35 and all(math.hypot(x - px, z - pz) > 60 for px, pz in self.pads) and (side > 0 or i % 9)
                if not fenced: last = None; continue
                y = self.height(x, z); post = np.array((x, y, z)); s.box(wood, (x - 0.06, y - 0.2, z - 0.06), (x + 0.06, y + 1.15, z + 0.06), 1.0, 'b')
                if last is not None:
                    for up in (0.5, 0.95): s.rod(wood, last + (0, up, 0), post + (0, up, 0), 0.035, 4)
                last = post
        hay = Material('hay', 'Ground/meadow', colour=(1.6, 1.3, 0.6)); rng = random.Random(4)
        for _ in range(4000):
            x, z = rng.uniform(40, SIZE - 40), rng.uniform(40, SIZE - 40); i, j = int(x / CELL), int(z / CELL)
            if (i // 11 * 7 + j // 8 * 13) % 10 >= 2 or self.woods[j, i] > 0.35 or self.near[j, i] < 14 or self.near[j, i] > 160 or rng.random() > 0.12: continue
            y = self.height(x, z)
            if y > 1.0: s.place((x, y, z), rng.uniform(0, 360)).lathe(hay, [(0.0, 0.0), (0.0, 0.8), (1.4, 0.8), (1.4, 0.0)], 9, (0, 0.8, 0), axis='x', metres=2.0)
        s.place(); self.save(s, 'Fences')

    def farm(self):
        """Ashdown Farm: a house, a barn and sheds on level ground beside the road, a fence, a sign."""
        x, y, z, heading = self.spot(*FARM); self.marks['farm'] = (x + OX, y, z + OZ); s = Shape(); c = city.City(); rng = random.Random(3)
        white, red = 'white', Material('barn', 'Facades/white', colour=(0.62, 0.16, 0.12))
        h = c.house(s, 'H', -9, -6, 1.24, 4.24, 'nsew', rng, 2, 'white', back='nsew'); c.gable(s, h)
        barn = city.House(s, 8, -10, 22.08, 4.08, 'nsew', 'white', 'homes3', 2, 'plaster', rng)
        for name, (a, b, out) in barn.edges().items():
            long = math.dist(a, b); p = lambda t, yy: (a[0] + (b[0] - a[0]) * t, yy, a[1] + (b[1] - a[1]) * t)
            s.quad(red, p(0, 0), p(1, 0), p(1, 8.0), p(0, 8.0), ((0, 1), (long / 10.24, 1), (long / 10.24, 0.2), (0, 0.2)))
        barn.top = 8.0; c.gable(s, barn); s.box(M['panel'], (13, 0, 4.08), (17, 3.6, 4.2), 2.0, 'b')
        s.flat(M['mud'], -16, -16, 30, 14, 0.02, 4.0)
        for a, b, cc, d in ((-16, -16, 30, -16), (30, -16, 30, 14), (-16, -16, -16, 14), (-16, 14, 2, 14), (9, 14, 30, 14)):
            nn = max(1, round(math.dist((a, b), (cc, d)) / 2.6))
            for k in range(nn + 1): t = k / nn; s.box(M['planks'], (a + (cc - a) * t - 0.06, 0, b + (d - b) * t - 0.06), (a + (cc - a) * t + 0.06, 1.2, b + (d - b) * t + 0.06), 1.0, 'b')
            for yy in (0.45, 0.95): s.rod(M['planks'], (a, yy, b), (cc, yy, d), 0.04, 4)
        for k in range(8): s.lathe(Material('hay', 'Ground/meadow', colour=(1.6, 1.3, 0.6)), [(0.0, 0.0), (0.0, 0.75), (1.3, 0.75), (1.3, 0.0)], 10, (24 + (k % 2) * 1.7, 0.76, -13 + (k // 2) * 1.5), axis='x', metres=2.0)
        for q in (-1.3, 1.3): s.rod(M['planks'], (5.5 + q, 0, 16.5), (5.5 + q, 3.4, 16.5), 0.09, 6)
        board(s, 'dairy', (5.5, 16.5), 2.6, (0, 1), 3.6, 0.06); self.save(s, 'Farm')
        self.things.append(('#Farm', x, y, z, heading, 1.0, False)); self.solids += [((x, y + 4, z), (40, 8, 30))] if False else []
        self.farm_solids = [(cc, ss) for cc, ss in c.colliders] + [((15.0, 4.0, -3.0), (14.1, 8.0, 14.1))]; self.farm_at = (x, y, z, heading)

    def station(self):
        """A filling station with a canopy and two pumps, a diner beside it, and cabins behind."""
        x, y, z, heading = self.spot(*STATION); self.marks['station'] = (x + OX, y, z + OZ); s = Shape(); c = city.City(); rng = random.Random(5)
        s.flat(M['yard'], -16, -13, 22, 12, 0.03, 3.0)
        h = c.house(s, 'H', -13, -9, -2.76, 1.24, 'nsew', rng, 1, 'cream', 'shops2'); c.gable(s, h); board(s, 'diner', (-7.9, 1.26), 4.3, (0, 1), 7.0, 0.1)
        for px in (3.0, 11.0):
            for pz in (-1.0, 5.0): s.box(M['plaster'], (px - 0.14, 0, pz - 0.14), (px + 0.14, 3.6, pz + 0.14), 1.0, 'b')
        s.box(M['plaster'], (1.6, 3.6, -2.4), (12.4, 3.95, 6.4), 2.0); red = Material('pump', colour=(0.5, 0.06, 0.04), rough=0.4, metal=0.3)
        for px in (5.2, 8.8):
            s.box(red, (px - 0.3, 0.12, 1.75), (px + 0.3, 1.5, 2.25), 1.0, 'b'); s.lathe(Material('pumpglass', colour=(0.9, 0.85, 0.7), rough=0.2, glow=(1.0, 0.85, 0.5)), [(1.5, 0.2), (1.9, 0.28), (2.2, 0.2), (2.3, 0.0)], 10, (px, 0, 2.0)); s.box(M['concrete'], (px - 0.9, 0, 1.4), (px + 0.9, 0.12, 2.6), 1.0, 'b')
        s.rod(BLACK, (15.5, 0, 9.0), (15.5, 6.2, 9.0), 0.1, 6); board(s, 'gas', (15.5, 9.0), 5.4, (0, 1), 3.0, 0.08); board(s, 'gas', (15.5, 8.84), 5.4, (0, -1), 3.0, 0.0)
        for k in range(3):
            cx = -10 + k * 9.5; cab = c.house(s, 'H', cx, -30, cx + 5.12, -24.88, 'nsew', rng, 1, 'green', 'homes3', back='nsew'); c.gable(s, cab)
        s.rod(M['planks'], (-13.5, 0, -18.0), (-13.5, 3.0, -18.0), 0.08, 6); board(s, 'motel', (-13.5, -18.0), 2.3, (0, 1), 3.0, 0.06)
        self.save(s, 'Station'); self.things.append(('#Station', x, y, z, heading, 1.0, False)); self.station_solids = list(c.colliders) + [((px, 0.8, 2.0), (0.7, 1.6, 0.6)) for px in (5.2, 8.8)]; self.station_at = (x, y, z, heading)

    def solid(self):
        """What stops things in all the country, as one model: the ground, the road on it, houses, poles, the trees by the road."""
        s = Shape(); plain = Material('solid', colour=(1.0, 0.2, 0.8)); n = SIDE + 1; gz, gx = np.mgrid[0:n, 0:n] * CELL
        P = np.stack([gx, self.h, gz], 2); a, b, c, d = P[:-1, :-1], P[:-1, 1:], P[1:, 1:], P[1:, :-1]
        tris = np.stack([a, d, c, a, c, b], 2).reshape(-1, 3); s.soup(plain, tris, np.tile((0.0, 1.0, 0.0), (len(tris), 1)), tris[:, [0, 2]] / 50.0)
        m = len(self.path); rows = []
        for i in list(range(m)) + [0]:
            p, q = self.path[i - 1], self.path[(i + 1) % m]; way = (q - p) / np.linalg.norm(q - p); r = np.array((-way[1], way[0])); y = self.level[i]
            rows.append([(self.path[i, 0] + r[0] * e, y + up, self.path[i, 1] + r[1] * e) for e, up in ((-ROAD / 2 - 2.2, -0.5), (-ROAD / 2, 0.0), (0.0, 0.07), (ROAD / 2, 0.0), (ROAD / 2 + 2.2, -0.5))])
        s.grid(plain, rows, 50.0, inside=(SIZE / 2, -9000, SIZE / 2))
        for line, high_, _ in self.ways:
            rows = []
            for i in range(len(line)):
                p, q = line[max(i - 1, 0)], line[min(i + 1, len(line) - 1)]; way = (q - p) / np.linalg.norm(q - p); r = np.array((-way[1], way[0])); y = high_[i] + 0.01
                rows.append([(line[i, 0] + r[0] * e, y + up, line[i, 1] + r[1] * e) for e, up in ((-ROAD / 2 - 2.2, -0.5), (-ROAD / 2, 0.0), (0.0, 0.07), (ROAD / 2, 0.0), (ROAD / 2 + 2.2, -0.5))])
            s.grid(plain, rows, 50.0, inside=(SIZE / 2, -9000, SIZE / 2))
        for (x, y, z), (w, h, dd) in self.solids: s.place().box(plain, (x - w / 2, y - h / 2, z - dd / 2), (x + w / 2, y + h / 2, z + dd / 2), 50.0)
        for kind, x, y, z, turn, size, near in self.things:
            if near and not kind.startswith('#') and kind != 'bush': s.place().box(plain, (x - 0.25, y, z - 0.25), (x + 0.25, y + 4.0, z + 0.25), 50.0)
        for (x, y, z, heading), boxes in ((self.farm_at, self.farm_solids), (self.station_at, self.station_solids)):
            for centre, extent in boxes: s.place((x, y, z), heading).box(plain, tuple(cc - e / 2 for cc, e in zip(centre, extent)), tuple(cc + e / 2 for cc, e in zip(centre, extent)), 50.0)
        s.place().save('Country/Solid')

    def build(self):
        self.ground(); self.road(); self.woods_and_fields(); self.farm(); self.station(); self.solid()
        self.marks['start'] = self.place(9, -0.2); self.marks['sign'] = self.place(0, ROAD / 2 + 2.6); self.marks['car'] = self.place(9, 1.7)      # One stands at the door of the car.
        return self

_ground = {}
def ground(name):
    if name not in _ground: _ground[name] = Material(name, 'Ground/' + name)
    return _ground[name]

def pines():
    """Firs: a trunk and five rings of boughs that hang, darker than the leaves of the town."""
    from .pictures import store
    rng = np.random.default_rng(2); a = np.zeros((256, 256, 3), np.float32) + np.array((0.07, 0.16, 0.09)); streak = ndimage.gaussian_filter(rng.standard_normal((256, 256)), (6, 0.7)); streak /= streak.std()
    store('Ground/needles.jpg', a * (1 + 0.45 * streak)[..., None])
    for name, seed, tall in (('Pine', 1, 13.0), ('Pine2', 2, 17.0)):
        s = Shape(); r = random.Random(seed); bark = Material('bark', 'Ground/bark'); green = Material('needles', 'Ground/needles', rough=0.9, two_sided=True)
        s.lathe(bark, [(0, 0.26), (tall * 0.5, 0.14), (tall * 0.96, 0.03)], 7, metres=1.0)
        for k in range(6):
            low = tall * (0.2 + k * 0.13); wide = (tall * 0.24) * (1 - k / 7.5) * r.uniform(0.9, 1.1)
            s.lathe(green, [(low - wide * 0.25, wide), (low + wide * 0.35, wide * 0.45), (low + wide * 1.0, 0.05)], 9, (r.uniform(-0.1, 0.1), 0, r.uniform(-0.1, 0.1)), metres=1.6)
        s.save('Props/' + name)

def beside(land, which, lx, lz, turn=0.0):
    """A place given as the farm or the station has it, in the land. @return x, y, z and a heading turned as much as it."""
    x, y, z, heading = land.farm_at if which == 'farm' else land.station_at; a = math.radians(heading); c, s_ = math.cos(a), math.sin(a)
    wx, wz = x + lx * c + lz * s_, z - lx * s_ + lz * c
    return wx + OX, y, wz + OZ, heading + turn

_made = []
def make():
    if _made: return _made[0]
    pines(); land = Country().build(); _made.append(land)
    from .project import ASSETS      # What an earlier making left that this one has not made: pieces of land that are under water now.
    keep = set(land.models) | {'Solid'}
    for file in (ASSETS / 'Models' / 'Country').iterdir():
        if file.name.split('.')[0] not in keep: file.unlink()
    props.KINDS.update(pine=('Models/Props/Pine.glb', (0.5, 4, 0.5), 420), pine2=('Models/Props/Pine2.glb', (0.5, 4, 0.5), 420))
    return land
