"""One picture with all the signs of the city, and where each lies in it."""
import random
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from .project import DEPS
from .pictures import normal_map, smooth, store

SIDE = 2048
_F = {'deco': 'Limelight-Regular', 'fat': 'AbrilFatface-Regular', 'tall': 'BebasNeue-Regular', 'caps': 'PlayfairDisplaySC-Bold', 'thin': 'Federo-Regular', 'slab': 'Ultra-Regular', 'hand': 'Lobster-Regular', 'old': 'OldStandard-Bold', 'wide': 'BowlbyOne-Regular', 'block': 'Anton-Regular'}
GOLD, CREAM, WHITE, BLACK, RED = (214, 170, 84), (236, 222, 190), (240, 238, 230), (24, 22, 20), (150, 30, 24)
# Name: (width and height in pixels, words of up to three lines, font, letters, ground, whether it shines at night)
BOARDS = {
    'bakery': (1000, 150, ['WINTERS BAKERY'], 'fat', GOLD, (20, 44, 34), 0), 'tailor': (1000, 150, ['A. ROSEN & SON  TAILORS'], 'caps', GOLD, (24, 26, 42), 0), 'drugs': (1000, 150, ["DOYLE'S DRUGS"], 'deco', CREAM, (96, 22, 18), 1),
    'books': (1000, 150, ['MERROW BOOKS & NEWS'], 'old', GOLD, (52, 32, 18), 0), 'grocer': (1000, 150, ['FERRARO  GROCERIES'], 'slab', CREAM, (24, 58, 36), 0), 'hats': (1000, 150, ['CARDEW HATS'], 'deco', GOLD, (30, 28, 30), 0),
    'shoes': (1000, 150, ['SHOES  REPAIRED WHILE YOU WAIT'], 'tall', CREAM, (70, 36, 20), 0), 'barber': (1000, 150, ["GINO'S BARBER SHOP"], 'fat', RED, (226, 220, 206), 0), 'pawn': (1000, 150, ['LOANS  ·  PAWNBROKER'], 'slab', GOLD, (28, 30, 38), 0),
    'butcher': (1000, 150, ['KOWALSKI  MEATS'], 'fat', WHITE, (116, 26, 22), 0), 'radio': (1000, 150, ['VOLTA RADIO & ELECTRIC'], 'thin', CREAM, (18, 40, 58), 1), 'flowers': (1000, 150, ['Rosalie  Flowers'], 'hand', CREAM, (46, 66, 44), 0),
    'diner': (1000, 150, ['THE LAMPLIGHT DINER'], 'deco', RED, (232, 224, 200), 1), 'cigars': (1000, 150, ['CIGARS  SODA  CANDY'], 'slab', GOLD, (84, 24, 18), 0), 'bank': (1000, 150, ['FIRST LAKESHORE BANK'], 'caps', (44, 40, 34), (188, 180, 162), 0),
    'furniture': (1000, 150, ['HALLORAN FURNITURE'], 'old', CREAM, (40, 26, 46), 0), 'heron': (1000, 150, ['THE BLUE HERON'], 'deco', (150, 196, 232), (16, 24, 40), 1), 'garage': (1000, 150, ['VOSS  AUTO REPAIR'], 'block', CREAM, (40, 48, 52), 0),
    'police': (1000, 150, ['POLICE  9TH PRECINCT'], 'caps', (30, 34, 44), (196, 190, 174), 0), 'depot': (1000, 150, ['PORT MERROW STREET RAILWAY'], 'block', CREAM, (54, 26, 20), 0), 'theatre': (1000, 150, ['ORPHEUM'], 'deco', (255, 214, 120), (92, 14, 18), 1),
    'hotel': (180, 900, list('HOTEL'), 'deco', (255, 120, 70), (30, 20, 22), 1), 'eat': (180, 620, list('EATS'), 'wide', (255, 196, 90), (90, 20, 18), 1), 'rooms': (180, 620, list('ROOMS'), 'tall', (240, 220, 180), (36, 40, 50), 0),
    'jazz': (180, 620, list('MUSIC'), 'deco', (120, 200, 250), (16, 20, 38), 1), 'orpheum': (180, 900, list('ORPHEUM'), 'deco', (255, 210, 110), (84, 12, 16), 1),
    'soap': (640, 420, ['PEARL', 'WASHES ALL', '5¢ a cake'], 'fat', (24, 60, 108), (226, 214, 180), 0), 'coal': (640, 420, ['BRANNIGAN', 'COAL & ICE', 'delivered daily'], 'slab', (232, 220, 190), (34, 32, 34), 0),
    'cola': (640, 420, ['Drink', 'SARSA', 'in bottles'], 'hand', (240, 226, 200), (148, 28, 22), 0), 'smokes': (640, 420, ['GOLDEN PIPE', 'Tobacco', 'mild as May'], 'deco', GOLD, (24, 50, 40), 0),
    'rourke': (1000, 150, ['ROURKE BROS. STEVEDORES'], 'block', (222, 210, 180), (26, 46, 34), 0), 'cannery': (1000, 150, ['MERROW FISH CANNERY Co.'], 'slab', (226, 216, 190), (50, 62, 72), 0), 'storage': (1000, 150, ['LAKESHORE COLD STORAGE'], 'block', (30, 30, 30), (196, 188, 168), 0),
    'hospital': (1000, 150, ["ST. BRIDE'S HOSPITAL"], 'caps', (40, 36, 32), (214, 208, 190), 0), 'guns': (1000, 150, ['HARLOW & SON  GUNSMITHS'], 'old', GOLD, (30, 34, 26), 0), 'tunnel': (1000, 150, ['MERROW TUNNEL  1927'], 'block', (40, 38, 36), (176, 170, 158), 0),
    'store': (1000, 150, ['LOON CORNERS  GENERAL STORE'], 'slab', CREAM, (30, 56, 44), 0), 'mill': (1000, 150, ['HARTE & SONS  LUMBER'], 'block', (30, 26, 22), (190, 160, 110), 0), 'airfield': (1000, 150, ['MERROW FLYING CLUB'], 'deco', (30, 40, 70), (222, 212, 188), 0),
    'station': (640, 130, ['UNION STREET'], 'caps', WHITE, (26, 50, 44), 0), 'station2': (640, 130, ['ORPHEUM SQUARE'], 'caps', WHITE, (26, 50, 44), 0), 'gas': (420, 300, ['BEACON', 'GASOLINE'], 'block', WHITE, (150, 34, 26), 1),
    'plate': (256, 128, ['PM·31·406'], 'tall', (226, 206, 120), (22, 36, 60), 0), 'poster1': (300, 420, ['ORPHEUM', 'Clara Whitlock', 'nightly'], 'deco', (240, 210, 140), (110, 24, 28), 0), 'poster2': (300, 420, ['VOTE', 'HALVORSEN', 'for a clean city'], 'block', (30, 40, 70), (222, 212, 188), 0),
    'poster3': (300, 420, ['SHORE ROAD', 'RACE', 'Sunday at noon'], 'block', (24, 24, 24), (214, 160, 60), 0), 'wanted': (300, 420, ['REWARD', '$500', '9th Precinct'], 'slab', (40, 34, 28), (216, 204, 176), 0),
    'mail': (256, 128, ['LETTERS'], 'caps', (232, 222, 190), (22, 44, 34), 0), 'taxi': (256, 100, ['MERROW CAB'], 'tall', (24, 24, 24), (226, 176, 40), 0), 'policecar': (256, 100, ['POLICE'], 'caps', WHITE, (20, 22, 28), 0), 'line6': (420, 100, ['6  HARBOR – PARK'], 'block', (250, 232, 180), (18, 18, 18), 1), 'speed': (150, 190, ['SPEED', '25'], 'tall', BLACK, (232, 226, 208), 0),
    'railroad': (400, 78, ['RAILROAD'], 'block', (24, 22, 20), WHITE, 0), 'crossing': (400, 78, ['CROSSING'], 'block', (24, 22, 20), WHITE, 0), 'railway': (900, 78, ['MERROW & LAKE COUNTRY RAILWAY'], 'caps', (206, 176, 104), (22, 24, 26), 0),
    'country': (420, 300, ['LEAVING', 'PORT MERROW'], 'caps', WHITE, (30, 56, 44), 0), 'motel': (420, 300, ['PINE LODGE', 'cabins'], 'hand', CREAM, (54, 34, 22), 0), 'dairy': (420, 300, ['ASHDOWN', 'FARM'], 'old', (40, 30, 22), (220, 210, 186), 0),
}
BOARDS = {name: (round(b[0] * 0.6), round(b[1] * 0.6), *b[2:]) for name, b in BOARDS.items()}   # Written as if there were room for more.
PLACES = {}
def _pack():
    x = y = row = 0
    for name, (w, h, *_) in sorted(BOARDS.items(), key=lambda b: (-b[1][1], -b[1][0], b[0])):
        if x + w > SIDE: x, y, row = 0, y + row + 4, 0
        PLACES[name] = (x, y, w, h); x += w + 4; row = max(row, h)
    assert y + row <= SIDE, y + row
_pack()

def uv(name, turned=False):
    """Of bottom left, bottom right, top right, top left."""
    x, y, w, h = (v / SIDE for v in PLACES[name]); e = 1.5 / SIDE
    return ((x + e, y + h - e), (x + w - e, y + h - e), (x + w - e, y + e), (x + e, y + e))
def shape(name): return BOARDS[name][0] / BOARDS[name][1]

def make():
    colour, glow, high = Image.new('RGB', (SIDE, SIDE), (60, 56, 50)), Image.new('RGB', (SIDE, SIDE)), Image.new('L', (SIDE, SIDE))
    for name, (w, h, lines, font, ink, ground, lit) in BOARDS.items():
        x, y, _, _ = PLACES[name]; board, light, relief = Image.new('RGB', (w, h), ground), Image.new('RGB', (w, h)), Image.new('L', (w, h), 90)
        draw, shine, raised = ImageDraw.Draw(board), ImageDraw.Draw(light), ImageDraw.Draw(relief)
        edge = max(4, min(w, h) // 22); draw.rectangle((edge, edge, w - edge - 1, h - edge - 1), outline=ink, width=max(2, edge // 3))
        upright = h > w * 2.4; room = (h - 4 * edge) / len(lines)
        for i, words in enumerate(lines):
            size = int(room * (0.95 if upright else 1.0 if len(lines) == 1 else (0.62, 0.86, 0.5)[i % 3]))
            path = DEPS / 'fonts-ofl' / (_F[font] + '.ttf')
            while True:
                letters = ImageFont.truetype(str(path), size); box = letters.getbbox(words)
                if (box[2] - box[0] <= w - 5 * edge and box[3] - box[1] <= room * 0.8) or size < 10: break
                size -= 2
            at = ((w - box[2] - box[0]) / 2, 2 * edge + room * (i + 0.5) - (box[3] + box[1]) / 2)
            draw.text((at[0] + 2, at[1] + 3), words, tuple(v // 3 for v in ground), letters); draw.text(at, words, ink, letters); raised.text(at, words, 255, letters)
            if lit: shine.text(at, words, tuple(min(255, int(v * 1.1)) for v in ink), letters)
        colour.paste(board, (x, y)); glow.paste(light, (x, y)); high.paste(relief, (x, y))
    a = np.asarray(colour, np.float32) / 255; rng = np.random.default_rng(3)
    worn = smooth(rng.standard_normal((SIDE, SIDE)), (9, 3)); worn /= worn.std(); spots = smooth(rng.standard_normal((SIDE, SIDE)), 1.2); spots /= spots.std()
    a = a * (0.92 + 0.05 * worn)[..., None]; a = np.where((spots + worn * 0.6 > 3.0)[..., None], a * 0.5 + 0.12, a)
    store('Signs.jpg', a, 90); half = lambda m: (m[::2, ::2] + m[1::2, ::2] + m[::2, 1::2] + m[1::2, 1::2]) / 4
    relief = np.asarray(high, np.float32) / 255 * 0.006
    store('Signs_n.jpg', half(normal_map(smooth(relief, 1), 0.004, 0.8)), 85)
    lit = np.asarray(glow, np.float32) / 255; store('Signs_e.jpg', half(np.clip(lit + np.dstack([smooth(lit[..., c], 9) for c in range(3)]) * 0.8, 0, 1)), 80)
