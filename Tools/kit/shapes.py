"""Triangles by material, and a writer of .glb whose pictures stay files of their own, shared by all models. +Y is up."""
import contextlib, json, math, struct
import numpy as np
from .project import ASSETS, sidecar, write_if_new

class Material:
    """@param maps The name of a set below Assets/Textures: NAME.jpg, and NAME_n, _orm and _e where they exist."""
    def __init__(self, name, maps=None, colour=(1, 1, 1), rough=0.8, metal=0.0, glow=None, alpha=None, two_sided=False, ext='.jpg', opacity=1.0, shine=1.0, grain=1.0):
        self.name, self.maps, self.colour, self.rough, self.metal, self.glow, self.alpha, self.two_sided, self.ext, self.opacity = name, maps, colour, rough, metal, glow, alpha, two_sided, ext, opacity
        self.grain = grain      # How many times finer its picture lies than whoever lays it says.
        self.shine = shine      # Nought for leaves: even chalk reflects the sky where it is seen nearly edge on, and a tree of cards would be grey.
    def json(self, picture):
        pbr = {'baseColorFactor': [*self.colour, self.opacity], 'metallicFactor': self.metal, 'roughnessFactor': self.rough}
        made = {'name': self.name, 'pbrMetallicRoughness': pbr}
        if self.maps:
            assert (ASSETS / 'Textures' / (self.maps + self.ext)).exists(), f'{self.maps}: no such picture'
            pbr['baseColorTexture'] = {'index': picture(self.maps + self.ext)}
            exists = lambda s: (ASSETS / 'Textures' / (self.maps + s)).exists()
            if exists('_n.jpg'): made['normalTexture'] = {'index': picture(self.maps + '_n.jpg')}
            if exists('_orm.jpg'):
                pbr['metallicRoughnessTexture'] = made['occlusionTexture'] = {'index': picture(self.maps + '_orm.jpg')}
                pbr['metallicFactor'] = pbr['roughnessFactor'] = 1.0
            if exists('_e.jpg'): made['emissiveTexture'] = {'index': picture(self.maps + '_e.jpg')}; made['emissiveFactor'] = list(self.glow or (1, 1, 1))
        if self.glow and 'emissiveFactor' not in made: made['emissiveFactor'] = list(self.glow)
        if self.alpha: made['alphaMode'] = self.alpha
        if self.alpha == 'MASK': made['alphaCutoff'] = 0.45
        if self.two_sided: made['doubleSided'] = True
        if self.shine != 1.0: made['extensions'] = {'KHR_materials_specular': {'specularFactor': self.shine}}
        return made

class Palette:
    """Many materials without a picture made one: each keeps its colour, its roughness, its metal and its glow as a
    square of three small pictures, and every point of it looks at the middle of its square. To the eye nothing
    changes; to the machine a car is two draws where it was fourteen, and a draw is what a frame is made of."""
    SIDE, CELL = 16, 8
    def __init__(self, name):
        self.name, self.cells = name, {}
        self.material = Material(name.split('/')[-1].lower(), name, ext='.png', glow=(1.0, 1.0, 1.0))
    def cell(self, material):
        colour = tuple(material.colour[:3])
        if material.maps:      # A picture seen from afar is its middling colour.
            from PIL import Image
            pixels = (np.asarray(Image.open(ASSETS / 'Textures' / (material.maps + material.ext)).convert('RGB').resize((16, 16)), float) / 255.0) ** 2.2
            colour = tuple(float(c) for c in pixels.reshape(-1, 3).mean(0) * np.asarray(colour))
        key = (tuple(round(float(c), 4) for c in colour), round(material.rough, 3), round(material.metal, 3), tuple(round(float(c), 3) for c in (material.glow or (0, 0, 0))))
        index = self.cells.setdefault(key, len(self.cells))
        assert index < self.SIDE * self.SIDE, 'the palette is full'
        return ((index % self.SIDE + 0.5) / self.SIDE, (index // self.SIDE + 0.5) / self.SIDE)
    def flatten(self, shape, pictures=False):
        """@return The shape with its plain materials as this palette's one. @param pictures Those with a picture too,
        as their middling colour: for what is only seen from afar. What one sees through stays what it was."""
        out = Shape(); out.shapes = shape.shapes
        for material, soups in shape.parts.items():
            if material.alpha or material.opacity < 1.0 or material.shine != 1.0 or (material.maps and not pictures): out.parts.setdefault(material, []).extend(soups); continue
            uv = self.cell(material)
            for points, normals, _ in soups:
                flat = np.tile(uv, (len(points), 1))
                out.parts.setdefault(self.material, []).append((points, normals, flat))
                if material.two_sided:      # The palette's material has one side: what had two gets its back as triangles of its own.
                    back = np.arange(len(points)).reshape(-1, 3)[:, [0, 2, 1]].reshape(-1)
                    out.parts[self.material].append((points[back], -normals[back], flat))
        return out
    def write(self):
        """The three pictures. Before any model that uses them is saved: a material looks which of them exist."""
        from .pictures import store
        n = self.SIDE * self.CELL; base, orm, glow = np.full((n, n, 3), 0.5), np.full((n, n, 3), (1.0, 0.8, 0.0)), np.zeros((n, n, 3))
        srgb = lambda c: np.where(np.asarray(c) <= 0.0031308, np.asarray(c) * 12.92, 1.055 * np.clip(c, 0, 1) ** (1 / 2.4) - 0.055)
        for (colour, rough, metal, shine), index in self.cells.items():
            y, x = index // self.SIDE * self.CELL, index % self.SIDE * self.CELL
            base[y:y + self.CELL, x:x + self.CELL] = srgb(colour); orm[y:y + self.CELL, x:x + self.CELL] = (1.0, rough, metal); glow[y:y + self.CELL, x:x + self.CELL] = srgb(shine)
        how = dict(wrapMode='Clamp', filterMode='Nearest', generateMipmaps=False)
        store(self.name + '.png', base, **how); store(self.name + '_orm.jpg', orm, quality=98, **how); store(self.name + '_e.jpg', glow, quality=98, **how)

@contextlib.contextmanager
def together(name):
    """Whatever is saved within has its plain materials as those of one palette, which is written when all of it is known."""
    Shape.waiting = waiting = []
    try: yield
    finally: Shape.waiting = None
    palette = Palette(name); ready = [(palette.flatten(shape), more) for shape, more in waiting]; palette.write()
    for shape, more in ready: shape.save(*more)

def rot_y(degrees):
    a = math.radians(degrees); c, s = math.cos(a), math.sin(a)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])

class Shape:
    waiting = None      # What `together` holds back.
    def __init__(self):
        self.parts, self.turn, self.at = {}, np.eye(3), np.zeros(3)
        self.shapes = {}      # Other forms the model can take, by name: each says where every point of it is then. They become morph targets.
    def place(self, at=(0, 0, 0), degrees=0): self.at, self.turn = np.asarray(at, float), rot_y(degrees); return self
    def soup(self, material, points, normals, uvs):
        """@param points Three to a triangle, anticlockwise from outside."""
        points = np.asarray(points, float) @ self.turn.T + self.at; normals = np.asarray(normals, float) @ self.turn.T
        self.parts.setdefault(material, []).append((points, normals, np.asarray(uvs, float) * material.grain))
    def finer(self, longest=80.0):
        """The same with no side of a triangle longer than this. Fog is reckoned at the corners and laid between them: a
        quay in two triangles, whose corners are all far away, is in the fog where one stands on it. Two triangles that
        share a side divide it alike, so no gap opens between them."""
        for material, soups in self.parts.items():
            rows = np.concatenate([np.hstack([p, n, t]).reshape(-1, 3, 8) for p, n, t in soups])
            while True:
                far = np.linalg.norm(np.roll(rows[:, :, :3], -1, 1) - rows[:, :, :3], axis=2) > longest + 1e-6; many = far.sum(1)
                if not many.any(): break
                out = [rows[many == 0]]; mid = (rows + np.roll(rows, -1, 1)) / 2
                for count in (1, 2, 3):
                    t, f = rows[many == count], far[many == count]
                    if not len(t): continue
                    k = np.argmax(f, 1) if count == 1 else np.argmin(f, 1) if count == 2 else np.zeros(len(t), int); i = np.arange(len(t)); m = mid[many == count]      # Turned so that the odd side comes first.
                    a, b, c = (t[i, (k + s) % 3] for s in range(3)); ab, bc, ca = (m[i, (k + s) % 3] for s in range(3))
                    for one in {1: ((a, ab, c), (ab, b, c)), 2: ((a, b, bc), (a, bc, ca), (ca, bc, c)), 3: ((a, ab, ca), (ab, b, bc), (ca, bc, c), (ab, bc, ca))}[count]: out.append(np.stack(one, 1))
                rows = np.concatenate(out)
            rows = rows.reshape(-1, 8); self.parts[material] = [(rows[:, :3], rows[:, 3:6], rows[:, 6:])]
        return self
    def quad(self, material, a, b, c, d, uv=None, normal=None):
        """Anticlockwise from outside: bottom left, bottom right, top right, top left. @param uv Of these four, or metres to a picture."""
        a, b, c, d = (np.asarray(p, float) for p in (a, b, c, d))
        n = np.cross(b - a, d - a); n = n / (np.linalg.norm(n) or 1) if normal is None else np.asarray(normal, float)
        if uv is None or np.isscalar(uv):
            m = uv or 2.0; w, h = np.linalg.norm(b - a) / m, np.linalg.norm(d - a) / m; uv = ((0, 0), (w, 0), (w, -h), (0, -h))
        self.soup(material, (a, b, c, a, c, d), [n] * 6, [uv[i] for i in (0, 1, 2, 0, 2, 3)])
    def flat(self, material, x0, z0, x1, z1, y, metres=4.0, up=True):
        """A piece of ground; its picture lies as the world does, so that pieces go on in each other."""
        p = [(x0, y, z1), (x1, y, z1), (x1, y, z0), (x0, y, z0)]; uv = [(q[0] / metres, q[2] / metres) for q in p]
        if up: self.quad(material, *p, uv)
        else: self.quad(material, p[3], p[2], p[1], p[0], [uv[i] for i in (3, 2, 1, 0)])
    def box(self, material, low, high, metres=2.0, skip=''):
        """@param skip Sides to leave out: n (-z), s (+z), w (-x), e (+x), t, b."""
        (x0, y0, z0), (x1, y1, z1) = low, high
        if 's' not in skip: self.quad(material, (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1), metres)
        if 'n' not in skip: self.quad(material, (x1, y0, z0), (x0, y0, z0), (x0, y1, z0), (x1, y1, z0), metres)
        if 'e' not in skip: self.quad(material, (x1, y0, z1), (x1, y0, z0), (x1, y1, z0), (x1, y1, z1), metres)
        if 'w' not in skip: self.quad(material, (x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0), metres)
        if 't' not in skip: self.quad(material, (x0, y1, z1), (x1, y1, z1), (x1, y1, z0), (x0, y1, z0), metres)
        if 'b' not in skip: self.quad(material, (x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1), metres)
    def lathe(self, material, rings, sides=12, centre=(0, 0, 0), metres=1.0, axis='y'):
        """Rings (height, radius) from below, round an axis."""
        turn = {'y': np.eye(3), 'x': np.array([[0, 1, 0], [1, 0, 0], [0, 0, -1]], float), 'z': np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float), '-z': np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float)}[axis]
        a = np.arange(sides + 1) * 2 * math.pi / sides; ca, sa = np.cos(a), np.sin(a); v = 0.0
        for (y0, r0), (y1, r1) in zip(rings, rings[1:]):
            run = math.hypot(y1 - y0, r1 - r0)
            if run < 1e-6: continue
            ny, nr = (r0 - r1) / run, (y1 - y0) / run; around = 2 * math.pi * max(r0, r1) / metres; around = max(1, round(around)) if around > 0.6 else around
            for i in range(sides):
                p = [np.array((ca[i] * r0, y0, -sa[i] * r0)), np.array((ca[i + 1] * r0, y0, -sa[i + 1] * r0)), np.array((ca[i + 1] * r1, y1, -sa[i + 1] * r1)), np.array((ca[i] * r1, y1, -sa[i] * r1))]
                n = [np.array((ca[k] * nr, ny, -sa[k] * nr)) for k in (i, i + 1, i + 1, i)]
                t = [(i / sides * around, -v), ((i + 1) / sides * around, -v), ((i + 1) / sides * around, -v - run / metres), (i / sides * around, -v - run / metres)]
                order = [(0, 1, 2), (0, 2, 3)] if r0 > 0 and r1 > 0 else [(0, 1, 2)] if r1 > 0 and r0 > 0 else [(0, 2, 3)] if r0 == 0 else [(0, 1, 2)]
                for tri in order: self.soup(material, [turn @ p[k] + centre for k in tri], [turn @ n[k] for k in tri], [t[k] for k in tri])
            v += run / metres
    def rod(self, material, a, b, radius, sides=6, metres=1.0):
        a, b = np.asarray(a, float), np.asarray(b, float); way = b - a; long = np.linalg.norm(way); way = way / long
        side = np.cross(way, (0, 1, 0)); side = np.array((1.0, 0, 0)) if np.linalg.norm(side) < 1e-4 else side / np.linalg.norm(side); up = np.cross(side, way)
        for i in range(sides):
            d = [side * math.cos(t) + up * math.sin(t) for t in (i * 2 * math.pi / sides, (i + 1) * 2 * math.pi / sides)]
            p = [a + d[0] * radius, a + d[1] * radius, b + d[1] * radius, b + d[0] * radius]; u = [i / sides, (i + 1) / sides]
            out = np.cross(p[1] - p[0], p[3] - p[0]) @ (d[0] + d[1]); o = (0, 1, 2, 0, 2, 3) if out > 0 else (0, 2, 1, 0, 3, 2)
            n = [d[0], d[1], d[1], d[0]]; t = [(u[0], 0), (u[1], 0), (u[1], long / metres), (u[0], long / metres)]
            self.soup(material, [p[k] for k in o], [n[k] for k in o], [t[k] for k in o])
    def sweep(self, material, path, profile, closed=False, metres=2.0, smooth=False):
        """A profile of (aside, up) points, drawn along points of a path. Aside is to the right of the way.

        A piece of the profile that goes to the right looks up: round a thing, the profile goes clockwise as seen from behind."""
        profile = profile[::-1]
        path = [np.asarray(p, float) for p in path]; n = len(path); frames, far = [], [0.0]
        for i in range(n):
            before, after = path[i - 1] if i or closed else path[0], path[(i + 1) % n] if i + 1 < n or closed else path[-1]
            into, out = path[i] - before, after - path[i]
            into, out = (v / (np.linalg.norm(v) or 1) for v in (into, out)); way = into + out; way[1] = 0; way /= np.linalg.norm(way)
            right = np.array((-way[2], 0, way[0])); bend = max(0.4, abs(float(np.dot(way, out if np.linalg.norm(out) else into)))); frames.append((path[i], right / bend))
        for i in range(1, n + (1 if closed else 0)): far.append(far[-1] + np.linalg.norm(path[i % n] - path[i - 1]))
        along = [0.0]
        for p, q in zip(profile, profile[1:]): along.append(along[-1] + math.dist(p, q))
        at = lambda i, k: frames[i % n][0] + frames[i % n][1] * profile[k][0] + np.array((0, profile[k][1], 0))
        for i in range(n if closed else n - 1):
            for k in range(len(profile) - 1):
                a, b, c, d = at(i, k), at(i, k + 1), at(i + 1, k + 1), at(i + 1, k)
                self.quad(material, d, c, b, a, ((far[i + 1] / metres, along[k] / metres), (far[i + 1] / metres, along[k + 1] / metres), (far[i] / metres, along[k + 1] / metres), (far[i] / metres, along[k] / metres)))
    def grid(self, material, points, metres=1.0, close=False, inside=None, flat=False, uv=None):
        """A sheet through rows of points, smooth. It looks away from `inside`, by default from the middle of its points.

        @param close Whether the last point of a row is joined to its first. @param uv A function of (row, column) in place of metres."""
        P = np.asarray(points, float); n, m = P.shape[:2]
        if close: P = np.concatenate([P, P[:, :1]], 1); m += 1
        du, dv = np.gradient(P, axis=0), np.gradient(P, axis=1)
        if close: dv[:, 0] = dv[:, -1] = (P[:, 1] - P[:, -2]) / 2
        N = np.cross(du, dv); long = np.linalg.norm(N, axis=2, keepdims=True); N = N / np.where(long < 1e-9, 1, long)
        middle = P.reshape(-1, 3).mean(0) if inside is None else np.asarray(inside, float)
        out = (N * (P - middle)).sum(2).mean() >= 0
        if not out: N = -N
        along = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P[:, m // 2], axis=0), axis=1))]) / metres
        across = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P[n // 2], axis=0), axis=1))]) / metres
        pts, nrm, tex = [], [], []
        for i in range(n - 1):
            for j in range(m - 1):
                q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
                if not out: q = q[::-1]
                for a, b, c in ((0, 1, 2), (0, 2, 3)):
                    tri = [q[a], q[b], q[c]]; corners = [P[t] for t in tri]
                    if np.linalg.norm(np.cross(corners[1] - corners[0], corners[2] - corners[0])) < 1e-10: continue
                    face = np.cross(corners[1] - corners[0], corners[2] - corners[0]); face /= np.linalg.norm(face)
                    pts += corners; nrm += [face if flat else N[t] for t in tri]; tex += [uv(*t) if uv else (along[t[0]], across[t[1]]) for t in tri]
        if pts: self.soup(material, pts, nrm, tex)
    def add(self, other, mirror=False, at=(0, 0, 0), degrees=0):
        """Takes all of another shape, as it is or seen in a mirror that stands along the car."""
        turn = rot_y(degrees)
        for material, soups in other.parts.items():
            for p, n, t in soups:
                p, n = p.copy(), n.copy()
                if mirror: p[:, 0] *= -1; n[:, 0] *= -1; p, n, t = (a.reshape(-1, 3, a.shape[1])[:, ::-1].reshape(-1, a.shape[1]) for a in (p, n, t))
                self.parts.setdefault(material, []).append((p @ turn.T + np.asarray(at, float), n @ turn.T, t))
        return self
    def cut(self, low, high, leave=()):
        """What of the shape lies in a box, taken out of it. A triangle that reaches over an edge of the box is cut there.

        @param leave Names of materials that stay as they are. @return The piece, as a shape of its own."""
        piece = Shape(); low, high = np.asarray(low, float), np.asarray(high, float)
        def clip(poly, axis, at, sign):
            """A polygon of rows (point, normal, uv) in two: what lies on the near side of a plane, and what beyond."""
            near, far = [], []
            for a, b in zip(poly, poly[1:] + poly[:1]):
                da, db = (a[axis] - at) * sign, (b[axis] - at) * sign
                (near if da <= 0 else far).append(a)
                if da * db < 0: m = a + (b - a) * (da / (da - db)); near.append(m); far.append(m)
            return near, far
        for material in list(self.parts):
            if material.name in leave: continue
            kept, taken = [], []
            for points, normals, uvs in self.parts[material]:
                rows = np.hstack([points, normals, uvs]).reshape(-1, 3, 8); ends_low, ends_high = rows[:, :, :3].min(1), rows[:, :, :3].max(1)
                out = ((ends_low >= high - 1e-6) | (ends_high <= low + 1e-6)).any(1); inside = ((ends_low >= low - 1e-6) & (ends_high <= high + 1e-6)).all(1) & ~out
                kept.extend(rows[out]); taken.extend(rows[inside])
                for triangle in rows[~out & ~inside]:
                    poly = list(triangle)
                    for axis in range(3):
                        for at, sign in ((low[axis], -1), (high[axis], 1)):
                            if len(poly) < 3: break
                            poly, beyond = clip(poly, axis, at, sign)
                            for k in range(1, len(beyond) - 1): kept.append(np.array((beyond[0], beyond[k], beyond[k + 1])))
                    for k in range(1, len(poly) - 1): taken.append(np.array((poly[0], poly[k], poly[k + 1])))
            whole = lambda t: [(t[:, :, :3].reshape(-1, 3), t[:, :, 3:6].reshape(-1, 3), t[:, :, 6:].reshape(-1, 2))]
            if kept: self.parts[material] = whole(np.array(kept))
            else: del self.parts[material]
            if taken: piece.parts[material] = whole(np.array(taken))
        return piece
    def moved(self, by):
        """The same shape elsewhere: what was at `by` is at the origin."""
        out = Shape(); out.parts = {m: [(p - np.asarray(by, float), n, t) for p, n, t in soups] for m, soups in self.parts.items()}; return out

    def triangles(self): return sum(len(p[0]) for part in self.parts.values() for p in part) // 3

    def save(self, name, folder='Models', settings=None):
        """Writes Assets/Models/NAME.glb. A material is a part, and so are several that say the same."""
        if Shape.waiting is not None: Shape.waiting.append((self, (name, folder, settings))); return None
        alike, parts = {}, {}
        for material, soups in self.parts.items(): parts.setdefault(alike.setdefault(json.dumps(material.json(str)), material), []).extend(soups)
        pictures, blob, views, accessors, meshes, nodes, materials = [], bytearray(), [], [], [], [], []
        def picture(path):
            uri = '../' * (name.count('/') + 1) + 'Textures/' + path
            if uri not in pictures: pictures.append(uri)
            return pictures.index(uri)
        def add(data, kind, target, limits=False):
            while len(blob) % 4: blob.append(0)
            views.append({'buffer': 0, 'byteOffset': len(blob), 'byteLength': data.nbytes, 'target': target}); blob.extend(data.tobytes())
            one = {'bufferView': len(views) - 1, 'componentType': 5125 if data.dtype == np.uint32 else 5126, 'count': len(data), 'type': kind}
            if limits: one['min'], one['max'] = data.min(0).tolist(), data.max(0).tolist()
            accessors.append(one); return len(accessors) - 1
        for material, soups in parts.items():
            rows = np.hstack([np.vstack([s[k] for s in soups]) for k in range(3)]).astype(np.float32)
            rows[:, :3] = np.round(rows[:, :3], 4); rows[:, 3:6] = np.round(rows[:, 3:6], 3); rows[:, 6:] = np.round(rows[:, 6:], 4)
            unique, index = np.unique(rows + 0.0, axis=0, return_inverse=True)
            materials.append(material.json(picture))
            meshes.append({'name': material.name, 'primitives': [{'attributes': {'POSITION': add(unique[:, :3].copy(), 'VEC3', 34962, True), 'NORMAL': add(unique[:, 3:6].copy(), 'VEC3', 34962), 'TEXCOORD_0': add(unique[:, 6:].copy(), 'VEC2', 34962)},
                                                              'indices': add(index.reshape(-1).astype(np.uint32), 'SCALAR', 34963), 'material': len(materials) - 1}]})
            if self.shapes:      # How far each point is from where it was, in each of the model's other forms.
                where = unique[:, :3].astype(np.float64)
                meshes[-1]['primitives'][0]['targets'] = [{'POSITION': add(np.round(form(where.copy()) - where, 4).astype(np.float32), 'VEC3', 34962, True)} for form in self.shapes.values()]
                meshes[-1]['weights'] = [0.0] * len(self.shapes); meshes[-1]['extras'] = {'targetNames': list(self.shapes)}
            nodes.append({'name': material.name, 'mesh': len(meshes) - 1})
        doc = {'asset': {'version': '2.0', 'generator': 'Last Tram'}, 'scene': 0, 'scenes': [{'nodes': list(range(len(nodes)))}], 'nodes': nodes, 'meshes': meshes, 'materials': materials,
               'accessors': accessors, 'bufferViews': views, 'buffers': [{'byteLength': len(blob)}]}
        if pictures: doc['images'] = [{'uri': p} for p in pictures]; doc['textures'] = [{'source': i} for i in range(len(pictures))]
        if any('extensions' in m for m in materials): doc['extensionsUsed'] = ['KHR_materials_specular']
        text = json.dumps(doc, separators=(',', ':')).encode(); text += b' ' * (-len(text) % 4); blob += b'\0' * (-len(blob) % 4)
        path = ASSETS / folder / (name + '.glb')
        write_if_new(path, struct.pack('<III', 0x46546C67, 2, 28 + len(text) + len(blob)) + struct.pack('<II', len(text), 0x4E4F534A) + text + struct.pack('<II', len(blob), 0x004E4942) + bytes(blob))
        sidecar(path, 'Model', 'CNA.ModelImporter', settings)
        return path
