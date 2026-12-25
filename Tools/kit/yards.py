"""The yards behind the houses and between the sheds: what they are paved with, and what grows where nobody walks. They
were floored once, as a room is, and a yard of smooth cement the size of a square looked like nothing at all."""
import math, random
import numpy as np
from PIL import Image
from . import city as town, meadow
from .pictures import photo, smooth, store
from .shapes import Shape

PIECE = 56.0      # Metres a side of what grows and is drawn together: it is only drawn near by, and that is measured from its middle.
SIDE, WIDE = 2048, 6.0      # Of the picture, in dots and in metres.
def court():
    """Old stones, laid for carts, that cinders and earth have half covered; weeds in the joints, wet where it is low."""
    rng = np.random.default_rng(57); per = SIDE / WIDE
    def tiled(name, what, times):
        a = Image.fromarray((photo(name, what) * 255).astype(np.uint8)); n = -(-SIDE // times); a = np.asarray(a.resize((n, n), Image.LANCZOS), np.float32) / 255; return np.tile(a, (times, times, 1))[:SIDE, :SIDE]
    def noise(metres): a = smooth(rng.standard_normal((SIDE // 4, SIDE // 4)), metres * per / 4); a = np.asarray(Image.fromarray((a / a.std()).astype(np.float32)).resize((SIDE, SIDE), Image.BICUBIC)); return a
    stones, earth, grass = tiled('cobblestone_05', 'diff', 3), tiled('gravel_road', 'diff', 2), tiled('sparse_grass', 'diff', 4)
    joint = 1 - tiled('cobblestone_05', 'arm', 3)[..., 0]; joint = np.clip(smooth(joint, 1.5) / np.percentile(joint, 97), 0, 1); step = lambda a, low, high: (lambda t: t * t * (3 - 2 * t))(np.clip((a - low) / (high - low), 0, 1))
    grey = lambda a, much: a.mean(2, keepdims=True) + (a - a.mean(2, keepdims=True)) * (1 - much)
    much = 0.62 * noise(0.55) + 0.3 * noise(0.16) + 0.12 * noise(0.03); cover = step(much + 1.1 * joint, 0.25, 0.75)[..., None]      # The joints fill first, and what lies low.
    cinders = grey(earth, 0.72) * np.array((0.66, 0.62, 0.57)) * (1 + 0.12 * noise(0.012) + 0.1 * noise(0.06))[..., None]; a = grey(stones, 0.35) * np.array((0.8, 0.77, 0.73)) * (1 + 0.06 * noise(0.2))[..., None]
    a = a * (1 - cover) + cinders * cover; rim = cover * (1 - cover) * 4; a *= 1 - 0.16 * rim
    green = step(0.6 * noise(0.3) + 0.55 * noise(0.07) + 0.9 * joint, 1.35, 1.9)[..., None] * 0.85; a = a * (1 - green) + grey(grass, 0.25) * np.array((0.62, 0.72, 0.4)) * green
    damp = step(noise(0.6) - 0.25 * noise(0.1), 0.75, 1.5)[..., None] * (1 - green); a *= 1 - 0.36 * damp; a *= (1 + 0.05 * noise(0.9))[..., None]
    lean = lambda name, times: tiled(name, 'nor', times) * 2 - 1; n = lean('cobblestone_05', 3) * (1 - cover) + (lean('gravel_road', 2) * np.array((1.3, 1.3, 1))) * cover; n /= np.linalg.norm(n, axis=2, keepdims=True)
    rough = 0.93 - 0.42 * damp[..., 0] * (1 - 0.4 * green[..., 0]); shade = np.clip(1 - 0.45 * joint * (1 - cover[..., 0]), 0, 1); half = lambda b: (b[::2, ::2] + b[1::2, ::2] + b[::2, 1::2] + b[1::2, 1::2]) / 4
    store('Ground/court.jpg', a, 84); store('Ground/court_n.jpg', half(n) * 0.5 + 0.5, 82); store('Ground/court_orm.jpg', half(half(np.dstack([shade, rough, np.zeros_like(rough)]))), 80)

def _open(c, x, z, wide=0.0):
    """Whether nothing stands on this point of the plan, nor so many metres from it."""
    for (mx, _, mz), (w, h, d) in c.near.get((int(x // 40), int(z // 40)), ()):
        if abs(x - mx) < w / 2 + wide and abs(z - mz) < d / 2 + wide: return False
    return True
def _prepare(c):
    c.near = {}
    for box in c.colliders:
        (mx, my, mz), (w, h, d) = box
        if my + h / 2 < town.KERB + 0.3 or my - h / 2 > 2.0: continue      # The ground itself, and what hangs.
        for a in range(int((mx - w / 2 - 3) // 40), int((mx + w / 2 + 3) // 40) + 1):
            for b in range(int((mz - d / 2 - 3) // 40), int((mz + d / 2 + 3) // 40) + 1): c.near.setdefault((a, b), []).append(box)

PAVED = 'SRDWGY'      # The kinds of block that have such a yard.
def lay(c, marks):
    """What lies in the yards and what grows in them. @param c A `City` whose houses all stand. @param marks The `Marks` it is painted with."""
    _prepare(c); tufts = {}
    def tuft(x, z, tall, rng, y=town.KERB):
        s = tufts.setdefault((int(x // PIECE), int(z // PIECE)), Shape()); s.place((x, y, z), rng.uniform(0, 360)); wide = tall * rng.uniform(1.6, 2.3)
        for turn in (0.0, math.pi / 2 + rng.uniform(-0.4, 0.4)): meadow._card(s, rng.choice((0, 0, 0, 1, 5)), (0, 0), turn, wide, tall)
    for j in range(town.ROWS):
        for i in range(town.COLUMNS):
            kind, rng = town.LAYOUT[j][i], random.Random(i * 91 + j * 407 + 3)
            if kind not in PAVED: continue
            x0, z0 = c.origin(i, j); x1, z1 = x0 + town.block_w(i), z0 + town.BLOCK_D; high = town.KERB + 0.006
            for _ in range(200 if kind in 'WGY' else 120):
                x, z = rng.uniform(x0 + 1.6, x1 - 1.6), rng.uniform(z0 + 1.6, z1 - 1.6)
                if not _open(c, x, z, 0.9): continue
                what = rng.choices(('puddle', 'oil1', 'oil2', 'bits', 'leaves', 'news1', 'news2', 'patch1', None), (16, 10, 10, 10, 9, 3, 3, 3, 60))[0]
                if what: marks.put(what, x, z, rng.uniform(0, 360), high + 0.0007 * rng.randrange(6), rng.uniform(0.7, 1.35))
            boxes = [b for b in c.colliders if x0 < b[0][0] < x1 and z0 < b[0][2] < z1 and b[0][1] + b[1][1] / 2 > town.KERB + 0.5 and b[0][1] - b[1][1] / 2 < 0.6 and max(b[1][0], b[1][2]) > 1.2]
            for (mx, _, mz), (w, _, d) in boxes:      # At the foot of walls and fences, thick here and gone there.
                for (ax, az), (bx, bz), (ox, oz) in (((mx - w / 2, mz - d / 2), (mx + w / 2, mz - d / 2), (0, -1)), ((mx - w / 2, mz + d / 2), (mx + w / 2, mz + d / 2), (0, 1)), ((mx - w / 2, mz - d / 2), (mx - w / 2, mz + d / 2), (-1, 0)), ((mx + w / 2, mz - d / 2), (mx + w / 2, mz + d / 2), (1, 0))):
                    long = math.dist((ax, az), (bx, bz)); at, phase = rng.uniform(0, 0.8), rng.uniform(0, 6.28)
                    while at < long:
                        x, z = ax + (bx - ax) * at / long + ox * 0.12, az + (bz - az) * at / long + oz * 0.12; thick = math.sin(at * 0.7 + phase) + 0.5 * math.sin(at * 1.9 + phase * 2)
                        if thick > 0.35 and x0 + 1.0 < x < x1 - 1.0 and z0 + 1.0 < z < z1 - 1.0 and _open(c, x, z): tuft(x, z, rng.uniform(0.14, 0.24) + 0.12 * max(thick - 0.6, 0) * rng.random(), rng)
                        at += rng.uniform(0.35, 0.9)
    for kind, x, y, z, _ in c.props:      # Round the feet of trees that stand in grass, where no mower comes.
        if kind not in ('tree', 'tree2', 'bush'): continue
        rng = random.Random(int(x * 11 + z * 5))
        for k in range(rng.randint(3, 6)): a = rng.uniform(0, 6.28); r = (0.34 if kind != 'bush' else 0.55) + rng.uniform(0, 0.22); tuft(x + r * math.cos(a), z + r * math.sin(a), rng.uniform(0.12, 0.26), rng, y)
    for (a, b), s in sorted(tufts.items()):
        name = f'Weeds{a}_{b}'; s = town.bent(s.place()); mx, mz = (float(v) for v in town.bend((a + 0.5) * PIECE, (b + 0.5) * PIECE)); mx, mz = round(mx, 1), round(mz, 1)
        for material, soups in s.parts.items(): s.parts[material] = [(p - (mx, 0, mz), n, t) for p, n, t in soups]
        s.save('City/' + name); c.models.append(name); c.places[name] = (mx, 0.0, mz)
    return sum(len(p) // 24 for s in tufts.values() for parts in s.parts.values() for p, _, _ in parts)
