"""The plan of Port Merrow that one unfolds in the game: drawn from the same numbers the town is built from, in the
manner of the plans a stationer sold in 1931: every block with what is built on it, every street with its name, the
river and its bridges, the lines of the streetcar and the elevated, and the wards of the town in large letters."""
import math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage
from . import city
from .project import DEPS
from .ui import sprite

WEST, NORTH = -40.0, -58.0
EAST, SOUTH = city.SIZE_X + 40.0, city.SIZE_Z + 236.0
WIDE = 1200.0; HIGH = WIDE * (SOUTH - NORTH) / (EAST - WEST)        # As it lies on the window, where the window is 720 high.
PIXELS = 3200; SCALE = PIXELS / (EAST - WEST)                        # Pixels of the picture a metre.
PAPER, INK, STREET, WATER, GREEN = (229, 216, 186), (58, 42, 28), (244, 236, 214), (168, 196, 204), (176, 196, 142)
BUILT = {'O': (214, 196, 190), 'G': (170, 160, 150), 'R': (198, 150, 122), 'S': (212, 176, 118), 'D': (176, 166, 156), 'W': (166, 152, 134), 'T': (204, 142, 132), 'L': (146, 160, 186), 'Y': (164, 134, 104), 'B': (118, 138, 176), 'H': (200, 170, 130), 'C': (150, 140, 150)}
EAST_WEST = ['Northgate', 'Chapel Street', 'Union Street', 'Market Street', 'Orpheum Street', 'Quay Street', 'The Quay']
NORTH_SOUTH = ['Western Ave.', 'Tanner St.', 'Merrow Ave.', 'Park Lane', 'Bell St.', 'Lake Ave.', 'Depot St.', 'West Embankment', 'Island Embankment', 'Exchange Ave.', 'Commerce St.', 'Channel Quay', 'Channel Road', 'Foundry Ave.', 'Ash St.', 'Miller St.', 'Hill Road', 'Kiln St.', 'Tile St.', 'Eastern Ave.']
assert len(NORTH_SOUTH) == city.COLUMNS + 1
def px(x, z): return ((x - WEST) * SCALE, (z - NORTH) * SCALE)
# The other sheet: the lake country north of the town, down to its first streets.
from . import country as lands
RWEST, RNORTH, REAST, RSOUTH = lands.OX, lands.OZ, lands.OX + lands.SIZE, lands.OZ + lands.SIZE + 150.0
RHIGH = 640.0; RWIDE = RHIGH * (REAST - RWEST) / (RSOUTH - RNORTH)
def font(name, size): return ImageFont.truetype(str(DEPS / 'fonts-ofl' / (name + '.ttf')), size)

class Sheet:
    def __init__(self, wide, high):
        self.image = Image.new('RGB', (wide, high), PAPER); self.d = ImageDraw.Draw(self.image)
    def words(self, text, at, f, fill=INK, turn=0, spaced=0, faint=None):
        """Words with their middle at a place, turned if asked, their letters apart if asked, faint if asked."""
        if spaced: text = (' ' * spaced).join(text)
        box = self.d.textbbox((0, 0), text, font=f); w, h = box[2] - box[0] + 8, box[3] - box[1] + 8
        layer = Image.new('RGBA', (w, h), (0, 0, 0, 0)); ImageDraw.Draw(layer).text((4 - box[0], 4 - box[1]), text, font=f, fill=(*fill, faint or 255))
        if turn: layer = layer.rotate(turn, expand=True, resample=Image.BICUBIC)
        self.image.paste(layer, (round(at[0] - layer.width / 2), round(at[1] - layer.height / 2)), layer)
    def waves(self, box, rng, step=26):
        """Water as engravers draw it: short strokes, row upon row."""
        x0, y0, x1, y1 = (round(v) for v in box)
        for y in range(y0 + 8, y1 - 4, step):
            for x in range(x0 + rng.randint(4, 30), x1 - 26, 64):
                if rng.random() < 0.7: self.d.arc((x, y - 4, x + 22, y + 6), 200, 340, fill=(120, 156, 170), width=2)

def make():
    w, h = PIXELS, round((SOUTH - NORTH) * SCALE); m = Sheet(w, h); d = m.d; rng = random.Random(4); half = city.ROAD / 2; edge = half + city.WALK
    tiny, small, bold, tall, big, name, typed = font('OldStandard-Regular', 19), font('OldStandard-Regular', 23), font('OldStandard-Bold', 25), font('BebasNeue-Regular', 30), font('BebasNeue-Regular', 84), font('Limelight-Regular', 74), font('SpecialElite-Regular', 22)
    W, D = city.SIZE_X, city.SIZE_Z; quay = D + half + 16
    # Water: the lake to the south, the river through the town.
    d.rectangle((0, px(0, quay)[1], w, h), fill=WATER); m.waves((0, px(0, quay)[1], w, h), rng)
    for r in city.RIVERS: xw, xe = city.walls(r); d.rectangle((px(xw, 0)[0], 0, px(xe, 0)[0], h), fill=WATER); m.waves((px(xw, 0)[0], 0, px(xe, 0)[0], px(0, quay)[1]), rng, 34)
    # The ground the town stands on, as far as its streets go; beyond it, to the north, fields.
    for a, b in city.lands(-edge, W + edge): d.rectangle((*px(a, -edge), *px(b, quay)), fill=STREET)
    for a, b in city.lands(WEST, EAST): d.rectangle((px(a, 0)[0] + (1 if a > WEST else 0), 0, px(b, 0)[0] - (1 if b < EAST else 0), px(0, -edge)[1]), fill=(214, 208, 168))
    for a, b in ((WEST, -edge), (W + edge, EAST)): d.rectangle((*px(a, -edge), *px(b, quay)), fill=(206, 190, 160))
    # Asphalt a shade greyer than setts, so that one sees which streets carry the traffic.
    for i in city.MAIN_X: d.rectangle((*px(city.street_x(i) - half, -edge), *px(city.street_x(i) + half, quay - 16)), fill=(232, 226, 212))
    for j in city.MAIN_Z:
        for a, b in city.lands(-half, W + half): d.rectangle((*px(a - city.WALK, city.street_z(j) - half), *px(b + city.WALK, city.street_z(j) + half)), fill=(232, 226, 212))
    # Bridges: the street carried over, with the little wings a plan gives a bridge.
    for r in city.RIVERS:
        for j in sorted(city.BRIDGES[r]):
            z = city.street_z(j); a, b = px(city.walls(r)[0], z - edge), px(city.walls(r)[1], z + edge); d.rectangle((*a, *b), fill=STREET, outline=INK, width=2)
            for x, sx in ((a[0], -1), (b[0], 1)):
                for y, sy in ((a[1], -1), (b[1], 1)): d.line((x, y, x + sx * 12, y + sy * 12), fill=INK, width=3)
    # The tunnel: the street goes on under the water as two broken lines, and the ways down into it are hatched.
    r, j = city.TUNNEL; z = city.street_z(j); xw, xe = city.walls(r)
    for sz in (-half, half):
        for x in np.arange(xw - 18, xe + 18, 14.0): d.line((*px(x, z + sz), *px(min(x + 8, xe + 18), z + sz)), fill=INK, width=3)
    for a, b in ((city.street_x(r - 1) + edge, city.street_x(r) - edge), (city.street_x(r + 1) + edge, city.street_x(r + 2) - edge)):
        d.rectangle((*px(a, z - half), *px(b, z + half)), fill=(206, 198, 180), outline=INK, width=2)
        for x in np.arange(a + 6, b, 9.0): d.line((*px(x, z - half), *px(x, z + half)), fill=(120, 104, 86), width=2)
    # Where a street was never cut through there is a walk under trees: green, as the parks are.
    for i, j in sorted(city.GREENS):
        a, b = px(city.street_x(i) + edge, city.street_z(j) - edge), px(city.street_x(i + 1) - edge, city.street_z(j) + edge); d.rectangle((*a, *b), fill=GREEN, outline=(96, 120, 70), width=2)
        for x in np.arange(a[0] + 14, b[0] - 8, 22.0): d.ellipse((x - 5, (a[1] + b[1]) / 2 - 5, x + 5, (a[1] + b[1]) / 2 + 5), fill=(132, 162, 104), outline=(96, 126, 76))
    # Every block, with what stands on it.
    for j, row in enumerate(city.LAYOUT):
        for i, kind in enumerate(row):
            if kind == 'V': continue
            x0, z0, x1, z1 = city.street_x(i) + edge, city.street_z(j) + edge, city.street_x(i + 1) - edge, city.street_z(j + 1) - edge; a, b = px(x0, z0), px(x1, z1); block = random.Random(i * 31 + j * 7)
            if kind == 'P':
                d.rectangle((*a, *b), fill=GREEN, outline=(96, 120, 70), width=2)
                for _ in range(46): x, y = block.uniform(a[0] + 8, b[0] - 8), block.uniform(a[1] + 8, b[1] - 8); d.ellipse((x - 5, y - 5, x + 5, y + 5), fill=(132, 162, 104), outline=(96, 126, 76))
                d.line((a[0], (a[1] + b[1]) / 2, b[0], (a[1] + b[1]) / 2), fill=(226, 214, 180), width=5); d.line(((a[0] + b[0]) / 2, a[1], (a[0] + b[0]) / 2, b[1]), fill=(226, 214, 180), width=5)
            elif kind in 'HC':
                d.rectangle((*a, *b), fill=(200, 208, 160), outline=(110, 120, 80), width=2)
                if kind == 'H':
                    for row_ in (0.08, 0.6):
                        for k in range(4): hx = a[0] + (b[0] - a[0]) * (0.05 + k * 0.235); hy = a[1] + (b[1] - a[1]) * row_; d.rectangle((hx, hy, hx + (b[0] - a[0]) * 0.17, hy + (b[1] - a[1]) * 0.32), fill=BUILT['H'], outline=INK)
                else:
                    cx, cy = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2; d.rectangle((cx - 44, cy - 16, cx + 44, cy + 16), fill=BUILT['C'], outline=INK, width=2); d.rectangle((cx - 12, cy - 34, cx + 12, cy + 34), fill=BUILT['C'], outline=INK, width=2)
                    d.line((cx + 58, cy - 12, cx + 58, cy + 12), fill=INK, width=3); d.line((cx + 50, cy - 4, cx + 66, cy - 4), fill=INK, width=3)
            elif kind == 'W':
                d.rectangle((*a, *b), fill=(214, 204, 184), outline=INK, width=2)
                for u0, u1 in ((0.0, 0.38), (0.41, 0.66), (0.69, 1.0)): d.rectangle((a[0] + (b[0] - a[0]) * u0 + 3, a[1] + 3, a[0] + (b[0] - a[0]) * u1 - 3, b[1] - 3), fill=BUILT['W'], outline=INK)
                for u in np.arange(0.03, 1.0, 0.045): d.line((a[0] + (b[0] - a[0]) * u, a[1] + 5, a[0] + (b[0] - a[0]) * u, b[1] - 5), fill=(140, 126, 108), width=1)
            else:
                # Houses round the block and a yard in the middle of it.
                d.rectangle((*a, *b), fill=BUILT.get(kind, BUILT['R']), outline=INK, width=2); deep = (b[1] - a[1]) * 0.27
                d.rectangle((a[0] + deep, a[1] + deep, b[0] - deep, b[1] - deep), fill=(226, 214, 190), outline=(110, 90, 70))
                for u in np.arange(0.06, 1.0, 0.07 + block.random() * 0.02): x = a[0] + (b[0] - a[0]) * u; d.line((x, a[1], x, a[1] + deep), fill=(110, 90, 70)); d.line((x, b[1] - deep, x, b[1]), fill=(110, 90, 70))
    # The quarter whose streets are bent: what has been drawn of it so far is straight, and each point of the paper is
    # looked up where it lies on the straight plan.
    flat = np.asarray(m.image, np.float32); yy, xx = np.mgrid[0:h, 0:w]; wx, wz = xx / SCALE + WEST, yy / SCALE + NORTH; part = (wx > city.BENT[0]) & (wx < city.BENT[2]) & (wz > city.BENT[1]) & (wz < city.BENT[3])
    sx, sz = city.straight(wx[part], wz[part]); there = [(sz - NORTH) * SCALE, (sx - WEST) * SCALE]; bowed = flat.copy()
    for channel in range(3): bowed[..., channel][part] = ndimage.map_coordinates(flat[..., channel], there, order=1, mode='nearest')
    m.image.paste(Image.fromarray(np.clip(bowed, 0, 255).astype(np.uint8)))
    # The streetcar in red with its stops; the elevated as a line with sleepers and its two stations.
    tram = city.City.ring(city.street_x(2) + city.LANE, city.street_z(3) + city.LANE, city.street_x(6) - city.LANE, city.street_z(5) - city.LANE, 9.0, 10)
    d.line([px(*p) for p in tram + tram[:1]], fill=(204, 150, 20), width=6)
    stops = [((city.street_x(a) + city.street_x(b)) / 2, city.street_z(3)) for a, b in ((2, 3), (4, 5))] + [(city.street_x(6), (city.street_z(3) + city.street_z(5)) / 2)] + [((city.street_x(a) + city.street_x(b)) / 2, city.street_z(5)) for a, b in ((5, 6), (3, 4))] + [(city.street_x(2), (city.street_z(3) + city.street_z(5)) / 2)]
    for x, z in stops: p = px(x, z); d.ellipse((p[0] - 9, p[1] - 9, p[0] + 9, p[1] + 9), fill=PAPER, outline=(204, 150, 20), width=4)
    el = city.City.even(city.City.ring(city.street_x(1), city.street_z(2), city.street_x(5), city.street_z(4), 14.0, 9), 6.0)
    d.line([px(*p) for p in el + el[:1]], fill=(40, 74, 150), width=7)
    for (ax, az), (bx, bz) in zip(el, el[1:] + el[:1]):
        n = np.array((bz - az, ax - bx)); n = n / (np.linalg.norm(n) or 1) * 4.6; d.line((px(ax + n[0], az + n[1]), px(ax - n[0], az - n[1])), fill=(40, 74, 150), width=3)
    for (x, z), text, dy in (((city.street_x(3) - city.STEP_X / 2 + 2, city.street_z(2)), 'UNION ST. STATION', -30), ((city.street_x(2) - city.STEP_X / 2 + 2, city.street_z(4)), 'ORPHEUM SQ. STATION', -30)):
        p = px(x, z); d.rectangle((p[0] - 34, p[1] - 11, p[0] + 34, p[1] + 11), fill=PAPER, outline=(40, 74, 150), width=4); m.words(text, (p[0], p[1] + dy), tall, (40, 74, 150))
    # The names of the streets, along them.
    for j, text in enumerate(EAST_WEST):
        for i in (0, 4, 9, 13, 17):
            i = next((k for k in (i, i + 1, i - 1) if (k, j) not in city.GREENS), i); at = (city.street_x(i) + city.street_x(i + 1)) / 2, city.street_z(j)      # Not on a walk under trees, which is no street.
            m.words(text, px(*city.bend(*at)), tiny, turn=city.turned(*at))
    for i, text in enumerate(NORTH_SOUTH):
        for j in (1, 4): m.words(text, px(*city.bend(city.street_x(i), city.street_z(j) + city.STEP_Z * 0.5)), tiny, turn=90 + city.turned(city.street_x(i), city.street_z(j) + city.STEP_Z * 0.5))
    # What one looks for: by name, in its block.
    mid = lambda i, j: px(*city.bend((city.street_x(i) + city.street_x(i + 1)) / 2, city.street_z(j) + city.STEP_Z / 2))
    for text, (i, j) in (('ORPHEUM THEATRE', (1, 3)), ('THE BLUE HERON', (1, 4)), ('9TH PRECINCT', (3, 3)), ('CAR DEPOT', (6, 3)), ('MERROW PARK', (2, 1)), ("ST. BRENDAN'S", (3, 0)), ('ASH GROVE', (14, 0)), ('IRON WORKS', (14, 3)), ('GAS WORKS', (15, 4)), ('WAREHOUSES', (3, 5)), ('COAL WHARF', (14, 5)), ("ST. BRIDE'S HOSPITAL", (9, 0)), ('VOSS GARAGE', (9, 4)), ('EXCHANGE', (9, 2)), ('HILL PARK', (18, 1))):
        p = mid(i, j); box = d.textbbox((0, 0), text, font=bold); wide = box[2] - box[0]; d.rectangle((p[0] - wide / 2 - 8, p[1] - 17, p[0] + wide / 2 + 8, p[1] + 17), fill=(238, 228, 200), outline=INK); m.words(text, p, bold)
    # The wards of the town, in letters one reads from across the room.
    for text, (x, z), spaced in (('OLD TOWN', (city.street_x(1) + city.STEP_X * 0.9, city.street_z(1) + city.STEP_Z * 0.52), 1), ('DOWNTOWN', (city.street_x(4), city.street_z(2) + city.STEP_Z * 0.5), 2), ('HARBOUR', (city.street_x(3) + 40, city.street_z(4) + city.STEP_Z * 0.52), 3),
                                 ('THE ISLAND', (city.street_x(9) + city.STEP_X * 0.5, city.street_z(1) + city.STEP_Z * 0.5), 1), ('ASHGROVE', (city.street_x(15) + 40, city.street_z(1) + city.STEP_Z * 0.5), 2), ('THE WORKS', (city.street_x(15) + 40, city.street_z(3) + city.STEP_Z * 0.5), 2)):
        m.words(text, px(x, z), big, (90, 40, 30), spaced=spaced, faint=92)
    m.words('RIVER MERROW', px((city.RIVER_W + city.RIVER_E) / 2, city.street_z(1) + city.STEP_Z * 0.5), font('OldStandard-Bold', 34), (70, 104, 122), turn=90, spaced=3)
    m.words('EAST CHANNEL', px(sum(city.walls(city.RIVERS[1])) / 2, city.street_z(2)), font('OldStandard-Bold', 34), (70, 104, 122), turn=90, spaced=3)
    m.words('TUNNEL', px((city.RIVER_W + city.RIVER_E) / 2, city.street_z(city.TUNNEL[1])), tall, (90, 60, 30))
    # What money buys, each with its sign: the hospital, the garage, the gunsmith, petrol.
    def badge(x, z, letter, ground):
        q = px(*city.bend(x, z)); d.ellipse((q[0] - 17, q[1] - 17, q[0] + 17, q[1] + 17), fill=ground, outline=INK, width=3); m.words(letter, (q[0], q[1] - 1), bold, (250, 244, 228))
    def lot(i, j): return city.street_x(i) + edge, city.street_z(j) + edge, city.street_x(i + 1) - edge, city.street_z(j + 1) - edge
    for j, row in enumerate(city.LAYOUT):
        for i, kind in enumerate(row):
            x0, z0, x1, z1 = lot(i, j)
            if kind == 'O': badge((x0 + x1) / 2, z1 - 8, '+', (176, 40, 34))
            if kind == 'G': badge((x0 + x1) / 2 + 12, z1 + 10, 'M', (60, 70, 80)); badge((x0 + x1) / 2 - 13, z1 + 10, 'P', (190, 130, 30)); badge((x0 + x1) / 2, z0 - 9, 'G', (50, 70, 50))
    for (i, j), sgn in city.PUMPS.items(): x0, z0, x1, z1 = lot(i, j); badge((x0 + x1) / 2, z1 + 10 if sgn > 0 else z0 - 10, 'P', (190, 130, 30))
    m.words('LAKE MERROW', px(W * 0.5, D + 92), font('OldStandard-Bold', 40), (70, 104, 122), spaced=4)
    for k in range(int(W // 210) + 1):
        x = 110 + k * 210
        if not (city.wet(x, 30) or city.wet(x + 14, 30)): d.rectangle((*px(x, quay), *px(x + 14, quay + 70)), fill=(170, 150, 120), outline=INK)
    for i, text in zip(city.EXITS, ('TO SHORE ROAD', 'TO THE LAKE', 'TO ASHDOWN FARM', 'TO THE HILLS')):
        p = px(city.street_x(i), -edge - 6); d.polygon([(p[0], p[1] - 34), (p[0] + 15, p[1] - 8), (p[0] - 15, p[1] - 8)], fill=INK); d.rectangle((p[0] - 5, p[1] - 10, p[0] + 5, p[1] + 14), fill=INK); m.words(text, (p[0] + 128, p[1] - 20), tall, (90, 60, 30))
    # The title, the points of the compass, a measure, and what the signs mean.
    d.rectangle((26, h - 236, 826, h - 26), fill=PAPER, outline=INK, width=4); d.rectangle((36, h - 226, 816, h - 36), outline=INK, width=1)
    d.text((58, h - 216), 'PORT MERROW', fill=INK, font=name); d.text((62, h - 124), 'A plan of the city and its harbour, with the lines of the', fill=INK, font=small); d.text((62, h - 94), 'street railway and the elevated.    Hollis & Wray, 1931.', fill=INK, font=small)
    cx, cy = w - 190, h - 160
    for k in range(16):
        a = math.radians(k * 22.5); r = 104 if k % 4 == 0 else 70 if k % 2 == 0 else 44; d.polygon([(cx + r * math.sin(a), cy - r * math.cos(a)), (cx + 13 * math.sin(a + 1.2), cy - 13 * math.cos(a + 1.2)), (cx, cy), (cx + 13 * math.sin(a - 1.2), cy - 13 * math.cos(a - 1.2))], fill=INK if k % 2 == 0 else PAPER, outline=INK)
    d.ellipse((cx - 118, cy - 118, cx + 118, cy + 118), outline=INK, width=2); m.words('N', (cx, cy - 138), font('OldStandard-Bold', 40))
    d.rectangle((860, h - 236, 2300, h - 26), fill=PAPER, outline=INK, width=4); d.rectangle((870, h - 226, 2290, h - 36), outline=INK, width=1)
    x0, y0 = 900, h - 62; unit = 100 * SCALE
    for k in range(3): d.rectangle((x0 + k * unit, y0, x0 + (k + 1) * unit, y0 + 14), fill=INK if k % 2 == 0 else PAPER, outline=INK, width=2); m.words(str(k * 100), (x0 + k * unit, y0 - 18), tiny)
    m.words('300 metres', (x0 + 3 * unit + 10, y0 - 18), tiny)
    lx, ly = 900, h - 216
    for k, (text, letter, ground) in enumerate((('Hospital', '+', (176, 40, 34)), ('Garage: cars mended', 'M', (60, 70, 80)), ('Petrol', 'P', (190, 130, 30)), ('Gunsmith', 'G', (50, 70, 50)))):
        qx, qy = 1620 + (k % 2) * 330, h - 196 + (k // 2) * 70; d.ellipse((qx - 17, qy - 17, qx + 17, qy + 17), fill=ground, outline=INK, width=3); m.words(letter, (qx, qy - 1), bold, (250, 244, 228)); d.text((qx + 30, qy - 14), text, fill=INK, font=small)
    for k, (text, draw) in enumerate((('Street railway, line 6, and its stops', 'tram'), ('Elevated railway and its stations', 'el'), ('Parks and gardens', 'park'), ('Works and warehouses', 'works'))):
        y = ly + k * 31
        if draw == 'tram': d.line((lx, y + 12, lx + 70, y + 12), fill=(204, 150, 20), width=6); d.ellipse((lx + 26, y + 3, lx + 44, y + 21), fill=PAPER, outline=(204, 150, 20), width=4)
        elif draw == 'el':
            d.line((lx, y + 12, lx + 70, y + 12), fill=(40, 74, 150), width=7)
            for q in range(0, 71, 10): d.line((lx + q, y + 4, lx + q, y + 20), fill=(40, 74, 150), width=3)
        else: d.rectangle((lx + 8, y + 2, lx + 62, y + 22), fill=GREEN if draw == 'park' else BUILT['W'], outline=INK)
        d.text((lx + 86, y - 2), text, fill=INK, font=small)
    d.rectangle((6, 6, w - 7, h - 7), outline=INK, width=5); d.rectangle((18, 18, w - 19, h - 19), outline=INK, width=1)
    # Paper that has been in a pocket: stains, the folds, darker edges.
    a = np.asarray(m.image, np.float32); grain = np.random.default_rng(6)
    stain = ndimage.gaussian_filter(grain.standard_normal(a.shape[:2]), 60); stain /= stain.std(); a *= (1 + 0.04 * stain)[..., None]; a += grain.standard_normal(a.shape[:2])[..., None] * 2.2
    yy, xx = np.mgrid[0:h, 0:w]
    for fold in (w / 3, 2 * w / 3): a *= (1 - 0.1 * np.exp(-((xx - fold) / 3.0) ** 2))[..., None]
    a *= (1 - 0.1 * np.exp(-((yy - h / 2) / 3.0) ** 2))[..., None]
    rim = np.minimum.reduce([xx, w - xx, yy, h - yy]) / 90.0; a *= np.clip(0.74 + 0.26 * rim, 0, 1)[..., None]
    sprite('map.png', Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)))
    dot = Image.new('RGBA', (56, 56)); dd = ImageDraw.Draw(dot)      # Where one is to go: a blue cross, as on the plans of the time.
    for a, b in (((10, 10), (46, 46)), ((46, 10), (10, 46))): dd.line((a, b), (240, 236, 220, 255), 13); dd.line((a, b), (30, 60, 170, 255), 8)
    sprite('dot.png', dot)
    here = Image.new('RGBA', (56, 56)); dd = ImageDraw.Draw(here); dd.polygon([(28, 3), (48, 50), (28, 38), (8, 50)], fill=(190, 40, 30, 255), outline=(240, 236, 220, 255)); sprite('here.png', here)

def region():
    """The country sheet: the lie of the land in shades, woods and fields, the lake and the river out of it, the road
    round the lake and the roads to the town."""
    land = lands.make(); side = 1600; scale = side / lands.SIZE; high = round((RSOUTH - RNORTH) * scale); n = lands.SIDE + 1
    def spread(grid): return np.asarray(Image.fromarray(grid.astype(np.float32)).resize((side, side), Image.BICUBIC))
    h = spread(land.h); woods = spread(land.woods[:n, :n]); gy, gx = np.gradient(h, 1 / scale); steep = np.hypot(gx, gy)
    light = np.clip(0.86 + (-gx * 0.9 - gy * 0.9) * 0.9, 0.62, 1.12)                     # Lit from the north-west, as maps are.
    yy, xx = np.mgrid[0:side, 0:side]; cell_i, cell_j = (xx / scale / lands.CELL).astype(int), (yy / scale / lands.CELL).astype(int); field = (cell_i // 11 * 7 + cell_j // 8 * 13) % 10
    a = np.zeros((side, side, 3), np.float32) + np.array((206, 208, 160), np.float32)        # Meadow.
    a[(field < 2) & (steep < 0.16) & (woods <= 0.35)] = (224, 206, 140); a[(field == 2) & (steep < 0.16) & (woods <= 0.35)] = (196, 170, 136)
    a[woods > 0.35] = (150, 176, 122); a[steep > 0.55] = (176, 170, 160); a *= light[..., None]
    wet = h < lands.WATER + 0.1; a[wet] = WATER; shore = ndimage.binary_dilation(wet, iterations=2) & ~wet; a[shore] = (96, 126, 140)
    sheet = Sheet(side, high); sheet.image.paste(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)), (0, 0)); d = sheet.d; sheet.d = d = ImageDraw.Draw(sheet.image); rng = random.Random(8)
    p = lambda x, z: (x * scale, z * scale)                                                # From the land's own measure.
    for _ in range(2600):                                                                  # Woods as a mapmaker stipples them.
        x, y = rng.uniform(0, side - 1), rng.uniform(0, side - 1)
        if woods[int(y), int(x)] > 0.35 and not wet[int(y), int(x)]: d.ellipse((x - 4, y - 4, x + 4, y + 4), fill=(118, 150, 96), outline=(86, 118, 70))
    # The town at the foot of the sheet: its blocks small, its river, its streets that become roads.
    d.rectangle((0, side, side, high), fill=STREET)
    for mouth in (lands.RIVER_X, lands.RIVER2_X): d.rectangle((*p(mouth - 36, lands.SIZE), *p(mouth + 36, lands.SIZE + 160)), fill=WATER)
    edge = city.ROAD / 2 + city.WALK
    for j in range(2):
        for i, kind in enumerate(city.LAYOUT[j]):
            if kind == 'V': continue
            x0, x1 = city.street_x(i) + edge - lands.OX, city.street_x(i + 1) - edge - lands.OX; z0, z1 = city.street_z(j) + edge - lands.OZ, city.street_z(j + 1) - edge - lands.OZ
            d.rectangle((*p(x0, z0), *p(x1, z1)), fill=GREEN if kind == 'P' else (200, 208, 160) if kind in 'HC' else BUILT.get(kind, BUILT['R']), outline=INK)
    # Roads: two lines with the colour of dust between them.
    def road(points, closed):
        line = [p(x, z) for x, z in points] + ([p(*points[0])] if closed else [])
        d.line(line, fill=INK, width=9, joint='curve'); d.line(line, fill=(238, 226, 196), width=5, joint='curve')
    # The railway: a line with sleepers across it; where it goes through a hill, broken.
    from . import railway
    rails = land.rails; run = [(v, *rails.at(v)) for v in np.arange(0.0, rails.along[-1], 8.0)]
    for (v, a, _, w), (_, b, _, _) in zip(run, run[1:]):
        if railway.MOUTHS[0] <= v <= railway.MOUTHS[1]: d.line((p(*a), p(*b)), fill=INK, width=3); n = np.array((-w[1], w[0])) * 6.5; d.line((p(*(a + n)), p(*(a - n))), fill=INK, width=2)
        elif int(v / 8.0) % 3: d.line((p(*a), p(*b)), fill=(110, 96, 80), width=2)
    for line, _, _ in land.ways: road(line, False)
    road(land.path, True)
    for i in (land.bridge[0], land.bridge[-1]):
        x, y = p(*land.path[i]); d.line((x - 12, y - 12, x + 12, y + 12), fill=INK, width=3); d.line((x - 12, y + 12, x + 12, y - 12), fill=INK, width=3)
    small, bold, tall, name = font('OldStandard-Regular', 22), font('OldStandard-Bold', 26), font('BebasNeue-Regular', 30), font('Limelight-Regular', 58)
    for text, (x, z), f, fill, spaced in (('LOON LAKE', lands.LAKE, font('OldStandard-Bold', 36), (70, 104, 122), 3), ('SHORE ROAD', (lands.LAKE[0] - 60, lands.LAKE[1] - 640), tall, INK, 2), ('PORT MERROW', (lands.SIZE / 2 - 240, lands.SIZE + 82), font('BebasNeue-Regular', 60), (90, 40, 30), 2)):
        sheet.words(text, p(x, z), f, fill, spaced=spaced)
    sheet.words('RIVER MERROW', p(lands.RIVER_X + 62, 1660), font('OldStandard-Bold', 24), (70, 104, 122), turn=90, spaced=1)
    for text, key in (('ASHDOWN FARM', 'farm'), ('FILLING STATION', 'station'), ('LOON CORNERS', 'village'), ("HARTE'S SAWMILL", 'sawmill'), ('SIGNAL HILL', 'signal'), ("ST. ANNE'S", 'chapel'), ('STONE QUARRY', 'quarry'), ('FLYING CLUB', 'airfield'), ('THE LIGHT', 'lighthouse'), ('BOAT HOUSE', 'boathouse')):
        x, _, z = land.marks[key]; q = p(x - lands.OX, z - lands.OZ); d.rectangle((q[0] - 9, q[1] - 9, q[0] + 9, q[1] + 9), fill=(150, 60, 40), outline=INK, width=2)
        # Its name below it; beside the sheet's edge moved in so that all of it is on the sheet, and above it where the title or the scale would lie over it.
        box = d.textbbox((0, 0), text, font=bold); wide = box[2] - box[0]; lx = min(max(q[0], wide / 2 + 30), side - wide / 2 - 30); ly = q[1] + 14
        d.rectangle((lx - wide / 2 - 8, ly, lx + wide / 2 + 8, ly + 34), fill=(238, 228, 200), outline=INK); sheet.words(text, (lx, ly + 17), bold)
    d.rectangle((24, 24, 640, 150), fill=PAPER, outline=INK, width=4); d.text((44, 30), 'THE LAKE COUNTRY', fill=INK, font=name); d.text((48, 104), 'north of Port Merrow, with the roads to the town', fill=INK, font=small)
    cx, cy = side - 120, 130
    for k in range(8):
        ang = math.radians(k * 45); r = 86 if k % 2 == 0 else 46; d.polygon([(cx + r * math.sin(ang), cy - r * math.cos(ang)), (cx + 12 * math.sin(ang + 1.2), cy - 12 * math.cos(ang + 1.2)), (cx, cy), (cx + 12 * math.sin(ang - 1.2), cy - 12 * math.cos(ang - 1.2))], fill=INK if k % 2 == 0 else PAPER, outline=INK)
    sheet.words('N', (cx, cy - 106), font('OldStandard-Bold', 34))
    unit = 500 * scale; x0, y0 = 44, 196
    for k in range(2): d.rectangle((x0 + k * unit, y0, x0 + (k + 1) * unit, y0 + 12), fill=INK if k % 2 == 0 else PAPER, outline=INK, width=2)
    sheet.words('one kilometre', (x0 + unit, y0 - 18), small)
    d.rectangle((6, 6, side - 7, high - 7), outline=INK, width=5); d.rectangle((16, 16, side - 17, high - 17), outline=INK, width=1)
    a = np.asarray(sheet.image, np.float32); grain = np.random.default_rng(9); stain = ndimage.gaussian_filter(grain.standard_normal(a.shape[:2]), 50); stain /= stain.std(); a *= (1 + 0.04 * stain)[..., None]
    yy, xx = np.mgrid[0:high, 0:side]; a *= (1 - 0.1 * np.exp(-((xx - side / 2) / 3.0) ** 2))[..., None]; a *= (1 - 0.1 * np.exp(-((yy - high / 2) / 3.0) ** 2))[..., None]
    rim = np.minimum.reduce([xx, side - xx, yy, high - yy]) / 80.0; a *= np.clip(0.74 + 0.26 * rim, 0, 1)[..., None]
    sprite('region.png', Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)))
