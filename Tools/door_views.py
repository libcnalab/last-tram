#!/usr/bin/env python3
"""What one sees of a room through its open door in the street: taken by the game itself, from where one stands before the
door, and laid on the far end of the passage behind it (Assets/Textures/Rooms; see kit/doorways.py).

    python3 Tools/door_views.py      after `make.py scenes`, with the game built in build; then `make.py scenes` again

It is drawn off the screen, by the processor. Needed again only when a room is furnished anew."""
import json, os, subprocess, sys, tempfile
from pathlib import Path
sys.dont_write_bytecode = True
root = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(root / 'Tools'))
import numpy as np
from PIL import Image
from kit.pictures import store

HIGH, VIEW, SIZE = 2.59, 74.0, (516, 1078)      # How high the end of the passage is; how much is seen, in degrees, more than from the street, or it would be a wall; and the picture, in dots.
scene = json.loads((root / 'Scenes/City.cnascene').read_text()); found = {}
def walk(node):
    if isinstance(node, dict):
        if 'name' in node and 'components' in node: found[node['name']] = node['components'].get('CNA.Transform', {}).get('position')
        for value in node.values(): walk(value)
    elif isinstance(node, list):
        for value in node: walk(value)
walk(scene)
with tempfile.TemporaryDirectory(dir='/dev/shm' if os.path.isdir('/dev/shm') else None) as made:
    for name in ('Hospital', 'Gunsmith', 'Workshop'):
        at, out = found[name], found[name + ' Way Out']; x, y, z = at[0] + out[0], at[1] + HIGH / 2, at[2] + out[2] - 0.1      # Before the leaf, which is shut.
        picture = Path(made) / (name + '.png')
        subprocess.run([sys.executable, '-B', str(root / 'Tools/look.py'), str(x), str(y), str(z), '0', '0', 'night', str(VIEW)], check=True)
        env = {k: v for k, v in os.environ.items() if k not in ('WAYLAND_DISPLAY', 'DISPLAY')}; env.update(LIBGL_ALWAYS_SOFTWARE='1', SDL_AUDIODRIVER='dummy', SDL_VIDEODRIVER='x11')
        subprocess.run(['xvfb-run', '-a', '-s', '-screen 0 1920x1200x24', str(root / 'build/LastTram'), f'--project={root}/LastTram.cnaproject', '--scene=Scenes/Dev/Look.cnascene', '--lockstep', '--frames=6',
                        f'--size={SIZE[0]}x{SIZE[1]}', f'--save-directory={made}/save', f'--screenshot={picture}'], env=env, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        a = np.asarray(Image.open(picture).convert('RGB').resize((384, 802), Image.LANCZOS), np.float32) / 255; store(f'Rooms/{name}.jpg', a, 88); store(f'Rooms/{name}_e.jpg', a, 84); print(name, a.mean().round(3))
