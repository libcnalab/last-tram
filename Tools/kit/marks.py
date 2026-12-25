"""What use leaves on the streets of Port Merrow: covers of sewers and coal holes, drains at the kerb, patches and cracks,
oil, lines of paint, gratings round trees, cellar doors, newspapers, and the dirt along kerbs and walls.

All of it is one picture and one mesh that lies a finger's breadth over the ground, so all of it is one draw."""
import math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from . import city as town
from .pictures import normal_map, smooth, store
from .project import DEPS
from .shapes import Material, Shape

WIDE, HIGH, GAP = 2048, 1024, 8
# Strips go round the picture, so one of them can be as long as a street. Metres across, and pixels to a metre along.
STRIPS = {'gutter': 0.64, 'foot': 0.64, 'drip': 1.1, 'line': 0.16}; ALONG = 102.4
# Everything else: how large it is in metres, and pixels to a metre.
CELLS = {'sewer': (0.86, 0.86, 300), 'power': (0.86, 0.86, 300), 'water': (0.42, 0.42, 300), 'coal': (0.46, 0.46, 300), 'drain': (0.95, 0.5, 300), 'hatch': (1.7, 1.3, 230), 'grate': (1.2, 1.2, 230),
         'patch1': (2.6, 1.7, 130), 'patch2': (3.4, 1.3, 130), 'crack1': (5.0, 0.9, 110), 'crack2': (4.2, 1.1, 110), 'oil1': (1.3, 1.3, 150), 'oil2': (1.0, 1.0, 150),
         'news1': (0.42, 0.58, 330), 'news2': (0.6, 0.44, 330), 'bits': (0.8, 0.8, 200), 'leaves': (1.8, 1.8, 130), 'puddle': (2.4, 1.6, 100)}
PLACES = {}
def _pack():
    y = 0
    for name, across in STRIPS.items(): h = round(across * 100); PLACES[name] = (0, y, WIDE, h); y += h + GAP
    x = row = 0
    for name, (w, h, scale) in sorted(CELLS.items(), key=lambda c: -c[1][1] * c[1][2]):
        w, h = round(w * scale), round(h * scale)
        if x + w > WIDE: x, y, row = 0, y + row + GAP, 0
        PLACES[name] = (x, y, w, h); x += w + GAP; row = max(row, h)
    assert y + row <= HIGH, y + row
_pack()

# --- the picture ------------------------------------------------------------------------------------
class Cell:
    """One of them, from above. Lengths are metres from its middle."""
    def __init__(self, name, seed):
        _, _, self.w, self.h = PLACES[name]; self.rng = np.random.default_rng(seed); across = STRIPS.get(name); self.sx = ALONG if across else CELLS[name][2]; self.sy = 100.0 if across else self.sx
        self.x, self.y = np.meshgrid((np.arange(self.w) + 0.5 - self.w / 2) / self.sx, (np.arange(self.h) + 0.5 - self.h / 2) / self.sy)
        self.colour = np.full((self.h, self.w, 3), 0.1); self.alpha = np.zeros((self.h, self.w)); self.height = np.zeros((self.h, self.w)); self.rough = np.full((self.h, self.w), 0.95)
    def noise(self, metres, along=None):
        a = smooth(self.rng.standard_normal((self.h, self.w)), (metres * self.sy, (along or metres) * self.sx)); return (a - a.mean()) / a.std()
    def edge(self, inside): return np.clip(inside * self.sx + 0.5, 0, 1)      # Inside is how far within a line a point lies.
    def paint(self, where, colour, rough=None):
        w = where[..., None]; self.colour = self.colour * (1 - w) + np.asarray(colour) * w
        if rough is not None: self.rough = self.rough * (1 - where) + rough * where
    def words(self, lines, size, step):
        """Letters of these heights, in metres, one line under the other about the middle."""
        im = Image.new('L', (self.w, self.h)); d = ImageDraw.Draw(im); font = ImageFont.truetype(str(DEPS / 'fonts-ofl' / 'Anton-Regular.ttf'), round(size * self.sy))
        for k, line in enumerate(lines): d.text((self.w / 2, self.h / 2 + (k - (len(lines) - 1) / 2) * step * self.sy), line, 255, font, anchor='mm')
        return np.asarray(im, float) / 255

def _iron(c, raised, dirt=0.25):
    """Cast iron: black where nothing touches it, polished where wheels and soles do, rust and dirt between."""
    n = c.noise(0.05); c.paint(np.ones_like(raised), (0.135, 0.125, 0.115), 0.8); c.paint(raised * np.clip(0.75 + 0.2 * n, 0, 1), (0.33, 0.32, 0.31), 0.42); c.paint(np.clip(c.noise(0.03) - 1.0, 0, 1) * dirt * (1 - raised), (0.3, 0.2, 0.13)); c.height += raised * 0.005

def _cover(c, radius, lines, size):
    far = np.hypot(c.x, c.y); squares = np.minimum(np.abs((c.x / 0.05) % 1 - 0.5), np.abs((c.y / 0.05) % 1 - 0.5)); raised = np.clip((0.36 - np.maximum(np.abs((c.x / 0.05) % 1 - 0.5), np.abs((c.y / 0.05) % 1 - 0.5))) * 12, 0, 1)
    if lines:
        step = size * 1.35; band = c.edge(step * len(lines) / 2 + size * 0.15 - np.abs(c.y)) * c.edge(radius * 0.8 - np.abs(c.x)); raised = raised * (1 - band) + c.words(lines, size, step) * band
    rim = c.edge(far - radius * 0.86) * c.edge(radius * 0.92 - far); frame = c.edge(far - radius * 0.95); raised = np.maximum(raised * c.edge(radius * 0.84 - far), np.maximum(rim, frame)); _iron(c, raised)
    seam = c.edge(far - radius * 0.92) * c.edge(radius * 0.95 - far); c.paint(seam, (0.03, 0.03, 0.03)); c.height -= seam * 0.01
    c.alpha = np.maximum(c.edge(radius - far), 0.5 * np.clip(1 - (far - radius) / 0.055, 0, 1) ** 1.5); c.paint(1 - c.edge(radius - far), (0.08, 0.075, 0.07), 0.95)

def _drain(c):
    w, h = 0.44, 0.21; inside = np.minimum(w - np.abs(c.x), h - np.abs(c.y)); slots = np.clip((np.abs((c.x / 0.062) % 1 - 0.5) - 0.2) * 14, 0, 1) * c.edge(inside - 0.045) * np.clip((np.abs(c.y) - 0.012) * c.sx, 0, 1)
    _iron(c, c.edge(inside) * (1 - slots)); c.paint(slots, (0.012, 0.012, 0.012), 0.95); c.height -= slots * 0.012; c.alpha = np.maximum(c.edge(inside), 0.6 * np.clip(1 + inside / 0.04, 0, 1)); c.paint(1 - c.edge(inside), (0.07, 0.065, 0.06), 0.95)

def _hatch(c):
    """Two leaves of steel over the steps to a cellar."""
    w, h = 0.8, 0.6; inside = np.minimum(w - np.abs(c.x), h - np.abs(c.y)); u, v = (c.x + c.y) / 0.045, (c.x - c.y) / 0.045; diamonds = np.clip((0.2 - np.minimum(np.abs(u % 1 - 0.5) + 0.35 * np.abs(v % 1 - 0.5), np.abs(v % 1 - 0.5) + 0.35 * np.abs(u % 1 - 0.5))) * 9, 0, 1)
    c.paint(np.ones_like(u), (0.25, 0.26, 0.265), 0.62); c.paint(diamonds * 0.7, (0.4, 0.41, 0.41), 0.45); c.paint(np.clip(c.noise(0.07) * 0.6 + c.noise(0.02) * 0.4 - 0.7, 0, 1) * 0.8, (0.33, 0.2, 0.12), 0.9)
    frame = 1 - c.edge(inside - 0.05); c.paint(frame, (0.17, 0.17, 0.165), 0.6); c.height += diamonds * 0.002 + frame * 0.006
    for gap in (c.edge(0.005 - np.abs(c.x)) * (1 - frame), c.edge(0.004 - np.abs(inside - 0.05))): c.paint(gap, (0.03, 0.03, 0.03), 0.95); c.height -= gap * 0.01
    for x in (-0.13, 0.13):      # Rings let into the leaves, to lift them by.
        far = np.hypot(c.x - x, c.y - 0.1); c.paint(c.edge(0.055 - far), (0.05, 0.05, 0.05), 0.9); ring = c.edge(0.045 - far) * c.edge(far - 0.032); c.paint(ring, (0.42, 0.41, 0.4), 0.4)
    c.alpha = np.maximum(c.edge(inside), 0.55 * np.clip(1 + inside / 0.045, 0, 1)); c.paint(1 - c.edge(inside), (0.08, 0.075, 0.07), 0.95)

def _grate(c):
    far, square = np.hypot(c.x, c.y), np.maximum(np.abs(c.x), np.abs(c.y)); angle = np.arctan2(c.y, c.x) / (2 * math.pi) * 40; bars = np.clip((np.abs(angle % 1 - 0.5) - 0.17) * np.maximum(far, 0.05) * 60, 0, 1); slots = bars * c.edge(far - 0.27) * c.edge(0.52 - square) * (1 - c.edge(0.018 - np.abs(far - 0.42)))
    _iron(c, 1 - slots); c.paint(slots, (0.03, 0.026, 0.02), 0.95); c.height -= slots * 0.012; seam = c.edge(0.005 - np.abs(c.x)) * c.edge(far - 0.25); c.paint(seam, (0.04, 0.04, 0.04))
    earth = c.edge(0.23 - far); c.paint(earth, (0.2, 0.15, 0.105), 0.97); c.paint(earth * np.clip(c.noise(0.012) * 0.3, 0, 1), (0.36, 0.28, 0.19)); c.alpha = c.edge(0.58 - square)

def _patch(c, w, h):
    """Where they dug, and filled it with tar and stones: its rim is sealed and darker."""
    r = 0.12; d = r - np.hypot(np.maximum(np.abs(c.x) - w + r, 0), np.maximum(np.abs(c.y) - h + r, 0)); inside = np.where(np.maximum(np.abs(c.x) - w, np.abs(c.y) - h) < -r, r, d) + 0.018 * c.noise(0.12) + 0.006 * c.noise(0.02)
    grain = c.noise(0.012); c.paint(np.ones_like(d), (0.17, 0.168, 0.165), 0.9); c.colour *= (1 + 0.11 * grain + 0.06 * c.noise(0.3))[..., None]; rim = np.clip(1 - np.abs(inside - 0.03) / 0.04, 0, 1); c.paint(rim * 0.8, (0.07, 0.07, 0.07), 0.7)
    c.alpha = np.clip(inside / 0.02, 0, 1) * 0.86; c.height += np.clip(inside / 0.05, 0, 1) * 0.006 + 0.0012 * grain

def _crack(c, long, branches):
    n = 160; far = np.full((c.h, c.w), 9.0); paths = [(np.linspace(-long, long, n), np.cumsum(c.rng.standard_normal(n)) * 0.028)]; paths[0] = (paths[0][0], paths[0][1] - np.linspace(paths[0][1][0], paths[0][1][-1], n))
    for _ in range(branches):
        k = int(c.rng.integers(25, n - 45)); m = int(c.rng.integers(18, 40)); side = c.rng.choice((-1, 1)); x0, y0 = paths[0][0][k], paths[0][1][k]; paths.append((x0 + np.linspace(0, m / n * long * 1.3, m), y0 + side * np.linspace(0, 0.3, m) + np.cumsum(c.rng.standard_normal(m)) * 0.014))
    im = Image.new('L', (c.w * 2, c.h * 2)); d = ImageDraw.Draw(im); at = lambda x, y: ((x * c.sx + c.w / 2) * 2, (np.clip(y, -c.h / c.sy / 2 + 0.06, c.h / c.sy / 2 - 0.06) * c.sy + c.h / 2) * 2)
    for k, (xs, ys) in enumerate(paths): d.line([at(x, y) for x, y in zip(xs, ys)], 255, round((0.045 if k == 0 else 0.03) * c.sx * 2), 'curve')
    line = smooth(np.asarray(im.resize((c.w, c.h), Image.BOX), float) / 255, 0.6); c.paint(np.ones_like(line), (0.075, 0.074, 0.075), 0.55); c.alpha = np.clip(line * (0.9 + 0.12 * c.noise(0.05)), 0, 0.92)

def _oil(c, radius):
    far = np.hypot(c.x, c.y) / radius + 0.13 * c.noise(0.16) + 0.05 * c.noise(0.05); c.paint(np.ones_like(far), (0.045, 0.043, 0.045), 0.5); c.alpha = np.clip(1.05 - far, 0, 1) ** 0.8 * 0.62
    for _ in range(14):
        a, r, s = c.rng.uniform(0, 6.28), c.rng.uniform(0.5, 1.0) * radius, c.rng.uniform(0.008, 0.028); c.alpha = np.maximum(c.alpha, 0.55 * c.edge(s - np.hypot(c.x - r * math.cos(a), c.y - r * math.sin(a))))
    c.alpha *= np.clip((c.w / c.sx / 2 - np.maximum(np.abs(c.x), np.abs(c.y))) / 0.06, 0, 1)

def _news(c, w, h, title, columns):
    """A sheet of the day's paper, trodden on."""
    inside = np.minimum(w - np.abs(c.x), h - np.abs(c.y)) + 0.004 * c.noise(0.05); crease = c.noise(0.09); c.paint(np.ones_like(crease), (0.68, 0.65, 0.57), 0.95); c.height += 0.006 * crease
    left, top = -w + 0.025, -h + 0.075; column = 2 * (w - 0.025) / columns; ink = (np.abs((c.x - left) / column % 1 - 0.5) < 0.44) * (np.abs((c.y - top) / 0.0125 % 1 - 0.5) < 0.24) * (c.y > top + 0.05) * (c.y < h - 0.02) * (np.abs(c.x) < w - 0.02) * (0.6 + 0.3 * (c.noise(0.004) > -0.6))
    picture = (np.abs(c.x - w * 0.36) < w * 0.42) * (np.abs(c.y - (top + 0.16)) < 0.075); ink = np.where(picture, np.clip(0.55 + 0.22 * c.noise(0.02), 0.1, 0.95), ink * 0.6); head = (np.abs(c.x) < w - 0.03) * (np.abs(c.y - (top + 0.03)) < 0.009) * (c.noise(0.012) > -1.0); ink = np.maximum(ink, head * 0.85)
    im = Image.new('L', (c.w, c.h)); size = 0.05
    while (font := ImageFont.truetype(str(DEPS / 'fonts-ofl' / 'OldStandard-Bold.ttf'), round(size * c.sy))).getlength(title) > 2 * (w - 0.03) * c.sx: size -= 0.002
    ImageDraw.Draw(im).text((c.w / 2, 0.045 * c.sy + (c.h / 2 - h * c.sy)), title, 255, font, anchor='mm'); ink = np.maximum(ink, np.asarray(im, float) / 255 * 0.9)
    c.paint(ink, (0.12, 0.115, 0.11)); c.colour *= (1 + 0.07 * crease)[..., None]; c.paint(np.clip(c.noise(0.07) - 0.9, 0, 1) * 0.6, (0.32, 0.28, 0.22)); c.alpha = c.edge(inside)

def _bits(c):
    """Scraps of paper, stubs, a match or two."""
    c.colour[:] = (0.55, 0.52, 0.46)
    for k in range(17):
        x, y, a = c.rng.uniform(-0.33, 0.33), c.rng.uniform(-0.33, 0.33), c.rng.uniform(0, 3.14); w, h = [(0.035, 0.024), (0.021, 0.005), (0.026, 0.002)][k % 3]; w, h = w * c.rng.uniform(0.6, 1.3), h * c.rng.uniform(0.8, 1.2); u, v = (c.x - x) * math.cos(a) + (c.y - y) * math.sin(a), -(c.x - x) * math.sin(a) + (c.y - y) * math.cos(a)
        here = c.edge(np.minimum(w - np.abs(u), h - np.abs(v)) + 0.002); c.paint(here, [(0.72, 0.69, 0.6), (0.74, 0.7, 0.62), (0.46, 0.34, 0.2)][k % 3]); c.alpha = np.maximum(c.alpha, here * 0.95)

def _puddle(c):
    """What the last rain left: as smooth as glass, dark, and with earth that is wet round it."""
    far = np.hypot(c.x / 1.0, c.y / 0.62) + 0.16 * c.noise(0.24) + 0.03 * c.noise(0.05); water = np.clip((0.72 - far) / 0.05, 0, 1); wet = np.clip((0.95 - far) / 0.22, 0, 1); c.paint(np.ones_like(far), (0.07, 0.062, 0.053), 0.6); c.paint(water, (0.045, 0.043, 0.04), 0.07)
    c.alpha = np.maximum(wet * 0.45, water * 0.82) * np.clip((np.minimum(1.2 - np.abs(c.x), 0.8 - np.abs(c.y))) / 0.1, 0, 1)

def _leaves(c):
    c.colour[:] = (0.33, 0.26, 0.12)
    for _ in range(70):
        r, a, t = 0.82 * c.rng.random() ** 0.6, c.rng.uniform(0, 6.28), c.rng.uniform(0, 3.14); x, y = r * math.cos(a), r * math.sin(a); u, v = (c.x - x) * math.cos(t) + (c.y - y) * math.sin(t), -(c.x - x) * math.sin(t) + (c.y - y) * math.cos(t); long = c.rng.uniform(0.022, 0.04)
        here = c.edge((1 - (u / long) ** 2) * long * 0.45 - np.abs(v)); c.paint(here, np.array([(0.42, 0.34, 0.13), (0.36, 0.25, 0.12), (0.3, 0.32, 0.13), (0.5, 0.4, 0.17)][int(c.rng.integers(4))]) * c.rng.uniform(0.75, 1.1)); c.alpha = np.maximum(c.alpha, here * 0.95)

def _strip(name, c):
    t = (c.y + c.h / c.sy / 2) / (c.h / c.sy)      # Nought at the kerb or the wall, one away from it.
    if name in ('gutter', 'foot'):
        c.paint(np.ones_like(t), (0.075, 0.068, 0.06) if name == 'gutter' else (0.1, 0.092, 0.082)); reach = 0.62 + 0.13 * c.noise(0.2, 0.5) + 0.05 * c.noise(0.04, 0.08)
        c.alpha = np.clip(1 - t / np.maximum(reach, 0.15), 0, 1) ** 1.5 * (0.72 if name == 'gutter' else 0.5) * np.clip(1 + 0.16 * c.noise(0.05, 0.1), 0.4, 1.3); c.alpha *= np.clip((1 - t) / 0.1, 0, 1)
    elif name == 'drip':      # What drips from cars, down the middle of the lane.
        c.paint(np.ones_like(t), (0.05, 0.048, 0.048), 0.8); c.alpha = np.exp(-((t - 0.5 + 0.03 * c.noise(0.3, 1.5)) / 0.17) ** 2) * np.clip(0.27 + 0.09 * c.noise(0.2, 0.9) + 0.05 * c.noise(0.02), 0, 0.6); c.alpha *= np.clip((0.5 - np.abs(t - 0.5)) / 0.08, 0, 1)
    else:                     # Paint, worn by wheels.
        c.paint(np.ones_like(t), (0.66, 0.64, 0.57), 0.85); worn = 0.5 * c.noise(0.03) + 0.45 * c.noise(0.1, 0.45) + 0.35 * c.noise(0.3, 1.6); c.alpha = np.clip(1.15 - np.clip(worn, 0, 3) * 0.75, 0, 1) * 0.8 * c.edge(0.066 - np.abs(c.y) + 0.004 * c.noise(0.02))

def make():
    colour, alpha = np.full((HIGH, WIDE, 3), 0.1), np.zeros((HIGH, WIDE)); height, rough = np.zeros((HIGH, WIDE)), np.full((HIGH, WIDE), 0.95); metres = np.full((HIGH, WIDE), 0.01)
    draw = {'sewer': lambda c: _cover(c, 0.36, ['PORT MERROW', 'SEWERS'], 0.062), 'power': lambda c: _cover(c, 0.36, ['LIGHT', '& POWER'], 0.085), 'water': lambda c: _cover(c, 0.15, ['WATER'], 0.055), 'coal': lambda c: _cover(c, 0.17, [], 0), 'drain': _drain, 'hatch': _hatch, 'grate': _grate,
            'patch1': lambda c: _patch(c, 1.2, 0.75), 'patch2': lambda c: _patch(c, 1.6, 0.55), 'crack1': lambda c: _crack(c, 2.4, 3), 'crack2': lambda c: _crack(c, 2.0, 5), 'oil1': lambda c: _oil(c, 0.5), 'oil2': lambda c: _oil(c, 0.34),
            'news1': lambda c: _news(c, 0.19, 0.27, 'The Merrow Herald', 4), 'news2': lambda c: _news(c, 0.28, 0.2, 'The Merrow Herald', 6), 'bits': _bits, 'leaves': _leaves, 'puddle': _puddle}
    for k, (name, (x, y, w, h)) in enumerate(PLACES.items()):
        c = Cell(name, 700 + k); _strip(name, c) if name in STRIPS else draw[name](c)
        # Round each lies its own colour with nothing of it to be seen: what is seen from afar is a mean over its neighbours.
        rows, columns = np.arange(max(y - GAP // 2, 0), min(y + h + GAP // 2, HIGH)), np.arange(max(x - GAP // 2, 0), min(x + w + GAP // 2, WIDE)); at = np.ix_(rows, columns); of = np.ix_(np.clip(rows - y, 0, h - 1), np.clip(columns - x, 0, w - 1))
        colour[at] = c.colour[of]; rough[at] = c.rough[of]; height[at] = c.height[of]; metres[at] = 1 / c.sx; alpha[y:y + h, x:x + w] = c.alpha
    store('Ground/marks.png', np.dstack([colour, alpha])); half = lambda m: (m[::2, ::2] + m[1::2, ::2] + m[::2, 1::2] + m[1::2, 1::2]) / 4
    store('Ground/marks_n.jpg', half(normal_map(height, metres, 0.8)), 85); store('Ground/marks_orm.jpg', half(np.dstack([np.ones_like(rough), rough, np.zeros_like(rough)])), 85)

# --- where they lie ---------------------------------------------------------------------------------
ON_ROAD, ON_WALK = 0.008, town.KERB + 0.007      # The rails and the setts between them lie higher and cover what goes on under them.
class Marks:
    def __init__(self): self.shape, self.material = Shape(), Material('marks', 'Ground/marks', ext='.png', alpha='BLEND', shine=0.5)
    def put(self, name, x, z, turn=0.0, y=ON_ROAD, size=1.0):
        px, py, pw, ph = PLACES[name]; w, h, _ = CELLS[name]; w, h = w * size / 2, h * size / 2; a = math.radians(turn); c, s = math.cos(a), math.sin(a)
        at = lambda u, v: (x + u * c + v * s, y, z - u * s + v * c); u0, v0, u1, v1 = px / WIDE, py / HIGH, (px + pw) / WIDE, (py + ph) / HIGH
        self.shape.quad(self.material, at(-w, h), at(w, h), at(w, -h), at(-w, -h), ((u0, v1), (u1, v1), (u1, v0), (u0, v0)), (0, 1, 0))
    def strip(self, name, a, b, way, y=ON_ROAD, along=0.0):
        """From a to b, and as wide as it is towards `way`: a kerb's gutter goes from the kerb out."""
        _, py, _, ph = PLACES[name]; wide = STRIPS[name]; long = math.dist(a, b); u0, u1 = along * ALONG / WIDE, (along + long) * ALONG / WIDE; v0, v1 = (py + 0.5) / HIGH, (py + ph - 0.5) / HIGH; wx, wz = way[0] * wide, way[1] * wide
        p = [(a[0], y, a[1]), (b[0], y, b[1]), (b[0] + wx, y, b[1] + wz), (a[0] + wx, y, a[1] + wz)]; uv = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
        if (b[0] - a[0]) * wz - (b[1] - a[1]) * wx > 0: p, uv = p[::-1], uv[::-1]      # Seen from above, whichever way it goes.
        self.shape.quad(self.material, *p, uv, (0, 1, 0)); return along + long
    def middle(self, name, a, b, y=ON_ROAD, along=0.0):
        """A strip with the line from a to b as its middle."""
        long = math.dist(a, b); n = ((b[1] - a[1]) / long, -(b[0] - a[0]) / long); h = STRIPS[name] / 2; self.strip(name, (a[0] - n[0] * h, a[1] - n[1] * h), (b[0] - n[0] * h, b[1] - n[1] * h), n, y, along)

def lay(c):
    """All of them, over the streets and the pavements of a `City` whose streets and trees are laid out."""
    m = Marks(); half = town.ROAD / 2
    for i in range(town.COLUMNS + 1):
        for j in range(town.ROWS + 1):
            x, z = town.street_x(i), town.street_z(j); rng = random.Random(i * 131 + j * 17)
            if not town.above(i, j): m.put('sewer', x + rng.uniform(-0.4, 0.4), z + rng.uniform(-0.4, 0.4), rng.uniform(0, 360))
            ways = []
            if i < town.COLUMNS and town.link(i, j) == '-': ways.append(((x + half, z), (town.street_x(i + 1) - half, z), j in town.MAIN_Z, (i, j)))
            if j < town.ROWS: ways.append(((x, z + half), (x, town.street_z(j + 1) - half), i in town.MAIN_X, None))
            for a, b, paved, _ in ways:
                long = math.dist(a, b); d = ((b[0] - a[0]) / long, (b[1] - a[1]) / long); n = (-d[1], d[0]); at = lambda s, t: (a[0] + d[0] * s + n[0] * t, a[1] + d[1] * s + n[1] * t); way = 0.0 if d[0] else 90.0
                for s in (0.7, 3.5, long - 3.5, long - 0.7): m.middle('line', at(s, -half - 0.1), at(s, half + 0.1), along=rng.uniform(0, 20))      # Where one crosses on foot.
                if paved:
                    m.middle('line', at(7.5, 0), at(long - 7.5, 0), along=rng.uniform(0, 20))
                    for t in (-town.LANE, town.LANE): m.middle('drip', at(0, t), at(long, t), along=rng.uniform(0, 20))
                    for _ in range(rng.randint(1, 4)): m.put(rng.choice(('crack1', 'crack2')), *at(rng.uniform(8, long - 8), rng.uniform(-4.4, 4.4)), way + rng.choice((0, 0, 90)) + rng.uniform(-14, 14))
                for _ in range(rng.randint(0, 3) if paved else rng.random() < 0.35): m.put(rng.choice(('patch1', 'patch2')), *at(rng.uniform(9, long - 9), rng.uniform(-4.2, 4.2)), way + rng.choice((0, 90, 180)) + rng.uniform(-3, 3), ON_ROAD - 0.002, rng.uniform(0.8, 1.25))
                m.put('sewer', *at(long * rng.uniform(0.4, 0.6), 0.55), rng.uniform(0, 360), ON_ROAD + 0.002); m.put('power', *at(rng.uniform(9, long - 9), rng.choice((-4.2, 4.2))), way + rng.uniform(-8, 8), ON_ROAD + 0.002)
                for _ in range(rng.randint(0, 2)): m.put('water', *at(rng.uniform(6, long - 6), rng.choice((-5.0, 5.0))), way + rng.uniform(-20, 20), ON_ROAD + 0.002)
                for _ in range(rng.randint(1, 4)): m.put(rng.choice(('oil1', 'oil2')), *at(rng.uniform(6, long - 6), rng.choice((-1, 1)) * rng.uniform(3.4, 4.9)), rng.uniform(0, 360), size=rng.uniform(0.7, 1.3))
    for j in range(town.ROWS):
        for i in range(town.COLUMNS):
            kind = town.LAYOUT[j][i]
            if kind == 'V': continue
            rng = random.Random(i * 57 + j * 311 + 5); x0, z0, x1, z1 = town.street_x(i) + half, town.street_z(j) + half, town.street_x(i + 1) - half, town.street_z(j + 1) - half; bx0, bz0 = c.origin(i, j); bx1, bz1 = bx0 + town.block_w(i), bz0 + town.BLOCK_D
            road = {'n': town.link(i, j) == '-', 's': town.link(i, j + 1) == '-', 'w': True, 'e': True}; ring, along = c.kerb(i, j), 0.0
            for (ax, az), (bx, bz) in zip(ring, ring[1:] + ring[:1]):
                long = math.dist((ax, az), (bx, bz)); out = ((bz - az) / long, (ax - bx) / long); side = 's' if out[1] > 0.99 else 'n' if out[1] < -0.99 else ''
                if not side or road[side]: along = m.strip('gutter', (ax, az), (bx, bz), out, along=along)
            sides = {'n': ((bx0, bz0), (bx1, bz0), (0, -1)), 's': ((bx0, bz1), (bx1, bz1), (0, 1)), 'w': ((bx0, bz0), (bx0, bz1), (-1, 0)), 'e': ((bx1, bz0), (bx1, bz1), (1, 0))}
            for name, (a, b, out) in sides.items():
                long = math.dist(a, b); d = ((b[0] - a[0]) / long, (b[1] - a[1]) / long); at = lambda s, t: (a[0] + d[0] * s + out[0] * t, a[1] + d[1] * s + out[1] * t); way = 0.0 if d[0] else 90.0; gutter = town.WALK + 0.27
                m.strip('foot', a, b, out, ON_WALK, rng.uniform(0, 20))
                if road[name]:
                    for s in (1.2, long - 1.2): m.put('drain', *at(s, town.WALK + 0.26), way, ON_ROAD + 0.003)
                    for _ in range(rng.randint(0, 3)): m.put(rng.choice(('news1', 'news2', 'bits', 'bits', 'leaves')), *at(rng.uniform(4, long - 4), gutter + rng.uniform(0, 0.5)), rng.uniform(0, 360), ON_ROAD + 0.005, rng.uniform(0.75, 1.0))
                for _ in range(rng.randint(1, 3)): m.put(rng.choice(('news1', 'news2', 'bits', 'bits', 'bits')), *at(rng.uniform(2, long - 2), rng.uniform(0.4, 3.2)), rng.uniform(0, 360), ON_WALK + 0.004)
                if kind in 'HRS':
                    for _ in range(rng.randint(1, 3)): m.put('coal', *at(rng.uniform(3, long - 3), rng.uniform(0.7, 1.1)), rng.uniform(0, 360), ON_WALK + 0.002)
                if kind in 'SDTBL' and rng.random() < 0.6: m.put('hatch', *at(rng.uniform(6, long - 6), 0.85), way + (180 if out in ((0, -1), (-1, 0)) else 0), ON_WALK + 0.002)
                for _ in range(rng.randint(0, 2)): m.put('water', *at(rng.uniform(3, long - 3), rng.uniform(2.6, 3.3)), way, ON_WALK + 0.002)
    for kind, x, y, z, _ in c.props:      # Trees stand in gratings, but not those of a lawn.
        if not kind.startswith('streettree') or min(abs(z - town.street_z(j)) for j in range(town.ROWS + 1)) < half: continue
        rng = random.Random(int(x * 7 + z * 13)); m.put('grate', x, z, 0, ON_WALK + 0.002)
        if rng.random() < 0.6: m.put('leaves', x + rng.uniform(-0.5, 0.5), z + rng.uniform(-0.4, 0.4), rng.uniform(0, 360), ON_WALK + 0.005)
    from . import yards      # Which looks into the town too.
    yards.lay(c, m); c.keep(m.shape, 'Marks')
