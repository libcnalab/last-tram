#!/usr/bin/env python3
"""Writes Scenes/Dev/Look.cnascene: the town seen from one place, to judge a picture of it.

    python3 Tools/look.py X Y Z YAW PITCH [day|dusk|night|overcast] [FIELD_OF_VIEW]
"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit.scenes import Asset, Scene

from look_times import TIMES
def write(x, y, z, yaw, pitch, time='day', view=55.0):
    sky, bright, colour, strength, sun, ambient, fog, start, end, glow, lamps = TIMES[time]
    s = Scene('Dev/Look', ambientColor=ambient, environmentMap=Asset(f'Textures/Sky/{sky}.cnaenv'), environmentIntensity=bright, fogEnabled=True, fogFromSky=1.0, fogColor=fog, fogStart=start, fogEnd=end,
              shadowDistance=70.0, lightsPerSurface=6 if lamps else 1, glow=glow)
    s.add('Sun', (0, 50, 0), turn=sun, Light={'kind': 'Directional', 'color': colour, 'intensity': strength})
    s.add('Camera', (x, y, z), turn=(yaw, pitch), Camera={'projection': 'Perspective', 'fieldOfView': view, 'nearPlane': 0.2, 'farPlane': 2500.0, 'clearColor': fog})
    s.add('City', SceneInclude={'scene': 'Scenes/City.cnascene'})
    s.add('Country', SceneInclude={'scene': 'Scenes/Land.cnascene'})
    s.write()
a = sys.argv[1:]
write(*[float(v) for v in a[:5]], *(a[5:6] or ['day']), *[float(v) for v in a[6:7]])
