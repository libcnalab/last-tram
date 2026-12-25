"""The country north of Port Merrow: hills, a lake, woods, a road that goes round, a farm, a filling station.

Two kilometres square. The ground is a sheet of squares eight metres wide, cut into pieces so that only those before
the camera are drawn; the road lies on it and the ground is laid up to the road.
"""
import math, random
import numpy as np
from scipy import ndimage
from . import cards, city, fringe, ground as ground_, homestead, meadow, props, railway, signs
from .city import BLACK, M, SIGNS, board
from .facades import on_sheets
from .shapes import Material, Shape

CELL, SIDE = 8.0, 256          # Metres a square, squares a side.
SIZE = CELL * SIDE
PIECE = 16                      # Squares a side of a piece of ground.
WATER = -0.5
ROAD = 7.0
FARM, STATION = (150, 46.0), (430, 24.0)       # Which point of the road each is at, and how far to its right.
VILLAGE, SAWMILL, AIRFIELD = (600, 62.0), (540, 52.0), (690, 74.0)
PADS = ((*FARM, 70.0), (*STATION, 70.0), (*VILLAGE, 108.0), (*SAWMILL, 72.0), (*AIRFIELD, 120.0))      # And how far round it the ground is level.
# Where the land lies in the world: its southern edge is the northern edge of the town, and the town in the middle of it.
OX, OZ = city.SIZE_X / 2 - SIZE / 2, city.NORTH - SIZE
RIVER_X = (city.RIVER_W + city.RIVER_E) / 2 - OX          # Where the river leaves the land for the town, in the land's own measure,
RIVER2_X = sum(city.walls(city.RIVERS[1])) / 2 - OX         # where its other arm, the East Channel, does,
EXITS = [city.street_x(i) - OX for i in city.EXITS]        # and where the streets of the town become roads.
LAKE = (SIZE * 0.47, SIZE * 0.52)
# The roads that leave the one round the lake and come back to it further on: which of its points each begins and ends
# at, and through where it goes between, in the land's own measure. Hill Road climbs into the north-west and runs along
# the ridge; West Road goes out past the orchards; Quarry Road makes a turn through the stone country in the north-east.
BYWAYS = {'hill': (520, 650, ((430, 430), (370, 270), (540, 165), (790, 205), (1040, 150), (1235, 250), (1245, 400))),
          'west': (480, 330, ((330, 860), (165, 960), (110, 1160), (165, 1340), (300, 1450))),
          'quarry': (800, 735, ((1640, 700), (1800, 640), (1930, 520), (1900, 380), (1740, 330), (1560, 420), (1400, 560)))}
# What stands beside those roads: on which of them, at which of its points, how far to the right, and how far round it the ground is level.
BYSITES = {'signal': ('hill', 215, 30.0, 46.0), 'chapel': ('west', 100, 34.0, 46.0), 'quarry': ('quarry', 118, 58.0, 78.0)}

def river_path():
    """The Merrow: out of the lake at its southern shore, southwards in two easy bends, into the town."""
    knots = np.array([(LAKE[0] + 60, LAKE[1] + 170), (LAKE[0] + 80, LAKE[1] + 330), (RIVER_X - 70, 1540), (RIVER_X - 20, 1760), (RIVER_X, 1930), (RIVER_X, SIZE + 90)], float); out = []
    for k in range(len(knots) - 1):
        a, b, c, d = knots[max(k - 1, 0)], knots[k], knots[k + 1], knots[min(k + 2, len(knots) - 1)]
        for t in np.linspace(0, 1, 30, endpoint=False): out.append(0.5 * ((2 * b) + (-a + c) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (-a + 3 * b - 3 * c + d) * t ** 3))
    return np.array(out + [knots[-1]])
def arm_path():
    """The East Channel: it leaves the Merrow a furlong above the town and comes into it on the other side of the island."""
    knots = np.array([(RIVER_X - 34, 1700), (RIVER_X + 110, 1790), (RIVER2_X - 60, 1870), (RIVER2_X, 1950), (RIVER2_X, SIZE + 90)], float); out = []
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
        self.walkers = []      # Who goes to and fro out there: where from, how far in the world's measure, and who.
        self.sites, self.services, self.folk, self.lights = {}, [], [], []      # What is built where; where money buys something; who stands about; what burns by night.
        self.soups = []      # What stops things and is no box: triangles.
        self.beasts = []     # What lives out there: kind, skin, where, and how far it goes from there.
        self.spans = []      # Fences, span by span: kind, where its post stands, heading and pitch of the rails, and how much it is stretched.
        self.covered = []    # Where something is built or laid on the ground, a point for every step: no grass grows through it.
        self.turning = []    # Wheels that the wind turns: where their hubs are, which way they look, and how high over the ground.
        n = SIDE + 1; gz, gx = np.mgrid[0:n, 0:n] * CELL; self.h = self.h + railway.mound(gx, gz)
        # Towards the town the land comes down to the level of its streets; and the river cuts its bed through all of it.
        from scipy.spatial import cKDTree
        south = np.clip((gz - (SIZE - 200.0)) / 160.0, 0, 1); south = south * south * (3 - 2 * south); self.h = self.h * (1 - south) + (-0.02) * south
        self.river = np.vstack([river_path(), arm_path()]); away, _ = cKDTree(self.river).query(np.stack([gx.ravel(), gz.ravel()], 1)); self.wet = away.reshape(n, n) - river_half(gz)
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
        self.byways = {}
        for name, (start, end, through) in BYWAYS.items():
            knots = np.array([tuple(self.path[start]), *through, tuple(self.path[end])], float); line = []
            for k in range(len(knots) - 1):
                a, b, c, d = knots[max(k - 1, 0)], knots[k], knots[k + 1], knots[min(k + 2, len(knots) - 1)]
                for t in np.linspace(0, 1, 40, endpoint=False): line.append(0.5 * ((2 * b) + (-a + c) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (-a + 3 * b - 3 * c + d) * t ** 3))
            line = np.array(line + [knots[-1]]); far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]); count = int(far[-1] / 5.0)
            line = np.stack([np.interp(np.linspace(0, far[-1], count), far, line[:, c]) for c in range(2)], 1); far = np.linspace(0, far[-1], count)
            cell = np.clip((line / CELL).astype(int), 0, SIDE); high_ = ndimage.uniform_filter1d(np.maximum(self.h[cell[:, 1], cell[:, 0]], 2.2), 25, mode='nearest')
            # As high as the road round the lake where it leaves it and where it comes back to it; and nowhere steeper
            # than one in eleven, which is what a loaded lorry of the time went up: the hill is cut and filled for it.
            out, back = np.clip(far / 50.0, 0, 1), np.clip((far[-1] - far) / 50.0, 0, 1)
            for _ in range(60):
                high_ = level[start] * (1 - out) + (high_ * back + level[end] * (1 - back)) * out
                if np.abs(np.diff(high_)).max() / 5.0 < 0.09: break
                high_ = ndimage.uniform_filter1d(high_, 21, mode='nearest')
            self.ways.append((line, high_, end)); self.byways[name] = (line, high_)
        for i, aside, radius in PADS:  # Level ground, as high as the road beside it, where something is built.
            a, b = self.path[i - 1], self.path[i + 1]; way = (b - a) / np.linalg.norm(b - a); x, z = self.path[i] + np.array((-way[1], way[0])) * aside
            w = np.clip((radius - np.hypot(gx - x, gz - z)) / 26.0, 0, 1); w = w * w * (3 - 2 * w); self.h = level[i] * w + self.h * (1 - w); self.pads.append((float(x), float(z), radius))
        self.bysites = {}
        for name, (way, i, aside, radius) in BYSITES.items():
            line, high_ = self.byways[way]; a, b = line[i - 1], line[i + 1]; along = (b - a) / np.linalg.norm(b - a); x, z = line[i] + np.array((-along[1], along[0])) * aside
            w = np.clip((radius - np.hypot(gx - x, gz - z)) / 26.0, 0, 1); w = w * w * (3 - 2 * w); self.h = high_[i] * w + self.h * (1 - w); self.pads.append((float(x), float(z), radius))
            self.bysites[name] = (float(x), float(z), math.degrees(math.atan2(-along[0], -along[1])))
        every = np.vstack([self.path] + [line for line, _, _ in self.ways]); levels = np.concatenate([level] + [high_ for _, high_, _ in self.ways])
        self.roads = cKDTree(every); near, which = self.roads.query(np.stack([gx.ravel(), gz.ravel()], 1)); near = near.reshape(n, n); high = levels[which].reshape(n, n)
        share = np.clip((near - 9.0) / 26.0, 0, 1); share = share * share * (3 - 2 * share)
        self.h = high * (1 - share) + self.h * share - (near < 9.0) * 0.12; self.near = near
        self.rails = railway.Line(self.path, level); self.h = self.rails.lay(self.h, gx, gz, near)      # The railway, through all of it.
        # But not where the river is: there the road goes over on a bridge, and the water under it.
        self.h = np.where(self.wet < 6.0, carved, self.h)
        reach, _ = cKDTree(self.river).query(self.path); self.bridge = [i for i in range(len(self.path)) if reach[i] < river_half(self.path[i, 1]) + 7.0]
    def height(self, x, z): return self.height_of(self.h, x, z)
    def height_of(self, h, x, z):
        fx, fz = np.clip(x / CELL, 0, SIDE - 1e-3), np.clip(z / CELL, 0, SIDE - 1e-3); i, j = int(fx), int(fz); u, v = fx - i, fz - j
        return float(h[j, i] * (1 - u) * (1 - v) + h[j, i + 1] * u * (1 - v) + h[j + 1, i] * (1 - u) * v + h[j + 1, i + 1] * u * v)
    def save(self, shape, name): (on_sheets(shape) if name == 'Hills' else on_sheets(shape).finer()).save('Country/' + name); self.models.append(name)

    def unsown(self, x, z):
        """Whether nobody would sow here, since something is built: a village is not in a field of wheat. A farm may be, up to its fence."""
        return any(math.hypot(x - px, z - pz) < radius * (0.5 if k == 0 else 0.87) for k, (px, pz, radius) in enumerate(self.pads))
    def kind(self, i, j, h=None):
        """What grows on a square of the ground. @param h The ground as it was before, when that is what is asked."""
        h = self.h if h is None else h; woods = self.woods; a = h[max(j - 1, 0):j + 3, max(i - 1, 0):i + 3]; hs = [h[j, i], h[j, i + 1], h[j + 1, i + 1], h[j + 1, i]]
        gy, gx = np.gradient(a, CELL); steep = np.hypot(gx, gy); oj, oi = j - max(j - 1, 0), i - max(i - 1, 0); slope = max(steep[oj, oi], steep[oj + 1, oi + 1]); low = min(hs)
        if slope < 0.3 and low > 0.0 and self.unsown((i + 0.5) * CELL, (j + 0.5) * CELL): return 'meadow'      # All of one kind: no ragged edges over what is laid there.
        field = (i // 11 * 7 + j // 8 * 13) % 10        # Strips of land, each sown with one thing.
        return 'rock' if slope > 0.55 else 'mud' if low < -0.25 else 'forest' if woods[j, i] > 0.35 else 'wheat' if field < 2 and slope < 0.16 else 'plough' if field == 2 and slope < 0.16 else 'meadow' if (i // 3 + j // 5) % 7 else 'grass'
    def ground(self):
        gy, gx = np.gradient(self.h, CELL); rng = np.random.default_rng(4)
        woods = ndimage.gaussian_filter(rng.standard_normal(self.h.shape), 9, mode='reflect'); woods /= woods.std(); self.woods = woods
        for pj in range(SIDE // PIECE):
            for pi in range(SIDE // PIECE):
                s = Shape(); used = False
                for j in range(pj * PIECE, (pj + 1) * PIECE):
                    for i in range(pi * PIECE, (pi + 1) * PIECE):
                        hs = [self.h[j, i], self.h[j, i + 1], self.h[j + 1, i + 1], self.h[j + 1, i]]
                        if max(hs) < WATER - 3: continue
                        kind = self.kind(i, j)
                        p = [(i * CELL, hs[0], j * CELL), ((i + 1) * CELL, hs[1], j * CELL), ((i + 1) * CELL, hs[2], (j + 1) * CELL), (i * CELL, hs[3], (j + 1) * CELL)]
                        nrm = []
                        for (a, b) in ((j, i), (j, i + 1), (j + 1, i + 1), (j + 1, i)): v = np.array((-gx[a, b], 1.0, -gy[a, b])); nrm.append(v / np.linalg.norm(v))
                        uv = [(q[0] / 5.0, q[2] / 5.0) for q in p]
                        s.soup(ground(kind), [p[k] for k in (0, 3, 2, 0, 2, 1)], [nrm[k] for k in (0, 3, 2, 0, 2, 1)], [uv[k] for k in (0, 3, 2, 0, 2, 1)]); used = True
                if used: self.save(s, f'Ground{pi:02d}{pj:02d}')
        # Water only where the ground is lower than it, and in pieces like the ground: what is hidden or far is not mirrored in it, and one sheet under all the country is never hidden.
        lake = Material('lake', colour=(0.045, 0.085, 0.085), rough=0.14, shine=0.75); step = 4
        for pj in range(SIDE // (2 * PIECE)):
            for pi in range(SIDE // (2 * PIECE)):
                s = Shape()
                for j in range(pj * 2 * PIECE, (pj + 1) * 2 * PIECE, step):
                    wet = [i for i in range(pi * 2 * PIECE, (pi + 1) * 2 * PIECE, step) if self.h[max(j - 1, 0):j + step + 2, max(i - 1, 0):i + step + 2].min() < WATER + 0.1]
                    for i in wet: s.flat(lake, i * CELL, j * CELL, (i + step) * CELL, (j + step) * CELL + (1.0 if j + step == SIDE else 0.0), WATER, 8.0)
                if s.parts: self.save(s, f'Lake{pi:02d}{pj:02d}')
        s = Shape()
        for x0, z0, x1, z1 in ((-600, -600, SIZE + 600, 0), (-600, 0, 0, SIZE + 1.0), (SIZE, 0, SIZE + 600, SIZE + 1.0)): s.flat(lake, x0, z0, x1, z1, WATER, 8.0)
        self.save(s, 'LakeBeyond')      # As far as the town and no farther: under it Market Street goes down into the tunnel, and that is dry.
        # Hills that close the view all round: one sheet, higher the farther it is, which comes down to the water at both its ends.
        s = Shape(); mid = SIZE / 2; rows = []; ends = 0.5 * math.pi + 0.45, 2.5 * math.pi - 0.45
        rise = lambda a: 0.5 - 0.5 * math.cos(math.pi * min(1.0, min(a - ends[0], ends[1] - a) / 0.75))
        for r, base, more in ((SIZE * 0.7, -3.0, 0.0), (SIZE * 0.9, 22.0, 30.0), (SIZE * 1.15, 70.0, 70.0), (SIZE * 1.5, 150.0, 110.0)):
            back = lambda a: min(1.0, (abs(a - 1.5 * math.pi) < 1.9) + max(0.0, 1 - (abs(a - 1.5 * math.pi) - 1.9) * 3))
            rows.append([(mid + r * math.cos(a), -3.0 + (3.0 + base + more * (0.5 + 0.5 * math.sin(a * 5 + r * 0.01) * math.cos(a * 3)) * back(a)) * rise(a), mid + r * math.sin(a)) for a in np.linspace(*ends, 60)])
        # Each few degrees of them are a thing of their own: they fade into the sky behind them, and that is not of one colour.
        for k in range(0, 59, 3): s.grid(Material(f'forest{k:02d}', 'Ground/forest'), [row[k:k + 4] for row in rows], 60.0, inside=(mid, -90000, mid))
        self.save(s, 'Hills')

    def surface(self, s, rows, along):
        """The road between its shoulders. @param rows Its cross sections. @param along How far along the road each is, in lengths of its picture."""
        P = np.asarray(rows, float); wide = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P[0], axis=0), axis=1))]); wide /= wide[-1]; N = np.cross(np.gradient(P, axis=1), np.gradient(P, axis=0)); N /= np.linalg.norm(N, axis=2, keepdims=True); N = np.where(N[..., 1:2] < 0, -N, N); pts, nrm, tex = [], [], []
        for i in range(len(P) - 1):
            for j in range(P.shape[1] - 1):
                q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
                if np.cross(P[q[1]] - P[q[0]], P[q[3]] - P[q[0]])[1] < 0: q = q[::-1]
                for k in (0, 1, 2, 0, 2, 3): pts.append(P[q[k]]); nrm.append(N[q[k]]); tex.append((wide[q[k][1]], along[q[k][0]]))
        s.soup(Material('road', 'Ground/road', rough=1.0), pts, nrm, tex)

    def road(self):
        """The road itself, in pieces of a hundred metres: gravel, with a crown, and shoulders that go down to the ground."""
        n = len(self.path); step = 20; far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(np.vstack([self.path, self.path[:1]]), axis=0), axis=1))]); far *= round(far[-1] / ground_.LONG) / far[-1]      # A whole number of pictures goes round the lake.
        for k in range(0, n, step):
            idx = [(k + i) % n for i in range(step + 1)]; s = Shape(); rows = []
            for i in idx:
                a, b = self.path[i - 1], self.path[(i + 1) % n]; way = (b - a) / np.linalg.norm(b - a); r = np.array((-way[1], way[0])); y = self.level[i]
                rows.append([(self.path[i, 0] + r[0] * d, y + up, self.path[i, 1] + r[1] * d) for d, up in ((-ROAD / 2 - 2.2, -0.5), (-ROAD / 2, 0.0), (-1.2, 0.07), (1.2, 0.07), (ROAD / 2, 0.0), (ROAD / 2 + 2.2, -0.5))])
            rows = np.array(rows); self.surface(s, rows[:, 1:5], [far[k + i] if k + i <= n else far[-1] + far[k + i - n] for i in range(step + 1)]); s.grid(ground('mud'), rows[:, 0:2], 4.0, inside=(SIZE / 2, -9000, SIZE / 2)); s.grid(ground('mud'), rows[:, 4:6], 4.0, inside=(SIZE / 2, -9000, SIZE / 2))
            self.save(s, f'Road{k // step:03d}')
        for k, (line, high_, _) in enumerate(self.ways):
            s = Shape(); rows = []
            for i in range(len(line)):
                a, b = line[max(i - 1, 0)], line[min(i + 1, len(line) - 1)]; way = (b - a) / np.linalg.norm(b - a); r = np.array((-way[1], way[0])); y = high_[i] + 0.01
                rows.append([(line[i, 0] + r[0] * d, y + up, line[i, 1] + r[1] * d) for d, up in ((-ROAD / 2 - 2.2, -0.5), (-ROAD / 2, 0.0), (-1.2, 0.07), (1.2, 0.07), (ROAD / 2, 0.0), (ROAD / 2 + 2.2, -0.5))])
            rows = np.array(rows); self.surface(s, rows[:, 1:5], np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]) / ground_.LONG); s.grid(ground('mud'), rows[:, 0:2], 4.0, inside=(SIZE / 2, -9000, SIZE / 2)); s.grid(ground('mud'), rows[:, 4:6], 4.0, inside=(SIZE / 2, -9000, SIZE / 2))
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
        # And along the roads that leave it: the wire goes where the mast, the chapel and the quarry are.
        for line, _ in self.byways.values():
            last = None
            for i in range(6, len(line) - 6, 9):
                a, b = line[i - 1], line[i + 1]; way = (b - a) / np.linalg.norm(b - a); r = np.array((-way[1], way[0])); x, z = line[i] + r * (ROAD / 2 + 3.2); y = self.height(x, z)
                if any(math.hypot(x - px, z - pz) < radius * 0.7 for px, pz, radius in self.pads): last = None; continue      # Not across what is built.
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
        for each piece of land, two cards each, thousands of them."""
        rng = random.Random(12); count = 0; far = {}
        for _ in range(60000):
            x, z = rng.uniform(30, SIZE - 30), rng.uniform(30, SIZE - 30); i, j = int(x / CELL), int(z / CELL); y = self.height(x, z); near = self.near[j, i]
            if near < 30: near = float(self.roads.query((x, z))[0])      # Near a road the distance is asked of the road itself, not of a corner of the ground eight metres off.
            if near < 11 or y < 0.8 or z > SIZE - 26: continue
            if any(math.hypot(x - px, z - pz) < reach - 24 for px, pz, reach in self.pads): continue
            dense = self.woods[j, i]; field = (i // 11 * 7 + j // 8 * 13) % 10 < 3
            if rng.random() > (0.5 if dense > 0.35 else 0.0 if field else 0.05 if dense > -0.4 else 0.008): continue
            if near < 70 and count < 2600:
                kind = rng.choice(['pine', 'pine', 'pine2', 'tree', 'tree2']) if dense > 0.35 else rng.choice(['tree', 'tree2', 'bush', 'pine'])
                one = (kind, x, y - 0.1, z, rng.uniform(0, 360), rng.uniform(0.8, 1.35), bool(near < 26)); count += 1
                if self.rails.away(x, z) > 10.0: self.things.append(one)      # None on the railway; the others stand where they would without it.
            else:
                one = (x, y - 0.2, z, rng.uniform(0, 2 * math.pi), rng.uniform(8.0, 17.0), rng.random())
                along = self.rails.away(x, z)
                if 10.0 < along < 45.0: self.things.append((('pine', 'pine2', 'tree', 'tree2')[int(one[5] * 3.99)], x, y, z, math.degrees(one[3]), 0.7 + (one[4] - 8.0) / 15.0, along < 20.0))      # By the railway one walks too.
                elif along > 10.0: far.setdefault((int(x // (CELL * PIECE)), int(z // (CELL * PIECE))), []).append(one)
        # Every tree a pair of cards; all of a piece at once.
        parts = {name: cards.soup(name) for name in cards.TREES}; solid = {name: cards.outline(name) for name in cards.TREES}; total = 0
        for (pi, pj), trees in sorted(far.items()):
            s, dark = Shape(), Shape(); t = np.array(trees); c, sn = np.cos(t[:, 3])[:, None], np.sin(t[:, 3])[:, None]; total += len(trees)
            for name, low, high in (('Pine', 0.0, 0.42), ('Pine2', 0.42, 0.72), ('Tree', 0.72, 0.87), ('Tree2', 0.87, 1.01)):
                group = (t[:, 5] >= low) & (t[:, 5] < high); count = int(group.sum())
                if not count: continue
                P, N, U = parts[name]; size = t[group, 4] / 13.0 if name.startswith('Pine') else 0.75 + t[group, 4] / 30.0
                turn = lambda V: np.stack([V[None, :, 0] * c[group] + V[None, :, 2] * sn[group], np.broadcast_to(V[None, :, 1], (count, len(V))), -V[None, :, 0] * sn[group] + V[None, :, 2] * c[group]], 2)
                s.soup(cards.CARD, (turn(P) * size[:, None, None] + t[group][:, None, :3]).reshape(-1, 3), turn(N).reshape(-1, 3), np.tile(U, (count, 1)))
                shut = (turn(solid[name]) * size[:, None, None] + t[group][:, None, :3]).reshape(-1, 3); dark.soup(cards.SOLID, shut, np.tile((0.0, 1.0, 0.0), (len(shut), 1)), np.zeros((len(shut), 2)))
            self.save(s, f'Woods{pi:02d}{pj:02d}'); dark.save(f'Country/Woods{pi:02d}{pj:02d}Shade')
        self.trees = total
        # Fences along the road where fields lie beside it, and hay in the fields.
        s = Shape(); n = len(self.path)
        for side in (-1, 1):
            run = []
            for i in range(0, n, 1):
                a, b = self.path[i - 1], self.path[(i + 1) % n]; way = (b - a) / np.linalg.norm(b - a); x, z = self.path[i] + np.array((-way[1], way[0])) * side * (ROAD / 2 + 5.5); gi, gj = int(x / CELL), int(z / CELL)
                fenced = (gi // 11 * 7 + gj // 8 * 13) % 10 < 3 and self.woods[gj, gi] <= 0.35 and all(math.hypot(x - px, z - pz) > reach - 10 for px, pz, reach in self.pads) and (side > 0 or i % 9) and self.rails.away(x, z) > 7.0
                if fenced: run.append((x, z)); continue
                self.fence('Rails', run); run = []
            self.fence('Rails', run)
        hay = Material('hay', 'Ground/meadow', colour=(3.4, 1.95, 2.6)); rng = random.Random(4)
        for _ in range(4000):
            x, z = rng.uniform(40, SIZE - 40), rng.uniform(40, SIZE - 40); i, j = int(x / CELL), int(z / CELL)
            if (i // 11 * 7 + j // 8 * 13) % 10 >= 2 or self.woods[j, i] > 0.35 or self.near[j, i] < 14 or self.near[j, i] > 160 or rng.random() > 0.12 or self.unsown(x, z): continue
            y = self.height(x, z)
            turn = rng.uniform(0, 360) if y > 1.0 else 0.0
            if y > 1.0 and self.rails.away(x, z) > 9.0: s.place((x, y, z), turn).lathe(hay, [(0.0, 0.0), (0.0, 0.8), (1.4, 0.8), (1.4, 0.0)], 9, (0, 0.8, 0), axis='x', metres=2.0)
        s.place(); self.save(s, 'Hay')

    def farm(self):
        """Ashdown Farm: a house, a barn and sheds on level ground beside the road, a fence, a sign."""
        x, y, z, heading = self.spot(*FARM); self.marks['farm'] = (x + OX, y, z + OZ); s = Shape(); c = city.City(); rng = random.Random(3)
        self.folk += [(self.within((x, y, z, heading), 4.0, 9.0, 150), 'Man4', 'Wait'), (self.within((x, y, z, heading), 20.0, 7.0, -90), 'Man6', 'Smoke')]
        stops = homestead.farmhouse(s, rng) + homestead.barn(s, 8, -10, 22, 4) + homestead.silo(s, 26.2, -4.0) + homestead.tower(s, -13.0, -11.5) + homestead.privy(s, -13.2, -4.0) + homestead.coop(s, -12.6, 8.0)
        for cx, cz in ((2.0, 5.6), (2.45, 5.75), (2.15, 6.05)): homestead.can(s, cx, cz)
        self.turning.append((*self.within((x, y, z, heading), -13.0, -11.1)[:3], heading, 10.7))
        s.flat(M['mud'], -16, -16, 30, 14, 0.07, 4.0)
        for a, b, cc, d in ((-16, -16, 30, -16), (30, -16, 30, 14), (-16, -16, -16, 14), (-16, 14, 2, 14), (9, 14, 30, 14)):
            self.fenced((x, y, z, heading), 'Rails', (a, b), (cc, d))
        for k in range(8): s.lathe(Material('hay', 'Ground/meadow', colour=(3.4, 1.95, 2.6)), [(0.0, 0.0), (0.0, 0.75), (1.3, 0.75), (1.3, 0.0)], 10, (24 + (k % 2) * 1.7, 0.76, -13 + (k // 2) * 1.5), axis='x', metres=2.0)
        # A lane from the road to the gate, with the farm's name where it begins.
        s.flat(Material('dirt', 'Ground/dirt', rough=1.0), -43.0, 17.4, 8.0, 21.4, 0.06, 4.0); s.flat(Material('dirt', 'Ground/dirt', rough=1.0), 3.0, 13.6, 8.0, 17.4, 0.06, 4.0)
        for q in (-1.3, 1.3): s.rod(M['planks'], (-36.0 + q, 0, 24.0), (-36.0 + q, 3.4, 24.0), 0.09, 6)
        for face in (1, -1): board(s, 'dairy', (-36.0, 24.0 + face * 0.1), 2.6, (0, face), 3.6, 0.05)
        # The pasture beyond the lane, and a paddock beside the barn.
        at = (x, y, z, heading); self.pasture(at, -16.0, 25.0, 34.0, 60.0); self.pasture(at, 34.0, -14.0, 58.0, 14.0)
        s.lathe(M['planks'], [(0.0, 0.9), (0.6, 1.0), (0.6, 0.9), (0.45, 0.88), (0.45, 0.0)], 12, (30.0, 0, 28.5), 2.0); homestead.trough(s, 36.0, 0.0)
        for k, (bx, bz) in enumerate(((-6, 34), (0, 41), (6, 36), (12, 46), (18, 39), (24, 50), (9, 53), (-9, 50))): self.beasts.append(('Cow', 'Cow2' if k in (2, 5) else 'Cow', self.within(at, bx, bz, k * 77.0), 9.0))
        for bx, bz, turn in ((42, -5, 40), (49, 5, 200)): self.beasts.append(('Horse', None, self.within(at, bx, bz, turn), 8.0))
        for k in range(9): self.beasts.append(('Hen', 'Hen2' if k % 3 == 0 else None, self.within(at, -11.5 + (k % 3) * 1.9, 9.6 + (k // 3) * 1.3, k * 53.0), 3.0))
        self.beasts.append(('Dog', None, self.within(at, 4.0, 7.0, -30.0), 5.0)); self.drape(s, (x, y, z, heading)); self.save(s, 'Farm')
        self.things.append(('#Farm', x, y, z, heading, 1.0, False)); self.solids += [((x, y + 4, z), (40, 8, 30))] if False else []
        self.farm_solids = stops; self.farm_at = (x, y, z, heading)

    def station(self):
        """A filling station with a canopy and two pumps, a diner beside it, and cabins behind."""
        x, y, z, heading = self.spot(*STATION); self.marks['station'] = (x + OX, y, z + OZ); s = Shape(); c = city.City(); rng = random.Random(5)
        self.services.append(('fuel', *self.within((x, y, z, heading), 7.0, 4.6)[:3], 9.0)); self.folk.append((self.within((x, y, z, heading), 1.0, 3.4, 90), 'Man2', 'Wait'))
        s.flat(M['court'], -16, -13, 22, 12, 0.03, 6.0)
        c.colliders += homestead.store(s, -13.0, -9.0, -2.76, 1.24, rng, 'cream', 'diner', 'diner', False)
        for px in (3.0, 11.0):
            for pz in (-1.0, 5.0): s.box(M['plaster'], (px - 0.14, 0, pz - 0.14), (px + 0.14, 3.6, pz + 0.14), 1.0, 'b')
        s.box(M['plaster'], (1.6, 3.6, -2.4), (12.4, 3.95, 6.4), 2.0); red = Material('pump', colour=(0.5, 0.06, 0.04), rough=0.4, metal=0.3)
        for px in (5.2, 8.8):
            s.box(red, (px - 0.3, 0.12, 1.75), (px + 0.3, 1.5, 2.25), 1.0, 'b'); s.lathe(Material('pumpglass', colour=(0.9, 0.85, 0.7), rough=0.2, glow=(1.0, 0.85, 0.5)), [(1.5, 0.2), (1.9, 0.28), (2.2, 0.2), (2.3, 0.0)], 10, (px, 0, 2.0)); s.box(M['concrete'], (px - 0.9, 0, 1.4), (px + 0.9, 0.12, 2.6), 1.0, 'b')
        s.rod(BLACK, (15.5, 0, 9.0), (15.5, 6.2, 9.0), 0.1, 6); board(s, 'gas', (15.5, 9.06), 5.4, (0, 1), 3.0, 0.06); board(s, 'gas', (15.5, 8.94), 5.4, (0, -1), 3.0, 0.06)
        for k in range(3):
            c.colliders += homestead.cottage(s, -7.4 + k * 9.5, -27.4, rng, 'sage', 2)
        s.rod(M['planks'], (-13.5, 0, -18.0), (-13.5, 3.0, -18.0), 0.08, 6); board(s, 'motel', (-13.5, -17.93), 2.3, (0, 1), 3.0, 0.06)
        self.station_solids = self.drape(s, (x, y, z, heading), list(c.colliders) + [((px, 0.8, 2.0), (0.7, 1.6, 0.6)) for px in (5.2, 8.8)]); self.save(s, 'Station'); self.things.append(('#Station', x, y, z, heading, 1.0, False)); self.station_at = (x, y, z, heading)

    def fence(self, kind, corners, ends=True):
        """A fence from corner to corner, span by span, so that it follows the ground and a car can break one out of it. @param corners In the land's own measure."""
        places = []
        for (a, b), (c, d) in zip(corners, corners[1:]):
            n = max(1, round(math.dist((a, b), (c, d)) / homestead.SPAN[kind])); places += [(a + (c - a) * k / n, b + (d - b) * k / n) for k in range(n)]
        if len(corners) < 2: return
        places.append(corners[-1]); stand = [(x + OX, float(self.lie(x, z)), z + OZ) for x, z in places]
        for (x, y, z), (tx, ty, tz) in zip(stand, stand[1:]):
            far = math.dist((x, z), (tx, tz))
            if abs(ty - y) > far * 0.45: self.spans.append(('PalePost' if kind == 'Pales' else 'Post', x, y, z, 0.0, 0.0, 1.0)); continue      # Nobody fences a cliff.
            self.spans.append((kind, x, y, z, math.degrees(math.atan2(x - tx, z - tz)), math.degrees(math.atan2(ty - y, far)), math.hypot(far, ty - y) / homestead.SPAN[kind]))
        if ends: self.spans.append(('PalePost' if kind == 'Pales' else 'Post', *stand[-1], 0.0, 0.0, 1.0))
    def fenced(self, at, kind, *corners, ends=True):
        """The same on a site, in the site's measure."""
        self.fence(kind, [(x - OX, z - OZ) for x, _, z, _ in (self.within(at, lx, lz) for lx, lz in corners)], ends)
    def pasture(self, at, x0, z0, x1, z1): self.fenced(at, 'Rails3', (x0, z0), (x1, z0), (x1, z1), (x0, z1), (x0, z0), ends=False)
    def within(self, at, lx, lz, turn=0.0):
        """A place given as something built has it: so far along the road from its middle, so far towards the road. @return x, y, z on the ground as the world has them, and a heading."""
        x, y, z, heading = at; a = math.radians(heading); c, s_ = math.cos(a), math.sin(a); wx, wz = x + lx * c + lz * s_, z - lx * s_ + lz * c
        return wx + OX, float(self.lie(wx, wz)), wz + OZ, heading + turn
    def lie(self, x, z):
        """How high the ground is, by its two triangles to a square: `height` is a little off where a square is bent. Takes many at once."""
        fx, fz = np.clip(np.asarray(x) / CELL, 0, SIDE - 1e-3), np.clip(np.asarray(z) / CELL, 0, SIDE - 1e-3); i, j = fx.astype(int), fz.astype(int); u, v = fx - i, fz - j; h = self.h
        a, b, c, d = h[j, i], h[j, i + 1], h[j + 1, i + 1], h[j + 1, i]; return np.where(v > u, a + v * (d - a) + u * (c - d), a + u * (b - a) + v * (c - b))
    def drape(self, s, at, boxes=()):
        """Lays what is built on the ground as it is: level where the houses are, and down or up to the road beside that. @return The same boxes, on it."""
        x, y, z, heading = at; a = math.radians(heading); co, si = math.cos(a), math.sin(a); rise = lambda lx, lz: self.lie(x + lx * co + lz * si, z - lx * si + lz * co) - y
        low = Shape(); low.parts = {m: [tuple(np.hstack(one).reshape(-1, 3, 8)[np.hstack(one).reshape(-1, 3, 8)[:, :, 1].min(1) < 0.4].reshape(-1, 8)[:, k] for k in (slice(0, 3), slice(3, 6), slice(6, 8))) for one in soups] for m, soups in s.parts.items()}
        for ((points, _, _),) in low.finer(1.0).parts.values(): self.covered.append(np.stack([x + points[:, 0] * co + points[:, 2] * si, z - points[:, 0] * si + points[:, 2] * co], 1))
        for material, soups in s.parts.items():
            rows = np.concatenate([np.hstack(one) for one in soups]).reshape(-1, 3, 8); flat = (rows[:, :, 1].max(1) < 0.15) & (rows[:, :, 4].min(1) > 0.95) & (np.ptp(rows[:, :, (0, 2)], axis=1).max(1) > 2.5)
            if flat.any():      # A piece of ground bends with it, and lies a little higher where it does.
                laid = Shape(); one = rows[flat].reshape(-1, 8); laid.parts[material] = [(one[:, :3], one[:, 3:6], one[:, 6:])]; one = np.hstack(laid.finer(3.5).parts[material][0]); up = rise(one[:, 0], one[:, 2]); one[:, 1] += np.minimum(np.abs(up), 0.03)
                rows = np.concatenate([rows[~flat], one.reshape(-1, 3, 8)])
            rows = rows.reshape(-1, 8); rows[:, 1] += rise(rows[:, 0], rows[:, 2]); s.parts[material] = [(rows[:, :3], rows[:, 3:6], rows[:, 6:])]
        return [((cx, cy + float(rise(cx, cz)), cz), size) for (cx, cy, cz), size in boxes]
    def span(self, at, lx, lz, tx, tz):
        """From one place of a site to another, as the world has it: what somebody who paces is told."""
        a, b = self.within(at, lx, lz), self.within(at, tx, tz); return (b[0] - a[0], 0.0, b[2] - a[2])
    def beside(self, at, kind, lx, lz, rng, size):
        """Something that grows on a site: a tree, a bush."""
        x, y, z, _ = self.within(at, lx, lz); self.things.append((kind, x - OX, y, z - OZ, rng.uniform(0, 360), size * rng.uniform(0.85, 1.15), kind != 'bush'))
    def site(self, name, where, build):
        """Something built on level ground beside the road: its model, where it stands, and what of it stops things."""
        if isinstance(where, str): x, z, heading = self.bysites[where]; y = self.height(x, z)      # Beside one of the roads that leave the loop.
        else: x, y, z, heading = self.spot(*where)
        at = (x, y, z, heading - 90.0); heading = at[3]      # Turned so that what is built looks at the road: its own +z goes towards it.
        self.marks[name] = (x + OX, y, z + OZ); s = Shape(); c = city.City(); rng = random.Random(sum(map(ord, name)))
        more = build(s, c, rng, at) or []; title = name.capitalize()
        # A lane of trodden earth from the road to what is built: one does not drive over the grass to a chapel.
        aside = BYSITES[where][2] if isinstance(where, str) else where[1]
        if aside > ROAD / 2 + 12.0: s.flat(Material('dirt', 'Ground/dirt', rough=1.0), -3.0, 9.0, 3.0, aside - ROAD / 2 + 0.4, 0.06, 4.0)
        boxes = self.drape(s, at, list(c.colliders) + more); self.save(s, title); self.things.append(('#' + title, x, y, z, heading, 1.0, False)); self.sites[name] = (at, boxes)
    def village(self):
        """Loon Corners: a row of houses that look at the road over a green, a chapel, and the store that sells everything, petrol too."""
        def build(s, c, rng, at):
            gravel, bed = M['gravel'], Material('plough', 'Ground/plough')
            s.flat(gravel, -84, 29.2, 54, 33.0, 0.05, 4.0); s.flat(gravel, 50, 25, 86, 46.4, 0.055, 4.0); s.flat(gravel, -84, 24, -72, 29.4, 0.05, 4.0)
            for k, (hx, paint, kind) in enumerate(((-44.0, 'white', 1), (-26.5, 'yellow', 0), (-9.5, 'sage', 1), (10.5, 'white', 0), (28.0, 'blue', 1))):      # Along the green: each with a garden behind pales.
                c.colliders += homestead.cottage(s, hx, 18.0 + (k % 2) * 0.6, rng, paint, kind); w = (3.5, 4.6)[kind == 0]; door = hx - (1.9 if kind else 0.0); x0, x1 = hx - w - 1.6, hx + w + 1.6
                for a, b in (((x0, 28.4), (door - 0.7, 28.4)), ((door + 0.7, 28.4), (x1, 28.4)), ((x0, 16.0), (x0, 28.4)), ((x1, 28.4), (x1, 16.0))): self.fenced(at, 'Pales', a, b)
                s.flat(M['slabs'], door - 0.5, 24.0, door + 0.5, 29.3, 0.06, 2.0); s.flat(bed, x0 + 0.2, 26.9, door - 1.0, 28.2, 0.06, 2.0); s.flat(bed, door + 1.0, 26.9, x1 - 0.2, 28.2, 0.06, 2.0); homestead.letterbox(s, door + 1.05, 28.75)
                if k in (1, 3): self.beasts += [('Hen', 'Hen2' if n else None, self.within(at, hx + 5.5 + n * 0.9, 12.5 + (n % 2), n * 100.0), 2.4) for n in range(3)]
                homestead.kitchen(s, hx - 3.4, 4.6, hx + 2.2, 9.8, rng)      # What grows for the kitchen, behind the house,
                if k % 2 == 0: homestead.washing(s, (hx - 3.0, 11.2), (hx + 3.2, 11.4), rng)      # and what dries.
                else: c.colliders += homestead.privy(s, hx + 4.2, 6.0)
                for _ in range(5): bx = rng.choice([rng.uniform(x0 + 0.5, door - 1.2), rng.uniform(door + 1.2, x1 - 0.5)]); self.beside(at, 'bush', bx, 27.5, rng, 0.42)
            self.pasture(at, -62.0, -64.0, -14.0, -26.0)      # The pasture behind the village.
            for k, (bx, bz) in enumerate(((-52, -52), (-44, -40), (-36, -55), (-28, -38), (-22, -50), (-47, -31))): self.beasts.append(('Cow', 'Cow2' if k % 2 else 'Cow', self.within(at, bx, bz, k * 61.0), 9.0))
            self.beasts.append(('Dog', None, self.within(at, 50.0, 27.5, 90.0), 5.0))
            for k in range(3):
                c.colliders += homestead.cottage(s, -34.0 + k * 26.0, -6.0, rng, ('cream', 'white', 'rose')[k], (0, 1, 0)[k])
            for tx, tz in ((-52.5, 21.0), (-17.8, 10.0), (19.0, 24.5), (37.5, 9.0), (-21.0, -3.0), (4.5, -9.0), (31.0, -8.0), (-66.0, 38.5), (-46.0, 39.5), (24.0, 38.0), (42.0, 39.5), (-60.0, 9.0), (80.0, 10.0)): self.beside(at, rng.choice(['tree', 'tree2']), tx, tz, rng, 0.62)
            c.colliders += homestead.store(s, 56.6, 15.0, 66.84, 26.8, rng, 'cream', 'grocer', 'store')
            for px, tall in ((57.3, 0.9), (58.0, 0.75), (65.9, 0.9)): s.lathe(M['planks'], [(0.12, 0.0), (0.12, 0.26), (0.12 + tall / 2, 0.33), (0.12 + tall, 0.26), (0.12 + tall, 0.0)], 12, (px, 0, 27.4), 2.0)
            red = Material('pump', colour=(0.5, 0.06, 0.04), rough=0.4, metal=0.3)
            for px in (58.5, 64.5):
                s.box(red, (px - 0.3, 0.03, 31.75), (px + 0.3, 1.5, 32.25), 1.0, 'b'); s.lathe(Material('pumpglass', colour=(0.9, 0.85, 0.7), rough=0.2, glow=(1.0, 0.85, 0.5)), [(1.5, 0.2), (1.9, 0.28), (2.2, 0.2), (2.3, 0.0)], 10, (px, 0, 32.0))
            self.services.append(('fuel', *self.within(at, 61.5, 35.5)[:3], 9.0))
            c.colliders += homestead.chapel(s, -82.0, 7.0, -74.0, 22.0, 4.6, 8.4, 9.6, rng)
            for k in range(9): s.box(M['planks'], (-60 + k * 13.0 - 0.06, 0, 44.9), (-60 + k * 13.0 + 0.06, 1.1, 45.1), 1.0, 'b')
            for yy in (0.45, 0.95): s.rod(M['planks'], (-60, yy, 45.0), (44, yy, 45.0), 0.04, 4)
            self.folk += [(self.within(at, -8.0, 33.0, 60), 'Man1', 'Talk'), (self.within(at, -6.6, 33.8, -120), 'Lady2', 'Talk'), (self.within(at, 60.2, 28.0, 0), 'Man5', 'Wait'), (self.within(at, -76.0, 30.5, 20), 'Lady4', 'Idle'), (self.within(at, 22.0, 30.0, 180), 'Man3', 'Smoke')]
            # And those who have somewhere to go: along the green, to the store and back, to chapel.
            for (lx, lz), (tx, tz), who in (((-40.0, 36.0), (38.0, 36.0), 'Lady1'), ((30.0, 31.0), (58.0, 30.0), 'Man2'), ((-20.0, 29.5), (-72.0, 31.0), 'Lady3'), ((0.0, 8.0), (0.0, 30.0), 'Man6'), ((-50.0, 40.0), (20.0, 41.0), 'Man4')): self.walkers.append((self.within(at, lx, lz), self.span(at, lx, lz, tx, tz), who))
            return [((px, 0.8, 32.0), (0.7, 1.6, 0.6)) for px in (58.5, 64.5)]
        self.site('village', VILLAGE, build)
    def sawmill(self):
        """Harte & Sons: a long shed open to the road with the saw in it, the logs that wait, and the boards that are done."""
        def build(s, c, rng, at):
            s.flat(M['mud'], -34, -22, 34, 30, 0.03, 4.0); wood = M['planks']; bark = Material('bark', 'Ground/bark')
            for px in np.arange(-18, 18.1, 6.0):
                for pz in (-12.0, 2.0): s.box(wood, (px - 0.14, 0, pz - 0.14), (px + 0.14, 4.6, pz + 0.14), 1.0, 'b')
            s.quad(M['iron'], (-19.5, 4.5, 3.6), (19.5, 4.5, 3.6), (19.5, 6.6, -5.0), (-19.5, 6.6, -5.0), 3.0); s.quad(M['iron'], (19.5, 4.5, -13.6), (-19.5, 4.5, -13.6), (-19.5, 6.6, -5.0), (19.5, 6.6, -5.0), 3.0)
            s.box(wood, (-18.14, 0, -12.14), (18.14, 4.4, -12.0), 2.0, 'b'); board(s, 'mill', (0.0, 3.62), 5.4, (0, 1), 9.0, 0.08)
            s.box(M['steel'], (-6.0, 0, -6.5), (6.0, 0.9, -4.5), 2.0, 'b'); s.lathe(M['steel'], [(-0.06, 0.0), (-0.05, 0.9), (0.05, 0.9), (0.06, 0.0)], 20, (0, 1.4, -5.5), axis='x')      # The bench, and the blade.
            for row, (cx, cz) in enumerate(((-24.0, 16.0), (-12.0, 18.0), (22.0, 14.0))):      # Logs, laid up three high.
                for k, (dy, dz) in enumerate(((0.35, -0.75), (0.35, 0.0), (0.35, 0.75), (0.95, -0.38), (0.95, 0.38), (1.55, 0.0))): s.lathe(bark, [(-4.5, 0.0), (-4.5, 0.33), (4.5, 0.31), (4.5, 0.0)], 8, (cx, dy, cz + dz), axis='x', metres=2.0)
            for k in range(4): s.box(wood, (8.0, 0.05 + k * 0.32, 10.0), (13.0, 0.3 + k * 0.32, 12.2), 2.0)      # And boards.
            self.folk += [(self.within(at, 3.0, 6.5, 30), 'Man4', 'Wait'), (self.within(at, -15.0, 12.5, 140), 'Man6', 'Smoke')]
            self.walkers.append((self.within(at, -20.0, 8.0), self.span(at, -20.0, 8.0, 9.0, 8.5), 'Man1'))      # From the logs to the boards and back.
            return [((cx, 1.0, cz), (9.0, 2.0, 2.4)) for cx, cz in ((-24.0, 16.0), (-12.0, 18.0), (22.0, 14.0))] + [((0.0, 2.2, -12.07), (36.3, 4.4, 0.3)), ((0.0, 0.45, -5.5), (12.0, 0.9, 2.0)), ((10.5, 0.7, 11.1), (5.0, 1.4, 2.2))] \
                + [((float(px), 2.3, pz), (0.3, 4.6, 0.3)) for px in np.arange(-18, 18.1, 6.0) for pz in (-12.0, 2.0)]
        self.site('sawmill', SAWMILL, build)
    def airfield(self):
        """The Merrow Flying Club: a meadow that was mown, a hangar of tin, a wind sock, and a biplane that somebody means to fly on Sunday."""
        def build(s, c, rng, at):
            white = Material('whitewash', colour=(0.8, 0.8, 0.76), rough=0.7); tin = M['iron']; wood = M['planks']
            s.flat(M['grass'], -108, -22, 108, 20, 0.04, 5.0)
            for x in np.arange(-100, 100.1, 20.0):      # The strip is marked with boards painted white.
                for z in (-20.0, 18.0): s.box(white, (x - 1.2, 0.04, z - 0.2), (x + 1.2, 0.12, z + 0.2), 1.0, 'b')
            # The hangar: a round roof of tin on walls of board, open towards the strip.
            x0, x1, z0, z1 = 44.0, 68.0, 30.0, 50.0; ring = [(x0 + (x1 - x0) * (0.5 - 0.5 * math.cos(a)), 4.0 + 4.2 * math.sin(a)) for a in np.linspace(0, math.pi, 11)]
            for (ax, ay), (bx, by) in zip(ring, ring[1:]): s.quad(tin, (ax, ay, z1), (bx, by, z1), (bx, by, z0), (ax, ay, z0), 3.0); s.quad(tin, (bx, by, z1), (ax, ay, z1), (ax, ay, z0), (bx, by, z0), 3.0)
            for x in (x0, x1): s.box(wood, (x - 0.1, 0, z0), (x + 0.1, 4.0, z1), 2.0, 'b')
            back = [(x, y, z1) for x, y in ring]
            for (a, b) in zip(back, back[1:]): t = [a, b, ((x0 + x1) / 2, 4.0, z1)]; s.soup(wood, t[::-1], [(0, 0, 1)] * 3, [(p[0] / 3, p[1] / 3) for p in t[::-1]])
            s.box(wood, (x0, 0, z1 - 0.1), (x1, 4.0, z1 + 0.1), 2.0, 'b'); board(s, 'airfield', ((x0 + x1) / 2, z0 - 0.02), 6.6, (0, -1), 9.0, 0.08)
            # The wind sock on its pole.
            s.rod(white, (-30, 0, 26), (-30, 7.0, 26), 0.06, 6); sock = Material('sock', colour=(0.7, 0.25, 0.06), rough=0.8, two_sided=True); s.lathe(sock, [(0.0, 0.45), (2.6, 0.16)], 8, (-30, 7.0, 26), axis='x')
            # The biplane: a body of cloth on a frame, two wings and the struts between, a tail, two wheels and an airscrew.
            def plane(px, pz, turn):
                s.place((px, 0, pz), turn); body = Material('doped', colour=(0.62, 0.52, 0.2), rough=0.5); silver = Material('cowl', colour=(0.6, 0.6, 0.62), rough=0.3, metal=0.8)
                s.lathe(body, [(-2.2, 0.0), (-2.1, 0.42), (-0.4, 0.5), (1.2, 0.42), (4.2, 0.12), (4.3, 0.0)], 10, (0, 1.45, 0), axis='z'); s.lathe(silver, [(-2.75, 0.0), (-2.7, 0.3), (-2.2, 0.44), (-2.15, 0.0)], 10, (0, 1.45, 0), axis='z')
                for y in (1.15, 2.6): s.box(body, (-4.6, y, -1.6 + (0.5 if y < 2 else 0)), (4.6, y + 0.12, -0.2 + (0.5 if y < 2 else 0)), 2.0)
                for sx in (-3.2, -1.2, 1.2, 3.2): s.rod(wood, (sx, 1.27, -0.4), (sx, 2.6, -0.9), 0.03, 4); s.rod(wood, (sx, 1.27, 0.1), (sx, 2.6, -0.4), 0.03, 4)
                s.box(body, (-1.5, 1.5, 3.4), (1.5, 1.58, 4.3), 1.0); s.box(body, (-0.04, 1.5, 3.3), (0.04, 2.5, 4.3), 1.0)
                for sx in (-0.9, 0.9): s.lathe(BLACK, [(-0.07, 0.0), (-0.07, 0.34), (0.07, 0.34), (0.07, 0.0)], 10, (sx, 0.36, -1.1), axis='x'); s.rod(wood, (sx, 0.4, -1.1), (sx * 0.4, 1.15, -0.9), 0.035, 4)
                s.box(wood, (-1.1, 1.38, -2.86), (1.1, 1.52, -2.78), 1.0); s.rod(wood, (0, 0.2, 4.1), (0, 1.3, 3.9), 0.03, 4); s.place()
            plane(20.0, 24.0, 35.0)
            self.folk += [(self.within(at, 24.0, 28.5, -100), 'Man2', 'Wait')]
            self.walkers.append((self.within(at, 26.0, 26.0), self.span(at, 26.0, 26.0, 52.0, 27.0), 'Man5'))    # Between the aeroplane and the hangar.
            return [((x0, 2.0, (z0 + z1) / 2), (0.3, 4.0, z1 - z0)), ((x1, 2.0, (z0 + z1) / 2), (0.3, 4.0, z1 - z0)), (((x0 + x1) / 2, 2.0, z1), (x1 - x0, 4.0, 0.3)), ((20.0, 1.4, 24.5), (7.0, 2.8, 6.5)), ((-30.0, 3.5, 26.0), (0.3, 7.0, 0.3))]
        self.site('airfield', AIRFIELD, build)
    def signal_hill(self):
        """Signal Hill: the mast of the county's wireless on the ridge, the hut of the man who minds it, and a place to stop and look down on the lake."""
        def build(s, c, rng, at):
            s.flat(M['gravel'], -15, -11, 15, 13, 0.03, 4.0); iron = M['iron']; high = 36.0; mz = -3.0
            leg = lambda sx, sz, y: (sx * (1.7 - 1.45 * y / high), y, mz + sz * (1.7 - 1.45 * y / high))
            for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1)): s.rod(iron, leg(sx, sz, 0), leg(sx, sz, high), 0.07, 4)
            for k, y in enumerate(np.arange(0.0, high - 0.1, 3.0)):      # Its sides are laced: a bar across at every stage, and one aslant from stage to stage.
                for (ax, az), (bx, bz) in (((-1, -1), (1, -1)), ((1, -1), (1, 1)), ((1, 1), (-1, 1)), ((-1, 1), (-1, -1))):
                    s.rod(iron, leg(ax, az, y), leg(bx, bz, y), 0.03, 3); s.rod(iron, leg(ax, az, y) if k % 2 else leg(bx, bz, y), leg(bx, bz, y + 3.0) if k % 2 else leg(ax, az, y + 3.0), 0.025, 3)
            s.rod(iron, (0, high, mz), (0, high + 6.0, mz), 0.04, 4)
            s.box(Material('beacon', colour=(0.6, 0.05, 0.04), glow=(1.0, 0.12, 0.08)), (-0.2, high + 6.0, mz - 0.2), (0.2, high + 6.4, mz + 0.2), 1.0)      # The lamp that tells the flying club where the hill is.
            wood = M['planks']; s.box(wood, (6.0, 0, -9.0), (11.0, 2.5, -4.5), 2.0, 'b'); s.quad(M['tar'], (5.7, 2.4, -4.2), (11.3, 2.4, -4.2), (11.3, 3.3, -9.3), (5.7, 3.3, -9.3), 3.0)
            for px in np.arange(-13.0, 13.1, 2.6):      # A rail of posts along the edge one looks over.
                s.box(wood, (px - 0.08, 0, -10.6), (px + 0.08, 1.0, -10.4), 1.0, 'b')
            s.box(wood, (-13.0, 0.85, -10.56), (13.0, 0.97, -10.44), 2.0)
            self.folk += [(self.within(at, 8.5, -3.2, 180), 'Man5', 'Smoke')]
            return [((0.0, 3.0, mz), (3.6, 6.0, 3.6)), ((8.5, 1.25, -6.75), (5.0, 2.5, 4.5)), ((0.0, 0.5, -10.5), (26.0, 1.0, 0.2))]
        self.site('signal', 'signal', build)
    def chapel(self):
        """St. Anne's on the hill: a chapel of white boards with a small steeple, its graves, and the wall round them."""
        def build(s, c, rng, at):
            stone = M['stone']; hall = homestead.chapel(s, -3.5, -14.0, 3.5, -3.0, 4.2, 7.4, 8.6, rng)
            for k in range(14):      # Those who lie here.
                gx, gz = -15.0 + (k % 7) * 2.4, 4.0 + (k // 7) * 4.5 + rng.uniform(-0.3, 0.3); tall = rng.uniform(0.7, 1.2)
                s.box(stone, (gx - 0.3, 0, gz - 0.07), (gx + 0.3, tall, gz + 0.07), 1.0, 'b')
            for (x0, z0), (x1, z1) in (((-19.0, -17.0), (19.0, -16.6)), ((-19.0, -17.0), (-18.6, 15.0)), ((18.6, -17.0), (19.0, 15.0)), ((-19.0, 14.6), (-3.0, 15.0)), ((3.0, 14.6), (19.0, 15.0))):
                s.box(stone, (x0, 0, z0), (x1, 0.9, z1), 2.0, 'b')
            walls = [(((x0 + x1) / 2, 0.45, (z0 + z1) / 2), (abs(x1 - x0), 0.9, abs(z1 - z0))) for (x0, z0), (x1, z1) in (((-19.0, -17.0), (19.0, -16.6)), ((-19.0, -17.0), (-18.6, 15.0)), ((18.6, -17.0), (19.0, 15.0)), ((-19.0, 14.6), (-3.0, 15.0)), ((3.0, 14.6), (19.0, 15.0)))]
            return walls + hall
        self.site('chapel', 'chapel', build)
    def quarry(self):
        """The Merrow Stone Company: a face of rock cut into the hill, the heaps before it, and the shed where the stone is broken."""
        def build(s, c, rng, at):
            rock = Material('rockface', 'Ground/stone', colour=(0.78, 0.74, 0.7), rough=1.0); s.flat(M['gravel'], -46, -40, 46, 30, 0.03, 5.0)
            edge = [(52.0 * math.cos(a), -6.0 - 44.0 * math.sin(a) * (1.0 if math.sin(a) > 0 else 0.0)) for a in np.linspace(math.radians(-8), math.radians(188), 15)]      # The face: round the back of the floor,
            lows = [(x + rng.uniform(-1.5, 1.5), z + rng.uniform(-1.5, 1.5)) for x, z in edge]; tops = [(x * 1.07 + rng.uniform(-1, 1), rng.uniform(11.0, 17.0), z * 1.07 - 2.0) for x, z in edge]
            mids = [((lx + tx) / 2 + rng.uniform(-0.8, 0.8), ty * rng.uniform(0.4, 0.55), (lz + tz) / 2 + rng.uniform(-0.8, 0.8)) for (lx, lz), (tx, ty, tz) in zip(lows, tops)]      # in two steps, as it is worked.
            for k in range(len(edge) - 1):
                a0, b0 = (lows[k][0], 0.0, lows[k][1]), (lows[k + 1][0], 0.0, lows[k + 1][1])
                s.quad(rock, b0, a0, mids[k], mids[k + 1], 4.0); s.quad(rock, mids[k + 1], mids[k], tops[k], tops[k + 1], 4.0)
            for cx, cz, r, h in ((-20.0, 4.0, 6.0, 3.4), (-9.0, 12.0, 4.5, 2.6), (22.0, -4.0, 7.0, 4.0)): s.lathe(rock, [(0.0, r), (h * 0.6, r * 0.5), (h, 0.4)], 9, (cx, 0, cz))      # What was blasted off it, in heaps.
            steel, wood = M['steel'], M['planks']      # The breaker: a bin on legs, and the belt that carries the stone up into it.
            for px in (8.0, 14.0):
                for pz in (8.0, 13.0): s.box(steel, (px - 0.15, 0, pz - 0.15), (px + 0.15, 4.0, pz + 0.15), 1.0, 'b')
            s.box(wood, (7.6, 4.0, 7.6), (14.4, 7.2, 13.4), 2.0); s.quad(M['iron'], (7.3, 7.2, 13.7), (14.7, 7.2, 13.7), (14.7, 8.4, 7.3), (7.3, 8.4, 7.3), 3.0)
            s.quad(steel, (-2.0, 0.3, 9.6), (-2.0, 0.3, 11.4), (7.6, 5.4, 11.4), (7.6, 5.4, 9.6), 2.0); s.quad(steel, (-2.0, 0.3, 11.4), (-2.0, 0.3, 9.6), (7.6, 5.4, 9.6), (7.6, 5.4, 11.4), 2.0)
            self.folk += [(self.within(at, 4.0, 16.0, 200), 'Man4', 'Wait')]
            self.walkers.append((self.within(at, -16.0, 9.0), self.span(at, -16.0, 9.0, 2.0, 12.5), 'Man6'))
            return [((11.0, 3.6, 10.5), (6.8, 7.2, 5.8)), ((-20.0, 1.4, 4.0), (9.0, 2.8, 9.0)), ((-9.0, 1.1, 12.0), (7.0, 2.2, 7.0)), ((22.0, 1.6, -4.0), (10.5, 3.2, 10.5))] \
                + [(((lows[k][0] + lows[k + 1][0]) / 2, 5.0, (lows[k][1] + lows[k + 1][1]) / 2 - 1.5), (math.hypot(lows[k + 1][0] - lows[k][0], lows[k + 1][1] - lows[k][1]) + 1.0, 10.0, 3.0)) for k in range(len(edge) - 1) if abs(lows[k + 1][1] - lows[k][1]) < 6.0]
        self.site('quarry', 'quarry', build)
    def shore(self, i, back=7.0):
        """Where the land ends towards the lake, seen from a point of the road: a little way up the bank from the water. @return The place in the land's own measure, and the way one looks from it over the lake, in degrees."""
        start = self.path[i]; to = np.array(LAKE) - start; far = np.linalg.norm(to); to /= far
        for d in np.arange(10.0, far, 2.0):
            x, z = start + to * d
            if self.height(x, z) < WATER + 0.3: x, z = start + to * (d - back); return float(x), self.height(x, z), float(z), math.degrees(math.atan2(-to[0], -to[1]))
        return float(start[0]), float(self.level[i]), float(start[1]), 0.0
    def lake_side(self):
        """What stands at the water: the light on its point, that the steamer of Loon Lake steers by, and a boat house with a landing stage."""
        x, y, z, heading = self.shore(20, 9.0); s = Shape(); white = Material('whitewash', colour=(0.8, 0.8, 0.76), rough=0.7); red = Material('lightred', colour=(0.55, 0.08, 0.06), rough=0.6)
        s.lathe(M['stone'], [(-2.0, 4.4), (0.4, 3.6), (0.6, 3.0)], 12, metres=3.0)
        for k in range(5): s.lathe(white if k % 2 == 0 else red, [(0.6 + k * 3.2, 2.6 - k * 0.22), (0.6 + (k + 1) * 3.2, 2.6 - (k + 1) * 0.22)], 14, metres=2.0)
        s.lathe(BLACK, [(16.6, 1.5), (16.6, 2.1), (16.75, 2.1), (16.75, 1.5)], 14); s.lathe(Material('lightglass', colour=(0.95, 0.9, 0.7), rough=0.1, glow=(1.0, 0.9, 0.6)), [(16.75, 1.15), (18.6, 1.15)], 10); s.lathe(red, [(18.6, 1.4), (19.6, 0.1), (20.2, 0.05)], 10)
        self.save(s, 'Lighthouse'); self.things.append(('#Lighthouse', x, y, z, 0.0, 1.0, False)); self.solids.append(((x, y + 8.0, z), (5.0, 20.0, 5.0))); self.marks['lighthouse'] = (x + OX, y, z + OZ); self.lights.append((x + OX, y + 17.7, z + OZ))
        # The boat house: on piles over the water's edge, with a stage of planks out into the lake and two boats made fast to it.
        x, y, z, heading = self.shore(455, 4.0); s = Shape(); wood = M['planks']; green = Material('boatgreen', colour=(0.1, 0.22, 0.14), rough=0.6)
        s.box(wood, (-4.0, 0.25, -6.0), (4.0, 0.45, 4.0), 2.0); s.box(Material('barn', 'Facades/white', colour=(0.62, 0.16, 0.12)), (-3.6, 0.45, 0.0), (3.6, 3.0, 3.8), 2.0, 'b'); s.quad(M['iron'], (-4.0, 2.9, 4.2), (4.0, 2.9, 4.2), (4.0, 4.2, 1.9), (-4.0, 4.2, 1.9), 3.0); s.quad(M['iron'], (4.0, 2.9, -0.4), (-4.0, 2.9, -0.4), (-4.0, 4.2, 1.9), (4.0, 4.2, 1.9), 3.0)
        s.box(wood, (-1.2, 0.25, -26.0), (1.2, 0.4, -6.0), 2.0)
        for pz in np.arange(-25.0, 4.1, 3.5):
            for px in (-1.1, 1.1) if pz < -6 else (-3.8, 3.8): s.lathe(wood, [(-4.0, 0.14), (0.3, 0.13)], 6, (px, 0, float(pz)))
        for px, pz, turn in ((2.4, -16.0, 8.0), (-2.5, -21.0, 172.0)):      # A rowing boat: a pointed shell, three thwarts.
            s.place((px, y * 0 - 0.02, pz), turn)
            for sgn in (-1, 1):
                rows = [(-2.0, 0.02), (-1.2, 0.48), (0.3, 0.62), (1.6, 0.5), (2.0, 0.34)]
                for (z0, w0), (z1, w1) in zip(rows, rows[1:]): p = [(sgn * w0, WATER - y - 0.1, z0), (sgn * w1, WATER - y - 0.1, z1), (sgn * w1 * 1.15, WATER - y + 0.42, z1), (sgn * w0 * 1.15, WATER - y + 0.42, z0)]; s.quad(green, *(p if sgn < 0 else [p[1], p[0], p[3], p[2]]), 1.0); s.quad(wood, *([p[1], p[0], p[3], p[2]] if sgn < 0 else p), 1.0)
            for tz in (-0.8, 0.3, 1.3): s.box(wood, (-0.55, WATER - y + 0.22, tz - 0.1), (0.55, WATER - y + 0.26, tz + 0.1), 1.0)
            s.place()
        self.save(s, 'Boathouse'); self.things.append(('#Boathouse', x, y, z, heading, 1.0, False)); self.marks['boathouse'] = (x + OX, y, z + OZ)
        self.sites['boathouse'] = ((x, y, z, heading), [((0.0, 0.35, -1.0), (8.0, 0.2, 10.0)), ((0.0, 0.33, -16.0), (2.4, 0.15, 20.0)), ((0.0, 1.7, 3.8), (7.2, 2.6, 0.3)), ((-3.6, 1.7, 1.9), (0.3, 2.6, 3.8)), ((3.6, 1.7, 1.9), (0.3, 2.6, 3.8))])
        self.folk.append((self.within((x, y, z, heading), 1.5, -3.0, 180), 'Man3', 'Smoke'))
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
        for (x, y, z, heading), boxes in [(self.farm_at, self.farm_solids), (self.station_at, self.station_solids)] + list(self.sites.values()):
            for centre, extent in boxes: s.place((x, y, z), heading).box(plain, tuple(cc - e / 2 for cc, e in zip(centre, extent)), tuple(cc + e / 2 for cc, e in zip(centre, extent)), 50.0)
        s.place()
        for points in self.soups:
            for tri in points.reshape(-1, 3, 3):
                n = np.cross(tri[1] - tri[0], tri[2] - tri[0]); long = np.linalg.norm(n)
                if long > 1e-6: s.soup(plain, tri, [n / long] * 3, [(0, 0)] * 3)
        rows = []      # The bed of the railway: one walks on it, and a car bumps over it.
        for along in np.arange(railway.MOUTHS[0] - railway.DEEP, railway.MOUTHS[1] + railway.DEEP, railway.STEP):
            p, y, way = self.rails.at(along); r = np.array((-way[1], way[0])); rows.append([(p[0] + r[0] * e, y + up, p[1] + r[1] * e) for e, up in ((-3.4, -0.75), (-1.9, -0.13), (1.9, -0.13), (3.4, -0.75))])
        s.grid(plain, rows, 50.0, inside=(SIZE / 2, -9000, SIZE / 2)); s.save('Country/Solid')

    def build(self):
        self.ground(); self.road(); self.woods_and_fields(); self.farm(); self.station(); self.village(); self.sawmill(); self.airfield(); self.signal_hill(); self.chapel(); self.quarry(); self.lake_side(); railway.track(self); railway.portals(self); self.fringes = fringe.make(self, CELL, SIDE, PIECE, ROAD); railway.beside(self); self.solid()
        self.grows = meadow.chart(self, CELL, SIDE, ROAD)
        self.marks['start'] = self.place(9, -0.2); self.marks['sign'] = self.place(0, ROAD / 2 + 2.6); self.marks['car'] = self.place(9, 1.7)      # One stands at the door of the car.
        return self

_ground = {}
def ground(name):
    if name not in _ground: _ground[name] = Material(name, 'Ground/' + name)
    return _ground[name]

def bough():
    """A bough of a fir on nothing, from the trunk at the left to its tip: twigs to both sides, and needles on all of them."""
    from PIL import Image, ImageDraw
    from .pictures import store
    side = 1024; rng = random.Random(7); image = Image.new('RGBA', (side, side), (38, 62, 34, 0)); draw = ImageDraw.Draw(image); middle = side / 2
    def needles(x, y, a, long, fresh):
        """A twig from a point, needles all along it; fresh ones, at its end, are paler."""
        steps = max(3, int(long / 5)); size = 26 + 0.05 * long
        for k in range(steps):
            t = k / steps; px, py = x + math.cos(a) * long * t, y + math.sin(a) * long * t
            for sgn in (-1, 1):
                b = a + sgn * rng.uniform(0.45, 1.05); reach = size * rng.uniform(0.7, 1.15) * (1 - 0.45 * t); light = rng.uniform(0.62, 1.0) + 0.5 * fresh * t; draw.line((px, py, px + math.cos(b) * reach, py + math.sin(b) * reach), (int(40 * light), int(74 * light), int(38 * light), 255), 4)
        draw.line((x, y, x + math.cos(a) * long, y + math.sin(a) * long), (62, 48, 34, 255), 5)
    for k in range(17):      # From the trunk outwards, so that the outer twigs lie on the inner ones.
        t = k / 17; x = 14 + t * (side - 130); long = (side * 0.43) * math.sin(math.pi * min(1.0, 0.22 + 0.8 * t) ** 0.8) ** 0.8 + 18
        for sgn in (-1, 1): needles(x + rng.uniform(-9, 9), middle, sgn * rng.uniform(0.85, 1.1), long * rng.uniform(0.82, 1.08), 0.7)
    needles(0, middle, 0.0, side - 44, 1.0); draw.line((0, middle, side * 0.8, middle), (66, 50, 35, 255), 9)
    store('Ground/bough.png', np.asarray(image.resize((side // 2, side // 2), Image.LANCZOS), np.float32) / 255)

def pines():
    """Firs: a trunk with whorls of boughs that hang, each folded along its middle. From farther off they are cards."""
    bough(); bark = Material('bark', 'Ground/bark'); leaf = Material('bough', 'Ground/bough', ext='.png', alpha='MASK', rough=1.0, shine=0.0)
    for name, seed, tall, whorls in (('Pine', 1, 13.0, 17), ('Pine2', 2, 17.0, 20)):
        r = random.Random(seed); low, high = tall * 0.12, tall * 0.955; reach = lambda y: tall * 0.235 * (1 - (y - low) / (tall - low)) ** 0.8 + 0.16
        s = Shape(); s.lathe(bark, [(0, 0.26), (tall * 0.5, 0.14), (tall * 0.99, 0.02)], 7, metres=1.0)
        for k in range(whorls):
            t = k / (whorls - 1); y = low + (high - low) * t ** 0.8; count = 7 if t < 0.4 else 6 if t < 0.7 else 4; first = r.uniform(0, 6.28)
            for m in range(count):
                around = first + (m + r.uniform(-0.18, 0.18)) * 2 * math.pi / count; long = reach(y) * r.uniform(0.86, 1.12); wide = long * r.uniform(0.42, 0.5) + 0.08; droop = 0.42 - 0.35 * t + r.uniform(-0.1, 0.1); at = y + r.uniform(-0.15, 0.15)
                out = np.array((math.cos(around), 0.0, math.sin(around))); across = np.array((-out[2], 0.0, out[0])); base = np.array((0.0, at, 0.0))
                # Its middle: out and down, and the tip up again a little. Its two sides hang from that.
                spine = [base + out * 0.04, base + out * long * 0.55 - np.array((0, long * 0.55 * droop, 0)), base + out * long - np.array((0, long * droop * 0.78, 0))]; hang = wide * 0.72; steps = (0, 1, 2) if t < 0.5 else (0, 2); us = (0.0, 0.55, 1.0)
                for sgn in (-1, 1):
                    for one, two in zip(steps, steps[1:]):
                        p = [spine[one], spine[two], spine[two] + across * sgn * wide - np.array((0, hang, 0)), spine[one] + across * sgn * wide - np.array((0, hang, 0))]; uv = [(us[one], 0.5), (us[two], 0.5), (us[two], 0.5 + 0.5 * sgn), (us[one], 0.5 + 0.5 * sgn)]
                        face = np.cross(p[1] - p[0], p[3] - p[0])
                        if face[1] < 0: p, uv, face = p[::-1], uv[::-1], -face
                        face /= np.linalg.norm(face)
                        # A front and a back of its own: one card with two sides is lit from below as if it looked away, and is grey as the sky.
                        for up, order in ((1, (0, 1, 2, 0, 2, 3)), (-1, (0, 2, 1, 0, 3, 2))):
                            n = face * 0.6 * up + out * 0.5 + np.array((0, 0.3 if up > 0 else 0.0, 0)); n /= np.linalg.norm(n); s.soup(leaf, [p[i] for i in order], [n] * 6, [uv[i] for i in order])
        s.save('Props/' + name); props.TREES[name] = s
    if 'Tree' not in props.TREES: props.trees()
    cards.picture(props.TREES); cards.far(props.TREES)

def beside(land, which, lx, lz, turn=0.0):
    """A place given as the farm or the station has it, in the land. @return x, y, z and a heading turned as much as it."""
    x, y, z, heading = land.farm_at if which == 'farm' else land.station_at if which == 'station' else land.sites[which][0]; a = math.radians(heading); c, s_ = math.cos(a), math.sin(a)
    wx, wz = x + lx * c + lz * s_, z - lx * s_ + lz * c
    return wx + OX, float(land.lie(wx, wz)), wz + OZ, heading + turn

_made = []
def make():
    if _made: return _made[0]
    pines(); land = Country().build(); _made.append(land)
    from .project import ASSETS      # What an earlier making left that this one has not made: pieces of land that are under water now.
    keep = set(land.models) | {'Solid'}
    for file in (ASSETS / 'Models' / 'Country').iterdir():
        if file.name.split('.')[0].removesuffix('Shade') not in keep: file.unlink()
    props.KINDS.update(pine=('Models/Props/Pine.glb', (0.5, 4, 0.5), 420), pine2=('Models/Props/Pine2.glb', (0.5, 4, 0.5), 420))
    return land
