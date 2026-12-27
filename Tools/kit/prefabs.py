"""What the game makes more than one of while it runs: cars and people, as prefabs; and the same as entities of a scene."""
import json
from . import cars, cockpit
from .project import ROOT, asset, ident, sidecar, write_if_new
from .scenes import Asset, Scene

class Prefab(Scene):
    def write(self):
        text = json.dumps({'formatVersion': 1, 'prefabId': ident('prefab/' + self.name), 'name': self.name.split('/')[-1]}, indent=1)[:-2] + ',\n "entities": [\n' + ',\n'.join('  ' + json.dumps(e, separators=(',', ':')) for e in self.entities) + '\n ]\n}\n'
        path = ROOT / 'Assets' / 'Prefabs' / (self.name + '.cnaprefab'); write_if_new(path, text); sidecar(path, 'Prefab', '')

PEOPLE = ['Emil', 'Marchetti', 'Nico', 'Leo', 'Silas', 'Hobbs', 'Petey', 'Clara', 'Rourke', 'Pike', 'Ada', 'Gunman1', 'Gunman2', 'Gunman3', 'Cop1', 'Cop2', 'Man1', 'Man2', 'Man3', 'Man4', 'Man5', 'Man6', 'Lady1', 'Lady2', 'Lady3', 'Lady4', 'Nurse']
WALKS = {'Marchetti': 'WalkStern', 'Clara': 'WalkCasual', 'Ada': 'WalkCasual', 'Lady1': 'WalkCasual', 'Lady3': 'WalkCasual', 'Man1': 'WalkCasual', 'Man3': 'WalkCasual', 'Man6': 'WalkCasual', 'Rourke': 'WalkStern', 'Gunman1': 'WalkStern', 'Gunman2': 'WalkStern', 'Cop1': 'WalkStern', 'Cop2': 'WalkStern'}

def shade(s, parent, at, size, far, of='Under'):
    """The dark on the ground under somebody or something: without it whatever the sun does not reach hangs over the street."""
    s.add('Shade', at, parent=parent, scale=size, ModelRenderer={'model': Asset(f'Models/Cars/{of}.glb'), 'drawDistance': far, 'castShadows': False, 'receiveShadows': False, 'getsWet': False})

def car(s, name, tint, info, at=(0, 0, 0), turn=0, parent=None, title=None, **more):
    """A car, ready to be driven: the body, four wheels on springs, where the driver sits and where he gets in."""
    c = cars.Car(**cars.MODELS[name][0]); truck = c.kind in ('truck', 'van'); long = info['rear'] - info['front']; middle = (info['rear'] + info['front']) / 2
    root = s.add(title or name, at, turn=turn, parent=parent, Layer={'layer': 'Car'}, RigidBody={'mass': info['mass'], 'angularDrag': 0.3, 'smooth': True},      # Between two steps of the physics too: a screen may show more pictures than those.
                 Vehicle={'topSpeed': info['speed'], 'acceleration': info['pull'], 'braking': 14.0, 'centerOfMass': [0, -0.32, 0], 'steepestLean': 60.0},
                 BoxCollider={'size': [1.56, 0.62, long], 'center': [0, 0.68, middle], 'friction': 0.3},
                 ModelRenderer={'model': Asset(f'Models/Cars/{name}{tint}.glb'), 'farModel': Asset(f'Models/Cars/{name}{tint}Far.glb'), 'farDistance': 38.0, 'drawDistance': 260.0},
                 ModelAnimation={'clip': '', 'playing': False},      # For its dents: the forms of its body that the game gives it more and more of.
                 G_Car={'model': name, **more})
    shade(s, root, (0, 0.05, middle), (round(info['half'] * 2 + 1.15, 3), 1.0, round(long + 1.0, 3)), 60.0, of='Shade')
    top = info['top']; back = info['rear'] if not truck else info['cowl'] + 1.3
    s.add('Cabin', (0, 0, 0), parent=root, BoxCollider={'size': [info['half'] * 2 - 0.06, top - info['belt'], back - info['cowl'] - 0.3], 'center': [0, (top + info['belt']) / 2, (back + info['cowl']) / 2 + 0.05], 'friction': 0.3})
    for sx, side in ((-1, 'L'), (1, 'R')):
        for z, end in ((-info['wheelbase'] / 2, 'F'), (info['wheelbase'] / 2, 'R')):
            wheel = s.add(f'Wheel {end}{side}', (sx * info['track'], info['radius'], z), parent=root,
                          Wheel={'radius': info['radius'], 'width': 0.16, 'steer': 46.0 if end == 'F' else 0.0, 'driven': end == 'R', 'handBrake': end == 'R', 'grip': 2.8 if end == 'F' else 2.7, 'travel': 0.14, 'spring': 1.7, 'damping': 0.55})
            s.add('Rim', (0, 0, 0), parent=wheel, turn=0 if sx > 0 else 180, ModelRenderer={'model': Asset(f'Models/Cars/{name}Wheel.glb'), 'drawDistance': 120.0})
    seat = info['seat']; s.add('Seat', (seat[0], seat[1] + 0.02, seat[2]), parent=root, turn=180, scale=info['size']); s.add('Seat2', (-seat[0], seat[1] + 0.02, seat[2]), parent=root, turn=180, scale=info['size']); s.add('Seat3', (0.0, seat[1] + 0.02, min(seat[2] + 0.95, info['rear'] - 0.75)), parent=root, turn=180)
    # The wheel he steers with; and what is seen by whoever looks out of the car, with the place that is seen from.
    column = s.add('Column', info['hub'], parent=root, turn=(0, -cockpit.TILT)); s.add('Steer', (0, 0, 0), parent=column, ModelRenderer={'model': Asset('Models/Cars/Steer.glb'), 'drawDistance': 14.0, 'castShadows': False})
    s.add('Eyes', info['eyes'], parent=root); within = s.add('Inside', (0, 0, 0), parent=root, enabled=False, ModelRenderer={'model': Asset(f'Models/Cars/{name}Inside.glb'), 'drawDistance': 6.0, 'castShadows': False, 'getsWet': False})
    for child, model, (along, _) in (('Speedo', 'NeedleLong', cockpit.SPEED), ('Petrol', 'NeedleShort', cockpit.FUEL)): s.add(child, (info['plate'][0] + (along - 0.5) * cockpit.PLATE[0], info['plate'][1], info['plate'][2] + 0.004), parent=within, ModelRenderer={'model': Asset(f'Models/Cars/{model}.glb'), 'drawDistance': 3.0, 'castShadows': False})
    if info['glass']: s.add('Wet Glass', (0, 0, 0), parent=within, enabled=False, ModelRenderer={'model': Asset(f'Models/Cars/{name}Drops.glb'), 'drawDistance': 6.0, 'castShadows': False, 'getsWet': False}); hung = s.add('Wiper', (cockpit.WIPER[0], info['glass'][0] + cockpit.WIPER[1], info['glass'][1] - 0.022), parent=within, turn=(0, info['glass'][2])); s.add('Blade', (0, 0, 0), parent=hung, ModelRenderer={'model': Asset('Models/Cars/Wiper.glb'), 'drawDistance': 6.0, 'castShadows': False})
    s.add('Door', (-info['half'] - 0.8, 0.05, info['cowl'] + 0.75), parent=root); s.add('Door2', (info['half'] + 0.8, 0.05, info['cowl'] + 0.75), parent=root)
    # Its front doors, each with its hinge where the entity is, and the body without them: the game shows them for as long
    # as somebody gets in or out, and has the car in one piece the rest of the time.
    hinge = info['hinge']; hidden = lambda which: {'model': Asset(f'Models/Cars/{name}{tint}{which}.glb'), 'drawDistance': 45.0}
    s.add('Body Open', parent=root, enabled=False, ModelRenderer=hidden('Open'))
    for side, x in (('L', hinge[0]), ('R', -hinge[0])): s.add(f'Leaf {side}', (x, 0, hinge[1]), parent=root, enabled=False, ModelRenderer=hidden('Door' + side))
    s.add('Lamps', (0, 0.95, info['front'] + 0.2), parent=root, enabled=False, Light={'kind': 'Spot', 'color': [255, 232, 180, 255], 'intensity': 3.2, 'range': 30.0, 'innerAngle': 14.0, 'outerAngle': 30.0, 'drawDistance': 170.0})
    engine = 'engine_truck' if truck else 'engine_fast' if name in ('Comet', 'Regent', 'Sovereign', 'Baron', 'Ardent', 'Vandal', 'Brannock', 'Pursuit', 'Trooper') else 'engine_six' if name in ('Marlow', 'Calder', 'Harrow', 'Cab', 'Patrol') else 'engine'
    for child, clip, more_ in (('Engine', engine, {'loop': True, 'volume': 0.0}), ('EngineLoad', engine + '_load', {'loop': True, 'volume': 0.0}), ('Starter', 'starter', {'volume': 0.5}), ('Boom', 'boom', {'volume': 1.0}), ('Splash', 'splash', {'volume': 0.9}), ('Horn', 'klaxon' if name in ('Hauler', 'Marlow', 'Cab') else 'horn', {}), ('Skid', 'skid', {'loop': True, 'volume': 0.0}), ('Crash', 'crash', {}), ('Glass', 'glass', {}), ('Bump', 'bump', {}), ('DoorSound', 'door', {}), ('Siren', 'siren', {'loop': True, 'volume': 0.6})):
        if child == 'Siren' and name not in ('Patrol', 'Pursuit', 'Trooper'): continue
        s.add(child, (0, 0.8, -0.5), parent=root, AudioSource={'clip': Asset(f'Sounds/{clip}.wav'), 'is3D': True, 'group': 'Cars', **more_})
    # What burns when it is shot to pieces, a moment before it goes up and for a while after.
    s.add('Fire', (0, 0.9, middle), parent=root, enabled=False, ParticleEmitter={'rate': 26.0, 'lifetime': 0.7, 'speed': 2.2, 'angle': 28.0, 'startSize': 0.7, 'endSize': 0.15, 'startColor': [255, 190, 80, 235], 'endColor': [160, 40, 10, 0],
                                                                               'gravityScale': -0.25, 'maximum': 40, 'additive': True})
    # What its wheels throw up, dust or water: the car itself says which, and how much.
    s.add('Trail', (0, 0.25, info['rear'] - 0.5), parent=root, enabled=False, ParticleEmitter={'rate': 0.0, 'lifetime': 1.0, 'speed': 0.7, 'angle': 55.0, 'area': [1.3, 0.0, 0.3], 'startSize': 0.4, 'endSize': 2.0, 'variation': 0.4, 'drag': 0.6, 'spin': 25.0, 'maximum': 90})
    s.add('Smoke', (0, 1.0, info['front'] + 0.5), parent=root, enabled=False, ParticleEmitter={'rate': 14.0, 'lifetime': 2.2, 'speed': 1.2, 'angle': 25.0, 'startSize': 0.35, 'endSize': 1.6, 'startColor': [60, 60, 60, 170], 'endColor': [90, 90, 90, 0], 'gravityScale': -0.05, 'maximum': 60})
    return root

# Where a thing lies in the fist, as the joint of the right hand sees it, and how it is turned: Tools/moves.py reckons and prints it.
HOLD = ((-0.0408, 0.0858, -0.0178), (0.07871, -0.87103, -0.48489, -0.00098))
def turned(q, v):
    """@return The way v, turned by the quaternion q."""
    x, y, z, w = q; t = (2 * (y * v[2] - z * v[1]), 2 * (z * v[0] - x * v[2]), 2 * (x * v[1] - y * v[0]))
    return (v[0] + w * t[0] + y * t[2] - z * t[1], v[1] + w * t[1] + z * t[0] - x * t[2], v[2] + w * t[2] + x * t[1] - y * t[0])

def person(s, name, at=(0, 0, 0), turn=0, parent=None, player=False, title=None, usable=None, **more):
    """Somebody: the figure and its animations, what stops others, the voice, and what the right hand holds."""
    clothes = {'ModelRenderer': {'model': Asset(f'Models/People/{name}.glb'), 'farModel': Asset(f'Models/People/{name}Far.glb'), 'farDistance': 10.0, 'drawDistance': 90.0},      # Beyond ten metres the simpler figure; beyond ninety none: people are most of what a street costs to draw.
               'ModelAnimation': {'clip': 'Idle', 'movesFrom': Asset('Models/People/Moves.glb'), 'blend': 0.22},
               'CapsuleCollider': {'radius': 0.27, 'height': 1.78, 'center': [0, 0.89, 0]}, 'G_Person': {'walk': WALKS.get(name, 'Walk'), **more}}
    if usable: clothes['G_Usable'] = usable
    if player: clothes['Character'] = {'stepHeight': 0.35, 'mass': 80.0, 'strength': 0.15, 'smooth': True}; clothes['G_Player'] = {}; clothes['Tags'] = {'tags': ['Player']}
    root = s.add(title or name, at, turn=turn, parent=parent, **clothes)
    shade(s, root, (0, 0.025, 0), (1.2, 1.0, 1.1), 28.0)
    hand = s.add('Hand', (0, 0, 0), parent=root, FollowJoint={'joint': 'RightHand'})
    for thing in ('Pistol', 'Tommy', 'Shotgun', 'Bat'): s.add(thing, HOLD[0], parent=hand, turn=HOLD[1], enabled=False, ModelRenderer={'model': Asset(f'Models/Weapons/{thing}.glb'), 'drawDistance': 60.0})
    if name.startswith(('Man', 'Lady')):       # Those of the street have an umbrella for the rain, a man a black one.
        cloth = 'Umbrella' if name.startswith('Man') else {'1': 'UmbrellaWine', '2': 'UmbrellaGreen', '3': 'Umbrella'}.get(name[4], 'UmbrellaWine')
        s.add('Umbrella', HOLD[0], parent=hand, turn=HOLD[1], enabled=False, ModelRenderer={'model': Asset(f'Models/Weapons/{cloth}.glb'), 'drawDistance': 80.0})
    s.add('Flash', tuple(a + b for a, b in zip(HOLD[0], turned(HOLD[1], (0.0, 0.03, 0.3)))), parent=hand, enabled=False, Light={'kind': 'Point', 'color': [255, 200, 120, 255], 'intensity': 4.0, 'range': 7.0})
    for child, clip in (('Step', 'step'), ('Shot', 'pistol'), ('Burst', 'tommy'), ('Blast', 'shotgun'), ('Blow', 'punch'), ('Swing', 'swing'), ('Reload', 'reload'), ('Empty', 'empty'), ('Voice', 'click')):
        s.add(child, (0, 1.2, 0), parent=root, AudioSource={'clip': Asset(f'Sounds/{clip}.wav'), 'is3D': True, 'volume': 0.8 if child != 'Step' else 0.35})
    return root

def burnt():
    """What a car is made of once it has burnt out: one black for the tin, the glass and the tyres alike."""
    import json
    from .project import ASSETS, sidecar, write_if_new
    path = ASSETS / 'Materials' / 'Burnt.cnamaterial'
    write_if_new(path, json.dumps({'formatVersion': 1, 'name': 'Burnt', 'diffuseColor': [0.012, 0.011, 0.01], 'metallic': 0.1, 'roughness': 0.95}, indent=2) + '\n'); sidecar(path, 'Material', 'CNA.MaterialImporter')

def shattered():
    """What the glass of a car is once a shot has gone through it: stars of cracks round the holes, and the holes."""
    import math, random
    import numpy as np
    from PIL import Image, ImageDraw
    from .pictures import store
    from .project import ASSETS, sidecar, write_if_new
    side = 256; im = Image.new('RGBA', (side, side), (26, 34, 34, 104)); d = ImageDraw.Draw(im); rng = random.Random(7)
    for cx, cy in ((44, 52), (150, 40), (226, 96), (96, 132), (190, 176), (40, 206), (128, 232)):      # A window is a quarter of this picture: each shows a star or two.
        rays = []
        for k in range(rng.randint(9, 13)):      # Cracks that run out from where it struck,
            a = 2 * math.pi * k / 11 + rng.uniform(-0.2, 0.2); long = rng.uniform(18, 56); mid = (cx + math.cos(a + rng.uniform(-0.15, 0.15)) * long * 0.5, cy + math.sin(a + rng.uniform(-0.15, 0.15)) * long * 0.5)
            end = (cx + math.cos(a) * long, cy + math.sin(a) * long); d.line([(cx, cy), mid, end], fill=(222, 232, 232, 235), width=2 if k % 3 == 0 else 1); rays.append((a, long))
        for ring in (0.28, 0.55):                # rings that join them,
            points = [(cx + math.cos(a) * long * ring, cy + math.sin(a) * long * ring) for a, long in rays]; d.line(points + points[:1], fill=(205, 218, 218, 190), width=1)
        d.ellipse((cx - 5, cy - 5, cx + 5, cy + 5), fill=(8, 10, 10, 30), outline=(235, 240, 240, 245))      # and the hole.
    store('Cars/shattered.png', np.asarray(im, float) / 255.0)
    path = ASSETS / 'Materials' / 'Shattered.cnamaterial'
    write_if_new(path, json.dumps({'formatVersion': 1, 'name': 'Shattered', 'diffuseColor': [1.0, 1.0, 1.0], 'metallic': 0.0, 'roughness': 0.08, 'alphaMode': 'BLEND', 'alpha': 1.0, 'doubleSided': True,
                                   'diffuseTexture': asset('Textures/Cars/shattered.png')}, indent=2) + '\n'); sidecar(path, 'Material', 'CNA.MaterialImporter')

def make(info):
    burnt(); shattered()
    for name, one in info.items():
        for tint in one['colours']: p = Prefab(f'Cars/{name}{tint}'); car(p, name, tint, one); p.write()
    for name in PEOPLE: p = Prefab(f'People/{name}'); person(p, name); p.write()
