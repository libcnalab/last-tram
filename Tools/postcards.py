#!/usr/bin/env python3
"""Makes the picture postcards of Port Merrow that are looked at while a scene is loaded, out of the game itself.

    python3 Tools/postcards.py [CARD...]      # all of them, or only those; into Assets/Textures/Loading

Each is a view of the town or of the country with what lives in it, taken by the game's own renderer on a virtual
screen (`xvfb-run`, and the processor, not a graphics card), and then coloured by hand as they were in 1931: the
drawing of it in black and white, the colours laid over it in washes that do not keep to the lines.
"""
import math, os, subprocess, sys
from pathlib import Path
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'Tools'))
import numpy as np
from PIL import Image, ImageFilter
from kit.views import CARDS
from kit.pictures import store
from kit.scenes import Asset, Scene
from look_times import TIMES

SIZE = (1280, 720)
def view(name, eye, to, hour, field):
    """The scene of one: the town, the country, and people and cars of the street."""
    sky, bright, colour, strength, sun, ambient, fog, start, end, glow, lamps = TIMES[hour]
    s = Scene('Dev/Look', ambientColor=ambient, environmentMap=Asset(f'Textures/Sky/{sky}.cnaenv'), environmentIntensity=bright, fogEnabled=True, fogFromSky=1.0, fogColor=fog, fogStart=start, fogEnd=end,
              shadowDistance=70.0, lightsPerSurface=6 if lamps else 1, glow=glow)
    s.add('Sun', (0, 50, 0), turn=sun, Light={'kind': 'Directional', 'color': colour, 'intensity': strength})
    dx, dy, dz = (to[k] - eye[k] for k in range(3))
    s.add('Camera', eye, turn=(math.degrees(math.atan2(-dx, -dz)), math.degrees(math.atan2(dy, math.hypot(dx, dz)))), Camera={'projection': 'Perspective', 'fieldOfView': field, 'nearPlane': 0.2, 'farPlane': 2500.0, 'clearColor': fog, 'isPrimary': True})
    for include, scene in (('City', 'City'), ('Country', 'Land')): s.add(include, SceneInclude={'scene': f'Scenes/{scene}.cnascene'})
    s.add('Traffic', G_Traffic={'cars': 14, 'walkers': 20, 'police': 0.0}); s.write()

def taken(name, frames):
    out = ROOT / 'build' / 'postcards'; out.mkdir(parents=True, exist_ok=True); (out / 'none.keys').write_text('\n')
    env = {k: v for k, v in os.environ.items() if k not in ('DISPLAY', 'WAYLAND_DISPLAY')} | {'LIBGL_ALWAYS_SOFTWARE': '1', 'SDL_VIDEODRIVER': 'x11', 'SDL_AUDIODRIVER': 'dummy'}
    subprocess.run(['xvfb-run', '-a', '-s', '-screen 0 1920x1080x24', str(ROOT / 'build' / 'LastTram'), f'--project={ROOT / "LastTram.cnaproject"}', '--scene=Scenes/Dev/Look.cnascene', '--lockstep', f'--frames={frames}', f'--size={SIZE[0]}x{SIZE[1]}',
                    f'--input-script={out / "none.keys"}', f'--save-directory={out / "save"}', f'--screenshot={out / (name + ".png")}'], env=env, check=True, capture_output=True, timeout=300)
    return Image.open(out / (name + '.png')).convert('RGB')

def coloured(im, seed):
    """As a card that was printed in black and coloured by hand."""
    rng = np.random.default_rng(seed); x = np.asarray(im, float) / 255.0; wash = np.asarray(im.filter(ImageFilter.GaussianBlur(5)), float) / 255.0
    grey = x @ (0.3, 0.59, 0.11); soft = np.asarray(Image.fromarray((grey * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(22)), float) / 255.0
    # The black plate: what is dark opened up, edges a little drawn out, and never quite black nor white, as ink on card.
    plate = np.clip(grey / max(np.quantile(grey, 0.985), 0.2), 0, 1) ** 0.72; plate = np.clip(plate + (grey - soft) * 0.55, 0, 1); plate = plate * plate * (3 - 2 * plate) * 0.45 + plate * 0.55
    tone = np.array((0.13, 0.105, 0.09)) + plate[..., None] * (np.array((0.965, 0.925, 0.83)) - np.array((0.13, 0.105, 0.09)))
    # The colours: only how they differ from grey, more of them than there is, in washes.
    level = wash @ (0.3, 0.59, 0.11); tint = (wash - level[..., None]) / np.maximum(level[..., None], 0.12); out = tone * (1 + np.clip(tint, -0.75, 0.9) * 0.62)
    h, w = grey.shape; coarse = Image.fromarray((rng.random((h // 2, w // 2)) * 255).astype(np.uint8)).resize((w, h), Image.BILINEAR); out += (np.asarray(coarse, float)[..., None] / 255 - 0.5) * 0.055
    v, u = np.mgrid[0:h, 0:w]; edge = np.minimum(np.minimum(u, w - 1 - u) / w, np.minimum(v, h - 1 - v) / h); out *= (0.8 + 0.2 * np.clip(edge / 0.09, 0, 1))[..., None]
    return np.clip(out, 0, 1)

for k, (name, card) in enumerate(CARDS.items()):
    if len(sys.argv) > 1 and name not in sys.argv[1:]: continue
    view(name, *card['view']); store(f'Loading/{name}.jpg', coloured(taken(name, card.get('frames', 60)), k), quality=80); print(name)
