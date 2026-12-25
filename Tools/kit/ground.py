"""What lies on the ground, and other surfaces that go on for ever: taken from photographs, made fit for each other."""
import numpy as np
from PIL import Image
from .pictures import photo, smooth, store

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

def rails_unused():
    """The ground between and beside the rails of the streetcar: setts, 2.6 m wide."""
    a = photo('cobblestone_floor_08') * np.array((0.62, 0.6, 0.58)); store('Ground/tracks.jpg', a)

def stripes(name, one, two, bands=8):
    x = (np.arange(256) * bands // 256) % 2; a = np.where(x[None, :, None] == 0, np.asarray(one), np.asarray(two)) * np.ones((256, 1, 1))
    rng = np.random.default_rng(5); d = smooth(rng.standard_normal((256, 256)), (14, 4)); a = a * (0.92 + 0.09 * d / d.std())[..., None]
    store('Ground/' + name + '.jpg', a)

def make():
    surface('tracks', 'cobblestone_floor_08', tint=(0.5, 0.48, 0.46), grey=0.5); surface('asphalt', 'asphalt_02', tint=(0.62, 0.61, 0.6), grey=0.5); surface('setts', 'cobblestone_floor_08', tint=(0.7, 0.66, 0.62), grey=0.45); surface('cobbles', 'cobblestone_05', tint=(0.78, 0.74, 0.7), grey=0.3)
    surface('paving', 'concrete_pavement', tint=(0.95, 0.92, 0.9), grey=0.35); surface('slabs', 'concrete_pavement_02', tint=(0.9, 0.88, 0.86), grey=0.3); surface('yard', 'concrete_floor_worn_001', tint=(1.1, 1.05, 1.0), small=256)
    surface('grass', 'sparse_grass', tint=(1.25, 1.35, 0.95), grey=0.15); surface('meadow', 'leafy_grass', tint=(0.72, 0.8, 0.55), grey=0.05); surface('gravel', 'gravel_road', tint=(0.95, 0.92, 0.88), grey=0.3, dull=0.94); surface('forest', 'forrest_ground_01', tint=(0.62, 0.62, 0.5)); surface('mud', 'brown_mud_leaves_01', tint=(0.75, 0.72, 0.65)); plain('dirt', 'gravel_road', tint=(1.3, 1.14, 0.9), grey=0.15); surface('wheat', 'leafy_grass', tint=(1.55, 1.25, 0.5), grey=0.4); surface('plough', 'aerial_mud_1', tint=(0.78, 0.62, 0.5), grey=0.1); surface('rock', 'rock_face', tint=(0.8, 0.82, 0.84), grey=0.65)
    surface('roof', 'grey_roof_01', tint=(0.55, 0.52, 0.5), small=256); surface('slate', 'grey_roof_tiles_02', tint=(0.5, 0.52, 0.56)); surface('tar', 'concrete_floor_worn_001', 512, (0.55, 0.53, 0.52), small=256)
    surface('brick', 'red_brick_03', tint=(0.82, 0.68, 0.64), grey=0.3); surface('brick2', 'brick_wall_006', tint=(0.5, 0.42, 0.38), grey=0.3); surface('stone', 'large_sandstone_blocks_01', tint=(1.05, 1.02, 0.96), grey=0.4); surface('limestone', 'white_sandstone_blocks_02', 512, (0.85, 0.82, 0.76), 0.3, 256); surface('concrete', 'concrete_wall_006', tint=(1.25, 1.25, 1.25), grey=0.5)
    surface('plaster', 'plastered_wall_02', 512, (0.85, 0.82, 0.74), small=256); surface('planks', 'wood_planks_dirt', tint=(0.8, 0.78, 0.76), grey=0.35); surface('floor', 'wood_floor_worn', tint=(0.62, 0.56, 0.5)); surface('panel', 'dark_wooden_planks', tint=(0.9, 0.72, 0.58)); surface('oak', 'oak_veneer_01', 512, (0.55, 0.44, 0.34), small=256)
    surface('steel', 'green_metal_rust', 1024, (0.62, 0.72, 0.72), 0.45); surface('rust', 'rusty_metal_02', 512, (0.5, 0.45, 0.42), 0.35, 256); surface('iron', 'corrugated_iron_02', 1024, (0.9, 0.88, 0.86)); surface('leather', 'brown_leather', 512, (0.7, 0.6, 0.55), small=256); surface('velvet', 'velour_velvet', 512, (0.42, 0.3, 0.3), 0.1, 256); surface('tiles', 'marble_tiles', 512, small=256)
    stripes('awning1', (0.5, 0.12, 0.1), (0.78, 0.74, 0.64)); stripes('awning2', (0.12, 0.28, 0.2), (0.78, 0.74, 0.64)); stripes('awning3', (0.36, 0.3, 0.22), (0.36, 0.3, 0.22))
