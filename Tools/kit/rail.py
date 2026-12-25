"""The streetcar of line 6 and the cars of the elevated: a box on bogies, with its sides painted by `pictures.Canvas`."""
import numpy as np
from . import signs
from .city import BLACK, LAMPGLASS, SIGNS
from .pictures import Canvas
from .shapes import Material, Shape, together

def side(name, long, high, body, band, rng_seed, windows):
    """A side of a car: panels below, a row of windows, a board for letters above."""
    import random
    c, rng = Canvas(long, high, 64), random.Random(rng_seed)
    c.paint(0, 0, long, high, body, 0.0, 0.4, 0.05)
    c.paint(0, 0, long, 0.34, band, 0.01, 0.45, 0.05); c.paint(0, high - 0.12, long, 0.12, [v * 0.5 for v in body], 0.02, 0.5)
    c.paint(0, 1.5, long, 0.07, band, 0.025, 0.4); c.paint(0, 0.36, long, 0.05, [v * 0.6 for v in band], 0.02, 0.4)
    n = windows; wide = (long - 1.6) / n
    for k in range(n):
        x = 0.8 + k * wide + 0.07; light = np.array((1.0, 0.82, 0.5)) * 0.75
        c.paint(x - 0.03, 0.43, wide - 0.08, 1.02, [v * 0.55 for v in body], -0.02, 0.5)
        c.glass(x, 0.46, wide - 0.14, 0.96, -0.05, (0.07, 0.07, 0.06), light, 0.12, k)
        c.paint(x, 0.78, wide - 0.14, 0.035, [v * 0.6 for v in body], -0.03, 0.5)
        if rng.random() < 0.55:       # Somebody sits there.
            px = x + rng.uniform(0.12, wide - 0.5); c.paint(px, 1.06, 0.26, 0.36, (0.05, 0.045, 0.04), -0.045, 0.6); c.paint(px + 0.04, 0.88, 0.18, 0.2, (0.2, 0.15, 0.12), -0.045, 0.6)
            r, k2 = c.cut(px, 0.88, 0.26, 0.54); c.glow[r, k2] *= 0.15
    for x in (0.1, long - 0.7):       # The doors at the ends.
        c.paint(x, 0.42, 0.6, high - 0.56, [v * 0.7 for v in body], -0.04, 0.5); c.glass(x + 0.08, 0.5, 0.44, 0.8, -0.06, light=np.array((1.0, 0.82, 0.5)) * 0.5)
    c.save('Rail/' + name)

def car(name, long, wide, high, floor, look, plate, number=None, pole=True, windows=9):
    """A car one can see into and stand in: sides with openings where `side` painted the windows, glass in them, a
    floor, benches along the walls and a ceiling."""
    s = Shape(); body = Material(name, 'Rail/' + name, two_sided=True); roof = Material('railroof', colour=(0.1, 0.1, 0.1), rough=0.8); under = Material('bogie', colour=(0.03, 0.03, 0.03), rough=0.7, metal=0.3)
    glass = Material('railglass', colour=(0.05, 0.06, 0.06), rough=0.08, alpha='BLEND', opacity=0.3, two_sided=True)
    h, l, w = high, long / 2, wide / 2; top = floor + h; pane = (long - 1.6) / windows; upper, lower = 0.46, 1.42      # Of the openings, from the top of the side, as it is painted.
    for x, sgn in ((w, 1), (-w, -1)):
        def rect(material, x0, y0, x1, y1, out=0.0):
            # A piece of the side, by where it is in the picture of it: along the car from its end, and down from its top.
            p = lambda u, v: (x + sgn * out, top - v, sgn * (l - u))
            s.quad(material, p(x0, y1), p(x1, y1), p(x1, y0), p(x0, y0), ((x0 / long, y1 / high), (x1 / long, y1 / high), (x1 / long, y0 / high), (x0 / long, y0 / high)))
        rect(body, 0, 0, long, upper); rect(body, 0, lower, long, high); edge = 0.0
        for k in range(windows):
            a = 0.8 + k * pane + 0.07; b = a + pane - 0.14
            rect(body, edge, upper, a, lower); rect(glass, a, upper, b, lower, -0.01); edge = b
        rect(body, edge, upper, long, lower)
        ww = long * 0.5; hh = ww / signs.shape(plate); z = 0.0; y = floor + 0.52      # On the panel below the windows.
        s.quad(SIGNS, (x + sgn * 0.012, y - hh / 2, z + ww / 2 * sgn), (x + sgn * 0.012, y - hh / 2, z - ww / 2 * sgn), (x + sgn * 0.012, y + hh / 2, z - ww / 2 * sgn), (x + sgn * 0.012, y + hh / 2, z + ww / 2 * sgn), signs.uv(plate))
        # A bench along the wall, between the doors.
        seat = Material('railseat', 'Ground/leather', colour=(0.5, 0.4, 0.3)); inner = x - sgn * 0.44
        s.box(seat, (min(x - sgn * 0.02, inner), floor + 0.02, -l + 1.0), (max(x - sgn * 0.02, inner), floor + 0.46, l - 1.0), 1.0, 'b')
    for z, sgn in ((-l, -1), (l, 1)):     # The ends: a face with three windows and a lamp. It looks outwards.
        q = [(-w * sgn, floor, z), (w * sgn, floor, z), (w * sgn, top, z), (-w * sgn, top, z)]; s.quad(body, *q, ((0.0, 1), (wide / long * 0.9, 1), (wide / long * 0.9, 0), (0.0, 0)))
        s.lathe(BLACK, [(0.0, 0.0), (0.0, 0.13), (0.05, 0.14), (0.06, 0.11)], 10, (0, floor + 0.75, z + sgn * 0.01), axis='z' if sgn > 0 else '-z'); s.lathe(LAMPGLASS, [(0.06, 0.11), (0.075, 0.0)], 10, (0, floor + 0.75, z + sgn * 0.01), axis='z' if sgn > 0 else '-z')
        if number: ww = 1.5; hh = ww / signs.shape(number); s.quad(SIGNS, (-ww / 2 * sgn, top - 0.1 - hh, z + sgn * 0.02), (ww / 2 * sgn, top - 0.1 - hh, z + sgn * 0.02), (ww / 2 * sgn, top - 0.1, z + sgn * 0.02), (-ww / 2 * sgn, top - 0.1, z + sgn * 0.02), signs.uv(number))
    # Inside: boards to stand on, and a ceiling.
    from .city import M
    s.flat(M['planks'], -w + 0.02, -l + 0.02, w - 0.02, l - 0.02, floor + 0.02, 1.5); s.flat(Material('railceiling', colour=(0.55, 0.5, 0.4), rough=0.9), -w + 0.02, -l + 0.02, w - 0.02, l - 0.02, top - 0.02, 2.0, up=False)
    # A roof with a raised middle, as cars of that time have, for air and light.
    rows = []
    for z in np.linspace(-l - 0.12, l + 0.12, 9):
        end = min(1.0, (l + 0.12 - abs(z)) / 0.6); rows.append([(x * (0.9 + 0.1 * end), top + (0.0, 0.16, 0.2, 0.38, 0.42, 0.38, 0.2, 0.16, 0.0)[k] * (0.4 + 0.6 * end), z) for k, x in enumerate(np.linspace(-w - 0.06, w + 0.06, 9))])
    s.grid(roof, rows, inside=(0, 0, 0)); s.flat(under, -w, -l, w, l, floor, 2.0, up=False)
    for z in (-l * 0.6, l * 0.6):          # Bogies.
        s.box(under, (-w * 0.82, 0.16, z - 0.9), (w * 0.82, floor, z + 0.9), 1.0)
        for zz in (z - 0.55, z + 0.55):
            for x in (-0.72, 0.72): s.lathe(under, [(-0.06, 0.0), (-0.06, 0.36), (0.06, 0.36), (0.06, 0.0)], 10, (x, 0.36, zz), axis='x')
    for z, sgn in ((-l, -1), (l, 1)): s.box(under, (-w * 0.9, floor - 0.18, min(z, z + sgn * 0.3)), (w * 0.9, floor + 0.12, max(z, z + sgn * 0.3)), 1.0)
    if pole:                                # The pole to the wire.
        s.box(under, (-0.3, top + 0.42, -0.5), (0.3, top + 0.5, 0.5), 1.0); s.rod(BLACK, (0, top + 0.5, 0.2), (0, 6.05, 3.4), 0.025, 5)
    s.save('Rail/' + look)

def make():
    side('tram', 11.0, 2.5, (0.5, 0.1, 0.08), (0.76, 0.7, 0.55), 1, 9); side('el', 14.0, 2.5, (0.1, 0.2, 0.16), (0.55, 0.45, 0.25), 2, 12)
    with together('Palettes/RailCars'): car('tram', 11.0, 2.4, 2.5, 0.72, 'Tram', 'depot', 'line6', windows=9); car('el', 14.0, 2.7, 2.5, 0.85, 'ElCar', 'depot', None, pole=False, windows=12)
