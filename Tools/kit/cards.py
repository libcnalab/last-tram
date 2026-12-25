"""Trees seen from afar: each tree of the kit is drawn from two sides into one picture, and stands in a wood as two
cards that cross in its trunk. Eight triangles instead of six hundred, and the outline is that of the tree itself."""
import math
import numpy as np
from PIL import Image
from .pictures import store
from .project import ASSETS
from .scenes import Asset
from .shapes import Material, Shape

TREES = ('Pine', 'Pine2', 'Tree', 'Tree2', 'StreetTree', 'StreetTree2')
COLUMNS, ROWS, W, H, FINER = 4, 3, 256, 512, 2      # Two sides of each tree beside each other, two trees a row; drawn finer and made small.
CARD = Material('trees', 'Ground/trees', ext='.png', alpha='MASK', rough=1.0, shine=0.0)
SIZES = {}                                          # How wide to each side and how tall what is in the picture is, in metres.

def _texture(material):
    a = np.asarray(Image.open(ASSETS / 'Textures' / (material.maps + material.ext)).convert('RGBA'), np.float32) / 255; a = a.copy(); a[..., :3] = a[..., :3] ** 2.2 * np.asarray(material.colour[:3], np.float32); return a

def _draw(shape, turn, wide, tall):
    """A tree from one side, without perspective and without a sun: only darker inside and below, where less of the sky comes in."""
    w, h = W * FINER, H * FINER; out = np.zeros((h, w, 4), np.float32); depth = np.full((h, w), -1e9, np.float32); c, s = math.cos(turn), math.sin(turn); reach = max(np.hypot(p[0][:, 0], p[0][:, 2]).max() for soups in shape.parts.values() for p in soups)
    for material, soups in shape.parts.items():
        picture = _texture(material); th, tw = picture.shape[:2]
        for P, N, U in soups:
            P, N, U = (np.asarray(a, np.float32).reshape(-1, 3, n) for a, n in ((P, 3), (N, 3), (U, 2)))
            X, Z = P[..., 0] * c - P[..., 2] * s, P[..., 0] * s + P[..., 2] * c; sx, sy = (X / wide * 0.5 + 0.5) * w, (1 - P[..., 1] / tall) * h; open_ = 0.5 + 0.5 * np.clip(np.hypot(P[..., 0], P[..., 2]) / (reach * np.clip(1.15 - P[..., 1] / tall, 0.25, 1.0)), 0, 1); lit = open_ * (0.82 + 0.18 * N[..., 1])
            for k in range(len(P)):
                x, y = sx[k], sy[k]; area = (x[1] - x[0]) * (y[2] - y[0]) - (x[2] - x[0]) * (y[1] - y[0])
                if abs(area) < 1e-3: continue
                x0, x1, y0, y1 = max(0, int(x.min())), min(w, int(x.max()) + 2), max(0, int(y.min())), min(h, int(y.max()) + 2)
                if x0 >= x1 or y0 >= y1: continue
                gy, gx = np.mgrid[y0:y1, x0:x1] + 0.5; b = ((gx - x[0]) * (y[2] - y[0]) - (x[2] - x[0]) * (gy - y[0])) / area; d = ((x[1] - x[0]) * (gy - y[0]) - (gx - x[0]) * (y[1] - y[0])) / area; a = 1 - b - d
                z = a * Z[k, 0] + b * Z[k, 1] + d * Z[k, 2]; uv = a[..., None] * U[k, 0] + b[..., None] * U[k, 1] + d[..., None] * U[k, 2]; found = picture[(uv[..., 1] * th).astype(int) % th, (uv[..., 0] * tw).astype(int) % tw]
                seen = (a >= 0) & (b >= 0) & (d >= 0) & (z > depth[y0:y1, x0:x1]) & (found[..., 3] > 0.45); light = (a * lit[k, 0] + b * lit[k, 1] + d * lit[k, 2])[..., None]
                out[y0:y1, x0:x1][seen] = np.concatenate([found[..., :3] * light, np.ones_like(light)], 2)[seen]; depth[y0:y1, x0:x1][seen] = z[seen]
    return out.reshape(H, FINER, W, FINER, 4).mean((1, 3))      # What is not there is black and counts for nothing: the colour is still that of what is there, times how much there is.

def picture(shapes):
    """@param shapes The trees by name."""
    sheet = np.zeros((ROWS * H, COLUMNS * W, 4), np.float32)
    for k, name in enumerate(TREES):
        points = np.vstack([p[0] for soups in shapes[name].parts.values() for p in soups]); wide, tall = float(np.hypot(points[:, 0], points[:, 2]).max()) * 1.03, float(points[:, 1].max()) * 1.01; SIZES[name] = (wide, tall)
        for side in range(2):
            one = _draw(shapes[name], side * math.pi / 2, wide, tall); much = one[..., 3:]; colour = one[..., :3] / np.maximum(much, 1e-3); middling = one[..., :3].sum((0, 1)) / much.sum(); row, column = k // 2, k % 2 * 2 + side
            sheet[row * H:(row + 1) * H, column * W:(column + 1) * W] = np.concatenate([np.where(much > 0.05, colour, middling) ** (1 / 2.2), np.clip(much * 1.25, 0, 1)], 2)      # A little fuller than it is: what is made small loses its rags first.
    store('Ground/trees.png', sheet)

def soup(name):
    """The two cards of a tree, each with a front and a back. @return Points, normals and places in the picture.

    A normal says how far out from the trunk a place is and not which way its card looks: one sees half of one card and
    half of the other, and where they meet in the trunk both must be lit alike, or the tree is of two colours."""
    wide, tall = SIZES[name]; k = TREES.index(name); P, N, U = [], [], []
    for side in range(2):
        a = side * math.pi / 2; along = np.array((math.cos(a), 0.0, -math.sin(a))); u0, v0 = (k % 2 * 2 + side) / COLUMNS, (k // 2) / ROWS; e = 1.5 / W
        corners = [(along * wide * sx + np.array((0, tall * y, 0)), (u0 + (0.5 + 0.5 * sx * (1 - e)) / COLUMNS, v0 + (1 - y * (1 - 2 / H)) / ROWS), sx, y) for sx, y in ((-1, 0), (1, 0), (1, 1), (-1, 1))]
        for sgn, order in ((1, (0, 1, 2, 0, 2, 3)), (-1, (0, 2, 1, 0, 3, 2))):
            for i in order:
                p, uv, sx, y = corners[i]; n = along * sx * 0.62 + np.array((0, 0.45 + 0.25 * y, 0)); P.append(p); N.append(n / np.linalg.norm(n)); U.append(uv)
    return np.array(P), np.array(N), np.array(U)

SOLID = Material('shade', colour=(0.1, 0.1, 0.1), rough=1.0)      # Of what casts a shadow and is never seen.
def outline(name):
    """The two cards of a tree as what they show and nothing round it, in some ten triangles: what casts the shadow of one
    among thousands. A fir is three tiers, any other a trunk and a crown, as wide as they are in the picture. @return Points."""
    wide, tall = SIZES[name]; k = TREES.index(name); sheet = np.asarray(Image.open(ASSETS / 'Textures' / 'Ground' / 'trees.png'))[..., 3] > 128; out = []
    for side in range(2):
        a = side * math.pi / 2; along = np.array((math.cos(a), 0.0, -math.sin(a))); row, column = k // 2, k % 2 * 2 + side; cell = sheet[row * H:(row + 1) * H, column * W:(column + 1) * W]
        def ends(low, high):
            x = np.nonzero(cell[int((1 - high) * H):max(int((1 - low) * H), int((1 - high) * H) + 1)].any(0))[0]
            return (x.min() / W * 2 - 1, x.max() / W * 2 - 1) if len(x) else (0.0, 0.0)
        at = lambda x, y: along * wide * x + np.array((0.0, tall * y, 0.0))
        if name.startswith('Pine'):
            for low, high in ((0.08, 0.52), (0.34, 0.76), (0.58, 0.98)): left, right = ends(low, low + 0.14); out += [at(left, low), at(right, low), at(0.0, high)]
            continue
        crown = next(y for y in np.linspace(0.1, 0.7, 25) if np.subtract(*ends(y, y + 0.03)[::-1]) > 0.5); steps = np.linspace(crown, 0.97, 5); sides = [ends(max(y - 0.05, 0), min(y + 0.05, 1.0)) for y in steps]
        out += [at(-0.05, 0.0), at(0.05, 0.0), at(0.0, crown + 0.1)]
        for (y, (l0, r0)), (u, (l1, r1)) in zip(zip(steps, sides), zip(steps[1:], sides[1:])): out += [at(l0, y), at(r0, y), at(r1, u), at(l0, y), at(r1, u), at(l1, u)]
    return np.array(out)

def afar(model):
    """What a scene adds to the thing that shows a tree: from here on it is two cards. Of what is not a tree, nothing."""
    name = model.split('/')[-1].split('.')[0]
    return {'farModel': Asset(f'Models/Props/{name}Far.glb'), 'farDistance': 50.0 if name.startswith('Street') else 75.0, 'shadowModel': Asset(f'Models/Props/{name}Shade.glb')} if name in TREES else {}

def shade(shape):
    """What casts a tree's shadow. Its leaves are pictures with holes, which cast none: here is a solid triangle for every
    tuft in them, as large as what there is of leaves in that place. Then one of every seven, as much larger: on the
    ground that is the same dappled shade, for a tenth of the work. Of the boughs only what is under the crown. Nobody
    sees it."""
    s, solid, seen = Shape(), SOLID, set(); n = 3
    # The corners of the nine small triangles of a large one, and places all over each of them, by their shares of its corners.
    small = [((i, j), (i + 1, j), (i, j + 1)) for i in range(n) for j in range(n - i)] + [((i + 1, j), (i + 1, j + 1), (i, j + 1)) for i in range(n - 1) for j in range(n - 1 - i)]
    corners = np.array([[(1 - (i + j) / n, i / n, j / n) for i, j in one] for one in small]); spread = np.array([(a, b, 1 - a - b) for a in np.linspace(0.05, 0.9, 7) for b in np.linspace(0.05, 0.95 - a, 7)]); at = np.einsum('ps,ksc->kpc', spread, corners)
    top = max(float(np.asarray(P, float).reshape(-1, 3)[:, 1].max()) for soups in shape.parts.values() for P, _, _ in soups)
    for material, soups in shape.parts.items():
        if getattr(material, 'alpha', None) != 'MASK':
            for P, N, U in soups:
                P = np.asarray(P, float).reshape(-1, 3, 3); low = P[..., 1].min(1) < 0.3 * top; s.soup(solid, P[low].reshape(-1, 3), np.asarray(N, float).reshape(-1, 3, 3)[low].reshape(-1, 3), np.asarray(U, float).reshape(-1, 3, 2)[low].reshape(-1, 2))
            continue
        holes = np.asarray(Image.open(ASSETS / 'Textures' / (material.maps + material.ext)).convert('RGBA'), np.float32)[..., 3] > 128; h, w = holes.shape; out = []
        for P, _, U in soups:
            for p, u in zip(np.asarray(P, float).reshape(-1, 3, 3), np.asarray(U, float).reshape(-1, 3, 2)):
                key = tuple(np.round(p.mean(0), 3))
                if key in seen: continue        # Its back.
                seen.add(key); uv = at @ u; there = holes[(uv[..., 1] * h).astype(int) % h, (uv[..., 0] * w).astype(int) % w].mean(1)
                for share, one in zip(there, corners @ p):
                    if share > 0.15: middle = one.mean(0); out += list(middle + (one - middle) * min(1.0, 1.1 * share ** 0.5))
        some = np.array(out).reshape(-1, 3, 3); few = some[np.random.default_rng(7).permutation(len(some))[:max(len(some) // 7, 1)]]; middle = few.mean(1, keepdims=True); out = (middle + (few - middle) * 7 ** 0.5 * 0.92).reshape(-1, 3); out[:, 1] = np.maximum(out[:, 1], 0.05)
        s.soup(solid, out, np.tile((0.0, 1.0, 0.0), (len(out), 1)), np.zeros((len(out), 2)))
    return s

def far(shapes):
    """Each tree as cards, a model of its own, for the trees that stand by themselves."""
    for name in TREES: s = Shape(); s.soup(CARD, *soup(name)); s.save('Props/' + name + 'Far'); shade(shapes[name]).save('Props/' + name + 'Shade')
