"""What a car is like for the one who sits in it: seen only when the picture is taken from inside.

The body of a car is made to be looked at from the street: its pillars and its roof have no inner side, and the board
before the driver is a black box. `inside` is laid into it for as long as somebody looks out of it: a board of walnut with
dials, pillars, a ceiling of cloth, a mirror, levers. The wheel is a thing of its own, which every car has and which turns.
"""
import json, math, struct
import numpy as np
from .project import ASSETS, sidecar, write_if_new
from .shapes import Material, Shape

BOARD = Material('board', 'Cars/board', glow=(1.0, 0.86, 0.62))      # The veneer in its upper half, the instruments in the lower.
CEILING = Material('ceiling', colour=(0.3, 0.235, 0.16), rough=0.95)
TRIM = Material('trim', colour=(0.085, 0.05, 0.03), rough=0.6)
SHINE = Material('chrome', colour=(0.78, 0.78, 0.8), rough=0.14, metal=1.0)
GRIP = Material('grip', colour=(0.02, 0.018, 0.017), rough=0.35)
MIRROR = Material('mirror', colour=(0.62, 0.66, 0.7), rough=0.04, metal=1.0)
RIM = 0.2                  # Of the wheel one steers with.
SPEED, FUEL = (0.5, 0.115), (0.205, 0.078)      # Where on the plate a dial is, along it, and its radius: shares of the plate's width.
PLATE = (0.46, 0.46 * 0.27)                     # The plate the dials are on, in metres.
SWEEP = 120.0              # A needle goes from so many degrees left of straight up to as many right of it, as that of the head-up dial does.

def picture():
    """The board: veneer, and under it the plate with its dials, whose figures light up when the lamps of the street do."""
    from PIL import Image, ImageDraw, ImageFont
    from .pictures import store
    wide, high = 1024, 512; rng = np.random.default_rng(31); y, x = np.mgrid[0:high, 0:wide].astype(float)
    # Walnut, cut so that its rings lie as flames: a sine of a bent place, with fine pores along it.
    bent = y * 0.045 + 5.2 * np.exp(-((x - wide / 2) / 230) ** 2) * np.cos(y * 0.004) + 0.9 * np.sin(x * 0.011 + 1.3) + 0.35 * np.sin(x * 0.037 + y * 0.01)
    grain = 0.5 + 0.5 * np.sin(bent * 5.1) * np.sin(bent * 1.7 + 0.6); pores = np.repeat(rng.random((high, wide // 16)), 16, 1); pores = (pores > 0.93) * 0.12
    base = np.array((0.25, 0.115, 0.05)) + (np.array((0.44, 0.235, 0.115)) - np.array((0.25, 0.115, 0.05))) * grain[..., None] ** 1.4 - pores[..., None]
    im = Image.fromarray((np.clip(base, 0, 1) * 255).astype(np.uint8)); lit = Image.new('RGB', (wide, high)); d, e = ImageDraw.Draw(im), ImageDraw.Draw(lit)
    font = lambda n: ImageFont.truetype(str(ASSETS / 'Fonts' / 'BebasNeue-Regular.ttf'), n); foot = high // 2; tall = round(wide * PLATE[1] / PLATE[0]); foot = high - tall
    d.rectangle((0, foot, wide, high), (46, 43, 40)); d.rounded_rectangle((8, foot + 8, wide - 8, high - 8), 56, (28, 26, 25), (190, 186, 178), 7); d.rounded_rectangle((24, foot + 24, wide - 24, high - 24), 42, None, (96, 92, 86), 2)
    middle = foot + tall / 2
    def dial(at, radius, ticks, name, large):
        cx, r = at * wide, radius * wide; box = lambda q: (cx - q, middle - q, cx + q, middle + q)
        d.ellipse(box(r), (206, 202, 194)); d.ellipse(box(r - 8), (120, 116, 110)); d.ellipse(box(r - 12), (226, 214, 184)); e.ellipse(box(r - 12), (112, 82, 44))
        n = len(ticks)
        for k, word in enumerate(ticks):
            a = math.radians(-SWEEP + 2 * SWEEP * k / (n - 1)); p = lambda q: (cx + q * math.sin(a), middle - q * math.cos(a)); d.line((p(r - 14), p(r - (34 if word else 24))), (24, 20, 16), 5 if word else 3); e.line((p(r - 14), p(r - (34 if word else 24))), (20, 14, 8), 5 if word else 3)
            if word:
                for one, ink in ((d, (24, 20, 16)), (e, (16, 11, 6))): one.text(p(r - (54 if large else 46)), word, ink, font(34 if large else 22), anchor='mm')
        for one, ink in ((d, (96, 30, 20)), (e, (50, 14, 6))): one.text((cx, middle + r * 0.46), name, ink, font(24 if large else 18), anchor='mm')
    dial(*SPEED, [str(v) if v % 20 == 0 else '' for v in range(0, 101, 10)], 'MILES', True); dial(*FUEL, ['E', '', '', '', 'F'], 'PETROL', False); dial(0.795, FUEL[1], ['0', '', '40', '', '80'], 'OIL', False)
    for at in (0.075, 0.925): d.ellipse((at * wide - 17, middle - 17, at * wide + 17, middle + 17), (24, 22, 21), (196, 192, 184), 5)      # The key and the lighter.
    store('Cars/board.jpg', np.asarray(im) / 255.0, quality=92); store('Cars/board_e.jpg', np.asarray(lit) / 255.0, quality=92)
    orm = np.zeros((high, wide, 3)); orm[..., 0] = 1.0; orm[..., 1] = 0.24; orm[foot:, :, 1] = 0.4; store('Cars/board_orm.jpg', orm, quality=95)

def seat_of(car):
    """@return How high the driver sits, and how large a driver there is room for: under a low roof both are less."""
    usual = car.sill + 0.07
    if car.kind == 'roadster': return usual, 1.0
    room = (car.header + 0.09 if car.kind in ('truck', 'van') else car.top) - 0.03; y = max(min(usual, room - 1.28), car.sill - 0.02)
    return y, min(1.0, (room - y) / 1.28)
def wall_of(car):
    """@return Where the glass of the cabin ends behind: of a coupe behind its one seat, with a deck after it."""
    return car.cowl + 1.3 if car.kind in ('truck', 'van') else car.tail - 0.02 if car.kind != 'coupe' else max(car.tail - 0.75, min(car.cowl + 1.22, car.tail - 0.45))
def hub_of(car): y, size = seat_of(car); return np.array((-0.33, y + 0.6 * size, car.cowl + 0.72 - 0.405 * size))
def eyes_of(car):
    """Behind the driver's own: a car of these is short, and with the eyes where they are one would see neither board nor wheel."""
    y, size = seat_of(car); high = y + 0.99 if car.kind == 'roadster' else min(y + 0.99, car.header - 0.17); return (-0.33, high, car.cowl + 0.94 if car.kind == 'roadster' else min(car.cowl + 0.94, wall_of(car) - (0.02 if car.kind in ('truck', 'van') else car.back) - 0.14))
TILT = math.degrees(math.asin(0.644))      # How far the wheel leans back from standing.
WAY, UP = np.array((0.0, 0.644, 0.765)), np.array((0.0, 0.765, -0.644))      # Along its column to the driver, and up its face.

def column(s, car, material):
    """What holds the wheel, which stays with the body."""
    hub = hub_of(car); s.rod(material, hub - WAY * 0.3, hub - WAY * 0.02, 0.02, 6)

def steering():
    """The wheel, its hub at the origin, its face to +Z and its top at +Y."""
    s = Shape(); n = 24; p = lambda a, r=RIM, z=0.0: np.array((r * math.cos(a), r * math.sin(a), z))
    rows = [[p(2 * math.pi * k / n, RIM + 0.013 * math.cos(b), 0.013 * math.sin(b)) for b in np.arange(7) * math.pi / 3] for k in range(n + 1)]; normals = lambda k, b: p(2 * math.pi * k / n, math.cos(b), 0) + np.array((0, 0, math.sin(b)))
    for k in range(n):
        for j in range(6):
            b0, b1 = j * math.pi / 3, (j + 1) * math.pi / 3; q = rows[k][j], rows[k + 1][j], rows[k + 1][j + 1], rows[k][j + 1]; m = normals(k, b0), normals(k + 1, b0), normals(k + 1, b1), normals(k, b1)
            s.soup(GRIP, [q[i] for i in (0, 1, 2, 0, 2, 3)], [m[i] for i in (0, 1, 2, 0, 2, 3)], [(0, 0)] * 6)
    for a in (math.radians(30), math.radians(150), math.radians(270)): s.rod(SHINE, p(a, 0.03, -0.012), p(a, RIM - 0.008, 0.0), 0.008, 5)
    s.lathe(GRIP, [(-0.05, 0.02), (-0.03, 0.045), (0.0, 0.045), (0.008, 0.036)], 14, axis='z'); s.lathe(SHINE, [(0.004, 0.046), (0.01, 0.043), (0.011, 0.034)], 20, axis='z'); s.lathe(GRIP, [(0.008, 0.036), (0.016, 0.024), (0.018, 0.0)], 20, axis='z')      # The button of the horn.
    return s

def plate_of(car):
    """Where the plate with the dials is: its middle, on the board between the two in front, and nearer to the driver."""
    return np.array((0.05, car.hood[3] - 0.125, car.cowl + 0.195))

def inside(car):
    s, c = Shape(), car; closed = c.kind != 'roadster'; truck = c.kind in ('truck', 'van'); w = c.half - 0.045; z0 = c.cowl + 0.1
    # --- the board, with a lip of leather over it
    # It is as high as the bonnet is before the glass, and arched as that is; to both sides of it there is a ledge.
    front = c.cowl + 0.185; low, ledge = c.belt - 0.3, c.belt - 0.02; _, _, wide, top = c.hood; t = np.linspace(0, math.pi, 41)
    ridge = [(float(wide * np.sign(math.cos(a)) * abs(math.cos(a)) ** 0.45), float(0.56 + (top - 0.572) * math.sin(a) ** 0.45)) for a in t]; ridge = [q for q in ridge if q[1] > ledge]; edge = ridge[0][0]
    grain = lambda x, y: ((x + w) / (2 * w), 0.5 - 0.48 * (y - low) / (top - low))
    def veneer(*corners): s.quad(BOARD, *[(x, y, front) for x, y in corners], [grain(*q) for q in corners])
    veneer((-w, low), (w, low), (w, ledge), (-w, ledge)); s.quad(TRIM, (-w, low - 0.05, front - 0.05), (w, low - 0.05, front - 0.05), (w, low, front), (-w, low, front))
    for (xa, ya), (xb, yb) in zip(ridge, ridge[1:]): veneer((xb, ledge), (xa, ledge), (xa, ya), (xb, yb))
    s.grid(TRIM, [[(x, y + up, z) for x, y in ridge] for up, z in ((-0.024, front + 0.004), (-0.014, front + 0.024), (0.002, front + 0.016), (0.012, front - 0.03), (0.014, z0 + 0.012))], inside=(0, low, front))
    for sgn in (-1, 1): x = sorted((sgn * (edge - 0.01), sgn * w)); s.box(TRIM, (x[0], ledge - 0.03, z0 - 0.02), (x[1], ledge + 0.012, front + 0.02), 1.0)
    mid = plate_of(c); a, b = PLATE[0] / 2, PLATE[1] / 2; k = 1.0 - PLATE[1] / PLATE[0] * 2.0; z = mid[2]
    s.quad(BOARD, (mid[0] - a, mid[1] - b, z), (mid[0] + a, mid[1] - b, z), (mid[0] + a, mid[1] + b, z), (mid[0] - a, mid[1] + b, z), ((0, 1), (1, 1), (1, k), (0, k))); s.box(SHINE, (mid[0] - a - 0.004, mid[1] - b - 0.004, front - 0.01), (mid[0] + a + 0.004, mid[1] + b + 0.004, z - 0.002), 1.0, 'n')
    # The lid of the box for gloves, two knobs, the levers.
    s.box(SHINE, (0.4, c.belt - 0.1, front), (0.46, c.belt - 0.09, front + 0.012), 1.0)
    for x in (-0.52, -0.46): s.lathe(GRIP, [(0.0, 0.006), (0.02, 0.006), (0.024, 0.014), (0.036, 0.012), (0.038, 0.0)], 8, (x, c.belt - 0.12, front), axis='z')
    floor = c.sill + 0.03; foot = np.array((-0.02, floor, c.cowl + 0.36)); knob = np.array((-0.03, floor + 0.42, c.cowl + 0.5)); s.rod(SHINE, foot, knob, 0.009, 6); s.lathe(GRIP, [(-0.022, 0.0), (-0.014, 0.017), (0.0, 0.023), (0.014, 0.017), (0.022, 0.0)], 10, knob); s.lathe(TRIM, [(0.0, 0.06), (0.03, 0.05), (0.07, 0.014)], 10, foot)
    s.rod(SHINE, (0.08, floor, c.cowl + 0.42), (0.08, floor + 0.3, c.cowl + 0.56), 0.008, 5); s.rod(GRIP, (0.08, floor + 0.26, c.cowl + 0.541), (0.08, floor + 0.36, c.cowl + 0.588), 0.013, 6)
    if not closed: return s
    # --- the frame of the glass, the ceiling, the mirror
    rake, tip = c.rake, c.half - (0.03 if truck else 0.06); y0, y1 = c.belt, c.header; back = wall_of(c) - (0.03 if truck else c.back + 0.1)
    for sgn in (-1, 1):
        for (za, zb), wide in (((z0 + 0.07, z0 + rake + 0.07), 0.035), *((((c.cowl + p + 0.3,) * 2, 0.03) for p in (() if truck else c.pillars)))):
            if za > back - 0.1: continue
            s.rod(TRIM, (sgn * (c.half - 0.055), y0 - 0.02, za), (sgn * (tip - 0.04), y1 + 0.03, zb), wide, 6)
        s.box(TRIM, *(lambda x: ((min(x), y1 - 0.02, z0 + rake + 0.02), (max(x), y1 + 0.03, back)))((sgn * (tip - 0.02), sgn * (tip - 0.075))), 1.0)
        # Down the inside of a door: its ledge, the winder of its window, the handle.
        x = sgn * (c.half - 0.075); s.box(TRIM, (min(x, x + sgn * 0.03), y0 - 0.03, z0 + 0.05), (max(x, x + sgn * 0.03), y0 + 0.004, min(back, c.cowl + 1.2)), 1.0)
        s.lathe(SHINE, [(0.0, 0.016), (0.02, 0.012), (0.024, 0.0)], 8, (x - sgn * 0.004, y0 - 0.2, c.cowl + 0.52), axis='x'); s.rod(SHINE, (x - sgn * 0.018, y0 - 0.2, c.cowl + 0.52), (x - sgn * 0.024, y0 - 0.13, c.cowl + 0.56), 0.006, 5)
    s.box(TRIM, (-tip + 0.03, y1 - 0.03, z0 + rake + 0.004), (tip - 0.03, y1 + 0.03, z0 + rake + 0.06), 1.0)
    if truck: over = [(y1 - 0.012, tip - 0.02), (y1 - 0.012, 0.0)]
    else: over = [(y1 + 0.01, tip - 0.03), (y1 + 0.055, tip - 0.05), (c.top - 0.045, tip - 0.14), (c.top - 0.025, 0.0)]
    # Lower at the front, where the roof comes down to the glass.
    line = [(-x, y) for y, x in over] + [(x, y) for y, x in over[-2::-1]]; s.grid(CEILING, [[(x, min(y, most), z) for x, y in line] for z, most in ((z0 + rake + 0.066, c.top - 0.075), (z0 + rake + 0.14, c.top - 0.055), (z0 + rake + 0.34, 9.0), (back, 9.0))], inside=(0, 9.0, (z0 + back) / 2))
    s.quad(CEILING, *[(x, y, z0 + rake + 0.074) for x, y in ((-tip, y1 - 0.01), (tip, y1 - 0.01), (tip, c.top - 0.07), (-tip, c.top - 0.07))]) if not truck else None
    x, y, z = 0.0, y1 - 0.075, z0 + rake + 0.075; s.rod(SHINE, (x, y1 - 0.01, z - 0.02), (x, y + 0.02, z), 0.006, 5); s.box(TRIM, (x - 0.095, y - 0.026, z - 0.012), (x + 0.095, y + 0.026, z), 1.0); s.quad(MIRROR, (x - 0.09, y - 0.021, z + 0.002), (x + 0.09, y - 0.021, z + 0.002), (x + 0.09, y + 0.021, z + 0.002), (x - 0.09, y + 0.021, z + 0.002))
    return s

WIPER, SWING, BLADE = (-0.3, -0.012), 1.15, (0.1, 0.34)      # Where it hangs: across, and under the upper edge of the glass; how far it swings to both sides; and what of its arm wipes.
def wet():
    """Rain on the glass before one, but for what the wiper keeps clear. The picture is 1.3 metres wide and 0.6 high, its upper edge that of the glass."""
    from PIL import Image, ImageDraw, ImageFilter
    from .pictures import store
    wide, high = 1040, 480; k = wide / 1.3; rng = np.random.default_rng(12); light, dark, cover = (Image.new('L', (wide, high)) for _ in range(3)); a, b, c = ImageDraw.Draw(light), ImageDraw.Draw(dark), ImageDraw.Draw(cover)
    for n, least, most, more in ((900, 1.5, 3.2, 1.2), (330, 3.0, 6.5, 1.3), (46, 5.0, 9.0, 5.0)):      # A film of small drops, larger ones, and some that run down.
        for x, y, r, s in zip(rng.random(n) * wide, rng.random(n) * high, rng.uniform(least, most, n), rng.uniform(1.0, more, n)):
            c.ellipse((x - r, y - r * s, x + r, y + r), 150); a.ellipse((x - r * 0.7, y + r * 0.1, x + r * 0.6, y + r * 0.75), 255); b.arc((x - r, y - r * s, x + r, y + r), 180, 360, 255, max(round(r * 0.3), 1))
    y, x = np.mgrid[0:high, 0:wide]; dx, dy = x / k - 0.65 - WIPER[0], y / k + WIPER[1]; far, angle = np.hypot(dx, dy), np.arctan2(dx, dy)
    clear = np.clip((far - BLADE[0] + 0.01) / 0.02, 0, 1) * np.clip((BLADE[1] + 0.01 - far) / 0.02, 0, 1) * np.clip((SWING + 0.02 - np.abs(angle)) / 0.05, 0, 1)
    soft = lambda im, r: np.asarray(im.filter(ImageFilter.GaussianBlur(r)), float) / 255.0; shine, shade, over = soft(light, 0.8), soft(dark, 0.7), soft(cover, 0.7)
    rgba = np.zeros((high, wide, 4)); rgba[..., :3] = np.clip(0.5 + 0.5 * shine - 0.42 * shade, 0.03, 1)[..., None]; rgba[..., 3] = np.clip(over * 0.62 + shine * 0.25, 0, 0.8) * (1 - 0.96 * clear); store('Cars/drops.png', rgba, wrapMode='Clamp')
def drops(car):
    s = Shape(); w = car.half - 0.1; tall = math.hypot(car.header - car.belt, car.rake); z = car.cowl + 0.112; u, v = w / 1.3, tall / 0.6
    s.quad(Material('drops', 'Cars/drops', rough=0.15, alpha='BLEND', ext='.png'), (-w, car.belt, z), (w, car.belt, z), (w, car.header, z + car.rake), (-w, car.header, z + car.rake), ((0.5 - u, v), (0.5 + u, v), (0.5 + u, 0), (0.5 - u, 0))); return s

def shade():
    """The dark there is on the ground right under what stands on it, whatever the light: one metre by one, softer to its edge."""
    from .pictures import store
    n = 128; y, x = np.mgrid[0:n, 0:n]; x, y = np.abs((x + 0.5) / n * 2 - 1), np.abs((y + 0.5) / n * 2 - 1); inner = 0.52
    far = np.hypot(np.maximum(x - inner, 0), np.maximum(y - inner, 0)) / (0.97 - inner); fall = np.clip(1 - far, 0, 1); rgba = np.zeros((n, n, 4)); rgba[..., 3] = 0.78 * fall * fall * (3 - 2 * fall); store('Cars/shade.png', rgba, wrapMode='Clamp')
    s = Shape(); s.quad(Material('shade', 'Cars/shade', rough=1.0, alpha='BLEND', ext='.png'), (-0.5, 0, 0.5), (0.5, 0, 0.5), (0.5, 0, -0.5), (-0.5, 0, -0.5), ((0, 1), (1, 1), (1, 0), (0, 0))); return s
def under():
    """The same under somebody on his feet: round, and gone well before its edge, so that no corner of it is ever seen."""
    from .pictures import store
    n = 128; y, x = np.mgrid[0:n, 0:n]; far = np.hypot((x + 0.5) / n * 2 - 1, (y + 0.5) / n * 2 - 1); fall = np.clip(1 - far / 0.96, 0, 1); rgba = np.zeros((n, n, 4)); rgba[..., 3] = 0.72 * fall ** 1.5; store('Cars/under.png', rgba, wrapMode='Clamp')
    s = Shape(); s.quad(Material('under', 'Cars/under', rough=1.0, alpha='BLEND', ext='.png'), (-0.5, 0, 0.5), (0.5, 0, 0.5), (0.5, 0, -0.5), (-0.5, 0, -0.5), ((0, 1), (1, 1), (1, 0), (0, 0))); return s
def wiper():
    """The arm that hangs from over the glass, and its blade; the pin it turns on is at the origin, and it hangs down."""
    s = Shape(); s.lathe(SHINE, [(-0.01, 0.0), (-0.01, 0.014), (0.01, 0.014), (0.012, 0.0)], 8, axis='z'); s.rod(GRIP, (0, 0, 0), (0, -0.2, 0), 0.004, 4); s.box(GRIP, (-0.005, -0.34, -0.004), (0.005, -0.1, 0.004), 1.0); return s

def needle(long):
    s = Shape(); red = Material('needle', colour=(0.35, 0.02, 0.01), rough=0.5, glow=(0.5, 0.05, 0.02)); s.quad(red, (-0.0022, -long * 0.22, 0), (0.0022, -long * 0.22, 0), (0.0008, long, 0), (-0.0008, long, 0)); s.lathe(GRIP, [(0.0, 0.007), (0.002, 0.006), (0.003, 0.0)], 10, axis='z'); return s

def clear():
    """The glass as one looks out through it: next to nothing."""
    path = ASSETS / 'Materials' / 'Pane.cnamaterial'
    write_if_new(path, json.dumps({'formatVersion': 1, 'name': 'Pane', 'diffuseColor': [0.5, 0.56, 0.56], 'metallic': 0.0, 'roughness': 0.1, 'alphaMode': 'BLEND', 'alpha': 0.05, 'doubleSided': True}, indent=2) + '\n'); sidecar(path, 'Material', 'CNA.MaterialImporter')

def arms(name):
    """Somebody's two arms alone, on the same joints as the whole figure: what one sees of oneself."""
    blob = (ASSETS / 'Models' / 'People' / f'{name}.glb').read_bytes(); long = struct.unpack('<I', blob[12:16])[0]; made = json.loads(blob[20:20 + long]); data = blob[28 + long:]
    def read(index, limit=None):
        a = made['accessors'][index]; v = made['bufferViews'][a['bufferView']]; n = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}[a['type']]; t = {5121: 'u1', 5123: '<u2', 5125: '<u4', 5126: '<f4'}[a['componentType']]
        assert v.get('byteStride') in (None, n * np.dtype(t).itemsize); return np.frombuffer(data, t, a['count'] * n, v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, n)
    joints = [made['nodes'][j].get('name', '') for j in made['skins'][0]['joints']]; ours = np.array([any(w in j for w in ('Arm', 'Hand', 'Finger', 'Thumb')) for j in joints]); out = bytearray(data); kept = 0
    # Of the upper arm a hand's length over the elbow: more of it would be before the eyes, and its end in the air.
    bind = read(made['skins'][0]['inverseBindMatrices']).reshape(-1, 4, 4); elbows = np.array([np.linalg.inv(bind[k].T)[:3, 3] for k, j in enumerate(joints) if 'ForeArm' in j]); keep = []
    for number, mesh in enumerate(made['meshes']):
        parts = []
        for part in mesh['primitives']:
            at = part['attributes']; j, w = read(at['JOINTS_0']), read(at['WEIGHTS_0']).astype(float); share = (ours[j] * w).sum(1) / np.maximum(w.sum(1), 1e-9); faces = read(part['indices']).reshape(-1, 3); near = np.linalg.norm(read(at['POSITION'])[:, None] - elbows[None], axis=2).min(1); fore = (np.array(['ForeArm' in q or 'Hand' in q or 'Finger' in q or 'Thumb' in q for q in joints])[j] * w).sum(1) / np.maximum(w.sum(1), 1e-9); fine = (share > 0.55) & ((fore > 0.5) | (near < 0.11)); faces = faces[fine[faces].all(1)]
            if not len(faces): continue
            while len(out) % 4: out.append(0)
            made['bufferViews'].append({'buffer': 0, 'byteOffset': len(out), 'byteLength': faces.size * 4, 'target': 34963}); out += faces.astype('<u4').tobytes(); made['accessors'].append({'bufferView': len(made['bufferViews']) - 1, 'componentType': 5125, 'count': int(faces.size), 'type': 'SCALAR'})
            parts.append({**part, 'indices': len(made['accessors']) - 1}); kept += len(faces)
        if parts: mesh['primitives'] = parts; keep.append(number)
    # What has nothing of an arm goes, and so do the points and pictures only that had.
    where = {old: new for new, old in enumerate(keep)}; made['meshes'] = [made['meshes'][k] for k in keep]
    for node in made['nodes']:
        if 'mesh' in node:
            if node['mesh'] in where: node['mesh'] = where[node['mesh']]
            else: del node['mesh']; node.pop('skin', None)
    small = lean(made, bytes(out)); path = ASSETS / 'Models' / 'People' / f'{name}Arms.glb'; write_if_new(path, small)
    old = json.loads((ASSETS / 'Models' / 'People' / f'{name}.glb.cnaasset').read_text()); sidecar(path, old['type'], old['importer'], old.get('settings')); return kept

def lean(made, data):
    """A GLB of what is still used, and with only the points that a face names."""
    used, blob, views, accessors = {}, bytearray(), [], []
    def raw(view): v = made['bufferViews'][view]; return data[v.get('byteOffset', 0):v.get('byteOffset', 0) + v['byteLength']]
    def put(bytes_, target=None):
        while len(blob) % 4: blob.append(0)
        views.append({'buffer': 0, 'byteOffset': len(blob), 'byteLength': len(bytes_), **({'target': target} if target else {})}); blob.extend(bytes_); return len(views) - 1
    size = {5121: 1, 5123: 2, 5125: 4, 5126: 4}; count = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}
    def take(index, rows=None, target=None):
        key = index, None if rows is None else id(rows)
        if key in used: return used[key]
        a = dict(made['accessors'][index]); step = size[a['componentType']] * count[a['type']]; whole = np.frombuffer(raw(a['bufferView']), 'u1')[a.get('byteOffset', 0):][:a['count'] * step].reshape(-1, step)
        if rows is not None: whole = whole[rows]; a['count'] = len(whole)
        if 'min' in a and a['componentType'] == 5126: f = whole.tobytes(); f = np.frombuffer(f, '<f4').reshape(-1, count[a['type']]); a['min'], a['max'] = f.min(0).tolist(), f.max(0).tolist()
        a.pop('byteOffset', None); a['bufferView'] = put(whole.tobytes(), target); accessors.append(a); used[key] = len(accessors) - 1; return used[key]
    pictures = set(); materials, textures = [], []; keep = {}
    for mesh in made['meshes']:
        for part in mesh['primitives']:
            a = made['accessors'][part['indices']]; faces = np.frombuffer(raw(a['bufferView']), '<u4'); rows, faces = np.unique(faces, return_inverse=True); keep[id(rows)] = rows
            part['attributes'] = {k: take(v, rows, 34962) for k, v in part['attributes'].items()}; accessors.append({'bufferView': put(faces.astype('<u4').tobytes(), 34963), 'componentType': 5125, 'count': int(faces.size), 'type': 'SCALAR'}); part['indices'] = len(accessors) - 1
            materials.append(made['materials'][part['material']]); part['material'] = len(materials) - 1
    for skin in made['skins']: skin['inverseBindMatrices'] = take(skin['inverseBindMatrices'])
    images = []
    def picture_of(ref):
        t = dict(made['textures'][ref['index']]); image = dict(made['images'][t['source']])
        if 'bufferView' in image: image['bufferView'] = put(raw(image['bufferView']))
        images.append(image); t['source'] = len(images) - 1; textures.append(t); ref['index'] = len(textures) - 1
    done = {}
    def walk(node):
        if isinstance(node, dict):
            for k, v in node.items():
                if k.endswith('Texture') and isinstance(v, dict) and 'index' in v:
                    if id(v) not in done: done[id(v)] = True; picture_of(v)
                else: walk(v)
        elif isinstance(node, list):
            for v in node: walk(v)
    materials = json.loads(json.dumps(materials)); walk(materials)
    made.pop('animations', None); made.update(materials=materials, textures=textures, images=images, accessors=accessors, bufferViews=views, buffers=[{'byteLength': len(blob)}])
    if not textures: made.pop('textures'); made.pop('images')
    while len(blob) % 4: blob.append(0)
    head = json.dumps(made, separators=(',', ':')).encode(); head += b' ' * (-len(head) % 4)
    return struct.pack('<4sIII4s', b'glTF', 2, 28 + len(head) + len(blob), len(head), b'JSON') + head + struct.pack('<I4s', len(blob), b'BIN\0') + bytes(blob)
