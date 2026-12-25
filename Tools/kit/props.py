"""What stands in the streets of Port Merrow, and its trees."""
import math, random
import numpy as np
from PIL import Image, ImageDraw
from . import haven, signs, sky, wares
from .city import BLACK, LAMPGLASS, M, SIGNS, board
from .pictures import store
from .shapes import Material, Shape, together

IRON = Material('castiron', colour=(0.05, 0.075, 0.065), rough=0.5, metal=0.7)
LAMP_HEIGHT = 4.3
def lamp():
    s = Shape()
    s.lathe(IRON, [(0, 0.24), (0.1, 0.24), (0.14, 0.19), (0.5, 0.17), (0.56, 0.2), (0.62, 0.13), (1.0, 0.1), (1.06, 0.13), (1.12, 0.085), (3.55, 0.055), (3.6, 0.1), (3.66, 0.1), (3.7, 0.06), (3.9, 0.05)], 10, metres=1.0)
    for a in range(0, 360, 90):        # Where the lamplighter leant his ladder.
        d = np.array((math.cos(math.radians(a)), 0, math.sin(math.radians(a)))); s.rod(IRON, d * 0.05 + (0, 3.3, 0), d * 0.34 + (0, 3.3, 0), 0.016, 4)
    s.lathe(LAMPGLASS, [(3.9, 0.07), (3.98, 0.17), (4.16, 0.215), (4.36, 0.2), (4.52, 0.13), (4.58, 0.07)], 12)
    s.lathe(IRON, [(4.58, 0.09), (4.62, 0.1), (4.68, 0.05), (4.78, 0.02), (4.86, 0.0)], 8); s.lathe(IRON, [(3.86, 0.12), (3.92, 0.09)], 8)
    s.save('Props/Lamp')
def hydrant():
    s, red = Shape(), Material('hydrant', colour=(0.42, 0.07, 0.05), rough=0.55, metal=0.3)
    s.lathe(red, [(0, 0.17), (0.05, 0.17), (0.07, 0.115), (0.48, 0.11), (0.5, 0.145), (0.55, 0.145), (0.57, 0.1), (0.66, 0.07), (0.7, 0.03), (0.75, 0.03), (0.76, 0)], 10)
    for way in ((1, 0, 0), (-1, 0, 0), (0, 0, 1)):
        w = np.array(way, float); s.rod(red, w * 0.08 + (0, 0.38, 0), w * 0.19 + (0, 0.38, 0), 0.055 if way[2] == 0 else 0.07, 8); s.rod(IRON, w * 0.19 + (0, 0.38, 0), w * 0.21 + (0, 0.38, 0), 0.04, 6)
    s.save('Props/Hydrant')
def mailbox():
    s, green = Shape(), Material('mailbox', colour=(0.1, 0.15, 0.09), rough=0.5, metal=0.4)
    for x in (-0.2, 0.2):
        for z in (-0.17, 0.17): s.box(green, (x - 0.025, 0, z - 0.025), (x + 0.025, 0.35, z + 0.025), 1.0, 'tb')
    s.box(green, (-0.25, 0.35, -0.22), (0.25, 1.05, 0.22), 1.0, 't'); s.lathe(green, [(-0.25, 0.0), (-0.25, 0.22), (0.25, 0.22), (0.25, 0.0)], 14, (0, 1.05, 0), axis='x')
    s.box(IRON, (-0.2, 0.95, 0.22), (0.2, 1.1, 0.25), 1.0); s.quad(SIGNS, (-0.18, 0.5, 0.222), (0.18, 0.5, 0.222), (0.18, 0.72, 0.222), (-0.18, 0.72, 0.222), signs.uv('mail'))
    s.save('Props/Mailbox')
def bin():
    s, tin = Shape(), Material('tin', 'Ground/iron', two_sided=True)
    s.lathe(tin, [(0.0, 0.0), (0.0, 0.22), (0.02, 0.24), (0.78, 0.29), (0.8, 0.305), (0.82, 0.29)], 12, metres=1.2); s.lathe(Material('rubbish', 'Ground/mud'), [(0.6, 0.27), (0.62, 0.0)], 10)
    s.save('Props/Bin')
def newsstand():
    s, paint = Shape(), Material('kiosk', 'Ground/planks', colour=(0.45, 0.6, 0.45))
    w, d, h = 1.3, 0.8, 2.3
    s.box(paint, (-w, 0, -d), (w, 0.95, d), 1.6, 'b'); s.box(paint, (-w, 0.95, -d), (w, h, -d + 0.06), 1.6, 'b'); s.box(paint, (-w, 0.95, -d), (-w + 0.06, h, d), 1.6, 'b'); s.box(paint, (w - 0.06, 0.95, -d), (w, h, d), 1.6, 'b')
    s.box(Material('felt', colour=(0.055, 0.052, 0.05), rough=0.9), (-w - 0.25, h, -d - 0.1), (w + 0.25, h + 0.1, d + 0.7), 2.0); s.box(paint, (-w - 0.1, 0.95, d), (w + 0.1, 1.0, d + 0.35), 1.0)
    s.place((0, 0, 0)); board(s, 'books', (0, d + 0.7), h - 0.28, (0, 1), 2.4, 0.03)
    rng = random.Random(4)
    for k in range(9):      # Papers and magazines on the counter and on the back wall.
        c = (rng.uniform(0.5, 0.9), rng.uniform(0.45, 0.85), rng.uniform(0.35, 0.7)); paper = Material(f'paper{k % 3}', colour=(c[0], c[0] * 0.95, c[0] * 0.85) if k % 3 else c, rough=0.9)
        x = -1.1 + k * 0.26; s.box(paper, (x, 1.0, d + 0.02), (x + 0.2, 1.0 + rng.uniform(0.02, 0.07), d + 0.3), 1.0, 'b'); s.box(paper, (x, 1.3 + (k % 2) * 0.36, -d + 0.06), (x + 0.2, 1.58 + (k % 2) * 0.36, -d + 0.08), 1.0, 'n')
    s.save('Props/Newsstand')

# What lies about in yards. These were scans once, of ten thousand triangles a barrel; thirty of them in sight were
# more than all the houses of the street. A barrel is staves and hoops, and from across a yard that is what one sees.
def crate(name, wide, high, tint=(1.0, 1.0, 1.0)):
    s, wood = Shape(), Material('crate' + name, 'Ground/planks', colour=tint); dark = Material('batten', 'Ground/planks', colour=(tint[0] * 0.6, tint[1] * 0.55, tint[2] * 0.5)); h = wide / 2
    s.box(wood, (-h, 0, -h), (h, high, h), 0.9)
    for x in (-h, h - 0.07):      # Battens round the edges, as a crate has them.
        for z in (-h - 0.012, h - 0.058): s.box(dark, (x, 0, z), (x + 0.07, high, z + 0.07), 0.9, 'b')
    for y in (0.0, high - 0.07):
        for z, skip in ((-h - 0.012, 's'), (h - 0.03, 'n')): s.box(dark, (-h, y, z), (h, y + 0.07, z + 0.042), 0.9, skip)
    s.save('Props/' + name)
def barrel():
    s, staves, hoop = Shape(), Material('staves', 'Ground/planks', colour=(0.75, 0.6, 0.45)), Material('hoop', colour=(0.06, 0.06, 0.065), rough=0.5, metal=0.7)
    s.lathe(staves, [(0.0, 0.0), (0.0, 0.27), (0.25, 0.325), (0.5, 0.345), (0.75, 0.325), (1.0, 0.27), (0.96, 0.25), (0.96, 0.0)], 12, metres=0.9)
    for y in (0.08, 0.3, 0.7, 0.92): r = 0.283 + 0.07 * math.sin(math.pi * y); s.lathe(hoop, [(y - 0.025, r), (y + 0.025, r)], 12)
    s.save('Props/Barrel')
def tyre():
    s = Shape(); s.lathe(Material('rubber', colour=(0.03, 0.03, 0.032), rough=0.9), [(0.0, 0.2), (0.0, 0.33), (0.05, 0.38), (0.15, 0.38), (0.2, 0.33), (0.2, 0.2), (0.0, 0.2)], 12); s.save('Props/Tyre')
def hanging_lamp():
    """A lamp of tin on a wire, hung by its top: under a station's roof, in a yard."""
    s, tin = Shape(), Material('lampshade', colour=(0.07, 0.13, 0.1), rough=0.45, metal=0.4, two_sided=True)
    s.rod(IRON, (0, 0, 0), (0, -0.42, 0), 0.012, 4); s.lathe(tin, [(-0.62, 0.27), (-0.5, 0.11), (-0.42, 0.04)], 10); s.lathe(LAMPGLASS, [(-0.62, 0.07), (-0.55, 0.085), (-0.5, 0.0)], 8)
    s.save('Props/HangingLamp')

def signal():
    """A traffic signal of two lamps on a post, and the two lamps, which the game lights in turn."""
    s = Shape(); s.lathe(IRON, [(0, 0.16), (0.12, 0.15), (0.2, 0.07), (2.75, 0.055)], 8); s.box(IRON, (-0.15, 2.6, -0.1), (0.15, 3.28, 0.1), 1.0)
    for y in (3.1, 2.8): s.lathe(IRON, [(0.0, 0.125), (0.14, 0.13)], 10, (0, y, -0.1), axis='-z')
    s.save('Props/Signal')
    for name, y, colour in (('SignalRed', 3.1, (0.85, 0.06, 0.04)), ('SignalGreen', 2.8, (0.1, 0.75, 0.3))):
        s = Shape(); s.lathe(Material(name.lower(), colour=colour, rough=0.3, glow=tuple(c * 1.2 for c in colour)), [(0.0, 0.1), (0.012, 0.0)], 10, (0, y, -0.104), axis='-z'); s.save('Props/' + name)
    s = Shape(); dark = Material('signaldark', colour=(0.03, 0.03, 0.03), rough=0.4)
    for y in (3.1, 2.8): s.lathe(dark, [(0.0, 0.1), (0.008, 0.0)], 10, (0, y, -0.102), axis='-z')
    s.save('Props/SignalDark')

def leaves():
    """Twigs with leaves on nothing, for the cards that trees are made of."""
    for name, hue in (('leaves', (0.36, 0.5, 0.2)), ('leaves2', (0.45, 0.5, 0.18))):
        side, rng = 512, random.Random(len(name)); image = Image.new('RGBA', (side, side), (int(hue[0] * 200), int(hue[1] * 200), int(hue[2] * 200), 0)); draw = ImageDraw.Draw(image)
        for _ in range(26):
            x, y = rng.uniform(60, side - 60), rng.uniform(60, side - 60); a = rng.uniform(0, 6.28)
            for k in range(7):
                x2, y2 = x + math.cos(a) * 30, y + math.sin(a) * 30; draw.line((x, y, x2, y2), (58, 44, 30, 255), 3)
                for sgn in (-1, 1):
                    b = a + sgn * rng.uniform(0.6, 1.1); long, wide = rng.uniform(26, 44), rng.uniform(10, 16); cx, cy = x2 + math.cos(b) * long / 2, y2 + math.sin(b) * long / 2
                    shade = rng.uniform(0.55, 1.15); c = tuple(int(min(255, v * 255 * shade)) for v in hue) + (255,)
                    pts = [(cx + math.cos(b) * long / 2 * math.cos(t) - math.sin(b) * wide / 2 * math.sin(t), cy + math.sin(b) * long / 2 * math.cos(t) + math.cos(b) * wide / 2 * math.sin(t)) for t in np.linspace(0, 6.28, 12)]
                    draw.polygon(pts, c); draw.line((x2, y2, cx + math.cos(b) * long / 2, cy + math.sin(b) * long / 2), tuple(int(v * 0.7) for v in c[:3]) + (255,), 1)
                x, y, a = x2, y2, a + rng.uniform(-0.5, 0.5)
        store(f'Ground/{name}.png', np.asarray(image, np.float32) / 255)

TREES = {}      # The trees that have been made, for those who draw them from afar.
def tree(name, seed, height, crown, cloth='leaves', trunk=0.22):
    s, rng = Shape(), random.Random(seed); bark = Material('bark', 'Ground/bark'); leaf = Material(cloth, 'Ground/' + cloth, ext='.png', alpha='MASK', rough=1.0, shine=0.0)
    tips = []
    def grow(at, way, long, radius, depth):
        end = at + way * long; s.rod(bark, at, end, radius, 7 if depth == 0 else 5, 1.2)
        if depth == 3 or radius < 0.03: tips.append(end); return
        if depth > 0: tips.append(end)
        for k in range(rng.choice([2, 3, 3]) if depth else 4):
            turn = rng.uniform(0, 6.28); lean = rng.uniform(0.45, 0.95); side = np.cross(way, (0.3, 0.1, 0.9)); side /= np.linalg.norm(side); other = np.cross(way, side)
            new = way * math.cos(lean) + (side * math.cos(turn) + other * math.sin(turn)) * math.sin(lean); new[1] = abs(new[1]) * 0.6 + 0.25; new /= np.linalg.norm(new)
            grow(at + way * long * rng.uniform(0.7, 1.0), new, long * rng.uniform(0.55, 0.75), radius * 0.6, depth + 1)
    grow(np.zeros(3), np.array((rng.uniform(-0.04, 0.04), 1, rng.uniform(-0.04, 0.04))), height * 0.42, trunk, 0)
    s.lathe(bark, [(0.0, trunk * 1.7), (0.25, trunk * 1.15), (0.5, trunk)], 7)
    middle = np.mean(tips, axis=0)
    for tip in tips:
        for _ in range(3):
            at = tip + np.array([rng.uniform(-0.5, 0.5) for _ in range(3)]) * crown * 0.3; size = crown * rng.uniform(0.38, 0.6)
            a, lean = rng.uniform(0, 3.14), rng.uniform(-0.5, 0.5); u = np.array((math.cos(a), lean, math.sin(a))) * size / 2; v = np.array((-math.sin(a) * lean, 1.0, math.cos(a) * lean)); v = v / np.linalg.norm(v) * size / 2
            # Its face looks out of the crown, the way its normals do. With its back outwards a card is lit as if it
            # looked away from whoever sees it, and shows the grey of the sky instead of leaves.
            if np.dot(np.cross(u, v), at - middle + np.array((0, 0.4, 0))) < 0: u = -u
            corners = [at - u - v, at + u - v, at + u + v, at - u + v]
            # Lit as part of a round crown, but not so far from the way the card really looks that it is seen edge on by its light.
            face = np.cross(u, v); face = face / np.linalg.norm(face)
            flip = rng.random() < 0.5; uv = [(1, 1), (0, 1), (0, 0), (1, 0)] if flip else [(0, 1), (1, 1), (1, 0), (0, 0)]
            # Its back is a card of its own, for the same reason.
            for sgn, order in ((1, (0, 1, 2, 0, 2, 3)), (-1, (0, 2, 1, 0, 3, 2))):
                normals = [(c - middle) / (np.linalg.norm(c - middle) or 1) * 0.45 + np.array((0, 0.3, 0)) + face * sgn * 0.75 for c in corners]; normals = [n / np.linalg.norm(n) for n in normals]
                s.soup(leaf, [corners[i] for i in order], [normals[i] for i in order], [uv[i] for i in order])
    s.save('Props/' + name); TREES[name] = s

def trees():
    tree('StreetTree', 1, 6.5, 3.4, trunk=0.14); tree('StreetTree2', 2, 7.5, 3.8, 'leaves2', 0.16); tree('Tree', 3, 11, 5.4, trunk=0.3); tree('Tree2', 4, 9.5, 5.0, 'leaves2', 0.26); tree('Bush', 5, 1.6, 1.5, trunk=0.04)

# What a kind of prop is: the model, a box that stops things (width, height, depth) or none, and how far it is seen.
KINDS = {}
def make():
    from .ground import surface
    surface('bark', 'bark_brown_02', 512, (0.7, 0.66, 0.6), small=256); leaves()
    with together('Palettes/Street'): lamp(); hydrant(); mailbox(); bin(); newsstand(); signal(); crate('Crate', 0.9, 0.9); crate('Crate2', 0.9, 0.7, (0.8, 0.85, 0.75)); barrel(); tyre(); hanging_lamp()
    trees()
    own = lambda n: f'Models/Props/{n}.glb'
    KINDS.update(lamp=(own('Lamp'), (0.4, 4.6, 0.4), 220), hydrant=(own('Hydrant'), (0.4, 0.75, 0.4), 70), mailbox=(own('Mailbox'), (0.5, 1.3, 0.45), 80), bin=(own('Bin'), (0.6, 0.82, 0.6), 70), newsstand=(own('Newsstand'), (2.6, 2.4, 1.6), 160),
                 streettree=(own('StreetTree'), (0.4, 3, 0.4), 260), streettree2=(own('StreetTree2'), (0.4, 3, 0.4), 260), tree=(own('Tree'), (0.7, 4, 0.7), 320), tree2=(own('Tree2'), (0.6, 4, 0.6), 320), bush=(own('Bush'), None, 120),
                 bench=(haven.model('painted_wooden_bench'), (1.8, 0.9, 0.6), 90), crate=(own('Crate'), (0.9, 0.9, 0.9), 90), crate2=(own('Crate2'), (0.9, 0.7, 0.9), 90),
                 barrel=(own('Barrel'), (0.7, 1.0, 0.7), 90), barrels=(own('Barrel'), (0.7, 1.0, 0.7), 90), tyre=(own('Tyre'), None, 60), hanginglamp=(own('HangingLamp'), None, 120))
    wares.make(KINDS)
    for name, source in (('Day', 'kloofendal_48d_partly_cloudy_puresky'), ('Overcast', 'overcast_soil_puresky'), ('Evening', 'evening_road_01_puresky'), ('Dusk', 'belfast_sunset_puresky'), ('Morning', 'kloppenheim_06_puresky')): haven.sky(name, source)
    sky.night((-30, -50)); haven.sky('Night', None)      # The angles of the night in play.HOURS.
