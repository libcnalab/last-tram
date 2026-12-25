"""Makes the people of Port Merrow with MPFB from the MakeHuman base mesh and its CC0 clothes, each as a .glb on the
31 joints of the CMU skeleton, with a far model beside it. Their pictures go to Assets/Textures/People.

    BLENDER_USER_EXTENSIONS=~/deps/blender-rust-and-rye/extensions blender -b --python-use-system-env --python Tools/blender/people.py -- [names...]
"""
import hashlib, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh
import numpy as np
from mathutils import Vector
import common
from common import log
from cast import PEOPLE

OUT = os.path.join(common.GAME, 'Assets', 'Models', 'People'); PICTURES = os.path.join(common.GAME, 'Assets', 'Textures', 'People')

def beside(source, kind):
    """@return Another picture of the same clothes that lies beside the first, as `kind` says: its relief, or its shadows. None where there is none."""
    found = source.replace('diffuse', kind); return found if found != source and os.path.exists(found) else None

def shadows(source, side):
    """@return How much light reaches each point of the clothes: what lies deep in a fold gets less."""
    from PIL import Image
    found = beside(source, 'ao')
    if found is None: return 1.0
    light = np.asarray(Image.open(found).convert('L').resize((side, side), Image.LANCZOS), np.float32) / 255
    return (0.25 + 0.75 * np.clip(light / max(np.percentile(light, 90), 1e-3), 0, 1))[..., None]

def relief(source, side=512):
    """Saves the seams, the lapels and the folds of clothes as a normal map, once for all who wear them. Where the pack has none it
    is taken from the picture, in which they are painted. @return Its file's name."""
    from PIL import Image, ImageFilter       # Blender's Python has no scipy.
    name = os.path.splitext(os.path.basename(source))[0].replace('_diffuse', '') + '_n.jpg'; path = os.path.join(PICTURES, name)
    if not os.path.exists(path):
        found = beside(source, 'normal')
        if found: n = np.asarray(Image.open(found).convert('RGB').resize((side, side), Image.LANCZOS), np.float32) / 255
        else:
            image = Image.open(source).convert('L').resize((side, side), Image.LANCZOS); soft = lambda r: np.asarray(image.filter(ImageFilter.GaussianBlur(r)), np.float32) / 255
            high = soft(0.8) - soft(14); high = high / max(high.std(), 1e-3) * 0.45
            n = np.dstack([(np.roll(high, 1, 1) - np.roll(high, -1, 1)) / 2, (np.roll(high, -1, 0) - np.roll(high, 1, 0)) / 2, np.ones_like(high)]); n = n / np.linalg.norm(n, axis=2, keepdims=True) * 0.5 + 0.5
        Image.fromarray((np.clip(n, 0, 1) * 255 + 0.5).astype(np.uint8)).save(path, quality=90, subsampling=0)
    common.sidecar(path, 'Texture2D', 'CNA.TextureImporter', {'wrapMode': 'Clamp', 'filterMode': 'Linear', 'generateMipmaps': True})
    return name

def blouse(source, wear):
    """The skirt and the blouse of the pack, whose blouse has red stripes on black, in the cloth of `wear`: the colour of the skirt, that of
    the blouse, and its pattern: 'plain', 'stripes', 'dots' or 'checks'. @return Its file's name."""
    from PIL import Image, ImageFilter
    skirt, cloth, pattern = wear; name = 'blouse_' + hashlib.sha1(repr(wear).encode()).hexdigest()[:6] + '.jpg'; path = os.path.join(PICTURES, name); side = 1024
    if not os.path.exists(path):
        a = np.asarray(Image.open(source).convert('RGB').resize((side, side), Image.LANCZOS), np.float32) / 255; light = a.mean(2); y, x = np.mgrid[0:side, 0:side] / side
        lower = (y < 0.518) & (x < 0.785);      # The skirt keeps above this line: see `skirt`. Below it a sleeve begins.
        weave = 1.0 + 0.05 * np.random.default_rng(7).standard_normal((side, side)); cloth, skirt = np.array(cloth, np.float32), np.array(skirt, np.float32)
        button = Image.fromarray(((a.min(2) > 0.42) & (a.max(2) - a.min(2) < 0.3)).astype(np.uint8) * 255).filter(ImageFilter.MinFilter(5)).filter(ImageFilter.MaxFilter(7)); button = np.asarray(button) > 127; print_ = np.zeros((side, side), np.float32)
        if pattern == 'stripes': print_ = np.clip((a[..., 0] - 0.12) / 0.5, 0, 1) * 0.55
        elif pattern == 'dots': u, v = (x * 46) % 1 - 0.5, (y * 46 + np.floor(x * 46) % 2 * 0.5) % 1 - 0.5; print_ = np.clip((0.2 - np.hypot(u, v)) * 12, 0, 1) * 0.9
        elif pattern == 'checks': print_ = ((x * 40 % 1 < 0.42).astype(np.float32) + (y * 40 % 1 < 0.42)) * 0.24
        other = np.array((0.93, 0.9, 0.84), np.float32) if cloth.mean() < 0.55 else cloth * 0.4; out = cloth + (other - cloth) * print_[..., None]
        out[button] = (0.9, 0.88, 0.82); out[lower] = skirt * (light[lower] / light[lower].mean())[:, None]; shade = shadows(source, side); shade[lower] = np.maximum(shade[lower], 0.82); out = out * weave[..., None] * shade      # The skirt is black where the blouse lay on it.
        Image.fromarray((np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8)).resize((512, 512), Image.LANCZOS).save(path, quality=90, subsampling=0)
    common.sidecar(path, 'Texture2D', 'CNA.TextureImporter', {'wrapMode': 'Clamp', 'filterMode': 'Linear', 'generateMipmaps': True})
    return name

def picture(source, tint, limit, dyed=False):
    """Saves a tinted, smaller copy of a picture below Assets/Textures/People, once.

    @param dyed Whether the tint is the colour it shall have, and not what its own is multiplied by: the hair of the pack
    is nearly black, and stayed so on an old man and on a fair girl alike. @return Its file's name and whether it has holes."""
    from PIL import Image
    image = Image.open(source); image = image.convert('RGBA'); a = np.asarray(image, np.float32) / 255
    holes = bool((a[..., 3] < 0.95).mean() > 0.002)
    name = os.path.splitext(os.path.basename(source))[0] + ('' if tint is None else '_' + hashlib.sha1((repr(tint) + ('dyed' if dyed else 'cloth' if 'casualsuit' in source else 'folds' if beside(source, 'ao') else '')).encode()).hexdigest()[:6]) + ('.png' if holes else '.jpg')
    path = os.path.join(PICTURES, name)
    if not os.path.exists(path):
        if 'casualsuit' in source:
            # The trousers of these are jeans, bleached at the knees: made into plain cloth.
            light = a[..., :3].mean(2); jeans = np.clip((a[..., 2] - a[..., 0] - 0.02) * 14, 0, 1)[..., None]; even = 0.75 + 0.25 * np.clip(light / max(light[jeans[..., 0] > 0.5].mean() if (jeans > 0.5).any() else 1.0, 1e-3), 0, 2)
            a[..., :3] = a[..., :3] * (1 - jeans) + jeans * even[..., None] * np.array((0.27, 0.235, 0.2), np.float32) / np.maximum(np.asarray(tint or (1, 1, 1), np.float32), 0.6)
        if dyed:
            light = a[..., :3].mean(2); light = np.clip(light / max(light[a[..., 3] > 0.5].mean(), 1e-3), 0, 2.2) ** 0.8; a[..., :3] = light[..., None] * np.asarray(tint, np.float32)
        elif tint is not None: a[..., :3] *= np.asarray(tint, np.float32)
        if beside(source, 'ao'): a[..., :3] *= shadows(source, image.width)
        side = min(limit, image.width); out = Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8))
        if out.width > side: out = out.resize((side, side * image.height // image.width), Image.LANCZOS)
        os.makedirs(PICTURES, exist_ok=True)
        if holes: out.save(path, optimize=True)
        else: out.convert('RGB').save(path, quality=88)
    common.sidecar(path, 'Texture2D', 'CNA.TextureImporter', {'wrapMode': 'Clamp', 'filterMode': 'Linear', 'generateMipmaps': True})
    return name, holes

def brim(hat):
    """The brim of a hat lies in a plane, tilted when the hat is cocked. @return The points of the hat, and a, b and c of z = ax + by + c."""
    points = np.array([hat.matrix_world @ v.co for v in hat.data.vertices]); low = points[points[:, 2] < np.percentile(points[:, 2], 20)]
    return points, np.linalg.lstsq(np.c_[low[:, 0], low[:, 1], np.ones(len(low))], low[:, 2], rcond=None)[0]

def felt(source, tint, hat):
    """The picture of a hat: that of the pack is of a checked cloth, and has no ribbon. This one is of felt, with a ribbon
    round the crown, which is painted where the points of the hat lie just above its brim. @return The file's name."""
    from PIL import Image, ImageFilter
    name = f"{hat.name.split('.')[-1]}_{hashlib.sha1((repr(tint) + 'felt 1').encode()).hexdigest()[:8]}.jpg"; path = os.path.join(PICTURES, name); n = 512
    if not os.path.exists(path):
        points, (a, b, c) = brim(hat); high = points[:, 2] - (a * points[:, 0] + b * points[:, 1] + c)
        crown = points[(high > 0.03) & (high < 0.055)]; middle = (crown.max(0) + crown.min(0)) / 2; half = (crown.max(0) - crown.min(0)) / 2 * 1.13
        uv = hat.data.uv_layers.active.data; ribbon = np.zeros((n, n), np.float32); hat.data.calc_loop_triangles()
        for tri in hat.data.loop_triangles:
            at = np.array([(uv[l].uv[0] * n - 0.5, (1 - uv[l].uv[1]) * n - 0.5) for l in tri.loops]); p = points[list(tri.vertices)]
            (x0, y0), (x1, y1) = np.floor(at.min(0) - 1).astype(int).clip(0, n - 1), np.ceil(at.max(0) + 1).astype(int).clip(0, n - 1); y, x = np.mgrid[y0:y1 + 1, x0:x1 + 1]
            m = np.array([[*at[0], 1], [*at[1], 1], [*at[2], 1]]).T
            if abs(np.linalg.det(m)) < 1e-9: continue
            w = np.linalg.solve(m, np.stack([x.ravel(), y.ravel(), np.ones(x.size)])); q = w.T @ p; h = q[:, 2] - (a * q[:, 0] + b * q[:, 1] + c)
            on = (w > -0.06).all(0) & (((q[:, :2] - middle[:2]) / half[:2]) ** 2).sum(1).__lt__(1); band = np.clip((h - RIBBON[0]) / 0.0015, 0, 1) * np.clip((RIBBON[1] - h) / 0.0015, 0, 1)
            into = ribbon[y0:y1 + 1, x0:x1 + 1]; np.maximum(into, (band * on).reshape(x.shape), out=into)
        cloth = Image.open(source).convert('RGB').resize((n, n), Image.LANCZOS); soft = np.asarray(cloth.filter(ImageFilter.GaussianBlur(7)), np.float32) / 255; fine = np.asarray(cloth, np.float32) / 255
        light = (soft * 0.88 + fine * 0.12).mean(2, keepdims=True); grain = np.random.default_rng(7).normal(0, 0.012, (n, n, 1))
        a_ = (light + grain) * np.asarray(tint, np.float32); silk = (0.36 + 0.05 * np.sin(np.arange(n) * 1.9)[None, :, None]) * light * np.asarray(tint, np.float32) + 0.012
        a_ = a_ * (1 - ribbon[..., None]) + silk * ribbon[..., None]
        os.makedirs(PICTURES, exist_ok=True); Image.fromarray((np.clip(a_, 0, 1) * 255 + 0.5).astype(np.uint8)).save(path, quality=90)
        log(name, 'has a ribbon on', round(float(ribbon.mean()) * 100, 1), 'per cent; the crown is', round(float(high.max()), 3), 'high')
    common.sidecar(path, 'Texture2D', 'CNA.TextureImporter', {'wrapMode': 'Clamp', 'filterMode': 'Linear', 'generateMipmaps': True})
    return name
RIBBON = 0.008, 0.04      # From where to where above the brim, in metres.

# The colour of an iris, which multiplies a grey one: those of the pack are as bright as marbles.
EYES = {'dark': (0.3, 0.19, 0.12), 'brown': (0.52, 0.34, 0.2), 'hazel': (0.68, 0.56, 0.34), 'green': (0.56, 0.68, 0.5), 'blue': (0.5, 0.68, 0.88), 'grey': (0.78, 0.84, 0.88)}
def eyes(source, colour):
    """@param source The brown eyes of the pack, beside which the grey ones lie. @return The file's name of eyes of that colour."""
    from PIL import Image, ImageFilter
    name = f'eyes_{colour}.jpg'; path = os.path.join(PICTURES, name)
    if not os.path.exists(path):
        # Where the two pictures differ is the iris, and nothing else.
        load = lambda file: np.asarray(Image.open(os.path.join(os.path.dirname(source), file)).convert('RGB').resize((512, 512), Image.LANCZOS), np.float32) / 255
        brown, grey = load('brown_eye.png'), load('grey_eye.png'); differs = Image.fromarray(((np.abs(brown - grey).max(2) > 0.07) * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.MinFilter(5)).filter(ImageFilter.GaussianBlur(1.5))
        iris = np.asarray(differs, np.float32)[..., None] / 255; out = grey * (1 - iris) * np.array((1.16, 1.13, 1.1), np.float32) + grey * iris * np.array(EYES[colour], np.float32)
        Image.fromarray((np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8)).save(path, quality=92)
    common.sidecar(path, 'Texture2D', 'CNA.TextureImporter', {'wrapMode': 'Clamp', 'filterMode': 'Linear', 'generateMipmaps': True})
    return name

def source_of(material):
    for node in material.node_tree.nodes:
        if node.type == 'BSDF_PRINCIPLED':
            link = node.inputs['Base Color'].links
            if link and link[0].from_node.type == 'TEX_IMAGE' and link[0].from_node.image: return bpy.path.abspath(link[0].from_node.image.filepath)
    return None

def plain(name, colour, rough):
    """A material without a picture."""
    material = bpy.data.materials.new(name); material.use_nodes = True; inputs = material.node_tree.nodes['Principled BSDF'].inputs
    inputs['Base Color'].default_value = (*colour, 1); inputs['Roughness'].default_value = rough; return material

def hung(rig, name, mesh, materials):
    """@return A mesh as a thing on somebody's head."""
    obj = bpy.data.objects.new(rig.name + '.' + name, mesh); bpy.context.scene.collection.objects.link(obj)
    for material in materials: mesh.materials.append(material)
    for f in mesh.polygons: f.use_smooth = True
    group = obj.vertex_groups.new(name='Head'); group.add(range(len(mesh.vertices)), 1.0, 'REPLACE')
    obj.parent = rig; modifier = obj.modifiers.new('Armature', 'ARMATURE'); modifier.object = rig
    return obj

# Of each hat the pack does not have: rings from the brim to the top, as height, radius, how far forward, and which of its
# colours goes on from there; and the peak: from where to where, how wide, and how far it droops.
HATS = {
    'policecap': dict(sits=0.03, room=0.007, rings=[(0.0, 1.0, 0.0, 1), (0.012, 1.01, 0.0, 1), (0.034, 1.02, 0.0, 0), (0.04, 1.06, -0.002, 0), (0.056, 1.25, -0.01, 0), (0.066, 1.3, -0.013, 0), (0.074, 1.27, -0.014, 0), (0.081, 1.0, -0.011, 0), (0.084, 0.53, -0.008, 0), (0.085, 0.0, -0.006, 0)], peak=(1.13, 1.87, 0.056, 0.5, 2)),
    'flatcap': dict(sits=0.03, room=0.007, slope=0.2, rings=[(0.0, 1.0, 0.0, 0), (0.01, 1.05, -0.004, 0), (0.02, 1.2, -0.014, 0), (0.03, 1.27, -0.02, 0), (0.04, 1.2, -0.018, 0), (0.049, 0.98, -0.012, 0), (0.055, 0.62, -0.004, 0), (0.057, 0.25, 0.0, 0), (0.057, 0.0, 0.0, 0)], peak=(1.15, 1.85, 0.05, 0.4, 0)),
    # Of starched linen, folded up before and set back on the hair.
    'nursecap': dict(sits=0.062, room=0.012, slope=0.35, rings=[(0.0, 1.0, 0.004, 0), (0.002, 1.035, 0.003, 0), (0.03, 1.09, 0.004, 0), (0.032, 1.05, 0.005, 0), (0.026, 0.98, 0.008, 0), (0.044, 0.9, 0.012, 0), (0.054, 0.62, 0.016, 0), (0.056, 0.25, 0.018, 0), (0.057, 0.0, 0.018, 0)]),
    # Down to the brows, over the ears and to the nape; its brim hardly stands out.
    'cloche': dict(sits=0.023, room=0.012, rings=[(-0.024, 1.115, 0.0, 0), (-0.016, 1.085, 0.0, 0), (-0.006, 1.055, 0.0, 0), (0.004, 1.03, 0.0, 1), (0.022, 1.02, 0.0, 0), (0.045, 0.985, 0.001, 0), (0.064, 0.92, 0.003, 0), (0.08, 0.79, 0.006, 0), (0.09, 0.62, 0.008, 0), (0.096, 0.4, 0.009, 0), (0.099, 0.18, 0.009, 0), (0.1, 0.0, 0.009, 0)], tilt=0.34),
}
def cap(body, rig, kind, colour, hair=None):
    """A hat the pack does not have: a policeman's cap, a flat cap, or the bell that women wore. Hair does not come through it."""
    # The skull it sits on: how wide and how deep it is a finger above the eyes, and how high.
    at = finished(body); eye = joint(body, at, 'joint-l-eye'); above = np.array([at[k] for k in range(13380) if at[k].z > eye.z + 0.028]); deep = (above[:, 1].max() - above[:, 1].min()) / 2
    hat = HATS[kind]; top = hat['rings'][-1][0]; centre = Vector((0, (above[:, 1].max() + above[:, 1].min()) / 2, eye.z + hat['sits'])); n = 28; bm = bmesh.new(); rings = []
    wide, deep = above[:, 0].max() + hat['room'], deep + hat['room']; tall = max((above[:, 2].max() + 0.012 - centre.z) / top, 0.9)
    # A bell sits low on the neck and high over the brow; its top is level.
    lean = lambda y, h: -hat.get('tilt', 0.0) * (y + 0.06) * (1 - max(h, 0.0) / (top * tall))
    for h, r, forward, _ in hat['rings']:
        h *= tall
        turn = np.linspace(0, 2 * np.pi, n, endpoint=False) if r > 0 else [0.0]; ring = []
        for t in turn: x, y = r * wide * np.cos(t), r * deep * np.sin(t) + forward; ring.append(bm.verts.new(centre + Vector((x, y, h + lean(y, h) + hat.get('slope', 0.0) * y * max(h, 0.0) / (top * tall)))))
        rings.append(ring)
    for (_, _, _, which), low, high in zip(hat['rings'], rings, rings[1:]):
        for k in range(n):
            face = bm.faces.new((low[k], low[(k + 1) % n], high[0]) if len(high) == 1 else (low[k], low[(k + 1) % n], high[(k + 1) % n], high[k])); face.material_index = which
    if 'peak' in hat:
        first, last, long_, droop, which = hat['peak']; base = hat['rings'][0][1]; rows = []
        for t in np.linspace(first * np.pi, last * np.pi, 17):
            out = long_ * np.sin((t / np.pi - first) / (last - first) * np.pi) ** 0.55; row = []
            for part in (0.0, 0.5, 1.0): r = out * part; row.append(bm.verts.new(centre + Vector(((base * wide + r * 0.85) * np.cos(t), (base * deep + r) * np.sin(t), 0.003 - r * droop * (0.6 + 0.4 * part)))))
            rows.append(row)
        for one, two in zip(rows, rows[1:]):
            for k in (0, 1): bm.faces.new((one[k], one[k + 1], two[k + 1], two[k])).material_index = which
    if kind == 'policecap':
        # The badge above the peak.
        shield = [(-0.013, 0.05), (0.0, 0.0535), (0.013, 0.05), (0.0125, 0.034), (0.0, 0.022), (-0.0125, 0.034)]; heights, radii, forwards = zip(*[(h, r, f) for h, r, f, _ in hat['rings'][:-1]])
        before = lambda z, off: -np.interp(z, heights, radii) * deep + np.interp(z, heights, forwards) - off
        edge = [bm.verts.new(centre + Vector((x, before(z, 0.0015), z * tall))) for x, z in shield]; middle = bm.verts.new(centre + Vector((0, before(0.039, 0.006), 0.039 * tall)))
        for k in range(6): bm.faces.new((edge[k], edge[(k + 1) % 6], middle)).material_index = 3
    if kind == 'cloche':
        # A flower of ribbon at the side.
        for turn in range(5):
            a = turn * 2 * np.pi / 5; at = centre + Vector((1.1 * wide, 0.0, 0.014 * tall + lean(0.0, 0.014))); wing = [at + Vector((0.002, 0, 0))] + [at + Vector((0.006, 0.02 * np.cos(a + d), 0.02 * np.sin(a + d))) for d in (-0.6, 0.0, 0.6)]
            bm.faces.new([bm.verts.new(q) for q in wing]).material_index = 1
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); mesh = bpy.data.meshes.new(kind); bm.to_mesh(mesh); bm.free()
    if hair is not None:
        bm = bmesh.new(); bm.from_mesh(hair.data); world = hair.matrix_world; brim = hat['rings'][0][0] + (0.004 if kind == 'cloche' else 0.012); gone = []
        for v in bm.verts:
            q = world @ v.co - centre
            if q.z > brim + lean(q.y, 0.0) or fringe(q + centre, eye): gone.append(v)
        bmesh.ops.delete(bm, geom=gone, context='VERTS'); bm.to_mesh(hair.data); bm.free(); hair.data.update(); log(kind, 'covers', len(gone), 'points of', hair.name)
    dark = tuple(v * 0.45 for v in colour); names = [rig.name + '.' + kind + part for part in ('', 'Band', 'Peak', 'Badge')]
    looks = [plain(names[0], colour, 0.9), plain(names[1], dark, 0.7)] + ([plain(names[2], (0.012, 0.012, 0.014), 0.25), plain(names[3], (0.62, 0.6, 0.52), 0.3)] if kind == 'policecap' else [])
    return hung(rig, kind, mesh, looks)

def dressed_hair(person, body, rig, meshes):
    """Hair as it was worn: the pack knows long hair and a pony tail, and nobody went about in either.

    Long hair is cut below the jaw, turned under and laid in waves; of the pony tail only the front stays, combed back,
    with a knot at the nape instead of the tail."""
    style = person.get('style'); hair = next((m for m in meshes if any(k in m.name for k in ('long0', 'ponytail0'))), None)
    if style is None or hair is None: return None
    at = finished(body); mouth = joint(body, at, 'joint-mouth'); eye = joint(body, at, 'joint-l-eye'); world = hair.matrix_world; back = world.inverted(); bm = bmesh.new(); bm.from_mesh(hair.data)
    if style == 'waved':
        cut = mouth.z - 0.034; crown = max((world @ v.co).z for v in bm.verts); everything = lambda: bm.verts[:] + bm.edges[:] + bm.faces[:]; normal = (back.to_3x3() @ Vector((0, 0, 1))).normalized()
        bmesh.ops.bisect_plane(bm, geom=everything(), plane_co=back @ Vector((0, 0, cut)), plane_no=normal, clear_inner=True)
        for z in np.arange(cut + 0.009, crown - 0.03, 0.009): bmesh.ops.bisect_plane(bm, geom=everything(), plane_co=back @ Vector((0, 0, z)), plane_no=normal)
        for v in bm.verts:
            q = world @ v.co; axis = Vector((0, -0.01, q.z)); out = q - axis; down = min(max((crown - 0.035 - q.z) / 0.05, 0.0), 1.0); ends = min(max((cut + 0.03 - q.z) / 0.03, 0.0), 1.0); far = max(out.length, 1e-4)
            # Close to the head, in waves two fingers wide, and the ends turned under.
            keep = 1.0 - 0.1 * down; wave = 0.0042 * down * np.sin(2 * np.pi * (q.z - cut) / 0.034 + 1.5 * np.arctan2(out.y, abs(out.x) + 1e-3)); far = far * keep + wave - 0.022 * ends ** 2 * (1 if q.y > eye.y + 0.02 else 0.3)
            v.co = back @ (axis + out.normalized() * far)
        bm.to_mesh(hair.data); bm.free(); hair.data.update(); return None
    # The tail is what hangs below the nape.
    bm.verts.ensure_lookup_table(); seen = set(); gone = []; tie = None
    for v in bm.verts:
        if v in seen: continue
        part, todo = [], [v]; seen.add(v)
        while todo:
            one = todo.pop(); part.append(one)
            for e in one.link_edges:
                other = e.other_vert(one)
                if other not in seen: seen.add(other); todo.append(other)
        places = [world @ q.co for q in part]
        if min(q.z for q in places) < mouth.z - 0.075 and np.mean([q.y for q in places]) > 0.04:
            gone += part; high = max(places, key=lambda q: q.z); tie = high if tie is None or high.z > tie.z else tie
    bmesh.ops.delete(bm, geom=gone, context='VERTS'); bm.to_mesh(hair.data); bm.free(); hair.data.update()
    rest = [world @ v.co for v in hair.data.vertices]; nape = eye.z - 0.078 if person.get('caps') else mouth.z + 0.03; behind = max(q.y for q in rest if abs(q.z - nape) < 0.02 and abs(q.x) < 0.03)
    knot = bmesh.new(); bmesh.ops.create_uvsphere(knot, u_segments=20, v_segments=12, radius=1.0)
    for v in knot.verts:
        # A rope of hair wound upon itself: furrows that run round it aslant.
        q = v.co.copy(); round_ = np.arctan2(q.z, q.x); out = np.hypot(q.x, q.z); furrow = 1.0 + 0.055 * np.cos(3 * round_ + 9.0 * out)
        v.co = Vector((q.x * 0.043 * furrow, q.y * 0.03 * furrow + behind + 0.012, q.z * 0.036 * furrow + nape))
    mesh = bpy.data.meshes.new('knot'); knot.to_mesh(mesh); knot.free(); tint = person.get('hairTint', (0.3, 0.22, 0.16)); linear = tuple(v ** 2.2 for v in tint)
    return hung(rig, 'knot', mesh, [plain(rig.name + '.knot', linear, 0.6)])

def reduce(obj, ratio, keep=False):
    """@param keep Whether what moves of a face is left as fine as it is: lips made of a few triangles tear when they part."""
    bpy.context.view_layer.objects.active = obj; bpy.ops.object.select_all(action='DESELECT'); obj.select_set(True)
    if obj.data.shape_keys: bpy.ops.object.shape_key_remove(all=True, apply_mix=True)
    for modifier in [m for m in obj.modifiers if m.type == 'MASK']: bpy.ops.object.modifier_apply(modifier=modifier.name)
    if ratio < 1.0 and len(obj.data.polygons) > 60:
        modifier = obj.modifiers.new('fewer', 'DECIMATE'); modifier.ratio = ratio
        if keep and obj.vertex_groups.get('Keep'): modifier.vertex_group = 'Keep'; modifier.invert_vertex_group = True; modifier.vertex_group_factor = 40.0
        while obj.modifiers.find(modifier.name) > 0: bpy.ops.object.modifier_move_up(modifier=modifier.name)
        bpy.ops.object.modifier_apply(modifier=modifier.name)
    # MakeHuman's own groups, of the left and the right half and what lies in the middle, are no joints. A point may
    # follow four, and where such a group counted among them a joint was left out: the lips had a notch in the middle.
    rig = obj.parent if obj.parent is not None and obj.parent.type == 'ARMATURE' else next((m.object for m in obj.modifiers if m.type == 'ARMATURE'), None)
    if rig is not None:
        for g in [g for g in obj.vertex_groups if g.name not in rig.data.bones]: obj.vertex_groups.remove(g)
    if obj.vertex_groups:
        bpy.ops.object.vertex_group_limit_total(group_select_mode='ALL', limit=4); bpy.ops.object.vertex_group_normalize_all(group_select_mode='ALL', lock_active=False)
    for p in obj.data.polygons: p.use_smooth = True

def export(person, rig, meshes, name, looks):
    bpy.ops.object.select_all(action='DESELECT'); rig.select_set(True)
    for m in meshes: m.select_set(True)
    bpy.context.view_layer.objects.active = rig
    path = os.path.join(OUT, name + '.glb'); raw = os.path.join('/dev/shm', 'rr-' + name + '.glb')
    bpy.ops.export_scene.gltf(filepath=raw, export_format='GLB', use_selection=True, export_yup=True, export_skins=True, export_animations=False, export_image_format='NONE', export_materials='EXPORT',
                              export_morph=False, export_tangents=False, export_all_influences=False, export_def_bones=False, export_apply=False)
    doc, blob = common.read_glb(raw); os.remove(raw); images = []
    for material in doc.get('materials', []):
        look = looks.get(material['name'])
        if look is None: continue
        pbr = material.setdefault('pbrMetallicRoughness', {}); pbr['metallicFactor'] = 0.0; pbr['roughnessFactor'] = look['rough']; pbr.pop('baseColorFactor', None)
        if look.get('picture'):
            uri = '../../Textures/People/' + look['picture']
            if uri not in images: images.append(uri)
            pbr['baseColorTexture'] = {'index': images.index(uri)}
            if look.get('folds') and not name.endswith('Far'):
                uri = '../../Textures/People/' + look['folds']
                if uri not in images: images.append(uri)
                material['normalTexture'] = {'index': images.index(uri)}
        else: pbr['baseColorFactor'] = [*look['colour'], 1.0]; material['doubleSided'] = True
        if look.get('soft'): material['alphaMode'] = 'BLEND'; material['doubleSided'] = True      # Hair one by one, which a hard edge turns into wire.
        elif look.get('holes'): material['alphaMode'] = 'MASK'; material['alphaCutoff'] = 0.4; material['doubleSided'] = True
        else: material.pop('alphaMode', None)
    doc['images'] = [{'uri': u} for u in images]; doc['textures'] = [{'source': i} for i in range(len(images))]; doc.pop('samplers', None)
    common.write_glb(path, doc, blob); common.sidecar(path, 'Model', 'CNA.ModelImporter')
    return sum(len(m.data.polygons) for m in meshes)

def fringe(q, eye):
    """@return Whether hair hangs on the brow there: under a hat it is tucked away."""
    return q.y < eye.y + 0.03 and q.z > eye.z - 0.004 and abs(q.x) < abs(eye.x) * 2.7

def under_hat(body, meshes):
    """Hair does not grow through a hat: what of it is above the brim is taken away. The hats of the pack are fitted
    to a bare head, and hair stood out of the crown all round."""
    import bmesh, numpy as np
    hat = next((m for m in meshes if 'fedora' in m.name), None); hair = next((m for m in meshes if any(k in m.name for k in ('short0', 'afro0', 'bob0'))), None)
    if hat is None or hair is None: return
    _, (a, b, c) = brim(hat)
    bm = bmesh.new(); bm.from_mesh(hair.data); world = hair.matrix_world; gone = []; eye = joint(body, finished(body), 'joint-l-eye')
    for v in bm.verts:
        at = world @ v.co
        # Under the brim hair goes on up to where the crown sits on the head; cut at the brim it left the temples bare.
        if at.z > a * at.x + b * at.y + c + 0.006 or fringe(at, eye): gone.append(v)
    bmesh.ops.delete(bm, geom=gone, context='VERTS'); bm.to_mesh(hair.data); bm.free(); hair.data.update()
    log(hat.name, 'covers', len(gone), 'points of', hair.name)

def finished(body):
    """Where the points of a body are once its shape keys have made it this person: the bare mesh is somebody shorter, with
    the eyes and the mouth eight centimetres lower. A jaw hinged there swung from the neck."""
    keys = body.data.shape_keys; world = body.matrix_world
    if keys is None: return [world @ v.co for v in body.data.vertices]
    n = len(body.data.vertices); basis = np.empty(n * 3); keys.key_blocks[0].data.foreach_get('co', basis); mixed = basis.copy(); one = np.empty(n * 3)
    for key in keys.key_blocks[1:]:
        if key.value: key.data.foreach_get('co', one); mixed += key.value * (one - basis)
    return [world @ Vector(p) for p in mixed.reshape(-1, 3)]
def joint(body, at, name):
    """The middle of one of MakeHuman's little cubes that mark where a joint is."""
    group = body.vertex_groups[name].index; cube = [at[v.index] for v in body.data.vertices if any(g.group == group for g in v.groups)]
    return sum(cube, cube[0] * 0.0) / len(cube)

_jaw = {}
def jaw(body, rig):
    """A jaw that opens: one more bone below the head, so that a mouth can move when its owner speaks. The rig of the
    game has none; MakeHuman's own rig has one, with a dozen bones of lips and tongue below it, and says for every
    point of the face how much it follows each. Here all of those are one bone."""
    import json, glob
    if not _jaw:
        folder = glob.glob(os.path.expanduser('~/deps/blender-rust-and-rye/extensions/*/mpfb/data/rigs/standard'))[0]
        bones = json.load(open(os.path.join(folder, 'rig.default.json'))); weights = json.load(open(os.path.join(folder, 'weights.default.json')))['weights']
        below = {'jaw'}
        while True:
            more = {name for name, bone in bones.items() if bone.get('parent') in below} - below
            if not more: break
            below |= more
        for name in below:
            for index, weight in weights.get(name, []): _jaw[index] = _jaw.get(index, 0.0) + weight
        _jaw['tail'] = bones['jaw']['tail']['vertex_index']
    at = finished(body); head = joint(body, at, 'joint-mouth'); tail = at[_jaw['tail']]
    bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode='EDIT')
    bone = rig.data.edit_bones.new('Jaw'); inverse = rig.matrix_world.inverted(); bone.head = inverse @ head; bone.tail = inverse @ tail; bone.parent = rig.data.edit_bones['Head']; bone.use_connect = False
    bpy.ops.object.mode_set(mode='OBJECT')
    group = body.vertex_groups.new(name='Jaw'); skull = body.vertex_groups['Head']; moved = 0
    for index, weight in _jaw.items():
        if index == 'tail' or index >= len(body.data.vertices): continue
        try: held = skull.weight(index)
        except RuntimeError: continue      # Not of the head at all: a helper.
        take = min(weight, held)
        if take < 0.01: continue
        group.add([index], take, 'REPLACE'); skull.add([index], held - take, 'REPLACE'); moved += 1
    log('a jaw for', body.name, 'that moves', moved, 'points')

_lids = {}
def lids(body, rig):
    """Upper eyelids that close: one bone for the two of them, across the head from eye to eye, as they always close
    together. Which points of the face are eyelid MakeHuman's own rig says, as it does for the jaw."""
    import json, glob
    if not _lids:
        folder = glob.glob(os.path.expanduser('~/deps/blender-rust-and-rye/extensions/*/mpfb/data/rigs/standard'))[0]
        weights = json.load(open(os.path.join(folder, 'weights.default.json')))['weights']
        for name in ('orbicularis03.L', 'orbicularis03.R'):
            for index, weight in weights[name]: _lids[index] = _lids.get(index, 0.0) + weight
    at = finished(body); middle = (joint(body, at, 'joint-l-eye') + joint(body, at, 'joint-r-eye')) / 2
    bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode='EDIT')
    bone = rig.data.edit_bones.new('Lids'); inverse = rig.matrix_world.inverted(); bone.head = inverse @ middle; bone.tail = inverse @ (middle + Vector((0, -0.03, 0))); bone.parent = rig.data.edit_bones['Head']; bone.use_connect = False
    bpy.ops.object.mode_set(mode='OBJECT')
    group = body.vertex_groups.new(name='Lids'); skull = body.vertex_groups['Head']; moved = 0
    for index, weight in _lids.items():
        if index >= len(body.data.vertices): continue
        try: held = skull.weight(index)
        except RuntimeError: continue
        take = min(weight, held)
        if take < 0.02: continue
        group.add([index], take, 'REPLACE'); skull.add([index], held - take, 'REPLACE'); moved += 1
    log('eyelids for', body.name, 'of', moved, 'points')

# What else of a face moves: which of MakeHuman's own bones each of ours stands for, and where it hangs. A bone can only
# be turned by the game, so each hangs deep in the skull, and what is on the skin goes to and fro or up and down with it.
FEATURES = {'BrowL': {'oculi01.L': 1.0}, 'BrowR': {'oculi01.R': 1.0}, 'LipUp': {'oris05': 1.0, 'levator05.L': 0.35, 'levator05.R': 0.35}, 'CornerL': {'oris03.L': 1.0, 'risorius03.L': 0.55}, 'CornerR': {'oris03.R': 1.0, 'risorius03.R': 0.55}}
_features = {}
def features(body, rig, meshes):
    """Eyes that turn, brows, an upper lip, and the corners of the mouth; and what lies on the face goes with it: the
    hair of the brows and lashes, the teeth and the tongue."""
    import json, glob
    from mathutils.kdtree import KDTree
    if not _features:
        folder = glob.glob(os.path.expanduser('~/deps/blender-rust-and-rye/extensions/*/mpfb/data/rigs/standard'))[0]
        weights = json.load(open(os.path.join(folder, 'weights.default.json')))['weights']
        for ours, theirs in FEATURES.items():
            mine = _features.setdefault(ours, {})
            for name, share in theirs.items():
                for index, weight in weights[name]: mine[index] = min(mine.get(index, 0.0) + weight * share, 1.0)
    at = finished(body); eyes = {side: joint(body, at, f'joint-{side.lower()}-eye') for side in 'LR'}; mouth = joint(body, at, 'joint-mouth'); deep = Vector((0, 0.085, 0))      # The face looks to -Y.
    middle = (eyes['L'] + eyes['R']) / 2; hangs = {'EyeL': eyes['L'], 'EyeR': eyes['R'], 'BrowL': eyes['L'] + deep, 'BrowR': eyes['R'] + deep}
    lips = Vector((middle.x, middle.y, mouth.z)); hangs.update(LipUp=lips + deep, CornerL=lips + deep, CornerR=lips + deep)
    bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode='EDIT'); inverse = rig.matrix_world.inverted()
    for name, place in hangs.items():
        bone = rig.data.edit_bones.new(name); bone.head = inverse @ place; bone.tail = inverse @ (place + Vector((0, -0.03, 0))); bone.parent = rig.data.edit_bones['Head']; bone.use_connect = False
    bpy.ops.object.mode_set(mode='OBJECT'); skull = body.vertex_groups['Head']; moved = {}
    for name, points in _features.items():
        group = body.vertex_groups.new(name=name)
        for index, weight in points.items():
            if index >= len(body.data.vertices): continue
            try: held = skull.weight(index)
            except RuntimeError: continue
            take = min(weight, held)
            if take < 0.02: continue
            group.add([index], take, 'REPLACE'); skull.add([index], held - take, 'REPLACE'); moved[name] = moved.get(name, 0) + 1
    # The lips, the lids and the brows keep all the points they have: see `reduce`.
    names = {g.index: g.name for g in body.vertex_groups}; fine = [v.index for v in body.data.vertices if any(names[g.group] in ('Lids', 'LipUp', 'CornerL', 'CornerR', 'BrowL', 'BrowR') and g.weight > 0.12 for g in v.groups)]
    fine += [index for index, weight in _jaw.items() if index != 'tail' and index < len(body.data.vertices) and (at[index] - mouth).length < 0.045]; body.vertex_groups.new(name='Keep').add(sorted(set(fine)), 1.0, 'REPLACE')
    # What lies on the skin follows the skin under it.
    follows = ('Lids', 'BrowL', 'BrowR'); names = {g.index: g.name for g in body.vertex_groups}; skin = [v for v in body.data.vertices if any(names[g.group] in ('Head', 'Jaw', *follows) for g in v.groups) and v.index < 13380]
    tree = KDTree(len(skin))
    for k, v in enumerate(skin): tree.insert(at[v.index], k)
    tree.balance()
    for obj in meshes:
        if obj == body or not obj.data.vertices: continue
        def only(name, points):
            for g in obj.vertex_groups: g.remove(points)
            (obj.vertex_groups.get(name) or obj.vertex_groups.new(name=name)).add(points, 1.0, 'REPLACE')
        world = obj.matrix_world; places = [world @ v.co for v in obj.data.vertices]
        if 'low-poly' in obj.name:
            for side in 'LR': only('Eye' + side, [k for k, q in enumerate(places) if (q.x > middle.x) == (side == 'L')])
        elif 'eyebrow' in obj.name or 'eyelash' in obj.name:
            for k, q in enumerate(places):
                _, near, _ = tree.find(q); shares = {names[g.group]: g.weight for g in skin[near].groups if names[g.group] in follows}; rest = 1.0 - sum(shares.values()); only('Head', [k])
                obj.vertex_groups['Head'].add([k], max(rest, 0.0), 'REPLACE')
                for name, weight in shares.items(): (obj.vertex_groups.get(name) or obj.vertex_groups.new(name=name)).add([k], weight, 'REPLACE')
        elif 'teeth' in obj.name or 'tongue' in obj.name:
            # The upper row is the skull's, the lower one the jaw's, with the tongue that lies in it.
            island = list(range(len(places)))
            def root(k):
                while island[k] != k: island[k] = island[island[k]]; k = island[k]
                return k
            for edge in obj.data.edges: island[root(edge.vertices[0])] = root(edge.vertices[1])
            parts = {}
            for k in range(len(places)): parts.setdefault(root(k), []).append(k)
            # Where the rows meet rises towards the back. The gums of both are one piece, and are cut along the same line.
            teeth = np.array([np.mean([places[k] for k in points], axis=0) for points in parts.values() if len(points) < 200]); every = list(range(len(places)))
            if 'tongue' in obj.name or len(teeth) < 8: only('Jaw', every); continue
            slope, height = np.polyfit(teeth[:, 1], teeth[:, 2], 1); above = lambda q: q[2] > height + slope * q[1]; upper = []
            for points in parts.values(): upper += [k for k in points if above(places[k])] if len(points) >= 200 else points if above(np.mean([places[k] for k in points], axis=0)) else []
            low = sorted(set(every) - set(upper)); only('Head', upper); (obj.vertex_groups.get('Jaw') or obj.vertex_groups.new(name='Jaw')).add(low, 1.0, 'REPLACE')
    log('a face for', body.name, moved)

def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

def skirt(body, rig, meshes):
    """Makes the short skirt of the pack one of its time, to the middle of the calf, that hangs from the hips and is
    moved by both legs: each half followed its own leg, and whoever walked in it seemed to wear shorts."""
    obj = next((m for m in meshes if 'female_elegantsuit01' in m.name), None)
    if obj is None: return
    at = finished(body); hip, knee, ankle = (joint(body, at, 'joint-l-' + name).z for name in ('upper-leg', 'knee', 'ankle')); hem = knee - 0.52 * (knee - ankle); world = obj.matrix_world; back = world.inverted()
    bm = bmesh.new(); bm.from_mesh(obj.data); uv = bm.loops.layers.uv.active; lowest_ = min(bm.verts, key=lambda v: (world @ v.co).z); part, todo = {lowest_}, [lowest_]
    while todo:
        for e in todo.pop().link_edges:
            for v in e.verts:
                if v not in part: part.add(v); todo.append(v)
    old = min((world @ v.co).z for v in part); top = max((world @ v.co).z for v in part)
    # The vent of the short one is sewn up.
    loose = {v for e in bm.edges if e.is_boundary for v in e.verts if v in part and (world @ v.co).z < top - 0.12}; vent = [v for v in loose if (world @ v.co).z > old + 0.03]
    if vent:
        where_ = np.mean([(world @ v.co)[:2] for v in vent], axis=0); near = [v for v in loose if np.hypot(*(np.array((world @ v.co)[:2]) - where_)) < 0.05]
        left, right = ([v for v in near if ((world @ v.co).x > where_[0]) == side] for side in (True, False)); sewn = {}
        for v in left:
            other = min((o for o in right if o not in sewn.values()), key=lambda o: abs(o.co.z - v.co.z) + abs(o.co.y - v.co.y), default=None)
            if other is not None and abs(other.co.z - v.co.z) < 0.03: middle = (v.co + other.co) / 2; v.co = middle; other.co = middle; sewn[v] = other
        bmesh.ops.weld_verts(bm, targetmap=sewn); part = {v for v in part if v.is_valid}; log('sewn', len(sewn), 'of', len(left), 'and', len(right))
    edge = [e for e in bm.edges if e.is_boundary and all(v in part and (world @ v.co).z < old + 0.06 for v in e.verts)]; low = {}
    for v in part:
        for loop in v.link_loops: low[v] = loop[uv].uv.y
    bottom, high = 0.5, min(max(low.values()), 0.78); steps = 5; ring = edge
    for k in range(steps):
        made = bmesh.ops.extrude_edge_only(bm, edges=ring)['geom']; ring = [g for g in made if isinstance(g, bmesh.types.BMEdge)]
        for v in [g for g in made if isinstance(g, bmesh.types.BMVert)]:
            part.add(v); q = world @ v.co; middle = Vector((0, -0.01 + 0.02 * k / steps, q.z)); q = middle + (q - middle) * 1.028; q.z -= (q.z - hem) / (steps - k); v.co = back @ q
        for f in {f for e in ring for f in e.link_faces}:
            for loop in f.loops:      # The new points have the place in the picture of those they came from.
                other = next((e.other_vert(loop.vert) for e in loop.vert.link_edges if (e.other_vert(loop.vert).co - loop.vert.co).length > 0 and e.other_vert(loop.vert) in low and loop.vert not in low), None)
                if other is not None: loop[uv].uv.x = next(l[uv].uv.x for l in other.link_loops)
        for v in [g for g in made if isinstance(g, bmesh.types.BMVert)]: low[v] = bottom
    for v in part:
        # All of its length has its share of the picture.
        for loop in v.link_loops: loop[uv].uv.y = bottom + (high - bottom) * ((world @ v.co).z - hem) / (top - hem)
    bmesh.ops.recalc_face_normals(bm, faces=[f for f in bm.faces if all(v in part for v in f.verts)]); index = [v.index for v in part]; bm.verts.index_update(); index = [v.index for v in part]
    bm.to_mesh(obj.data); bm.free(); obj.data.update(); wide = max(abs((world @ obj.data.vertices[k].co).x) for k in index)
    def group(name): return obj.vertex_groups.get(name) or obj.vertex_groups.new(name=name)
    for k in index:
        q = world @ obj.data.vertices[k].co; own = {obj.vertex_groups[g.group].name: g.weight for g in obj.data.vertices[k].groups if obj.vertex_groups[g.group].name in rig.data.bones}; total = sum(own.values()) or 1.0
        legs = float(smooth(hip + 0.03, hip - 0.22, q.z)) * 0.86; left = float(smooth(-wide * 0.75, wide * 0.75, q.x)); shin = float(smooth(knee + 0.1, hem, q.z)) * 0.55; keep = float(smooth(hip - 0.02, hip + 0.06, q.z))
        want = {name: weight / total * keep for name, weight in own.items()}
        for name, weight in (('Hips', 1 - legs), ('LeftUpLeg', legs * left * (1 - shin)), ('RightUpLeg', legs * (1 - left) * (1 - shin)), ('LeftLeg', legs * left * shin), ('RightLeg', legs * (1 - left) * shin)): want[name] = want.get(name, 0.0) + weight * (1 - keep)
        for g in obj.vertex_groups: g.remove([k])
        for name, weight in want.items():
            if weight > 0.004: group(name).add([k], weight, 'REPLACE')
    # Of the legs nobody sees what is under it, and a knee would come through.
    if body.data.shape_keys: bpy.context.view_layer.objects.active = body; body.select_set(True); bpy.ops.object.shape_key_remove(all=True, apply_mix=True)
    for one in [body] + [m for m in meshes if 'shoes' in m.name]:
        bm = bmesh.new(); bm.from_mesh(one.data); gone = [v for v in bm.verts if hem + 0.025 < (one.matrix_world @ v.co).z < hip - 0.05 and abs((one.matrix_world @ v.co).x) < wide + 0.02]
        bmesh.ops.delete(bm, geom=gone, context='VERTS'); bm.to_mesh(one.data); bm.free(); one.data.update()
    log('a skirt from', round(old, 2), 'down to', round(hem, 2))

def shoes(source, wear):
    """Leather of the colour `wear` begins with, and stockings of the other. @return The file's name."""
    from PIL import Image
    leather, stocking = wear; name = os.path.splitext(os.path.basename(source))[0] + '_' + hashlib.sha1(repr(wear).encode()).hexdigest()[:6] + '.jpg'; path = os.path.join(PICTURES, name)
    if not os.path.exists(path):
        a = np.asarray(Image.open(source).convert('RGB').resize((256, 256), Image.LANCZOS), np.float32) / 255; light = a.mean(2); y, x = np.mgrid[0:256, 0:256] / 256
        sock = (x > 0.83) & (y < 0.27); shoe = ~sock & (light > 0.04); out = np.clip(light / light[shoe].mean(), 0, 2.5)[..., None] ** 0.8 * np.array(leather, np.float32); out[sock] = np.array(stocking, np.float32) * (0.92 + 0.08 * light[sock] / light[sock].mean())[:, None]
        Image.fromarray((np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8)).save(path, quality=90, subsampling=0)
    common.sidecar(path, 'Texture2D', 'CNA.TextureImporter', {'wrapMode': 'Clamp', 'filterMode': 'Linear', 'generateMipmaps': True})
    return name

def narrow(meshes, much):
    """Shoes for smaller feet: a woman's are half as wide again as they should be."""
    for obj in meshes:
        if 'shoes' not in obj.name: continue
        world = obj.matrix_world; back = world.inverted(); places = [world @ v.co for v in obj.data.vertices]
        for sign in (1, -1):
            foot = [k for k, q in enumerate(places) if q.x * sign > 0]; low = [places[k] for k in foot if places[k].z < 0.08]; middle = np.mean([q.x for q in low]); toe = min(q.y for q in low); heel = max(q.y for q in low)
            for k in foot:
                q = places[k]; part = float(smooth(0.13, 0.07, q.z)); point = float(smooth(heel + (toe - heel) * 0.6, toe, q.y))
                q.x = middle + (q.x - middle) * (1 - part * ((1 - much) + 0.22 * point)); obj.data.vertices[k].co = back @ q

# How far each finger is bent at its three joints, and how far it is drawn to the middle one: a hand at rest. The right one is
# bent more, for it has to hold what is put into it.
CURL = {'l': {2: (20, 28, 18), 3: (26, 34, 22), 4: (30, 38, 24), 5: (32, 38, 24)}, 'r': {2: (32, 42, 26), 3: (42, 50, 32), 4: (46, 54, 34), 5: (46, 54, 34)}}
_fingers = {}
def relax(body):
    """Bends the fingers, which the pack holds stiff and spread, for good: the game does not move them."""
    import json, glob
    if not _fingers:
        folder = glob.glob(os.path.expanduser('~/deps/blender-rust-and-rye/extensions/*/mpfb/data/rigs/standard'))[0]
        weights = json.load(open(os.path.join(folder, 'weights.default.json')))['weights']; _fingers.update({k: v for k, v in weights.items() if k.startswith('finger')})
    from mathutils import Matrix
    at = finished(body); moved = {}
    for side in 'lr':
        place = lambda finger, part: joint(body, at, f'joint-{side}-finger-{finger}-{part}')
        wrist = joint(body, at, f'joint-{side}-hand'); along = (place(3, 1) - wrist).normalized(); across = place(5, 1) - place(2, 1); palm = along.cross(across).normalized()
        if palm.z > 0: palm = -palm      # At rest they look at the floor.
        middle = (place(3, 4) - place(3, 1)).normalized()
        for finger in (1, 2, 3, 4, 5):
            points = [place(finger, part) for part in (1, 2, 3, 4)]; so_far = Matrix.Identity(4)
            for part in (1, 2, 3):
                here = points[part - 1]; way = (points[part] - here).normalized()
                if finger == 1: goal = (points[3] - here).normalized().lerp((place(2, 2) + palm * 0.02 - here).normalized(), 0.5); turn = way.rotation_difference(goal).to_matrix().to_4x4() if part == 1 else Matrix.Rotation(np.radians(14), 4, way.cross(palm).normalized())
                else:
                    turn = Matrix.Rotation(np.radians(CURL[side][finger][part - 1]), 4, way.cross(palm).normalized())
                    if part == 1: turn = turn @ way.rotation_difference(way.lerp(middle, 0.45).normalized()).to_matrix().to_4x4()
                so_far = so_far @ (Matrix.Translation(here) @ turn @ Matrix.Translation(-here))
                for index, weight in _fingers[f'finger{finger}-{part}.{side.upper()}']:
                    if index < len(at): moved[index] = moved.get(index, Vector((0, 0, 0))) + weight * (so_far @ at[index] - at[index])
    turn = body.matrix_world.to_3x3().inverted(); keys = body.data.shape_keys
    for index, by in moved.items():
        by = turn @ by
        if keys is None: body.data.vertices[index].co += by; continue
        for key in keys.key_blocks: key.data[index].co += by
    log('relaxed the fingers of', body.name, len(moved))

def make(person):
    common.clear()
    body, rig, meshes = common.human(person); looks = {}
    relax(body); under_hat(body, meshes); jaw(body, rig); lids(body, rig); features(body, rig, meshes)
    knot = dressed_hair(person, body, rig, meshes)
    if person.get('wear'): narrow(meshes, 0.84)
    if knot is not None: meshes.append(knot)
    hair = next((m for m in meshes if any(k in m.name for k in ('short0', 'afro0', 'bob0', 'long0', 'ponytail0'))), None)
    for kind, colour in person.get('caps', {}).items(): meshes.append(cap(body, rig, kind, colour, hair))
    skirt(body, rig, meshes); tints = person.get('tints', {})
    for obj in meshes:
        short = obj.name.split('.', 1)[1] if '.' in obj.name else obj.name
        for slot in obj.material_slots:
            source = source_of(slot.material)
            if source is None: inputs = slot.material.node_tree.nodes['Principled BSDF'].inputs; looks[slot.material.name] = dict(rough=round(inputs['Roughness'].default_value, 3), colour=tuple(inputs['Base Color'].default_value[:3])); continue
            skin = obj == body; tint = tints.get(short) if not skin else person.get('skinTint')
            if 'teeth' in source: tint = (1.2, 1.14, 1.04)
            dyed = 'hair' in os.path.dirname(source) or 'eyebrow' in source
            if dyed: tint = person.get('hairTint', (0.3, 0.22, 0.16))
            if 'eyebrow' in source: tint = tuple(round(v * 0.72, 3) for v in tint)
            if os.path.basename(source) == 'brown_eye.png': looks[slot.material.name] = dict(picture=eyes(source, person.get('eyes', 'brown')), holes=False, rough=0.25); continue
            if 'fedora' in source: looks[slot.material.name] = dict(picture=felt(source, tint, obj), holes=False, folds=None, rough=0.92); continue
            wears = 'clothes' in source and 'fedora' not in source; folds = relief(source) if wears else None
            if short == 'female_elegantsuit01' and person.get('wear'): looks[slot.material.name] = dict(picture=blouse(source, person['wear']), holes=False, folds=folds, rough=0.85); continue
            if short.startswith('shoes') and person.get('shoes'): looks[slot.material.name] = dict(picture=shoes(source, person['shoes']), holes=False, folds=folds, rough=0.45); continue
            file, holes = picture(source, tint, 1024 if skin or 'suit' in source else 256 if 'teeth' in source or 'tongue' in source or 'eyelash' in source else 512, dyed)
            looks[slot.material.name] = dict(picture=file, holes=holes, folds=folds, soft=holes and ('eyebrow' in source or 'eyelash' in source), rough=0.62 if skin else 0.45 if 'shoes' in source else 0.85)
    for obj in meshes: reduce(obj, 0.45 if obj == body else 0.5 if 'teeth' in obj.name or 'tongue' in obj.name else 0.62 if len(obj.data.polygons) > 3000 else 1.0, keep=True)
    near = export(person, rig, meshes, person['name'], looks)
    small = [m for m in meshes if not any(w in m.name for w in ('eyebrow', 'eyelash', 'low-poly', 'teeth', 'tongue'))]
    for obj in small: reduce(obj, 0.08)      # A fifth of the faces it had the first time: at ten metres and more nobody counts them, and a street has sixty of these.
    far = export(person, rig, small, person['name'] + 'Far', looks)
    log(person['name'], near, 'and', far, 'faces')

if __name__ == '__main__':
    words = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    common.mpfb()
    for person in PEOPLE:
        if not words or person['name'] in words: make(person)
