#!/usr/bin/env python3
"""Writes Scenes/Dev/Show.cnascene: cars in a row on a floor, to judge their looks.

    python3 Tools/show.py X Y Z YAW PITCH [day|dusk|night|overcast] NAME+TINT ...
"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import cars
from kit.scenes import Asset, Scene
import look_times
a = sys.argv[1:]; x, y, z, yaw, pitch = (float(v) for v in a[:5]); time = a[5]
sky, bright, colour, strength, sun, ambient, fog, start, end, glow, lamps = look_times.TIMES[time]
s = Scene('Dev/Show', ambientColor=ambient, environmentMap=Asset(f'Textures/Sky/{sky}.cnaenv'), environmentIntensity=bright, glow=glow, shadowDistance=30.0)
s.add('Sun', (0, 50, 0), turn=sun, Light={'kind': 'Directional', 'color': colour, 'intensity': strength})
s.add('Camera', (x, y, z), turn=(yaw, pitch), Camera={'projection': 'Perspective', 'fieldOfView': 40, 'nearPlane': 0.1, 'farPlane': 500.0})
s.add('Floor', (0, -0.5, 0), scale=(200, 1, 200), MeshRenderer={'shape': 'Box', 'color': [120, 118, 112, 255], 'castShadows': False})
for k, name in enumerate(a[6:]):
    model = next(m for m in cars.MODELS if name.startswith(m)); what = cars.MODELS[model][0]; car = cars.Car(**what)
    at = (k * 2.6, 0, 0); s.add(name, at, ModelRenderer={'model': Asset(f'Models/Cars/{name}.glb')})
    for sx in (-1, 1):
        for zz in (car.zf, car.zr): s.add('Wheel', (at[0] + sx * car.track, car.radius, zz), turn=0 if sx > 0 else 180, ModelRenderer={'model': Asset(f'Models/Cars/{model}Wheel.glb')})
s.write()
