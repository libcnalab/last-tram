"""What lies on the ground, and other surfaces that go on for ever: taken from photographs, made fit for each other."""
import numpy as np
from PIL import Image
from .pictures import normal_map, photo, smooth, store
from .project import ASSETS

def surface(name, source, side=1024, tint=(1, 1, 1), grey=0.0, small=512, rough=None, second=None, dull=0.0):
    """@param grey How much of its colour it loses. @param dull How rough it is at the least: one of the photographs says of gravel that it is a mirror. @param second Another photograph, in patches."""
    a = photo(source) * np.asarray(tint, np.float32); mean = a.mean(2, keepdims=True); a = mean + (a - mean) * (1 - grey)
    size = lambda b, s: np.asarray(Image.fromarray((np.clip(b, 0, 1) * 255).astype(np.uint8)).resize((s, s), Image.LANCZOS), np.float32) / 255 if b.shape[0] != s else b
    store('Ground/' + name + '.jpg', size(a, side)); store('Ground/' + name + '_n.jpg', size(photo(source, 'nor'), small), 85)
    orm = photo(source, 'arm').copy()
    if rough: orm[..., 1] = np.clip(orm[..., 1] * rough, 0, 1)
    orm[..., 1] = np.maximum(orm[..., 1], dull)
    store('Ground/' + name + '_orm.jpg', size(orm, small), 80)

def plain(name, source, side=1024, tint=(1, 1, 1), grey=0.0):
    """A surface that is only its colour, dull all over: dust shines nowhere, and a road of it must not look wet."""
    a = photo(source) * np.asarray(tint, np.float32); mean = a.mean(2, keepdims=True); a = mean + (a - mean) * (1 - grey)
    store('Ground/' + name + '.jpg', np.asarray(Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).resize((side, side), Image.LANCZOS), np.float32) / 255 if a.shape[0] != side else a)

WIDE, LONG = 7.0, 14.0      # What the picture of the country road shows, in metres: all of its width, and so far along it.
def country_road():
    """A road of earth and stones, with the tracks of the wheels that go to and fro on it: four ruts, trodden smooth and
    paler; loose stones between them, weeds along the middle, and earth washed to both sides."""
    from scipy import ndimage
    w, h = 1024, 2048; per = w / WIDE; rng = np.random.default_rng(41); base = np.asarray(Image.fromarray((photo('gravel_road') * 255).astype(np.uint8)).resize((512, 512), Image.LANCZOS), np.float32) / 255; stones = np.tile(base, (4, 2, 1))
    noise = lambda sy, sx: (lambda a: a / a.std())(ndimage.gaussian_filter(rng.standard_normal((h, w)), (sy, sx), mode='wrap')); x = (np.arange(w) + 0.5) / per - WIDE / 2; wander = ndimage.gaussian_filter1d(rng.standard_normal((h, 2)), 170, axis=0, mode='wrap'); wander /= np.abs(wander).max(0)
    rut = np.zeros((h, w), np.float32)
    for lane in (0, 1):
        for wheel in (-0.7, 0.7): rut = np.maximum(rut, np.exp(-((x[None, :] - ((-1.75 if lane == 0 else 1.75) + wheel + 0.16 * wander[:, lane][:, None])) / 0.27) ** 2))
    worn = np.clip(rut * (0.85 + 0.18 * noise(60, 14)), 0, 1)[..., None]; mean = stones.mean(2, keepdims=True); dust = np.array((0.60, 0.51, 0.41)); soft = np.dstack([ndimage.gaussian_filter(stones[..., c], 3.2, mode='wrap') for c in range(3)])
    a = stones * np.array((1.12, 1.07, 0.96)); a = a.mean(2, keepdims=True) + (a - a.mean(2, keepdims=True)) * 0.55; smooth_ = dust * (0.72 + 0.62 * soft.mean(2, keepdims=True)); a = a * (1 - worn * 0.72) + smooth_ * worn * 0.72
    damp = np.clip(noise(46, 26) - 1.25, 0, 1)[..., None] * worn; a *= 1 - 0.34 * damp      # Where it holds the wet.
    a *= (0.93 + 0.05 * noise(90, 60))[..., None]; ridge = np.clip(np.abs(ndimage.sobel(rut, 1)) * 2.2, 0, 1)[..., None]; a *= 1 - 0.2 * ridge
    edge = np.clip((np.abs(x)[None, :] - 2.95 + 0.13 * noise(24, 10)) / 0.4, 0, 1)[..., None]; a = a * (1 - 0.6 * edge) + np.array((0.30, 0.25, 0.17)) * (0.6 + 0.9 * mean) * 0.6 * edge
    grass = np.asarray(Image.open(ASSETS / 'Textures' / 'Ground' / 'meadow.jpg').convert('RGB').resize((512, 512), Image.LANCZOS), np.float32) / 255; grass = np.tile(grass, (4, 2, 1)); weeds = np.clip((noise(20, 9) * 0.55 + noise(110, 40) * 0.6 - 0.75 - 3.2 * np.maximum(np.abs(x)[None, :] - 0.28, 0)) * 2.4, 0, 1)[..., None]; a = a * (1 - weeds) + grass * weeds
    store('Ground/road.jpg', a, 86)
    high = -0.045 * rut + 0.012 * (mean[..., 0] - mean.mean()) / mean.std() * (1 - 0.6 * worn[..., 0]) + 0.02 * weeds[..., 0]; store('Ground/road_n.jpg', np.asarray(Image.fromarray((np.clip(normal_map(high, 1 / per, 0.8), 0, 1) * 255).astype(np.uint8)).resize((512, 1024), Image.LANCZOS), np.float32) / 255, 85)

def rails_unused():
    """The ground between and beside the rails of the streetcar: setts, 2.6 m wide."""
    a = photo('cobblestone_floor_08') * np.array((0.62, 0.6, 0.58)); store('Ground/tracks.jpg', a)

def stripes(name, one, two, bands=8, side=1024):
    """The canvas of an awning, 1.6 m wide and as long as the awning is deep, top to hem: threads one sees from near, a
    seam where two breadths meet, dust that the rain has drawn down in streaks, and the sun's work on what lies highest."""
    from scipy import ndimage
    rng = np.random.default_rng(sum(map(ord, name))); y, x = np.mgrid[0:side, 0:side].astype(np.float32); noise = lambda sy, sx: (lambda d: d / d.std())(ndimage.gaussian_filter(rng.standard_normal((side, side)), (sy, sx), mode='wrap'))
    wander = 1.2 * noise(60, 8)[:, :1]; at = (x + wander) * bands / side; band = np.floor(at) % 2; edge = np.abs(at - np.round(at)) * side / bands
    a = np.where(band[..., None] == 0, np.asarray(one, np.float32), np.asarray(two, np.float32)); thread = 0.5 * np.sin(x * np.pi / 2) * np.sin(y * np.pi / 2) + 0.35 * noise(0.6, 5) + 0.35 * noise(5, 0.6)
    a = a * (1 + 0.055 * thread)[..., None]; seam = np.exp(-(edge / 2.2) ** 2) * (np.round(at) % 4 == 0); a = a * (1 - 0.3 * seam)[..., None]
    streaks = np.clip(noise(120, 5) * 0.5 + noise(200, 22) * 0.5 - 0.35, 0, 1.6) * (0.35 + 0.65 * y / side); a = a * (1 - 0.17 * streaks)[..., None] + np.array((0.30, 0.27, 0.22)) * (0.07 * streaks)[..., None]
    pale = (np.clip(1 - y / side, 0, 1) ** 2 * 0.16)[..., None]; a = a * (1 - pale) + (a.mean(2, keepdims=True) * 0.6 + 0.3) * pale
    a = a * (0.97 + 0.035 * noise(90, 70))[..., None]; store('Ground/' + name + '.jpg', np.clip(a, 0, 1), 88)

def make():
    surface('tracks', 'cobblestone_floor_08', tint=(0.5, 0.48, 0.46), grey=0.5); surface('asphalt', 'asphalt_02', tint=(0.62, 0.61, 0.6), grey=0.5); surface('setts', 'cobblestone_floor_08', tint=(0.7, 0.66, 0.62), grey=0.45); surface('cobbles', 'cobblestone_05', tint=(0.78, 0.74, 0.7), grey=0.3)
    surface('paving', 'concrete_pavement', tint=(0.95, 0.92, 0.9), grey=0.35); surface('slabs', 'concrete_pavement_02', tint=(0.9, 0.88, 0.86), grey=0.3); surface('yard', 'concrete_floor_worn_001', tint=(0.74, 0.7, 0.65), small=256)
    surface('grass', 'sparse_grass', tint=(1.0, 1.28, 0.75), grey=0.1, dull=0.96); surface('meadow', 'leafy_grass', tint=(0.5, 0.66, 0.22), grey=0.0, dull=0.96); surface('gravel', 'gravel_road', tint=(0.95, 0.92, 0.88), grey=0.3, dull=0.94); surface('forest', 'forrest_ground_01', tint=(0.46, 0.45, 0.27), dull=0.96); surface('mud', 'brown_mud_leaves_01', tint=(0.75, 0.72, 0.65)); plain('dirt', 'gravel_road', tint=(1.16, 1.1, 0.98), grey=0.5); surface('wheat', 'leafy_grass', tint=(1.3, 1.08, 0.3), grey=0.3, dull=0.96); surface('plough', 'aerial_mud_1', tint=(0.78, 0.62, 0.5), grey=0.1); surface('rock', 'rock_face', tint=(0.8, 0.82, 0.84), grey=0.65)
    country_road()
    surface('roof', 'grey_roof_01', tint=(0.55, 0.52, 0.5), small=256); surface('slate', 'grey_roof_tiles_02', tint=(0.5, 0.52, 0.56)); surface('tar', 'concrete_floor_worn_001', 512, (0.55, 0.53, 0.52), small=256)
    surface('brick', 'red_brick_03', tint=(0.82, 0.68, 0.64), grey=0.3); surface('brick2', 'brick_wall_006', tint=(0.5, 0.42, 0.38), grey=0.3); surface('stone', 'large_sandstone_blocks_01', tint=(1.05, 1.02, 0.96), grey=0.4); surface('limestone', 'white_sandstone_blocks_02', 512, (0.85, 0.82, 0.76), 0.3, 256); surface('concrete', 'concrete_wall_006', tint=(1.25, 1.25, 1.25), grey=0.5)
    surface('plaster', 'plastered_wall_02', 512, (0.85, 0.82, 0.74), small=256); surface('planks', 'wood_planks_dirt', tint=(0.8, 0.78, 0.76), grey=0.35); surface('floor', 'wood_floor_worn', tint=(0.62, 0.56, 0.5)); surface('panel', 'dark_wooden_planks', tint=(0.9, 0.72, 0.58)); surface('oak', 'oak_veneer_01', 512, (0.55, 0.44, 0.34), small=256)
    surface('steel', 'green_metal_rust', 1024, (0.62, 0.72, 0.72), 0.45); surface('rust', 'rusty_metal_02', 512, (0.5, 0.45, 0.42), 0.35, 256); surface('iron', 'corrugated_iron_02', 1024, (0.9, 0.88, 0.86)); surface('leather', 'brown_leather', 512, (0.7, 0.6, 0.55), small=256); surface('velvet', 'velour_velvet', 512, (0.42, 0.3, 0.3), 0.1, 256); surface('tiles', 'marble_tiles', 512, small=256)
    stripes('awning1', (0.5, 0.12, 0.1), (0.78, 0.74, 0.64)); stripes('awning2', (0.12, 0.28, 0.2), (0.78, 0.74, 0.64)); stripes('awning3', (0.36, 0.3, 0.22), (0.36, 0.3, 0.22))
