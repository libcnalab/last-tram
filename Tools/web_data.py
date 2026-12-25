"""The game's project as a web page gets it: smaller, and with keys a browser leaves to the page.

    python3 -B Tools/web_data.py DIRECTORY

Whoever opens the page waits for all of it to come over the wire, and the browser gives it far less memory than a
computer gives a program: the runtime keeps every picture it draws once more beside the graphics card. So:

- Music and what is spoken are Ogg Vorbis, a tenth of what they are. The short noises stay as they are.
- Pictures of how a surface is made (its bumps, its gloss, its glow) and all pictures of people are half as wide and half as high; those
  of what it looks like stay as they are.
- The scenes that only try things, Scenes/Dev, stay at home.
- Control is no key of the game: with it held for crouching, W would close the page. F5 would load it anew.

What is there already and as new as what it is made of is left alone.
"""
import json, os, pathlib, shutil, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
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

jobs = []
for folder in ('Assets', 'Scenes'):
    for source in sorted((ROOT / folder).rglob('*')):
        if source.is_dir() or 'Dev' in source.relative_to(ROOT).parts: continue
        inside = source.relative_to(ROOT / folder).parts; whole = source.name.removesuffix('.cnaasset')
        if folder == 'Assets' and inside[0] in ('Music', 'Voices') and whole.endswith('.wav'):
            if source.suffix == '.wav': jobs.append((sound, source))
        elif folder == 'Assets' and inside[0] == 'Textures' and source.suffix in ('.jpg', '.png') and (inside[1] == 'People' or source.stem.endswith(('_n', '_orm', '_e'))) and inside[1] != 'Palettes':
            jobs.append((picture, source))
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
for source in (ROOT / 'Source').glob('*'): plain(source, OUT / 'Source' / source.name)
for old in [p for p in OUT.rglob('*') if p.is_file() and p not in made]: old.unlink()      # What the game no longer has.
print(f'{len(made)} files, {sum(p.stat().st_size for p in made) / 1048576:.0f} MB, for the page')
