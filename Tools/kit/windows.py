"""The windows of the shops: one picture with all of them, and where each lies in it.

Tools/blender/windows.py builds and draws them, Tools/windows.py puts them on the sheet, and the town hangs the one
that belongs to a shop's sign behind its glass."""
from .facades import BAY, STREET
from .shapes import Material

KINDS = ['bakery', 'tailor', 'drugs', 'books', 'grocer', 'hats', 'shoes', 'barber', 'pawn', 'butcher', 'radio', 'flowers', 'cigars', 'furniture', 'diner']
SIDE, ACROSS, W, H = 2048, 3, 682, 408
SHEET = 'Facades/windows'
GOODS = Material('windows', SHEET, colour=(0.62, 0.62, 0.62), rough=0.09, glow=(0.5, 0.45, 0.38), shine=0.12)      # Seen through glass, and lit from within.
LOW, HIGH = STREET - 1.88 - 1.95, STREET - 1.88      # Where Tools/kit/facades.py leaves room for them.
LEFT, PANE = (0.42, 1.6), 3.13

def place(name): k = KINDS.index(name); return (k % ACROSS) * W, (k // ACROSS) * H
def hang(s, name, at, out, shop, long):
    """Hangs a window into one shop of a front. @param at A point of the front, so many metres from its beginning. @param shop Which shop it is, counted from there. @param long How long the front is: the last window may be cut by the corner."""
    x, y = place(name); begin = shop * 2 * BAY + LEFT[shop % 2]; wide = PANE - (0.03 if shop % 2 else 0)
    for a, b in ((0.03, wide / 2 - 0.03), (wide / 2 + 0.03, wide - 0.03)):      # A pane on each side of the bar.
        b = min(b, long - begin)
        if b - a < 0.2: continue
        p, q = at(begin + a), at(begin + b); u0, u1 = a / wide, b / wide
        if (q[0] - p[0]) * out[1] - (q[1] - p[1]) * out[0] < 0: p, q, u0, u1 = q, p, 1 - u1, 1 - u0      # From left to right, as one sees it from the street.
        put = lambda g, h: (g[0] + out[0] * 0.03, h, g[1] + out[1] * 0.03); u = lambda f: (x + 1 + f * (W - 2)) / SIDE; low, high = (y + H - 1) / SIDE, (y + 1) / SIDE
        s.quad(GOODS, put(p, LOW + 0.02), put(q, LOW + 0.02), put(q, HIGH - 0.02), put(p, HIGH - 0.02), ((u(u0), low), (u(u1), low), (u(u1), high), (u(u0), high)))
