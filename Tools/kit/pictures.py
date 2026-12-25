"""Surfaces as layers of colour, height, roughness and glow, and the maps that come of them."""
import io
import numpy as np
from PIL import Image
from scipy import ndimage
from .project import ASSETS, DEPS, sidecar, write_if_new

HAVEN = DEPS / 'polyhaven' / 'textures'
_read = {}

def photo(name, what='diff'):
    if (name, what) not in _read:
        image = Image.open(HAVEN / name / f'{what}.jpg').convert('RGB')
        _read[name, what] = np.asarray(image, np.float32) / 255
    return _read[name, what]

def softened(name, radius):
    key = (name, round(radius, 2))
    if key not in _read: _read[key] = np.dstack([ndimage.gaussian_filter(photo(name)[..., c], radius, mode='wrap') for c in range(3)])
    return _read[key]

def smooth(a, radius): return ndimage.gaussian_filter(a, radius, mode='wrap')

def store(name, array, quality=88, **settings):
    """Saves a picture between 0 and 1 below Assets/Textures and makes it an asset."""
    pixels = (np.clip(array, 0, 1) * 255 + 0.5).astype(np.uint8)
    out, png = io.BytesIO(), name.endswith('.png')
    Image.fromarray(pixels).save(out, 'PNG' if png else 'JPEG', **({'optimize': True} if png else {'quality': quality, 'subsampling': 0}))
    path = ASSETS / 'Textures' / name
    write_if_new(path, out.getvalue())
    sidecar(path, 'Texture2D', 'CNA.TextureImporter', {'wrapMode': 'Wrap', 'filterMode': 'Linear', 'generateMipmaps': True, **settings})

def normal_map(height, metres_per_pixel, strength=1.0):
    """Green is up the picture, as glTF has it."""
    x = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) / (2 * metres_per_pixel) * strength
    y = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) / (2 * metres_per_pixel) * strength
    n = np.dstack([-x, y, np.ones_like(x)])
    return n / np.linalg.norm(n, axis=2, keepdims=True) * 0.5 + 0.5

class Canvas:
    """A wall, seen from before it. Lengths are metres, from the top left corner; depth is out of the wall."""
    def __init__(self, width, height, pixels=100):
        self.scale, self.w, self.h = pixels, round(width * pixels), round(height * pixels)
        self.colour = np.zeros((self.h, self.w, 3), np.float32)
        self.depth = np.zeros((self.h, self.w), np.float32)
        self.fine = np.zeros((self.h, self.w), np.float32)   # Of the material itself, for the normal map alone.
        self.rough = np.full((self.h, self.w), 0.85, np.float32)
        self.metal = np.zeros((self.h, self.w), np.float32)
        self.glow = np.zeros((self.h, self.w, 3), np.float32)

    def cut(self, x, y, w, h):
        a, b = round(x * self.scale), round(y * self.scale)
        c, d = round((x + w) * self.scale), round((y + h) * self.scale)
        return slice(max(b, 0), min(d, self.h)), slice(max(a, 0), min(c, self.w))

    def sample(self, name, rows, columns, metres, tint=(1, 1, 1), gain=1.0, flat=0.0):
        """@param metres What the photograph's side measures. @param flat How much of it gives way to its mean."""
        image = photo(name); side = image.shape[0]
        y = (np.arange(rows.start, rows.stop) / self.scale / metres * side).astype(int) % side
        x = (np.arange(columns.start, columns.stop) / self.scale / metres * side).astype(int) % side
        part = image[np.ix_(y, x)]
        if side / metres > self.scale * 1.6:   # Seen smaller than it is: no glitter.
            part = softened(name, side / metres / self.scale * 0.4)[np.ix_(y, x)]
        mean = image.mean((0, 1))
        return (part * (1 - flat) + mean * flat) * np.asarray(tint, np.float32) * gain

    def fill(self, x, y, w, h, name, metres, depth=0.0, tint=(1, 1, 1), gain=1.0, flat=0.0, rough=0.85, relief=0.012):
        rows, columns = self.cut(x, y, w, h)
        if rows.start >= rows.stop or columns.start >= columns.stop: return
        part = self.sample(name, rows, columns, metres, tint, gain, flat)
        self.colour[rows, columns] = part
        self.depth[rows, columns] = depth
        grey = part.mean(2); self.fine[rows, columns] = (grey - grey.mean()) * relief / max(grey.std(), 0.02) * 0.25
        self.rough[rows, columns] = rough; self.metal[rows, columns] = 0; self.glow[rows, columns] = 0

    def paint(self, x, y, w, h, colour, depth=0.0, rough=0.6, grain=0.04, metal=0.0, bevel=0.0):
        rows, columns = self.cut(x, y, w, h)
        if rows.start >= rows.stop or columns.start >= columns.stop: return
        shape = (rows.stop - rows.start, columns.stop - columns.start)
        rng = np.random.default_rng(round(x * 977 + y * 7919 + w * 31) % 2 ** 31)
        dirt = ndimage.gaussian_filter(rng.standard_normal(shape), (3, 1.2)) * 3
        self.colour[rows, columns] = np.asarray(colour, np.float32) * (1 + grain * dirt[..., None])
        self.depth[rows, columns] = depth
        if bevel > 0:
            up = np.minimum(np.arange(shape[0]) + 1, np.arange(shape[0], 0, -1))[:, None] / self.scale
            across = np.minimum(np.arange(shape[1]) + 1, np.arange(shape[1], 0, -1))[None, :] / self.scale
            self.depth[rows, columns] -= np.clip(bevel - np.minimum(up, across), 0, bevel)
        self.fine[rows, columns] = 0
        self.rough[rows, columns] = rough; self.metal[rows, columns] = metal; self.glow[rows, columns] = 0

    def glass(self, x, y, w, h, depth, behind=(0.05, 0.055, 0.06), light=None, sky=0.16, seed=0):
        """A pane: dark, with the sky in its upper part, and what the lamp behind it gives at night."""
        rows, columns = self.cut(x, y, w, h)
        if rows.start >= rows.stop or columns.start >= columns.stop: return
        up = np.linspace(1, 0, rows.stop - rows.start)[:, None]; across = np.linspace(0, 1, columns.stop - columns.start)[None, :]
        wave = 0.5 + 0.5 * np.sin(across * 5 + up * 3 + seed)
        shine = sky * (0.35 + 0.65 * up) * (0.7 + 0.3 * wave)
        self.colour[rows, columns] = np.asarray(behind, np.float32) + shine[..., None] * np.array([0.62, 0.72, 0.85])
        self.depth[rows, columns] = depth; self.fine[rows, columns] = 0
        self.rough[rows, columns] = 0.2; self.metal[rows, columns] = 0
        if light is not None: self.glow[rows, columns] = np.asarray(light, np.float32) * (0.75 + 0.25 * up)[..., None]
        else: self.glow[rows, columns] = 0

    def picture(self):
        """Colour with the shade that lies in every corner, and dirt below what sticks out."""
        near, far = smooth(self.depth, self.scale * 0.035), smooth(self.depth, self.scale * 0.14)
        corner = np.clip(1 - np.clip(near - self.depth, 0, 1) * 5.5, 0.45, 1) * np.clip(1 - np.clip(far - self.depth, 0, 1) * 2.2, 0.55, 1)
        thrown, reach = np.zeros_like(self.depth), int(self.scale * 0.34)
        for step in range(2, reach, 2):       # The shadow of the ledge above, from a high and soft light.
            over = np.roll(self.depth, step, 0) - self.depth
            thrown = np.maximum(thrown, np.clip(over / (step / self.scale) - 0.55, 0, 1))
        rng = np.random.default_rng(7)
        streaks = smooth(rng.standard_normal(self.depth.shape), (self.scale * 0.8, 1.5)); streaks /= streaks.std()
        cloud = smooth(rng.standard_normal(self.depth.shape), self.scale * 0.7); cloud /= cloud.std()
        self.shade = corner * (1 - 0.4 * smooth(thrown, 1.5))
        grey = self.colour.mean(2, keepdims=True)      # Coal smoke has lain on all of it for thirty years.
        aged = grey + (self.colour - grey) * 0.68
        return aged * np.array([1.0, 0.985, 0.95]) * self.shade[..., None] * (1 + 0.025 * streaks + 0.03 * cloud)[..., None]

    def pictures(self, half_maps=True, strength=1.0):
        """Colour; and half as large: how it leans; shade, roughness and metal; and what glows."""
        colour = self.picture(); bumps = normal_map(self.depth + self.fine, 1 / self.scale, strength * 0.55)
        orm = np.dstack([self.shade, self.rough, self.metal])
        glow = self.glow
        if half_maps:
            half = lambda a: (a[::2, ::2] + a[1::2, ::2] + a[::2, 1::2] + a[1::2, 1::2]) / 4
            bumps, orm, glow = half(bumps), half(orm), half(glow)
        return colour, bumps, orm, glow
    def save(self, name, half_maps=True, strength=1.0):
        colour, bumps, orm, glow = self.pictures(half_maps, strength); store(name + '.jpg', colour)
        store(name + '_n.jpg', bumps, 85); store(name + '_orm.jpg', orm, 80)
        if self.glow.max() > 0: store(name + '_e.jpg', glow, 80)
