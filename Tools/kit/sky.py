"""The sky by night, painted: a moon where the light of the night comes from, stars, the Milky Way and thin clouds.

A photograph stood here before, and round its horizon trees, taller than any house of the town and hanging in the air
behind it. Nothing but sky is in this one. Below the horizon it is the same once more and darker: what water gives back.
"""
import math
import numpy as np
from PIL import Image
from scipy import ndimage
from .project import ASSETS, write_if_new

WIDTH = 2048
MIDDLING = 0.0365          # How bright the photograph was, all of it taken together: the scenes of the night are lit for that.

def _noise(x, z, seed, octaves=5):
    """Clouds of a plane: the same at the same place, larger and smaller ones together. @return About -1 to 1."""
    rng = np.random.default_rng(seed); out = np.zeros_like(x); weight, total = 1.0, 0.0
    for k in range(octaves):
        tile = rng.standard_normal((128, 128)); out += weight * ndimage.map_coordinates(tile, [(z * 2 ** k) % 128, (x * 2 ** k) % 128], order=1, mode='grid-wrap'); total += weight ** 2; weight *= 0.55
    return out / math.sqrt(total)

def night(sun):
    """@param sun Yaw and pitch of the light of the night, in degrees, as the scene has it."""
    w, h = WIDTH, WIDTH // 2; v, u = (np.mgrid[0:h, 0:w] + 0.5) / np.array((h, w))[:, None, None]; long, lat = (u - 0.5) * 2 * math.pi, np.abs(0.5 - v) * math.pi
    way = np.stack([np.sin(long) * np.cos(lat), np.sin(lat), -np.cos(long) * np.cos(lat)], -1); up = way[..., 1]
    yaw, pitch = (math.radians(a) for a in sun); moon = -np.array((-math.sin(yaw) * math.cos(pitch), math.sin(pitch), -math.cos(yaw) * math.cos(pitch))); off = np.degrees(np.arccos(np.clip(way @ moon, -1, 1)))
    # The air: nearly black overhead, paler and a little warm at the horizon, where the lamps of a town are in the haze.
    low = np.exp(-up / 0.16)[..., None]; colour = np.array((0.0065, 0.0095, 0.021)) * (1 - low) + np.array((0.034, 0.036, 0.05)) * low + np.array((0.03, 0.017, 0.006)) * np.exp(-up / 0.045)[..., None]
    colour += np.array((0.5, 0.62, 0.9)) * (0.05 * np.exp(-off / 7.0) + 0.018 * np.exp(-off / 28.0))[..., None]
    # The Milky Way: a band across the sky, brighter and duller along it, with dark lanes.
    pole = np.array((0.62, 0.42, -0.66)); pole /= np.linalg.norm(pole); across = way @ pole; one = np.cross(pole, (0, 1, 0)); one /= np.linalg.norm(one); two = np.cross(pole, one); along = np.arctan2(way @ one, way @ two)
    dust = _noise(along * 9 + 40, across * 26 + 40, 3); band = np.exp(-(across / 0.13) ** 2) * np.clip(0.75 + 0.35 * dust, 0, 2) * (1 - 0.6 * np.exp(-((across - 0.02 * dust) / 0.03) ** 2)); clear = np.clip(up / 0.35, 0, 1)
    colour += (band * clear * 0.017)[..., None] * np.array((0.86, 0.9, 1.0))
    # Stars: many faint and few bright, more of them in the band; each of a colour of its own.
    rng = np.random.default_rng(1931); stars = np.zeros((h, w, 3)); at = rng.standard_normal((9000, 3)); at /= np.linalg.norm(at, axis=1)[:, None]; at[:, 1] = np.abs(at[:, 1]); near = np.exp(-((at @ pole) / 0.16) ** 2); at = at[rng.random(len(at)) < 0.35 + 0.65 * near]
    bright = np.minimum(0.014 * rng.pareto(1.3, len(at)) + 0.014, 1.0); warm = rng.normal(0, 0.16, len(at))
    for (x, y, z), much, tint in zip(at, bright, warm):
        px, py = (math.atan2(x, -z) / (2 * math.pi) + 0.5) * w, (0.5 - math.asin(y) / math.pi) * h; wide = 0.44 + 0.3 * min(much, 1.0); stretch = min(1 / max(math.sqrt(1 - y * y), 0.02), 30.0); rx, ry = int(3 * wide * stretch) + 1, 3
        ys = np.arange(max(0, int(py) - ry), min(h // 2, int(py) + ry + 1)); xs = np.arange(int(px) - rx, int(px) + rx + 1)
        spot = np.exp(-((ys + 0.5 - py)[:, None] ** 2 + ((xs + 0.5 - px)[None, :] / stretch) ** 2) / (2 * wide * wide)) * much * min(1.0, y / 0.22)
        stars[np.ix_(ys, xs % w)] += spot[..., None] * np.clip((1 + tint, 1.0, 1 - tint), 0.5, 1.4)
    stars[h // 2:] = stars[:h // 2][::-1] * 0.25
    # Thin clouds, as on a ceiling: small and close together far off. Where the moon is behind them they are bright.
    x, z = way[..., 0] / (up + 0.09), way[..., 2] / (up + 0.09); cloud = _noise(x * 1.5 + 60, z * 2.4 + 60, 8, 6); cover = np.clip((cloud - 0.35) / 1.3, 0, 1) ** 1.2 * np.clip(up / 0.05, 0.25, 1); cover = np.clip(cover, 0, 0.92)[..., None]
    lit = np.array((0.026, 0.03, 0.044)) + np.array((0.5, 0.6, 0.85)) * (0.16 * np.exp(-off / 9.0) + 0.05 * np.exp(-off / 32.0))[..., None] + np.array((0.02, 0.012, 0.005)) * low
    # The moon itself, three times as large as it is, as everybody remembers it; with its seas.
    seas = _noise((way @ np.cross(moon, (0, 1, 0))) * 95 + 30, way[..., 1] * 95 + 30, 5, 3); disc = np.clip((0.85 - off) / 0.16, 0, 1) * (1.0 - 0.22 * np.clip(seas, -0.4, 1.3))
    colour = (colour + stars) * (1 - cover) + lit * cover + (disc * (1 - 0.55 * cover[..., 0]) * 2.0)[..., None] * np.array((1.0, 0.97, 0.88))
    colour[h // 2:] = np.minimum(colour[h // 2:], 0.3) * np.linspace(0.8, 0.35, h - h // 2)[:, None, None]
    colour *= MIDDLING / (np.clip(colour, 0, 1).mean((0, 1)) @ np.array((0.2126, 0.7152, 0.0722)))
    # A little unrest in the last figure of it, or the dark would lie in steps.
    pixels = np.clip(np.clip(colour, 0, 1) ** (1 / 2.2) * 255 + rng.uniform(-0.5, 0.5, (h, w, 1)), 0, 255).round().astype(np.uint8)
    import io
    out = io.BytesIO(); Image.fromarray(pixels).save(out, 'JPEG', quality=92, subsampling=0); path = ASSETS / 'Textures' / 'Sky' / 'Night.jpg'; path.parent.mkdir(parents=True, exist_ok=True); write_if_new(path, out.getvalue())
