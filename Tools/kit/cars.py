"""The motor cars of 1931, built from a few numbers each. They look to -Z; lengths are metres."""
import math
import numpy as np
from . import cockpit, signs
from .shapes import Material, Palette, Shape
from .city import SIGNS

CHROME = Material('chrome', colour=(0.78, 0.78, 0.8), rough=0.14, metal=1.0)
RUBBER = Material('rubber', colour=(0.03, 0.03, 0.032), rough=0.9)
BLACK = Material('enamel', colour=(0.018, 0.018, 0.02), rough=0.3, metal=0.2)
UNDER = Material('chassis', colour=(0.02, 0.02, 0.02), rough=0.8)
GLASS = Material('glass', colour=(0.1, 0.13, 0.13), rough=0.05, alpha='BLEND', opacity=0.38, two_sided=True)
LENS = Material('lens', colour=(0.9, 0.88, 0.8), rough=0.2, glow=(1.0, 0.86, 0.6))
TAIL = Material('taillens', colour=(0.5, 0.03, 0.02), rough=0.3, glow=(0.9, 0.06, 0.03))
SEAT = Material('seat', 'Ground/leather', colour=(0.8, 0.7, 0.62))
ROOF = Material('roofcloth', colour=(0.05, 0.05, 0.055), rough=0.85)
WOOD = Material('bed', 'Ground/planks')

def paint(name, colour, rough=0.28): return Material(name, colour=colour, rough=rough, metal=0.25)

def arch(half, low, top, n, power=0.45):
    """Half-width, the height of the sides' foot and of the top: a hood's section, from the right foot over the top to the left."""
    t = np.linspace(0, math.pi, n); c, s = np.cos(t), np.sin(t)
    return np.stack([half * np.sign(c) * np.abs(c) ** power, low + (top - low) * s ** power], 1)

def ring(z0, z1, half, radius, n=6):
    """A rectangle with round corners as seen from above, between z0 (front) and z1, as (x, z) points."""
    points = []
    for cx, cz, a0 in ((half - radius, z1 - radius, 0), (-half + radius, z1 - radius, 90), (-half + radius, z0 + radius, 180), (half - radius, z0 + radius, 270)):
        for k in range(n + 1): a = math.radians(a0 + 90 * k / n); points.append((cx + radius * math.cos(a), cz + radius * math.sin(a)))
    return np.array(points)

def wheel(name, colour, radius=0.38, wide=0.14, white=False, spokes=True):
    s, r, w = Shape(), radius, wide / 2; rim = paint('rim', colour, 0.35)
    s.lathe(UNDER, [(-0.03, 0.0), (-0.03, r - 0.09)], 20, axis='x'); s.lathe(RUBBER, [(-0.03, r - 0.09), (-w + 0.005, r - 0.08), (-w, r - 0.035), (-w + 0.02, r - 0.005), (0, r), (w - 0.02, r - 0.005), (w, r - 0.035), (w - 0.005, r - 0.08)], 20, axis='x', metres=0.5)
    if white: s.lathe(Material('whitewall', colour=(0.8, 0.78, 0.72), rough=0.8), [(w + 0.002, r - 0.04), (w - 0.003, r - 0.082)], 20, axis='x')
    s.lathe(rim, [(w - 0.005, r - 0.08), (0.03, r - 0.09), (0.05, r - 0.11), (0.02, r - 0.13)], 20, axis='x')
    if spokes:      # Wire wheels: two rings of spokes that cross.
        for k in range(20):
            a = 2 * math.pi * k / 20; b = a + (0.5 if k % 2 else -0.5)
            s.rod(CHROME if white else rim, (0.085 if k % 2 else 0.03, 0.06 * math.cos(b), 0.06 * math.sin(b)), (0.025, (r - 0.125) * math.cos(a), (r - 0.125) * math.sin(a)), 0.006, 3)
        s.lathe(UNDER, [(0.0, r - 0.12), (0.0, 0.0)], 12, axis='x')
    else: s.lathe(rim, [(0.02, r - 0.13), (0.035, 0.2), (0.03, 0.12)], 20, axis='x')
    s.lathe(CHROME, [(0.03, 0.105), (0.07, 0.09), (0.095, 0.05), (0.1, 0.0)], 12, axis='x')
    return s      # Saved by whoever asked: its plain materials become one first.

def strip(s, material, path, x0, x1, crown=0.05, lip=0.07, n=5, flip=False):
    """A mudguard: a band that follows (z, y) points, from x0 to x1, higher in its middle, with its outer edge turned down."""
    path = np.asarray(path, float); t = np.gradient(path, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True); up = np.stack([-t[:, 1], t[:, 0]], 1)
    up = np.where((up[:, 1:2] < 0), -up, up) if not flip else up
    rows = []
    for (z, y), (nz, ny) in zip(path, up):
        row = []
        for k in range(n + 1):
            u = k / n; h = crown * math.sin(math.pi * min(u * 1.15, 1.0)) ; x = x0 + (x1 - x0) * u; row.append((x, y + ny * h, z + nz * h))
        x = x1 + (0.012 if x1 > x0 else -0.012); row.append((x, y - ny * lip * 0.5, z - nz * lip * 0.5)); row.append((x1, y - ny * lip, z - nz * lip))
        rows.append(row)
    s.grid(material, rows, inside=(0, -3, 0) if not flip else None); s.grid(UNDER, [[(p[0], p[1] - 0.012, p[2]) for p in row[:n + 1]] for row in rows], inside=(0, 5, 0))

class Car:
    """What makes one model of car. Lengths from the middle between the axles; z grows to the rear."""
    wheelbase, track, radius = 2.74, 0.71, 0.38
    nose = 0.30            # The radiator before the front axle.
    hood = (0.33, 1.2, 0.56, 1.27)   # Half-width and height at the radiator, and at the cowl.
    cowl = -0.42           # Where the cabin begins,
    tail = 1.62            # and ends.
    half = 0.69            # Half the cabin's width.
    sill, belt, header, top = 0.42, 1.1, 1.6, 1.74
    pillars = (0.44, 1.1)  # Between the side windows.
    rake = 0.07
    back = 0.14            # How much shorter the roof is than the body, at the rear.
    kind = 'sedan'         # sedan, coupe, roadster, truck, van
    colour, fenders, wheels = (0.2, 0.03, 0.04), None, (0.72, 0.68, 0.55)
    white, lamp, siren, spare, sign = False, 0.105, False, True, None
    bed = 0.0              # Of a truck: how far the bed reaches behind the cab.

    def __init__(self, **more):
        for k, v in more.items(): setattr(self, k, v)
        self.zf, self.zr = -self.wheelbase / 2, self.wheelbase / 2
    def body(self, fine=True):
        s, c = Shape(), self; n = 13 if fine else 7; body = paint('paint', c.colour); wings = BLACK if c.fenders is None else paint('wings', c.fenders)
        zn = c.zf - c.nose; (w0, h0, w1, h1) = c.hood
        # --- the hood, and the radiator before it
        rows = []
        for k in range(7 if fine else 3):
            u = k / (6 if fine else 2); a = arch(w0 + (w1 - w0) * u ** 0.8, 0.56, h0 + (h1 - h0) * u, n); rows.append([(x, y, zn + 0.05 + (c.cowl - zn - 0.05) * u) for x, y in a])
        # On to the glass as it is at the cowl: what it ends in there is closed by the board inside.
        last = arch(w1, 0.56, h1, n); reach = [0.05, 0.1 + (c.rake if c.kind != 'roadster' else 0.02) * (h1 - c.belt) / (c.header - c.belt if c.kind != 'roadster' else 0.37)]; rows += [[(x, y, c.cowl + z) for x, y in last] for z in reach]
        s.grid(body, rows, inside=(0, 0.6, (zn + c.cowl) / 2))
        shell = arch(w0 + 0.025, 0.5, h0 + 0.03, n); s.grid(CHROME, [[(x, y, zn + d) for x, y in shell] for d in (0.0, 0.08)], inside=(0, 0.7, zn))
        s.grid(CHROME, [[(x * f, 0.5 + (y - 0.5) * f + (1 - f) * 0.34, zn - 0.012 * (f < 1)) for x, y in shell] for f in (1.0, 0.86)], inside=(0, 0.8, zn + 1))
        grille = arch((w0 + 0.025) * 0.86, 0.5 + 0.14 * 0.34 / 0.34 * 0.4, 0.5 + (h0 + 0.03 - 0.5) * 0.86 + 0.14 * 0.34, n); middle = (0, 0.85, zn + 0.004)
        for (x0, y0), (x1, y1) in zip(grille, grille[1:]): s.soup(UNDER, [middle, (x1, y1, zn + 0.004), (x0, y0, zn + 0.004)], [(0, 0, -1)] * 3, [(0, 0)] * 3)
        if fine:
            for k in range(-5, 6): x = k * w0 * 0.14; s.box(CHROME, (x - 0.006, 0.6, zn - 0.006), (x + 0.006, h0 - 0.12 - abs(k) * 0.012, zn + 0.006), 1.0, 's')
            s.lathe(CHROME, [(h0 + 0.03, 0.03), (h0 + 0.06, 0.035), (h0 + 0.085, 0.012), (h0 + 0.13, 0.0)], 8, (0, 0, zn + 0.04))
            for sgn in (-1, 1):     # Louvres, and the hinge along the top.
                for k in range(14): z = zn + 0.22 + k * (c.cowl - zn - 0.4) / 14; x = sgn * (w0 + (w1 - w0) * ((z - zn) / (c.cowl - zn)) ** 0.8 + 0.004); s.box(UNDER, (min(x, x + sgn * 0.004), 0.68, z), (max(x, x + sgn * 0.004), 0.98, z + 0.022), 1.0)
            s.box(CHROME, (-0.008, h0 + 0.0, zn + 0.08), (0.008, h1 + 0.012, c.cowl), 1.0, 'b')
        # --- the frame, and what hangs on it
        s.box(UNDER, (-0.42, 0.3, c.zf - 0.25), (0.42, 0.56, c.zr + 0.5), 1.0); s.rod(UNDER, (-c.track, c.radius, c.zf), (c.track, c.radius, c.zf), 0.04, 6); s.rod(UNDER, (-c.track, c.radius, c.zr), (c.track, c.radius, c.zr), 0.05, 6)
        half = Shape(); R = c.radius + 0.07; x0, x1 = c.track - 0.13, c.track + 0.15; steps = 14 if fine else 6
        front = [(c.zf + R * math.cos(a) * 1.02, c.radius + R * math.sin(a)) for a in np.linspace(math.radians(200), math.radians(20), steps)]
        board = c.sill - 0.06; front += [(c.zf + R + 0.16, board + 0.12), (c.zf + R + 0.34, board + 0.02), (c.zf + R + 0.5, board)]
        rear = [(c.zr - R - 0.34, board), (c.zr - R - 0.2, board + 0.03), (c.zr - R - 0.08, board + 0.14)] + [(c.zr + R * math.cos(a) * 1.02, c.radius + R * math.sin(a)) for a in np.linspace(math.radians(160), math.radians(-25), steps)]
        if c.kind == 'truck': rear = rear[:1]
        strip(half, wings, front + rear[:1], x0, x1, 0.045, 0.06, 5 if fine else 2)
        if c.kind != 'truck': strip(half, wings, rear, x0, x1, 0.045, 0.06, 5 if fine else 2)
        half.box(wings, (c.half - 0.04, 0.3, c.zf + R), (x0 + 0.02, c.sill - 0.04, c.zr - R if c.kind != 'truck' else c.cowl + 1.3), 1.0)     # The apron below the doors.
        if fine: half.box(RUBBER, (x0 + 0.03, board + 0.002, c.zf + R + 0.52), (x1 - 0.03, board + 0.012, c.zr - R - 0.36 if c.kind != 'truck' else c.cowl + 1.25), 1.0, 'b')
        # The lamp on its bar, the bumper's end, the handle of a door.
        lx, lz, ly = w0 + 0.19, zn + 0.02, 0.93; r = c.lamp
        half.lathe(CHROME if c.kind != 'truck' else BLACK, [(-0.16, 0.0), (-0.12, r * 0.6), (-0.04, r * 0.96), (0.0, r), (0.012, r * 0.94)], 12 if fine else 6, (lx, ly, lz), axis='-z')
        half.lathe(LENS, [(0.012, r * 0.94), (0.03, r * 0.6), (0.036, 0.0)], 12 if fine else 6, (lx, ly, lz), axis='-z')
        if fine: half.rod(CHROME, (0, ly - 0.02, lz + 0.06), (lx, ly - 0.02, lz + 0.06), 0.014, 5); half.rod(UNDER, (lx, ly - r, lz + 0.05), (lx - 0.03, 0.6, lz + 0.12), 0.016, 5)
        s.add(half); s.add(half, mirror=True)
        for z, sgn in ((zn - 0.2, -1), (c.zr + c.radius + 0.36 if c.kind != 'truck' else c.zr + c.bed + 0.1, 1)):
            for y in (0.47, 0.56): s.box(CHROME, (-0.82, y, z - 0.012), (0.82, y + 0.05, z + 0.012), 1.0)
            for x in (-0.36, 0.36): s.rod(UNDER, (x, 0.5, z), (x, 0.45, z - sgn * 0.25), 0.02, 4)
        plate = signs.uv('plate'); z = zn - 0.215; s.quad(SIGNS, (0.17, 0.4, z), (-0.17, 0.4, z), (-0.17, 0.57, z), (0.17, 0.57, z), plate)
        # --- the cabin
        if c.kind == 'truck': self.cab(s, body, fine); self.load(s, fine)
        else: self.cabin(s, body, fine)
        return s
    def cabin(self, s, body, fine):
        c = self; n = 5 if fine else 2; open_ = c.kind == 'roadster'
        low = [(c.sill, c.half - 0.03, 0.0), ((c.sill + c.belt) / 2, c.half + 0.012, 0.03), (c.belt - 0.04, c.half, 0.01), (c.belt, c.half - 0.012, 0.0)]
        s.grid(body, [[(x, y, z) for x, z in ring(c.cowl, c.tail + grow, h, 0.16 if c.kind != 'coupe' else 0.3, n)] for y, h, grow in low], close=True, inside=(0, 0.8, 0.5))
        s.box(UNDER, (-c.half + 0.05, c.sill - 0.02, c.cowl + 0.05), (c.half - 0.05, c.sill, c.tail - 0.05), 1.0)
        tub = Material('lining', 'Ground/leather', colour=(0.35, 0.3, 0.27), two_sided=True)
        s.grid(tub, [[(x, y, z) for x, z in ring(c.cowl + 0.03, c.tail - 0.03, c.half - 0.035, 0.14, 2)] for y in (c.sill + 0.02, c.belt - 0.01)], close=True, inside=(0, 30, 0.5))
        s.flat(tub, -c.half + 0.06, c.cowl + 0.05, c.half - 0.06, c.tail - 0.05, c.sill + 0.03, 1.0)
        # Seats, and the board before them.
        rows = [c.cowl + 0.95] + ([c.tail - 0.42] if c.kind in ('sedan',) else [])
        for z in rows:
            s.box(SEAT, (-c.half + 0.1, c.sill + 0.03, z - 0.5), (c.half - 0.1, c.sill + 0.36, z), 0.8, 'b'); s.box(SEAT, (-c.half + 0.1, c.sill + 0.3, z - 0.02), (c.half - 0.1, c.belt + 0.06, z + 0.14), 0.8, 'b')
        s.box(BLACK, (-c.half + 0.06, c.belt - 0.3, c.cowl + 0.04), (c.half - 0.06, c.belt - 0.02, c.cowl + 0.16), 1.0)
        cockpit.column(s, c, BLACK)      # The wheel at its end is a thing of its own, which turns: see `cockpit`.
        if open_:
            s.box(CHROME, (-c.half + 0.04, c.belt, c.cowl + 0.02), (c.half - 0.04, c.belt + 0.03, c.cowl + 0.05), 1.0)
            wind = [(-c.half + 0.06, c.belt + 0.03, c.cowl + 0.03), (c.half - 0.06, c.belt + 0.03, c.cowl + 0.03), (c.half - 0.09, c.belt + 0.4, c.cowl + 0.12), (-c.half + 0.09, c.belt + 0.4, c.cowl + 0.12)]; s.quad(GLASS, *wind, 1.0)
            for a, b in ((0, 3), (1, 2), (3, 2)): s.rod(CHROME, wind[a], wind[b], 0.012, 4)
            # The folded top behind the seat, and the tail.
            s.box(ROOF, (-c.half + 0.04, c.belt - 0.02, c.cowl + 0.98), (c.half - 0.04, c.belt + 0.1, c.cowl + 1.2), 1.0)
            s.grid(body, [[(x, y, z) for x, z in ring(c.cowl + 1.1, c.tail + g, h, 0.3, n)] for y, h, g in ((c.belt - 0.02, c.half - 0.012, 0.0), (c.belt + 0.03, c.half - 0.1, -0.06), (c.belt + 0.05, 0.2, -0.5))], close=True, inside=(0, 0.8, 1.0))
            s.flat(body, -0.2, c.cowl + 1.2, 0.2, c.tail - 0.6, c.belt + 0.05, 1.0)
            return
        z0, z1 = c.cowl + 0.1, cockpit.wall_of(c); r = 0.12 if c.kind != 'coupe' else 0.2
        levels = [(c.belt, c.half - 0.012, 0.0, 0.0), (c.header, c.half - 0.06, c.rake, c.back)]
        s.grid(GLASS, [[(x, y, z) for x, z in ring(z0 + f, z1 - b, h - 0.008, r, n)] for y, h, f, b in levels], close=True, inside=(0, 1.3, 0.6))
        crown = [(c.header, c.half - 0.06, c.rake, c.back, r), (c.header + 0.07, c.half - 0.07, c.rake + 0.01, c.back + 0.01, r), (c.top - 0.03, c.half - 0.14, c.rake + 0.08, c.back + 0.1, r + 0.05), (c.top, c.half - 0.3, c.rake + 0.3, c.back + 0.34, r + 0.1)]
        shell = Material('paintroof', colour=c.colour, rough=0.3, metal=0.25, two_sided=True)
        s.grid(shell, [[(x, y, z) for x, z in ring(z0 + f, z1 - b, h, rr, n)] for y, h, f, b, rr in crown], close=True, inside=(0, 1.3, 0.6))
        y, h, f, b, rr = crown[-1]; top = ring(z0 + f, z1 - b, h, rr, n); cloth = Material('roofcloth', colour=(0.05, 0.05, 0.055), rough=0.85, two_sided=True)
        for (xa, za), (xb, zb) in zip(top, np.roll(top, -1, 0)): s.soup(cloth, [(0, y + 0.012, (z0 + z1) / 2), (xb, y, zb), (xa, y, za)], [(0, 1, 0)] * 3, [(0, 0), (xb, zb), (xa, za)])
        # Pillars: at the corners and between the windows.
        def post(z, wide, lean=0.0):
            for sgn in (-1, 1):
                a, b = np.array((sgn * (c.half - 0.01), c.belt - 0.01, z)), np.array((sgn * (c.half - 0.058), c.header + 0.01, z + lean))
                s.quad(body, *( [a - (0, 0, wide / 2), a + (0, 0, wide / 2), b + (0, 0, wide / 2), b - (0, 0, wide / 2)] if sgn < 0 else [a + (0, 0, wide / 2), a - (0, 0, wide / 2), b - (0, 0, wide / 2), b + (0, 0, wide / 2)]), 1.0)
        for z in c.pillars:
            if c.cowl + z < z1 - 0.3: post(c.cowl + z + 0.3, 0.08)
        for sgn in (-1, 1):       # The corners, which the round glass would show otherwise.
            for zc, lean, wide in ((z0 + r + 0.02, c.rake, 0.11), (z1 - r - (0.06 if c.kind != 'coupe' else 0.2), -c.back, 0.2 if c.kind != 'coupe' else 0.5)):      # Where the side is still flat: beyond, the glass goes round and they would stand off it.
                a, b = np.array((sgn * (c.half - 0.004), c.belt - 0.01, zc)), np.array((sgn * (c.half - 0.052), c.header + 0.01, zc + lean)); q = [a - (0, 0, wide / 2), a + (0, 0, wide / 2), b + (0, 0, wide / 2), b - (0, 0, wide / 2)]
                s.quad(body, *(q if sgn < 0 else [q[1], q[0], q[3], q[2]]), 1.0)
        for sgn in (-1, 1):
            for near, z_, lean in ((1, z0, c.rake), (-1, z1, -c.back)):
                bend = [(sgn * (h_ - r + r * math.cos(t)), y_, z_ + lean * k + near * (r - r * math.sin(t))) for k, (y_, h_) in enumerate(((c.belt - 0.01, c.half - 0.008), (c.header + 0.01, c.half - 0.056))) for t in np.linspace(0, math.pi / 2 * (0.75 if near > 0 else 1.0), 4)]
                for k in range(3):
                    q = [bend[k], bend[k + 1], bend[k + 5], bend[k + 4]]; s.quad(body, *(q if sgn * near > 0 else [q[1], q[0], q[3], q[2]]), 1.0)
        # The back: a small window in a wall.
        zb = z1 + 0.004; yb = c.belt - 0.01; yh = c.header + 0.01
        for xa, xb_, ya, yb_ in ((-c.half + 0.1, -0.3, yb, yh), (0.3, c.half - 0.1, yb, yh), (-0.3, 0.3, yb, yb + 0.14), (-0.3, 0.3, yh - 0.1, yh)):
            s.quad(body, (xa, ya, zb - (ya - yb) / (yh - yb) * c.back), (xb_, ya, zb - (ya - yb) / (yh - yb) * c.back), (xb_, yb_, zb - (yb_ - yb) / (yh - yb) * c.back), (xa, yb_, zb - (yb_ - yb) / (yh - yb) * c.back), 1.0)
        if fine:
            for sgn in (-1, 1):   # The shut lines of the doors and their handles.
                for z in ([c.cowl + 0.12] + [c.cowl + p + 0.3 for p in c.pillars if c.cowl + p < z1 - 0.3]):
                    x = sgn * (c.half + 0.013); s.box(UNDER, (min(x, x - sgn * 0.01), c.sill + 0.03, z - 0.004), (max(x, x - sgn * 0.01), c.belt - 0.04, z + 0.004), 1.0)
                    s.rod(CHROME, (x, c.belt - 0.16, z + 0.08), (x + sgn * 0.02, c.belt - 0.16, z + 0.2), 0.011, 4)
                s.box(CHROME, (sgn * (c.half + 0.002) - 0.006, c.belt - 0.03, c.cowl + 0.02), (sgn * (c.half + 0.002) + 0.006, c.belt - 0.012, c.tail - 0.15), 1.0)
        if c.spare and c.kind != 'coupe': s.add(wheel_shape(c), at=(0, 0.83, c.tail + 0.1), degrees=90)
        tz = c.tail + 0.06; s.box(TAIL, (-0.62, 0.72, tz), (-0.54, 0.8, tz + 0.03), 1.0); s.quad(SIGNS, (-0.5, 0.56, tz + 0.2), (-0.16, 0.56, tz + 0.2), (-0.16, 0.73, tz + 0.2), (-0.5, 0.73, tz + 0.2), signs.uv('plate')) if False else None
        if c.kind == 'coupe':     # A sloping deck behind the cabin.
            s.grid(body, [[(x, y, z) for x, z in ring(z1 - 0.35, c.tail + g, h, 0.3, n)] for y, h, g in ((c.belt - 0.02, c.half - 0.012, 0.0), (c.belt + 0.04, c.half - 0.1, -0.04), (c.belt + 0.08, 0.25, -0.35))], close=True, inside=(0, 0.8, 1.0)); s.flat(body, -0.25, z1 - 0.2, 0.25, c.tail - 0.35, c.belt + 0.08, 1.0)
        if c.siren: s.lathe(CHROME, [(c.top, 0.07), (c.top + 0.05, 0.07)], 10, (0, 0, c.cowl + 0.5)); s.lathe(TAIL, [(c.top + 0.05, 0.06), (c.top + 0.14, 0.055), (c.top + 0.17, 0.0)], 10, (0, 0, c.cowl + 0.5))
        if c.sign:
            for sgn in (-1, 1):
                x = sgn * (c.half + 0.016); w = 0.62; h = w / signs.shape(c.sign); z = c.cowl + 0.75; q = [(x, c.belt - 0.42, z + w / 2 * sgn), (x, c.belt - 0.42, z - w / 2 * sgn), (x, c.belt - 0.42 + h, z - w / 2 * sgn), (x, c.belt - 0.42 + h, z + w / 2 * sgn)]
                s.quad(SIGNS, *q, signs.uv(c.sign))
    def cab(self, s, body, fine):
        """Of a lorry: a short cabin, upright."""
        c = self; z1 = c.cowl + 1.3; n = 3 if fine else 2
        s.grid(body, [[(x, y, z) for x, z in ring(c.cowl, z1, h, 0.08, n)] for y, h in ((c.sill, c.half - 0.02), (c.belt, c.half))], close=True, inside=(0, 0.8, 0.2))
        s.grid(GLASS, [[(x, y, z) for x, z in ring(c.cowl + 0.1 + f, z1, h - 0.008, 0.06, n)] for y, h, f in ((c.belt, c.half, 0), (c.header, c.half - 0.03, c.rake))], close=True, inside=(0, 1.3, 0.2))
        roof = Material('paintroof', colour=c.colour, rough=0.3, metal=0.25, two_sided=True)
        s.box(roof, (-c.half + 0.01, c.header, c.cowl + 0.02), (c.half - 0.01, c.header + 0.09, z1 + 0.02), 1.0); s.box(body, (-c.half + 0.03, c.belt, z1 - 0.03), (c.half - 0.03, c.header, z1), 1.0, 'tb')
        for sgn in (-1, 1):
            for z, w in ((c.cowl + 0.14 + c.rake / 2, 0.1), (z1 - 0.06, 0.12)): x = sgn * (c.half - 0.012); s.box(body, (min(x, x + sgn * 0.02), c.belt, z - w / 2), (max(x, x + sgn * 0.02), c.header, z + w / 2), 1.0, 'tb')
        s.box(SEAT, (-c.half + 0.1, c.sill + 0.03, c.cowl + 0.6), (c.half - 0.1, c.sill + 0.36, c.cowl + 1.05), 0.8, 'b'); s.box(SEAT, (-c.half + 0.1, c.sill + 0.3, c.cowl + 1.05), (c.half - 0.1, c.belt + 0.1, c.cowl + 1.2), 0.8, 'b')
        s.box(UNDER, (-c.half + 0.05, c.sill - 0.02, c.cowl + 0.05), (c.half - 0.05, c.sill, z1 - 0.05), 1.0); s.box(BLACK, (-c.half + 0.06, c.belt - 0.3, c.cowl + 0.04), (c.half - 0.06, c.belt - 0.02, c.cowl + 0.16), 1.0); cockpit.column(s, c, BLACK)
    def load(self, s, fine):
        c = self; z0, z1 = c.cowl + 1.38, c.zr + c.bed; w = 0.95; y = 0.72
        s.box(WOOD, (-w, y - 0.08, z0), (w, y, z1), 1.5); s.box(UNDER, (-0.42, 0.5, z0), (0.42, y - 0.08, z1 - 0.1), 1.0)
        if c.kind == 'van':
            van = paint('paint', c.colour); s.box(van, (-w, y, z0), (w, c.header + 0.12, z1), 2.0, 'b')
            for sgn in (-1, 1):
                if c.sign: x = sgn * (w + 0.004); ww = 1.9; h = ww / signs.shape(c.sign); zz = (z0 + z1) / 2; s.quad(SIGNS, (x, 1.3, zz + ww / 2 * sgn), (x, 1.3, zz - ww / 2 * sgn), (x, 1.3 + h, zz - ww / 2 * sgn), (x, 1.3 + h, zz + ww / 2 * sgn), signs.uv(c.sign))
            return
        for sgn in (-1, 1):     # Stakes and rails.
            for k in range(6 if fine else 2): z = z0 + 0.06 + k * (z1 - z0 - 0.12) / (5 if fine else 1); s.box(WOOD, (sgn * w - 0.03, y, z - 0.03), (sgn * w + 0.03, y + 0.62, z + 0.03), 1.0, 'b')
            for h in (0.2, 0.5): s.box(WOOD, (sgn * w - 0.015, y + h, z0), (sgn * w + 0.015, y + h + 0.1, z1), 1.5)
        for h in (0.2, 0.5): s.box(WOOD, (-w, y + h, z0 - 0.015), (w, y + h + 0.1, z0 + 0.015), 1.5)
        R = c.radius + 0.09      # Plain mudguards over the rear wheels.
        for sgn in (-1, 1): s.grid(BLACK, [[(sgn * x, c.radius + R * math.sin(a), c.zr + R * math.cos(a)) for x in (c.track - 0.14, c.track + 0.16)] for a in np.linspace(math.radians(170), math.radians(10), 8 if fine else 4)], inside=(0, 0, c.zr))

def wheel_shape(c):
    s, r, w = Shape(), c.radius, 0.07
    s.lathe(RUBBER, [(-w, r - 0.08), (-w, r - 0.035), (-w + 0.02, r - 0.005), (0, r), (w - 0.02, r - 0.005), (w, r - 0.035), (w - 0.005, r - 0.08)], 14, axis='x', metres=0.5)
    s.lathe(paint('rim', c.wheels, 0.35), [(w - 0.005, r - 0.08), (0.03, r - 0.09), (0.035, 0.2), (0.03, 0.1)], 14, axis='x'); s.lathe(CHROME, [(0.03, 0.105), (0.07, 0.09), (0.095, 0.05), (0.1, 0.0)], 10, axis='x')
    return s

MODELS = {
    # name: (what it is, the colours it comes in, top speed m/s, how fast it gets there, mass, what it says of itself)
    'Marlow': (dict(), {'Maroon': (0.2, 0.03, 0.04), 'Green': (0.04, 0.1, 0.07), 'Blue': (0.03, 0.06, 0.14), 'Black': (0.02, 0.02, 0.022), 'Sand': (0.42, 0.36, 0.25)}, 29, 4.2, 1350),
    'Lark': (dict(kind='coupe', wheelbase=2.6, tail=1.5, pillars=(), hood=(0.32, 1.17, 0.54, 1.24), top=1.68, header=1.55, white=True), {'Cream': (0.6, 0.52, 0.36), 'Red': (0.4, 0.03, 0.03), 'Grey': (0.2, 0.22, 0.24)}, 32, 4.8, 1150),
    'Comet': (dict(kind='roadster', wheelbase=2.7, tail=1.85, hood=(0.3, 1.08, 0.5, 1.14), belt=0.98, half=0.62, cowl=-0.2, nose=0.34, white=True, wheels=(0.5, 0.04, 0.03), spare=False), {'Silver': (0.5, 0.52, 0.55), 'Blue': (0.05, 0.12, 0.35)}, 40, 6.5, 950),
    'Regent': (dict(wheelbase=3.25, tail=1.95, cowl=-0.35, nose=0.34, hood=(0.36, 1.24, 0.6, 1.3), half=0.73, pillars=(0.5, 1.3), white=True, lamp=0.125, fenders=(0.015, 0.015, 0.02)), {'Black': (0.02, 0.02, 0.022), 'Wine': (0.16, 0.02, 0.05), 'Ivory': (0.62, 0.58, 0.48)}, 35, 5.0, 1900),
    'Delmar': (dict(wheelbase=2.55, tail=1.45, top=1.86, header=1.72, belt=1.14, half=0.66, hood=(0.3, 1.14, 0.5, 1.22), nose=0.26, radius=0.4, wheels=(0.05, 0.05, 0.05), pillars=(0.4, 0.98)), {'Black': (0.02, 0.02, 0.022), 'Green': (0.05, 0.09, 0.05), 'Brown': (0.14, 0.08, 0.04)}, 24, 3.2, 1100),
    'Sovereign': (dict(wheelbase=3.6, tail=2.2, cowl=-0.45, nose=0.38, hood=(0.38, 1.26, 0.62, 1.32), half=0.75, pillars=(0.55, 1.45), white=True, lamp=0.13, fenders=(0.012, 0.012, 0.016)), {'Black': (0.02, 0.02, 0.022), 'Navy': (0.02, 0.04, 0.1), 'Silver': (0.5, 0.52, 0.55)}, 36, 4.6, 2300),
    'Wren': (dict(kind='roadster', wheelbase=2.35, tail=1.4, half=0.58, belt=0.95, hood=(0.28, 1.02, 0.46, 1.08), cowl=-0.25, radius=0.36, wheels=(0.6, 0.55, 0.4)), {'Red': (0.45, 0.04, 0.03), 'Yellow': (0.6, 0.45, 0.06), 'Green': (0.05, 0.16, 0.08)}, 31, 5.0, 800),
    'Baron': (dict(kind='coupe', wheelbase=3.0, tail=1.55, cowl=-0.15, nose=0.36, hood=(0.34, 1.16, 0.56, 1.22), top=1.64, header=1.52, pillars=(), white=True, half=0.7, lamp=0.12), {'Black': (0.02, 0.02, 0.022), 'Wine': (0.16, 0.02, 0.05), 'Cream': (0.6, 0.52, 0.36)}, 38, 5.8, 1500),
    'Harrow': (dict(kind='roadster', wheelbase=3.0, tail=1.9, half=0.68, belt=1.0, hood=(0.32, 1.1, 0.52, 1.16), cowl=-0.3, wheels=(0.55, 0.5, 0.4)), {'Green': (0.05, 0.12, 0.07), 'Tan': (0.4, 0.3, 0.18), 'Blue': (0.04, 0.07, 0.16)}, 30, 4.4, 1250),
    'Calder': (dict(wheelbase=3.05, tail=1.8, cowl=-0.38, nose=0.32, hood=(0.35, 1.22, 0.58, 1.28), half=0.71, pillars=(0.48, 1.2), lamp=0.115), {'Grey': (0.2, 0.21, 0.23), 'Black': (0.02, 0.02, 0.022), 'Plum': (0.14, 0.04, 0.1)}, 32, 4.6, 1600),
    'Tolland': (dict(kind='truck', wheelbase=2.9, radius=0.4, track=0.74, bed=0.7, half=0.68, header=1.7, hood=(0.33, 1.18, 0.55, 1.24), cowl=-0.55, sill=0.46, belt=1.1), {'Blue': (0.05, 0.09, 0.16), 'Brown': (0.16, 0.09, 0.05), 'Grey': (0.22, 0.22, 0.2)}, 25, 3.6, 1500),
    # Those of which there are one or two in the whole town: built to be fast and nothing else.
    'Ardent': (dict(kind='coupe', wheelbase=3.1, tail=1.5, cowl=-0.05, nose=0.42, hood=(0.33, 1.1, 0.55, 1.16), top=1.56, header=1.45, pillars=(), white=True, half=0.7, lamp=0.12, rake=0.12, wheels=(0.6, 0.6, 0.62)), {'Silver': (0.55, 0.57, 0.6), 'Black': (0.02, 0.02, 0.022)}, 52, 9.0, 1400),
    'Vandal': (dict(kind='roadster', wheelbase=2.5, tail=1.3, half=0.58, belt=0.92, hood=(0.3, 1.04, 0.5, 1.1), cowl=-0.1, nose=0.36, radius=0.4, wheels=(0.7, 0.1, 0.08), spare=False), {'Black': (0.02, 0.02, 0.022), 'Flame': (0.5, 0.12, 0.02)}, 48, 10.0, 850),
    'Brannock': (dict(kind='roadster', wheelbase=2.95, tail=1.45, half=0.54, belt=0.88, hood=(0.28, 0.96, 0.44, 1.0), cowl=0.05, nose=0.46, radius=0.41, wheels=(0.75, 0.72, 0.6), spare=False, lamp=0.09), {'Red': (0.5, 0.03, 0.02), 'White': (0.7, 0.7, 0.66)}, 62, 12.0, 900),
    'Cab': (dict(colour=(0.62, 0.42, 0.04), sign='taxi', wheels=(0.6, 0.4, 0.04)), {'Yellow': (0.62, 0.42, 0.04)}, 29, 4.2, 1350),
    'Patrol': (dict(siren=True, sign='policecar', wheels=(0.02, 0.02, 0.02)), {'Black': (0.018, 0.02, 0.03)}, 34, 5.2, 1400),
    'Pursuit': (dict(siren=True, sign='policecar', wheelbase=3.2, tail=1.9, cowl=-0.36, nose=0.36, hood=(0.36, 1.24, 0.6, 1.3), half=0.73, pillars=(0.5, 1.28), lamp=0.125, wheels=(0.02, 0.02, 0.02), fenders=(0.4, 0.4, 0.38)),
                {'Black': (0.018, 0.02, 0.03)}, 43, 7.2, 1750),
    'Trooper': (dict(siren=True, sign='policecar', wheelbase=3.55, tail=2.15, cowl=-0.45, nose=0.38, hood=(0.38, 1.26, 0.62, 1.32), half=0.75, pillars=(0.55, 1.42), lamp=0.13, wheels=(0.02, 0.02, 0.02), fenders=(0.02, 0.02, 0.024)),
                {'Blue': (0.03, 0.05, 0.12)}, 47, 7.6, 2150),
    'Hauler': (dict(kind='truck', wheelbase=3.4, radius=0.44, track=0.78, bed=1.1, half=0.72, header=1.78, hood=(0.36, 1.25, 0.6, 1.3), cowl=-0.75, nose=0.3, sill=0.5, belt=1.16, lamp=0.1), {'Green': (0.06, 0.13, 0.09), 'Red': (0.3, 0.05, 0.04), 'Grey': (0.2, 0.2, 0.2)}, 21, 2.6, 2600),
    'Parcel': (dict(kind='van', wheelbase=3.0, radius=0.42, track=0.76, bed=0.9, half=0.72, header=1.76, hood=(0.35, 1.22, 0.58, 1.28), cowl=-0.6, sill=0.48, belt=1.14, sign='bakery'), {'Cream': (0.6, 0.55, 0.42), 'Blue': (0.06, 0.1, 0.2)}, 23, 3.0, 2000),
}
def dents(front, rear, half):
    """What a car looks like after it has run into something: its front pushed in, its tail, either side. Four forms of
    the same body, each as bad as it gets; the game gives a car as much of each as the knocks it took.

    @param front, rear Where the body ends before and behind, along z; it looks to -z. @param half Half its width."""
    def crumple(p, a, b, c):      # Tin does not fold evenly: a little more here, a little less there, the same at every making.
        h = np.sin(p[:, 0] * a + p[:, 1] * b + p[:, 2] * c) * 43758.5453; return h - np.floor(h) - 0.5
    def end(p, at, sgn):          # sgn 1: the front is pushed back; -1: the tail is pushed in.
        q = p.copy(); t = np.clip(1.0 - sgn * (p[:, 2] - at) / 1.15, 0, 1); t = t * t * (3 - 2 * t)
        q[:, 2] += sgn * t * (0.4 + 0.24 * crumple(p, 37.1, 91.7, 53.3)); q[:, 0] += t * 0.14 * crumple(p, 61.3, 17.9, 71.1); q[:, 1] -= t * 0.07 * (p[:, 1] > 0.75) - t * 0.05 * crumple(p, 23.3, 47.1, 13.7)
        return q
    def side(p, sgn):             # sgn -1: the left side, which is at -x; 1 the right.
        q = p.copy(); middle = (front + rear) / 2; t = np.clip((sgn * p[:, 0] - half * 0.3) / (half * 0.7), 0, 1) * np.exp(-((p[:, 2] - middle) / 1.25) ** 2) * (p[:, 1] < 1.45)
        q[:, 0] -= sgn * t * (0.2 + 0.14 * crumple(p, 43.7, 29.3, 83.9)); q[:, 2] += t * 0.08 * crumple(p, 19.1, 67.3, 31.7)
        return q
    return {'Front': lambda p: end(p, front, 1), 'Rear': lambda p: end(p, rear, -1), 'Left': lambda p: side(p, -1), 'Right': lambda p: side(p, 1)}

def doors(car, body):
    """The front doors of a car, cut out of it. @return The body without them, the two doors, each with its hinge at the
    origin, and where the hinge of the left one is: the right one's is across from it.

    The body itself stays whole: a car on the road is drawn as one piece, and only while somebody gets in or out does
    the game put this one in its place, with the doors beside it."""
    open_ = Shape(); open_.parts = {m: list(soups) for m, soups in body.parts.items()}; open_.shapes = body.shapes
    long = 1.12 if car.kind == 'truck' else 0.98 if not car.pillars else car.pillars[0] + 0.3; z0, z1 = car.cowl + 0.112, car.cowl + min(long, 1.12)
    top = car.belt - 0.002 if car.kind == 'roadster' else car.header - 0.012; low = car.sill + 0.035; out = car.half + 0.06; inner = car.half - 0.088; leaves = []
    for sgn in (-1, 1):
        box = sorted((sgn * out, sgn * inner)); leaf = open_.cut((box[0], low, z0), (box[1], top, z1), leave=('enamel', 'wings', 'seat', 'rubber', 'lens', 'bed', 'taillens'))
        # Its edge, which one sees as it stands open: between the tin outside and the leather inside.
        for z in (z0, z1): x = sorted((sgn * (car.half - 0.002), sgn * (car.half - 0.036))); leaf.box(UNDER, (x[0], low, z - 0.006 * (z == z1)), (x[1], car.belt - 0.012, z + 0.006 * (z == z0)), 1.0)
        leaves.append(leaf.moved((sgn * car.half, 0.0, z0)))
    return open_, leaves, (-car.half, z0)

def make():
    """@return For each model what a scene needs to put it together."""
    # The plain materials of all cars are one, by a palette: see `Palette`. So the models are saved last, when it is written.
    made, palette, later = {}, Palette('Palettes/Cars'), []
    cockpit.picture(); cockpit.wet(); cockpit.clear(); cockpit.arms('Emil'); later += [(cockpit.shade(), 'Cars/Shade'), (cockpit.under(), 'Cars/Under'), (palette.flatten(cockpit.steering()), 'Cars/Steer'), (palette.flatten(cockpit.wiper()), 'Cars/Wiper'), (palette.flatten(cockpit.needle(cockpit.SPEED[1] * cockpit.PLATE[0] * 0.8)), 'Cars/NeedleLong'), (palette.flatten(cockpit.needle(cockpit.FUEL[1] * cockpit.PLATE[0] * 0.8)), 'Cars/NeedleShort')]
    for name, (what, colours, speed, pull, mass) in MODELS.items():
        for tint, colour in colours.items():
            car = Car(**{**what, 'colour': colour}); kind = 'truck' if car.kind == 'van' else car.kind; van = car.kind == 'van'; car.kind = 'truck' if van else car.kind
            if van: car.load_kind = 'van'
            body = car.body(True) if not van else van_body(car, True)
            body.shapes = dents(car.zf - car.nose - 0.25, (car.zr + car.bed + 0.15) if car.kind == 'truck' else car.tail + 0.4, car.half); later.append((palette.flatten(body), f'Cars/{name}{tint}')); without, leaves, hinge = doors(car, body)
            later += [(palette.flatten(without), f'Cars/{name}{tint}Open')] + [(palette.flatten(leaf), f'Cars/{name}{tint}Door{side}') for leaf, side in zip(leaves, 'LR')]
            far = car.body(False) if not van else van_body(car, False); later.append((palette.flatten(far, True), f'Cars/{name}{tint}Far'))
        view = Car(**what); sits, size = cockpit.seat_of(view); later.append((palette.flatten(cockpit.inside(view)), f'Cars/{name}Inside'))
        if view.kind != 'roadster': later.append((cockpit.drops(view), f'Cars/{name}Drops'))
        later.append((palette.flatten(wheel(f'{name}Wheel', car.wheels, car.radius, 0.14 if car.kind != 'truck' else 0.2, car.white, car.kind != 'truck')), f'Cars/{name}Wheel'))
        made[name] = dict(colours=list(colours), speed=speed, pull=pull, mass=mass, wheelbase=car.wheelbase, track=car.track, radius=car.radius, front=car.zf - car.nose - 0.25, rear=(car.zr + car.bed + 0.15) if car.kind == 'truck' else car.tail + 0.4,
                          half=car.half, eyes=cockpit.eyes_of(view), hub=tuple(cockpit.hub_of(view)), plate=tuple(cockpit.plate_of(view)), glass=(view.header, view.cowl + 0.1 + view.rake, math.degrees(math.atan2(view.rake, view.header - view.belt))) if view.kind != 'roadster' else None, size=size, sill=car.sill, belt=car.belt, top=car.top if car.kind not in ('roadster',) else car.belt + 0.4, cowl=car.cowl, seat=(-0.33, sits - 0.02, car.cowl + 0.72), triangles=body.triangles(), far=far.triangles(), hinge=hinge)
    palette.write()
    for shape, name in later: shape.save(name)
    return made
def van_body(car, fine):
    car.kind = 'truck'; original = car.load
    def load(s, fine_): car.kind = 'van'; original(s, fine_); car.kind = 'truck'
    car.load = load; s = car.body(fine); car.load = original
    return s
