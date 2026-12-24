#!/usr/bin/env python3
"""Writes Scenes/Dev/People.cnascene: people in a row, each with an animation, to judge their looks.

    python3 Tools/people_show.py X Y Z YAW PITCH TIME [NAME[:CLIP[:SPEED]]] ...
"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit.scenes import Asset, Scene
import look_times
a = sys.argv[1:]; x, y, z, yaw, pitch = (float(v) for v in a[:5]); time = a[5]
sky, bright, colour, strength, sun, ambient, fog, start, end, glow, lamps = look_times.TIMES[time]
s = Scene('Dev/People', ambientColor=ambient, environmentMap=Asset(f'Textures/Sky/{sky}.cnaenv'), environmentIntensity=bright, glow=glow, shadowDistance=20.0)
s.add('Sun', (0, 50, 0), turn=sun, Light={'kind': 'Directional', 'color': colour, 'intensity': strength})
s.add('Camera', (x, y, z), turn=(yaw, pitch), Camera={'projection': 'Perspective', 'fieldOfView': 35, 'nearPlane': 0.1, 'farPlane': 500.0})
s.add('Floor', (0, -0.5, 0), scale=(200, 1, 200), MeshRenderer={'shape': 'Box', 'color': [120, 118, 112, 255], 'castShadows': False})
for k, word in enumerate(a[6:]):
    if word == "-": continue
    name, clip, speed = (word.split(":") + ["", ""])[:3]; more = {}; speed = speed or "1" 
    if clip: more['ModelAnimation'] = {'clip': clip, 'speed': float(speed), 'movesFrom': Asset('Models/People/Moves.glb')}
    s.add(name, ((k % int(sys.argv[0] and 40 if len(a) < 60 else 12)) * 0.75, 0, (k // (40 if len(a) < 60 else 12)) * 1.6), ModelRenderer={'model': Asset(f'Models/People/{name}.glb')}, **more)
s.write()
