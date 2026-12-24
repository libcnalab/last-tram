#!/usr/bin/env python3
"""Makes the pictures, models and scenes of Last Tram from what Tools/kit describes. Needs NumPy, SciPy and Pillow,
and the sources that docs/SOURCES.md names in ~/deps (or where GAME_SOURCES says).

    python3 Tools/make.py [pictures] [city] [props] [scenes]

Without a word it makes everything. A file that would come out as it is stays untouched.
"""
import numpy as np
import sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import cars, city, export, facades, ground, maps, music, play, prefabs, props, rail, scenes, signs, sounds, weapons
from kit.scenes import Asset, Scene

def city_scene(town):
    """Scenes/City: the town itself, which the scenes of the game include."""
    s = Scene('City')
    models = s.add('Town')
    for name in town.models: s.add(name, parent=models, ModelRenderer={'model': Asset(f'Models/City/{name}.glb'), 'castShadows': not name.startswith(('Street', 'Sea', 'Walk', 'TramTrack', 'Land', 'Skyline'))})
    # What stops things: not a box for each wall and lamp, which the runtime would ask about one by one in every step,
    # but a few models made of all those boxes, one for each strip of the town from west to east.
    from kit.shapes import Material, Shape
    strips = [Shape() for _ in range(city.COLUMNS + 2)]; plain = Material('solid', colour=(1.0, 0.2, 0.8))
    def strip(x): return strips[min(max(int(x // city.STEP_X) + 1, 0), len(strips) - 1)]
    for centre, size in town.colliders:
        low = [c - e / 2 for c, e in zip(centre, size)]; high = [c + e / 2 for c, e in zip(centre, size)]
        if size[0] > 2 * city.STEP_X:      # The ground itself, and the walls at the edge: in pieces, so that no triangle is a town long.
            for k in range(int(low[0] // city.STEP_X), int(high[0] // city.STEP_X) + 1):
                a, b = max(low[0], k * city.STEP_X), min(high[0], (k + 1) * city.STEP_X)
                if b > a: strip((a + b) / 2).place().box(plain, (a, low[1], low[2]), (b, high[1], high[2]), 50.0)
        else: strip(centre[0]).place().box(plain, low, high, 50.0)
    for kind, x, y, z, turn in town.props:
        box = props.KINDS[kind][1]
        if box: strip(x).place((x, y, z), turn).box(plain, (-box[0] / 2, 0, -box[2] / 2), (box[0] / 2, box[1], box[2] / 2), 50.0)
    signals = s.add('Signals')
    for i, j, way, x, z, turn in town.signals:
        strip(x).place((x, city.KERB, z), 0).box(plain, (-0.12, 0, -0.12), (0.12, 3.2, 0.12), 50.0)
        one = s.add(f'Signal {i} {j} {way}', (x, city.KERB, z), parent=signals, turn=turn, ModelRenderer={'model': Asset('Models/Props/Signal.glb'), 'drawDistance': 200.0}, G_Signal={'column': i, 'row': j, 'eastWest': way % 2 == 0})
        s.add('Dark', parent=one, ModelRenderer={'model': Asset('Models/Props/SignalDark.glb'), 'drawDistance': 200.0, 'castShadows': False})
        s.add('Red', parent=one, ModelRenderer={'model': Asset('Models/Props/SignalRed.glb'), 'drawDistance': 200.0, 'castShadows': False})
        s.add('Green', parent=one, enabled=False, ModelRenderer={'model': Asset('Models/Props/SignalGreen.glb'), 'drawDistance': 200.0, 'castShadows': False})
    solid = s.add('Solid')
    for k, shape in enumerate(strips):
        if shape.parts: shape.place().save(f'City/Solid{k}'); s.add(f'Solid {k}', parent=solid, ModelCollider={'model': Asset(f'Models/City/Solid{k}.glb')})
    things, lamps = s.add('Things'), s.add('Lamps')
    for k, (kind, x, y, z, turn) in enumerate(town.props):
        model, box, far = props.KINDS[kind]; more = {}
        s.add(f'{kind} {k}', (x, y, z), parent=things, turn=turn, ModelRenderer={'model': Asset(model), 'drawDistance': far, 'castShadows': kind not in ('hanginglamp', 'tyre')}, **more)
        if kind == 'lamp': s.add(f'Light {k}', (x, y + props.LAMP_HEIGHT, z), parent=lamps, Light={'kind': 'Point', 'color': [255, 196, 120, 255], 'intensity': 2.2, 'range': 15.0, 'drawDistance': 110.0})
        if kind == 'hanginglamp': s.add(f'Light {k}', (x, y - 0.5, z), parent=lamps, Light={'kind': 'Point', 'color': [255, 210, 150, 255], 'intensity': 2.0, 'range': 11.0, 'drawDistance': 80.0})
    # What runs on rails: two streetcars of line 6, and a train of two cars on the elevated.
    rails = s.add('Rails')
    def railcar(name, model, line, at, size, height, floor=0.72, **more):
        one = s.add(name, (0, -50, 0), parent=rails, ModelRenderer={'model': Asset(f'Models/Rail/{model}.glb'), 'drawDistance': 420.0}, BoxCollider={'size': list(size), 'center': [0, height + size[1] / 2, 0]},
                    G_RailCar={'line': line, 'begin': at, 'floor': floor, 'halfLength': size[2] / 2, 'aisle': size[0] / 2 - 0.58, **more})
        # A place on the benches for those who ride: now to the left, now to the right, looking across the car.
        for k, z in enumerate(np.linspace(-size[2] / 2 + 2.2, size[2] / 2 - 2.2, 5 if line == 'el' else 4)):
            side = 1 if k % 2 else -1; s.add(f'Bench {k}', (side * (size[0] / 2 - 0.26), floor + 0.02, float(z) + (0.5 if k % 2 else -0.3)), parent=one, turn=-90 * side)
        # Where one stands in it, looking out of a window, and where somebody who came along stands.
        s.add('Seat', (-0.25, floor + 0.03, 0.5), parent=one, turn=90); s.add('Seat2', (0.2, floor + 0.03, -0.6), parent=one, turn=-90); s.add('Rumble', (0, 1, 0), parent=one, AudioSource={'clip': Asset('Sounds/tram.wav' if line == 'tram' else 'Sounds/train.wav'), 'loop': True, 'is3D': True, 'volume': 0.0})
        s.add('Bell', (0, 2, 0), parent=one, AudioSource={'clip': Asset('Sounds/bell.wav'), 'is3D': True, 'volume': 0.8})
        s.add('Lamp', (0, height + 0.75, -size[2] / 2 - 0.3), parent=one, Light={'kind': 'Spot', 'color': [255, 226, 170, 255], 'intensity': 2.6, 'range': 26.0, 'innerAngle': 16.0, 'outerAngle': 32.0, 'drawDistance': 150.0})
        return one
    railcar('Tram 1', 'Tram', 'tram', 40.0, (2.4, 2.9, 11.0), 0.3); railcar('Tram 2', 'Tram', 'tram', 540.0, (2.4, 2.9, 11.0), 0.3)
    first = railcar('El 1', 'ElCar', 'el', 60.0, (2.7, 2.9, 14.0), 0.45, floor=0.85); railcar('El 2', 'ElCar', 'el', 60.0, (2.7, 2.9, 14.0), 0.45, floor=0.85, follows=first, gap=14.7)
    s.write()
    return s

def main(words):
    every = not words
    if every or 'pictures' in words: facades.all(); signs.make(); ground.make(); rail.make(); maps.make()
    if every or 'props' in words or 'city' in words or 'scenes' in words or 'cars' in words: props.make()
    if every or 'sounds' in words: sounds.make(); music.make()
    if every or 'city' in words or 'scenes' in words or 'cars' in words:
        town = city.City().build(); made = city_scene(town); info = cars.make(); prefabs.make(info); export.header(town, info)
        weapons.make(); from kit import country as lands; export.country(lands.make()); maps.region(); play.make(info)
        print(f'{len(town.models)} models, {len(town.colliders)} walls, {len(town.props)} things, {len(made.entities)} entities')
main(sys.argv[1:])
