"""What stands in the country, of boards: farmhouses and cottages with a porch, a barn, a silo, a pump that the wind turns.

The houses of the town are fronts with their windows painted on them, three floors high, as they stand in rows. Out here a
house stands alone and is seen from all sides and from near: its boards are a picture, but the frames of its windows, its
corner boards, eaves, porch and steps are there.
"""
import math
import numpy as np
from .shapes import Material, Shape

TILE = 2.4      # Metres to a picture of boards or shingles.
WHITE = Material('paintwork', colour=(0.74, 0.73, 0.68), rough=0.6)
STONE = Material('stone', 'Ground/stone')
BRICK = Material('brick', 'Ground/brick')
SHINGLES = Material('shingles', 'Country/shingles')
BARN = Material('barnboards', 'Country/barnboards')
JOINERY = Material('joinery', 'Country/joinery', glow=(1.0, 0.82, 0.55))
GREY = Material('weathered', 'Ground/planks')
TIN = Material('tin', colour=(0.5, 0.52, 0.53), rough=0.42, metal=0.8)
IRON = Material('blackened', colour=(0.035, 0.036, 0.04), rough=0.6, metal=0.4)
PAINTS = {'white': (0.98, 0.97, 0.93), 'cream': (0.95, 0.88, 0.68), 'sage': (0.6, 0.68, 0.55), 'blue': (0.6, 0.68, 0.74), 'yellow': (0.92, 0.78, 0.46), 'rose': (0.8, 0.6, 0.52)}
_boards = {}
def boards(paint):
    if paint not in _boards: _boards[paint] = Material('clapboards-' + paint, 'Country/clapboards', colour=PAINTS[paint])
    return _boards[paint]
# Where each thing is on the sheet of joinery, in shares of it: left, top, right, bottom.
CELLS = {'dark': (0, 0, 0.25, 0.4), 'blind': (0.25, 0, 0.5, 0.4), 'lit': (0.5, 0, 0.75, 0.4), 'lit2': (0.75, 0, 1.0, 0.4), 'door': (0, 0.4, 0.25, 0.9), 'barn': (0.25, 0.4, 0.75, 0.9), 'small': (0.75, 0.4, 1.0, 0.65), 'louvre': (0.75, 0.65, 1.0, 0.9)}

def pictures():
    """Paints the boards, the shingles and the sheet with windows and doors."""
    from PIL import Image, ImageDraw, ImageFilter
    from .pictures import normal_map, smooth, store
    n = 1024; rng = np.random.default_rng(77); y, x = np.mgrid[0:n, 0:n].astype(float)
    noise = lambda sx, sy: (lambda a: (a - a.min()) / (a.max() - a.min()))(__import__('scipy.ndimage', fromlist=['x']).gaussian_filter(rng.standard_normal((n, n)), (sy, sx), mode='wrap'))
    orm = lambda occlusion, rough: np.stack([occlusion, rough, np.zeros((n, n))], -1)
    def save(name, colour, height, rough, strength=1.0): store(f'Country/{name}.jpg', colour); store(f'Country/{name}_n.jpg', normal_map(height, TILE / n, strength), quality=90); store(f'Country/{name}_orm.jpg', orm(np.clip(0.55 + height / max(height.max(), 1e-6) * 0.45, 0, 1), rough))
    # Clapboards: twenty in the picture, each thicker at its lower edge, with a joint here and there.
    row = n / 20; at = (y % row) / row; k = (y // row).astype(int); height = 0.012 * at; seam = np.zeros((n, n))
    for r in range(20):
        for j in rng.choice(n, 1 + rng.integers(0, 2)): seam[k == r] = np.maximum(seam[k == r], np.exp(-(np.minimum(np.abs(x - j), n - np.abs(x - j)) / 1.6) ** 2)[k == r])
    tone = 0.93 + 0.05 * rng.random(20)[k] + 0.05 * (noise(60, 3) - 0.5) - 0.1 * np.clip(noise(26, 30) - 0.62, 0, 1); edge = np.exp(-((1 - at) * row / 3.0) ** 2); tone = tone * (1 - 0.5 * np.exp(-(at * row / 3.2) ** 2)) * (1 - 0.12 * edge) * (1 - 0.45 * seam)
    save('clapboards', tone[..., None] * np.array((1.0, 0.99, 0.965)), height - 0.003 * seam, 0.62 + 0.15 * noise(20, 20), 1.0)
    # Barn boards: upright, a hand wide, red once a while ago; the wood is grey where the paint has gone.
    wide = n / 12; at = (x % wide) / wide; k = (x // wide).astype(int); gap = np.exp(-(np.minimum(at, 1 - at) * wide / 2.6) ** 2); grain = noise(1.6, 90); bare = np.clip((noise(7, 60) * 0.6 + grain * 0.5 + 0.12 * rng.random(12)[k] - 0.72) * 6, 0, 1)
    red = np.array((0.36, 0.12, 0.09)) * (0.86 + 0.28 * rng.random(12)[k])[..., None] * (0.86 + 0.28 * grain)[..., None]; grey = np.array((0.38, 0.35, 0.31)) * (0.75 + 0.5 * grain)[..., None]
    save('barnboards', (red * (1 - bare[..., None]) + grey * bare[..., None]) * (1 - 0.8 * gap)[..., None], 0.006 * (1 - gap) + 0.0015 * grain, 0.78 + 0.12 * grain)
    # Shingles of cedar, gone grey: sixteen rows, each half over the next, none as wide as its neighbour.
    row = n / 16; k = (y // row).astype(int); at = (y % row) / row; tone, lift, crack = np.zeros((n, n)), np.zeros((n, n)), np.zeros((n, n))
    for r in range(16):
        cuts = np.sort(rng.choice(np.arange(0, n, 6), 17, replace=False)) + rng.integers(0, 6); mine = k == r; which = np.searchsorted(cuts, x[mine]) % 17; shade = 0.7 + 0.45 * rng.random(17); drop = rng.random(17) * 0.12
        tone[mine] = shade[which]; lift[mine] = drop[which]; near = np.min(np.abs(x[mine][:, None] - np.concatenate((cuts, cuts - n, cuts + n))[None]), 1); crack[mine] = np.exp(-(near / 2.0) ** 2)
    lip = np.exp(-((np.clip(1 - at - lift, 0, 1)) * row / 4.0) ** 2); shadow = np.exp(-(at * row / 6.0) ** 2); grain = noise(2, 40)
    save('shingles', np.array((0.34, 0.31, 0.28)) * (tone * (0.8 + 0.4 * grain) * (1 - 0.55 * shadow) * (1 - 0.6 * crack) * (1 + 0.15 * lip))[..., None], 0.014 * at * (1 - crack) + 0.002 * grain, 0.86 + 0.1 * grain)
    # The sheet: windows with nobody in, with the blind half down, and with a lamp behind; doors; what a barn has.
    im = Image.new('RGB', (n, n), (188, 186, 174)); lit = Image.new('RGB', (n, n)); d, e = ImageDraw.Draw(im), ImageDraw.Draw(lit); box = lambda name: tuple(round(v * n) for v in CELLS[name]); paint = (196, 194, 182)
    def pane(name, burns, blind):
        x0, y0, x1, y1 = box(name); w, h = x1 - x0, y1 - y0
        for yy in range(y0, y1):      # The room behind it: dark, and a little of the sky in the glass; or a lamp on a table.
            t = (yy - y0) / h; d.line((x0, yy, x1, yy), tuple(int(v) for v in (np.array((96, 84, 62)) * (1.1 - 0.3 * t) if burns else np.array((74, 88, 98)) * (1 - t) + np.array((20, 24, 26)) * t)))
            if burns: e.line((x0, yy, x1, yy), tuple(int(v) for v in np.array((236, 178, 96)) * (0.78 + 0.22 * math.sin(math.pi * t))))
        for side in (0, 1):      # Curtains, drawn to the sides.
            for q in range(5):
                a = x0 + q * 11 if side == 0 else x1 - q * 11 - 11; fold = 150 + 26 * (q % 2); d.polygon([(a, y0), (a + 11, y0), (a + 11 - (4 if side == 0 else -4) * q / 2, y1), (a, y1)], (fold, fold - 6, fold - 26))
                if burns: e.polygon([(a, y0), (a + 11, y0), (a + 11, y1), (a, y1)], (178 + 20 * (q % 2), 122 + 14 * (q % 2), 62))
        if blind:
            d.rectangle((x0, y0, x1, y0 + h * blind), (168, 154, 118)); d.line((x0, y0 + h * blind, x1, y0 + h * blind), (110, 98, 72), 5)
            if burns: e.rectangle((x0, y0, x1, y0 + h * blind), (190, 128, 62))
        for one, ink in ((d, paint), (e, (0, 0, 0))):      # Six panes over six.
            one.rectangle((x0, y0, x1 - 1, y1 - 1), None, ink, 13); one.rectangle((x0, y0 + h // 2 - 8, x1, y0 + h // 2 + 8), ink)
            for q in (1, 2): one.line((x0 + w * q / 3, y0, x0 + w * q / 3, y1), ink, 6)
            for q in (0.27, 0.75): one.line((x0, y0 + h * q, x1, y0 + h * q), ink, 6)
        d.line((x0, y0 + h // 2 + 9, x1, y0 + h // 2 + 9), (90, 90, 84), 3)
    pane('dark', False, 0); pane('blind', False, 0.42); pane('lit', True, 0); pane('lit2', True, 0.3)
    x0, y0, x1, y1 = box('door'); d.rectangle((x0, y0, x1, y1), (58, 74, 62)); w, h = x1 - x0, y1 - y0
    for a, b, c, f in ((0.14, 0.56, 0.46, 0.93), (0.54, 0.56, 0.86, 0.93)): d.rectangle((x0 + w * a, y0 + h * b, x0 + w * c, y0 + h * f), (50, 65, 54), (36, 46, 38), 5)
    d.rectangle((x0 + w * 0.14, y0 + h * 0.07, x0 + w * 0.86, y0 + h * 0.48), (38, 46, 50), (36, 46, 38), 6); d.line((x0 + w * 0.5, y0 + h * 0.07, x0 + w * 0.5, y0 + h * 0.48), (58, 74, 62), 9); d.ellipse((x0 + w * 0.86, y0 + h * 0.5, x0 + w * 0.94, y0 + h * 0.54), (170, 130, 60)); d.rectangle((x0, y0, x1 - 1, y1 - 1), None, (40, 52, 44), 6)
    x0, y0, x1, y1 = box('barn'); w, h = x1 - x0, y1 - y0
    d.rectangle((x0, y0, x1, y1), (30, 12, 10))
    for q in range(12): shade = rng.uniform(0.85, 1.1); d.rectangle((x0 + w * q / 12, y0, x0 + w * (q + 1) / 12 - 3, y1), tuple(int(v * shade) for v in (92, 33, 25)))
    for a, b in (((0.05, 0.05), (0.95, 0.95)), ((0.95, 0.05), (0.05, 0.95))): d.line((x0 + w * a[0], y0 + h * a[1], x0 + w * b[0], y0 + h * b[1]), (178, 174, 162), 34)
    d.rectangle((x0, y0, x1 - 1, y1 - 1), None, (184, 180, 168), 34)
    x0, y0, x1, y1 = box('small'); d.rectangle((x0, y0, x1, y1), (26, 30, 32)); d.rectangle((x0, y0, x1 - 1, y1 - 1), None, (178, 174, 162), 26); d.line(((x0 + x1) / 2, y0, (x0 + x1) / 2, y1), (178, 174, 162), 14); d.line((x0, (y0 + y1) / 2, x1, (y0 + y1) / 2), (178, 174, 162), 14)
    x0, y0, x1, y1 = box('louvre'); d.rectangle((x0, y0, x1, y1), (24, 22, 20))
    for q in range(9): d.rectangle((x0, y0 + (y1 - y0) * q / 9, x1, y0 + (y1 - y0) * (q + 0.62) / 9), (166, 162, 150))
    d.rectangle((x0, y0, x1 - 1, y1 - 1), None, (184, 180, 168), 24)
    store('Country/joinery.jpg', np.asarray(im.filter(ImageFilter.GaussianBlur(0.7)), float) / 255.0 * (0.94 + 0.08 * noise(8, 8))[..., None], quality=90); store('Country/joinery_e.jpg', np.asarray(lit.filter(ImageFilter.GaussianBlur(0.7)), float) / 255.0, quality=88)
    glass = np.zeros((n, n))
    for name in ('dark', 'blind', 'lit', 'lit2', 'small'): x0, y0, x1, y1 = box(name); glass[y0:y1, x0:x1] = 1
    store('Country/joinery_orm.jpg', orm(np.ones((n, n)), 0.62 - 0.34 * glass), quality=90)

class Build:
    """Things of boards, put into a shape: x to the right and z to the road, as the shape is placed."""
    def __init__(self, s): self.s = s
    def wall(self, m, a, b, y0, y1, metres=TILE):
        """From a to b as seen from outside, left to right."""
        self.s.quad(m, (a[0], y0, a[1]), (b[0], y0, b[1]), (b[0], y1, b[1]), (a[0], y1, a[1]), metres)
    def on(self, at, out, right, up, off):
        """@return A place on a wall: so far to its right, up, and out of it."""
        side = np.array((out[1], 0.0, -out[0])); return np.array((at[0], at[1], at[2]), float) + side * right + np.array((0, up, 0)) + np.array((out[0], 0, out[1])) * off
    def plank(self, m, at, out, r0, r1, u0, u1, o0, o1):
        a, b = self.on(at, out, r0, u0, o0), self.on(at, out, r1, u1, o1); self.s.box(m, tuple(np.minimum(a, b)), tuple(np.maximum(a, b)), 2.0)
    def cell(self, name, at, out, w, h, off=0.02):
        """A picture of the sheet on a wall, its middle at the bottom at @p at."""
        l, t, r, b = CELLS[name]; e = 0.002; q = [self.on(at, out, x, y, off) for x, y in ((-w / 2, 0), (w / 2, 0), (w / 2, h), (-w / 2, h))]; self.s.quad(JOINERY, *q, ((l + e, b - e), (r - e, b - e), (r - e, t + e), (l + e, t + e)))
    def window(self, at, out, rng, w=0.9, h=1.5, shutters=None):
        self.cell('lit' if rng.random() < 0.3 else 'lit2' if rng.random() < 0.18 else 'blind' if rng.random() < 0.3 else 'dark', at, out, w, h)
        for r0, r1, u0, u1, o in ((-w / 2 - 0.09, -w / 2, -0.02, h + 0.02, 0.055), (w / 2, w / 2 + 0.09, -0.02, h + 0.02, 0.055), (-w / 2 - 0.14, w / 2 + 0.14, h, h + 0.13, 0.075), (-w / 2 - 0.14, w / 2 + 0.14, -0.08, 0.0, 0.11)): self.plank(WHITE, at, out, r0, r1, u0, u1, 0.0, o)
        if shutters:
            for side in (-1, 1): r = sorted((side * (w / 2 + 0.1), side * (w / 2 + 0.52))); self.plank(shutters, at, out, r[0], r[1], 0.0, h, 0.0, 0.035)
    def door(self, at, out, w=0.95, h=2.05):
        self.cell('door', at, out, w, h)
        for r0, r1, u0, u1 in ((-w / 2 - 0.12, -w / 2, 0, h), (w / 2, w / 2 + 0.12, 0, h), (-w / 2 - 0.18, w / 2 + 0.18, h, h + 0.17)): self.plank(WHITE, at, out, r0, r1, u0, u1, 0.0, 0.07)
    def roof(self, profile, a, b, along, m=SHINGLES, thick=0.1):
        """@param profile From eave to eave over the ridge: how far across, and how high. @param along 'x' or 'z': which way the ridge runs, from a to b."""
        put = (lambda c, y, t: (t, y, c)) if along == 'x' else (lambda c, y, t: (c, y, t))
        for (c0, y0), (c1, y1) in zip(profile, profile[1:]):
            q = [put(c0, y0, a), put(c0, y0, b), put(c1, y1, b), put(c1, y1, a)]; rising = y1 > y0; n = np.cross(np.subtract(q[1], q[0]), np.subtract(q[3], q[0]))
            if n[1] < 0: q = [q[1], q[0], q[3], q[2]]
            if not rising: q = [q[2], q[3], q[0], q[1]]      # Its rows of shingles run along, whichever side it is.
            self.s.quad(m, *q, TILE); low = [np.array(p) - (0, thick, 0) for p in q]; self.s.quad(GREY, low[1], low[0], low[3], low[2], 2.0)
            for end, turn in ((a, -1), (b, 1)):      # The boards along its ends, white.
                p = [put(c0, y0 - thick * 1.9, end), put(c1, y1 - thick * 1.9, end), put(c1, y1 + 0.01, end), put(c0, y0 + 0.01, end)]; out = np.cross(np.subtract(p[1], p[0]), np.subtract(p[3], p[0])); axis = 0 if along == 'x' else 2
                self.s.quad(WHITE, *(p if out[axis] * turn > 0 else [p[1], p[0], p[3], p[2]]), 2.0); back = [np.array(v) - np.array((turn * 0.03, 0, 0) if along == 'x' else (0, 0, turn * 0.03)) for v in p]; self.s.quad(WHITE, *([back[1], back[0], back[3], back[2]] if out[axis] * turn > 0 else back), 2.0)
        for c, y in (profile[0], profile[-1]):      # And along the eaves.
            q = [put(c, y - thick * 1.6, a), put(c, y - thick * 1.6, b), put(c, y + 0.01, b), put(c, y + 0.01, a)]; out = np.cross(np.subtract(q[1], q[0]), np.subtract(q[3], q[0])); want = np.sign(c - (profile[0][0] + profile[-1][0]) / 2); axis = 2 if along == 'x' else 0
            self.s.quad(WHITE, *(q if out[axis] * want > 0 else [q[1], q[0], q[3], q[2]]), 2.0)
    def end(self, m, across, at, along, out):
        """A wall under a roof: @param across Its outline, from corner to corner over the ridge, how far across and how high."""
        put = (lambda c, y: (at, y, c)) if along == 'x' else (lambda c, y: (c, y, at)); low = min(y for _, y in across); normal = (out, 0, 0) if along == 'x' else (0, 0, out)
        for (c0, y0), (c1, y1) in zip(across, across[1:]):
            q = [(c0, low), (c1, low), (c1, y1), (c0, y0)]; n = np.cross(np.subtract(put(*q[1]), put(*q[0])), np.subtract(put(*(q[2] if y1 > low else q[3])), put(*q[0]))); axis = 0 if along == 'x' else 2      # One of its corners may be another's.
            if n[axis] * out < 0: q = [q[1], q[0], q[3], q[2]]
            uv = [(c / TILE, -y / TILE) for c, y in q]
            for t in ((0, 1, 2), (0, 2, 3)):
                p = [put(*q[k]) for k in t]
                if np.linalg.norm(np.cross(np.subtract(p[1], p[0]), np.subtract(p[2], p[0]))) > 1e-6: self.s.soup(m, p, [normal] * 3, [uv[k] for k in t])
    def body(self, m, x0, z0, x1, z1, eaves, ridge, along, over=0.4, base=0.35, corners=True, roof=SHINGLES):
        """Four walls under a roof with one ridge, on a base of stone."""
        for a, b in (((x0, z1), (x1, z1)), ((x1, z0), (x0, z0)), ((x1, z1), (x1, z0)), ((x0, z0), (x0, z1))): self.wall(m, a, b, base, eaves)
        self.s.box(STONE, (x0 - 0.05, 0, z0 - 0.05), (x1 + 0.05, base, z1 + 0.05), 2.0, 'b')
        lo, hi, a, b = (z0, z1, x0, x1) if along == 'x' else (x0, x1, z0, z1); mid = (lo + hi) / 2; fall = (ridge - eaves) / (mid - lo)
        for at, out in ((a, -1), (b, 1)): self.end(m, [(lo, eaves), (mid, ridge), (hi, eaves)], at, along, out)
        self.roof([(lo - over, eaves - over * fall + 0.06), (mid, ridge + 0.06), (hi + over, eaves - over * fall + 0.06)], a - 0.3, b + 0.3, along, roof)
        if corners:
            for cx in (x0, x1):
                for cz in (z0, z1): self.s.box(WHITE, (cx - (0.03 if cx == x0 else 0.12), base, cz - (0.03 if cz == z0 else 0.12)), (cx + (0.12 if cx == x0 else 0.03), eaves, cz + (0.12 if cz == z0 else 0.03)), 2.0, 'tb')
    def porch(self, x0, x1, z0, z1, high, posts, way=None, floor=0.32):
        """Along the front of a house, from its wall at z0 to z1. @param way Where the steps go up, between which places along it."""
        s = self.s; s.box(GREY, (x0, floor - 0.08, z0), (x1, floor, z1 + 0.08), 2.0); s.box(WHITE, (x0 + 0.04, 0, z1 - 0.06), (x1 - 0.04, floor - 0.08, z1), 2.0, 'tb'); rise = 0.62
        self.roof([(z0 - 0.02, high + rise), (z1 + 0.35, high + 0.1)], x0 - 0.25, x1 + 0.25, 'x'); s.box(WHITE, (x0, high - 0.2, z1 - 0.12), (x1, high, z1), 2.0); way = way or (0, 0)
        for px in posts: s.box(WHITE, (px - 0.06, floor, z1 - 0.12), (px + 0.06, high - 0.2, z1), 2.0, 'tb'); s.box(WHITE, (px - 0.1, high - 0.32, z1 - 0.16), (px + 0.1, high - 0.2, z1 + 0.04), 2.0)
        for a, b in zip(posts, posts[1:]):
            if a < way[1] - 0.05 and b > way[0] + 0.05: continue
            for y in (floor + 0.12, floor + 0.82): s.box(WHITE, (a + 0.06, y, z1 - 0.09), (b - 0.06, y + 0.06, z1 - 0.03), 2.0)
            for q in np.arange(a + 0.2, b - 0.1, 0.16): s.box(WHITE, (q - 0.015, floor + 0.18, z1 - 0.075), (q + 0.015, floor + 0.82, z1 - 0.045), 2.0, 'tb')
        if way[1] > way[0]:
            for k in range(2): s.box(GREY, (way[0], 0, z1 + 0.08 + k * 0.28), (way[1], floor * (2 - k) / 3, z1 + 0.36 + k * 0.28), 2.0, 'b')
    def chimney(self, x, z, y0, y1, half=0.32):
        s = self.s; s.box(BRICK, (x - half, y0, z - half), (x + half, y1, z + half), 2.0, 'b'); s.box(BRICK, (x - half - 0.06, y1 - 0.3, z - half - 0.06), (x + half + 0.06, y1 - 0.12, z + half + 0.06), 2.0); s.box(IRON, (x - half + 0.1, y1, z - half + 0.1), (x + half - 0.1, y1 + 0.02, z + half - 0.1), 2.0, 'b')

SHUTTERS = [Material('shutters-green', colour=(0.07, 0.14, 0.09), rough=0.6), Material('shutters-blue', colour=(0.08, 0.12, 0.18), rough=0.6), None]
def farmhouse(s, rng, paint='white'):
    """Two floors under a steep roof, a porch along the front, and a kitchen built on behind. @return What of it stops one."""
    b = Build(s); m = boards(paint); shut = SHUTTERS[0]; x0, x1, z0, z1 = -8.8, 1.0, -3.0, 3.2; b.body(m, x0, z0, x1, z1, 5.7, 8.5, 'x'); b.body(m, x0 + 0.8, -6.6, x0 + 5.2, z0, 3.1, 5.0, 'z')
    for x in (-7.5, -5.7, -3.9, -2.1, -0.3): b.window((x, 3.65, z1), (0, 1), rng, shutters=shut)
    for x in (-7.5, -5.7, -2.1, -0.3): b.window((x, 0.95, z1), (0, 1), rng)
    b.door((-3.9, 0.35, z1), (0, 1))
    for side, out in ((x0, -1), (x1, 1)):
        for z in (-1.4, 1.6): b.window((side, 3.65, z), (out, 0), rng, shutters=shut); b.window((side, 0.95, z), (out, 0), rng, shutters=shut)
        b.window((side, 6.3, 0.1), (out, 0), rng, 0.65, 1.05)
    for x in (-2.4, -0.3): b.window((x, 3.65, z0), (0, -1), rng); b.window((x, 0.95, z0), (0, -1), rng)
    b.window((x0 + 3.0, 0.95, -6.6), (0, -1), rng); b.window((x0 + 0.8, 0.95, -4.8), (-1, 0), rng); b.door((x0 + 5.2, 0.35, -4.4), (1, 0))
    b.porch(x0 + 0.3, x1 - 0.3, z1, 5.4, 3.0, [x0 + 0.4, -6.6, -4.7, -3.1, -1.2, x1 - 0.4], (-4.6, -3.2)); b.chimney(-7.4, 0.1, 7.0, 9.7); b.chimney(-5.6, -5.6, 3.9, 6.3)
    return [(((x0 + x1) / 2, 4.0, (z0 + z1) / 2), (x1 - x0, 8.0, z1 - z0)), ((x0 + 3.0, 2.0, -4.8), (4.4, 4.0, 3.6)), (((x0 + x1) / 2, 0.14, 4.35), (x1 - x0 - 0.6, 0.36, 2.2))]

def cottage(s, x, z, rng, paint, kind=0):
    """A house of a village, its middle at x, z and its front to the road. @param kind 0 one floor and a room under the roof, with a porch; 1 its gable to the road; 2 a small one."""
    b = Build(s); m = boards(paint); shut = SHUTTERS[rng.randrange(3)]
    if kind == 0:
        w, d = 4.6, 3.6; b.body(m, x - w, z - d, x + w, z + d, 3.3, 6.6, 'x'); b.door((x, 0.35, z + d), (0, 1)); b.porch(x - w + 0.3, x + w - 0.3, z + d, z + d + 1.9, 2.75, [x - w + 0.4, x - 2.2, x - 0.75, x + 0.75, x + 2.2, x + w - 0.4], (x - 0.7, x + 0.7)); b.chimney(x + w - 1.1, z - 0.4, 5.6, 7.7)
        for q in (-3.2, -1.7, 1.7, 3.2): b.window((x + q, 1.0, z + d), (0, 1), rng); b.window((x + q, 1.0, z - d), (0, -1), rng)
        for out in (-1, 1):
            for q in (-1.7, 1.7): b.window((x + out * w, 1.0, z + q), (out, 0), rng, shutters=shut)
            b.window((x + out * w, 3.9, z), (out, 0), rng, 0.85, 1.35, shut)
        porch = [((x, 0.14, z + d + 0.95), (w * 2 - 0.6, 0.36, 1.9))]
    elif kind == 1:
        w, d = 3.5, 4.8; b.body(m, x - w, z - d, x + w, z + d, 5.2, 8.0, 'z'); b.door((x - 1.9, 0.35, z + d), (0, 1)); b.porch(x - w + 0.2, x + w - 0.2, z + d, z + d + 1.8, 2.8, [x - w + 0.3, x - 2.6, x - 1.2, x + 1.0, x + w - 0.3], (x - 2.55, x - 1.25)); b.chimney(x + 0.9, z - 2.2, 6.6, 9.0)
        for q in (-1.9, 0.0, 1.9): b.window((x + q, 3.35, z + d), (0, 1), rng, shutters=shut); b.window((x + q, 3.35, z - d), (0, -1), rng)
        for q in (0.4, 1.9): b.window((x + q, 1.0, z + d), (0, 1), rng)
        b.window((x, 5.9, z + d), (0, 1), rng, 0.7, 1.1); b.window((x, 5.9, z - d), (0, -1), rng, 0.7, 1.1)
        for out in (-1, 1):
            for q in (-3.2, 0.0, 3.2): b.window((x + out * w, 1.0, z + q), (out, 0), rng); b.window((x + out * w, 3.35, z + q), (out, 0), rng)
        porch = [((x, 0.14, z + d + 0.9), (w * 2 - 0.4, 0.36, 1.8))]
    else:
        w, d = 2.5, 2.4; b.body(m, x - w, z - d, x + w, z + d, 2.6, 4.3, 'x'); b.door((x - 0.9, 0.35, z + d), (0, 1), 0.85, 1.95); b.window((x + 1.0, 1.0, z + d), (0, 1), rng, 0.85, 1.2); s.box(GREY, (x - 1.7, 0, z + d), (x - 0.1, 0.3, z + d + 0.9), 2.0, 'b'); porch = []
        for out in (-1, 1): b.window((x + out * w, 1.0, z), (out, 0), rng, 0.85, 1.2)
        b.window((x, 1.0, z - d), (0, -1), rng, 0.85, 1.2)
        s.lathe(IRON, [(3.6, 0.09), (5.0, 0.09), (5.02, 0.15), (5.12, 0.15), (5.13, 0.0)], 8, (x + 1.5, 0, z - 0.8))
    return [((x, 3.0, z), (w * 2, 6.0, d * 2)), *porch]

def barn(s, x0, z0, x1, z1):
    """Under a roof that breaks half way up, its end to the road: a door for a wagon, one for the hay over it, and a cupola to let the damp out."""
    b = Build(s); mid = (x0 + x1) / 2; w = x1 - x0; eaves, knee, ridge = 4.4, 7.3, 8.9; ring = [(x0, eaves), (x0 + w * 0.17, knee), (mid, ridge), (x1 - w * 0.17, knee), (x1, eaves)]
    for a, c in (((x0, z1), (x1, z1)), ((x1, z0), (x0, z0)), ((x1, z1), (x1, z0)), ((x0, z0), (x0, z1))): b.wall(BARN, a, c, 0.4, eaves)
    s.box(STONE, (x0 - 0.08, 0, z0 - 0.08), (x1 + 0.08, 0.4, z1 + 0.08), 2.0, 'b')
    for at, out in ((z0, -1), (z1, 1)): b.end(BARN, ring, at, 'z', out)
    over = [(x0 - 0.45, eaves - 0.35), (x0 + w * 0.17 - 0.05, knee + 0.1), (mid, ridge + 0.1), (x1 - w * 0.17 + 0.05, knee + 0.1), (x1 + 0.45, eaves - 0.35)]; b.roof(over, z0 - 0.4, z1 + 0.6, 'z', thick=0.12)
    for cx in (x0, x1):
        for cz in (z0, z1): s.box(WHITE, (cx - (0.03 if cx == x0 else 0.17), 0.4, cz - (0.03 if cz == z0 else 0.17)), (cx + (0.17 if cx == x0 else 0.03), eaves, cz + (0.17 if cz == z0 else 0.03)), 2.0, 'tb')
    front = (0, 1)
    for side in (-1, 1): b.cell('barn', (mid + side * 1.35, 0.1, z1), front, 2.6, 3.7, 0.09)      # Two leaves on a rail.
    b.plank(IRON, (mid, 3.86, z1), front, -4.2, 4.2, 0, 0.1, 0.05, 0.14); b.plank(BARN, (mid, 0.1, z1), front, -2.68, 2.68, 0, 3.72, 0.0, 0.08); b.cell('barn', (mid, 5.0, z1), front, 1.7, 1.9, 0.05)
    for r0, r1, u0, u1 in ((-1.0, -0.85, 4.95, 7.0), (0.85, 1.0, 4.95, 7.0), (-1.05, 1.05, 6.9, 7.08), (-1.05, 1.05, 4.85, 5.0)): b.plank(WHITE, (mid, 0, z1), front, r0, r1, u0, u1, 0.0, 0.1)
    s.box(GREY, (mid - 0.09, 8.2, z1), (mid + 0.09, 8.42, z1 + 1.3), 2.0); s.rod(IRON, (mid, 8.2, z1 + 1.15), (mid, 6.2, z1 + 1.15), 0.02, 4)      # The beam and the rope the hay goes up by.
    for side in (-1, 1): b.cell('small', (mid + side * 5.2, 1.7, z1), front, 0.9, 0.9, 0.03)
    for side, out in ((x0, (-1, 0)), (x1, (1, 0))):
        for q in np.linspace(z0 + 2.0, z1 - 2.0, 4): b.cell('small', (side, 1.8, float(q)), out, 0.9, 0.9, 0.03)
    b.cell('barn', (mid - 3.4, 0.1, z0), (0, -1), 1.5, 2.4, 0.05); b.cell('small', (mid + 3.4, 1.8, z0), (0, -1), 0.9, 0.9, 0.03)
    top = ridge + 0.05; cz = (z0 + z1) / 2; s.box(WHITE, (mid - 0.75, top - 0.4, cz - 0.75), (mid + 0.75, top + 0.35, cz + 0.75), 2.0, 'b'); s.box(WHITE, (mid - 0.65, top + 0.3, cz - 0.65), (mid + 0.65, top + 1.5, cz + 0.65), 2.0, 'b')
    for out in ((0, 1), (0, -1), (1, 0), (-1, 0)): b.cell('louvre', (mid + out[0] * 0.65, top + 0.42, cz + out[1] * 0.65), out, 0.95, 1.0, 0.02)
    s.lathe(SHINGLES, [(top + 1.45, 1.22), (top + 2.35, 0.03)], 4, (mid, 0, cz), 2.0); s.rod(IRON, (mid, top + 2.3, cz), (mid, top + 3.5, cz), 0.025, 5); s.rod(IRON, (mid - 0.5, top + 3.1, cz), (mid + 0.5, top + 3.1, cz), 0.02, 4); s.box(IRON, (mid + 0.2, top + 3.0, cz - 0.01), (mid + 0.55, top + 3.3, cz + 0.01), 1.0)
    return [((mid, 4.0, cz), (w, 8.0, z1 - z0))]

def silo(s, x, z, radius=2.1, high=9.5):
    """Of staves, with hoops of iron round them, a roof like a hat and a chute down its side."""
    s.lathe(BARN, [(0.0, radius), (high, radius)], 20, (x, 0, z), TILE); s.lathe(STONE, [(0.0, radius + 0.12), (0.5, radius + 0.1), (0.52, radius)], 20, (x, 0, z), 2.0)
    for y in np.arange(1.2, high, 1.0): s.lathe(IRON, [(y, radius), (y + 0.01, radius + 0.035), (y + 0.07, radius + 0.035), (y + 0.08, radius)], 20, (x, 0, z))
    s.lathe(TIN, [(high - 0.15, radius + 0.25), (high + 0.05, radius + 0.25), (high + 1.3, radius * 0.55), (high + 1.9, 0.12), (high + 2.2, 0.0)], 20, (x, 0, z)); s.box(BARN, (x - 0.45, 0.5, z + radius - 0.1), (x + 0.45, high - 0.3, z + radius + 0.55), TILE, 'b')
    return [((x, high / 2, z), (radius * 1.8, high, radius * 1.8))]

def tower(s, x, z, high=10.5):
    """What the wheel of a wind pump stands on, and the tub it fills. The wheel is a thing of its own, as it turns: `sails`."""
    leg = lambda sx, sz, y: (x + sx * (1.35 - 1.2 * y / high), y, z + sz * (1.35 - 1.2 * y / high)); four = ((-1, -1), (1, -1), (1, 1), (-1, 1))
    for sx, sz in four: s.rod(TIN, leg(sx, sz, 0), leg(sx, sz, high), 0.045, 4)
    for k, y in enumerate(np.arange(0.4, high - 0.5, 2.0)):
        for a, c in zip(four, four[1:] + four[:1]): s.rod(TIN, leg(*a, y), leg(*c, y), 0.025, 3); s.rod(TIN, leg(*a, y), leg(*c, min(y + 2.0, high)), 0.018, 3)
    s.rod(IRON, (x, 0.0, z), (x, high, z), 0.03, 4); s.box(GREY, (x - 0.6, high - 1.5, z - 0.6), (x + 0.6, high - 1.42, z + 0.6), 2.0)
    s.lathe(GREY, [(0.0, 1.1), (0.75, 1.2), (0.75, 1.1), (0.55, 1.08), (0.55, 0.0)], 14, (x + 2.6, 0, z), 2.0); s.lathe(IRON, [(0.18, 1.14), (0.24, 1.15)], 14, (x + 2.6, 0, z)); s.lathe(IRON, [(0.55, 1.18), (0.61, 1.2)], 14, (x + 2.6, 0, z)); s.rod(IRON, (x, 0.95, z), (x + 1.7, 0.95, z), 0.03, 5)
    return [((x, high / 2, z), (2.4, high, 2.4)), ((x + 2.6, 0.38, z), (2.2, 0.76, 2.2))]
def sails():
    """The wheel of the pump, its hub at the origin and its face to +Z: eighteen blades of tin, one after another set a little askew."""
    s = Shape(); two = Material('blades', colour=(0.55, 0.57, 0.58), rough=0.42, metal=0.75, two_sided=True); r0, r1 = 0.55, 1.55; p = lambda a, r, z: np.array((r * math.cos(a), r * math.sin(a), z)); n = 18; step = 2 * math.pi / n
    for k in range(n): a = k * step; s.quad(two, p(a, r0, 0.05), p(a, r1, 0.1), p(a + step * 0.8, r1, -0.08), p(a + step * 0.8, r0, -0.03), 1.0)
    for r in (r0 + 0.12, r1 - 0.12):
        for k in range(n): s.rod(IRON, p(k * step, r, 0.0), p((k + 1) * step, r, 0.0), 0.014, 3)
    for k in range(6): s.rod(IRON, (0, 0, 0.06), p(k * math.pi / 3, r1 - 0.12, 0.0), 0.016, 3)
    s.lathe(IRON, [(-0.25, 0.0), (-0.25, 0.1), (0.12, 0.1), (0.16, 0.0)], 8, axis='z'); return s
def vane():
    """What keeps the wheel in the wind, behind it: it does not turn."""
    s = Shape(); s.rod(TIN, (0, 0, -0.2), (0, 0, -1.9), 0.025, 4); two = Material('vane', colour=(0.62, 0.2, 0.12), rough=0.5, metal=0.3, two_sided=True); s.quad(two, (0, -0.32, -1.6), (0, -0.45, -2.6), (0, 0.45, -2.6), (0, 0.32, -1.6), 1.0); s.box(TIN, (-0.12, -0.2, -0.5), (0.12, 0.12, -0.05), 1.0); return s

SPAN = {'Rails': 2.6, 'Rails3': 2.6, 'Pales': 2.4}      # How long a span of each kind of fence is as it is made: it is stretched a little to fit.
def fences():
    """One span of each fence, from its post along -Z, and what it falls into when a car goes through it."""
    old = Material('fence', 'Ground/planks')
    for name, highs in (('Rails', (0.5, 0.95)), ('Rails3', (0.4, 0.75, 1.1))):
        s = Shape(); s.box(old, (-0.06, -0.25, -0.06), (0.06, highs[-1] + 0.17, 0.06), 1.0, 'b')
        for y in highs: s.rod(old, (0, y, 0), (0, y, -SPAN[name]), 0.04, 5)
        s.save('Props/' + name)
    s = Shape(); s.box(old, (-0.06, -0.25, -0.06), (0.06, 1.15, 0.06), 1.0, 'b'); s.save('Props/Post')
    s = Shape(); s.rod(old, (0, 0, 0), (0, 0, -1.3), 0.04, 5); s.save('Props/Rail')
    s = Shape(); pickets(s, (0, 0), (0, -SPAN['Pales'])); s.save('Props/Pales')
    s = Shape(); s.box(WHITE, (-0.06, -0.1, -0.06), (0.06, 1.08, 0.06), 2.0, 'b'); s.save('Props/PalePost')
    s = Shape(); s.rod(WHITE, (0, 0, 0), (0, 0, -1.2), 0.025, 4); s.save('Props/Slat')
    s = Shape(); s.box(WHITE, (-0.012, 0, -0.04), (0.012, 0.88, 0.04), 2.0); s.save('Props/Pale')

def models():
    sails().save('Props/Sails'); vane().save('Props/Vane'); fences()

def privy(s, x, z):
    """The smallest house of a farm, with a moon in its door."""
    b = Build(s); b.body(BARN, x - 0.65, z - 0.65, x + 0.65, z + 0.65, 2.0, 2.6, 'x', 0.2, 0.1, False); b.plank(GREY, (x, 0.12, z + 0.65), (0, 1), -0.4, 0.4, 0, 1.8, 0.0, 0.04); return [((x, 1.2, z), (1.3, 2.4, 1.3))]
def coop(s, x, z):
    """For the hens: on legs, with a ladder up to a hole."""
    b = Build(s); s.box(BARN, (x - 1.3, 0.6, z - 0.8), (x + 1.3, 1.7, z + 0.8), TILE); b.roof([(z - 1.1, 1.75), (z + 1.15, 2.25)], x - 1.5, x + 1.5, 'x'); b.plank(IRON, (x - 0.6, 0.72, z + 0.8), (0, 1), -0.18, 0.18, 0, 0.45, 0.0, 0.012); b.cell('small', (x + 0.5, 0.95, z + 0.8), (0, 1), 0.6, 0.5, 0.02)
    for sx in (-1.2, 1.2):
        for sz in (-0.7, 0.7): s.box(GREY, (x + sx - 0.05, 0, z + sz - 0.05), (x + sx + 0.05, 0.62, z + sz + 0.05), 1.0, 'tb')
    s.quad(GREY, (x - 0.8, 0.02, z + 1.9), (x - 0.4, 0.02, z + 1.9), (x - 0.4, 0.72, z + 0.82), (x - 0.8, 0.72, z + 0.82), 2.0); return [((x, 1.0, z), (2.6, 2.0, 1.6))]
def can(s, x, z):
    """A can of milk, waiting for the dairy's lorry."""
    s.lathe(TIN, [(0.0, 0.0), (0.0, 0.17), (0.42, 0.17), (0.55, 0.1), (0.62, 0.1), (0.63, 0.13), (0.7, 0.13), (0.71, 0.0)], 10, (x, 0, z))

def chapel(s, x0, z0, x1, z1, eaves, ridge, high, rng):
    """One room under a steep roof, its end to the road, and before it a tower with the door in it and a spire on it. @param high Where the spire begins."""
    b = Build(s); m = boards('white'); mid = (x0 + x1) / 2; half = 1.35; front = z1 + half * 1.6; b.body(m, x0, z0, x1, z1, eaves, ridge, 'z')
    s.box(STONE, (mid - half - 0.05, 0, z1), (mid + half + 0.05, 0.35, front + 0.05), 2.0, 'b')
    for a, c in (((mid - half, front), (mid + half, front)), ((mid + half, front), (mid + half, z1 - half)), ((mid - half, z1 - half), (mid - half, front)), ((mid + half, z1 - half), (mid - half, z1 - half))): b.wall(m, a, c, 0.35, high)
    for cx in (-1, 1):
        for cz in (z1 - half, front): s.box(WHITE, (mid + cx * half - (0.12 if cx > 0 else 0.03), 0.35 if cz == front else ridge - 1.6, cz - (0.12 if cz == front else 0.03)), (mid + cx * half + (0.03 if cx > 0 else 0.12), high, cz + (0.03 if cz == front else 0.12)), 2.0, 'tb')
    cz = (front + z1 - half) / 2; deep = (front - z1 + half) / 2; s.box(WHITE, (mid - half - 0.2, high, cz - deep - 0.2), (mid + half + 0.2, high + 0.18, cz + deep + 0.2), 2.0)
    s.lathe(SHINGLES, [(high + 0.18, (half + 0.12) * 1.414), (high + 1.0, half * 1.05), (high + 5.0, 0.03)], 4, (mid, 0, cz), 2.0); s.rod(IRON, (mid, high + 4.9, cz), (mid, high + 6.1, cz), 0.035, 5); s.rod(IRON, (mid - 0.32, high + 5.65, cz), (mid + 0.32, high + 5.65, cz), 0.035, 5)
    for at, out in (((mid, high - 1.75, front), (0, 1)), ((mid - half, high - 1.75, cz), (-1, 0)), ((mid + half, high - 1.75, cz), (1, 0)), ((mid, high - 1.75, z1 - half), (0, -1))): b.cell('louvre', at, out, 1.2, 1.4, 0.02)      # Where the bell is.
    for q in (-0.52, 0.52): b.cell('door', (mid + q, 0.35, front), (0, 1), 1.0, 2.3)
    for r0, r1, u0, u1 in ((-1.16, -1.02, 0, 2.3), (1.02, 1.16, 0, 2.3), (-1.22, 1.22, 2.3, 2.5)): b.plank(WHITE, (mid, 0.35, front), (0, 1), r0, r1, u0, u1, 0.0, 0.08)
    s.box(STONE, (mid - 1.3, 0, front), (mid + 1.3, 0.2, front + 1.0), 2.0, 'b'); n = max(2, round((z1 - z0) / 3.2)); tall = min(2.7, eaves - 1.5)
    for side, out in ((x0, -1), (x1, 1)):
        for q in np.linspace(z0 + 1.7, z1 - 1.7, n): b.window((side, 1.1, float(q)), (out, 0), rng, 0.95, tall)
    if x1 - x0 > 6.5:
        for q in (x0 + 1.1, x1 - 1.1): b.window((q, 1.1, z1), (0, 1), rng, 0.85, tall)
    b.window((mid, ridge - 2.4, z0), (0, -1), rng, 0.8, 1.2); return [((mid, eaves / 2, (z0 + z1) / 2), (x1 - x0, eaves, z1 - z0)), ((mid, high / 2, cz), (half * 2, high, deep * 2))]

def store(s, x0, z0, x1, z1, rng, paint, trade, sign, porch=True, trim=WHITE):
    """A shop of the country: the windows of a shop below, over them a front of boards higher than the roof behind it, with the sign on it. @param x1 A whole number of shops from x0."""
    from . import windows
    from .city import BAY, STREET, WIDE, board, wall
    b = Build(s); m = boards(paint); long = x1 - x0; low, top = 3.45, 6.3; share = low / STREET      # A lower room than in the town: its picture is cut where the wall over the windows begins.
    s.quad(wall('shops2'), (x0, 0, z1), (x1, 0, z1), (x1, low, z1), (x0, low, z1), ((0, 1), (long / WIDE, 1), (long / WIDE, 1 - share), (0, 1 - share)))
    for k in range(int(long / (2 * BAY) + 0.01)): windows.hang(s, trade, lambda d: (x0 + d, z1), (0, 1), k, long)
    b.wall(m, (x0, z1), (x1, z1), low, top); s.box(trim, (x0 - 0.12, top, z1 - 0.3), (x1 + 0.12, top + 0.22, z1 + 0.28), 2.0); s.box(trim, (x0 - 0.05, top - 0.35, z1), (x1 + 0.05, top - 0.25, z1 + 0.08), 2.0); s.box(trim, (x0, low - 0.05, z1), (x1, low + 0.12, z1 + 0.1), 2.0)
    b.wall(m, (x1, z1 - 0.3), (x0, z1 - 0.3), 3.5, top)      # The false front has a back, which one sees from the lane behind.
    for cx in (x0, x1): s.box(trim, (cx - (0.04 if cx == x0 else 0.2), 0.0, z1 - 0.3), (cx + (0.2 if cx == x0 else 0.04), top, z1 + 0.05), 2.0, 'tb')
    b.body(m, x0 + 0.05, z0, x1 - 0.05, z1 - 0.3, 3.5, 5.6, 'z', corners=False); board(s, sign, ((x0 + x1) / 2, z1), 4.95 if porch else 4.4, (0, 1), min(8.6, long - 0.8), 0.08)
    for side, out in ((x0 + 0.05, -1), (x1 - 0.05, 1)):
        for q in np.arange(z0 + 1.6, z1 - 1.5, 2.6): b.window((side, 1.1, float(q)), (out, 0), rng)
    b.door(((x0 + x1) / 2, 0.35, z0), (0, -1)); out = [(((x0 + x1) / 2, 3.0, (z0 + z1) / 2), (long, 6.0, z1 - z0))]
    if porch:      # Over the whole front, without a rail: barrels stand there, and a bench.
        posts = list(np.linspace(x0 + 0.15, x1 - 0.15, 4)); b.roof([(z1, 4.05), (z1 + 2.5, 3.35)], x0 - 0.2, x1 + 0.2, 'x', TIN); s.box(GREY, (x0, 0.0, z1), (x1, 0.12, z1 + 2.2), 2.0, 'b')
        for px in posts: s.box(trim, (px - 0.07, 0.12, z1 + 2.0), (px + 0.07, 3.5, z1 + 2.14), 2.0, 'tb')
    return out

def pickets(s, a, b, m=WHITE):
    """A fence of pales between two places, as high as one's belt."""
    a, b = np.array((a[0], 0.0, a[1])), np.array((b[0], 0.0, b[1])); long = np.linalg.norm(b - a); way = (b - a) / long; out = np.array((way[2], 0, -way[0])) * 0.012; up = np.array((0, 1.0, 0)); n = max(1, round(long / 0.17))
    for k in range(n):
        p = a + way * (k + 0.5) * long / n; w = way * 0.04
        for side in (1, -1): s.quad(m, p - w * side + out * side * -1 + up * 0.08, p + w * side - out * side + up * 0.08, p + w * side - out * side + up * 0.95, p - w * side - out * side + up * 0.95, 2.0)
    for y in (0.3, 0.72): s.rod(m, a + up * y, b + up * y, 0.025, 4)
    s.box(m, tuple(a - (0.06, 0.1, 0.06)), tuple(a + (0.06, 1.08, 0.06)), 2.0, 'b')      # The next span has the next post.

def washing(s, a, b, rng):
    """A line between two posts, and what was washed on it."""
    a, b = np.array((a[0], 0.0, a[1])), np.array((b[0], 0.0, b[1])); long = np.linalg.norm(b - a); way = (b - a) / long; up = np.array((0, 1.0, 0)); at = lambda t: a + way * t * long + up * (1.95 - 0.5 * t * (1 - t))
    for q in (a, b): s.box(GREY, tuple(q - (0.05, 0, 0.05)), tuple(q + (0.05, 2.05, 0.05)), 2.0, 'b')
    for k in range(6): s.rod(IRON, at(k / 6), at((k + 1) / 6), 0.008, 3)
    t = 0.08
    while t < 0.9:
        kind = rng.choice(['sheet', 'shirt', 'shirt', 'towel']); w, h, colour = {'sheet': (1.5, 1.25, (0.82, 0.82, 0.8)), 'shirt': (0.55, 0.75, rng.choice([(0.5, 0.58, 0.68), (0.7, 0.66, 0.55), (0.55, 0.2, 0.16)])), 'towel': (0.45, 0.7, (0.74, 0.66, 0.5))}[kind]
        cloth = Material('linen-%02x%02x%02x' % tuple(int(v * 255) for v in colour), colour=colour, rough=0.95, two_sided=True); e = t + w / long
        if e > 0.95: break
        p, q = at(t), at(e); s.quad(cloth, p - up * h + (0.03, 0, 0.06), q - up * h + (-0.02, 0, 0.03), q, p, 2.0)
        if kind == 'shirt':
            for one, side in ((p, -1), (q, 1)): s.quad(cloth, one + way * side * 0.02 - up * 0.42, one + way * side * 0.2 - up * 0.4, one + way * side * 0.12, one, 2.0)
        t = e + 0.12 / long

def letterbox(s, x, z):
    """Of tin on a post by the road, with its little flag down."""
    s.box(GREY, (x - 0.045, 0, z - 0.045), (x + 0.045, 1.05, z + 0.045), 2.0, 'b'); s.lathe(TIN, [(-0.24, 0.0), (-0.24, 0.1), (0.24, 0.1), (0.24, 0.0)], 10, (x, 1.17, z), axis='z'); s.box(Material('flag', colour=(0.55, 0.06, 0.04), rough=0.5), (x + 0.1, 1.12, z - 0.1), (x + 0.12, 1.17, z + 0.08), 1.0)

def kitchen(s, x0, z0, x1, z1, rng):
    """A garden of vegetables: cabbages in rows, and beans up their poles."""
    s.flat(Material('plough', 'Ground/plough'), x0, z0, x1, z1, 0.05, 2.0); cabbage, beans = Material('cabbage', colour=(0.2, 0.3, 0.13), rough=0.8), Material('beans', colour=(0.13, 0.25, 0.06), rough=0.8, two_sided=True, shine=0.0)
    rows = np.arange(z0 + 0.5, z1 - 0.3, 0.75)
    for k, z in enumerate(rows):
        if k % 3 == 2:      # Three poles leant together, with leaves up them.
            for x in np.arange(x0 + 0.6, x1 - 0.4, 1.1):
                for a in (0.4, 2.5, 4.6):
                    foot, tip = np.array((x + 0.36 * math.cos(a), 0, z + 0.36 * math.sin(a))), np.array((x - 0.06 * math.cos(a), 2.1, z - 0.06 * math.sin(a))); s.rod(GREY, foot, tip, 0.014, 3)
                    for t in np.arange(0.08, 0.92, 0.12):
                        p = foot + (tip - foot) * (t + rng.uniform(-0.03, 0.03)); w = rng.uniform(0.07, 0.12) * (1.2 - t * 0.5); b = rng.uniform(0, 6.28); q = np.array((math.cos(b), rng.uniform(-0.5, 0.1), math.sin(b))) * w; r = np.array((-math.sin(b), rng.uniform(-0.3, 0.3), math.cos(b))) * w; s.quad(beans, p - r, p + q * 2 - r * 0.6, p + q * 2 + r * 0.6, p + r, 1.0)
        else:
            for x in np.arange(x0 + 0.35, x1 - 0.2, 0.55):
                if rng.random() < 0.9: r = rng.uniform(0.15, 0.23); s.lathe(cabbage, [(0.04, r * 0.6), (0.04 + r * 0.7, r), (0.04 + r * 1.4, r * 0.55), (0.04 + r * 1.55, 0.0)], 6, (x + rng.uniform(-0.05, 0.05), 0, z))

def trough(s, x, z):
    """What horses drink out of, long and of boards, with water in it."""
    s.box(GREY, (x - 0.35, 0, z - 1.2), (x + 0.35, 0.6, z - 1.12), 2.0, 'b'); s.box(GREY, (x - 0.35, 0, z + 1.12), (x + 0.35, 0.6, z + 1.2), 2.0, 'b')
    for side in (-1, 1): s.box(GREY, (x + side * 0.35 - 0.04, 0, z - 1.2), (x + side * 0.35 + 0.04, 0.6, z + 1.2), 2.0, 'b')
    s.flat(Material('water', colour=(0.05, 0.08, 0.08), rough=0.08), x - 0.32, z - 1.12, x + 0.32, z + 1.12, 0.5)
