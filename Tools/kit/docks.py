"""What stands on the pavement before the warehouses and the works: crates, sacks, casks, bales, rope, and the truck that
moves them. Without them a street of gates was a street of walls. All of it has one picture, in which every kind of stuff
has its place: a heap is one draw, and stands beside gates of real planks without looking like a toy."""
import math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from .pictures import normal_map, photo, smooth, store
from .project import DEPS
from .shapes import Material, Shape, rot_y

SIDE = 1024
# Where each stuff lies in the picture: left, top, width, height. The grain of wood goes from left to right, that of staves from top to bottom.
PLACES = {'deal': (0, 0, 512, 192), 'deal2': (512, 0, 512, 192), 'cannery': (0, 192, 256, 176), 'pier': (256, 192, 256, 176), 'up': (512, 192, 256, 176), 'glass': (768, 192, 256, 176),
          'batten': (0, 368, 512, 40), 'batten2': (512, 368, 512, 40), 'staves': (0, 408, 512, 256), 'head': (512, 408, 256, 256), 'drum': (768, 408, 256, 256), 'jute': (0, 664, 512, 180), 'flour': (512, 664, 512, 180),
          'bale': (0, 844, 384, 180), 'rope': (384, 844, 384, 64), 'iron': (384, 908, 128, 64), 'dark': (512, 908, 256, 64), 'cotton': (384, 972, 128, 52), 'rubber': (512, 972, 128, 52)}
STUFF = Material('docks', 'Docks', rough=1.0)

def picture():
    colour, high, rough, metal = np.zeros((SIDE, SIDE, 3), np.float32), np.zeros((SIDE, SIDE), np.float32), np.full((SIDE, SIDE), 0.88, np.float32), np.zeros((SIDE, SIDE), np.float32)
    rng = np.random.default_rng(31); planks = photo('wood_planks_dirt').mean(2); grain = planks / np.maximum(smooth(planks, 26), 0.02); deep = grain.shape[0]
    noise = lambda shape, radius: (lambda a: a / a.std())(smooth(rng.standard_normal(shape), radius))
    def board(rows, columns, base, along, much=0.55):
        """One board, out of some place of the photograph. @param along Whether its grain goes from left to right."""
        h, w = rows.stop - rows.start, columns.stop - columns.start; a, b = (h, w) if along else (w, h); y, x = rng.integers(deep), rng.integers(deep)
        part = grain[np.ix_((np.arange(b) + y) % deep, (np.arange(a) + x) % deep)]; part = part.T if along else part
        colour[rows, columns] = np.asarray(base) * rng.uniform(0.86, 1.1) * (1 + much * (part - 1))[..., None]; high[rows, columns] = 0.004 + 0.0022 * (part - 1)
    def boards(name, base, count, along=True, much=0.55, gap=1):
        x, y, w, h = PLACES[name]; size = (h if along else w) / count
        for k in range(count):
            a, b = round(k * size), round((k + 1) * size); rows, columns = (slice(y + a, y + b), slice(x, x + w)) if along else (slice(y, y + h), slice(x + a, x + b)); board(rows, columns, base, along, much)
            for q in (*range(a, a + gap), *range(b - gap, b)):      # The gap between it and the next.
                line = (y + q, slice(x, x + w)) if along else (slice(y, y + h), x + q); colour[line] *= 0.28; high[line] = 0.0
    def cloth(name, base, step, dirt=0.1):
        """Threads that go over and under each other."""
        x, y, w, h = PLACES[name]; v, u = np.mgrid[0:h, 0:w]; weave = np.where((u // step + v // step) % 2, np.sin(math.pi * (u % step + 0.5) / step), np.sin(math.pi * (v % step + 0.5) / step))
        thread = 1 + 0.07 * noise((h, w), (0.6, 5)) + 0.07 * noise((h, w), (5, 0.6)); stain = 1 + dirt * noise((h, w), 14) * 0.6 + dirt * 0.4 * noise((h, w), 4)
        colour[y:y + h, x:x + w] = np.asarray(base) * ((0.62 + 0.42 * weave) * thread * stain)[..., None]; high[y:y + h, x:x + w] = 0.0022 * weave; rough[y:y + h, x:x + w] = 0.97
    def plain(name, base, r, m, much=0.12):
        x, y, w, h = PLACES[name]; colour[y:y + h, x:x + w] = np.asarray(base) * (1 + much * noise((h, w), 5) + much * 0.5 * noise((h, w), 1))[..., None]; rough[y:y + h, x:x + w] = r; metal[y:y + h, x:x + w] = m
    def words(name, lines, ink, middle=0.5, wide=0.8, tall=0.6, up=False):
        """Through a stencil, by somebody in a hurry: thin here and there, and the boards show through."""
        x, y, w, h = PLACES[name]; mask = Image.new('L', (w, h)); draw = ImageDraw.Draw(mask); each = h * tall / (len(lines) + (1 if up else 0)); top = h * (1 - tall) / 2
        for k, line in enumerate(lines):
            size = int(each * 1.05)
            while True:
                font = ImageFont.truetype(str(DEPS / 'fonts-ofl' / 'Anton-Regular.ttf'), size); box = font.getbbox(line)
                if box[2] - box[0] <= w * wide or size < 9: break
                size -= 1
            draw.text((w * middle - (box[0] + box[2]) / 2, top + each * (k + 0.5) - (box[1] + box[3]) / 2), line, 255, font)
        if up:
            for c in (-1, 1): m, t = w * middle + c * w * 0.2, top + each * len(lines) + each * 0.12; draw.polygon([(m, t), (m - each * 0.5, t + each * 0.5), (m + each * 0.5, t + each * 0.5)], 255); draw.rectangle((m - each * 0.17, t + each * 0.5, m + each * 0.17, t + each * 0.95), 255)
        a = smooth(np.asarray(mask, np.float32) / 255, 0.6) * np.clip(0.72 + 0.22 * noise((h, w), 2.2), 0, 0.92); part = colour[y:y + h, x:x + w]; colour[y:y + h, x:x + w] = part * (1 - a[..., None]) + np.asarray(ink) * a[..., None]
    def edges(name, least=0.55, reach=16):
        """The shade that lies where the battens are."""
        x, y, w, h = PLACES[name]; v, u = np.mgrid[0:h, 0:w]; d = np.minimum(np.minimum(u, w - 1 - u), np.minimum(v, h - 1 - v)); colour[y:y + h, x:x + w] *= (least + (1 - least) * np.clip(d / reach, 0, 1))[..., None]
    pine, grey, black, red = (0.55, 0.43, 0.29), (0.45, 0.375, 0.285), (0.1, 0.095, 0.09), (0.42, 0.11, 0.08)
    boards('deal', pine, 4); boards('deal2', grey, 4)
    for name, base in (('cannery', pine), ('pier', grey), ('up', pine), ('glass', grey)): boards(name, base, 4)
    words('cannery', ['MERROW', 'FISH CANNERY', 'PORT MERROW'], black); words('pier', ['ROURKE BROS.', 'PIER 4'], black, tall=0.5); words('up', ['THIS SIDE UP'], red, tall=0.62, up=True); words('glass', ['FRAGILE', 'GLASS'], red, wide=0.66)
    for name in ('cannery', 'pier', 'up', 'glass'): edges(name)
    boards('batten', (0.5, 0.385, 0.25), 1); boards('batten2', (0.4, 0.33, 0.25), 1); boards('staves', (0.36, 0.235, 0.145), 16, False, 0.7); boards('head', (0.33, 0.22, 0.14), 6, True, 0.7); boards('drum', (0.42, 0.35, 0.27), 6, True, 0.6)
    words('drum', ['CABLE', '600 FT'], black, tall=0.36, wide=0.5); words('head', ['No. 7'], black, tall=0.2, wide=0.4)
    cloth('jute', (0.6, 0.5, 0.36), 3); cloth('flour', (0.66, 0.58, 0.45), 3); cloth('bale', (0.53, 0.43, 0.3), 4, 0.16); words('flour', ['MERROW MILLS', 'FLOUR', '140 LBS'], (0.2, 0.22, 0.3), 0.5, 0.22, 0.4); words('bale', ['COTTON', 'No. 218'], black, tall=0.5, wide=0.42)
    x, y, w, h = PLACES['rope']; v, u = np.mgrid[0:h, 0:w]; strand = np.abs(np.sin(math.pi * (u + v * 0.8) / 16)) ** 0.6; colour[y:y + h, x:x + w] = np.asarray((0.56, 0.45, 0.3)) * ((0.35 + 0.68 * strand) * (1 + 0.09 * noise((h, w), 1)))[..., None]; high[y:y + h, x:x + w] = 0.006 * strand; rough[y:y + h, x:x + w] = 0.97
    plain('iron', (0.21, 0.2, 0.195), 0.6, 0.55, 0.2); boards('dark', (0.22, 0.16, 0.11), 1, True, 0.7); plain('cotton', (0.78, 0.75, 0.68), 0.97, 0.0); plain('rubber', (0.09, 0.088, 0.085), 0.9, 0.0)
    half = lambda a: (a[::2, ::2] + a[1::2, ::2] + a[::2, 1::2] + a[1::2, 1::2]) / 4
    store('Docks.jpg', colour, 90); store('Docks_n.jpg', half(normal_map(high, 0.0035, 0.8)), 85); store('Docks_orm.jpg', half(np.dstack([np.ones_like(rough), rough, metal])), 80)

def lay(name, u, v):
    """Where a point of a stuff lies in the picture, from its top left corner, both between nought and one."""
    x, y, w, h = PLACES[name]; return (x + 2 + np.clip(u, 0, 1) * (w - 4)) / SIDE, (y + 2 + np.clip(v, 0, 1) * (h - 4)) / SIDE
def panel(s, name, a, b, c, d, long=None):
    """A quad with a stuff on it, the whole of it or, with `long`, as much as that many metres are; its grain goes the longer way."""
    a, b, c, d = (np.asarray(p, float) for p in (a, b, c, d)); wide, tall = np.linalg.norm(b - a), np.linalg.norm(d - a); u = [(0, 1), (1, 1), (1, 0), (0, 0)]
    if long:
        turned = tall > wide; most = min(max(wide, tall) / long, 1.0); off = (abs(float(a.sum())) * 7.31) % (1.0 - most + 1e-9); q = [(off, 1), (off + most, 1), (off + most, 0), (off, 0)]; u = [q[k] for k in ((1, 2, 3, 0) if turned else (0, 1, 2, 3))]
    s.quad(STUFF, a, b, c, d, [lay(name, *p) for p in u])
def block(s, name, low, high, skip='', long=1.6, front=None, back=None):
    """A box of a stuff. @param front What its side towards +Z has instead, whole; and `back` that towards -Z. @param skip As for `Shape.box`."""
    (x0, y0, z0), (x1, y1, z1) = low, high
    if 's' not in skip: panel(s, front or name, (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1), None if front else long)
    if 'n' not in skip: panel(s, back or name, (x1, y0, z0), (x0, y0, z0), (x0, y1, z0), (x1, y1, z0), None if back else long)
    if 'e' not in skip: panel(s, name, (x1, y0, z1), (x1, y0, z0), (x1, y1, z0), (x1, y1, z1), long)
    if 'w' not in skip: panel(s, name, (x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0), long)
    if 't' not in skip: panel(s, name, (x0, y1, z1), (x1, y1, z1), (x1, y1, z0), (x0, y1, z0), long)
def turned(s, name, rings, sides, at=(0, 0, 0), axis='y', roll=0, times=1):
    """What a lathe makes, with a stuff once round it. @param roll By how many sides it is turned. @param times How often it goes round."""
    c = Shape(); c.lathe(STUFF, rings, sides, at, 1.0, axis)
    soups = c.parts.pop(STUFF); every = np.concatenate([t for _, _, t in soups]); low, size = every.min(0), np.maximum(np.ptp(every, 0), 1e-9)
    for p, n, t in soups:
        t = ((t - low) / size).reshape(-1, 3, 2); around = t[..., 0] * times + roll / sides; around -= np.floor(around.min(1, keepdims=True) + 1e-6)
        u, v = lay(name, around, t[..., 1]); s.soup(STUFF, p, n, np.stack([u, v], 2).reshape(-1, 2))
def disc(s, name, centre, r, sides, axis, way=1):
    """@param axis 'x' or 'y'. @param way Towards which end of the axis it looks."""
    centre = np.asarray(centre, float); right, up, out = (((0, 0, -way), (0, 1, 0), (way, 0, 0)) if axis == 'x' else ((1, 0, 0), (0, 0, -way), (0, way, 0))); right, up = np.array(right, float), np.array(up, float)
    for k in range(sides):
        a, b = 2 * math.pi * k / sides, 2 * math.pi * (k + 1) / sides; p = lambda q: centre + (right * math.cos(q) + up * math.sin(q)) * r; t = lambda q: lay(name, 0.5 + math.cos(q) / 2, 0.5 - math.sin(q) / 2)
        s.soup(STUFF, [centre, p(a), p(b)], [out] * 3, [lay(name, 0.5, 0.5), t(a), t(b)])

def case(s, at, size, turn, shade, words=None, behind=None):
    """A crate of boards with battens round its edges, and on its side what is in it. @param behind What it says on the other side."""
    c = Shape(); w, h, d = size; wood, dark = ('deal', 'deal2')[shade % 2], ('batten', 'batten2')[shade % 2]; t = 0.022; b = 0.06
    block(c, wood, (-w / 2 + t, 0.02, -d / 2 + t), (w / 2 - t, h - 0.02, d / 2 - t), 'b', 1.3, words, behind)
    for y0, y1 in ((0.0, b), (h - b, h)):
        for z0, z1 in ((-d / 2, -d / 2 + t), (d / 2 - t, d / 2)): block(c, dark, (-w / 2, y0, z0), (w / 2, y1, z1))
        for x0, x1 in ((-w / 2, -w / 2 + t), (w / 2 - t, w / 2)): block(c, dark, (x0, y0, -d / 2 + t), (x1, y1, d / 2 - t))
    for x0, x1 in ((-w / 2, -w / 2 + b), (w / 2 - b, w / 2)):
        for z0, z1 in ((-d / 2, -d / 2 + t), (d / 2 - t, d / 2)): block(c, dark, (x0, b, z0), (x1, h - b, z1), 't')
    s.add(c, at=at, degrees=turn)
def sack(s, at, long, thick, turn, name, roll):
    """Full, and lying on its side: fat in the middle, tied at one end."""
    c = Shape(); n = 8; rings = [(long * (k / n - 0.5), thick * (0.36 + 0.64 * math.sin(math.pi * (0.12 + 0.76 * k / n)) ** 0.6) * (0.45 if k == 0 else 0.5 if k == n else 1.0)) for k in range(n + 1)]
    turned(c, name, [(rings[0][0] - 0.015, 0.0)] + rings + [(rings[-1][0] + 0.03, thick * 0.26), (rings[-1][0] + 0.07, thick * 0.42), (rings[-1][0] + 0.055, 0.0)], 10, axis='x', roll=roll)
    for p, m, t in c.parts[STUFF]:      # It lies flat, and what lies on it presses it flatter.
        m = m * (1, 1.6, 1.0); s.soup(STUFF, (p * (1, 0.62, 1.0)) @ rot_y(turn).T + np.asarray(at, float), (m / np.linalg.norm(m, axis=1, keepdims=True)) @ rot_y(turn).T, t)
def cask(s, at, r, h, lies=None):
    c = Shape(); axis = 'y' if lies is None else 'x'; low = 0 if lies is None else -h / 2; put = lambda y: (0, y, 0) if axis == 'y' else (y, 0, 0)
    turned(c, 'staves', [(low + h * y, r * q) for y, q in ((0.0, 0.84), (0.12, 0.905), (0.3, 0.97), (0.5, 1.0), (0.7, 0.97), (0.88, 0.905), (1.0, 0.84))], 16, axis=axis); disc(c, 'head', put(low + h * 0.985), r * 0.845, 16, axis)
    if lies is not None: disc(c, 'head', put(low + h * 0.015), r * 0.845, 16, axis, -1)
    for y in (0.05, 0.25, 0.75, 0.95): q = r * (0.84 + 0.16 * math.sin(math.pi * y) ** 0.9) + 0.004; e = h * 0.021; turned(c, 'iron', [(low + h * y - e, q), (low + h * y - e, q + 0.005), (low + h * y + e, q + 0.005), (low + h * y + e, q)], 16, axis=axis, times=0.9)
    s.add(c, at=at, degrees=lies or 0)

# Everything stands with its back to the wall at z = 0 and looks out to +z, its foot at y = 0.
def cases(rng):
    """Three below, two on them and one that did not fit."""
    s = Shape(); case(s, (-0.68, 0, 0.42), (0.86, 0.6, 0.62), 2, 0, 'cannery'); case(s, (0.24, 0, 0.45), (0.86, 0.6, 0.66), -3, 1, 'pier'); case(s, (1.02, 0, 0.36), (0.52, 0.44, 0.5), 12, 0, 'up')
    case(s, (-0.55, 0.6, 0.38), (0.72, 0.48, 0.54), -7, 1, 'glass'); case(s, (0.3, 0.6, 0.4), (0.8, 0.54, 0.58), 5, 0, 'cannery'); case(s, (-0.5, 1.08, 0.36), (0.5, 0.36, 0.42), 14, 0); return s
def sacks(rng):
    """On a floor of boards, crosswise, as sacks are laid that they may not slide: four, three, three and one."""
    s = Shape()
    for z in (0.12, 0.42, 0.72): block(s, 'dark', (-0.85, 0.0, z - 0.04), (0.85, 0.07, z + 0.04), 'b')
    for k in range(7): block(s, 'batten2', (-0.85 + k * 0.245, 0.07, 0.05), (-0.85 + k * 0.245 + 0.21, 0.095, 0.79), 'b')
    for row, count in enumerate((4, 3, 3, 1)):
        for k in range(count): sack(s, (-0.62 + 0.415 * (k + (4 - count) / 2), 0.22 + row * 0.225, 0.42 + rng.uniform(-0.03, 0.03)), 0.74, 0.21, 90 + rng.uniform(-7, 7) + (180 if (row + k) % 2 else 0), 'flour' if (row * 3 + k) % 4 else 'jute', rng.randrange(10))
    return s
def casks(rng):
    """Three that stand, and one on its side with a wedge under it."""
    s = Shape(); cask(s, (-0.72, 0, 0.38), 0.31, 0.88); cask(s, (-0.06, 0, 0.36), 0.31, 0.88); cask(s, (-0.4, 0, 0.93), 0.31, 0.88); cask(s, (0.82, 0.31, 0.5), 0.31, 0.88, 84.0)
    for x in (0.55, 1.08): block(s, 'dark', (x - 0.04, 0.0, 0.46), (x + 0.04, 0.07, 0.6), 'b')
    return s
def bales(rng):
    """Of cotton, in jute, with bands of iron round them. They bulge between the bands."""
    s = Shape()
    for k, (x, y, turn) in enumerate(((-0.7, 0.0, 1), (0.52, 0.0, -2), (-0.1, 0.55, 4))):
        c = Shape(); w, h, d = 0.57, 0.55, 0.36; bands = (-0.38, -0.13, 0.13, 0.38); cuts = [-w] + [v for a, b in zip((-w,) + bands, bands + (w,)) for v in ((a + b) / 2, b)]
        out = [0.0 if any(abs(v - q) < 1e-6 for q in bands) else 0.03 if abs(v) < w - 1e-6 else -0.03 for v in cuts]; name = 'bale'
        for a, b, p, q in zip(cuts, cuts[1:], out, out[1:]):
            u0, u1 = (a + w) / (2 * w), (b + w) / (2 * w); t = [lay(name, u0, 1), lay(name, u1, 1), lay(name, u1, 0), lay(name, u0, 0)]
            c.quad(STUFF, (a, 0, d + p), (b, 0, d + q), (b, h + q * 0.6, d + q), (a, h + p * 0.6, d + p), t); c.quad(STUFF, (b, 0, -d - q), (a, 0, -d - p), (a, h + p * 0.6, -d - p), (b, h + q * 0.6, -d - q), t); c.quad(STUFF, (a, h + p * 0.6, d + p), (b, h + q * 0.6, d + q), (b, h + q * 0.6, -d - q), (a, h + p * 0.6, -d - p), [lay('jute', *v) for v in ((u0, 1), (u1, 1), (u1, 0), (u0, 0))])
        for way in (-1, 1): e = [(way * w, 0, way * (d - 0.03)), (way * w, 0, -way * (d - 0.03)), (way * w, h - 0.018, -way * (d - 0.03)), (way * w, h - 0.018, way * (d - 0.03))]; c.quad(STUFF, *e, [lay('jute', *v) for v in ((0, 1), (0.5, 1), (0.5, 0), (0, 0))])
        for q in bands: block(c, 'iron', (q - 0.014, 0.0, -d - 0.006), (q + 0.014, h + 0.006, d + 0.006), 'b')
        for a, b in ((-0.3, 0.13), (0.24, 0.36)): panel(c, 'cotton', (a, b, d + 0.031), (a + 0.09, b + 0.01, d + 0.031), (a + 0.08, b + 0.07, d + 0.036), (a + 0.02, b + 0.055, d + 0.036))      # Where a hook has torn it.
        s.add(c, at=(x, y, 0.42), degrees=turn)
    return s
def ropes(rng):
    """Two coils of a ship's rope, and a drum that a cable came on."""
    s = Shape()
    for (x, z), rows in (((-0.62, 0.42), 6), ((-0.02, 0.5), 3)):
        for k in range(rows): y = k * 0.066; turned(s, 'rope', [(y, 0.2), (y, 0.3), (y + 0.017, 0.335), (y + 0.05, 0.335), (y + 0.068, 0.3), (y + 0.068, 0.2), (y + 0.034, 0.17), (y, 0.2)], 16, (x + rng.uniform(-0.012, 0.012), 0, z + rng.uniform(-0.012, 0.012)), roll=k * 3)
    c = Shape()
    for a, b in ((-0.26, -0.21), (0.21, 0.26)): turned(c, 'batten2', [(a, 0.46), (b, 0.46)], 20, axis='x'); disc(c, 'drum', (b, 0, 0), 0.46, 20, 'x', 1); disc(c, 'drum', (a, 0, 0), 0.46, 20, 'x', -1)
    for k in range(6): a = -0.21 + k * 0.07; turned(c, 'rope', [(a, 0.24), (a + 0.012, 0.27), (a + 0.058, 0.27), (a + 0.07, 0.24)], 16, axis='x', roll=k * 5)
    for way in (-1, 1): disc(c, 'iron', (way * 0.264, 0, 0), 0.06, 8, 'x', way)
    s.add(c, at=(0.85, 0.46, 0.5), degrees=-72); return s
def truck(rng):
    """Of two wheels, for one man: with two crates on it, let down on its foot."""
    s = Shape(); a = math.radians(16); put = lambda x, along, out: (x, 0.16 + along * math.cos(a) + out * math.sin(a), 0.62 - along * math.sin(a) + out * math.cos(a))
    def pole(name, p, q, r):
        c = Shape(); c.rod(STUFF, p, q, r, 6)
        for points, normals, t in c.parts.pop(STUFF): u, v = lay(name, t[:, 1] / max(t[:, 1].max(), 1e-9), t[:, 0] - np.floor(t[:, 0] - 1e-9)); s.soup(STUFF, points, normals, np.stack([u, v], 1))
    for x in (-0.2, 0.2): pole('batten', put(x, -0.08, 0), put(x, 1.12, 0), 0.024); pole('dark', put(x, 1.12, 0), put(x, 1.3, -0.11), 0.021)
    for along in (0.1, 0.42, 0.74, 1.0): pole('iron', put(-0.2, along, 0), put(0.2, along, 0), 0.013)
    pole('iron', (-0.27, 0.13, 0.56), (0.27, 0.13, 0.56), 0.014); q = [put(x, -0.08, d) for x, d in ((-0.24, 0.0), (0.24, 0.0), (0.24, 0.24), (-0.24, 0.24))]; panel(s, 'iron', q[3], q[2], q[1], q[0]); panel(s, 'iron', *q)
    for x in (-0.27, 0.27): turned(s, 'rubber', [(x - 0.022, 0.1), (x - 0.022, 0.13), (x + 0.022, 0.13), (x + 0.022, 0.1)], 14, (0, 0.13, 0.56), 'x'); disc(s, 'iron', (x + 0.018, 0.13, 0.56), 0.105, 14, 'x', 1); disc(s, 'iron', (x - 0.018, 0.13, 0.56), 0.105, 14, 'x', -1)
    c = Shape(); case(c, (0, 0, 0), (0.42, 0.44, 0.34), 0, 1, 'glass'); case(c, (0.01, 0.44, 0.0), (0.38, 0.34, 0.3), 0, 0, 'up'); lean = np.array(((1, 0, 0), (0, math.cos(a), math.sin(a)), (0, -math.sin(a), math.cos(a))))
    for p, n, t in c.parts[STUFF]: s.soup(STUFF, p @ lean.T + np.array(put(0, -0.07, 0.2)), n @ lean.T, t)      # What is on it leans with it.
    case(s, (0.86, 0, 0.36), (0.66, 0.5, 0.52), -8, 1, 'pier'); return s

# How often each is met with, and how wide, high and deep it is for whoever walks into it.
THINGS = {'cases': (0.24, (2.3, 1.4, 0.85)), 'casks': (0.17, (2.3, 0.9, 1.25)), 'sacks': (0.17, (1.75, 1.0, 0.85)), 'bales': (0.15, (2.35, 1.1, 0.8)), 'ropes': (0.12, (2.2, 0.9, 0.95)), 'truck': (0.15, (1.7, 1.4, 0.85))}
MAKERS = [cases, casks, sacks, bales, ropes, truck]

def make(kinds):
    picture()
    # And one by one, as they lie about in yards.
    for name, high, shade, words, behind in (('Crate', 0.9, 0, 'cannery', 'up'), ('Crate2', 0.7, 1, 'pier', 'glass')): s = Shape(); case(s, (0, 0, 0), (0.9, high, 0.9), 0, shade, words, behind); s.save('Props/' + name)
    s = Shape(); cask(s, (0, 0, 0), 0.34, 1.0); s.save('Props/Barrel')
    for maker in MAKERS: name = maker.__name__; maker(random.Random(name)).save('Props/' + name.capitalize()); kinds[name] = (f'Models/Props/{name.capitalize()}.glb', THINGS[name][1], 90)
def along(town, x0, x1, z, looks, seed, often=0.42, every=6.0):
    """Before a front that runs from x0 to x1 and looks to +Z or -Z: here a heap and there one, never two alike beside each other."""
    rng = random.Random(seed); count = max(int((x1 - x0) / every), 1); pitch = (x1 - x0) / count; last = None
    for k in range(count):
        if rng.random() > often: last = None; continue
        name = rng.choices([n for n in THINGS if n != last], [THINGS[n][0] for n in THINGS if n != last])[0]; last = name; spare = max(pitch / 2 - THINGS[name][1][0] / 2 - 0.2, 0.0)
        town.prop(name, x0 + (k + 0.5) * pitch + rng.uniform(-spare, spare), z + looks * rng.uniform(0.05, 0.2), 0 if looks > 0 else 180)
