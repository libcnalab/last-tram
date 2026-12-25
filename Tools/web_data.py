"""The game's project as a web page gets it: smaller, and with keys a browser leaves to the page.

    python3 -B Tools/web_data.py DIRECTORY

Whoever opens the page waits for all of it to come over the wire, and the browser gives it far less memory than a
computer gives a program: the runtime keeps every picture it draws once more beside the graphics card. So:

- Music and what is spoken are Ogg Vorbis, a tenth of what they are. The short noises stay as they are.
- Pictures of how a surface is made (its bumps, its gloss, its glow) and all pictures of people are half as wide and half as high; those
  of what it looks like stay as they are.
- Models are written in narrower numbers: which way a point looks in one byte or two where it had four, how much a
  bone has of it and where it lies on its picture in two, and the points of a triangle in two where there are not too many. Where a point lies stays as it is.
- The scenes that only try things, Scenes/Dev, stay at home.
- Control is no key of the game: with it held for crouching, W would close the page. F5 would load it anew.

What is there already and as new as what it is made of is left alone.
"""
import json, os, pathlib, shutil, struct, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = pathlib.Path(sys.argv[1]).resolve()
made, kept = set(), 0

def fresh(source, target): return target.exists() and target.stat().st_mtime >= source.stat().st_mtime
def plain(source, target):
    target.parent.mkdir(parents=True, exist_ok=True); made.add(target)
    if not fresh(source, target): shutil.copy2(source, target); os.utime(target)
def written(target, text):
    target.parent.mkdir(parents=True, exist_ok=True); made.add(target)
    if not target.exists() or target.read_text() != text: target.write_text(text)

def sound(source):
    """The same sound as Ogg Vorbis, under its own name but for the ending, and with the id it had: nobody asks for it by name."""
    target = OUT / source.relative_to(ROOT).with_suffix('.ogg'); target.parent.mkdir(parents=True, exist_ok=True); made.add(target)
    if not fresh(source, target):
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(source), '-c:a', 'libvorbis', '-q:a', '4' if 'Music' in source.parts else '2', '-map_metadata', '-1', str(target)], check=True)
    side = json.loads((source.parent / (source.name + '.cnaasset')).read_text())
    side.update(type='Song', importer='CNA.SongImporter'); side.pop('sourceStamp', None); side.pop('settings', None)
    written(target.with_name(target.name + '.cnaasset'), json.dumps(side, indent=2) + '\n')

def picture(source):
    target = OUT / source.relative_to(ROOT); target.parent.mkdir(parents=True, exist_ok=True); made.add(target)
    if fresh(source, target): return
    im = Image.open(source); half = im.resize((max(im.width // 2, 1), max(im.height // 2, 1)), Image.LANCZOS)
    half.save(target, **({'quality': 88} if source.suffix == '.jpg' else {'optimize': True}))

KINDS = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
WIDTH = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}
def model(source):
    """The same .glb in narrower numbers (KHR_mesh_quantization). What is polished, and so mirrors, keeps finer ones."""
    target = OUT / source.relative_to(ROOT); target.parent.mkdir(parents=True, exist_ok=True); made.add(target)
    if fresh(source, target): return
    raw = source.read_bytes(); long = struct.unpack('<I', raw[12:16])[0]; doc = json.loads(raw[20:20 + long]); data = raw[28 + long:]
    views, accessors, out, new = doc.get('bufferViews', []), doc.get('accessors', []), bytearray(), []
    if len(doc.get('buffers', [])) != 1 or any('sparse' in a or 'bufferView' not in a for a in accessors) or any('bufferView' in i for i in doc.get('images', [])): shutil.copy2(source, target); os.utime(target); return
    normals, weights, indices, places = set(), set(), set(), set(); fine = source.parent.name in ('Cars', 'People', 'Rail', 'Weapons', 'Boats')
    for mesh in doc.get('meshes', []):
        for part in mesh['primitives']:
            indices.add(part.get('indices')); normals.add(part['attributes'].get('NORMAL')); weights |= {k for name, k in part['attributes'].items() if name.startswith('WEIGHTS_')}; places |= {k for name, k in part['attributes'].items() if name.startswith('TEXCOORD_')}
    for k, a in enumerate(accessors):
        view, kind, wide = views[a['bufferView']], np.dtype(KINDS[a['componentType']]), WIDTH[a['type']]; row = kind.itemsize * wide; step = view.get('byteStride', row); start = view.get('byteOffset', 0) + a.get('byteOffset', 0)
        whole = np.frombuffer(data, np.uint8, step * (a['count'] - 1) + row, start); v = np.lib.stride_tricks.as_strided(whole, (a['count'], row), (step, 1)).copy().view(kind).reshape(a['count'], wide); stride = None
        if k in indices and v.dtype == np.uint32 and v.max() < 65535: v = v.astype(np.uint16); a['componentType'] = 5123
        elif k in normals and v.dtype == np.float32:
            most, narrow, a['componentType'] = (32767, np.int16, 5122) if fine else (127, np.int8, 5120); v = np.hstack([np.round(np.clip(v, -1, 1) * most), np.zeros((len(v), 1))]).astype(narrow); a['normalized'] = True; stride = v.itemsize * 4; [a.pop(m, None) for m in ('min', 'max')]
        elif k in weights and v.dtype == np.float32: v = np.round(np.clip(v, 0, 1) * 65535).astype(np.uint16); a['componentType'], a['normalized'] = 5123, True
        elif k in places and v.dtype == np.float32 and v.min() >= 0 and v.max() <= 1: v = np.round(v * 65535).astype(np.uint16); a['componentType'], a['normalized'] = 5123, True; [a.pop(m, None) for m in ('min', 'max')]
        out += b'\0' * (-len(out) % 4); a['bufferView'] = len(new); a.pop('byteOffset', None); one = {'buffer': 0, 'byteOffset': len(out), 'byteLength': v.nbytes}
        if 'target' in view: one['target'] = view['target']
        if stride: one['byteStride'] = stride
        new.append(one); out += v.tobytes()
    out += b'\0' * (-len(out) % 4); doc['bufferViews'] = new; doc['buffers'] = [{'byteLength': len(out)}]
    for key in ('extensionsUsed', 'extensionsRequired'): doc[key] = sorted({*doc.get(key, []), 'KHR_mesh_quantization'})
    text = json.dumps(doc, separators=(',', ':')).encode(); text += b' ' * (-len(text) % 4)
    target.write_bytes(struct.pack('<III', 0x46546C67, 2, 28 + len(text) + len(out)) + struct.pack('<II', len(text), 0x4E4F534A) + text + struct.pack('<II', len(out), 0x004E4942) + bytes(out))

jobs = []
for folder in ('Assets', 'Scenes'):
    for source in sorted((ROOT / folder).rglob('*')):
        if source.is_dir() or 'Dev' in source.relative_to(ROOT).parts: continue
        inside = source.relative_to(ROOT / folder).parts; whole = source.name.removesuffix('.cnaasset')
        if folder == 'Assets' and inside[0] in ('Music', 'Voices') and whole.endswith('.wav'):
            if source.suffix == '.wav': jobs.append((sound, source))
        elif folder == 'Assets' and inside[0] == 'Textures' and source.suffix in ('.jpg', '.png') and (inside[1] == 'People' or source.stem.endswith(('_n', '_orm', '_e'))) and inside[1] != 'Palettes':
            jobs.append((picture, source))
        elif source.suffix == '.glb': jobs.append((model, source))
        else: plain(source, OUT / source.relative_to(ROOT))
with ThreadPoolExecutor(4) as pool:
    for done in [pool.submit(job, source) for job, source in jobs]: done.result()

keys = json.loads((ROOT / 'Settings/Input.json').read_text())
for action in keys['actions']:
    action['buttons'] = [b for b in action['buttons'] if b not in ('LeftControl', 'RightControl')]
    if action['name'] == 'Limiter': action['buttons'] = ['T']
written(OUT / 'Settings/Input.json', json.dumps(keys, indent=2) + '\n')
plain(ROOT / 'LastTram.cnaproject', OUT / 'LastTram.cnaproject')
plain(ROOT / 'CMakeLists.txt', OUT / 'CMakeLists.txt')
plain(ROOT / 'Icon.png', OUT / 'Icon.png')
for source in (ROOT / 'Source').glob('*'): plain(source, OUT / 'Source' / source.name)
for old in [p for p in OUT.rglob('*') if p.is_file() and p not in made]: old.unlink()      # What the game no longer has.
print(f'{len(made)} files, {sum(p.stat().st_size for p in made) / 1048576:.0f} MB, for the page')
