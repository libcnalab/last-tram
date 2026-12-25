#!/usr/bin/env python3
"""Makes the pictures, models and scenes of Last Tram from what Tools/kit describes. Needs NumPy, SciPy and Pillow,
and the sources that docs/SOURCES.md names in ~/deps (or where GAME_SOURCES says).

    python3 Tools/make.py [pictures] [city] [props] [scenes]

Without a word it makes everything. A file that would come out as it is stays untouched.
"""
import math, random
import numpy as np
import sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import beasts, boats, cards, cars, city, export, facades, fringe, ground, homestead, icon, maps, marks, meadow, music, play, prefabs, props, rail, railway, scenes, signs, sounds, weapons, yards
from kit.scenes import Asset, Scene

def city_scene(town):
    """Scenes/City: the town itself, which the scenes of the game include."""
    s = Scene('City')
    models = s.add('Town')
    for name in town.models: s.add(name, town.places.get(name, (0, 0, 0)), parent=models, ModelRenderer={'model': Asset(f'Models/City/{name}.glb'), 'castShadows': not name.startswith(('Street', 'Marks', 'Sea', 'Walk', 'TramTrack', 'Land', 'Skyline', 'Weeds')), **({'drawDistance': 95.0} if name.startswith('Weeds') else {}), **({'getsWet': False} if name in ('Tunnel', 'Marks') else {'waves': 1.0} if name.startswith(('Sea', 'RiverWater')) else {})})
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
        elif city.is_bent(centre[0], centre[2]): city.bent_box(strip(centre[0]).place(), plain, low, high)
        else: strip(centre[0]).place().box(plain, low, high, 50.0)
    for corners in town.slabs:
        a, b, c = (np.array(p) for p in corners); up = np.cross(b - a, c - a); up /= np.linalg.norm(up)
        strip((a[0] + b[0] + c[0]) / 3).place().soup(plain, [a, b, c], [up] * 3, [(0, 0)] * 3)
    for kind, x, y, z, turn in town.props:
        box = props.KINDS[kind][1]
        x, z, turn = city.laid(x, z, turn)
        if box: strip(x).place((x, y, z), turn).box(plain, (-box[0] / 2, 0, -box[2] / 2), (box[0] / 2, box[1], box[2] / 2), 50.0)
    birds = s.add('Birds'); rng = random.Random(8)
    for k, (x, y, z, reach) in enumerate(town.flocks):      # Pigeons: each flock under a parent of its own, as they go up together.
        flock = s.add(f'Flock {k}', parent=birds)
        for n in range(8):
            a, r = rng.uniform(0, 2 * math.pi), reach * math.sqrt(rng.random()); px, pz, turn = city.laid(x + r * math.cos(a), z + r * math.sin(a), rng.uniform(0, 360)); beasts.put(s, 'Pigeon', (px, y, pz), turn, flock, f'Pigeon {k} {n}', reach=reach)
    signals = s.add('Signals')
    for i, j, way, x, z, turn in town.signals:
        x, z, turn = city.laid(x, z, turn); strip(x).place((x, city.KERB, z), 0).box(plain, (-0.12, 0, -0.12), (0.12, 3.2, 0.12), 50.0)
        one = s.add(f'Signal {i} {j} {way}', (x, city.KERB, z), parent=signals, turn=turn, ModelRenderer={'model': Asset('Models/Props/Signal.glb'), 'drawDistance': 200.0}, G_Signal={'column': i, 'row': j, 'eastWest': way % 2 == 0})
        s.add('Dark', parent=one, ModelRenderer={'model': Asset('Models/Props/SignalDark.glb'), 'drawDistance': 200.0, 'castShadows': False})
        s.add('Red', parent=one, ModelRenderer={'model': Asset('Models/Props/SignalRed.glb'), 'drawDistance': 200.0, 'castShadows': False})
        s.add('Green', parent=one, enabled=False, ModelRenderer={'model': Asset('Models/Props/SignalGreen.glb'), 'drawDistance': 200.0, 'castShadows': False})
    solid = s.add('Solid')
    for k, shape in enumerate(strips):
        if shape.parts: shape.place().save(f'City/Solid{k}'); s.add(f'Solid {k}', parent=solid, ModelCollider={'model': Asset(f'Models/City/Solid{k}.glb')})
    # What hides what: see `Occluder` in CNA Studio. Behind the first row of houses nothing is drawn.
    walls = [Shape() for _ in strips]
    for low, high in town.hiding():
        x = (low[0] + high[0]) / 2; into = walls[min(max(int(x // city.STEP_X) + 1, 0), len(walls) - 1)].place()
        if city.is_bent(x, (low[2] + high[2]) / 2): city.bent_box(into, plain, low, high)
        else: into.box(plain, low, high, 50.0, 'b')
    for k, shape in enumerate(walls):
        if shape.parts: shape.place().save(f'City/Hides{k}'); s.add(f'Hides {k}', parent=solid, Occluder={'model': Asset(f'Models/City/Hides{k}.glb')})
    tube = s.add('Tunnel Lamps')      # Not among the lamps of the streets: these burn by day.
    for k, (x, y, z) in enumerate(town.tunnel_lamps): s.add(f'Tunnel Light {k}', (x, y, z), parent=tube, Light={'kind': 'Point', 'color': [255, 214, 150, 255], 'intensity': 2.4, 'range': 13.0, 'drawDistance': 130.0})
    # Rooms one walks into: each lies deep under its house, where nothing of the town is, and a door in the street and
    # one in the room lead from one to the other.
    from kit import doorways, rooms, prefabs as figures
    built = rooms.make(); under = s.add('Rooms'); doorways.make(town.doors, built)
    for d in town.doors:
        (name, x, z, looks), (wx, wz, turn) = d.stands(), city.laid(d.x, d.z, 0 if d.out > 0 else 180); x, z, looks = city.laid(x, z, looks)
        room = built[name]; rx, ry, rz = round(x - room.wide / 2, 2), -40.0, round(z - room.deep / 2, 2); here = s.add(name, (rx, ry, rz), parent=under)
        s.add(name + ' Room', parent=here, ModelRenderer={'model': Asset(f'Models/Rooms/{name}.glb'), 'castShadows': False, 'getsWet': False, 'drawDistance': 34.0}); s.add(name + ' Solid', parent=here, ModelCollider={'model': Asset(f'Models/Rooms/{name}Solid.glb')})
        for k, at in enumerate(room.lamps): s.add(f'{name} Lamp {k}', at, parent=here, Light={'kind': 'Point', 'color': [255, 220, 178, 255], 'intensity': 1.45, 'range': 8.0, 'drawDistance': 60.0})
        for who, called, px, pz, heading, idle in room.people: figures.person(s, who, (px, 0.05, pz), heading, parent=here, title=called, mind='Stand', idle=idle)
        for k, (kind, px, pz, reach) in enumerate(room.sold): s.add(f'{name} {kind}', (px, 0.1, pz), parent=here, G_Service={'kind': kind, 'reach': reach})
        ahead = (math.sin(math.radians(looks)) * 0.9, math.cos(math.radians(looks)) * 0.9)
        s.add(name + ' Inside', (room.entry[0], 0.1, room.entry[1]), parent=here, turn=180); s.add(name + ' Outside', (x + ahead[0], city.KERB + 0.05, z + ahead[1]), turn=looks)
        doorways.put(s, name + ' Way In', (wx, d.low, wz), turn, None, name + 'Passage', name + 'Leaf', d.wide, to=name + ' Inside', prompt='Go in', reach=2.3)
        doorways.put(s, name + ' Way Out', (room.wide / 2, 0.0, room.deep), 180, here, 'Passage', 'Leaf', doorways.ROOM[0], to=name + ' Outside', prompt='Go out', reach=1.9)
    shops = s.add('Services')
    for k, (kind, x, z, reach) in enumerate(town.services): x, z, _ = city.laid(x, z); s.add(f'{kind} {k}', (x, city.KERB, z), parent=shops, G_Service={'kind': kind, 'reach': reach})
    things, lamps = s.add('Things'), s.add('Street Lamps')      # Not "Lamps": every car has a child of that name, and the game puts these out by day by theirs.
    s.add('Pools', parent=lamps, ModelRenderer={'model': Asset('Models/City/Pools.glb'), 'castShadows': False, 'receiveShadows': False})      # What each lamp throws on the ground: goes out with them.
    for k, (kind, x, y, z, turn) in enumerate(town.props):
        model, box, far = props.KINDS[kind]; more = {}; x, z, turn = city.laid(x, z, turn)
        s.add(f'{kind} {k}', (x, y, z), parent=things, turn=turn, ModelRenderer={'model': Asset(model), 'drawDistance': far, 'castShadows': kind in ('lamp', 'tree', 'tree2', 'streettree', 'streettree2', 'newsstand', 'pine', 'pine2'), **cards.afar(model)}, **more)      # Small things throw no shadow worth what it costs to draw one.
        if kind == 'lamp': s.add(f'Light {k}', (x, y + props.LAMP_HEIGHT, z), parent=lamps, Light={'kind': 'Point', 'color': [255, 196, 120, 255], 'intensity': 2.2, 'range': 15.0, 'drawDistance': 80.0})
        if kind == 'hanginglamp': s.add(f'Light {k}', (x, y - 0.5, z), parent=lamps, Light={'kind': 'Point', 'color': [255, 210, 150, 255], 'intensity': 2.0, 'range': 11.0, 'drawDistance': 60.0})
    # What runs on rails: two streetcars of line 6, and a train of two cars on the elevated.
    rails = s.add('Rails')
    def railcar(name, model, line, at, size, height, floor=0.72, **more):
        one = s.add(name, (0, -50, 0), parent=rails, ModelRenderer={'model': Asset(f'Models/Rail/{model}.glb'), 'drawDistance': 420.0, 'getsWet': False}, BoxCollider={'size': list(size), 'center': [0, height + size[1] / 2, 0]},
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
    # What goes on the water: a tug with its barge on each arm of the river, and the steamer on the lake.
    water = s.add('Boats')
    def boat(name, model, route, begin, speed, follows=None, far=520.0, smoke=None):
        one = s.add(name, (0, -40, 0), parent=water, ModelRenderer={'model': Asset(f'Models/Boats/{model}.glb'), 'drawDistance': far}, G_Boat={'route': route, 'begin': begin, 'speed': speed})
        if smoke: s.add('Smoke', smoke, parent=one, ParticleEmitter={'rate': 7.0, 'lifetime': 4.5, 'speed': 1.6, 'angle': 14.0, 'startSize': 0.5, 'endSize': 3.2, 'startColor': [40, 40, 42, 170], 'endColor': [110, 110, 112, 0], 'gravityScale': -0.06, 'maximum': 40})
        if smoke: s.add('Chug', (0, 1.5, 0), parent=one, AudioSource={'clip': Asset('Sounds/tug.wav'), 'loop': True, 'playOnAwake': True, 'is3D': True, 'volume': 0.5})
        return one
    for route, begin in (('Merrow', 120.0), ('Channel', 610.0)):
        boat(f'Tug {route}', 'Tug', route, begin, 3.4, smoke=(0, 3.1, 1.2)); boat(f'Barge {route}', 'Barge', route, begin - 21.5, 3.4)
    boat('Steamer', 'Steamer', 'Lake', 300.0, 5.5, far=1800.0, smoke=(0, 10.8, 4.0))
    s.write()
    return s

def main(words):
    every = not words
    if every or 'pictures' in words: facades.all(); signs.make(); ground.make(); yards.court(); homestead.pictures(); marks.make(); icon.make(); facades.sheet('trims1'); facades.sheet('trims2'); fringe.picture(); meadow.models(); rail.make(); railway.make(); maps.make()
    if every or 'props' in words or 'city' in words or 'scenes' in words or 'cars' in words: props.make()
    if every or 'sounds' in words: sounds.make(); music.make()
    if every or 'city' in words or 'scenes' in words or 'cars' in words:
        boats.make(); homestead.models(); beasts.models(); town = city.City().build(); made = city_scene(town); info = cars.make(); prefabs.make(info); export.header(town, info)
        weapons.make(); from kit import country as lands; export.country(lands.make()); maps.region(); play.make(info); export.lips()
        print(f'{len(town.models)} models, {len(town.colliders)} walls, {len(town.props)} things, {len(made.entities)} entities')
main(sys.argv[1:])
