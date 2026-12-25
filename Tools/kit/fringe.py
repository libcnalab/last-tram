"""Ragged edges for the ground of the lake country.

The ground is a sheet of squares, each of one thing: a meadow would end at a wood along a ruled line, in steps of eight
metres. So what grows grows over the line: along each border lies a strip of the one that is the stronger of the two,
cut out unevenly, no two alike; where it meets a corner, a quarter of a round. The same strips, narrower, lie along
the roads. All are in one picture, so that all of them on a piece of land are drawn at once, and only near the camera.
"""
import math
import numpy as np
from PIL import Image
from .pictures import smooth, store
from .project import ASSETS
from .shapes import Material, Shape

KINDS = ('grass', 'meadow', 'forest')      # What grows over what: each over those before it, and all of them over fields, earth and rock.
LONG, WIDE, ROUND = 8.0, 4.0, 1.9          # A strip as the picture has it, in metres; and how wide it is at either end, so that one goes on in the next.
STRIPS, COLUMNS, ROWS, W, H = 4, 4, 4, 512, 256
OVER = 0.04                                # It lies this much over the ground.
FAR = 230.0                                # Beyond this many metres nobody sees them.
EDGE = Material('fringe', 'Ground/fringe', ext='.png', alpha='MASK', rough=1.0)

def slot(kind, which):
    """Where in the picture: strips 0 to 3 of a kind, or its corner, 4. @return u and v of its near left corner, and how far it reaches."""
    k = KINDS.index(kind) * (STRIPS + 1) + which; return (k % COLUMNS) / COLUMNS, (k // COLUMNS) / ROWS, 1 / COLUMNS, 1 / ROWS

def turned(row):
    """Every other row stands on its head, so that the whole edges of two rows touch: made small, a picture mixes what
    lies side by side, and were it the ragged edge of the row above, a dark line would run along every border."""
    return row % 2 == 0

def picture():
    rng = np.random.default_rng(12); out = np.zeros((ROWS * H, COLUMNS * W, 4), np.float32); others = {s: np.zeros((ROWS * H, COLUMNS * W, 3), np.float32) for s in ('_n', '_orm')}; y, x = np.mgrid[0:H, 0:W]; per = W / LONG; u, v = (x + 0.5) / per, (y + 0.5) / per
    for kind in KINDS:
        # The ground shows five metres of its picture; here it has fewer points a metre, so it is made smaller first.
        def fewer(name): return np.asarray(Image.open(ASSETS / 'Textures' / 'Ground' / name).convert('RGB').resize((int(5 * per),) * 2, Image.LANCZOS), np.float32) / 255
        small = fewer(f'{kind}.jpg'); m = small.shape[0]; more = {s: fewer(f'{kind}{s}.jpg') for s in others}      # Its hollows and its dullness too, or it would be lighter than the ground it belongs to.
        for which in range(STRIPS + 1):
            ox, oy = rng.integers(0, m, 2); colour = small[(y + oy) % m, (x + ox) % m]
            tufts = smooth(rng.standard_normal((H, W)), 2.2); tufts /= tufts.std(); clumps = smooth(rng.standard_normal((H, W)), 9); clumps /= clumps.std()
            if which < STRIPS:
                line = smooth(rng.standard_normal((1, W)), (0, 26))[0]; line /= np.abs(line).max(); fine = smooth(rng.standard_normal((1, W)), (0, 5))[0]; fine /= fine.std()
                calm = np.sin(np.pi * np.clip(u[0] / LONG, 0, 1)) ** 0.5; reach = ROUND + calm * (line * 1.35 + fine * 0.22); inside = np.clip(reach, 0.35, 3.5)[None, :] - v; hold = calm[None, :]
            else:
                inside = ROUND - np.hypot(u, v); hold = np.clip(np.sin(2 * np.arctan2(v, u)), 0, 1) ** 0.5
            alpha = np.clip(0.5 + (inside + (tufts * 0.13 + clumps * 0.2) * hold) * per / 5.0, 0, 1); alpha[v < 0.12] = 1.0 if which < STRIPS else alpha[v < 0.12]
            c, r, _, _ = slot(kind, which); row = round(r * ROWS); place = (slice(row * H, (row + 1) * H), slice(round(c * COLUMNS) * W, (round(c * COLUMNS) + 1) * W)); part = out[place]
            # Where nothing is left of it, its own middling colour: at a distance the picture is made small, and what lies beside an edge comes into it.
            part[..., :3] = np.where((alpha > 0.02)[..., None], colour, colour.mean((0, 1))); part[..., 3] = alpha
            for s, picture in more.items(): others[s][place] = picture[(y + oy) % m, (x + ox) % m]
            if turned(row):
                for a in (out, *others.values()): a[place] = a[place][::-1].copy()
                others['_n'][place][..., 1] = 1 - others['_n'][place][..., 1]      # What leaned up the picture leans down it now.
    store('Ground/fringe.png', out)
    for s, a in others.items(): store(f'Ground/fringe{s}.jpg', a, 82)

def _clip(poly, sign):
    """What of a polygon of (x, z, u, v) lies on one side of a square's diagonal, along which it is folded."""
    out = []
    for a, b in zip(poly, poly[1:] + poly[:1]):
        da, db = (a[0] - a[1]) * sign, (b[0] - b[1]) * sign
        if da >= 0: out.append(a)
        if da * db < 0: t = da / (da - db); out.append(tuple(p + (q - p) * t for p, q in zip(a, b)))
    return out

def _lay(s, land, normals, i, j, poly, cell):
    """Lays a polygon on a square of the ground, a little over it."""
    h = land.h; h0, h1, h2, h3 = h[j, i], h[j, i + 1], h[j + 1, i + 1], h[j + 1, i]; n0, n1, n2, n3 = normals[j, i], normals[j, i + 1], normals[j + 1, i + 1], normals[j + 1, i]
    for sign in (1, -1):
        part = _clip(poly, sign)
        if len(part) < 3: continue
        points, nrm = [], []
        for x, z, _, _ in part:
            a, b = x / cell, z / cell
            if sign > 0: y, n = h0 + (h1 - h0) * a + (h2 - h1) * b, n0 + (n1 - n0) * a + (n2 - n1) * b
            else: y, n = h0 + (h3 - h0) * b + (h2 - h3) * a, n0 + (n3 - n0) * b + (n2 - n3) * a
            points.append((i * cell + x, y + OVER, j * cell + z)); nrm.append(n / np.linalg.norm(n))
        area = sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(part, part[1:] + part[:1])); order = range(len(part)) if area < 0 else range(len(part) - 1, -1, -1); order = list(order)      # Anticlockwise from above.
        for k in range(1, len(order) - 1):
            t = (order[0], order[k], order[k + 1]); s.soup(EDGE, [points[q] for q in t], [nrm[q] for q in t], [part[q][2:] for q in t])

def make(land, cell, side, piece, road):
    """Lays all of them. @return The models by name, and where each lies."""
    rank = {kind: k + 1 for k, kind in enumerate(KINDS)}; kinds = [[land.kind(i, j) for i in range(side)] for j in range(side)]; gy, gx = np.gradient(land.h, cell); normals = np.dstack([-gx, np.ones_like(gx), -gy]); normals /= np.linalg.norm(normals, axis=2, keepdims=True)
    rng = np.random.default_rng(5); pieces = {}; made = {}
    def shape(i, j): return pieces.setdefault((i // piece, j // piece), Shape())
    def uv(kind, which, u, v, flip): c, r, w, h = slot(kind, which); e = 0.004; u = 1 - u if flip else u; v = 1 - v if turned(round(r * ROWS)) else v; return c + w * (e + u * (1 - 2 * e)), r + h * (e + v * (1 - 2 * e))
    get = lambda i, j: kinds[j][i] if 0 <= i < side and 0 <= j < side else None
    for j in range(side):
        for i in range(side):
            mine = rank.get(kinds[j][i], 0)
            if max(land.h[j:j + 2, i:i + 2].ravel()) < -0.4: continue
            for di, dj in ((0, -1), (1, 0), (0, 1), (-1, 0)):      # What grows over the line from each side: into this square, four metres deep.
                other = get(i + di, j + dj)
                if rank.get(other, 0) <= mine: continue
                which, flip = int(rng.integers(STRIPS)), bool(rng.integers(2)); corner = []
                for u, v in ((0, 0), (1, 0), (1, 1), (0, 1)):
                    d = v * WIDE; along = u * cell; x, z = (along, d) if dj < 0 else (along, cell - d) if dj > 0 else (d, along) if di < 0 else (cell - d, along); corner.append((x, z, *uv(other, which, u, v, flip)))
                _lay(shape(i, j), land, normals, i, j, corner, cell)
                # Its back edge is closed down to the ground: one would see in under it, and what is there is of another colour.
                ends = [(x, land.h[j + round(z / cell), i + round(x / cell)], z, s, t) for x, z, s, t in corner[:2]]; low = uv(other, which, 0.0, 0.02, flip)[1]
                wall = [(i * cell + x, y + up, j * cell + z, s, t if up > 0 else low) for x, y, z, s, t in ends for up in (OVER, -0.02)]; wall = [wall[0], wall[2], wall[3], wall[1]]
                out = np.cross(np.subtract(wall[1][:3], wall[0][:3]), np.subtract(wall[3][:3], wall[0][:3]))
                if out[0] * di + out[2] * dj < 0: wall = wall[::-1]
                shape(i, j).soup(EDGE, [wall[t][:3] for t in (0, 1, 2, 0, 2, 3)], [normals[j, i]] * 6, [wall[t][3:] for t in (0, 1, 2, 0, 2, 3)])
            for di, dj in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                other = get(i + di, j + dj)
                if rank.get(other, 0) <= mine or get(i + di, j) == other or get(i, j + dj) == other: continue
                corner = []
                for u, v in ((0, 0), (1, 0), (1, 1), (0, 1)): x, z = u * WIDE, v * WIDE; corner.append((x if di < 0 else cell - x, z if dj < 0 else cell - z, *uv(other, 4, u * 0.5, v, False)))
                _lay(shape(i, j), land, normals, i, j, corner, cell)
    # Along every road, on both sides: grass that comes up to the wheels.
    half = road / 2
    for number, (line, level, closed) in enumerate([(land.path, land.level, True)] + [(line, level, False) for line, level, _ in land.ways]):
        points = np.vstack([line, line[:1]]) if closed else line; high = np.append(level, level[0]) if closed else level; far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(points, axis=0), axis=1))]); stations = np.linspace(0, far[-1], max(2, round(far[-1] / LONG) + 1))
        at = np.stack([np.interp(stations, far, points[:, c]) for c in range(2)], 1); up = np.interp(stations, far, high); way = np.gradient(at, axis=0); way /= np.linalg.norm(way, axis=1)[:, None]; right = np.stack([-way[:, 1], way[:, 0]], 1)
        for k in range(len(at) - 1):
            for sgn in (-1, 1):
                q = (at[k] + at[k + 1]) / 2 + right[k] * sgn * (half + 1.3); i, j = int(q[0] / cell), int(q[1] / cell)
                if not (0 <= i < side and 0 <= j < side) or land.roads.query(q)[0] < half + 0.6 or land.rails.away(*q) < 6.5 or land.wet[j, i] < 9.0: continue      # Not where another road comes to it, nor over the rails, nor on a bridge.
                kind = kinds[j][i] if kinds[j][i] in rank else 'meadow'; which, flip = int(rng.integers(STRIPS)), bool(rng.integers(2)); rows = []
                for m in (k, k + 1):
                    u = m - k; rows.append([((at[m][0] + right[m][0] * sgn * d), up[m] + y, (at[m][1] + right[m][1] * sgn * d), *uv(kind, which, u, v, flip)) for d, y, v in ((half + 1.15, -0.085, 0.0), (half, 0.03, 0.62), (half - 0.7, 0.052, 1.0))])
                s = shape(i, j)
                for a in range(2):
                    p = [rows[0][a], rows[1][a], rows[1][a + 1], rows[0][a + 1]]; n = np.cross(np.subtract(p[1][:3], p[0][:3]), np.subtract(p[3][:3], p[0][:3]))
                    if n[1] < 0: p = p[::-1]
                    s.soup(EDGE, [p[t][:3] for t in (0, 1, 2, 0, 2, 3)], [normals[j, i]] * 6, [p[t][3:] for t in (0, 1, 2, 0, 2, 3)])
    for (pi, pj), s in sorted(pieces.items()):
        # Each about its own middle, which is where a scene puts it: from there the game reckons how far off it is.
        if s.parts: name = f'Fringe{pi:02d}{pj:02d}'; middle = ((pi + 0.5) * piece * cell, 0.0, (pj + 0.5) * piece * cell); land.save(s.moved(middle), name); made[name] = middle
    return made
