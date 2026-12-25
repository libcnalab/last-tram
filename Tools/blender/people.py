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

def picture(source, tint, limit):
    """Saves a tinted, smaller copy of a picture below Assets/Textures/People, once. @return Its file's name and whether it has holes."""
    from PIL import Image
    image = Image.open(source); image = image.convert('RGBA'); a = np.asarray(image, np.float32) / 255
    holes = bool((a[..., 3] < 0.95).mean() > 0.002)
    name = os.path.splitext(os.path.basename(source))[0] + ('' if tint is None else '_' + hashlib.sha1(repr(tint).encode()).hexdigest()[:6]) + ('.png' if holes else '.jpg')
    path = os.path.join(PICTURES, name)
    if not os.path.exists(path):
        if tint is not None: a[..., :3] *= np.asarray(tint, np.float32)
        side = min(limit, image.width); out = Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8))
        if out.width > side: out = out.resize((side, side * image.height // image.width), Image.LANCZOS)
        os.makedirs(PICTURES, exist_ok=True)
        if holes: out.save(path, optimize=True)
        else: out.convert('RGB').save(path, quality=88)
    common.sidecar(path, 'Texture2D', 'CNA.TextureImporter', {'wrapMode': 'Clamp', 'filterMode': 'Linear', 'generateMipmaps': True})
    return name, holes

def source_of(material):
    for node in material.node_tree.nodes:
        if node.type == 'BSDF_PRINCIPLED':
            link = node.inputs['Base Color'].links
            if link and link[0].from_node.type == 'TEX_IMAGE' and link[0].from_node.image: return bpy.path.abspath(link[0].from_node.image.filepath)
    return None

def cap(rig, kind, colour):
    """A hat the pack does not have, on the head: a policeman's cap, or a flat cap."""
    head = rig.data.bones['Head']; top = rig.matrix_world @ head.tail_local; mesh = bpy.data.meshes.new(kind); obj = bpy.data.objects.new(rig.name + '.' + kind, mesh); bpy.context.scene.collection.objects.link(obj)
    bm = bmesh.new(); rings = []
    if kind == 'policecap': profile = [(0.0, 0.092, 0.0), (0.035, 0.094, 0.0), (0.05, 0.118, -0.012), (0.075, 0.12, -0.015), (0.085, 0.06, -0.008), (0.086, 0.0, -0.005)]
    else: profile = [(0.0, 0.094, 0.0), (0.02, 0.1, -0.01), (0.045, 0.108, -0.03), (0.062, 0.085, -0.03), (0.068, 0.04, -0.02), (0.07, 0.0, -0.015)]
    centre = top + Vector((0, -0.012, -0.075)); n = 16
    for h, r, fwd in profile:
        ring = [bm.verts.new(centre + Vector((r * 0.92 * np.cos(a), r * 1.08 * np.sin(a) + fwd, h))) for a in np.linspace(0, 2 * np.pi, n, endpoint=False)] if r > 0 else [bm.verts.new(centre + Vector((0, fwd, h)))]
        rings.append(ring)
    for a, b in zip(rings, rings[1:]):
        for k in range(n):
            if len(b) == 1: bm.faces.new((a[k], a[(k + 1) % n], b[0]))
            else: bm.faces.new((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]))
    # The peak, before the face.
    low = centre + Vector((0, 0, 0.004)); peak = []
    for a in np.linspace(np.pi * 1.2, np.pi * 1.8, 7): peak.append((bm.verts.new(low + Vector((0.094 * 0.92 * np.cos(a), 0.094 * 1.08 * np.sin(a), 0))), bm.verts.new(low + Vector((0.13 * np.cos(a), 0.165 * np.sin(a) + 0.01, -0.022)))))
    for (a0, b0), (a1, b1) in zip(peak, peak[1:]): bm.faces.new((a0, b0, b1, a1))
    bm.normal_update(); bm.to_mesh(mesh); bm.free()
    for p in mesh.polygons: p.use_smooth = True
    material = bpy.data.materials.new(rig.name + '.' + kind); material.use_nodes = True; material.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*colour, 1); mesh.materials.append(material)
    group = obj.vertex_groups.new(name='Head'); group.add(range(len(mesh.vertices)), 1.0, 'REPLACE')
    obj.parent = rig; modifier = obj.modifiers.new('Armature', 'ARMATURE'); modifier.object = rig
    return obj

def reduce(obj, ratio):
    bpy.context.view_layer.objects.active = obj; bpy.ops.object.select_all(action='DESELECT'); obj.select_set(True)
    if obj.data.shape_keys: bpy.ops.object.shape_key_remove(all=True, apply_mix=True)
    for modifier in [m for m in obj.modifiers if m.type == 'MASK']: bpy.ops.object.modifier_apply(modifier=modifier.name)
    if ratio < 1.0 and len(obj.data.polygons) > 60:
        modifier = obj.modifiers.new('fewer', 'DECIMATE'); modifier.ratio = ratio
        while obj.modifiers.find(modifier.name) > 0: bpy.ops.object.modifier_move_up(modifier=modifier.name)
        bpy.ops.object.modifier_apply(modifier=modifier.name)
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
        else: pbr['baseColorFactor'] = [*look['colour'], 1.0]; material['doubleSided'] = True
        if look.get('holes'): material['alphaMode'] = 'MASK'; material['alphaCutoff'] = 0.4; material['doubleSided'] = True
        else: material.pop('alphaMode', None)
    doc['images'] = [{'uri': u} for u in images]; doc['textures'] = [{'source': i} for i in range(len(images))]; doc.pop('samplers', None)
    common.write_glb(path, doc, blob); common.sidecar(path, 'Model', 'CNA.ModelImporter')
    return sum(len(m.data.polygons) for m in meshes)

def under_hat(meshes):
    """Hair does not grow through a hat: what of it is above the brim is taken away. The hats of the pack are fitted
    to a bare head, and hair stood out of the crown all round."""
    import bmesh, numpy as np
    hat = next((m for m in meshes if 'fedora' in m.name), None); hair = next((m for m in meshes if any(k in m.name for k in ('short0', 'afro0', 'bob0'))), None)
    if hat is None or hair is None: return
    points = np.array([hat.matrix_world @ v.co for v in hat.data.vertices]); brim = points[points[:, 2] < np.percentile(points[:, 2], 20)]
    (a, b, c), *_ = np.linalg.lstsq(np.c_[brim[:, 0], brim[:, 1], np.ones(len(brim))], brim[:, 2], rcond=None)      # The brim lies in a plane, tilted when the hat is cocked.
    bm = bmesh.new(); bm.from_mesh(hair.data); world = hair.matrix_world; gone = []
    for v in bm.verts:
        at = world @ v.co
        if at.z > a * at.x + b * at.y + c - 0.004: gone.append(v)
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

def make(person):
    common.clear()
    body, rig, meshes = common.human(person); looks = {}
    under_hat(meshes); jaw(body, rig); lids(body, rig)
    for kind, colour in person.get('caps', {}).items(): meshes.append(cap(rig, kind, colour))
    tints = person.get('tints', {})
    for obj in meshes:
        short = obj.name.split('.', 1)[1] if '.' in obj.name else obj.name
        for slot in obj.material_slots:
            source = source_of(slot.material)
            if source is None: looks[slot.material.name] = dict(rough=0.8, colour=tuple(slot.material.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value[:3])); continue
            skin = obj == body; tint = tints.get(short) if not skin else person.get('skinTint')
            if 'hair' in os.path.dirname(source) or 'eyebrow' in source: tint = person.get('hairTint', (0.3, 0.22, 0.16))
            file, holes = picture(source, tint, 1024 if skin or 'suit' in source else 512)
            looks[slot.material.name] = dict(picture=file, holes=holes, rough=0.62 if skin else 0.45 if 'shoes' in source else 0.85)
    for obj in meshes: reduce(obj, 0.45 if obj == body else 0.62 if len(obj.data.polygons) > 3000 else 1.0)
    near = export(person, rig, meshes, person['name'], looks)
    small = [m for m in meshes if not any(w in m.name for w in ('eyebrow', 'eyelash', 'low-poly'))]
    for obj in small: reduce(obj, 0.08)      # A fifth of the faces it had the first time: at ten metres and more nobody counts them, and a street has sixty of these.
    far = export(person, rig, small, person['name'] + 'Far', looks)
    log(person['name'], near, 'and', far, 'faces')

if __name__ == '__main__':
    words = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    common.mpfb()
    for person in PEOPLE:
        if not words or person['name'] in words: make(person)
