"""The railway of the lake country: one track, out of a tunnel in the western hills, along the northern shore of the
lake, over Shore Road and into another tunnel in the east; what stands beside it, and what runs on it.

A place on it is so many metres along the line from its western end. `Line` says where that is and lays the ground to
it; the game has the points between the two tunnels (`Country::kTrack`) and the timetable (`Source/Railway.cpp`).
"""
import math, random
import numpy as np
from scipy import ndimage
from . import signs
from .city import BLACK, LAMPGLASS, M, SIGNS
from .shapes import Material, Shape, together

KNOTS = ((380, 800), (520, 770), (680, 712), (860, 688), (1010, 694), (1160, 735), (1330, 800), (1480, 838), (1640, 862), (1800, 880), (1985, 890))      # In the land's own measure.
STEP = 4.0
MOUTHS = (292.0, 1560.0)      # Where the line comes out of the one hill and goes into the other.
DEEP = 9.5                    # How far one sees into a tunnel: there it is black.
HOLLOW = DEEP + 9.0           # And how far in the ground lies as low as the line: a square of the ground more, so that no slope shows in there.
MOUND = (1964.0, 889.0, 25.0, 36.0)      # The land is flat in the east, and a tunnel wants a hill: where, how high and how wide.
GAUGE = 0.7175
ROWS = ((0, 19.0), (292, 11.6), (560, 5.0), (700, 4.2), (900, 5.4), (1060, 5.0), (1160, 3.4), (1400, 3.7), (1560, 6.4), (1700, 7.4))      # How high the rails lie along the line; what is between them is made even.

class Line:
    def __init__(self, path, level):
        """@param path The road round the lake, @param level how high it is."""
        knots, line = np.array(KNOTS, float), []
        for k in range(len(knots) - 1):
            a, b, c, d = knots[max(k - 1, 0)], knots[k], knots[k + 1], knots[min(k + 2, len(knots) - 1)]
            for t in np.linspace(0, 1, 60, endpoint=False): line.append(0.5 * ((2 * b) + (-a + c) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (-a + 3 * b - 3 * c + d) * t ** 3))
        line = np.array(line + [knots[-1]]); far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]); self.along = np.arange(0.0, far[-1], STEP)
        self.line = np.stack([np.interp(self.along, far, line[:, c]) for c in range(2)], 1); self.way = np.gradient(self.line, axis=0); self.way /= np.linalg.norm(self.way, axis=1)[:, None]
        # Where it goes over the road, east of the lake: the two come together there, and so do their heights.
        part = np.where(self.along > 900)[0]; gap = np.linalg.norm(self.line[part][:, None] - path[None], axis=2); i, j = np.unravel_index(gap.argmin(), gap.shape); self.crossing, self.road_at = float(self.along[part[i]]), int(j)
        self.level = ndimage.gaussian_filter1d(np.interp(self.along, *zip(*ROWS)), 9, mode='nearest'); near = np.clip((np.abs(self.along - self.crossing) - 24.0) / 60.0, 0, 1); near = near * near * (3 - 2 * near)
        self.level = self.level * near + (level[j] + 0.075) * (1 - near)
        self.open = (self.along >= MOUTHS[0] - HOLLOW - 0.5) & (self.along <= MOUTHS[1] + HOLLOW + 0.5)
        from scipy.spatial import cKDTree
        self.tree = cKDTree(self.line[self.open])
    def at(self, along):
        """@return Where that is, how high the rails are, and which way the line goes there."""
        way = np.array([np.interp(along, self.along, self.way[:, c]) for c in range(2)]); return np.array([np.interp(along, self.along, self.line[:, c]) for c in range(2)]), float(np.interp(along, self.along, self.level)), way / np.linalg.norm(way)
    def away(self, x, z): return float(self.tree.query((x, z))[0])      # From the part of it that lies in the open.
    def lay(self, h, gx, gz, road):
        """The ground with the line laid through it: cut into the hills, raised over the hollows. @param road How far each corner is from a road."""
        n = h.shape; near, which = self.tree.query(np.stack([gx.ravel(), gz.ravel()], 1)); near = near.reshape(n); level = self.level[self.open][which].reshape(n); along = self.along[self.open][which].reshape(n)
        mouth = np.minimum(np.abs(along - MOUTHS[0]), np.abs(along - MOUTHS[1])); steep = 0.62 + 0.55 * np.clip((mouth - 20.0) / 80.0, 0, 1)      # Steeper by the tunnels, where walls hold it.
        share = np.clip((near - 6.5) / (3.0 + steep * np.abs(h - level)), 0, 1); share = share * share * (3 - 2 * share); laid = (level - 0.5) * (1 - share) + h * share
        for s, sign in ((MOUTHS[0] - HOLLOW, 1), (MOUTHS[1] + HOLLOW, -1)):      # Behind the end of each tunnel the hill is as it was.
            p, _, way = self.at(s); laid = np.where((((gx - p[0]) * way[0] + (gz - p[1]) * way[1]) * sign < 0) & (np.hypot(gx - p[0], gz - p[1]) < 90), h, laid)
        keep = np.clip((road - 7.0) / 9.0, 0, 1); self.hill = h.copy(); return laid * keep + h * (1 - keep)
    def heading(self, way): return math.degrees(math.atan2(-way[0], -way[1]))

def mound(gx, gz): x, z, high, wide = MOUND; return high * np.exp(-((gx - x) ** 2 + (gz - z) ** 2) / (2 * wide ** 2))

def track(land):
    """The track, in pieces of a hundred and twenty metres: ballast, sleepers, two rails; and planks where the road goes over."""
    line = land.rails; ballast, sleeper, steel = Material('ballast', 'Ground/gravel', colour=(0.92, 0.9, 0.88), rough=1.0), Material('sleeper', 'Ground/planks', colour=(0.4, 0.32, 0.27), rough=0.95), Material('rail', colour=(0.32, 0.29, 0.27), rough=0.32, metal=0.8)
    first, last = MOUTHS[0] - DEEP, MOUTHS[1] + DEEP; pieces = int(math.ceil((last - first) / 120.0))
    for k in range(pieces):
        a, b = first + k * 120.0, min(first + (k + 1) * 120.0, last); s = Shape(); rows = []; stations = np.append(np.arange(a, b - 0.5, STEP), b); mid = line.at((a + b) / 2)[0]
        for v in stations: p, y, w = line.at(v); r = np.array((-w[1], w[0])); rows.append([(p[0] + r[0] * d, y + up, p[1] + r[1] * d) for d, up in ((-3.4, -0.75), (-1.9, -0.17), (1.9, -0.17), (3.4, -0.75))])
        s.grid(ballast, rows, 2.0, inside=(mid[0], -9000, mid[1]))
        for v in np.arange(a + 0.4, b, 0.8):
            p, y, w = line.at(v); s.place((p[0], y, p[1]), line.heading(w)).box(sleeper, (-1.25, -0.3, -0.12), (1.25, -0.13, 0.12), 1.0, 'b')
        s.place()
        for side in (-1, 1):
            for (a0, y0, w0), (a1, y1, w1) in zip([line.at(v) for v in stations], [line.at(v) for v in stations[1:]]):
                r0, r1 = np.array((-w0[1], w0[0])), np.array((-w1[1], w1[0])); q = lambda p, r, y, d, up: (p[0] + r[0] * (side * GAUGE + d), y + up, p[1] + r[1] * (side * GAUGE + d)); e = 0.036
                s.quad(steel, q(a0, r0, y0, -e, 0), q(a0, r0, y0, e, 0), q(a1, r1, y1, e, 0), q(a1, r1, y1, -e, 0), 1.0, (0, 1, 0))
                s.quad(steel, q(a0, r0, y0, e, -0.14), q(a1, r1, y1, e, -0.14), q(a1, r1, y1, e, 0), q(a0, r0, y0, e, 0), 1.0, (r0[0], 0, r0[1])); s.quad(steel, q(a1, r1, y1, -e, -0.14), q(a0, r0, y0, -e, -0.14), q(a0, r0, y0, -e, 0), q(a1, r1, y1, -e, 0), 1.0, (-r0[0], 0, -r0[1]))
        land.save(s, f'Track{k:02d}')
    s = Shape(); p, y, w = line.at(line.crossing); s.place((p[0], y, p[1]), line.heading(w))
    for x0, x1 in ((-1.55, -0.8), (-0.64, 0.64), (0.8, 1.55)):
        n = max(1, round((x1 - x0) / 0.26))
        for k in range(n): d = (x1 - x0) / n; s.box(M['planks'], (x0 + k * d + 0.008, -0.12, -5.0), (x0 + (k + 1) * d - 0.008, 0.014, 5.0), 2.0, 'b')
    land.save(s, 'CrossingPlanks')

def portals(land):
    """The mouth of each tunnel: a wall across the cutting with an arch in it, a few metres of vault, then the dark; and
    over it the hill as it was. What of it stops things is kept in `land.soups`."""
    line = land.rails; stone, cap, vault, dark = M['stone'], M['limestone'], Material('vault', 'Ground/brick2', colour=(0.45, 0.42, 0.4)), Material('dark', colour=(0.0, 0.0, 0.0), rough=1.0); half, spring = 2.75, 3.3; crown = spring + half
    from .country import CELL, SIDE, ground
    for name, along, sign in (('West', MOUTHS[0], 1), ('East', MOUTHS[1], -1)):
        p, y, w = line.at(along); out = w * sign; turn = math.degrees(math.atan2(out[0], out[1])); s = Shape(); s.place((p[0], y, p[1]), turn); a = math.radians(turn); c, sn = math.cos(a), math.sin(a); solid = []
        there = lambda x, z: (p[0] + x * c + z * sn, p[1] - x * sn + z * c)      # From the wall's own measure: +z is out of the hill.
        # Over the vault: the squares of the hill that the cutting took away, cut off at the wall.
        top = Shape(); near = int(44 / CELL) + 1; ci, cj = int(p[0] / CELL), int(p[1] / CELL)
        for j in range(cj - near, cj + near + 1):
            for i in range(ci - near, ci + near + 1):
                if not (0 <= i < SIDE and 0 <= j < SIDE) or (line.hill[j:j + 2, i:i + 2] - land.h[j:j + 2, i:i + 2]).max() < 0.05: continue
                q = [(i * CELL, line.hill[j, i], j * CELL), ((i + 1) * CELL, line.hill[j, i + 1], j * CELL), ((i + 1) * CELL, line.hill[j + 1, i + 1], (j + 1) * CELL), (i * CELL, line.hill[j + 1, i], (j + 1) * CELL)]
                back = [((x - p[0]) * c - (z - p[1]) * sn, h - y + 0.03, (x - p[0]) * sn + (z - p[1]) * c) for x, h, z in q]; n = np.cross(np.subtract(back[3], back[0]), np.subtract(back[2], back[0])); n = n / np.linalg.norm(n)
                top.soup(ground(land.kind(i, j, line.hill)), [back[k] for k in (0, 3, 2, 0, 2, 1)], [n] * 6, [(q[k][0] / 5.0, q[k][2] / 5.0) for k in (0, 3, 2, 0, 2, 1)])
        kept = top.cut((-90, -90, -60), (90, 90, -0.25))
        for material, soups in kept.parts.items():
            for points, normals, uvs in soups: s.soup(material, points, normals, uvs); solid.append(points)
        # The wall: as high as the hill behind it and a little more, and as wide as the cutting is.
        high = lambda x: float(max(land.height_of(line.hill, *there(x, -0.4)) - y + 0.45, crown + 1.1 if abs(x) < 4.0 else -9.0)); low = lambda x: land.height(*there(x, 0.6)) - y
        left, right = (next((d for d in np.arange(4.0, 34.0, 1.0) if high(side * d) - 1.0 < low(side * d)), 34.0) for side in (-1, 1)); xs = np.unique(np.concatenate([np.arange(-left, right + 0.1, 1.0), (-half, half)])); arch = lambda x: spring + math.sqrt(max(half * half - x * x, 0.0)) if abs(x) < half + 1e-6 else -3.0
        for x0, x1 in zip(xs, xs[1:]):
            m = (x0 + x1) / 2; b0, b1 = (arch(x0), arch(x1)) if abs(m) < half else (-3.0, -3.0); t0, t1 = max(high(x0), b0 + 0.05), max(high(x1), b1 + 0.05)
            s.quad(stone, (x0, b0, 0), (x1, b1, 0), (x1, t1, 0), (x0, t0, 0), ((x0 / 3, -b0 / 3), (x1 / 3, -b1 / 3), (x1 / 3, -t1 / 3), (x0 / 3, -t0 / 3)), (0, 0, 1)); solid.append(np.array([(x0, b0, 0), (x1, b1, 0), (x1, t1, 0), (x0, b0, 0), (x1, t1, 0), (x0, t0, 0)], float))
            for q, nn in ((((x0, t0, 0.14), (x1, t1, 0.14), (x1, t1, -0.7), (x0, t0, -0.7)), (0, 1, 0)), (((x0, t0 - 0.34, 0.14), (x1, t1 - 0.34, 0.14), (x1, t1, 0.14), (x0, t0, 0.14)), (0, 0, 1)), (((x1, t1 - 0.8, -0.7), (x0, t0 - 0.8, -0.7), (x0, t0, -0.7), (x1, t1, -0.7)), (0, 0, -1))): s.quad(cap, *q, 2.0, nn)
            solid.append(np.array([(x0, t0, 0.14), (x1, t1, 0.14), (x1, t1, -0.7), (x0, t0, 0.14), (x1, t1, -0.7), (x0, t0, -0.7)], float))
        ring = [(-half, -0.7)] + [(-half, spring * k / 4) for k in range(5)] + [(half * math.cos(math.pi - t), spring + half * math.sin(math.pi - t)) for t in np.linspace(0, math.pi, 13)[1:-1]] + [(half, spring * k / 4) for k in range(4, -1, -1)] + [(half, -0.7)]
        for (x0, y0), (x1, y1) in zip(ring, ring[1:]):
            n = np.array((-(x0 + x1) / 2, max(spring - (y0 + y1) / 2, -9) if min(y0, y1) >= spring else 0.0, 0.0)); n = n / np.linalg.norm(n)
            s.quad(vault, (x1, y1, 0), (x0, y0, 0), (x0, y0, -DEEP), (x1, y1, -DEEP), 2.0, n); solid.append(np.array([(x1, y1, 0), (x0, y0, 0), (x0, y0, -DEEP), (x1, y1, 0), (x0, y0, -DEEP), (x1, y1, -DEEP)], float))
            m = np.array((n[0], n[1])) * -0.5; s.quad(cap, (x0, y0, 0.1), (x1, y1, 0.1), (x1 + m[0], y1 + m[1], 0.1), (x0 + m[0], y0 + m[1], 0.1), 1.5, (0, 0, 1))      # The stones of the arch, a hand before the wall.
        s.quad(dark, (-half, -0.8, -DEEP + 0.05), (half, -0.8, -DEEP + 0.05), (half, crown + 0.1, -DEEP + 0.05), (-half, crown + 0.1, -DEEP + 0.05), 4.0); solid.append(np.array([(-half, -0.8, -DEEP), (half, -0.8, -DEEP), (half, crown, -DEEP), (-half, -0.8, -DEEP), (half, crown, -DEEP), (-half, crown, -DEEP)], float))
        land.save(s, f'Portal{name}'); rot = np.array([[c, 0, sn], [0, 1, 0], [-sn, 0, c]])
        for points in solid: land.soups.append(np.asarray(points) @ rot.T + (p[0], y, p[1]))

def beside(land):
    """Where the road goes over the line, each way: a post with crossed boards, and under them on an arm the disc that swings when a train comes."""
    s = Shape(); white = Material('whitewash', colour=(0.8, 0.8, 0.76), rough=0.7); s.lathe(M['concrete'], [(-0.6, 0.3), (0.12, 0.26), (0.14, 0.0)], 8); s.lathe(white, [(0.1, 0.075), (4.1, 0.065), (4.12, 0.0)], 8); s.lathe(BLACK, [(0.1, 0.08), (1.0, 0.078)], 8)
    s.rod(BLACK, (0, 2.95, 0), (-0.95, 2.95, 0), 0.035, 6); s.rod(BLACK, (0, 2.55, 0), (-0.55, 2.93, 0), 0.02, 5); s.box(BLACK, (-1.02, 2.78, -0.1), (-0.78, 3.06, 0.1), 1.0)
    for words, lean, z in (('railroad', 45, 0.1), ('crossing', -45, 0.125)):
        a = math.radians(lean); u, v = np.array((math.cos(a), math.sin(a), 0)), np.array((-math.sin(a), math.cos(a), 0)); w, h = 0.86, 0.86 / signs.shape(words); m = np.array((0, 3.55, z))
        s.quad(SIGNS, m - u * w - v * h, m + u * w - v * h, m + u * w + v * h, m - u * w + v * h, signs.uv(words)); s.quad(white, m + u * w - v * h - (0, 0, 0.012), m - u * w - v * h - (0, 0, 0.012), m - u * w + v * h - (0, 0, 0.012), m + u * w + v * h - (0, 0, 0.012), 1.0)
    s.save('Rail/CrossingPost')
    s = Shape(); s.rod(BLACK, (0, 0, 0), (0, -0.55, 0), 0.018, 5)      # It hangs from its own middle.
    for z, axis in ((0.02, 'z'), (-0.02, '-z')):
        c = (0, -0.82, z); s.lathe(BLACK, [(0.0, 0.3), (0.012, 0.3), (0.012, 0.0)], 18, c, axis=axis); s.lathe(white, [(0.0, 0.26), (0.016, 0.26), (0.016, 0.0)], 18, c, axis=axis); s.lathe(BLACK, [(0.0, 0.13), (0.03, 0.13), (0.03, 0.1)], 12, c, axis=axis)
        s.lathe(Material('redglass', colour=(0.5, 0.02, 0.02), rough=0.15, glow=(1.0, 0.05, 0.03)), [(0.028, 0.1), (0.045, 0.07), (0.05, 0.0)], 10, c, axis=axis)
    s.save('Rail/CrossingDisc')

# --- what runs on it ------------------------------------------------------------------------------
def _bogie(s, z, iron, wide=1.0, wheels=(-0.9, 0.9), r=0.42):
    s.box(iron, (-0.95 * wide, 0.42, z - 1.25), (-0.8 * wide, 0.7, z + 1.25), 1.0); s.box(iron, (0.8 * wide, 0.42, z - 1.25), (0.95 * wide, 0.7, z + 1.25), 1.0); s.box(iron, (-0.95, 0.5, z - 0.22), (0.95, 0.95, z + 0.22), 1.0)
    for zz in wheels:
        s.rod(iron, (-0.8, r, z + zz), (0.8, r, z + zz), 0.06, 6)
        for x in (-GAUGE, GAUGE): s.lathe(iron, [(-0.06, 0.0), (-0.06, r), (0.06, r), (0.06, 0.0)], 14, (x, r, z + zz), axis='x')

def stock():
    """The engine with its tender, and the cars it draws. Each lies on the rails at nought, looks along -z, and is as long as `CARS` says."""
    iron = Material('traniron', colour=(0.035, 0.034, 0.035), rough=0.6, metal=0.4); black = Material('locoblack', colour=(0.022, 0.024, 0.028), rough=0.34, metal=0.35); red = Material('locored', colour=(0.4, 0.05, 0.035), rough=0.5); brass = Material('brass', colour=(0.75, 0.55, 0.22), rough=0.3, metal=0.9); steel = Material('rodsteel', colour=(0.5, 0.5, 0.5), rough=0.3, metal=0.9)
    glass = Material('cabglass', colour=(0.03, 0.035, 0.04), rough=0.1)
    s = Shape(); y = 2.2; s.box(iron, (-0.5, 0.72, -4.4), (0.5, 1.05, 4.9), 1.0)
    s.lathe(black, [(-4.25, 0.0), (-4.22, 0.5), (-4.12, 0.62), (-4.12, 0.86), (-2.7, 0.86), (-2.7, 0.83), (0.8, 0.86), (2.4, 0.96)], 20, (0, y, 0), axis='z', metres=2.0); s.lathe(iron, [(-4.3, 0.0), (-4.3, 0.09), (-4.2, 0.1)], 8, (0, y, 0), axis='z')
    for z in (-1.7, -0.4, 0.9): s.lathe(brass if z == 0.9 else iron, [(z, 0.87), (z, 0.885), (z + 0.07, 0.885), (z + 0.07, 0.87)], 20, (0, y, 0), axis='z')      # Bands round the boiler.
    s.lathe(black, [(2.9, 0.27), (3.15, 0.22), (3.95, 0.25), (4.02, 0.36), (4.2, 0.37), (4.2, 0.25), (3.6, 0.2)], 14, (0, 0, -3.45)); s.lathe(black, [(2.95, 0.37), (3.35, 0.35), (3.6, 0.22), (3.68, 0.0)], 14, (0, 0, -1.3)); s.lathe(brass, [(2.95, 0.4), (3.0, 0.37), (3.4, 0.35), (3.72, 0.2), (3.8, 0.0)], 14, (0, 0, 0.55))
    s.box(black, (-0.17, 3.02, -4.28), (0.17, 3.42, -3.95), 1.0); s.lathe(LAMPGLASS, [(0.0, 0.14), (0.03, 0.13), (0.05, 0.0)], 12, (0, 3.22, -4.28), axis='-z'); s.lathe(brass, [(3.1, 0.05), (3.3, 0.04)], 6, (0, 0, -2.5)); s.lathe(brass, [(3.18, 0.14), (3.24, 0.11), (3.36, 0.08), (3.42, 0.0)], 10, (0, 0, -2.5))
    for sgn in (-1, 1):
        a, b = sorted((sgn * 0.7, sgn * 1.38)); s.box(iron, (a, 1.62, -4.2), (b, 1.69, 2.4), 1.0); s.box(red, (min(sgn * 1.36, sgn * 1.4), 1.6, -4.2), (max(sgn * 1.36, sgn * 1.4), 1.71, 2.4), 1.0)
        s.lathe(black, [(-4.2, 0.0), (-4.2, 0.36), (-3.0, 0.36), (-3.0, 0.0)], 14, (sgn * 1.12, 0.82, 0), axis='z'); s.box(black, (sgn * 1.12 - 0.26, 1.1, -4.1), (sgn * 1.12 + 0.26, 1.62, -3.1), 1.0); s.rod(steel, (sgn * 1.12, 0.82, -3.0), (sgn * 1.12, 0.82, -2.3), 0.04, 6)
        s.rod(brass, (sgn * 0.98, 2.62, -4.0), (sgn * 1.0, 2.7, 2.3), 0.02, 5); s.rod(iron, (sgn * 0.45, 1.65, -4.25), (sgn * 0.95, 1.05, -4.55), 0.03, 5)
    s.box(red, (-1.3, 0.82, -4.62), (1.3, 1.12, -4.4), 1.0)                      # The beam, and before it what keeps cows off the line.
    for k in range(11): x = -1.1 + k * 0.22; tip = 5.35 - abs(x) * 0.62; s.rod(iron, (x * 0.96, 0.92, -4.6), (x, 0.13, -tip), 0.032, 5)
    for sgn in (-1, 1): s.rod(iron, (0, 0.13, -5.35), (sgn * 1.1, 0.13, -4.68), 0.045, 5)
    for x in (-GAUGE, GAUGE): s.lathe(iron, [(-0.06, 0.0), (-0.06, 0.4), (0.06, 0.4), (0.06, 0.0)], 14, (x, 0.4, -3.6), axis='x')
    # The cab: a side with a window in it on either hand, a front with two, a roof; open towards the tender.
    for sgn in (-1, 1):
        x = sgn * 1.4; s.box(black, (min(x, x - sgn * 0.05), 1.3, 2.4), (max(x, x - sgn * 0.05), 2.35, 4.7), 1.0)
        for z0, z1 in ((2.4, 2.6), (3.5, 3.62), (4.5, 4.7)): s.box(black, (min(x, x - sgn * 0.05), 2.35, z0), (max(x, x - sgn * 0.05), 3.2, z1), 1.0)
        s.box(black, (min(x, x - sgn * 0.05), 3.1, 2.4), (max(x, x - sgn * 0.05), 3.35, 4.7), 1.0); a, b = sorted((sgn * 0.98, sgn * 1.4)); s.box(black, (a, 1.3, 2.4), (b, 3.35, 2.46), 1.0); s.box(glass, (sorted((sgn * 1.04, sgn * 1.32))[0], 2.45, 2.385), (sorted((sgn * 1.04, sgn * 1.32))[1], 3.05, 2.39), 1.0)
        n = signs.shape('railway'); s.quad(SIGNS, *[(x + sgn * 0.004, v, 3.55 + sgn * u) for u, v in ((0.95, 1.86 - 0.95 / n), (-0.95, 1.86 - 0.95 / n), (-0.95, 1.86 + 0.95 / n), (0.95, 1.86 + 0.95 / n))], signs.uv('railway'))
    s.box(black, (-0.98, 3.05, 2.4), (0.98, 3.35, 2.46), 1.0); s.flat(iron, -1.4, 2.4, 1.4, 4.9, 1.32, 1.0); roof = [[(x, 3.35 + 0.34 * math.cos(x / 1.55 * math.pi / 2), z) for x in np.linspace(-1.55, 1.55, 9)] for z in (2.25, 5.0)]; s.grid(black, roof, inside=(0, 0, 3)); s.grid(Material('cabdark', colour=(0.02, 0.02, 0.02), rough=0.9), [row[::-1] for row in roof], inside=(0, 90, 3))
    s.box(iron, (-0.75, 0.9, 1.4), (0.75, 1.75, 3.2), 1.0); s.box(red, (-1.3, 0.8, 4.75), (1.3, 1.1, 4.95), 1.0); s.save('Rail/Engine')
    # Three axles with driving wheels, one model: a tyre, spokes, a weight against the crank. And the rods from wheel to wheel.
    s = Shape(); r = 0.74; s.rod(iron, (-0.75, 0, 0), (0.75, 0, 0), 0.09, 8)
    for x, sgn in ((-GAUGE, -1), (GAUGE, 1)):
        s.lathe(iron, [(-0.065, r - 0.1), (-0.065, r + 0.03), (0.0, r), (0.065, r), (0.065, r - 0.1), (-0.065, r - 0.1)], 24, (x, 0, 0), axis='x'); s.lathe(iron, [(-0.08, 0.0), (-0.08, 0.16), (0.1, 0.16), (0.1, 0.0)], 10, (x, 0, 0), axis='x')
        for k in range(11): a = k * 2 * math.pi / 11; s.rod(iron, (x, 0.12 * math.cos(a), 0.12 * math.sin(a)), (x, (r - 0.08) * math.cos(a), (r - 0.08) * math.sin(a)), 0.034, 4)
        s.box(iron, (x - 0.05, -r + 0.12, -0.3), (x + 0.05, -r + 0.34, 0.3), 1.0); s.rod(steel, (x, 0.32, 0), (x + sgn * 0.3, 0.32, 0), 0.055, 8)
    s.save('Rail/Drivers')
    s = Shape()
    for sgn in (-1, 1): s.box(steel, (min(sgn * 0.88, sgn * 0.94), -0.06, -1.75), (max(sgn * 0.88, sgn * 0.94), 0.06, 1.75), 1.0); s.rod(steel, (sgn * 1.0, 0.0, 0.0), (sgn * 1.1, 0.0, -2.3), 0.05, 6)
    s.save('Rail/Rods')
    s = Shape(); s.box(black, (-1.36, 1.0, -3.3), (1.36, 2.55, 3.3), 2.0); s.box(red, (-1.38, 0.86, -3.4), (1.38, 1.02, 3.4), 1.0); _bogie(s, -2.0, iron); _bogie(s, 2.0, iron)
    rng = random.Random(3); coal = Material('coal', 'Ground/rock', colour=(0.06, 0.06, 0.065), rough=0.6); s.grid(coal, [[(x, 2.5 + 0.75 * max(0.0, 1 - (x / 1.3) ** 2) * max(0.0, 1 - ((z + 1.0) / 2.3) ** 2) + rng.uniform(-0.05, 0.08), z) for x in np.linspace(-1.3, 1.3, 9)] for z in np.linspace(-3.25, 1.4, 14)], 1.0, inside=(0, -9, 0)); s.lathe(black, [(2.55, 0.3), (2.7, 0.3), (2.72, 0.0)], 12, (0, 0, 2.4))
    n = signs.shape('railway')
    for sgn in (-1, 1): s.quad(SIGNS, *[(sgn * 1.364, v, sgn * u) for u, v in ((2.6, 1.8 - 2.6 / n), (-2.6, 1.8 - 2.6 / n), (-2.6, 1.8 + 2.6 / n), (2.6, 1.8 + 2.6 / n))], signs.uv('railway'))
    s.save('Rail/Tender')
    for name, tint, seed in (('Boxcar', (0.62, 0.24, 0.17), 1), ('Boxcar2', (0.42, 0.34, 0.24), 2)):
        s = Shape(); wood = Material(name.lower(), 'Ground/planks', colour=tint, rough=0.85); l, h0, h1 = 5.25, 1.02, 3.55
        for sgn in (-1, 1):
            x = sgn * 1.4; s.quad(wood, (x, h0, sgn * l), (x, h0, -sgn * l), (x, h1, -sgn * l), (x, h1, sgn * l), ((0, 0), (0, 10.5 / 1.6), (1.6, 10.5 / 1.6), (1.6, 0)), (sgn, 0, 0)); s.quad(wood, (-sgn * 1.4, h0, sgn * l), (sgn * 1.4, h0, sgn * l), (sgn * 1.4, h1, sgn * l), (-sgn * 1.4, h1, sgn * l), ((0, 0), (0, 1.75), (1.6, 1.75), (1.6, 0)), (0, 0, sgn))
            a, b = sorted((x, x + sgn * 0.07)); s.box(wood, (a, h0 + 0.05, -0.95), (b, h1 - 0.12, 0.95), 1.2); s.rod(iron, (x + sgn * 0.09, h1 - 0.08, -2.2), (x + sgn * 0.09, h1 - 0.08, 2.2), 0.03, 5)
            for z in (-0.6, 0.6): s.box(iron, (a, h0 + 0.05, z - 0.03), (b + 0.02 * (sgn > 0), h1 - 0.12, z + 0.03), 1.0)
            for k in range(6): s.rod(iron, (x + sgn * 0.05, 1.25 + k * 0.38, sgn * (l - 0.55)), (x + sgn * 0.05, 1.25 + k * 0.38, sgn * (l - 0.1)), 0.018, 4)
            s.quad(SIGNS, *[(x + sgn * 0.006, v, sgn * (u + 3.0)) for u, v in ((1.5, 2.7 - 1.5 / n), (-1.5, 2.7 - 1.5 / n), (-1.5, 2.7 + 1.5 / n), (1.5, 2.7 + 1.5 / n))], signs.uv('railway'))
        s.box(iron, (-1.3, 0.8, -l), (1.3, h0, l), 1.0); s.grid(Material('railroof', colour=(0.1, 0.1, 0.1), rough=0.8), [[(x, h1 + 0.28 * (1 - abs(x) / 1.5), z) for x in (-1.5, 0.0, 1.5)] for z in (-l - 0.08, l + 0.08)], inside=(0, 0, 0), flat=True); s.box(M['planks'], (-0.25, h1 + 0.28, -l), (0.25, h1 + 0.34, l), 1.0, 'b'); _bogie(s, -3.7, iron); _bogie(s, 3.7, iron); s.save('Rail/' + name)
    s = Shape(); s.box(M['planks'], (-1.4, 0.95, -5.25), (1.4, 1.15, 5.25), 2.0); s.box(iron, (-0.5, 0.6, -5.2), (0.5, 0.95, 5.2), 1.0); _bogie(s, -3.7, iron); _bogie(s, 3.7, iron); bark, cut = Material('bark', 'Ground/bark'), Material('sawn', colour=(0.62, 0.46, 0.28), rough=0.9)
    for level_, n_ in enumerate((5, 4, 3, 2)):
        for k in range(n_):
            x = (k - (n_ - 1) / 2) * 0.5; yy = 1.4 + level_ * 0.43; e = rng.uniform(-0.2, 0.2); s.lathe(bark, [(-4.7 + e, 0.24), (4.7 + e, 0.22)], 9, (x, yy, 0), axis='z', metres=1.0); s.lathe(cut, [(4.7 + e, 0.22), (4.7 + e, 0.0)], 9, (x, yy, 0), axis='z'); s.lathe(cut, [(4.7 - e, 0.24), (4.7 - e, 0.0)], 9, (x, yy, 0), axis='-z')
    for z in (-3.6, 0.0, 3.6):
        for x in (-1.33, 1.33): s.box(M['planks'], (x - 0.06, 1.1, z - 0.06), (x + 0.06, 2.9, z + 0.06), 1.0)
    s.save('Rail/Logs')
    s = Shape(); wood = Material('caboose', 'Ground/planks', colour=(0.75, 0.16, 0.1), rough=0.8); s.box(wood, (-1.35, 1.0, -3.2), (1.35, 3.2, 3.2), 1.4); s.box(iron, (-1.3, 0.8, -4.1), (1.3, 1.0, 4.1), 1.0); s.box(wood, (-1.1, 3.3, -0.9), (1.1, 4.15, 0.9), 1.4); roof = Material('railroof', colour=(0.1, 0.1, 0.1), rough=0.8)
    s.box(roof, (-1.5, 3.2, -4.1), (1.5, 3.34, 4.1), 1.0); s.box(roof, (-1.2, 4.15, -1.05), (1.2, 4.25, 1.05), 1.0); s.lathe(iron, [(3.3, 0.08), (4.5, 0.08), (4.52, 0.13), (4.6, 0.0)], 8, (0.7, 0, 2.0)); lit = Material('caboosepane', colour=(0.2, 0.16, 0.1), rough=0.2, glow=(0.55, 0.38, 0.18))
    for sgn in (-1, 1):
        x = sgn * 1.356
        for z in (-2.1, 0.0, 2.1): s.quad(lit, (x, 1.95, z + sgn * 0.33), (x, 1.95, z - sgn * 0.33), (x, 2.7, z - sgn * 0.33), (x, 2.7, z + sgn * 0.33), 1.0)
        s.quad(lit, (sgn * 1.106, 3.5, sgn * 0.6), (sgn * 1.106, 3.5, -sgn * 0.6), (sgn * 1.106, 3.95, -sgn * 0.6), (sgn * 1.106, 3.95, sgn * 0.6), 1.0)
        for xx in (-1.25, 1.25): s.rod(iron, (xx, 1.0, sgn * 4.0), (xx, 3.2, sgn * 4.0), 0.03, 5)
        s.rod(iron, (-1.25, 1.8, sgn * 4.0), (1.25, 1.8, sgn * 4.0), 0.03, 5); s.lathe(Material('redglass', colour=(0.5, 0.02, 0.02), rough=0.15, glow=(1.0, 0.05, 0.03)), [(0.0, 0.08), (0.08, 0.07), (0.1, 0.0)], 8, (0.0, 2.95, sgn * 3.21), axis='z' if sgn > 0 else '-z')
    _bogie(s, -2.4, iron); _bogie(s, 2.4, iron); s.save('Rail/Caboose')
    from . import rail
    rail.side('coach', 15.0, 2.6, (0.07, 0.17, 0.11), (0.62, 0.5, 0.24), 5, 13); rail.car('coach', 15.0, 2.8, 2.6, 1.02, 'Coach', 'railway', None, pole=False, windows=13)

CARS = {'Engine': 10.4, 'Tender': 6.9, 'Boxcar': 10.6, 'Boxcar2': 10.6, 'Logs': 10.6, 'Caboose': 8.3, 'Coach': 15.2}
GOODS = ('Engine', 'Tender', 'Boxcar', 'Logs', 'Boxcar2', 'Boxcar', 'Logs', 'Caboose')
PEOPLE = ('Engine', 'Tender', 'Coach', 'Coach', 'Coach')
TRAINS = (('Goods', GOODS, 13.0, 20.0, True), ('Express', PEOPLE, 17.0, 140.0, False))      # Its name, its cars, metres a second, when it leaves the hill for the first time, and whether it goes east.
EVERY = 260.0                 # Seconds until each comes again.
def places(cars):
    """How far behind its nose the middle of each car of a train is; and how long all of it is."""
    out, at = [], 0.0
    for kind in cars: out.append(at + CARS[kind] / 2); at += CARS[kind] + 0.7
    return out, at - 0.7

def make():
    with together('Palettes/Railway'): stock()
