"""What the Blender scripts of Last Tram share: MPFB with its assets, in a place of its own.

Run them as

    BLENDER_USER_EXTENSIONS=$HOME/deps/blender-rust-and-rye/extensions blender -b --python-use-system-env --python Tools/blender/people.py -- ...

so that nothing touches the user's own Blender. MPFB 2.0.17 and the MakeHuman system assets (CC0) are taken from ~/deps.
"""
import os, sys, zipfile
import bpy

DEPS = os.environ.get('GAME_SOURCES', os.path.expanduser('~/deps'))
def log(*words): print('rr:', *words, flush=True)

def mpfb():
    root = os.environ.get('BLENDER_USER_EXTENSIONS')
    if not root: raise SystemExit('set BLENDER_USER_EXTENSIONS to a directory of this game\'s own')
    target = os.path.join(root, 'user_default', 'mpfb')
    if not os.path.isfile(os.path.join(target, 'blender_manifest.toml')):
        os.makedirs(target, exist_ok=True)
        with zipfile.ZipFile(os.path.join(DEPS, 'add-on-mpfb-v2.0.17.zip')) as z: z.extractall(target)
        log('installed MPFB into', target)
    data = os.path.join(root, '.user', 'user_default', 'mpfb', 'data')
    if not os.path.isdir(os.path.join(data, 'clothes')):
        os.makedirs(data, exist_ok=True)
        with zipfile.ZipFile(os.path.join(DEPS, 'makehuman-system-assets', 'pack.zip')) as z: z.extractall(data)
        log('unpacked the MakeHuman assets into', data)
    bpy.ops.preferences.addon_enable(module='bl_ext.user_default.mpfb')

def clear():
    bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
    for block in (bpy.data.meshes, bpy.data.armatures, bpy.data.materials, bpy.data.images, bpy.data.actions):
        for one in list(block):
            if one.users == 0: block.remove(one)

def human(person):
    """@return The body, its rig, and all the meshes that belong to it."""
    from bl_ext.user_default.mpfb.services.humanservice import HumanService
    from bl_ext.user_default.mpfb.services.objectservice import ObjectService
    info = HumanService._create_default_human_info_dict()
    info['name'] = person['name']
    info['phenotype'] = {'gender': person['gender'], 'age': person['age'], 'muscle': person.get('muscle', 0.5), 'weight': person.get('weight', 0.5), 'proportions': 0.5, 'height': person.get('height', 0.55),
                         'cupsize': 0.5, 'firmness': 0.5, 'race': person.get('race', {'caucasian': 0.9, 'asian': 0.05, 'african': 0.05})}
    info['rig'] = 'cmu_mb'
    info['eyes'] = 'low-poly.mhclo'
    info['teeth'] = 'teeth_base.mhclo'; info['tongue'] = 'tongue01.mhclo'; info['eyelashes'] = 'eyelashes01.mhclo'      # A mouth that opens has something in it.
    info['eyebrows'] = person.get('eyebrows', 'eyebrow005') + '.mhclo'
    info['hair'] = (person['hair'] + '.mhclo') if person.get('hair') else ''
    info['clothes'] = [c + '.mhclo' for c in person['clothes']]
    info['skin_mhmat'] = person['skin'] + '.mhmat'
    info['skin_material_type'] = 'GAMEENGINE'; info['clothes_material_type'] = 'GAMEENGINE'; info['eyes_material_type'] = 'GAMEENGINE'
    settings = HumanService.get_default_deserialization_settings()
    settings['subdiv_levels'] = 0; settings['material_instances'] = 'NEVER'
    body = HumanService.deserialize_from_dict(info, settings)
    rig = ObjectService.find_object_of_type_amongst_nearest_relatives(body, 'Skeleton')
    meshes = [o for o in bpy.data.objects if o.type == 'MESH' and (o == body or o.parent == rig or o.parent == body)]
    return body, rig, meshes

# --- .glb as text and bytes ------------------------------------------------------------------------
import json, struct
def read_glb(path):
    data = open(path, 'rb').read(); long = struct.unpack_from('<I', data, 12)[0]
    doc = json.loads(data[20:20 + long]); rest = data[20 + long:]
    return doc, (rest[8:8 + struct.unpack_from('<I', rest, 0)[0]] if rest else b'')
def write_glb(path, doc, blob):
    text = json.dumps(doc, separators=(',', ':')).encode(); text += b' ' * (-len(text) % 4); blob = blob + b'\0' * (-len(blob) % 4)
    doc['buffers'][0]['byteLength'] = len(blob)
    text = json.dumps(doc, separators=(',', ':')).encode(); text += b' ' * (-len(text) % 4)
    out = struct.pack('<III', 0x46546C67, 2, 28 + len(text) + len(blob)) + struct.pack('<II', len(text), 0x4E4F534A) + text + struct.pack('<II', len(blob), 0x004E4942) + blob
    if not os.path.exists(path) or open(path, 'rb').read() != out:
        os.makedirs(os.path.dirname(path), exist_ok=True); open(path, 'wb').write(out)

GAME = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(GAME, 'Tools'))
def sidecar(path, kind, importer, settings=None):
    from kit import project
    from pathlib import Path
    project.sidecar(Path(path), kind, importer, settings)
