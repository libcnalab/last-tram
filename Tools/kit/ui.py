"""What is on the window over the game: fonts, small pictures, and the entities of the interface."""
import shutil
import numpy as np
from PIL import Image, ImageDraw
from .project import ASSETS, DEPS, sidecar
from .scenes import Asset

TITLE, BODY, BOLD, TYPED, TALL = (Asset(f'Fonts/{n}.ttf') for n in ('Limelight-Regular', 'OldStandard-Regular', 'OldStandard-Bold', 'SpecialElite-Regular', 'BebasNeue-Regular'))
CREAM, GOLD, RED, DIM = [236, 226, 204, 255], [214, 172, 92, 255], [200, 60, 44, 255], [170, 164, 150, 255]
PAINT = {'plain': [58, 46, 38, 235], 'highlighted': [150, 108, 48, 255], 'pressed': [110, 76, 34, 255]}

def fonts():
    for name in ('Limelight-Regular', 'OldStandard-Regular', 'OldStandard-Bold', 'SpecialElite-Regular', 'BebasNeue-Regular'):
        out = ASSETS / 'Fonts' / (name + '.ttf'); out.parent.mkdir(parents=True, exist_ok=True)
        if not out.exists(): shutil.copyfile(DEPS / 'fonts-ofl' / (name + '.ttf'), out)
        sidecar(out, 'Font', 'CNA.FontImporter')
    for name in ('OFL.txt',):
        out = ASSETS / 'Fonts' / name
        if not out.exists() and (DEPS / 'fonts-ofl' / name).exists(): shutil.copyfile(DEPS / 'fonts-ofl' / name, out)
        if out.exists(): sidecar(out, 'RawData', 'CNA.RawDataImporter')

def sprite(name, image):
    path = ASSETS / 'Sprites' / name; path.parent.mkdir(parents=True, exist_ok=True)
    import io
    out = io.BytesIO(); image.save(out, 'PNG', optimize=True)
    from .project import write_if_new
    write_if_new(path, out.getvalue()); sidecar(path, 'Texture2D', 'CNA.TextureImporter', {'wrapMode': 'Clamp', 'filterMode': 'Linear'})

def sprites():
    for name, face, rim in (('panel.png', (18, 15, 13, 226), (150, 118, 62, 255)), ('button.png', (255, 255, 255, 255), None)):
        image = Image.new('RGBA', (24, 24)); ImageDraw.Draw(image).rounded_rectangle((0, 0, 23, 23), 5, fill=face, outline=rim); sprite(name, image)
    sprite('white.png', Image.new('RGBA', (8, 8), (255, 255, 255, 255)))
    # The radar one has at the wheel: a dark disc with rings, a mark for each car about, oneself in the middle, and a cross for where one is to go.
    image = Image.new('RGBA', (300, 300)); d = ImageDraw.Draw(image); d.ellipse((4, 4, 295, 295), fill=(14, 16, 14, 190), outline=(190, 150, 80, 255), width=6)
    for r in (48, 96): d.ellipse((150 - r, 150 - r, 150 + r, 150 + r), outline=(90, 100, 84, 150), width=2)
    d.line((150, 10, 150, 290), fill=(90, 100, 84, 120), width=2); d.line((10, 150, 290, 150), fill=(90, 100, 84, 120), width=2); sprite('radar.png', image.resize((150, 150), Image.LANCZOS))
    image = Image.new('RGBA', (48, 48)); ImageDraw.Draw(image).ellipse((6, 6, 41, 41), fill=(255, 255, 255, 255), outline=(10, 10, 10, 255), width=5); sprite('blip.png', image.resize((24, 24), Image.LANCZOS))
    image = Image.new('RGBA', (48, 48)); d = ImageDraw.Draw(image); d.polygon([(24, 4), (40, 42), (24, 33), (8, 42)], fill=(240, 236, 220, 255), outline=(10, 10, 10, 255)); sprite('radarself.png', image.resize((24, 24), Image.LANCZOS))
    image = Image.new('RGBA', (48, 48)); d = ImageDraw.Draw(image)
    for a, b in (((8, 8), (40, 40)), ((40, 8), (8, 40))): d.line((a, b), (10, 10, 10, 255), 12); d.line((a, b), (214, 50, 40, 255), 7)
    sprite('radarcross.png', image.resize((24, 24), Image.LANCZOS))
    for name, colour in (('cop.png', (40, 80, 190, 255)), ('mob.png', (190, 40, 30, 255))):
        image = Image.new('RGBA', (56, 56)); ImageDraw.Draw(image).ellipse((14, 14, 42, 42), fill=colour, outline=(240, 236, 220, 255), width=4); sprite(name, image)
    image = Image.new('RGBA', (64, 64)); d = ImageDraw.Draw(image)
    for a, b in (((32, 6), (32, 24)), ((32, 40), (32, 58)), ((6, 32), (24, 32)), ((40, 32), (58, 32))): d.line((a, b), (0, 0, 0, 200), 5); d.line((a, b), (240, 236, 220, 255), 2)
    d.ellipse((30, 30, 34, 34), fill=(240, 236, 220, 255)); sprite('cross.png', image)
    image = Image.new('RGBA', (64, 64)); d = ImageDraw.Draw(image); d.polygon([(32, 4), (54, 44), (32, 34), (10, 44)], fill=(214, 172, 92, 255), outline=(20, 16, 10, 255)); sprite('arrow.png', image)
    # The speedometer of a car: a dial from nought to a hundred miles an hour over two thirds of a circle, and its needle.
    import math
    from PIL import ImageFont
    size = 512; image = Image.new('RGBA', (size, size)); d = ImageDraw.Draw(image); mid = size / 2
    d.ellipse((6, 6, size - 6, size - 6), fill=(16, 14, 12, 215), outline=(190, 150, 80, 255), width=9); d.ellipse((30, 30, size - 30, size - 30), outline=(90, 72, 44, 255), width=2)
    figures = ImageFont.truetype(str(ASSETS / 'Fonts' / 'BebasNeue-Regular.ttf'), 46); small = ImageFont.truetype(str(ASSETS / 'Fonts' / 'BebasNeue-Regular.ttf'), 30)
    for mph in range(0, 101, 5):
        a = math.radians(120 - 240 * mph / 100); out, inner = mid - 40, mid - (66 if mph % 20 == 0 else 54 if mph % 10 == 0 else 48)      # Counted from straight up, to the left first.
        p = lambda r: (mid - r * math.sin(a), mid - r * math.cos(a)); d.line((p(inner), p(out)), (236, 226, 204, 255), 5 if mph % 20 == 0 else 3)
        if mph % 20 == 0: x, y = p(mid - 104); d.text((x, y), str(mph), font=figures, fill=(236, 226, 204, 255), anchor='mm')
    d.text((mid, mid + 96), 'MPH', font=small, fill=(214, 172, 92, 255), anchor='mm'); sprite('dial.png', image.resize((256, 256), Image.LANCZOS))
    # The same in kilometres: a hundred and sixty of them where the hundred miles are, so that one needle serves both.
    image = Image.new('RGBA', (size, size)); d = ImageDraw.Draw(image)
    d.ellipse((6, 6, size - 6, size - 6), fill=(16, 14, 12, 215), outline=(190, 150, 80, 255), width=9); d.ellipse((30, 30, size - 30, size - 30), outline=(90, 72, 44, 255), width=2)
    for kmh in range(0, 161, 10):
        a = math.radians(120 - 240 * kmh / 160.934); out, inner = mid - 40, mid - (66 if kmh % 40 == 0 else 54 if kmh % 20 == 0 else 48)
        p = lambda r: (mid - r * math.sin(a), mid - r * math.cos(a)); d.line((p(inner), p(out)), (236, 226, 204, 255), 5 if kmh % 40 == 0 else 3)
        if kmh % 40 == 0: x, y = p(mid - 108); d.text((x, y), str(kmh), font=figures, fill=(236, 226, 204, 255), anchor='mm')
    d.text((mid, mid + 96), 'KM/H', font=small, fill=(214, 172, 92, 255), anchor='mm'); sprite('dialkm.png', image.resize((256, 256), Image.LANCZOS))
    image = Image.new('RGBA', (size, size)); d = ImageDraw.Draw(image); d.polygon([(mid - 7, mid + 44), (mid + 7, mid + 44), (mid + 2, 62), (mid - 2, 62)], fill=(206, 66, 46, 255)); d.ellipse((mid - 22, mid - 22, mid + 22, mid + 22), fill=(40, 34, 28, 255), outline=(190, 150, 80, 255), width=4)
    sprite('needle.png', image.resize((256, 256), Image.LANCZOS))
    # A drop of rain as one sees it fall: a streak, faint at both ends.
    a = np.zeros((64, 16, 4), np.float32); a[..., :3] = (205, 214, 228); a[:, 7:9, 3] = (np.sin(np.linspace(0, np.pi, 64)) ** 0.6 * 255)[:, None]; a[:, 6, 3] = a[:, 9, 3] = a[:, 7, 3] * 0.35
    sprite('rain.png', Image.fromarray(a.astype(np.uint8), 'RGBA'))
    # And as it strikes: a low crown, wider than it is high, with the drops it throws up.
    y, x = np.mgrid[0:64, 0:64] / 63.0 * 2 - 1; foot = np.exp(-((x / 0.5) ** 2 + ((y - 0.6) / 0.13) ** 2)); up = sum(w * np.exp(-(((x - cx) / r) ** 2 + ((y - cy) / r) ** 2)) for cx, cy, r, w in ((-0.5, 0.15, 0.09, 0.8), (-0.22, -0.2, 0.08, 1.0), (0.08, 0.2, 0.1, 0.8), (0.3, -0.35, 0.07, 0.9), (0.55, 0.1, 0.08, 0.7)))
    a = np.zeros((64, 64, 4), np.float32); a[..., :3] = (222, 230, 240); a[..., 3] = np.clip(foot * 0.55 + up, 0, 1) * 255; sprite('splash.png', Image.fromarray(a.astype(np.uint8), 'RGBA'))
    # A vignette for the menu: dark at the edges.
    y, x = np.mgrid[0:256, 0:256]; r = np.hypot((x - 127.5) / 127.5, (y - 127.5) / 127.5); a = np.clip((r - 0.45) * 1.5, 0, 1) ** 1.5 * 235
    sprite('shade.png', Image.fromarray(np.dstack([np.zeros((256, 256, 3)), a]).astype(np.uint8), 'RGBA'))

BINDS = [('MoveY+', 'Forward'), ('MoveY-', 'Back'), ('MoveX-', 'Left'), ('MoveX+', 'Right'), ('Walk', 'Walk'), ('WalkToggle', 'Walk for good'), ('Jump', 'Jump'), ('Crouch', 'Crouch'), ('Use', 'Action'), ('Fire', 'Fire'), ('Reload', 'Reload'), ('Holster', 'Hide weapon'), ('Drop', 'Drop weapon'), ('NextArm', 'Next weapon'), ('PrevArm', 'Weapon before'), ('Inventory', 'Inventory'), ('Objectives', 'Objectives'), ('Map', 'City map'), ('HandBrake', 'Hand brake'), ('Limiter', 'Speed limiter'), ('Horn', 'Horn'), ('Gears', 'Gears by hand'), ('GearUp', 'Gear up'), ('GearDown', 'Gear down'), ('Clutch', 'Clutch'), ('Camera', 'Change view'), ('LookLeft', 'Look left'), ('LookRight', 'Look right'), ('Skip', 'Skip a scene'), ('Pause', 'Pause')]
BOX = [66, 50, 38, 255]      # Of a tick, before it is set.
def text(words, size=22, align='Center', color=CREAM, font=BODY):
    # What is written in a light colour has a soft dark edge, to be read before the sky as well as before a wall.
    return {'text': words, 'font': font, 'size': size, 'color': color, 'alignment': align, 'origin': 'Middle', **({'shadow': [10, 8, 6, 150]} if sum(color[:3]) > 330 else {})}
def element(width, height, anchor='Center', **more): return {'size': [width, height], 'anchor': anchor, **more}
PANEL = {'texture': Asset('Sprites/panel.png'), 'border': 8}
def up(at): return (at[0], -at[1])     # Written as on a screen, down the window; a scene with +Y up counts upwards.
def label(s, parent, name, at, wide, high, anchor, words='', size=22, align='Center', **more): return s.add(name, up(at), parent=parent, UiElement=element(wide, high, anchor), Text={**text(words, size, align), **more})
def button(s, parent, name, words, first=False, width=300, size=21, **more):
    return s.add(name, parent=parent, UiElement=element(width, 44, focused=first), UiImage={'texture': Asset('Sprites/button.png'), 'border': 8, 'color': PAINT['plain']},
                 UiButton={'highlighted': PAINT['highlighted'], 'pressed': PAINT['pressed'], **more}, Text=text(words, size, font=TALL))
def item(s, parent, name, words, first=False, width=360):
    """A line of a menu: words alone, with a bar behind the one that is chosen."""
    return s.add(name, parent=parent, UiElement=element(width, 42, focused=first), UiImage={'texture': Asset('Sprites/white.png'), 'color': [0, 0, 0, 0]},
                 UiButton={'highlighted': [170, 120, 50, 150], 'pressed': [200, 150, 70, 200], 'disabled': [0, 0, 0, 0]}, Text=text('   ' + words, 26, 'Left', font=BOLD))
def sound(s, parent, name, clip, **more): return s.add(name, parent=parent, AudioSource={'clip': Asset(f'Sounds/{clip}.wav'), **more})

def loading(s, root):
    """What one looks at while a scene is loaded: a postcard of the place, its name and something worth knowing, over the
    dark the picture has faded to. A scene begins with it, as its first picture is the one that takes long; the game
    (Source/Loading.cpp) lets it fade."""
    from .views import CARDS
    name, card = next(((n, c) for n, c in CARDS.items() if s.name.split('/')[-1] in c['for']), ('avenue', {'says': 'Port Merrow'}))
    box = s.add('Loading', parent=root, UiElement=element(100, 100, stretch='Both', overCurtain=True))
    s.add('LoadingDark', parent=box, UiElement=element(100, 100, stretch='Both'), UiImage={'texture': Asset('Sprites/white.png'), 'color': [0, 0, 0, 255]})
    s.add('LoadingCard', parent=box, UiElement=element(100, 100, stretch='Both'), UiImage={'texture': Asset(f'Textures/Loading/{name}.jpg'), 'keepShape': True})
    s.add('LoadingShade', parent=box, UiElement=element(100, 118, 'Bottom', stretch='Width'), UiImage={'texture': Asset('Sprites/white.png'), 'color': [14, 11, 9, 185]})
    label(s, box, 'LoadingWord', (48, -64), 1100, 48, 'BottomLeft', card['says'], 36, 'Left', font=TITLE, color=GOLD)
    label(s, box, 'LoadingHint', (48, -22), 1150, 30, 'BottomLeft', '', 20, 'Left', font=BODY, color=CREAM)

def hud(s, **game):
    """All that a scene in which one plays shows over the picture, and the `Game` that fills it in."""
    root = s.add('Hud', UiElement=element(100, 100, stretch='Both'), G_Game=game)
    s.add('HudDark', parent=root, enabled=False, UiElement=element(100, 100, stretch='Both'), UiImage={'texture': Asset('Sprites/white.png'), 'color': [0, 0, 0, 0]})      # What a door is gone through in.
    bars = s.add('HudBars', parent=root, enabled=False, UiElement=element(100, 100, stretch='Both'))
    for name, anchor in (('BarTop', 'Top'), ('BarBottom', 'Bottom')): s.add(name, parent=bars, UiElement=element(100, 86, anchor, stretch='Width'), UiImage={'texture': Asset('Sprites/white.png'), 'color': [0, 0, 0, 255]})
    label(s, root, 'HudGoal', (24, 18), 760, 30, 'TopLeft', '', 22, 'Left', font=BOLD)
    label(s, root, 'HudNote', (24, 52), 1100, 26, 'TopLeft', '', 19, 'Left', color=[246, 212, 132, 255], font=BOLD)
    label(s, root, 'HudFps', (-24, 54), 980, 22, 'TopRight', '', 15, 'Right', font=TALL, color=DIM)
    label(s, root, 'HudWanted', (-24, 18), 460, 30, 'TopRight', '', 24, 'Right', font=TALL, color=RED)
    label(s, root, 'HudWatch', (-24, 84), 300, 34, 'TopRight', '', 30, 'Right', font=TALL, color=GOLD)      # The watch: what is left of the time one was given.
    arrow = s.add('HudArrow', up((0, 16)), parent=root, enabled=False, UiElement=element(56, 56, 'Top'))
    s.add('HudArrowTurn', parent=arrow, UiElement=element(44, 44), UiImage={'texture': Asset('Sprites/arrow.png')})
    label(s, root, 'HudDistance', (0, 74), 200, 24, 'Top', '', 18, font=TALL)
    label(s, root, 'HudTitle', (0, 150), 1100, 70, 'Top', '', 54, font=TITLE, color=GOLD)
    # Bottom left, as one is used to: how much life is left, as a number and as a bar; the money; how fast the car goes.
    label(s, root, 'HudHealthText', (24, -20), 70, 44, 'BottomLeft', '100', 44, 'Left', font=TALL)
    label(s, root, 'HudHealthWord', (92, -17), 80, 18, 'BottomLeft', 'HEALTH', 14, 'Left', font=TALL, color=DIM)
    s.add('HudHealth', up((92, -36)), parent=root, UiElement=element(150, 10, 'BottomLeft'), UiProgress={'value': 100.0, 'maximum': 100.0, 'background': [30, 24, 20, 200], 'fill': [170, 52, 40, 255]})
    label(s, root, 'HudMoney', (24, -70), 210, 24, 'BottomLeft', '', 22, 'Left', font=TALL, color=GOLD)
    label(s, root, 'HudSpeed', (24, -100), 210, 36, 'BottomLeft', '', 32, 'Left', font=TALL)
    # The map, unfolded over everything.
    sheet = s.add('MapScreen', parent=root, enabled=False, UiElement=element(100, 100, stretch='Both'), UiImage={'texture': Asset('Sprites/white.png'), 'color': [0, 0, 0, 170]})
    from . import maps
    paper = s.add('MapPaper', up((0, -8)), parent=sheet, UiElement=element(maps.WIDE, maps.HIGH), UiImage={'texture': Asset('Sprites/map.png')})
    s.add('MapMark', parent=paper, UiElement=element(28, 28, 'TopLeft'), UiImage={'texture': Asset('Sprites/dot.png')})
    # Who else is about in a car: the police in blue, the mob in red. As many marks as the game ever shows.
    for k in range(8): s.add(f'MapCop{k}', parent=paper, enabled=False, UiElement=element(28, 28, 'TopLeft'), UiImage={'texture': Asset('Sprites/cop.png')})
    for k in range(6): s.add(f'MapMob{k}', parent=paper, enabled=False, UiElement=element(28, 28, 'TopLeft'), UiImage={'texture': Asset('Sprites/mob.png')})
    s.add('MapPlayer', parent=paper, UiElement=element(28, 28, 'TopLeft'), UiImage={'texture': Asset('Sprites/here.png')})
    region = s.add('MapRegion', up((0, -8)), parent=sheet, enabled=False, UiElement=element(maps.RWIDE, maps.RHIGH), UiImage={'texture': Asset('Sprites/region.png')})
    s.add('RegionMark', parent=region, UiElement=element(28, 28, 'TopLeft'), UiImage={'texture': Asset('Sprites/dot.png')}); s.add('RegionPlayer', parent=region, UiElement=element(28, 28, 'TopLeft'), UiImage={'texture': Asset('Sprites/here.png')})
    label(s, sheet, 'MapNote', (0, -14), 900, 24, 'Bottom', 'You are the red arrow.   Blue cross: where to go.   Blue dot: police.   Red dot: the mob.', 18, font=TALL, color=CREAM)
    label(s, root, 'HudAmmo', (-24, -24), 320, 28, 'BottomRight', '', 22, 'Right', font=TALL)
    dial = s.add('HudDial', up((-26, -58)), parent=root, enabled=False, UiElement=element(156, 156, 'BottomRight'))
    s.add('HudDialMiles', parent=dial, UiElement=element(156, 156), UiImage={'texture': Asset('Sprites/dial.png')}); s.add('HudDialKm', parent=dial, enabled=False, UiElement=element(156, 156), UiImage={'texture': Asset('Sprites/dialkm.png')})
    s.add('HudNeedle', parent=dial, UiElement=element(156, 156), UiImage={'texture': Asset('Sprites/needle.png')})
    # Petrol: a bar across the foot of the dial, full when the tank is.
    label(s, dial, 'HudGear', (0, -36), 40, 22, 'Center', '', 20, font=TALL, color=GOLD)      # The gear one is in, in the middle of the dial.
    label(s, dial, 'HudFuelWord', (0, 43), 60, 12, 'Center', 'PETROL', 10, font=TALL, color=DIM)
    s.add('HudFuel', up((0, 55)), parent=dial, UiElement=element(62, 6), UiProgress={'value': 50.0, 'maximum': 50.0, 'background': [30, 24, 20, 230], 'fill': [214, 172, 92, 255]})
    # At the wheel, top left under what is asked: where one's car is among the others. Green the town's, blue the police's, red
    # whoever is after one, yellow the streetcars.
    radar = s.add('HudRadar', up((24, 92)), parent=root, enabled=False, UiElement=element(150, 150, 'TopLeft'), UiImage={'texture': Asset('Sprites/radar.png')})
    for k in range(20): s.add(f'Radar{k}', parent=radar, enabled=False, UiElement=element(11, 11), UiImage={'texture': Asset('Sprites/blip.png')})
    s.add('RadarMark', parent=radar, enabled=False, UiElement=element(16, 16), UiImage={'texture': Asset('Sprites/radarcross.png')}); s.add('RadarSelf', parent=radar, UiElement=element(15, 15), UiImage={'texture': Asset('Sprites/radarself.png')})
    label(s, root, 'HudLimiter', (-190, -70), 120, 24, 'BottomRight', '', 18, 'Right', font=TALL, color=GOLD)
    label(s, root, 'HudPrompt', (0, -150), 700, 30, 'Bottom', '', 21, font=BOLD)
    label(s, root, 'HudAsk', (400, -190), 400, 116, 'Bottom', '', 20, 'Left', font=BOLD, color=CREAM)      # What one can ask whoever has answered: a line for each key.
    # A bar for what takes a moment of holding a button: a blow that is wound up, a door that is forced.
    s.add('HudBar', up((0, -190)), parent=root, enabled=False, UiElement=element(240, 10, 'Bottom'), UiProgress={'value': 0.0, 'maximum': 1.0, 'background': [30, 24, 20, 220], 'fill': [214, 172, 92, 255]})
    # Those who are with one, and how they are: over one's own health.
    label(s, root, 'HudFriends', (24, -128), 420, 22, 'BottomLeft', '', 18, 'Left', font=TALL, color=CREAM)
    label(s, root, 'Subtitle', (0, -92), 1100, 56, 'Bottom', '', 24, font=BODY, width=1080.0)
    s.add('HudCross', parent=root, enabled=False, UiElement=element(40, 40), UiImage={'texture': Asset('Sprites/cross.png')})
    # What one reads while one plays, in one group: while something is only watched, a cutscene or the intro, the game
    # puts all of it away at once and the picture is the picture.
    label(s, root, 'HudQuarter', (0, -44), 600, 34, 'Bottom', '', 26, font=TALL, color=CREAM)      # The ward one has just come into, for a few seconds.
    play = s.add('HudPlay', parent=root, UiElement=element(100, 100, stretch='Both'))
    for e in s.entities:
        if e['name'] in ('HudGoal', 'HudWanted', 'HudWatch', 'HudArrow', 'HudDistance', 'HudHealthText', 'HudHealthWord', 'HudHealth', 'HudMoney', 'HudSpeed', 'HudAmmo', 'HudDial', 'HudRadar', 'HudLimiter',
                         'HudPrompt', 'HudAsk', 'HudBar', 'HudFriends', 'HudCross', 'HudQuarter') and e.get('parent') == root: e['parent'] = play
    for name, clip in (('GoalSound', 'goal'), ('FailedSound', 'failed'), ('CoinSound', 'coin'), ('WhistleSound', 'whistle')): sound(s, root, name, clip, volume=0.7)
    # What people in the street say, and what one says to them first: a sound for each line.
    from . import voices
    talk = s.add('Chatter', parent=root)
    for name, clip in voices.chatter(): s.add(name, parent=talk, AudioSource={'clip': Asset(f'Voices/{clip}.wav'), 'volume': 1.0, 'group': 'Voices'})
    keys = s.add('PauseKeys', parent=root, enabled=False, UiElement=element(1240, 440))        # On either side of that menu, as they are set: the game writes them.
    for side, key in ((-1, 'PauseFoot'), (1, 'PauseWheel')):
        sheet = s.add(key + ' Sheet', up((side * 418, 0)), parent=keys, UiElement=element(400, 440), UiImage=PANEL)
        s.add(key + ' Head', up((0, -190)), parent=sheet, UiElement=element(360, 34), Text=text('ON FOOT' if side < 0 else 'AT THE WHEEL', 21, font=TITLE, color=GOLD))
        for part, at, wide, align, colour in (('Keys', -98, 176, 'Right', GOLD), ('What', 92, 180, 'Left', CREAM)):
            s.add(key + part, up((at, 20)), parent=sheet, UiElement=element(wide, 376), Text={**text('', 16, align, color=colour), 'origin': 'Top'})
    for name, head, buttons in (('PauseMenu', 'A MOMENT', (('Resume', 'Go on'), ('Restart', 'From the last save'), ('Leave', 'Leave the game'))),
                                ('FailedMenu', 'IT WENT WRONG', (('Retry', 'Once more'), ('LeaveFailed', 'Leave the game'))), ('DoneMenu', 'DONE', (('Onward', 'Go on'),))):
        box = s.add(name, parent=root, enabled=False, UiElement=element(420, 150 + 56 * len(buttons) + (40 if name == 'FailedMenu' else 0)), UiImage=PANEL, UiLayout={'gather': 'Middle', 'spacing': 12})
        s.add(name + 'Head', parent=box, UiElement=element(380, 52), Text=text(head, 36, font=TITLE, color=GOLD))
        if name == 'FailedMenu': s.add('FailedWhy', parent=box, UiElement=element(380, 34), Text=text('', 20))
        for k, (key, words) in enumerate(buttons): button(s, box, key, words, k == 0)
    loading(s, root)
    return root

def slider(s, parent, name, words, first=False):
    row = s.add(name + ' Row', parent=parent, UiElement=element(420, 36), UiLayout={'direction': 'Row', 'padding': [0, 0], 'spacing': 14})
    s.add(name + ' Label', parent=row, UiElement=element(170, 34), Text=text(words, 20, 'Left'))
    s.add(name, parent=row, UiElement=element(230, 22, focused=first), UiSlider={'value': 0.8, 'step': 0.1, 'fill': PAINT['highlighted'], 'track': [40, 32, 26, 255]})

CHAPTERS = ['The Last Tram', 'A Cup of Rye', 'Harvest', 'Shore Road', 'The Quiet Car', 'Inventory', 'Last Stop']
CREDITS = """LAST TRAM
A story of Port Merrow, 1931. All of it is made up.

Made with CNA Studio and the CNA engine.
The town, its cars, its signs and its noises are made by the programs in Tools.

People: MakeHuman base mesh and assets (CC0), put together with MPFB.
How they move: derived from the CMU Graphics Lab Motion Capture Database, mocap.cs.cmu.edu,
created with funding from NSF EIA-0196217.
Surfaces, skies and small things: Poly Haven (CC0).
Voices: Piper, with the LibriTTS-R voices (CC BY 4.0).
Type: Limelight, Old Standard, Bebas Neue, Special Elite and others (SIL OFL, Apache 2.0).

See docs/SOURCES.md for all of it."""
def menu(s):
    """The pages of the menu, and the `Menu` that turns them."""
    root = s.add('Menu', UiElement=element(100, 100, stretch='Both'), G_Menu={})
    s.add('Shade', parent=root, UiElement=element(100, 100, stretch='Both'), UiImage={'texture': Asset('Sprites/shade.png')})
    label(s, root, 'Name', (70, 54), 760, 110, 'TopLeft', 'LAST TRAM', 92, 'Left', font=TITLE, color=GOLD)
    label(s, root, 'Where', (76, 158), 760, 34, 'TopLeft', 'Port Merrow  ·  1931', 26, 'Left', font=BODY)
    main = s.add('MainPage', up((70, 95)), parent=root, UiElement=element(380, 520, 'Left'), UiLayout={'gather': 'Middle', 'spacing': 2, 'padding': [0, 0]})
    for k, (name, words) in enumerate((('Continue', 'CONTINUE'), ('New', 'NEW GAME'), ('Load', 'LOAD GAME'), ('Tutor', 'TUTORIAL'), ('Rides', 'FREE RIDE'), ('Cars', 'CAR ENCYCLOPEDIA'), ('Settings', 'OPTIONS'), ('Intro', 'INTRO'), ('Makers', 'CREDITS'),
                                       ('Who', 'PLAYER:  ONE'), ('Quit', 'QUIT'))):
        item(s, main, name, words, name == 'New')
    chapters = s.add('ChaptersPage', up((70, 70)), parent=root, enabled=False, UiElement=element(460, 400, 'Left'), UiLayout={'gather': 'Middle', 'spacing': 4, 'padding': [0, 0]})
    for k, title in enumerate(CHAPTERS): item(s, chapters, f'Chapter{k + 1}', f'{k + 1}.  {title.upper()}', k == 0, 440)
    item(s, chapters, 'BackChapters', 'BACK', False, 440)
    rides = s.add('RidesPage', up((70, 100)), parent=root, enabled=False, UiElement=element(520, 500, 'Left'), UiLayout={'gather': 'Middle', 'spacing': 3, 'padding': [0, 0]})
    for k, (name, words) in enumerate((('Ride', 'THE CITY BY DAY'), ('RideNight', 'THE CITY BY NIGHT'), ('RideCountry', 'THE COUNTRYSIDE'), ('RideWeather', 'WEATHER:  FAIR'), ('RideCar', 'CAR:  MARLOW SIX'), ('RideCars', 'TRAFFIC:  USUAL'), ('RideWalkers', 'PEOPLE:  USUAL'),
                                       ('RidePolice', 'POLICE:  USUAL'), ('RideMob', 'GANGSTERS:  FEW'), ('RideExtreme', 'FREE RIDE EXTREME'), ('BackRides', 'BACK'))): item(s, rides, name, words, k == 0, 500)
    album = s.add('AlbumPage', up((70, 40)), parent=root, enabled=False, UiElement=element(520, 420, 'Left'), UiImage=PANEL, UiLayout={'gather': 'Middle', 'spacing': 10})
    s.add('CarName', parent=album, UiElement=element(480, 60), Text=text('', 44, font=TITLE, color=GOLD))
    s.add('CarSays', parent=album, UiElement=element(480, 120), Text={**text('', 20), 'width': 470.0})
    row = s.add('Album Row', parent=album, UiElement=element(480, 48), UiLayout={'direction': 'Row', 'padding': [0, 0], 'spacing': 12, 'gather': 'Middle'})
    button(s, row, 'PreviousCar', 'Before', False, 150); button(s, row, 'NextCar', 'Next', True, 150); button(s, row, 'BackAlbum', 'Back', False, 150)
    # Options, as the game it takes after has them: a short list, and a page each for the controls, for what one hears,
    # for what one sees, and for the rest.
    options = s.add('OptionsPage', up((70, 70)), parent=root, enabled=False, UiElement=element(460, 300, 'Left'), UiLayout={'gather': 'Middle', 'spacing': 4, 'padding': [0, 0]})
    for k, (name, words) in enumerate((('OptControls', 'CONTROLS'), ('OptAudio', 'AUDIO'), ('OptVideo', 'VIDEO'), ('OptGame', 'GAME'), ('BackOptions', 'BACK'))): item(s, options, name, words, k == 0, 440)
    def toggle(parent, name, words, on):
        row = s.add(name + ' Row', parent=parent, UiElement=element(420, 36), UiLayout={'direction': 'Row', 'padding': [0, 0], 'spacing': 14})
        s.add(name + ' Label', parent=row, UiElement=element(230, 34), Text=text(words, 20, 'Left')); s.add(name, parent=row, UiElement=element(34, 34), UiToggle={'on': on, 'box': BOX, 'mark': GOLD})
    def page(name, head, high):
        box = s.add(name + 'Page', up((70, 10)), parent=root, enabled=False, UiElement=element(480, high, 'Left'), UiImage=PANEL, UiLayout={'gather': 'Middle', 'spacing': 12})
        s.add(name + ' Head', parent=box, UiElement=element(420, 50), Text=text(head, 34, font=TITLE, color=GOLD)); return box
    audio = page('Audio', 'AUDIO', 380)
    for k, (name, words) in enumerate((('Sound', 'All sound'), ('Music', 'Music'), ('Cars', 'Cars'), ('Voices', 'Speech'))): slider(s, audio, name, words, k == 0)
    button(s, audio, 'BackAudio', 'Back', False, 200)
    video = page('Video', 'VIDEO', 680)
    toggle(video, 'Fullscreen', 'Whole screen', False); s.add('Keys', parent=video, UiElement=element(420, 22), Text=text('F11 does the same at any time', 15, color=DIM))
    # The level of detail sets all that follows it at once; each can be set by itself too. Lower is faster.
    button(s, video, 'Detail', 'Graphics:  MEDIUM', False, 420)
    slider(s, video, 'View', 'Draw distance'); button(s, video, 'Shadows', 'Shadows:  NEAR', False, 420); button(s, video, 'LampsEach', 'Lamps a surface:  2', False, 420); button(s, video, 'Scale', 'Picture:  80 %', False, 420)
    s.add('Video Hint', parent=video, UiElement=element(420, 40), Text={**text('A slow machine gains most from a smaller picture and from fewer lamps by night.', 15, color=DIM), 'width': 410.0})
    toggle(video, 'Fps', 'Frames a second', False)
    # Which driver draws the game: one named llvmpipe draws on the processor, and no setting here makes that fast.
    s.add('Drawn By', parent=video, UiElement=element(420, 22), Text=text('', 14, color=DIM)); button(s, video, 'BackVideo', 'Back', False, 200)
    game = page('Game', 'GAME', 350)
    toggle(game, 'Metric', 'Speed in km/h', False); toggle(game, 'Subtitles', 'Subtitles', True); toggle(game, 'Rumble', 'Gamepad shakes', True); button(s, game, 'BackGame', 'Back', False, 200)
    controls = s.add('ControlsPage', up((70, 0)), parent=root, enabled=False, UiElement=element(900, 700, 'Left'), UiImage=PANEL, UiLayout={'gather': 'Middle', 'spacing': 6})
    s.add('Controls Head', parent=controls, UiElement=element(800, 44), Text=text('CONTROLS', 32, font=TITLE, color=GOLD))
    s.add('Controls Hint', parent=controls, UiElement=element(800, 22), Text=text('Choose a line and press the key or the button that is to do it. Esc, or Start, leaves it as it is.', 15, color=DIM))
    mouse = s.add('Mouse Row', parent=controls, UiElement=element(860, 36), UiLayout={'direction': 'Row', 'padding': [0, 0], 'spacing': 14, 'gather': 'Middle'})
    s.add('Look Label', parent=mouse, UiElement=element(150, 34), Text=text('Speed of looking', 19, 'Left')); s.add('Look', parent=mouse, UiElement=element(230, 22), UiSlider={'value': 0.4, 'step': 0.1, 'fill': PAINT['highlighted'], 'track': [40, 32, 26, 255]})
    s.add('Invert Label', parent=mouse, UiElement=element(170, 34), Text=text('Up is down', 19, 'Right')); s.add('Invert', parent=mouse, UiElement=element(34, 34), UiToggle={'on': False, 'box': BOX, 'mark': GOLD})
    columns = s.add('Controls Columns', parent=controls, UiElement=element(860, 480), UiLayout={'direction': 'Row', 'padding': [0, 0], 'spacing': 20})
    for half in range(2):
        column = s.add(f'Controls Column {half}', parent=columns, UiElement=element(420, 480), UiLayout={'gather': 'Begin', 'spacing': 2, 'padding': [0, 0]})
        for name, words in BINDS[half * 15:(half + 1) * 15]:
            s.add('Bind ' + name, parent=column, UiElement=element(416, 30), UiImage={'texture': Asset('Sprites/white.png'), 'color': [0, 0, 0, 0]}, UiButton={'highlighted': [170, 120, 50, 150], 'pressed': [200, 150, 70, 200], 'disabled': [0, 0, 0, 0]}, Text=text('  ' + words, 17, 'Left'))
    row = s.add('Controls Row', parent=controls, UiElement=element(520, 48), UiLayout={'direction': 'Row', 'padding': [0, 0], 'spacing': 12, 'gather': 'Middle'})
    button(s, row, 'DefaultKeys', 'As they were', False, 240); button(s, row, 'BackControls', 'Back', True, 240)
    credits = s.add('CreditsPage', up((70, 20)), parent=root, enabled=False, UiElement=element(760, 500, 'Left'), UiImage=PANEL, UiLayout={'gather': 'Middle', 'spacing': 10})
    s.add('Credits Text', parent=credits, UiElement=element(720, 400), Text={**text(CREDITS, 18), 'width': 710.0})
    button(s, credits, 'BackCredits', 'Back', True, 300)
    loading(s, root)
    return root
