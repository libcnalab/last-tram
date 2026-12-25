"""What grows on the ground of the lake country, blade by blade: grass and flowers, wheat, ferns under the trees, reeds
by the water. The game sets it out round the camera and takes it along (Source/Meadow.*); here are the patches it is set
out in, four metres square each, and the map that says what grows where."""
import math, random
import numpy as np
from PIL import Image, ImageDraw
from .pictures import store
from .shapes import Material, Shape

PATCH = 4.0                                        # Metres a side of a patch, and of a square of the map.
COLUMNS, ROWS, CELL, FINER = 4, 2, 256, 4          # The picture: its cells, how many dots each is wide, and how much finer it is drawn.
CARD = Material('meadow', 'Ground/tufts', ext='.png', alpha='MASK', rough=1.0, shine=0.0)
MODELS = {'g': ('MeadowGrass', 'MeadowFlowers'), 'h': ('MeadowWheat',), 'f': ('MeadowFern',), 'r': ('MeadowReeds',)}      # By the letter in the map.

def _blade(draw, x, y, lean, tall, wide, low, high, bend=0.5):
    """A blade from its root to its tip, broad below and pointed above, of one colour below and another above."""
    steps = 7; last = None
    for k in range(steps + 1):
        t = k / steps; px, py = x + lean * tall * (t * (1 - bend) + t * t * bend), y - tall * t * (1 - 0.12 * abs(lean) * t); w = wide * (1 - t) ** 0.7 * 0.5 + 0.6
        if last is not None:
            c = tuple(int(255 * (a + (b - a) * (t ** 0.8))) for a, b in zip(low, high)) + (255,); draw.polygon([(last[0] - last[2], last[1]), (last[0] + last[2], last[1]), (px + w, py), (px - w, py)], fill=c)
        last = (px, py, w)
    return last[0], last[1]

def picture():
    side = CELL * FINER; rng = random.Random(31); sheet = np.zeros((ROWS * CELL, COLUMNS * CELL, 4), np.float32); soil, green, pale, straw = (0.21, 0.21, 0.11), (0.29, 0.34, 0.16), (0.42, 0.43, 0.22), (0.5, 0.46, 0.27)
    def mix(a, b, t): return tuple(p + (q - p) * t for p, q in zip(a, b))
    def grass(draw, count, tall, wide=9.0):
        for _ in range(count):
            x = side * (0.5 + 0.40 * max(-1.0, min(1.0, rng.gauss(0, 0.5)))); high = mix(mix(green, pale, rng.random()), straw, rng.random() ** 3); _blade(draw, x, side, (x / side - 0.5) * 0.9 + rng.uniform(-0.35, 0.35), side * tall * rng.uniform(0.5, 1.0), wide * rng.uniform(0.8, 1.6), mix(soil, green, rng.uniform(0.1, 0.5)), high)
    def short(draw): grass(draw, 130, 0.72)
    def seeds(draw):      # Longer, with ears.
        grass(draw, 80, 0.62)
        for _ in range(26):
            x, y = _blade(draw, side * rng.uniform(0.2, 0.8), side, rng.uniform(-0.3, 0.3), side * rng.uniform(0.7, 0.95), 6, mix(soil, green, 0.5), straw); draw.ellipse((x - 7, y - 6, x + 7, y + 46), fill=tuple(int(255 * v) for v in mix(straw, pale, rng.random())) + (255,))
    def flowers(draw):
        grass(draw, 85, 0.6)
        for colour, count in (((0.86, 0.84, 0.76), 9), ((0.8, 0.62, 0.12), 8), ((0.42, 0.34, 0.62), 5)):      # Daisies, buttercups, and something blue.
            for _ in range(count):
                x, y = _blade(draw, side * rng.uniform(0.15, 0.85), side, rng.uniform(-0.3, 0.3), side * rng.uniform(0.4, 0.85), 6, mix(soil, green, 0.5), green); r = rng.uniform(13, 21)
                for a in range(6): dx, dy = math.cos(a * 1.047) * r * 0.8, math.sin(a * 1.047) * r * 0.55; draw.ellipse((x + dx - r * 0.55, y + dy - r * 0.45, x + dx + r * 0.55, y + dy + r * 0.45), fill=tuple(int(255 * v * rng.uniform(0.85, 1.0)) for v in colour) + (255,))
                draw.ellipse((x - r * 0.35, y - r * 0.3, x + r * 0.35, y + r * 0.3), fill=(150, 110, 30, 255))
    def wheat(draw):
        for _ in range(95):
            x0 = side * rng.uniform(0.0, 1.0); shade = rng.uniform(0.75, 1.1); gold = (0.74 * shade, 0.58 * shade, 0.27 * shade); lean = rng.uniform(-0.12, 0.12); x, y = _blade(draw, x0, side, lean, side * rng.uniform(0.68, 0.86), 8, (0.42 * shade, 0.32 * shade, 0.13 * shade), gold)
            for k in range(7):      # The ear, grain by grain, with its beard.
                gy = y + 58 - k * 13
                for sgn in (-1, 1): gx = x + sgn * 6; draw.ellipse((gx - 7, gy - 11, gx + 7, gy + 11), fill=tuple(int(255 * min(1, v * rng.uniform(0.95, 1.2))) for v in gold) + (255,)); draw.line((gx, gy, gx + sgn * 16, gy - 52), fill=tuple(int(255 * v) for v in gold) + (255,), width=3)
    def fern(draw):
        for k in range(11):
            a = math.pi * (0.08 + 0.84 * (k + rng.uniform(0.1, 0.9)) / 11); long = side * rng.uniform(0.42, 0.56); x, y = side / 2 + rng.uniform(-30, 30), side; dx, dy = math.cos(a), -math.sin(a) * 1.35; shade = rng.uniform(0.7, 1.15); last = (x, y)
            for t in np.linspace(0, 1, 26):
                px, py = x + dx * long * t, y + dy * long * (t - 0.42 * t * t); leaf = side * 0.085 * math.sin(math.pi * min(1.0, 0.18 + 0.82 * t)) ** 0.7 + 5; c = mix((0.13, 0.2, 0.08), (0.27, 0.36, 0.15), t); c = tuple(int(255 * min(1, v * shade)) for v in c) + (255,); wx, wy = px - last[0], py - last[1]; n = math.hypot(wx, wy) or 1; wx, wy = wx / n, wy / n
                for sgn in (-1, 1): ox, oy = -wy * sgn, wx * sgn; draw.polygon([(px - wx * 9, py - wy * 9), (px + ox * leaf + wx * leaf * 0.35, py + oy * leaf + wy * leaf * 0.35), (px + wx * 10, py + wy * 10)], fill=c)
                last = (px, py)
    def twigs(draw):      # What lies and sprouts under trees: a few blades, sticks, brown leaves.
        grass(draw, 38, 0.42, 7)
        for _ in range(9): x, a = side * rng.uniform(0.2, 0.8), rng.uniform(-1.0, 1.0); _blade(draw, x, side, a, side * rng.uniform(0.25, 0.5), 8, (0.18, 0.13, 0.08), (0.3, 0.23, 0.15), 0.1)
        for _ in range(26): x, y, r = side * rng.uniform(0.15, 0.85), side * rng.uniform(0.8, 0.98), rng.uniform(16, 28); draw.ellipse((x - r, y - r * 0.5, x + r, y + r * 0.5), fill=tuple(int(255 * v * rng.uniform(0.6, 1.1)) for v in (0.42, 0.28, 0.13)) + (255,))
    def reeds(draw):
        for _ in range(46): x = side * rng.uniform(0.08, 0.92); _blade(draw, x, side, rng.uniform(-0.22, 0.22), side * rng.uniform(0.55, 0.97), 15, (0.22, 0.23, 0.1), mix((0.42, 0.46, 0.2), straw, rng.random()))
        for _ in range(9): x, y = _blade(draw, side * rng.uniform(0.15, 0.85), side, rng.uniform(-0.1, 0.1), side * rng.uniform(0.68, 0.9), 9, (0.3, 0.3, 0.14), (0.45, 0.42, 0.2)); draw.rounded_rectangle((x - 13, y + 8, x + 13, y + 118), 13, fill=(74, 46, 26, 255))
    for k, paint in enumerate((short, seeds, flowers, wheat, fern, twigs, reeds)):
        image = Image.new('RGBA', (side, side), (0, 0, 0, 0)); paint(ImageDraw.Draw(image)); a = np.asarray(image, np.float32) / 255; a[..., :3] *= a[..., 3:]; a = a.reshape(CELL, FINER, CELL, FINER, 4).mean((1, 3)); much = a[..., 3:]
        colour = np.where(much > 0.03, a[..., :3] / np.maximum(much, 1e-3), a[..., :3].sum((0, 1)) / much.sum()); y, x = divmod(k, COLUMNS); sheet[y * CELL:(y + 1) * CELL, x * CELL:(x + 1) * CELL] = np.concatenate([colour, np.clip(much * 1.3, 0, 1)], 2)
    store('Ground/tufts.png', sheet)

def _card(s, cell, at, turn, wide, tall, up=(0.0, 1.0, 0.0)):
    """A card that stands on the ground, with a front and a back; lit as the ground is, or a meadow would be striped."""
    x, z = at; dx, dz = math.cos(turn) * wide / 2, math.sin(turn) * wide / 2; row, column = divmod(cell, COLUMNS); e = 2.0 / CELL; u0, u1, v0, v1 = (column + e) / COLUMNS, (column + 1 - e) / COLUMNS, (row + e) / ROWS, (row + 1 - e / 2) / ROWS
    p = [(x - dx, -0.05, z - dz), (x + dx, -0.05, z + dz), (x + dx, tall, z + dz), (x - dx, tall, z - dz)]; uv = [(u0, v1), (u1, v1), (u1, v0), (u0, v0)]
    for order in ((0, 1, 2, 0, 2, 3), (0, 2, 1, 0, 3, 2)): s.soup(CARD, [p[i] for i in order], [up] * 6, [uv[i] for i in order])

def models():
    picture(); half = PATCH / 2
    def patch(name, seed, count, cells, wide, tall):
        s, rng = Shape(), random.Random(seed); across = math.ceil(math.sqrt(count)); step = PATCH / across
        for k in range(count):
            x, z = ((k % across) + rng.uniform(0.15, 0.85)) * step - half, ((k // across) + rng.uniform(0.15, 0.85)) * step - half; cell = rng.choice(cells); turn, size = rng.uniform(0, math.pi), rng.uniform(0.6, 1.3)
            for more in (0.0, math.pi / 2 + rng.uniform(-0.3, 0.3)): _card(s, cell, (x, z), turn + more, wide * size, tall * size * rng.uniform(0.9, 1.1))
        s.save('Props/' + name)
    patch('MeadowGrass', 1, 25, (0, 0, 0, 1), 1.05, 0.42); patch('MeadowFlowers', 2, 25, (0, 0, 1, 2, 2), 1.05, 0.46); patch('MeadowFern', 3, 9, (4, 4, 5, 5, 5), 1.25, 0.6); patch('MeadowReeds', 4, 14, (6,), 1.1, 1.75)
    s, rng = Shape(), random.Random(5)      # Wheat stands in rows, and closely.
    for turn in (0.0, math.pi / 2):
        for k in range(5):
            for m in range(3):
                a, b = (k + 0.5) * PATCH / 5 - half + rng.uniform(-0.12, 0.12), (m + 0.5) * PATCH / 3 - half; _card(s, 3, (b, a) if turn == 0.0 else (a, b), turn + rng.uniform(-0.05, 0.05), PATCH / 3 * 1.04, 0.95 * rng.uniform(0.9, 1.1))
    s.save('Props/MeadowWheat')
    # And lies where a car has gone over it: stalks beside and over each other, their ears the way it went, which is -Z.
    s, rng = Shape(), random.Random(6); column, row = 3, 0; e = 2.0 / CELL; u0, u1, v0, v1 = (column + e) / COLUMNS, (column + 1 - e) / COLUMNS, (row + e) / ROWS, (row + 1 - e / 2) / ROWS
    for k in range(30):
        x, z, turn, high = (k % 5 + rng.uniform(0.2, 0.8)) * PATCH / 5 - half, (k // 5 + rng.uniform(0.3, 1.1)) * PATCH / 6 - half + 0.3, rng.gauss(0, 0.3), 0.04 + 0.11 * rng.random(); ahead, aside = np.array((math.sin(turn), 0.0, -math.cos(turn))), np.array((math.cos(turn), 0.0, math.sin(turn))); at = np.array((x, high, z)); wide, long = 0.62, rng.uniform(0.95, 1.2)
        p = [at - aside * wide, at + aside * wide, at + aside * wide + ahead * long - (0, high * 0.5, 0), at - aside * wide + ahead * long - (0, high * 0.5, 0)]; uv = [(u0, v1), (u1, v1), (u1, v0), (u0, v0)]; s.soup(CARD, [p[i] for i in (0, 1, 2, 0, 2, 3)], [(0.0, 1.0, 0.0)] * 6, [uv[i] for i in (0, 1, 2, 0, 2, 3)])
    s.save('Props/MeadowLaid')

def chart(land, cell, side, road):
    """What grows on each patch of the land. @return Its rows from north to south, a letter for each patch; a point where nothing does."""
    rng = np.random.default_rng(77); n = round(cell * side / PATCH); from .pictures import smooth
    thick = smooth(rng.standard_normal((n, n)), 3); thick /= thick.std(); rows = [['.'] * n for _ in range(n)]; per = round(cell / PATCH)
    xs = (np.arange(n) + 0.5) * PATCH; gx, gz = np.meshgrid(xs, xs); away = land.roads.query(np.stack([gx.ravel(), gz.ravel()], 1))[0].reshape(n, n)
    barred = np.zeros((n, n), bool)      # Where something stands: houses, walls, the quay; a tree only takes the patch its trunk is in the middle of.
    boxes = [((c[0], c[2]), (size[0] / 2 + 1.2, size[2] / 2 + 1.2)) for c, size in land.solids if min(size[0], size[2]) > 0.6] + [((t[1], t[3]), (0.8, 0.8)) for t in land.things if not t[0].startswith('#')]
    for (x, z), (hx, hz) in boxes: barred |= (np.abs(gx - x) < hx) & (np.abs(gz - z) < hz)
    for points in land.covered:
        cells = np.clip((points / PATCH).astype(int), 0, n - 1); barred[cells[:, 1], cells[:, 0]] = True
    for j in range(n):
        for i in range(n):
            x, z = xs[i], xs[j]
            if barred[j, i] or away[j, i] < road / 2 + 2.4: continue
            kind, y = land.kind(i // per, j // per), land.height(x, z)
            if y < -0.95 or land.rails.away(x, z) < 5.5: continue
            if kind == 'mud': grows = 'r' if y < 0.1 and thick[j, i] > 0.1 else '.'
            else: grows = {'meadow': 'g', 'grass': 'g', 'wheat': 'h', 'forest': 'f'}.get(kind, '.')
            if y < 0.0 and grows != 'r' or grows == 'g' and thick[j, i] < -1.2 or grows == 'f' and thick[j, i] < -0.3: grows = '.'
            rows[j][i] = grows
    return [''.join(row) for row in rows]

def packed(rows):
    """Each row as letters with how often they come: 'g12.30' is twelve of grass and thirty of nothing."""
    out = []
    for row in rows:
        text, k = '', 0
        while k < len(row):
            m = k
            while m < len(row) and row[m] == row[k]: m += 1
            text += f'{row[k]}{m - k}'; k = m
        out.append(text)
    return out
