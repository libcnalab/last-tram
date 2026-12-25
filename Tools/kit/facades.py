"""The walls of Port Merrow: four windows wide and three floors high, to be repeated both ways, and what is at the street."""
import random
import numpy as np
from .pictures import Canvas
from .shapes import Material, Shape

BAY, FLOOR = 2.56, 10.24 / 3
WIDE, HIGH = 4 * BAY, 3 * FLOOR
STREET = 4.6         # How high the ground floor is.
WARM = [(1.0, 0.72, 0.38), (1.0, 0.8, 0.5), (0.95, 0.62, 0.3), (1.0, 0.86, 0.62)]

def sash(c, x, y, w, h, rng, frame=(0.75, 0.72, 0.64), deep=0.14, panes=(1, 1), lit=0.36, curtains=0.6):
    """A window that slides up, set back in the wall."""
    c.paint(x - 0.02, y - 0.02, w + 0.04, h + 0.04, [f * 0.8 for f in frame], -deep * 0.55, 0.55)
    light = np.array(rng.choice(WARM)) * rng.uniform(0.55, 1.0) if rng.random() < lit else None
    kind = rng.random(); rail = y + h * rng.choice([0.5, 0.5, 0.5, 0.62])
    c.glass(x + 0.05, y + 0.05, w - 0.1, h - 0.1, -deep, light=light, seed=rng.random() * 6)
    if kind < curtains:
        cloth = np.array(rng.choice([(0.62, 0.58, 0.5), (0.5, 0.42, 0.34), (0.6, 0.6, 0.56), (0.36, 0.2, 0.16)]))
        glow = None if light is None else light * cloth * 1.3
        if kind < curtains * 0.5:     # A blind, drawn so far.
            far = h * rng.uniform(0.2, 0.75); part = [(x + 0.06, y + 0.05, w - 0.12, far)]
        else:
            side = w * rng.uniform(0.18, 0.34); part = [(x + 0.06, y + 0.05, side, h - 0.1), (x + w - 0.06 - side, y + 0.05, side, h - 0.1)]
        for p in part:
            c.paint(*p, cloth * 0.62, -deep - 0.02, 0.5, 0.1)
            if glow is not None: r, k = c.cut(*p); c.glow[r, k] = glow
    bar = 0.045
    c.paint(x + 0.03, rail - 0.03, w - 0.06, 0.06, frame, -deep + 0.045, 0.5)
    for a in (x + 0.03, x + w - 0.03 - bar): c.paint(a, y + 0.03, bar, h - 0.06, frame, -deep + 0.03, 0.5)
    for b in (y + 0.03, y + h - 0.03 - bar): c.paint(x + 0.03, b, w - 0.06, bar, frame, -deep + 0.03, 0.5)
    for i in range(1, panes[0]): c.paint(x + w * i / panes[0] - 0.014, y + 0.05, 0.028, (rail - y if panes[1] > 1 else h) - 0.05, frame, -deep + 0.02, 0.5)
    for i in range(1, panes[1]): c.paint(x + 0.05, y + (rail - y) * i / panes[1] - 0.014, w - 0.1, 0.028, frame, -deep + 0.02, 0.5)

def sill(c, x, y, w, stone, tint=(1, 1, 1)): c.fill(x - 0.1, y, w + 0.2, 0.13, stone, 1.6, 0.09, tint, rough=0.8, relief=0.004)

def bricks(name, brick, metres, seed, tint=(1, 1, 1), stone='white_sandstone_blocks_02', trim=(0.85, 0.82, 0.76), window=(1.16, 1.9), frame=(0.72, 0.69, 0.6), panes=(1, 1), course=False, arch=False, piers=0.0, pairs=False, flat=0.0):
    c, rng = Canvas(WIDE, HIGH), random.Random(seed)
    c.fill(0, 0, WIDE, HIGH, brick, metres, 0, tint, flat=flat)
    if piers:
        for i in range(5): c.fill(i * BAY - piers / 2, 0, piers, HIGH, brick, metres, 0.12, [t * 1.05 for t in tint], flat=flat)
    for floor in range(3):
        top = floor * FLOOR + 0.72
        if course: c.fill(0, floor * FLOOR + 3.02, WIDE, 0.2, stone, 1.6, 0.07, trim, relief=0.004)
        for bay in range(4):
            w, h = window; middle = (bay + 0.5) * BAY
            places = [middle - w / 2] if not pairs else [middle - 0.95, middle + 0.05]
            wide = w if not pairs else 0.9
            for x in places:
                if arch:
                    for k in range(9):    # Bricks on end over the window, higher in the middle.
                        c.fill(x - 0.08 + k * (wide + 0.16) / 9, top - 0.27 - 0.06 * np.sin(np.pi * (k + 0.5) / 9), (wide + 0.16) / 9 - 0.012, 0.29, brick, metres * 0.5, 0.03, [t * rng.uniform(0.85, 1.15) for t in tint], flat=0.7)
                else: c.fill(x - 0.12, top - 0.24, wide + 0.24, 0.24, stone, 1.6, 0.035, trim, relief=0.004)
                sash(c, x, top, wide, h, rng, frame, panes=panes)
                sill(c, x, top + h, wide, stone, trim)
    return c

def office(name, stone, metres, seed, tint=(1, 1, 1), spandrel=(0.16, 0.2, 0.19), frame=(0.2, 0.22, 0.2), flat=0.2):
    """Piers that run up all the building, and dark metal between the windows."""
    c, rng = Canvas(WIDE, HIGH), random.Random(seed)
    c.fill(0, 0, WIDE, HIGH, stone, metres, 0, tint, flat=flat, relief=0.004)
    for bay in range(4):
        x = bay * BAY + 0.42; w = BAY - 0.84
        c.paint(x, 0, w, HIGH, spandrel, -0.16, 0.45, metal=0.5)
        for floor in range(3):
            y = floor * FLOOR + 0.35
            for half in range(2): sash(c, x + 0.06 + half * (w / 2 - 0.02), y, w / 2 - 0.1, 2.15, rng, frame, 0.24, (1, 1), 0.3, 0.45)
            below = y + 2.15 + 0.16
            for k in range(7): c.paint(x + 0.14 + k * (w - 0.28) / 7, below + 0.06, 0.1, 0.62, [s * 1.35 for s in spandrel], -0.12, 0.4, metal=0.5)
            c.paint(x + 0.1, below - 0.02, w - 0.2, 0.05, [s * 1.6 for s in spandrel], -0.1, 0.4, metal=0.6)
            c.paint(x + 0.1, below + 0.7, w - 0.2, 0.05, [s * 1.6 for s in spandrel], -0.1, 0.4, metal=0.6)
        c.fill(bay * BAY - 0.14, 0, 0.28, HIGH, stone, metres, 0.1, [t * 1.06 for t in tint], flat=flat, relief=0.004)
        c.fill(bay * BAY + BAY - 0.14, 0, 0.14, HIGH, stone, metres, 0.1, [t * 1.06 for t in tint], flat=flat, relief=0.004)
    return c

def boards(name, seed, tint, trim=(0.82, 0.8, 0.74)):
    """A wooden house: lapped boards."""
    c, rng = Canvas(WIDE, HIGH), random.Random(seed)
    c.fill(0, 0, WIDE, HIGH, 'weathered_brown_planks', 2.4, 0, tint, 1.0, flat=0.75, rough=0.75)
    rows = np.arange(c.h) / c.scale % 0.16; c.depth += (rows / 0.16 * 0.02)[:, None].astype(np.float32); c.colour *= (0.93 + 0.07 * rows / 0.16)[:, None, None]
    c.colour *= np.where(rows < 0.014, 0.55, 1.0)[:, None, None]
    for floor in range(3):
        for bay in range(4):
            x, y = (bay + 0.5) * BAY - 0.5, floor * FLOOR + 0.8
            c.paint(x - 0.12, y - 0.16, 1.24, 2.02, trim, 0.045, 0.6, bevel=0.01)
            sash(c, x, y, 1.0, 1.7, rng, trim, 0.05, (2, 1)); c.paint(x - 0.16, y + 1.72, 1.32, 0.09, trim, 0.08, 0.6)
    return c

def works(name, brick, metres, seed, tint):
    """A warehouse: steel windows of many panes, some of them broken or painted over."""
    c, rng = Canvas(WIDE, HIGH), random.Random(seed)
    c.fill(0, 0, WIDE, HIGH, brick, metres, 0, tint)
    for i in range(5): c.fill(i * BAY - 0.25, 0, 0.5, HIGH, brick, metres, 0.12, tint)
    for floor in range(3):
        c.fill(0, floor * FLOOR + 3.08, WIDE, 0.24, 'concrete_wall_006', 2.0, 0.05, (1.3, 1.3, 1.3), relief=0.004)
        for bay in range(4):
            x, y, w, h = bay * BAY + 0.36, floor * FLOOR + 0.6, BAY - 0.72, 2.3
            lit = rng.random() < 0.18
            for i in range(5):
                for j in range(6):
                    kind = rng.random(); light = np.array((0.85, 0.8, 0.55)) * 0.6 if lit else None
                    behind = (0.05, 0.055, 0.055) if kind < 0.62 else (0.2, 0.22, 0.19) if kind < 0.94 else (0.012, 0.012, 0.012)
                    c.glass(x + i * w / 5, y + j * h / 6, w / 5, h / 6, -0.15, behind, light, 0.1 + 0.1 * rng.random(), rng.random() * 6)
            for i in range(6): c.paint(x + i * w / 5 - 0.016, y, 0.032, h, (0.16, 0.19, 0.17), -0.11, 0.6, metal=0.3)
            for j in range(7): c.paint(x, y + j * h / 6 - 0.016, w, 0.032, (0.16, 0.19, 0.17), -0.11, 0.6, metal=0.3)
            sill(c, x, y + h, w, 'concrete_wall_006', (1.3, 1.3, 1.3))
    return c

def door(c, x, y, w, h, wood, rng, glazed=True, deep=0.3, lit=True):
    c.paint(x, y, w, h, [v * 0.7 for v in wood], -deep, 0.5)
    c.paint(x + 0.05, y + 0.05, w - 0.1, h - 0.05, wood, -deep + 0.03, 0.45, bevel=0.01)
    if glazed: c.glass(x + 0.16, y + 0.2, w - 0.32, h * 0.5, -deep + 0.005, light=np.array((1.0, 0.75, 0.42)) * 0.55 if lit else None, seed=1)
    else:
        for i in range(2):
            for j in range(2): c.paint(x + 0.14 + i * (w - 0.2) / 2, y + 0.2 + j * h * 0.42, (w - 0.36) / 2, h * 0.34, [v * 0.9 for v in wood], -deep + 0.015, 0.45, bevel=0.012)
    c.paint(x + 0.16, y + h - 0.34, w - 0.32, 0.2, (0.5, 0.36, 0.14), -deep + 0.04, 0.3, metal=0.9)
    c.paint(x + w - 0.16, y + h * 0.52, 0.05, 0.16, (0.7, 0.52, 0.2), -deep + 0.07, 0.25, metal=1.0)

def shops(name, wood, seed, stone='large_sandstone_blocks_01', trim=(0.62, 0.5, 0.26)):
    """Two shops of two bays each: glass on a low wall, a door set back, and room for a sign above."""
    c, rng = Canvas(WIDE, STREET), random.Random(seed)
    c.paint(0, 0, WIDE, STREET, [v * 0.85 for v in wood], 0.0, 0.5)
    for shop in range(2):
        x, w = shop * 2 * BAY, 2 * BAY; warm = np.array((1.0, 0.78, 0.48)) * (0.3 + 0.08 * shop)
        c.paint(x + 0.3, 0.32, w - 0.6, 0.85, wood, 0.05, 0.45, bevel=0.03)                                  # Where the sign goes.
        c.paint(x + 0.24, 0.24, w - 0.48, 0.07, trim, 0.14, 0.4); c.paint(x + 0.24, 1.19, w - 0.48, 0.07, trim, 0.14, 0.4)
        left, right = (x + 0.42, x + 3.55) if shop == 0 else (x + 0.45 + 1.15, x + w - 0.42)
        n = 3
        for i in range(n):    # Small panes above, where the light comes in.
            c.glass(left + i * (right - left) / n + 0.03, 1.36, (right - left) / n - 0.06, 0.42, -0.08, (0.12, 0.13, 0.1), np.array((1.0, 0.78, 0.45)) * 0.4, 0.2, i)
        c.glass(left, 1.88, right - left, 1.95, -0.12, (0.13, 0.11, 0.09), warm, 0.1, rng.random() * 6)      # What stands behind it, Tools/kit/windows.py hangs before it.
        for i in (0, 1, 2): c.paint(left + i * (right - left) / 2 - 0.03, 1.3, 0.06, 2.55, trim, 0.0, 0.4)
        c.paint(left, 1.79, right - left, 0.07, trim, 0.0, 0.4)
        c.paint(left - 0.02, 3.86, right - left + 0.04, 0.56, wood, 0.02, 0.45, bevel=0.03)
        for i in range(3): c.paint(left + 0.1 + i * (right - left) / 3, 3.95, (right - left) / 3 - 0.2, 0.36, [v * 1.15 for v in wood], 0.0, 0.45, bevel=0.02)
        d = x + 3.7 if shop == 0 else x + 0.5
        c.glass(d, 1.36, 0.98, 0.5, -0.4, light=np.array((1.0, 0.78, 0.45)) * 0.4)
        door(c, d, 1.94, 0.98, 2.5, [v * 1.1 for v in wood], rng, deep=0.42)
    for i in (0, 2, 4): c.fill(i * BAY - 0.24, 0, 0.48, STREET, stone, 2.2, 0.12, (1.1, 1.08, 1.02), flat=0.3); c.fill(i * BAY - 0.3, 0.1, 0.6, 0.22, stone, 2.2, 0.2, (1.15, 1.12, 1.05), flat=0.3)
    c.fill(0, STREET - 0.18, WIDE, 0.18, stone, 2.2, 0.1, (0.8, 0.78, 0.74))
    return c

def homes(name, brick, metres, seed, tint, wood, stone='white_sandstone_blocks_02', trim=(0.85, 0.82, 0.76), arched=False):
    """The ground floor of a house people live in: a front door among windows, on a base of stone."""
    c, rng = Canvas(WIDE, STREET), random.Random(seed)
    c.fill(0, 0, WIDE, STREET, brick, metres, 0, tint)
    c.fill(0, 0, WIDE, 0.24, stone, 1.6, 0.1, trim, relief=0.004); c.fill(0, 3.5, WIDE, 1.1, stone, 1.9, 0.07, [t * 0.9 for t in trim], relief=0.006)
    for bay in (0, 2, 3):
        x = (bay + 0.5) * BAY - 0.6; c.fill(x - 0.14, 0.9, 1.48, 0.26, stone, 1.6, 0.05, trim); sash(c, x, 1.16, 1.2, 2.0, rng); sill(c, x, 3.16, 1.2, stone, trim)
        c.paint(x + 0.1, 3.78, 1.0, 0.5, (0.03, 0.03, 0.03), -0.1, 0.5)
        for k in range(8): c.paint(x + 0.14 + k * 0.125, 3.78, 0.03, 0.5, (0.12, 0.12, 0.12), -0.02, 0.5, metal=0.5)
    x = 1.5 * BAY - 0.72
    c.fill(x - 0.3, 0.75, 2.04, 3.85, stone, 1.9, 0.14, trim, relief=0.004); c.fill(x - 0.42, 0.62, 2.28, 0.2, stone, 1.6, 0.26, trim)
    c.glass(x + 0.1, 1.1, 1.24, 0.5, -0.22, light=np.array((1.0, 0.78, 0.45)) * 0.7); door(c, x + 0.1, 1.68, 1.24, 2.72, wood, rng, False, 0.24)
    c.fill(x, 4.4, 1.44, 0.2, stone, 1.6, 0.1, trim)
    return c

def gates(name, brick, metres, seed, tint):
    """Where lorries load: sliding doors of planks and of iron."""
    c, rng = Canvas(WIDE, STREET), random.Random(seed)
    c.fill(0, 0, WIDE, STREET, brick, metres, 0, tint); c.fill(0, 0, WIDE, 0.3, 'concrete_wall_006', 2, 0.08, (1.3, 1.3, 1.3)); c.fill(0, 4.0, WIDE, 0.6, 'concrete_wall_006', 2, 0.1, (1.1, 1.1, 1.1))
    for bay, cloth in ((0, 'wood_planks_dirt'), (2, 'green_metal_rust')):
        x = bay * BAY + 0.5
        c.fill(x - 0.2, 0.62, 4.5, 0.3, 'rusty_metal_02', 1.5, 0.14, (0.4, 0.4, 0.42)); c.fill(x, 0.9, 4.1, 3.7, cloth, 1.8, -0.04, (0.8, 0.8, 0.8))
        for k in (0, 2.05, 3.98): c.paint(x + k, 0.9, 0.12, 3.7, (0.14, 0.14, 0.14), 0.02, 0.6, metal=0.4)
        for y in (1.1, 2.7, 4.3): c.paint(x, y, 4.1, 0.14, (0.14, 0.14, 0.14), 0.02, 0.6, metal=0.4)
    return c

# What a house has at the ground towards its yard, and at its sides. It has four bays, each of which can stand beside any
# other: a window with bars, the back door, a window without, and a small one high up over the hatch for the coal.
BACKS = ['red', 'brown', 'dark', 'yellow', 'cream', 'stone', 'tower', 'white', 'green']
BARRED, BACKDOOR, WINDOW, HATCH = range(4)
def back(style):
    c, row = Canvas(WIDE, STREET), BACKS.index(style); rng = random.Random(51 + row); y = 0
    photo, metres, tint, wood = [('red_brick_03', 1.5, (1.15, 0.95, 0.9), (0.16, 0.2, 0.15)), ('brick_wall_006', 2.4, (0.62, 0.5, 0.44), (0.2, 0.1, 0.06)), ('red_brick_03', 1.5, (0.72, 0.62, 0.62), (0.2, 0.22, 0.2)), ('yellow_bricks', 1.8, (1.12, 0.98, 0.78), (0.24, 0.13, 0.07)),
            ('plastered_wall_02', 3.0, (0.9, 0.86, 0.76), (0.16, 0.24, 0.24)), ('brick_wall_006', 2.4, (0.85, 0.8, 0.74), (0.12, 0.13, 0.12)), ('plastered_wall_02', 3.0, (0.72, 0.62, 0.5), (0.18, 0.12, 0.08)),
            ('weathered_brown_planks', 2.4, (1.9, 2.1, 2.2), (0.14, 0.24, 0.2)), ('weathered_brown_planks', 2.4, (0.95, 1.3, 1.1), (0.3, 0.09, 0.06))][row]
    wooden = photo == 'weathered_brown_planks'; frame = (0.8, 0.78, 0.7) if wooden else (0.5, 0.48, 0.42); foot = 0.55 if wooden else 0.85
    c.fill(0, y, WIDE, STREET, photo, metres, 0, tint, flat=0.75 if wooden else 0.15)
    if wooden:      # Lapped boards, as on the floors above.
        part = c.cut(0, 0, WIDE, STREET)[0]; lap = np.arange(part.stop - part.start) / c.scale % 0.16
        c.depth[part] += (lap / 0.16 * 0.02)[:, None].astype(np.float32); c.colour[part] *= ((0.93 + 0.07 * lap / 0.16) * np.where(lap < 0.014, 0.55, 1.0))[:, None, None]
    c.fill(0, y + STREET - foot, WIDE, foot, 'concrete_wall_006', 2.0, 0.05, (0.95, 0.93, 0.9), relief=0.006)
    def window(x, top, w, h, bars=False):
        if wooden: c.paint(x - 0.1, top - 0.14, w + 0.2, h + 0.24, frame, 0.045, 0.6, bevel=0.01)
        else: c.fill(x - 0.1, top - 0.2, w + 0.2, 0.2, 'concrete_wall_006', 1.6, 0.03, (1.2, 1.2, 1.15))
        sash(c, x, top, w, h, rng, frame, 0.05 if wooden else 0.14, (2, 1) if w > 0.8 else (1, 1)); sill(c, x, top + h, w, 'concrete_wall_006', (1.2, 1.2, 1.15))
        if bars:
            for k in range(1, 8): c.paint(x + w * k / 8 - 0.012, top, 0.024, h, (0.07, 0.07, 0.07), 0.01, 0.6, metal=0.4)
            for v in (0.2, 0.8): c.paint(x - 0.03, top + h * v, w + 0.06, 0.035, (0.07, 0.07, 0.07), 0.02, 0.6, metal=0.4)
    window(0.5 * BAY - 0.5, y + 1.25, 1.0, 1.6, True)
    x = 1.5 * BAY - 0.55; c.paint(x - 0.09, y + 1.45, 1.28, STREET - 1.45 - 0.2, frame, 0.03, 0.6)
    c.glass(x, y + 1.52, 1.1, 0.36, -0.1, light=np.array((1.0, 0.75, 0.42)) * 0.5, seed=row); c.paint(x, y + 1.95, 1.1, STREET - 1.95 - 0.2, [v * 0.75 for v in wood], -0.12, 0.6)
    for k in range(6): c.paint(x + 0.03 + k * 1.04 / 6, y + 1.98, 1.04 / 6 - 0.012, STREET - 2.0 - 0.22, [v * rng.uniform(0.88, 1.12) for v in wood], -0.09, 0.65, bevel=0.006)
    for v in (2.25, 3.75): c.paint(x + 0.05, y + v, 0.62, 0.06, (0.05, 0.05, 0.05), -0.07, 0.6, metal=0.5)
    c.paint(x + 0.95, y + 3.15, 0.06, 0.14, (0.35, 0.27, 0.12), -0.04, 0.4, metal=0.9)
    window(2.5 * BAY - 0.55, y + 1.15, 1.1, 1.8)
    window(3.5 * BAY - 0.2, y + 1.1, 0.65, 0.85)
    x = 3.5 * BAY - 0.7; c.paint(x - 0.06, y + 3.42, 1.02, 0.92, (0.09, 0.09, 0.09), 0.06, 0.6, metal=0.4)      # Where the coal goes in.
    for k in range(2): c.paint(x + k * 0.46, y + 3.48, 0.44, 0.8, (0.13, 0.12, 0.11), 0.07, 0.7, metal=0.5, bevel=0.012)
    for a, b, w, h in ((3.5 * BAY + 0.62, 0.0, 0.07, 4.4), (3.5 * BAY + 0.62, 1.0, 0.13, 0.05), (3.5 * BAY + 0.62, 3.0, 0.13, 0.05)): c.paint(a - w / 2, y + b, w, h, (0.13, 0.13, 0.13), 0.08, 0.6, metal=0.5)
    # What splashes up from a yard.
    part = c.cut(0, y, WIDE, STREET)[0]; low = np.clip((np.arange(part.stop - part.start) / c.scale - (STREET - 1.3)) / 1.3, 0, 1); c.colour[part] *= (1 - 0.32 * low ** 1.6)[:, None, None]
    return c

WALLS = [
    (bricks, lambda f: f('red', 'red_brick_03', 1.5, 1, (1.15, 0.95, 0.9), course=False, arch=True)),
    (bricks, lambda f: f('brown', 'brick_wall_006', 2.4, 2, (0.62, 0.5, 0.44), window=(1.1, 1.95), course=True, piers=0.0, flat=0.25)),
    (bricks, lambda f: f('dark', 'red_brick_03', 1.5, 3, (0.72, 0.62, 0.62), stone='concrete_wall_006', trim=(1.5, 1.5, 1.5), pairs=True, frame=(0.24, 0.3, 0.24))),
    (bricks, lambda f: f('yellow', 'yellow_bricks', 1.8, 4, (1.12, 0.98, 0.78), window=(1.2, 2.0), piers=0.5, frame=(0.32, 0.2, 0.13), flat=0.35)),
    (bricks, lambda f: f('cream', 'plastered_wall_02', 3.0, 5, (0.9, 0.86, 0.76), course=True, window=(1.1, 2.1), panes=(2, 2), frame=(0.3, 0.33, 0.3))),
    (office, lambda f: f('stone', 'large_sandstone_blocks_01', 3.0, 6, (1.18, 1.14, 1.06))),
    (office, lambda f: f('tower', 'plastered_wall_02', 3.0, 7, (0.72, 0.62, 0.5), (0.1, 0.12, 0.13), (0.3, 0.24, 0.14))),
    (boards, lambda f: f('white', 8, (1.9, 2.1, 2.2))),
    (boards, lambda f: f('green', 9, (0.95, 1.3, 1.1))),
    (works, lambda f: f('works', 'red_brick_03', 1.5, 10, (0.8, 0.68, 0.64))),
    (works, lambda f: f('works2', 'brick_wall_006', 2.4, 11, (0.5, 0.46, 0.44))),
    (shops, lambda f: f('shops1', (0.07, 0.13, 0.1), 21)),
    (shops, lambda f: f('shops2', (0.2, 0.05, 0.04), 22, 'plastered_wall_02')),
    (shops, lambda f: f('shops3', (0.09, 0.1, 0.15), 23, 'white_sandstone_blocks_02')),
    (shops, lambda f: f('shops4', (0.21, 0.13, 0.07), 24, 'plastered_wall_02', (0.7, 0.62, 0.44))),
    (homes, lambda f: f('homes1', 'red_brick_03', 1.5, 31, (1.15, 0.95, 0.9), (0.09, 0.14, 0.11))),
    (homes, lambda f: f('homes2', 'brick_wall_006', 2.4, 32, (0.62, 0.5, 0.44), (0.2, 0.09, 0.05))),
    (homes, lambda f: f('homes3', 'plastered_wall_02', 3.0, 33, (0.9, 0.86, 0.76), (0.1, 0.13, 0.2))),
    (homes, lambda f: f('homes4', 'red_brick_03', 1.5, 34, (0.72, 0.62, 0.62), (0.12, 0.07, 0.04), 'concrete_wall_006', (1.5, 1.5, 1.5))),
    (gates, lambda f: f('gates1', 'red_brick_03', 1.5, 41, (0.8, 0.68, 0.64))),
    (gates, lambda f: f('gates2', 'brick_wall_006', 2.4, 42, (0.5, 0.46, 0.44))),
]
WALLS += [(back, lambda f, style=style: f(style)) for style in BACKS]

# All of these are drawn on five sheets, one below the other, and a house is two or three materials whatever it is built of: a
# material is a draw, and at night one more for every lamp that reaches it. Each wall goes on beyond its edge for a hand's
# breadth, so that nothing of its neighbour on the sheet gets into it from afar. Side by side a sheet repeats, as the
# walls do; up and down it cannot, so a house is cut there: see `on_sheets`.
UPPER, GROUND, YARD, TRIM = 1024, 512, 372, 512       # How high a row is, in points.
SHEETS = {'upper1': (UPPER, 24, ['red', 'brown', 'dark', 'yellow']), 'upper2': (UPPER, 24, ['stone', 'tower', 'cream', 'white']), 'upper3': (UPPER, 24, ['green', 'works', 'works2']),
          'trims1': (TRIM, 16, ['concrete', 'limestone', 'plaster', 'steel', 'tar', 'brick', 'brick2', '']), 'trims2': (TRIM, 16, ['planks', 'iron', 'roof', 'stone', 'panel', 'awning1', 'awning2', 'awning3']),
          'street': (GROUND, 26, ['homes1', 'homes2', 'homes3', 'homes4', 'shops1', 'shops2', 'shops3', 'shops4']), 'yard': (YARD, 16, ['gates1', 'gates2'] + ['back_' + style for style in BACKS])}
WHERE = {('Ground/' if sheet.startswith('trims') else 'Facades/') + name: (sheet, row) for sheet, (_, _, names) in SHEETS.items() for row, name in enumerate(names)}
# The row without a name is for what has a colour and no picture: iron, gilding, rails. Colour, roughness, metal.
PLAIN = [((0.035, 0.036, 0.04), 0.6, 0.4), ((0.55, 0.38, 0.14), 0.35, 0.9), ((0.32, 0.31, 0.3), 0.35, 0.9)]
def named(name):
    """The wall of that name, as four pictures between 0 and 1 a thousand points wide: colour; and half as wide the others."""
    if name.startswith('back_'): return back(name[5:]).pictures()
    for make, call in WALLS:
        if make is not back and call(lambda n, *a, **k: n) == name: return call(make).pictures()
    raise KeyError(name)
def surface(name):
    """One of the surfaces of `ground`, as four pictures; without a name the plain colours, side by side."""
    from PIL import Image
    from .project import ASSETS
    if not name:
        wide = 1.0 / len(PLAIN); at = np.minimum((np.arange(512) / 512 / wide).astype(int), len(PLAIN) - 1); line = lambda values: np.tile(np.array(values, float)[at][None], (512, 1, 1))
        srgb = lambda c: [v * 12.92 if v <= 0.0031308 else 1.055 * v ** (1 / 2.4) - 0.055 for v in c]
        return line([srgb(c) for c, _, _ in PLAIN]), line([(0.5, 0.5, 1.0)] * len(PLAIN)), line([(1.0, r, m) for _, r, m in PLAIN]), np.zeros((512, 512, 3))
    def read(what, otherwise):
        path = ASSETS / 'Textures' / 'Ground' / (name + what + '.jpg')
        return np.asarray(Image.open(path).convert('RGB'), np.float32) / 255 if path.exists() else np.tile(np.array(otherwise, np.float32), (64, 64, 1))
    return read('', (0.5, 0.5, 0.5)), read('_n', (0.5, 0.5, 1.0)), read('_orm', (1.0, 0.8, 0.0)), np.zeros((64, 64, 3))
def sheet(which):
    from PIL import Image
    high, edge, names = SHEETS[which]; trims = which.startswith('trims'); repeats = trims or which.startswith('upper'); across = 512 if trims else 1024; layers = [[], [], [], []]
    for name in names:
        for k, picture in enumerate(surface(name) if trims else named(name)):
            size, rim = (high, edge) if k == 0 else (high // 2, edge // 2); inner = size - 2 * rim
            rows = np.dstack([np.asarray(Image.fromarray(picture[..., c].astype(np.float32)).resize((across if k == 0 else across // 2, inner), Image.LANCZOS)) for c in range(3)])
            layers[k].append(np.vstack([rows[-rim:], rows, rows[:rim]]) if repeats else np.vstack([rows[:1].repeat(rim, 0), rows, rows[-1:].repeat(rim, 0)]))
    from .pictures import store
    for k, (what, quality) in enumerate((('', 88), ('_n', 85), ('_orm', 80), ('_e', 80))): store(f'Facades/{which}{what}.jpg', np.clip(np.vstack(layers[k]), 0, 1), quality)
_sheets = {}
def on_sheets(shape, trims=False):
    """@return The shape with its walls on the sheets. What is higher than a picture is cut where the picture begins again. @param trims Its ledges and roofs too."""
    plain = lambda m: (tuple(m.colour), m.rough, m.metal) if trims and not (m.maps or m.glow or m.alpha or m.two_sided) and m.opacity == 1.0 and m.shine == 1.0 else None
    ours = lambda m: plain(m) in PLAIN or (m.maps in WHERE and tuple(m.colour) == (1, 1, 1) and not (m.alpha or m.two_sided) and (trims or not m.maps.startswith('Ground/')))
    if not any(ours(m) for m in shape.parts): return shape
    out = Shape(); out.shapes = shape.shapes
    for material, soups in shape.parts.items():
        if not ours(material): out.parts.setdefault(material, []).extend(soups); continue
        which, row = WHERE[material.maps or 'Ground/']; high, edge, names = SHEETS[which]; whole = high * len(names)
        if which not in _sheets: _sheets[which] = Material(which, 'Facades/' + which)
        rows = np.concatenate([np.hstack(one) for one in soups]).reshape(-1, 3, 8); done = []
        if not material.maps: rows[:, :, 6] = (PLAIN.index(plain(material)) + 0.5) / len(PLAIN); rows[:, :, 7] = 0.5
        level = np.floor(rows[:, :, 7].min(1) + 1e-4); fits = rows[:, :, 7].max(1) <= level + 1 + 1e-4
        for one, at in ((rows[fits], level[fits]),): moved = one.copy(); moved[:, :, 7] -= at[:, None]; done.append(moved)
        for triangle in rows[~fits]:
            poly, at = list(triangle), int(np.floor(triangle[:, 7].min() + 1e-4))
            while len(poly) >= 3:
                below, beyond = [], []
                for a, b in zip(poly, poly[1:] + poly[:1]):
                    da, db = a[7] - (at + 1), b[7] - (at + 1); (below if da <= 1e-6 else beyond).append(a)
                    if abs(da) <= 1e-6: beyond.append(a)
                    elif da * db < 0 and abs(db) > 1e-6: m = a + (b - a) * (da / (da - db)); below.append(m); beyond.append(m)
                for k in range(1, len(below) - 1): part = np.array((below[0], below[k], below[k + 1])); part[:, 7] -= at; done.append(part[None])
                poly, at = beyond if len(beyond) >= 3 else [], at + 1
        rows = np.concatenate(done); wide = np.linalg.norm(np.cross(rows[:, 1, :3] - rows[:, 0, :3], rows[:, 2, :3] - rows[:, 0, :3]), axis=1); rows = rows[wide > 1e-6]
        rows[:, :, 7] = (row * high + edge + np.clip(rows[:, :, 7], 0, 1) * (high - 2 * edge)) / whole; flat = rows.reshape(-1, 8)
        out.parts.setdefault(_sheets[which], []).append((flat[:, :3], flat[:, 3:6], flat[:, 6:]))
    return out

def one(i):
    names = [name for name in SHEETS if not name.startswith('trims')]
    if i < len(names): sheet(names[i])
    else: next(call for make, call in WALLS if make is boards and call(lambda n, *a, **k: n) == 'white')(boards).save('Facades/white')      # The barns are painted over it.
def all():
    from multiprocessing import Pool
    with Pool(4) as pool: pool.map(one, range(len(SHEETS) - 2 + 1), chunksize=1)
