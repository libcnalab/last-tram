"""The scenes one plays in: the town, somebody to be, the hour of the day, and the story's lines."""
import math
import numpy as np
from . import beasts, cards, city, country as lands, fringe, homestead, prefabs, props, story as tales, ui
from .scenes import Asset, Ref, Scene

HOURS = {
    # sky, its brightness, the sun's colour, strength and (yaw, pitch), ambient, fog colour, fog from and to, glow of windows and lamps, lamps a surface
    # By day most of a street lies in the shade of its houses: the sky must light that, or noon looks like dusk.
    'day': ('Day', 1.8, [255, 240, 214, 255], 5.6, (-40, -52), [112, 106, 96, 255], [176, 190, 204, 255], 140, 900, 0.0, 1),
    'overcast': ('Overcast', 1.4, [220, 226, 235, 255], 1.2, (-60, -60), [112, 114, 118, 255], [150, 156, 162, 255], 40, 420, 0.25, 1),
    'dusk': ('Dusk', 0.8, [255, 150, 90, 255], 1.6, (-110, -12), [60, 56, 70, 255], [150, 110, 100, 255], 60, 600, 1.0, 4),
    'night': ('Night', 0.35, [120, 140, 190, 255], 0.22, (-30, -50), [16, 18, 26, 255], [14, 16, 22, 255], 30, 380, 1.6, 5),
}
def scene(name, hour='day', at=(130.0, 0.2, 289.6), turn=180, town=True, cars=10, walkers=14, police=0.1, story=None, **game):
    """@param at Where the player stands. @param story The lines of the scene's Sequence. @return The scene and the player."""
    sky, bright, colour, strength, sun, ambient, fog, start, end, glow, lamps = HOURS[hour]
    s = Scene(name, ambientColor=ambient, environmentMap=Asset(f'Textures/Sky/{sky}.cnaenv'), environmentIntensity=bright, fogEnabled=True, fogFromSky=1.0, fogColor=fog, fogStart=start, fogEnd=end,
              shadowDistance=60.0, lightsPerSurface=lamps, glow=glow)
    s.add('Sun', (0, 50, 0), turn=sun, Light={'kind': 'Directional', 'color': colour, 'intensity': strength})
    ui.hud(s, time=hour, scene=f'Scenes/{name}.cnascene', **game)
    player = prefabs.person(s, 'Emil', at, turn, player=True)
    s.add('Camera', (at[0], at[1] + 2, at[2] + 4), Camera={'projection': 'Perspective', 'fieldOfView': 58, 'nearPlane': 0.15, 'farPlane': 2500.0, 'clearColor': fog}, AudioListener={}, G_FollowCamera={'target': player})
    # One world: the town, and the land north of it that its streets lead out into.
    s.add('City', SceneInclude={'scene': 'Scenes/City.cnascene'}); s.add('Country', SceneInclude={'scene': 'Scenes/Land.cnascene'})
    if town:
        s.add('Traffic', G_Traffic={'cars': cars, 'walkers': walkers, 'police': police})
        s.add('Town Sound', AudioSource={'clip': Asset('Sounds/night.wav' if hour == 'night' else 'Sounds/town.wav'), 'playOnAwake': True, 'loop': True, 'volume': 0.5, 'group': 'Ambience'})
    s.add('Music', AudioSource={'clip': Asset('Music/drive.wav'), 'playOnAwake': True, 'loop': True, 'volume': 0.28, 'group': 'Music'})
    # Out of it one hears the wind and the birds, not the town: the game lets the one die away as the other comes up.
    if town: s.add('Country Sound', AudioSource={'clip': Asset('Sounds/country.wav'), 'loop': True, 'volume': 0.0, 'group': 'Ambience'})
    # And the tune of each ward of the town, which the game brings up where one is and lets the others die away.
    if town:
        for k, (_, tune) in enumerate(city.WARDS): s.add(f'Quarter Music {k}', AudioSource={'clip': Asset(f'Music/ward_{tune}.wav'), 'loop': True, 'volume': 0.0, 'group': 'Music'})
    s.add('Trouble', AudioSource={'clip': Asset('Music/trouble.wav'), 'loop': True, 'volume': 0.5, 'group': 'Music'})
    if story is not None: s.add('Story', Sequence={'script': tales.spoken(s, story), 'autoStart': False})
    return s, player

INFO = {}
def car(s, model, tint, title, at, heading):
    """A car that stands in the scene from the beginning. @param heading Degrees: 0 looks north, 90 west, -90 east."""
    return prefabs.car(s, model, tint, INFO[model], (at[0], 0.06, at[1]), heading, title=title)

def camera(s, name, at, towards, view=45.0):
    """A camera of the story: where it stands and what it looks at."""
    dx, dy, dz = (towards[i] - at[i] for i in range(3)); yaw = math.degrees(math.atan2(-dx, -dz)); pitch = math.degrees(math.atan2(dy, math.hypot(dx, dz)))
    return s.add(name, at, turn=(yaw, pitch), Camera={'projection': 'Perspective', 'fieldOfView': view, 'nearPlane': 0.15, 'farPlane': 2500.0, 'isPrimary': False})
def mark(s, name, x, z, heading=0, y=0.2): return s.add(name, (x, y, z), turn=heading)
def figure(s, who, title, x, z, heading=0, usable=None, **more): return prefabs.person(s, who, (x, 0.2, z), heading, title=title, usable=usable, keep=True, **more)

def mission1(name='Mission1', by_itself=False, **more):
    """The Last Tram: how Emil Harker came to drive for Mr. Marchetti.

    @param by_itself For a test: what asks for the player's skill is done for them, so that all the lines are run."""
    s, player = scene(name, 'night', **more, at=(571.0, 0.2, 262.0), turn=140, cars=7, walkers=8, police=0.0, title='', next='Scenes/Mission2.cnascene', story='''
hold
fade out 0
camera "Cam Sky"
wait 0.4
fade in 2
say Emil38 "You ask how a man gets into that kind of work, Miss Lindqvist. He doesn't. It comes and gets him."
say Emil38 "Nineteen thirty-one. I mended streetcars for the Port Merrow Street Railway. Nights. Forty cents an hour."
camera "Cam Depot"
say Emil38 "The last car was in at a quarter past one. I had my hand on the yard lamp when I heard the tyres."
sound "Crash Sound"
wait 0.7
label meet
camera "Cam Three"
say Nico "You! You work here? Is that heap yours?"
say Emil "It runs."
say Leo "Then you drive it. Now. The Blue Heron, on Orpheum Street."
say Emil "And if I'd rather not?"
say Nico "Then they shoot three of us instead of two, friend. Look up the street."
camera Camera
free
label drive
checkpoint drive
title "The Last Tram"
goal "Get into your car."
mark Start
incar Start
seat Nico Start
seat Leo Start back
seat G1 Chaser wheel
seat G2 Chaser
chase Chaser Player
goal "Drive to the Blue Heron. Rourke's men are behind you."
mark HeronGate
say Leo "West on Orpheum Street, under the elevated. Don't stop for anything."
near Player HeronGate 16
label fight
checkpoint fight
unmark
unseat Nico
unseat Leo
put Nico "N gate"
put Leo "L gate"
arm Nico Pistol
mind Nico Guard
arm Leo Shotgun
mind Leo Guard
unseat G1
unseat G2
put Chaser ChaserStop
put G1 "G1 stop"
put G2 "G2 stop"
arm G1 Pistol
arm G2 Tommy
mind G1 Attack
mind G2 Attack
arm T3 Pistol
arm T4 Pistol
mind T3 Attack
mind T4 Attack
give Pistol 35
say Leo "Here. It's loaded. Point it at them, not at me."
goal "Rourke's men are on the avenue. Stop them."
dead Rivals
label police
checkpoint police
goal ""
say Nico "That will bring every badge in the Ninth. Get clear, lose them, and come back by the yard gate."
mind Nico Stand
mind Leo Stand
enable Law1
enable Law2
enable "Cop A"
enable "Cop B"
seat "Cop A" Law1 wheel
seat "Cop B" Law2 wheel
patrol Law1
patrol Law2
wanted 2
goal "Lose the police."
lose
label back
checkpoint back
goal "Go back to the Blue Heron, by the yard gate."
mark HeronYard
near Player HeronYard 9
unmark
goal ""
hold
unseat Emil
put Emil "E yard"
camera "Cam Yard"
say Marchetti "So you are the mechanic. Nico tells me you drove as if the Devil owed you money."
say Emil "I drove like a man who wanted to see the morning, sir."
say Marchetti "It is the same thing. Fifty dollars. And there is a car in my garage that coughs. Come tomorrow."
say Clara "He means it kindly, Mr. Harker. Mostly."
camera "Cam Sky"
say Emil38 "Fifty dollars was six weeks at the depot. I told myself I would take it just the once."
pay 50
camera Camera
free
done 1
''')
    if by_itself:
        story = next(e for e in s.entities if e['name'] == 'Story')['components']['CNA.Sequence']
        for line, more_ in (('mark Start', 'put Emil "At drive"'), ('incar Start', 'put Start "Car at gate"'), ('give Pistol 35', 'kill G1 G2 T3 T4'), ('wanted 2', 'wanted 0'), ('mark HeronYard', 'unseat Emil\nput Emil HeronYard')):
            assert line + '\n' in story['script'], line
            story['script'] = story['script'].replace(line + '\n', line + '\n' + more_ + '\n')
        mark(s, 'Car at gate', 181.41, 318.0, 180, 0.06)
    # The yard of the depot.
    car(s, 'Marlow', 'Blue', 'Start', (578.0, 262.5), 90); wreck = car(s, 'Lark', 'Cream', 'Wreck', (566.0, 247.0), -60); s.entities[[e['id'] for e in s.entities].index(str(wreck))]['components']['LastTram.Car']['health'] = 18.0
    figure(s, 'Nico', 'Nico', 569.6, 259.6, -20, faction='Friends'); figure(s, 'Leo', 'Leo', 568.6, 261.2, -50, faction='Friends', accuracy=0.6)
    s.add('Crash Sound', (566, 1, 247), AudioSource={'clip': Asset('Sounds/crash.wav'), 'volume': 1.0})
    camera(s, 'Cam Sky', (420.0, 46.0, 470.0), (330.0, 10.0, 250.0), 50); camera(s, 'Cam Depot', (557.0, 2.6, 270.0), (570.0, 1.4, 252.0), 48); camera(s, 'Cam Three', (573.6, 1.62, 265.0), (570.0, 1.45, 260.6), 42)
    mark(s, 'At drive', 576.6, 264.9, 20)
    # Those who come after them.
    car(s, 'Regent', 'Black', 'Chaser', (548.13, 172.0), 180)
    figure(s, 'Gunman1', 'G1', 544.5, 172.0, 0, faction='Rivals', accuracy=0.4); figure(s, 'Gunman2', 'G2', 544.5, 174.0, 0, faction='Rivals', accuracy=0.35)
    # Before the Blue Heron: the gate of its yard is on the avenue.
    mark(s, 'HeronGate', 180.0, 319.9); mark(s, 'At fight', 179.0, 320.0, -90); mark(s, 'At police', 179.0, 320.0, -90); mark(s, 'At back', 179.0, 320.0, -90)
    mark(s, 'N gate', 177.2, 317.6, -40); mark(s, 'L gate', 177.4, 322.4, -120)
    mark(s, 'ChaserStop', 181.41, 296.0, 180, 0.06); mark(s, 'G1 stop', 185.6, 297.5, 180); mark(s, 'G2 stop', 179.0, 300.0, 180)
    car(s, 'Marlow', 'Black', 'Ambush', (188.3, 338.0), 0); figure(s, 'Gunman3', 'T3', 190.6, 337.0, 0, faction='Rivals', accuracy=0.35); figure(s, 'Gunman1', 'T4', 190.9, 340.5, 0, faction='Rivals', accuracy=0.3)
    car(s, 'Lark', 'Red', 'Spare', (178.4, 309.0), 180)
    for name, cop, at, heading in (('Law1', 'Cop A', (181.41, 236.0), 180), ('Law2', 'Cop B', (262.0, 282.85), 90)):
        patrol = car(s, 'Patrol', 'Black', name, at, heading); s.entities[[e['id'] for e in s.entities].index(str(patrol))]['enabled'] = False
        one = figure(s, 'Cop1' if cop == 'Cop A' else 'Cop2', cop, at[0] + 3.0, at[1], 0, faction='Police', arm='Fists'); s.entities[[e['id'] for e in s.entities].index(str(one))]['enabled'] = False
    # The yard behind the bar.
    mark(s, 'HeronYard', 150.0, 318.5); mark(s, 'E yard', 136.2, 317.4, 75)
    figure(s, 'Marchetti', 'Marchetti', 132.6, 316.4, -100, idle='Talk'); figure(s, 'Clara', 'Clara', 133.4, 313.4, -130)
    camera(s, 'Cam Yard', (138.6, 1.6, 320.2), (133.2, 1.45, 315.6), 40)
    s.write()

def menu():
    """What one sees first: the avenue at dusk, and the pages of the menu over it."""
    sky, bright, colour, strength, sun, ambient, fog, start, end, glow, lamps = HOURS['dusk']
    s = Scene('Menu', ambientColor=ambient, environmentMap=Asset(f'Textures/Sky/{sky}.cnaenv'), environmentIntensity=bright, fogEnabled=True, fogFromSky=1.0, fogColor=fog, fogStart=start, fogEnd=end, shadowDistance=60.0, lightsPerSurface=lamps, glow=glow)
    s.add('Sun', (0, 50, 0), turn=sun, Light={'kind': 'Directional', 'color': colour, 'intensity': strength})
    view = camera(s, 'Camera', (177.6, 2.2, 262.0), (187.0, 2.2, 295.0), 52); s.entities[-1]['components']['CNA.Camera']['isPrimary'] = True; s.entities[-1]['components']['CNA.AudioListener'] = {}
    # Where the camera stands for the pages of the menu, and for the album of cars, whose stage is the quay.
    camera(s, 'Street View', (177.6, 2.2, 262.0), (187.0, 2.2, 295.0), 52); camera(s, 'Album View', (300.0, 1.75, 446.0), (311.0, 1.35, 441.0), 52)
    stage = s.add('Stage', (308.2, 0.0, 444.3), enabled=False)
    # The sun is behind it: a lamp for the side one looks at, and what little shade there is under a car.
    s.add('Stage Lamp', (-5.5, 3.6, -1.2), parent=stage, Light={'kind': 'Point', 'color': [255, 226, 190, 255], 'intensity': 5.0, 'range': 15.0})
    s.add('City', SceneInclude={'scene': 'Scenes/City.cnascene'}); s.add('Traffic', G_Traffic={'cars': 8, 'walkers': 12, 'police': 0.0})
    s.add('Town Sound', AudioSource={'clip': Asset('Sounds/town.wav'), 'playOnAwake': True, 'loop': True, 'volume': 0.25, 'group': 'Ambience'})
    s.add('Music', AudioSource={'clip': Asset('Music/theme.wav'), 'playOnAwake': True, 'loop': True, 'volume': 0.6, 'group': 'Music'})
    ui.menu(s); s.write()

def trains(s, land):
    """What runs on the railway, each car a thing of its own which the game puts in its place on the line; and the crossing on Shore Road."""
    from . import railway
    rails = s.add('Railway')
    for number, (name, cars, _, _, _) in enumerate(railway.TRAINS):
        for k, (kind, behind) in enumerate(zip(cars, railway.places(cars)[0])):
            long = railway.CARS[kind]; engine = kind == 'Engine'
            one = s.add(f'{name} {k}', (0, -60, 0), parent=rails, ModelRenderer={'model': Asset(f'Models/Rail/{kind}.glb'), 'drawDistance': 900.0}, BoxCollider={'size': [2.8, 3.0, round(long - 0.5, 2)], 'center': [0, 2.1, 0]},
                        G_Rolling={'train': number, 'behind': round(behind, 2), 'half': round(long * 0.36, 2), 'engine': engine})
            if engine:
                for axle, z in enumerate((-1.75, 0.0, 1.75)): s.add(f'Axle {axle}', (0, 0.74, z), parent=one, ModelRenderer={'model': Asset('Models/Rail/Drivers.glb'), 'drawDistance': 250.0, 'castShadows': False})
                s.add('Rods', (0, 0.74, 0), parent=one, ModelRenderer={'model': Asset('Models/Rail/Rods.glb'), 'drawDistance': 250.0, 'castShadows': False})
                s.add('Smoke', (0, 4.3, -3.45), parent=one, ParticleEmitter={'rate': 34.0, 'lifetime': 5.0, 'speed': 3.4, 'angle': 9.0, 'startSize': 1.1, 'endSize': 5.2, 'startColor': [58, 56, 56, 190], 'endColor': [150, 150, 152, 0], 'gravityScale': -0.05, 'maximum': 175})
                s.add('Steam', (0, 2, 0), parent=one, AudioSource={'clip': Asset('Sounds/steam.wav'), 'loop': True, 'is3D': True, 'volume': 0.0}); s.add('Whistle', (0, 3, 0), parent=one, AudioSource={'clip': Asset('Sounds/steamwhistle.wav'), 'is3D': True, 'volume': 1.0})
                s.add('Lamp', (0, 3.2, -4.6), parent=one, Light={'kind': 'Spot', 'color': [255, 230, 180, 255], 'intensity': 5.0, 'range': 60.0, 'innerAngle': 12.0, 'outerAngle': 26.0, 'drawDistance': 260.0})
            elif k in (3, 6): s.add('Steam', (0, 1, 0), parent=one, AudioSource={'clip': Asset('Sounds/train.wav'), 'loop': True, 'is3D': True, 'volume': 0.0})
    # The crossing: a post on the right of whoever comes, before the rails, and from its arm the disc.
    line = land.rails; p, y, way = line.at(line.crossing); i = line.road_at; road = land.path[i + 1] - land.path[i - 1]; road = road / np.linalg.norm(road); ox, oz = lands.OX, lands.OZ
    here = s.add('Level Crossing', (p[0] + ox, y, p[1] + oz), G_LevelCrossing={})
    for k, d in enumerate((road, -road)):
        right = np.array((-d[1], d[0])); q = p - d * 6.5 + right * (lands.ROAD / 2 + 1.5); turn = math.degrees(math.atan2(-d[0], -d[1]))      # Its boards look at who comes.
        local = lambda up, side=0.0: (q[0] + right[0] * side - p[0], up, q[1] + right[1] * side - p[1])
        s.add(f'Post {k}', local(land.height(*q) - y), parent=here, turn=turn, ModelRenderer={'model': Asset('Models/Rail/CrossingPost.glb'), 'drawDistance': 300.0}, BoxCollider={'size': [0.24, 4.2, 0.24], 'center': [0, 2.1, 0]})
        s.add(f'Disc {k}', local(land.height(*q) - y + 2.8, -0.9), parent=here, turn=turn, ModelRenderer={'model': Asset('Models/Rail/CrossingDisc.glb'), 'drawDistance': 300.0}); s.add(f'Lamp {k}', local(land.height(*q) - y + 2.0, -0.9), parent=here, enabled=False, Light={'kind': 'Point', 'color': [255, 40, 24, 255], 'intensity': 1.6, 'range': 9.0, 'drawDistance': 160.0})
    s.add('Bell', (0, 3, 0), parent=here, AudioSource={'clip': Asset('Sounds/crossingbell.wav'), 'loop': True, 'is3D': True, 'volume': 0.8})

def land_scene():
    """The land north of the town, as a scene that the others take in: its ground, its roads, what grows and stands on it, and what stops things."""
    land = lands.make(); s = Scene('Land'); ground = s.add('Land', (lands.OX, 0.0, lands.OZ))
    for model in land.models:
        near = {'drawDistance': fringe.FAR} if model.startswith('Fringe') else {}      # The ragged edges of what grows: only where one can see them.
        s.add(model, land.fringes.get(model, (0, 0, 0)), parent=ground, ModelRenderer={'model': Asset(f'Models/Country/{model}.glb'), 'castShadows': model in ('Poles', 'RoadBridge') or model.startswith('Woods'), **({'shadowModel': Asset(f'Models/Country/{model}Shade.glb'), 'receiveShadows': False} if model.startswith('Woods') else {}), **({'waves': 0.8} if model.startswith('Lake') and model != 'LakeBeyond' else {}), **near})
    things = s.add('Things', parent=ground)
    for k, (kind, tx, ty, tz, turn, size, solid) in enumerate(land.things):
        if kind.startswith('#'): s.add(kind[1:], (tx, ty, tz), parent=things, turn=turn, ModelRenderer={'model': Asset(f'Models/Country/{kind[1:]}.glb'), 'drawDistance': 900.0}); continue
        model, box, far = props.KINDS[kind]
        s.add(f'{kind} {k}', (tx, ty, tz), parent=things, turn=turn, scale=size, ModelRenderer={'model': Asset(model), 'drawDistance': far, 'castShadows': far < 400 or solid or 'shadowModel' in cards.afar(model), **cards.afar(model)})
    s.add('Solid', parent=ground, ModelCollider={'model': Asset('Models/Country/Solid.glb')})
    # Where petrol is sold out there, who stands about, and the light on the point of the lake. In the world's own measure.
    shops = s.add('Country Services')
    for k, (kind, x, y, z, reach) in enumerate(land.services): s.add(f'{kind} out {k}', (x, y + 0.1, z), parent=shops, G_Service={'kind': kind, 'reach': reach})
    folk = s.add('Country Folk')
    for k, ((x, y, z, heading), who, idle) in enumerate(land.folk): prefabs.person(s, who, (x, y + 0.12, z), heading, parent=folk, title=f'Countryman {k}', mind='Stand', idle=idle)
    for k, ((x, y, z, heading), (dx, dy, dz), who) in enumerate(land.walkers): prefabs.person(s, who, (x, y + 0.12, z), heading, parent=folk, title=f'Walker {k}', mind='Pace', paceTo=[round(dx, 2), 0.0, round(dz, 2)])
    herd = s.add('Beasts')
    for k, (kind, skin, (x, y, z, heading), reach) in enumerate(land.beasts): beasts.put(s, kind, (x, y, z), heading, herd, f'{kind} {sum(one[0] == kind for one in land.beasts[:k])}', skin, 0.94 + 0.03 * (k % 5) if kind in beasts.BOX else 1.0, reach=reach)
    rails = s.add('Fences', G_Fence={key: Asset(f'Models/Props/{name}.glb') for key, name in (('rail', 'Rail'), ('post', 'Post'), ('slat', 'Slat'), ('pale', 'Pale'), ('corner', 'PalePost'))})
    for k, (kind, x, y, z, heading, pitch, size) in enumerate(land.spans):
        long, tall = homestead.SPAN.get(kind, 0.12), 1.0 if kind.startswith('Pale') else 1.25
        s.add(f'{"Post" if kind == "PalePost" else kind} {k}', (x, y, z), parent=rails, turn=(heading, pitch), scale=(1.0, 1.0, size), enabled=False, Layer={'layer': 'Fence'},      # The game shows those that are near.
              ModelRenderer={'model': Asset(f'Models/Props/{kind}.glb'), 'drawDistance': 280.0}, BoxCollider={'size': [0.12, tall - 0.3, long], 'center': [0, (tall + 0.3) / 2, 0.0 if long < 1 else -long / 2]})      # What is lower goes under it: hens, and a dog.
    s.add('Snap', parent=rails, AudioSource={'clip': Asset('Sounds/snap.wav'), 'is3D': True, 'volume': 1.0})
    trains(s, land)
    # What grows, blade by blade: a square of patches that the game sets out round whoever looks.
    names = {'grass': 'MeadowGrass', 'flowers': 'MeadowFlowers', 'wheat': 'MeadowWheat', 'fern': 'MeadowFern', 'reeds': 'MeadowReeds', 'laid': 'MeadowLaid'}
    field = s.add('Meadow', G_Meadow={key: Asset(f'Models/Props/{name}.glb') for key, name in names.items()})
    for k in range(13 * 13): s.add(f'Patch {k}', (0, -80, 0), parent=field, ModelRenderer={'model': Asset('Models/Props/MeadowGrass.glb'), 'castShadows': False})
    for k, (x, y, z, heading, up) in enumerate(land.turning):
        pump = s.add(f'Wind Pump {k}', (x, y + up, z), turn=heading, ModelRenderer={'model': Asset('Models/Props/Vane.glb'), 'drawDistance': 500.0})
        s.add(f'Wind Wheel {k}', (0, 0, 0), parent=pump, ModelRenderer={'model': Asset('Models/Props/Sails.glb'), 'drawDistance': 500.0}, G_WindPump={})
    for k, (x, y, z) in enumerate(land.lights): s.add(f'Beacon {k}', (x, y, z), Light={'kind': 'Point', 'color': [255, 236, 190, 255], 'intensity': 5.0, 'range': 60.0, 'drawDistance': 1500.0})
    s.write()

def country(name='Country', hour='day', at=None, story=None, **game):
    """A scene that begins in the land north of the town. @param at Where one stands: x, y, z and the heading. @return The scene and the land."""
    land = lands.make(); x, y, z, heading = at or land.marks['start']
    s, _ = scene(name, hour, at=(x, y + 0.3, z), turn=heading + 180, town=False, story=story or '''
title "North of Port Merrow"
goal "The road goes round the lake. Shore Road, they call it. Every road south of it comes to the town."
''', **game)
    s.environment['fogStart'] = 180; s.environment['fogEnd'] = 1500 if hour == 'day' else 700; s.environment['shadowDistance'] = 80.0
    s.add('Wind', AudioSource={'clip': Asset('Sounds/harbour.wav'), 'playOnAwake': True, 'loop': True, 'volume': 0.4, 'group': 'Ambience'})
    return s, land

def shore_road():
    s, land = country(freeRide=True); weather(s, 'day')
    s.add('Traffic', G_Traffic={'cars': 14, 'walkers': 20, 'police': 0.1})      # For the town, when one drives down to it; and for the road round the lake.
    cx, cy, cz, ch = land.marks['car']; prefabs.car(s, 'Comet', 'Silver', INFO['Comet'], (cx, cy + 0.25, cz), ch, title='Start')
    s.write()

def mission2(name='Mission2', by_itself=False, **more):
    """A Cup of Rye: the first of the month, three calls with Nico, and what Rourke's men do to a window."""
    s, player = scene(name, 'overcast', **more, at=(136.2, 0.2, 317.4), turn=75, cars=18, walkers=30, police=0.12, title='', next='Scenes/Tale3.cnascene', story='''
hold
camera "Cam Yard"
fade out 0
wait 0.3
fade in 1.5
say Emil38 "I went back the next day. Of course I did. The car in the garage coughed because somebody had put sugar in it."
say Emil38 "By the first of the month I had my own key to the yard, and Mr. Crane had a list for me."
say Silas "Three calls, Mr. Harker. The bakery on Union Street, the tailor by the park, the druggist on the avenue."
say Emil "And if they'd rather not pay?"
say Silas "They always pay. Nico goes along to count."
say Nico "And to see you don't stop for coffee."
camera Camera
free
label start
checkpoint start
title "A Cup of Rye"
goal "Get into the car in the yard."
mark Start
incar Start
seat Nico Start
goal "Drive to Winters Bakery on Union Street. Mind the police: they fine a man for speeding."
mark Baker
near Player Baker 14
goal "Get out and collect from Mr. Winters."
wait for baker
goal ""
say Baker "Forty, same as always. Tell Mr. Marchetti the flour went up again."
say Nico "Tell him yourself, Winters. He likes a man who speaks up."
pay 40
label tailor
checkpoint tailor
goal "Drive to Rosen the tailor, across from the park."
mark Tailor
near Player Tailor 14
goal "Collect from Mr. Rosen."
wait for tailor
goal ""
say Tailor "It is in the envelope. I had it ready on Tuesday. You may tell him it was ready on Tuesday."
say Emil "I'll tell him."
say Tailor "And that suit of yours wants pressing, young man."
pay 40
label druggist
checkpoint druggist
goal "Drive to Doyle's Drugs on the avenue."
mark Druggist
near Player Druggist 16
unmark
hold
camera "Cam Doyle"
enable R1
enable R2
sound "Glass Sound"
say Thug "Mr. Rourke says this block buys its insurance from him now, Doyle!"
say Druggist "For the love of God, not the window!"
say Nico "Rourke's boys. On our street. Take this, mechanic, and don't be gentle."
camera Camera
free
give Bat
arm R1 Bat
arm R2 Bat
mind R1 Attack
mind R2 Attack
goal "Drive Rourke's men off."
dead R1 R2
goal "See to Mr. Doyle."
wait for druggist
goal ""
say Druggist "Fifty. And ten on top, for the window they didn't get to finish."
say Nico "Keep the ten, Doyle. Buy a bigger lock."
pay 50
label home
checkpoint home
goal "Drive back to the Blue Heron."
mark HeronYard
near Player HeronYard 9
unmark
goal ""
hold
unseat Emil
put Emil "E yard"
camera "Cam Yard"
say Silas "A hundred and thirty. Correct. And Doyle's window?"
say Emil "Rourke's boys. They won't be back."
say Marchetti "They will be back. That is the trouble with Declan Rourke. He does not know when a street is not his."
say Emil38 "He paid me thirty dollars for the morning. I had stopped telling myself it was just the once."
pay 30
camera Camera
free
done 2
''')
    if by_itself:
        story = next(e for e in s.entities if e['name'] == 'Story')['components']['CNA.Sequence']
        for line, more_ in (('mark Start', 'put Emil "At car"'), ('mark Baker', 'unseat Emil\nput Emil "At baker"'), ('mark Tailor', 'put Emil "At tailor"'), ('mark Druggist', 'put Emil "At druggist"'), ('give Bat', 'kill R1 R2'), ('mark HeronYard', 'put Emil HeronYard')):
            assert line + '\n' in story['script'], line
            story['script'] = story['script'].replace(line + '\n', line + '\n' + more_ + '\n')
    # The yard of the Blue Heron, where the day begins and ends.
    car(s, 'Marlow', 'Blue', 'Start', (152.0, 319.6), -90)
    mark(s, 'HeronYard', 150.0, 318.5); mark(s, 'E yard', 136.2, 317.4, 75); mark(s, 'At start', 136.2, 317.4, 75); mark(s, 'At home', 179.0, 320.0, -90); mark(s, 'At car', 151.7, 317.3, 180)
    figure(s, 'Silas', 'Silas', 133.0, 316.6, -100, idle='Talk'); figure(s, 'Marchetti', 'Marchetti', 131.6, 314.2, -120); figure(s, 'Nico', 'Nico', 134.6, 319.4, -60, faction='Friends')
    camera(s, 'Cam Yard', (138.8, 1.6, 320.4), (133.4, 1.45, 316.2), 40)
    # The three who pay. Each stands before his shop, and using him is asking for the money.
    ask = lambda signal: {'prompt': 'Collect', 'signal': signal, 'reach': 2.6, 'once': True}
    figure(s, 'Man3', 'Baker', 411.7, 133.6, 0, usable=ask('baker'), idle='Wait'); mark(s, 'At baker', 411.7, 135.4, 180); mark(s, 'At tailor', 176.4, 107.0, -90); mark(s, 'At druggist', 176.6, 180.0, -90)
    figure(s, 'Man5', 'Tailor', 174.5, 107.0, 90, usable=ask('tailor'), idle='Wait')
    figure(s, 'Man6', 'Druggist', 174.5, 180.0, 90, usable=ask('druggist'), idle='Sad')
    for title, who, z in (('R1', 'Gunman3', 176.6), ('R2', 'Gunman2', 183.4)):
        one = figure(s, who, title, 176.2, z, 90 if title == 'R1' else 60, faction='Rivals', arm='Bat', mind='Stand'); s.entities[[e['id'] for e in s.entities].index(str(one))]['enabled'] = False
    s.add('Glass Sound', (174, 1.5, 180), AudioSource={'clip': Asset('Sounds/glass.wav'), 'volume': 1.0}); camera(s, 'Cam Doyle', (181.5, 1.7, 186.5), (175.0, 1.4, 180.0), 44)
    car(s, 'Marlow', 'Black', 'Theirs', (178.44, 171.0), 180)
    s.write()

UNDER_CLOUDS = {     # What the light is like where it rains: how bright the sky, the sun behind it, the windows and lamps, and the haze.
    'day': dict(brightness=0.62, sun=0.35, glow=0.45, haze=[122, 130, 138, 255]), 'dusk': dict(brightness=0.3, sun=0.3, glow=1.1, haze=[74, 74, 82, 255]), 'night': dict(brightness=0.05, sun=0.2, glow=1.6, haze=[14, 16, 20, 255])}
def weather(s, hour, kind='Asked', **more):
    """@param kind Rain, Changeable or Fair; Asked for what whoever plays has chosen for a free ride."""
    here = s.add('Weather', G_Weather={'kind': kind, 'clouds': Asset('Textures/Sky/Overcast.cnaenv'), **UNDER_CLOUDS[hour], **more})
    s.add('Drops', (0, -60, 0), parent=here, ParticleEmitter={'texture': Asset('Sprites/rain.png'), 'rate': 0.0, 'maximum': 1000, 'lifetime': 0.75, 'speed': -15.0, 'angle': 3.0, 'area': [28.0, 0.0, 28.0], 'variation': 0.25,
                                                                'startSize': 0.4, 'endSize': 0.4, 'startColor': [205, 214, 228, 105], 'endColor': [205, 214, 228, 65]})
    s.add('Splashes', (0, -60, 0), parent=here, ParticleEmitter={'texture': Asset('Sprites/splash.png'), 'rate': 0.0, 'maximum': 120, 'lifetime': 0.2, 'speed': 0.25, 'angle': 5.0, 'variation': 0.4,
                                                                   'startSize': 0.05, 'endSize': 0.14, 'startColor': [214, 222, 234, 130], 'endColor': [214, 222, 234, 0]})
    s.add('Rain Sound', parent=here, AudioSource={'clip': Asset('Sounds/rain.wav'), 'playOnAwake': True, 'loop': True, 'volume': 0.0, 'group': 'Ambience'})
    s.add('Thunder', parent=here, AudioSource={'clip': Asset('Sounds/thunder.wav'), 'volume': 0.8, 'group': 'Ambience'})

def free_ride():
    for hour in ('day', 'night'):
        s, _ = scene('FreeRide' if hour == 'day' else 'FreeRideNight', hour, at=(136.0, 0.2, 291.9), turn=-80, cars=24 if hour == 'day' else 12, walkers=40 if hour == 'day' else 16, freeRide=True, title='Port Merrow, 1931', story='''
goal "The town is yours, and the roads north of it. Take a car, or walk."
give Pistol 28
arm Emil Fists
note "Your pistol is in your pocket: {Holster} draws it. A gun in the hand, where an officer sees it, is an arrest." 9
''')
        weather(s, hour); car(s, 'Marlow', 'Maroon', 'Start', (123.0, 289.72), -90)
        # Three that are worth looking for: in the yard of the Heron, in the yard of the depot, and on the quay.
        car(s, 'Ardent', 'Silver', 'Special 1', (146.0, 322.0), 90); car(s, 'Vandal', 'Flame', 'Special 2', (590.0, 262.0), 180); car(s, 'Brannock', 'Red', 'Special 3', (420.0, 436.0), 90)
        s.write()
    # The other free ride: for whoever has come to the end of the story. No police; three things to do, each paid with a car.
    s, _ = scene('FreeRideExtreme', 'dusk', at=(136.0, 0.2, 291.9), turn=-80, cars=24, walkers=40, police=0.0, freeRide=True, extreme=True, title='Free Ride Extreme', story='''
goal "Free Ride Extreme."
give Pistol 70
give Tommy 150
arm Emil Fists
note "No police. Three fares, two cars of the mob, a hundred miles an hour: each is paid with a car." 10
''')
    car(s, 'Cab', 'Yellow', 'Start', (123.0, 289.72), -90); s.write()
    s, _ = scene('Dev/Signal', 'day', at=(176.0, 0.2, 293.0), turn=140, cars=24, walkers=40); s.write()
    s, _ = scene('Dev/Rail', 'day', at=(557.0, 0.2, 251.0), turn=-90, cars=4, walkers=6); s.write()
    s, _ = scene('Dev/Exit', 'day', at=(city.street_x(5) + 6.0, 0.2, 34.0), turn=0, cars=10, walkers=10, story='seat Player Start wheel\n'); car(s, 'Calder', 'Grey', 'Start', (city.street_x(5) + city.LANE, 30.0), 0); s.write()
    s, _ = scene('Dev/Fast', 'day', at=(24.0, 0.2, city.street_z(2) + 8.0), turn=90, cars=0, walkers=0, story='seat Player Start wheel\n'); car(s, 'Brannock', 'Red', 'Start', (20.0, city.street_z(2) + city.LANE), -90); s.write()
    s, _ = scene('Dev/Bridge', 'day', at=(city.street_x(city.RIVER) - 14.0, 0.2, city.street_z(2) + 9.0), turn=75, cars=24, walkers=30); s.write()
    s, _ = scene('Dev/Inside', 'day', at=(229.0, 0.2, 219.0), turn=90, cars=8, walkers=12, story='wait 0.3\nboard tram\n'); s.write()
    s, _ = scene('Dev/Drive', 'day', at=(130.0, 0.2, 291.9), cars=10, walkers=14, story='seat Player Start wheel\n')
    car(s, 'Marlow', 'Maroon', 'Start', (123.0, 289.72), -90); s.write()

def intro():
    """What the game begins with, and what the menu shows to whoever asks for it again: the town at dusk from over the
    water, along the river, over its roofs, under the elevated, and up over all of it; the menu's own music under it,
    which goes on into the menu. Enter or Escape goes there at once."""
    s, _ = scene('Intro', 'dusk', at=(60.0, 0.2, 300.0), cars=18, walkers=30, police=0.05, title='', skipTo='Scenes/Menu.cnascene', quarterMusic=False, story='''
hold
fade out 0
camera "Cam Fly"
fade in 2.5
title "Port Merrow, 1931"
move "Cam Fly" to "Fly 1" in 14
fade out 0.8
camera "Cam River"
fade in 0.8
move "Cam River" to "River 1" in 12
fade out 0.8
camera "Cam Roofs"
fade in 0.8
move "Cam Roofs" to "Roofs 1" in 13
fade out 0.8
camera "Cam Street"
fade in 0.8
move "Cam Street" to "Street 1" in 11
fade out 0.8
camera "Cam Rise"
fade in 0.8
title "Last Tram"
move "Cam Rise" to "Rise 1" in 12
fade out 2
leave Scenes/Menu.cnascene 0.5
''')
    # The music of the menu, and as loud as there: the same voice goes on when the menu comes.
    from .scenes import asset
    for e in s.entities:
        if e['name'] == 'Music': e['components']['CNA.AudioSource'].update(clip=asset(Asset('Music/theme.wav')), volume=0.6)
    half = city.walls(city.RIVER); mid = sum(half) / 2; quay = city.SIZE_Z + city.ROAD / 2 + 16
    for name, at, towards, end, end_towards in (('Fly', (mid - 230.0, 46.0, quay + 250.0), (mid, 6.0, quay - 60.0), (mid - 60.0, 20.0, quay + 60.0), (mid, 4.0, quay - 140.0)),
                                               ('River', (mid, 7.0, city.street_z(5) + 20.0), (mid, 3.0, city.street_z(4)), (mid, 6.0, city.street_z(3) + 30.0), (mid, 4.0, city.street_z(2))),
                                               ('Roofs', (city.street_x(2), 44.0, city.street_z(3) + 30.0), (city.street_x(5), 18.0, city.street_z(3)), (city.street_x(7), 40.0, city.street_z(3) + 20.0), (city.street_x(10), 16.0, city.street_z(3) - 10.0)),
                                               ('Rise', (city.street_x(6) + 20.0, 6.0, city.street_z(2) + 4.0), (city.street_x(8), 8.0, city.street_z(2)), (city.street_x(6) - 40.0, 92.0, city.street_z(2) + 60.0), (city.street_x(9), 10.0, city.street_z(3))),
                                               ('Street', (city.street_x(4) + 40.0, 2.2, city.street_z(4) + 3.0), (city.street_x(3), 3.5, city.street_z(4)), (city.street_x(2) + 50.0, 2.6, city.street_z(4) + 3.0), (city.street_x(1), 4.0, city.street_z(4)))):
        camera(s, 'Cam ' + name, at, towards, 50); one = camera(s, name + ' 1', end, end_towards, 50)
        del s.entities[[e['id'] for e in s.entities].index(str(one))]['components']['CNA.Camera']      # Where the camera comes to: a place, not a second camera.
    s.write()

def make(info):
    INFO.update(info); ui.fonts(); ui.sprites(); land_scene(); menu(); free_ride(); intro(); mission1(); shore_road()
    for label in ('meet', 'drive', 'fight', 'police', 'back'): mission1('Dev/M1' + label, startAt=label)
    mission1('Dev/M1whole', by_itself=True)
    mission2(); mission2('Dev/M2whole', by_itself=True); mission2('Dev/M2druggist', startAt='druggist')
    from . import chapters; chapters.make()
