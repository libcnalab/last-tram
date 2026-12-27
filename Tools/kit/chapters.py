"""Chapters three to seven: the Blue Heron, where each begins, and what is done after one leaves by its back door."""
import numpy as np
from . import city, country as lands, meadow, prefabs, rooms, story as tales, ui
from .play import INFO, camera, car, country, figure, mark, scene, weather
from .scenes import Asset, Scene

def auto(s, pairs):
    """For a scene that is tried by itself: after a line of the story, lines that do what would ask for the player's skill."""
    story = next(e for e in s.entities if e['name'] == 'Story')['components']['CNA.Sequence']
    for line, more in pairs:
        assert line + '\n' in story['script'], line
        story['script'] = story['script'].replace(line + '\n', line + '\n' + more + '\n', 1)
def rain(s, player):
    """Rain over a whole chapter: drops, thunder and wet streets, and no stars."""
    weather(s, 'night', 'Rain')
def off(s, ref): s.entities[[e['id'] for e in s.entities].index(str(ref))]['enabled'] = False
def someone(s, who, title, at, heading, **more): return prefabs.person(s, who, (at[0], at[1] + 0.15, at[2]), heading, title=title, keep=True, **more)

# --- the Blue Heron ---------------------------------------------------------------------------------
def inside(name, story, who='Marchetti', evening=True, **game):
    """A scene in the bar: the room, those who are always there, and one to give the day's work."""
    s = Scene(name, ambientColor=[46, 40, 36, 255], fogEnabled=False, lightsPerSurface=8, glow=1.0)
    ui.hud(s, time='night', scene=f'Scenes/{name}.cnascene', map=False, **game)
    room = rooms.Heron().build()
    s.add('Room', ModelRenderer={'model': Asset('Models/Rooms/Heron.glb'), 'castShadows': False}); s.add('Room Solid', ModelCollider={'model': Asset('Models/Rooms/HeronSolid.glb')})
    for k, at in enumerate(room.lamps): s.add(f'Lamp {k}', at, Light={'kind': 'Point', 'color': [255, 214, 164, 255], 'intensity': 0.75, 'range': 6.5})
    x, y, z, heading = room.stand['front']; player = prefabs.person(s, 'Emil', (x, y + 0.1, z), heading, player=True)
    s.add('Camera', (x - 0.5, 2.0, z), Camera={'projection': 'Perspective', 'fieldOfView': 62, 'nearPlane': 0.12, 'farPlane': 200.0, 'clearColor': [6, 5, 4, 255]}, AudioListener={}, G_FollowCamera={'target': player, 'distance': 2.3, 'height': 1.5})
    s.add('Music', AudioSource={'clip': Asset('Music/swing.wav'), 'playOnAwake': True, 'loop': True, 'volume': 0.4 if evening else 0.0, 'group': 'Music'})
    s.add('Story', Sequence={'script': tales.spoken(s, story), 'autoStart': False})
    seat = lambda i: (room.seats[i][0], 0.02, room.seats[i][1])
    ask = lambda prompt, signal: {'prompt': prompt, 'signal': signal, 'reach': 2.4, 'once': True}
    x, y, z, heading = room.stand['bar']; someone(s, 'Man2', 'Barman', (x, y, z), heading, idle='Wait')
    x, y, z, heading = room.stand['hobbs']; someone(s, 'Hobbs', 'Hobbs', (x, y, z), heading, idle='Smoke', usable=ask('Talk to Old Hobbs', 'hobbs'))
    if who == 'Marchetti':
        someone(s, 'Marchetti', 'Marchetti', seat(13), room.seats[13][2], idle='Sit', usable=ask('Sit down with Mr. Marchetti', 'boss')); someone(s, 'Silas', 'Silas', seat(14), room.seats[14][2], idle='Sit')
        x, y, z, heading = room.stand['stage']; someone(s, 'Clara', 'Clara', (x, y, z), heading, idle='Happy')
        someone(s, 'Man6', 'Pianist', (room.stand['piano'][0] + 0.05, 0.3, room.stand['piano'][2]), 90, idle='Sit')
        for k, (i, model) in enumerate(((7, 'Man1'), (8, 'Lady1'), (10, 'Man3'), (16, 'Man4'), (17, 'Lady3'), (22, 'Man5'), (1, 'Lady2'), (4, 'Gunman1'))): someone(s, model, f'Guest {k}', seat(i), room.seats[i][2], idle='Sit')
    else:
        someone(s, 'Clara', 'Clara', (7.4, 0.0, 4.2), 200, idle='Sad', usable=ask('Talk to Clara', 'boss'))
    x, y, z, heading = room.stand['back']; s.add('Back Door', (x, y + 1.0, z), G_Usable={'prompt': 'Leave by the back door', 'signal': 'door', 'reach': 1.8})
    camera(s, 'Cam Table', (6.3, 1.45, 3.3), (8.5, 1.1, 5.0), 46); camera(s, 'Cam Room', (1.0, 2.3, 8.8), (9.0, 1.2, 4.0), 60); camera(s, 'Cam Bar', (8.2, 1.6, 4.4), (9.7, 1.4, 2.8), 44)
    return s

# --- seven years later ---------------------------------------------------------------------------------
TALES = {
    1: ('Mission1', '''
say Ada "Mr. Harker? Ada Lindqvist, of the Courier. You wrote that you had a story about the Blue Heron."
camera "Cam Emil"
say Emil38 "I wrote that I had all of it. Sit down, Miss Lindqvist. This was the Heron, you know. They serve eggs in it now."
camera "Cam Ada"
say Ada "And where does all of it begin?"
camera "Cam Emil"
say Emil38 "With a streetcar. The last one out of the depot, on a night in March of thirty-one. I was a mechanic. I had never held a gun in my life."
'''),
    3: ('Bar3', '''
say Ada "You make it sound like a position at the post office."
camera "Cam Emil"
say Emil38 "It was, Miss Lindqvist. That is the thing nobody tells you. Most days nothing happened at all."
camera "Cam Ada"
say Ada "And on the other days?"
camera "Cam Emil"
say Emil38 "On the other days I learned to drive a lorry."
'''),
    5: ('Bar5', '''
say Ada "You won him two thousand dollars, and he gave you two hundred."
camera "Cam Emil"
say Emil38 "He gave me a chair at his table, the Sunday after. That was worth more. I sat where Nico used to sit."
camera "Cam Ada"
say Ada "Did Nico mind?"
camera "Cam Emil"
say Emil38 "Nico smiled. I have thought about that smile a good deal since."
'''),
    7: ('Bar7', '''
say Ada "You have not touched your coffee in half an hour, Mr. Harker."
camera "Cam Emil"
say Emil38 "We are coming to the part I do not tell."
camera "Cam Ada"
say Ada "You asked me here to tell it."
camera "Cam Emil"
say Emil38 "So I did. The morning after the warehouse, then. I walked to the Heron, as I did every morning."
'''),
}
def tale(chapter, test=False):
    """Between the chapters: the same room seven years on, a diner now, and the two who talk in it."""
    after, words = TALES[chapter]; name = f'Tale{chapter}' if not test else f'Dev/Tale{chapter}whole'; leave = f'leave Scenes/{after}.cnascene 0.2' if not test else 'set told true\nsave'
    s = Scene(name, ambientColor=[84, 82, 80, 255], fogEnabled=False, lightsPerSurface=8, glow=1.0)
    ui.hud(s, time='day', scene=f'Scenes/{name}.cnascene', map=False, title='', next=f'Scenes/{after}.cnascene')
    room = rooms.Heron().build()
    s.add('Room', ModelRenderer={'model': Asset('Models/Rooms/Heron.glb'), 'castShadows': False}); s.add('Room Solid', ModelCollider={'model': Asset('Models/Rooms/HeronSolid.glb')})
    for k, at in enumerate(room.lamps): s.add(f'Lamp {k}', at, Light={'kind': 'Point', 'color': [255, 236, 206, 255], 'intensity': 0.8, 'range': 7.0})
    (ex, ez, eh), (ax, az, ah) = room.seats[26], room.seats[27]
    player = prefabs.person(s, 'Emil', (ex, 0.05, ez), eh, player=True, idle='Sit'); someone(s, 'Ada', 'Ada', (ax, 0.02, az), ah, idle='Sit')
    x, y, z, heading = room.stand['bar']; someone(s, 'Man2', 'Barman', (x, y, z), heading, idle='Wait'); someone(s, 'Man5', 'Guest', (room.seats[2][0], 0.02, room.seats[2][1]), room.seats[2][2], idle='Sit')
    s.add('Camera', (ex - 1.5, 1.6, ez - 1.5), Camera={'projection': 'Perspective', 'fieldOfView': 62, 'nearPlane': 0.12, 'farPlane': 200.0, 'clearColor': [6, 5, 4, 255]}, AudioListener={}, G_FollowCamera={'target': player, 'distance': 2.3, 'height': 1.5})
    s.add('Music', AudioSource={'clip': Asset('Music/theme.wav'), 'playOnAwake': True, 'loop': True, 'volume': 0.25, 'group': 'Music'})
    middle = (ex + ax) / 2
    camera(s, 'Cam Two', (middle + 0.4, 1.3, ez - 2.6), (middle, 1.0, ez), 44); camera(s, 'Cam Emil', (ax + 0.45, 1.32, az - 0.5), (ex, 1.12, ez), 36); camera(s, 'Cam Ada', (ex - 0.45, 1.32, ez - 0.5), (ax, 1.12, az), 36)
    s.add('Story', Sequence={'script': tales.spoken(s, f'''
hold
camera "Cam Two"
fade out 0
wait 0.2
fade in 1.5
title "Port Merrow, 1938"
{words.strip()}
fade out 0.8
{leave}
''').replace('talk Emil38 ', 'talk Emil '), 'autoStart': False})
    s.write()

def bar(chapter, talk, hobbs, gift, who='Marchetti', evening=True, test=False):
    name = f'Bar{chapter}' if not test else f'Dev/Bar{chapter}whole'
    story = f'''
hold
camera "Cam Room"
fade out 0
wait 0.2
fade in 1.2
{talk[0]}
camera Camera
free
title "The Blue Heron"
goal "{'Mr. Marchetti is at his table.' if who == 'Marchetti' else 'Clara is by the bar.'}"
wait for boss
goal ""
hold
camera "Cam Table"
{talk[1]}
camera Camera
free
goal "Old Hobbs, at the end of the bar, has something for you."
wait for hobbs
goal ""
hold
camera "Cam Bar"
{hobbs}
{gift}
camera Camera
free
checkpoint armed
goal "Leave by the back door."
wait for door
leave Scenes/Mission{chapter}.cnascene 0.6
'''
    s = inside(name, story, who, evening, title='', next=f'Scenes/Mission{chapter}.cnascene')
    if test:
        mark(s, 'T boss', 7.6, 5.6, 0, 0.05); mark(s, 'T hobbs', 9.3, 3.9, 0, 0.05); mark(s, 'T door', 12.15, 8.4, 0, 0.05)
        auto(s, (('title "The Blue Heron"', 'put Emil "T boss"'), ('goal "Old Hobbs, at the end of the bar, has something for you."', 'put Emil "T hobbs"'), ('goal "Leave by the back door."', 'put Emil "T door"')))
        tale = next(e for e in s.entities if e['name'] == 'Story')['components']['CNA.Sequence']; tale['script'] = tale['script'].replace(f'leave Scenes/Mission{chapter}.cnascene 0.6', 'set left true\nsave')
    s.write()

BARS = {
    3: (('say Emil38 "Summer went like that. Collections, deliveries, a car to mend. Then the rye ran short all over town, and Mr. Marchetti sent for me."',
         '''say Marchetti "Emil. Sit. You know the country north of the lake?"
say Emil "I have driven Shore Road."
say Marchetti "There is a farmer there, Ashdown. He grows rye, and he does not sell all of it for bread. Thirty cases wait in his barn."
say Silas "Rourke has had a man asking after that barn since Tuesday."
say Marchetti "So Leo goes with you. The lorry is at the farm. Bring it to the filling station on the lake road. Petey takes it from there."'''),
        'say Hobbs "A scatter-gun. Two barrels, twelve gauge. It forgives a man who cannot aim, which is to say it will forgive you."', 'give Shotgun 14'),
    4: (('say Emil38 "He paid well for the rye. And a man who is paid well is asked for more. In September it was the race."',
         '''say Marchetti "Sunday there is a race on Shore Road. Rourke has put his nephew in a Comet and a thousand dollars on the nephew."
say Emil "And you, sir?"
say Marchetti "I have put two thousand on you. Do not look at me so. You drove a lorry full of rye past his guns."
say Silas "Two rounds of the lake. Petey has a Comet ready at the starting line. A blue one. He says it is fast. He always says that."'''),
        'say Hobbs "Nothing for you today, son. You cannot shoot a man for passing you. More is the pity."', 'heal Emil'),
    5: (('say Emil38 "We won, and Rourke paid, and after that the two of them did not send men to talk any more. It was about then that Mr. Crane began to look over his shoulder."',
         '''say Marchetti "Silas takes the books to the bank on Union Street on the last Friday. He goes by the elevated. He will not ride in a motor car."
say Silas "I have ridden the elevated for thirty years and it has never once run me into a lamp post."
say Marchetti "Today you ride with him. If Rourke had those books he would not need a gun."
say Emil "Orpheum Square to Union Street. One stop."
say Silas "One stop is all it ever takes, Mr. Harker."'''),
        'say Hobbs "Seven in the grip and a pocket full besides. Keep it under your coat on the train. Ladies ride that train."', 'give Pistol 42'),
    6: (('say Emil38 "They tried for the books on the platform at Union Street, in front of twenty people. After that there was nothing left to be polite about."',
         '''say Marchetti "Declan Rourke keeps his stock in a warehouse on the quay. The third from the corner. Tonight we take an inventory."
say Nico "All of it, boss? He has a dozen men down there."
say Marchetti "He has a dozen men and one ledger. I want the ledger. Burn what you like."
say Emil "And the police?"
say Marchetti "Inspector Pike will hear the shooting like everybody else. Be gone before he has his hat on."'''),
        'say Hobbs "They call it a typewriter in Chicago. Fifty to the drum. Bring it back clean, or do not bring it back."', 'give Tommy 150'),
}

# --- chapter three: Harvest ---------------------------------------------------------------------------
def harvest(name='Mission3', test=False, **more):
    land = lands.make(); S = lambda lx, lz, turn=0.0: lands.beside(land, 'station', lx, lz, turn); F = lambda lx, lz, turn=0.0: lands.beside(land, 'farm', lx, lz, turn)
    s, _ = country(name, 'dusk', S(0.0, 8.5, 180), title='', next='Scenes/Bar4.cnascene', **more, story='''
hold
camera "Cam Station"
fade out 0
wait 0.2
fade in 1.5
say Emil38 "It is forty minutes from the Heron to the lake road, and Leo did not say ten words in all of them."
say Leo "Ashdown's place is three miles on, round the lake. The barn with the red boards."
say Leo "If there is a black Regent on the road, we did not see it and it did not see us. Understood?"
say Emil "Understood."
camera Camera
free
label start
checkpoint start
title "Harvest"
goal "Get into the car with Leo."
mark Start
incar Start
seat Leo Start
goal "Drive round the lake to Ashdown Farm."
mark FarmGate
near Player FarmGate 20
unmark
label farm
checkpoint farm
hold
unseat Emil
unseat Leo
put Emil "E farm"
put Leo "L farm"
camera "Cam Farm"
say Farmer "You are Marchetti's? The lorry is loaded. Thirty cases, and I never saw them."
say Farmer "There has been a motor car on the road since noon. It does not go anywhere. It only goes by."
say Leo "Down! Behind the lorry!"
camera Camera
free
sound Trouble
enable A1
enable A2
enable A3
enable A4
mind A1 Attack
mind A2 Attack
mind A3 Attack
mind A4 Attack
arm Leo Shotgun
mind Leo Guard
goal "Rourke's men are round the barn. Stop them."
dead A1 A2 A3 A4
silence Trouble
label lorry
checkpoint lorry
mind Leo Stand
goal "Take the lorry."
mark Truck
incar Truck
seat Leo Truck
guard Truck
enable C1
enable C2
seat C1 Chaser wheel
seat C2 Chaser
road Chaser 19
chase Chaser Player
goal "Drive the lorry to the filling station. Do not lose the load."
mark StationYard
say Leo "There is the Regent. Keep her on the road and keep her moving. A lorry is no race horse."
near Player StationYard 20
unmark
unguard
unseat C1
unseat C2
arm C1 Pistol
mind C1 Attack
mind C2 Attack
unseat Leo
mind Leo Guard
goal "They have followed you in. Finish it."
dead C1 C2
goal ""
hold
unseat Emil
put Emil "E station"
camera "Cam Station"
say Petey "Thirty cases and not a bottle broke. Mostly. I will take her from here, Mr. Harker."
say Leo "You drive a lorry like a streetcar. I mean it kindly."
say Emil38 "A hundred and twenty dollars. I bought a suit, and my landlady began to call me mister."
pay 120
camera Camera
free
done 3
''')
    someone(s, 'Leo', 'Leo', S(1.6, 9.2), S(0, 0, 180)[3], faction='Friends', accuracy=0.6); x, y, z, h = S(-9.0, 6.0); prefabs.car(s, 'Marlow', 'Blue', INFO['Marlow'], (x, y + 0.3, z), h, title='Start')
    x, y, z, h = S(-2.0, 8.0); s.add('StationYard', (x, y + 0.2, z)); x, y, z, h = S(0.0, 8.5, 180); s.add('At start', (x, y + 0.3, z), turn=h); s.add('E station', (x, y + 0.3, z), turn=h)
    someone(s, 'Petey', 'Petey', S(1.2, 6.0), S(0, 0, 0)[3]); x, y, z, h = S(4.0, 12.5); camera(s, 'Cam Station', (x, y + 1.7, z), (S(0.6, 7.6)[0], y + 1.4, S(0.6, 7.6)[2]), 44)
    x, y, z, h = F(-24.0, 6.0); s.add('FarmGate', (x, y + 0.2, z)); x, y, z, h = F(-3.0, 9.5, 180); s.add('E farm', (x, y + 0.3, z), turn=h); s.add('At farm', (x, y + 0.3, z), turn=h); s.add('At lorry', (x, y + 0.3, z), turn=h)
    x, y, z, h = F(-1.5, 11.0, 180); s.add('L farm', (x, y + 0.3, z), turn=h); someone(s, 'Man4', 'Farmer', F(1.0, 7.5), F(0, 0, 0)[3], idle='Talk')
    x, y, z, h = F(-6.0, 12.0, 180); prefabs.car(s, 'Hauler', 'Green', INFO['Hauler'], (x, y + 0.35, z), h, title='Truck'); x, y, z, h = F(-8.2, 11.0, 0); s.add('At truck', (x, y + 0.3, z), turn=h)
    x, y, z, h = F(3.0, 15.0); camera(s, 'Cam Farm', (x, y + 1.7, z), (F(-1.0, 8.5)[0], y + 1.4, F(-1.0, 8.5)[2]), 46)
    for title, who, (lx, lz), arm in (('A1', 'Gunman1', (27.0, 8.0), 'Pistol'), ('A2', 'Gunman2', (26.0, -13.0), 'Pistol'), ('A3', 'Gunman3', (-13.5, -9.0), 'Shotgun'), ('A4', 'Gunman1', (4.0, -14.0), 'Pistol')):
        off(s, someone(s, who, title, F(lx, lz), F(0, 0, 0)[3], faction='Rivals', arm=arm, accuracy=0.3, mind='Stand'))
    x, y, z, h = land.place(lands.FARM[0] - 40, 0.0); prefabs.car(s, 'Regent', 'Black', INFO['Regent'], (x, y + 0.3, z), h, title='Chaser')
    for title, who, aside, arm in (('C1', 'Gunman2', 3.0, 'None'), ('C2', 'Gunman3', 4.5, 'Tommy')):
        px, py, pz, ph = land.place(lands.FARM[0] - 40, aside); off(s, someone(s, who, title, (px, py, pz), ph, faction='Rivals', arm=arm, accuracy=0.3))
    if test: auto(s, (('mark Start', 'seat Emil Start wheel'), ('mark FarmGate', 'put Start FarmGate'), ('goal "Rourke\'s men are round the barn. Stop them."', 'kill A1 A2 A3 A4'), ('mark Truck', 'seat Emil Truck wheel'), ('mark StationYard', 'put Truck StationYard'), ('goal "They have followed you in. Finish it."', 'kill C1 C2')))
    s.write()

# --- chapter four: Shore Road -------------------------------------------------------------------------
def shore_road_race(name='Mission4', test=False, **more):
    land = lands.make(); start = land.place(14, -1.7); foot = land.place(14, -3.5)
    s, _ = country(name, 'day', (foot[0], foot[1], foot[2], start[3] + 180), title='', next='Scenes/Tale5.cnascene', **more, story='''
hold
camera "Cam Line"
fade out 0
wait 0.2
fade in 1.5
say Emil38 "Half the town had driven out to the lake that Sunday, and the other half had money on it."
say Petey "Two rounds of the lake, Mr. Harker. The silver one is Rourke's nephew. The other two are there so it looks like a race."
say Petey "She is fast, the blue one. Mind the bend past the filling station. Gravel."
camera Camera
free
label start
checkpoint start
title "Shore Road"
goal "Get into the blue Comet."
mark Start
incar Start
unmark
seat N1 R1 wheel
seat N2 R2 wheel
seat N3 R3 wheel
note "Ready." 1.2
wait 1.4
note "Go!" 1.5
road R1 27
road R2 25
road R3 23
race 2 R1 R2 R3
goal "Two rounds of Shore Road. Be the first across the line."
wait for raced
goal ""
if place is 1 goto won
fail "You came in behind them. Mr. Marchetti has lost two thousand dollars."
label won
hold
unseat Emil
camera "Cam Line"
say Petey "By a length! By a length and a half! Did you see the nephew's face?"
say Emil38 "Mr. Marchetti gave me two hundred of the two thousand. Rourke paid his thousand in small bills, counted slowly, and looked at me the whole time."
pay 200
camera Camera
free
done 4
''')
    prefabs.car(s, 'Comet', 'Blue', INFO['Comet'], (start[0], start[1] + 0.3, start[2]), start[3], title='Start'); s.add('At start', (foot[0], foot[1] + 0.3, foot[2]), turn=start[3] + 180)
    for k, (title, model, tint, who, i, aside) in enumerate((('R1', 'Comet', 'Silver', 'Gunman1', 14, 1.7), ('R2', 'Lark', 'Red', 'Man1', 10, -1.7), ('R3', 'Lark', 'Grey', 'Man3', 10, 1.7))):
        x, y, z, h = land.place(i, aside); prefabs.car(s, model, tint, INFO[model], (x, y + 0.3, z), h, title=title)
        px, py, pz, ph = land.place(i - 1, aside + (3.4 if aside > 0 else -3.4)); someone(s, who, f'N{k + 1}', (px, py, pz), ph)
    someone(s, 'Petey', 'Petey', land.place(15, -5.2)[:3], land.place(15, -5.2)[3] + 90, idle='Happy')
    for k in range(7): someone(s, ['Man1', 'Lady1', 'Man5', 'Lady3', 'Man6', 'Lady2', 'Man4'][k], f'Crowd {k}', land.place(17 + k, 6.5 + (k % 3))[:3], land.place(17 + k, 6.5)[3] + 90, idle=['Happy', 'Talk', 'Wait', 'Happy', 'Argue', 'Talk', 'Wait'][k])
    x, y, z, h = land.place(15, -6.5); camera(s, 'Cam Line', (x, y + 1.4, z), (start[0], start[1] + 0.9, start[2]), 52)
    if test: auto(s, (('mark Start', 'seat Emil Start wheel'), ('goal "Two rounds of Shore Road. Be the first across the line."', 'set place 1\nsignal raced')))
    s.write()

# --- chapter five: The Quiet Car ----------------------------------------------------------------------
def quiet_car(name='Mission5', test=False, **more):
    s, _ = scene(name, 'overcast', **more, at=(179.5, 0.2, 277.3), turn=-90, cars=16, walkers=28, police=0.05, title='', next='Scenes/Bar6.cnascene', story='''
hold
camera "Cam Stairs"
fade out 0
wait 0.2
fade in 1.5
say Emil38 "He carried the books in a music case. Who looks twice at an old man with a music case?"
say Silas "You need not walk so close, Mr. Harker. I am not made of glass."
say Emil "Mr. Marchetti's orders."
say Silas "Mr. Marchetti's orders are why I am sixty-two and have never been to jail. Come along, then."
camera Camera
free
label start
checkpoint start
title "The Quiet Car"
follow Silas Player
guard Silas
goal "Go up to the platform of Orpheum Square with Mr. Crane."
mark OrpheumPlatform
near Player OrpheumPlatform 7
train el OrpheumPlatform 130
goal "Board the train when it stands. The next stop is Union Street."
unmark
aboard
ride Silas
goal "Ride to Union Street, and get off there."
near Player UnionPlatform 26
alight
ride Silas
label platform
checkpoint platform
put Silas "S platform"
mind Silas Cower
sound Trouble
enable U1
enable U2
enable U3
mind U1 Attack
mind U2 Attack
mind U3 Attack
say Thug "The case, grandfather! Hand it over and nobody rides home in a box!"
goal "Rourke's men are on the platform. Keep Mr. Crane alive."
dead U1 U2 U3
silence Trouble
label down
checkpoint down
follow Silas Player
goal "Take Mr. Crane down to the street. Leo is waiting with a car."
mark UnionStreet
near Player UnionStreet 7
unmark
unguard
goal ""
hold
camera "Cam Union"
say Silas "Thirty years. Thirty years, and never so much as a pickpocket."
say Leo "Get in, Mr. Crane. Emil, you sit in front, where I can see what you are thinking."
say Emil38 "He asked me, on the way back, who had known which train Silas would take. I did not have an answer. Not then."
pay 150
camera Camera
free
done 5
''')
    deck = 7.4
    someone(s, 'Silas', 'Silas', (178.6, 0.05, 278.9), 60, faction='Friends', mind='Stand')
    mark(s, 'At start', 179.5, 277.3, -90); camera(s, 'Cam Stairs', (183.6, 1.7, 281.2), (178.9, 1.4, 278.0), 42)
    s.add('OrpheumPlatform', (141.0, deck, 281.2)); s.add('UnionPlatform', (231.2, deck, 145.6)); s.add('S platform', (236.0, deck, 146.6), turn=-90); s.add('At platform', (231.0, deck + 0.1, 146.0), turn=90); s.add('At down', (231.0, deck + 0.1, 146.0), turn=90)
    for title, who, x, arm in (('U1', 'Gunman1', 219.0, 'Pistol'), ('U2', 'Gunman2', 244.0, 'Pistol'), ('U3', 'Gunman3', 214.0, 'Bat')):
        off(s, prefabs.person(s, who, (x, deck + 0.1, 146.2), 90 if x < 231 else -90, title=title, keep=True, faction='Rivals', arm=arm, accuracy=0.3, mind='Stand'))
    mark(s, 'UnionStreet', 194.7, 150.0); someone(s, 'Leo', 'Leo', (192.6, 0.05, 151.6), 60, faction='Friends'); car(s, 'Marlow', 'Green', 'Leo Car', (190.0, 147.32), -90)
    camera(s, 'Cam Union', (197.5, 1.7, 153.5), (193.2, 1.4, 150.6), 42)
    if test: auto(s, (('mark OrpheumPlatform', 'put Emil OrpheumPlatform\nput Silas OrpheumPlatform'), ('goal "Rourke\'s men are on the platform. Keep Mr. Crane alive."', 'kill U1 U2 U3'), ('mark UnionStreet', 'put Emil UnionStreet\nput Silas UnionStreet')))
    s.write()

# --- chapter six: Inventory ---------------------------------------------------------------------------
def inventory(name='Mission6', test=False, **more):
    s, emil = scene(name, 'night', **more, at=(300.0, 0.2, 419.6), turn=90, cars=5, walkers=4, police=0.0, title='', next='Scenes/Tale7.cnascene', story='''
hold
camera "Cam Quay"
fade out 0
wait 0.2
fade in 1.5
say Emil38 "There is a smell on the quay at night. Tar, and fish, and the lake. I smell it still, when I cannot sleep."
say Leo "Third from the corner. Four in the yard that I can see. There will be more."
say Nico "Then we do it quickly. Emil, you take the middle. Leo and I go round."
say Emil "You are sure of the ledger?"
say Nico "I am sure of everything tonight, friend."
camera Camera
free
label start
checkpoint start
title "Inventory"
arm Nico Pistol
arm Leo Shotgun
mind Nico Guard
mind Leo Guard
mind W1 Attack
mind W2 Attack
mind W3 Attack
mind W4 Attack
sound Trouble
goal "Rourke's yard is between the warehouses. Clear it."
mark Ledger
dead W1 W2 W3 W4
enable W5
enable W6
enable W7
mind W5 Attack
mind W6 Attack
mind W7 Attack
say Leo "More of them, from the quay! Behind the crates!"
goal "More of Rourke's men have come. Hold the yard."
dead W5 W6 W7
silence Trouble
label ledger
checkpoint ledger
goal "Take the ledger from the crate in the yard."
wait for ledger
unmark
say Emil "I have it. Names, dates, every policeman he ever paid."
say Nico "Give it here. I will carry it."
say Leo "He carries it. Mr. Marchetti said so. Go, Emil. Here come the badges."
enable Law1
enable Law2
enable "Cop A"
enable "Cop B"
seat "Cop A" Law1 wheel
seat "Cop B" Law2 wheel
patrol Law1
patrol Law2
wanted 3
mind Nico Stand
mind Leo Stand
goal "The police shoot on sight tonight. Get away and lose them."
lose
label home
checkpoint home
goal "Bring the ledger to the Blue Heron, by the yard gate."
mark HeronYard
near Player HeronYard 9
unmark
goal ""
hold
unseat Emil
put Emil "E yard"
camera "Cam Yard"
say Marchetti "So. Every man he ever bought, in his own hand. Declan always did like to write things down."
say Emil "Nico wanted to carry it, sir."
say Marchetti "Did he. Go home, Emil. Sleep. Tomorrow we decide what a book like this is worth."
say Emil38 "I slept. That was the last night I slept in Port Merrow for seven years."
pay 300
camera Camera
free
done 6
''')
    rain(s, emil); car(s, 'Marlow', 'Blue', 'Start', (292.0, 422.28), 90); mark(s, 'At start', 300.0, 419.6, 90); mark(s, 'At ledger', 329.3, 413.3, -90); mark(s, 'At home', 179.0, 320.0, -90)
    someone(s, 'Nico', 'Nico', (301.6, 0.05, 421.4), -100, faction='Friends', accuracy=0.5); someone(s, 'Leo', 'Leo', (301.2, 0.05, 423.2), -80, faction='Friends', accuracy=0.6)
    camera(s, 'Cam Quay', (305.6, 1.7, 424.6), (300.6, 1.4, 421.2), 42)
    for title, who, x, z, arm in (('W1', 'Gunman1', 319.0, 410.5, 'Pistol'), ('W2', 'Gunman2', 326.5, 414.5, 'Shotgun'), ('W3', 'Gunman3', 333.0, 409.5, 'Pistol'), ('W4', 'Gunman1', 323.0, 408.6, 'Pistol')):
        someone(s, who, title, (x, 0.05, z), 90, faction='Rivals', arm=arm, accuracy=0.28, mind='Stand')
    for title, who, x, z, arm in (('W5', 'Gunman2', 344.0, 421.5, 'Tommy'), ('W6', 'Gunman3', 346.5, 423.5, 'Pistol'), ('W7', 'Gunman1', 349.0, 421.0, 'Pistol')):
        off(s, someone(s, who, title, (x, 0.05, z), 90, faction='Rivals', arm=arm, accuracy=0.28, mind='Stand'))
    car(s, 'Regent', 'Black', 'Theirs', (352.0, 422.28), 90)
    s.add('Ledger', (330.0, 0.6, 412.5), ModelRenderer={'model': Asset('Models/Props/Crate2.glb')}, G_Usable={'prompt': 'Take the ledger', 'signal': 'ledger', 'reach': 2.4, 'once': True})
    for name, cop, at, heading in (('Law1', 'Cop A', (262.0, 429.15), -90), ('Law2', 'Cop B', (385.0, 425.25), 90)):
        off(s, car(s, 'Patrol', 'Black', name, at, heading)); off(s, figure(s, 'Cop1' if cop == 'Cop A' else 'Cop2', cop, at[0], at[1] - 3.0, 0, faction='Police', arm='Fists'))
    mark(s, 'HeronYard', 150.0, 318.5); mark(s, 'E yard', 136.2, 317.4, 75); figure(s, 'Marchetti', 'Marchetti', 132.6, 316.4, -100, idle='Talk'); camera(s, 'Cam Yard', (138.6, 1.6, 320.2), (133.2, 1.45, 315.6), 40)
    if test: auto(s, (('mark Ledger', 'kill W1 W2 W3 W4'), ('goal "More of Rourke\'s men have come. Hold the yard."', 'kill W5 W6 W7'), ('goal "Take the ledger from the crate in the yard."', 'put Emil "At ledger"'), ('wanted 3', 'wanted 0'), ('mark HeronYard', 'put Emil HeronYard')))
    s.write()

# --- chapter seven: Last Stop -------------------------------------------------------------------------
def last_stop(name='Mission7', test=False, **more):
    s, emil = scene(name, 'night', **more, at=(556.0, 0.2, 281.0), turn=160, cars=4, walkers=2, police=0.0, title='', next='Scenes/Menu.cnascene', story='''
hold
camera "Cam Gate"
fade out 0
wait 0.2
fade in 1.5
say Emil38 "The depot. Of all the places in that town. I had mended streetcars in that hall for six years, and I knew every pit and every pillar of it."
say Emil38 "Nico knew that I knew. I think that is why he chose it. He wanted to see what I would do."
camera Camera
free
label start
checkpoint start
title "Last Stop"
sound Trouble
mind D1 Attack
mind D2 Attack
mind D3 Attack
goal "Rourke's men hold the yard of the depot. Go through them."
dead D1 D2 D3
label hall
checkpoint hall
mind D4 Attack
mind D5 Attack
mind D6 Attack
mind Judas Attack
mind Rourke Attack
say Rourke "Is that the mechanic? Nico, you told me the mechanic would be at home in his bed!"
goal "Rourke and Nico are in the car hall. End it."
mark Rourke
dead D4 D5 D6 Judas Rourke
silence Trouble
unmark
goal "Mr. Marchetti is at the back of the hall."
mark Marchetti
near Player Marchetti 5
unmark
goal ""
hold
camera "Cam Hall"
say Marchetti "Emil. You came back for an old man. That was foolish."
say Emil "Nico is dead, sir. And Rourke."
say Marchetti "Then there is nobody left to hate. It is a poor way to end a business."
enable Pike
say Pike "Harker. Stand where you are. I have forty men round this depot and I am tired."
say Pike "I can put you away for ten years, or you can hand me Rourke's ledger and Marchetti's both. I would take the offer. I do not make it twice."
camera "Cam Sky"
say Emil38 "I gave him both, Miss Lindqvist. Mr. Marchetti died in hospital that winter, in a clean bed, which is more than most of us were promised."
say Emil38 "They let me go to another town under another name, and I mended motor cars there, and nobody shot at me."
say Ada "And Clara Whitlock?"
say Emil38 "She sings at a place on the lake road now. I hear it is not a bar. Put that in your newspaper. Write that it is not a bar."
pay 0
camera Camera
free
done 7
''')
    rain(s, emil); car(s, 'Lark', 'Red', 'Start', (552.03, 287.0), 0); mark(s, 'At start', 556.0, 281.0, 160); mark(s, 'At hall', 582.0, 250.0, 90); camera(s, 'Cam Gate', (551.0, 2.4, 290.0), (566.0, 1.6, 252.0), 46)
    camera(s, 'Cam Sky', (420.0, 46.0, 470.0), (330.0, 10.0, 250.0), 50)
    for title, who, x, z, arm in (('D1', 'Gunman1', 566.0, 251.0, 'Pistol'), ('D2', 'Gunman3', 576.0, 259.0, 'Shotgun'), ('D3', 'Gunman2', 563.0, 241.0, 'Pistol'),
                                  ('D4', 'Gunman1', 598.0, 237.0, 'Pistol'), ('D5', 'Gunman2', 610.0, 251.0, 'Tommy'), ('D6', 'Gunman3', 620.0, 262.0, 'Pistol')):
        someone(s, who, title, (x, 0.05, z), -90, faction='Rivals', arm=arm, accuracy=0.3, mind='Stand')
    someone(s, 'Nico', 'Judas', (606.0, 0.05, 263.0), -90, faction='Rivals', arm='Tommy', accuracy=0.4, mind='Stand', health=160.0)
    someone(s, 'Rourke', 'Rourke', (622.0, 0.05, 246.0), -90, faction='Rivals', arm='Pistol', accuracy=0.5, mind='Stand', health=240.0)
    someone(s, 'Marchetti', 'Marchetti', (627.0, 0.05, 255.0), -90, idle='Sad'); off(s, someone(s, 'Pike', 'Pike', (619.0, 0.05, 257.5), 60, idle='Wait'))
    camera(s, 'Cam Hall', (621.0, 1.7, 258.6), (626.6, 1.4, 255.2), 44)
    if test: auto(s, (('goal "Rourke\'s men hold the yard of the depot. Go through them."', 'kill D1 D2 D3'), ('mark Rourke', 'kill D4 D5 D6 Judas Rourke'), ('mark Marchetti', 'put Emil "At end"')))
    if test: mark(s, 'At end', 624.5, 255.0, 90)
    s.write()

def tutorial(name='Tutorial', test=False):
    """All that one does in the game, one thing after another, in a quiet place: on foot, with people, at the wheel and
    at the pump, with a pistol, out of a car, and with the law."""
    land = lands.make(); S = lambda lx, lz, turn=0.0: lands.beside(land, 'station', lx, lz, turn); far = land.place(lands.STATION[0] + 30, 1.7)
    s, _ = country(name, 'day', S(0.0, 8.5, 180), title='', next='Scenes/Menu.cnascene', story='''
title "First Steps"
goal "1. On foot.  Walk to the mark by the pumps."
note "You go with {Move}, and look about with {Look}." 10
mark T1
near Player T1 3
goal "Go on to the mark by the cabins."
note "You run. Hold {Walk} to walk; {WalkToggle} walks for good. {Jump} jumps, {Crouch} goes down on your heels." 12
mark T2
near Player T2 3
title "People"
goal "2. People.  Speak to the man who waits by the pumps."
note "Stand before somebody and press {Use}. Then ask with {Ask}: people in the street know where the doctor is, the garage, the gunsmith." 14
mark Keeper
listen
spoken
title "The Car"
goal "3. The car.  Get into the car."
note "{Use} gets you into a car that stands, and out of it again." 10
mark Start
incar Start
pay 20
goal "The tank is all but dry. Stop beside the pumps and fill it."
note "The bar under the needle is the petrol. Beside a pump, standing, {Use} buys a full tank. Petrol, a mended car, a doctor and guns cost money." 16
mark Pumps
fuelled Start
unmark
title "The Road"
goal "4. The road.  Drive along it to the mark."
note "You drive, brake and steer with {Drive}. {HandBrake} is the hand brake, {Horn} the horn, {Camera} another view; {Limiter} keeps you under the limit. {Map} unfolds the map." 16
mark T3
near Player T3 14
goal "Stop, and get out."
unmark
onfoot
title "A Gun"
give Pistol 42
enable Foe
mind Foe Attack
goal "5. A gun.  One of Rourke's men has been waiting by the road, and he is armed."
note "You choose what you hold with {Arms}. {Fire} fires where the cross is, {Reload} loads, {Holster} puts it away, {Crouch} makes you smaller." 16
dead Foe
goal "Take his pistol: stand over him and press {Use}."
note "Whoever falls with a gun leaves it, and what was in it, to whoever takes it." 10
taken Foe
title "From the Wheel"
goal "6. From the wheel.  Get back into the car."
note "One shoots out of a car too, and out of the streetcar and the elevated: with {Fire}, where the picture looks." 14
mark Start
incar Start
enable Foe2
mind Foe2 Attack
goal "Another of them, on the road ahead. Deal with him from the car, or over him."
mark Foe2
dead Foe2
unmark
title "The Law"
goal "7. The law.  An officer has seen you speeding. Stop, and let him come up to you."
note "A FINE: stop, let the officer reach you, and it is ten dollars. An ARREST, as for a gun in the hand: let him reach you and the chapter is over; out of his sight he gives up. They SHOOT when you have shot." 18
arm Emil Fists
enable Sergeant
wanted 1
lose
goal ""
note "On the map of the town a red cross is the hospital, M the garage, G the gunsmith and P petrol. {Pause} stops the game and shows the keys." 14
wait 9
title "That is all there is to it"
wait 4
leave Scenes/Menu.cnascene 0.8
''')
    x, y, z, h = S(-9.0, 6.0); one = prefabs.car(s, 'Marlow', 'Green', INFO['Marlow'], (x, y + 0.3, z), h, title='Start'); s.entities[[e['id'] for e in s.entities].index(str(one))]['components']['LastTram.Car']['fuel'] = 3.0
    for title, at in (('T1', S(7.0, 4.5)), ('T2', S(-6.0, -20.0)), ('T3', far), ('Pumps', S(7.0, 4.6))): s.add(title, (at[0], at[1] + 0.2, at[2]))
    kx, ky, kz, kh = S(11.5, 7.5, 180); prefabs.person(s, 'Man5', (kx, ky + 0.15, kz), kh, title='Keeper', mind='Stand', idle='Wait')
    fx, fy, fz, fh = land.place(lands.STATION[0] + 34, 9.0); off(s, someone(s, 'Gunman2', 'Foe', (fx, fy, fz), fh + 180, faction='Rivals', arm='Pistol', accuracy=0.15, mind='Stand'))
    fx, fy, fz, fh = land.place(lands.STATION[0] + 48, 2.5); off(s, someone(s, 'Gunman1', 'Foe2', (fx, fy, fz), fh + 180, faction='Rivals', arm='Pistol', accuracy=0.12, mind='Stand'))
    fx, fy, fz, fh = land.place(lands.STATION[0] + 31, -5.0); off(s, someone(s, 'Cop1', 'Sergeant', (fx, fy, fz), fh + 90, faction='Police', mind='Stand'))
    if test: auto(s, (('mark T1', 'put Emil T1'), ('mark T2', 'put Emil T2'), ('listen', 'heard'), ('mark Start', 'seat Emil Start wheel'), ('mark Pumps', 'fuel Start 50'), ('mark T3', 'put Start T3\nunseat Emil\nput Emil T3'),
                      ('mind Foe Attack', 'kill Foe'), ('goal "Take his pistol: stand over him and press {Use}."', 'strip Foe'), ('goal "6. From the wheel.  Get back into the car."', 'seat Emil Start wheel'), ('mind Foe2 Attack', 'kill Foe2')))
    if test: lines = next(e for e in s.entities if e['name'] == 'Story')['components']['CNA.Sequence']; lines['script'] = lines['script'].replace('leave Scenes/Menu.cnascene 0.8', 'set taught true\nsave')
    s.write()

def tours():
    """Scenes to look at the country by: one is driven along its road from six places."""
    land = lands.make()
    for k, i in enumerate((60, 150, 300, 430, 600, 760)):
        x, y, z, h = land.place(i, 1.7); s, _ = country(f'Dev/Tour{k}', 'day', (x, y, z, h), story='seat Emil Start\nseat Chauffeur Start wheel\nroad Start 15\n')
        prefabs.car(s, 'Regent', 'Wine', INFO['Regent'], (x, y + 0.3, z), h, title='Start'); someone(s, 'Man1', 'Chauffeur', land.place(i, 4.5)[:3], h); s.write()

def seats():
    """Scenes to see how people sit in each car: four of the cars in a row, somebody at the wheel and somebody beside."""
    land = lands.make(); S = lambda lx, lz, turn=0.0: lands.beside(land, 'station', lx, lz, turn)
    for half, models in enumerate((('Marlow', 'Lark', 'Comet', 'Regent'), ('Cab', 'Patrol', 'Hauler', 'Parcel'), ('Delmar', 'Sovereign', 'Wren', 'Baron'), ('Harrow', 'Calder', 'Tolland', 'Ardent'), ('Vandal', 'Brannock', 'Ardent', 'Harrow'))):
        lines = ['hold', 'camera "Cam Row"']
        s, _ = country(f'Dev/Seats{half}', 'day', S(0.0, 22.0, 180), story='')
        for k, model in enumerate(models):
            x, y, z, h = S(-7.5 + k * 4.6, 12.0, 90); tint = next(iter(__import__('kit.cars', fromlist=['MODELS']).MODELS[model][1])); prefabs.car(s, model, tint, INFO[model], (x, y + 0.3, z), h, title=f'Car{k}')
            for seat, who in (('wheel', 'Man1'), ('', 'Lady1')):
                px, py, pz, ph = S(-7.5 + k * 4.6, 16.0 + (2.0 if seat else 0.0)); someone(s, who, f'P{k}{seat or "side"}', (px, py, pz), ph); lines.append(f'seat P{k}{seat or "side"} Car{k} {seat}'.strip())
        ax, ay, az, _ = S(-8.5, 5.0); bx, by, bz, _ = S(-0.5, 12.0); camera(s, 'Cam Row', (ax, ay + 1.5, az), (bx, by + 0.9, bz), 60)
        import math; x, y, z, h = S(-7.5 + 3 * 4.6, 12.0, 90); fx, fz = -math.sin(math.radians(h)), -math.cos(math.radians(h)); camera(s, 'Cam Front', (x + fx * 4.2, y + 1.25, z + fz * 4.2), (x, y + 0.85, z), 40)

        next(e for e in s.entities if e['name'] == 'Story')['components']['CNA.Sequence']['script'] = '\n'.join(lines) + '\n'
        s.write()

def gaits():
    """A scene to see how people walk: five of them from the side, each walking on the spot."""
    land = lands.make(); S = lambda lx, lz, turn=0.0: lands.beside(land, 'station', lx, lz, turn)
    s, _ = country('Dev/Gaits', 'day', S(0.0, 24.0, 180), story='hold\ncamera "Cam Side"\n')
    for k, (who, clip) in enumerate((('Man1', 'Walk'), ('Lady1', 'WalkLady'), ('Gunman1', 'WalkStern'), ('Man3', 'WalkCasual'), ('Cop1', 'Run'))):
        x, y, z, h = S(-4.0 + k * 1.9, 14.0, 90); someone(s, who, f'G{k}', (x, y, z), h, idle=clip)
    ax, ay, az, _ = S(-0.2, 8.6); bx, by, bz, _ = S(-0.2, 14.0); camera(s, 'Cam Side', (ax, ay + 1.1, az), (bx, by + 0.95, bz), 62)
    s.write()

def railshow():
    """A scene to see the streetcar and the car of the elevated from both sides, with somebody standing in one."""
    land = lands.make(); S = lambda lx, lz, turn=0.0: lands.beside(land, 'station', lx, lz, turn)
    s, _ = country('Dev/RailShow', 'day', S(0.0, 30.0, 180), story='hold\ncamera "Cam Rail"\n')
    for k, (model, lx, lz, turn, floor) in enumerate((('Tram', -7.0, 15.0, 60.0, 0.72), ('Tram', 7.0, 15.0, 240.0, 0.72), ('ElCar', -9.0, 24.0, 75.0, 0.85), ('ElCar', 9.0, 24.0, 255.0, 0.85))):
        x, y, z, h = S(lx, lz, turn); s.add(f'{model} {k}', (x, y + 0.05, z), turn=h, ModelRenderer={'model': Asset(f'Models/Rail/{model}.glb')})
        someone(s, 'Man1' if k % 2 == 0 else 'Lady1', f'Rider {k}', (x, y + 0.05 + floor - 0.13, z), h + 90)
    ax, ay, az, _ = S(0.0, 2.0); bx, by, bz, _ = S(0.0, 18.0); camera(s, 'Cam Rail', (ax, ay + 2.6, az), (bx, by + 1.4, bz), 62)
    s.write()

def levelcrossing():
    """The goods train comes to Shore Road. Waits drives up to the crossing and has to stop for it, and go on after it;
    Stuck was left on the rails beyond; and Tramp sits down on them before it. And the same on the day of the race, when no train runs."""
    land = lands.make(); rails = land.rails; ox, oz = lands.OX, lands.OZ
    def on_rails(along, aside=0.0): p, y, w = rails.at(along); return p[0] + ox - w[1] * aside, y + 0.1, p[1] + oz + w[0] * aside, rails.heading(w)
    for name, first in (('Dev/Crossing', 'railway 84'), ('Dev/NoTrain', 'railway 84\nrace 1')):
        px, py, pz, ph = land.place(rails.road_at - 6, -14.0); s, _ = country(name, 'day', (px, py, pz, ph), story=f'seat Driver Waits wheel\n{first}\nroad Waits 14 once\n')
        x, y, z, h = land.place(rails.road_at - 24, 1.7); prefabs.car(s, 'Calder', 'Grey', INFO['Calder'], (x, y + 0.3, z), h, title='Waits'); someone(s, 'Man1', 'Driver', land.place(rails.road_at - 24, 5.0)[:3], h)
        x, y, z, h = on_rails(rails.crossing + 62.0); prefabs.car(s, 'Marlow', 'Green', INFO['Marlow'], (x, y + 0.35, z), h + 90, title='Stuck')
        x, y, z, h = on_rails(rails.crossing - 40.0); someone(s, 'Man4', 'Tramp', (x, y, z), h, mind='Stand'); s.write()

def showers():
    """Two cars that want to stop: one on dry stones and one in the rain; and a shower that has just come up."""
    for name, kind, more in (('Dev/Dry', 'Fair', {}), ('Dev/Rain', 'Rain', {}), ('Dev/Shower', 'Changeable', {'clock': 98.0})):
        s, _ = scene(name, 'day', at=(130.0, 0.2, 291.9), turn=-90, cars=0, walkers=0, police=0.0, story='seat Player Start wheel\n'); weather(s, 'day', kind, **more); car(s, 'Calder', 'Grey', 'Start', (123.0, 289.72), -90); s.write()

def downpour():
    """People of the street in the rain, before whoever looks: some have an umbrella."""
    s, _ = scene('Dev/Downpour', 'day', at=(130.0, 0.2, 291.9), turn=-90, cars=0, walkers=0, police=0.0, story=''); weather(s, 'day', 'Rain')
    for k, (figure, x, z, turn) in enumerate((('Man1', 125.0, 292.6, 90), ('Lady1', 123.6, 291.4, 60), ('Lady2', 122.0, 292.9, -90), ('Man3', 120.6, 291.6, 120), ('Lady3', 118.6, 292.5, 90), ('Man5', 117.4, 291.5, -60))):
        prefabs.person(s, figure, (x, city.KERB, z), turn, title=f'Wet {k}', mind='Stand', faction='Civilian')
    s.write()

def wheatfield():
    """A car stands in the middle of the largest field of wheat; whoever sits in it drives off, and leaves a lane behind."""
    from scipy import ndimage
    land = lands.make(); grown = np.array([[one == 'h' for one in row] for row in land.grows], float); j, i = np.unravel_index((ndimage.uniform_filter(grown, 9) + ndimage.uniform_filter(grown, (3, 25))).argmax(), grown.shape)
    x, z = ((k + 0.5) * meadow.PATCH for k in (i, j)); y = land.height(x, z) + 0.3; x, z = x + lands.OX, z + lands.OZ
    s, _ = country('Dev/Wheat', 'day', (x, y, z + 3.0, 0), story='seat Player Plough wheel\n'); prefabs.car(s, 'Calder', 'Grey', INFO['Calder'], (x, y + 0.3, z), -90, title='Plough'); s.write()

def carshot():
    """A scene to try what a car is worth against a gun: one sits at the wheel, and the car is hit sixteen times.

    The shots are the story's own and not a gunman's: where a gunman ends up standing, and whether a letter box is
    then between him and the car, is chance, and this is to say the same every time."""
    s, _ = scene('Dev/CarShot', 'day', at=(130.0, 0.2, 291.9), turn=-90, cars=0, walkers=0, police=0.0, story='seat Player Start wheel\nwait 0.5\n' + 'hurt Start 4\n' * 16)
    car(s, 'Calder', 'Grey', 'Start', (123.0, 289.72), -90)
    s.write()

def tramshot():
    """A scene to try what a streetcar is worth against a gun: one steps into the car that stands on Merrow Avenue, and a man with a tommy gun stands beside it."""
    s, _ = scene('Dev/TramShot', 'day', at=(189.5, 0.2, 312.0), turn=-90, cars=0, walkers=0, police=0.0, story='wait 0.2\nboard tram\nmind Gunner Attack\n')
    someone(s, 'Gunman2', 'Gunner', (194.5, 0.05, 305.0), -90, faction='Rivals', arm='Tommy', accuracy=0.7, mind='Stand')
    s.write()

def trials():
    """Scenes that try one thing each, for Tools/verify.sh: none of them is part of the game."""
    # The track of the elevated carries whoever stands on it.
    s, _ = scene('Dev/Deck', 'day', at=(city.street_x(4) + 30.0, city.City.EL_DECK + 0.6, city.street_z(2)), turn=90, cars=0, walkers=0, police=0.0); s.write()
    # A car that is shot to pieces goes up, and the man in it has got out before.
    s, _ = scene('Dev/Blast', 'day', at=(130.0, 0.2, 291.9), turn=-90, cars=0, walkers=0, police=0.0, story='seat Driver Target wheel\nwait 0.5\nhurt Target 300\n')
    car(s, 'Calder', 'Grey', 'Target', (108.0, 289.72), -90); someone(s, 'Man1', 'Driver', (108.0, 0.05, 293.0), 90); s.write()
    # Whoever is struck down falls by his weight: on level ground, on the stairs, against a wall, over a crate; from before and from behind.
    s = Scene('Dev/Falls', ambientColor=[112, 106, 96, 255], shadowDistance=20.0); s.add('Sun', (0, 50, 0), turn=(-30, -50), Light={'kind': 'Directional', 'color': [255, 240, 214, 255], 'intensity': 3.0})
    ui.hud(s, time='day', scene='Scenes/Dev/Falls.cnascene', map=False, title='')
    def block(name, at, size, colour): s.add(name, at, scale=size, MeshRenderer={'shape': 'Box', 'color': [*colour, 255]}, BoxCollider={'size': [1, 1, 1]})
    block('Floor', (0, -0.5, 0), (60, 1, 60), (120, 118, 112)); block('Wall', (7.0, 1.2, -1.0), (2.0, 2.4, 0.2), (140, 90, 70)); block('Crate', (-2.2, 0.35, -0.9), (1.2, 0.7, 0.9), (130, 100, 60))
    for k in range(6): block(f'Step {k}', (4.0, 0.09 + 0.18 * k, -0.8 - 0.3 * k), (1.8, 0.18, 0.6), (150, 146, 138))
    block('Landing', (4.0, 0.5, -3.6), (1.8, 1.16, 2.6), (150, 146, 138)); prefabs.person(s, 'Emil', (2.4, 0.1, 14.0), 180, player=True)
    s.add('Camera', (2.0, 2.9, 5.5), turn=(0, -20), Camera={'projection': 'Perspective', 'fieldOfView': 60, 'nearPlane': 0.1, 'farPlane': 500.0}, AudioListener={})
    struck = [('Gunman1', (0.0, 0.05, 0.0), 0), ('Cop1', (1.6, 0.05, 0.0), 180), ('Man2', (4.0, 1.2, -2.6), 0), ('Leo', (7.0, 0.05, -0.45), 0), ('Gunman2', (-2.2, 0.05, 0.0), 0), ('Lady1', (-0.9, 0.05, 0.8), 180)]
    for k, (model, at, heading) in enumerate(struck): prefabs.person(s, model, at, heading, title=f'Struck{k}', keep=True, mind='None')
    s.add('Story', Sequence={'script': tales.spoken(s, 'give Shotgun 28\narm Emil Shotgun\nwait 0.5\n' + ''.join(f'hurt Struck{k} 400\n' for k in range(len(struck))) + 'wait 60\n'), 'autoStart': False}); s.write()
    # And whoever stands by when a car goes up, or before one that does not stop, is thrown.
    s, _ = scene('Dev/Thrown', 'day', at=(136.0, 0.2, 291.9), turn=-90, cars=0, walkers=0, police=0.0, story='hold\ncamera "Cam Blast"\nwait 0.5\nhurt Target 300\n')
    car(s, 'Calder', 'Grey', 'Target', (108.0, 289.72), -90); camera(s, 'Cam Blast', (117.0, 3.2, 297.0), (108.5, 1.6, 291.0), 55)
    for k, (model, at) in enumerate((('Man1', (105.6, 0.2, 292.0)), ('Gunman2', (109.6, 0.2, 291.8)), ('Lady2', (111.6, 0.2, 293.4)))): someone(s, model, f'Thrown{k}', at, 90, mind='None')
    s.write()
    lane = city.street_z(2) + city.LANE
    s, _ = scene('Dev/RunDown', 'day', at=(24.0, 0.2, lane + 4.0), turn=90, cars=0, walkers=0, police=0.0, story='seat Player Start wheel\n')
    car(s, 'Brannock', 'Red', 'Start', (20.0, lane), -90); someone(s, 'Man1', 'Struck', (62.0, 0.05, lane), 0, mind='None'); s.write()
    # A car going up, to be looked at: from a few paces, at the moment it does.
    s, _ = scene('Dev/BlastShow', 'day', at=(120.5, 0.2, 292.6), turn=-90, cars=0, walkers=0, police=0.0, story='hold\ncamera "Cam Blast"\nwait 0.5\nhurt Target 300\n')
    car(s, 'Calder', 'Grey', 'Target', (108.0, 289.72), -90); camera(s, 'Cam Blast', (118.5, 2.3, 296.5), (108.0, 2.2, 289.7), 55); s.write()
    # Who is to be arrested and lets an officer come up to him is taken in: in a free ride that costs money, and one is let go at the precinct.
    s, _ = scene('Dev/Arrest', 'day', at=(130.0, 0.2, 291.9), turn=-90, cars=0, walkers=0, police=0.0, freeRide=True, story='pay 80\ngive Pistol 14\nwait 0.5\nwanted 2\n')
    someone(s, 'Cop1', 'Officer', (133.0, 0.05, 291.9), 90, faction='Police', mind='Stand'); s.write()
    # What money buys: a doctor on foot, petrol at the wheel.
    s, _ = scene('Dev/Doctor', 'day', at=(130.0, 0.2, 291.9), turn=-90, cars=0, walkers=0, police=0.0, freeRide=True, story='pay 100\nhurt Emil 150\n')
    s.add('Surgery', (130.0, 0.15, 291.9), G_Service={'kind': 'doctor', 'reach': 3.0}); s.write()
    s, _ = scene('Dev/Pump', 'day', at=(130.0, 0.2, 291.9), turn=-90, cars=0, walkers=0, police=0.0, freeRide=True, story='pay 100\nseat Player Start wheel\n')
    one = car(s, 'Calder', 'Grey', 'Start', (123.0, 289.72), -90); s.entities[[e['id'] for e in s.entities].index(str(one))]['components']['LastTram.Car']['fuel'] = 4.0
    s.add('Pump', (123.0, 0.15, 289.72), G_Service={'kind': 'fuel', 'reach': 6.0}); s.write()
    # The town's gangsters leave one alone until one of them is hit: then all of them are after one.
    s, _ = scene('Dev/Mob', 'day', at=(130.0, 0.2, 291.9), turn=-90, cars=0, walkers=0, police=0.0, freeRide=True, story='wait 0.5\nhurt Mobster 10\n')
    someone(s, 'Gunman1', 'Mobster', (121.0, 0.05, 291.9), 90, faction='Mob', mind='Stand', bounty=True); someone(s, 'Gunman2', 'Mobster 2', (117.0, 0.05, 294.0), 90, faction='Mob', mind='Stand', bounty=True); s.write()
    # Who lies there with a gun has it taken from him; who stands there is spoken to and answers.
    s, _ = scene('Dev/Loot', 'day', at=(130.0, 0.2, 291.9), turn=-90, cars=0, walkers=0, police=0.0, freeRide=True, story='kill Mobster\n')
    someone(s, 'Gunman1', 'Mobster', (128.9, 0.05, 291.9), 90, faction='Mob', mind='Stand', bounty=True); s.write()
    s, _ = scene('Dev/Talk', 'day', at=(130.0, 0.2, 291.9), turn=-90, cars=0, walkers=0, police=0.0, freeRide=True)
    prefabs.person(s, 'Man1', (128.6, 0.2, 291.9), 90, title='Stranger', mind='Stand'); s.write()
    s, _ = scene('Dev/AskCop', 'day', at=(130.0, 0.2, 291.9), turn=-90, cars=0, walkers=0, police=0.0, freeRide=True)
    prefabs.person(s, 'Cop1', (128.6, 0.2, 291.9), 90, title='Stranger', faction='Police', mind='Stand'); s.write()
    # Out of a car one shoots through its own glass: a man who stands before it is hit.
    s, _ = scene('Dev/DriveBy', 'day', at=(130.0, 0.2, 291.9), turn=-90, cars=0, walkers=0, police=0.0, freeRide=True, story='give Tommy 100\nseat Player Start wheel\n')
    car(s, 'Calder', 'Grey', 'Start', (123.0, 289.72), -90); someone(s, 'Man2', 'Mark', (109.0, 0.05, 289.4), -90, faction='Rivals', mind='Stand'); s.write()
    # Who sits beside the driver of a car that chases holds his gun out of it and fires; and so does an officer who was told to.
    s, _ = scene('Dev/Gunmen', 'day', at=(130.0, 0.2, 291.9), turn=-90, cars=0, walkers=0, police=0.0, story='seat Player Start wheel\nseat C1 Chaser wheel\nseat C2 Chaser\nchase Chaser Start\n')
    car(s, 'Calder', 'Grey', 'Start', (123.0, 289.72), -90); car(s, 'Regent', 'Black', 'Chaser', (145.0, 284.5), -90)
    someone(s, 'Gunman2', 'C1', (145.0, 0.05, 282.0), -90, faction='Rivals'); someone(s, 'Gunman3', 'C2', (146.5, 0.05, 282.0), -90, faction='Rivals', arm='Tommy'); s.write()
    s, _ = scene('Dev/LawShoots', 'day', at=(130.0, 0.2, 291.9), turn=-90, cars=0, walkers=0, police=0.0, story='seat Player Start wheel\nseat C1 Law wheel\nseat C2 Law\npatrol Law\nwanted 3\n')
    car(s, 'Calder', 'Grey', 'Start', (123.0, 289.72), -90); car(s, 'Patrol', 'Black', 'Law', (147.0, 284.5), -90)
    someone(s, 'Cop1', 'C1', (145.0, 0.05, 282.0), -90, faction='Police', arm='Fists'); someone(s, 'Cop2', 'C2', (146.5, 0.05, 282.0), -90, faction='Police', arm='Fists'); s.write()
    # Whoever sits in a cab in a free ride is hailed by somebody on the pavement.
    s, _ = scene('Dev/Taxi', 'day', at=(130.0, 0.2, 291.9), turn=-90, cars=0, walkers=30, police=0.0, freeRide=True, story='seat Player Start wheel\n')
    car(s, 'Cab', 'Yellow', 'Start', (123.0, 289.72), -90); s.write()
    # The same to its end: the cab is put beside the fare, and then where the fare wants to go; it is paid.
    s, _ = scene('Dev/TaxiWhole', 'day', at=(130.0, 0.2, 291.9), turn=-90, cars=0, walkers=30, police=0.0, freeRide=True, story='seat Player Start wheel\nwait 9\ncabto\nwait 3\ncabto\nwait 3\n')
    car(s, 'Cab', 'Yellow', 'Start', (123.0, 289.72), -90); s.write()
    # The tunnel and a bridge, driven: by the town's own driving from the old town to the island under the river, and up on to
    # the iron bridge; and by whoever plays, with the foot down, in at one end of the tunnel and out at the other.
    zc = city.street_z(city.TUNNEL[1]); west = city.street_x(city.TUNNEL[0] - 1)
    s, _ = scene('Dev/TunnelTown', 'day', at=(west - 40.0, 0.2, zc + 9.0), turn=90, cars=0, walkers=0, police=0.0, story='seat Chauffeur Start wheel\ndrive Start TunnelEast 12\narrived Start\nset through true\nsave\n')
    car(s, 'Calder', 'Grey', 'Start', (west - 30.0, zc + city.LANE), -90); someone(s, 'Man1', 'Chauffeur', (west - 30.0, 0.05, zc + 5.0), 90); s.write()
    s, _ = scene('Dev/BridgeTown', 'day', at=(city.street_x(6) - 40.0, 0.2, city.street_z(2) + 9.0), turn=90, cars=0, walkers=0, police=0.0, story='seat Chauffeur Start wheel\ndrive Start Bridge2 10\narrived Start\nset over true\nsave\n')
    car(s, 'Calder', 'Grey', 'Start', (city.street_x(6) - 30.0, city.street_z(2) + city.LANE), -90); someone(s, 'Man1', 'Chauffeur', (city.street_x(6) - 30.0, 0.05, city.street_z(2) + 5.0), 90); s.write()
    s, _ = scene('Dev/TunnelPlayer', 'day', at=(west + 2.0, 0.2, zc + 9.0), turn=90, cars=0, walkers=0, police=0.0, story='seat Player Start wheel\n')
    car(s, 'Calder', 'Grey', 'Start', (west - 4.0, zc + city.LANE), -90); s.write()
    # A car that is shut is forced by holding the key; and gears changed by hand stay where they are put.
    s, _ = scene('Dev/Lock', 'day', at=(130.0, 0.2, 291.9), turn=-90, cars=0, walkers=0, police=0.0)      # Not a free ride: there the street has officers in it, and they would have seen it.
    one = car(s, 'Calder', 'Grey', 'Start', (129.5, 289.72), -90); s.entities[[e['id'] for e in s.entities].index(str(one))]['components']['LastTram.Car']['locked'] = True; s.write()
    s, _ = scene('Dev/Gears', 'day', at=(130.0, 0.2, 291.9), turn=-90, cars=0, walkers=0, police=0.0, freeRide=True, story='seat Player Start wheel\n')
    car(s, 'Calder', 'Grey', 'Start', (123.0, 289.72), -90); s.write()
    # A time that was given runs out, and that is the end of it.
    s, _ = scene('Dev/Clock', 'day', at=(130.0, 0.2, 291.9), turn=-90, cars=0, walkers=0, police=0.0, story='clock 2 "Too late."\n'); s.write()
    # A car that is driven into a wall has its front pushed in.
    s, _ = scene('Dev/Dent', 'day', at=(130.0, 0.2, 291.9), turn=-90, cars=0, walkers=0, police=0.0, story='seat Player Start wheel\n')
    car(s, 'Calder', 'Grey', 'Start', (123.0, 281.0), 180); s.write()
    # A room is gone into by its door in the street, and left by the door in the room.
    hx = city.street_x(9) + city.ROAD / 2 + city.WALK + city.BLOCK_W / 2; hz = city.ROAD / 2 + city.WALK + 13 * city.BAY
    s, _ = scene('Dev/Rooms', 'day', at=(hx, 0.3, hz + 1.7), turn=180, cars=0, walkers=0, police=0.0); s.write()
    # A car of the police has two officers in it.
    s, _ = scene('Dev/Patrols', 'day', at=(130.0, 0.2, 291.9), turn=-90, cars=8, walkers=0, police=1.0); s.write()
    # Whoever is wanted in a full street has those after him who are near, and then a car from the precinct: not a whole one out of the air.
    s, _ = scene('Dev/Called', 'day', at=(130.0, 0.2, 291.9), turn=-90, cars=21, walkers=40, police=0.12, freeRide=True, story='give Pistol 14\nwait 10\nwanted 3\n'); s.write()
    # How sharply a car turns and in how many metres it stops: on a floor, with nothing in its way.
    s, _ = scene('Dev/Pad', 'day', at=(0.0, 0.2, 3.0), turn=0, town=False, story='seat Player Start wheel\n'); s.entities = [e for e in s.entities if e['name'] not in ('City', 'Country')]
    s.add('Floor', (0, -0.5, 0), BoxCollider={'size': [3000, 1, 3000]}); car(s, 'Calder', 'Grey', 'Start', (0.0, 0.0), 0); s.write()
    # Into the lake off its bank, and into the river from above: whoever sits in the car is drowned.
    land = lands.make(); x, y, z, h = land.shore(60, 9.0); x += lands.OX; z += lands.OZ
    s, _ = country('Dev/Lake', 'day', (x, y + 0.2, z, h), story='seat Player Start wheel\n'); prefabs.car(s, 'Calder', 'Grey', INFO['Calder'], (x, y + 0.3, z), h, title='Start'); s.write()
    middle = sum(city.walls(city.RIVERS[0])) / 2
    s, _ = scene('Dev/Merrow', 'day', at=(130.0, 0.2, 291.9), turn=-90, cars=0, walkers=0, police=0.0, freeRide=True, story='seat Player Start wheel\n'); car(s, 'Calder', 'Grey', 'Start', (middle, city.street_z(2) + 40.0), 0)
    next(e for e in s.entities if e['name'] == 'Start')['components']['CNA.Transform']['position'][1] = 3.0; s.write()
    # The law is where its officers are. A car taken behind an officer's back is not his business; before his eyes it is.
    for name, heading in (('Unseen', 90), ('Seen', -90)):      # Somebody turned by 90 looks east, by -90 west: the car is to the west of him.
        s, _ = scene('Dev/' + name, 'day', at=(130.0, 0.2, 291.9), turn=-90, cars=0, walkers=0, police=0.0)
        one = car(s, 'Calder', 'Grey', 'Start', (129.5, 289.72), -90); s.entities[[e['id'] for e in s.entities].index(str(one))]['components']['LastTram.Car']['locked'] = True
        someone(s, 'Cop1', 'Officer', (150.0, 0.05, 291.9), heading, faction='Police', mind='Stand'); s.write()
    # An officer on foot runs as a man runs: who drives away leaves him behind, and he is not suddenly at the door.
    s, _ = scene('Dev/Outrun', 'day', at=(130.0, 0.2, 291.9), turn=-90, cars=0, walkers=0, police=0.0, story='seat Player Start wheel\nwait 0.5\nwanted 2\n')
    car(s, 'Calder', 'Grey', 'Start', (129.5, 289.72), -90); someone(s, 'Cop1', 'Officer', (122.0, 0.05, 291.9), -90, faction='Police', mind='Stand'); s.write()
    # Nor does he push a car along the street: he comes up to it and that is where he stops.
    s, _ = scene('Dev/Push', 'day', at=(130.0, 0.2, 291.9), turn=-90, cars=0, walkers=0, police=0.0, story='seat Player Start wheel\nwait 0.5\nwanted 2\n')
    car(s, 'Calder', 'Grey', 'Start', (129.5, 289.72), -90); someone(s, 'Cop1', 'Officer', (140.0, 0.05, 289.72), 90, faction='Police', mind='Stand'); s.write()
    # Where a street was never cut through, a car of the town turns off before the walk under the trees.
    gx, gz = city.street_x(12) + 30.0, city.street_z(2) + city.LANE
    s, _ = scene('Dev/Green', 'day', at=(gx - 6.0, 0.2, gz + 9.0), turn=-90, cars=0, walkers=0, police=0.0, story='seat Driver Mover wheel\nwait 0.3\ntown Mover\n')
    car(s, 'Calder', 'Grey', 'Mover', (gx, gz), -90); someone(s, 'Man1', 'Driver', (gx, 0.05, gz + 3.3), 90); s.write()
    # Somebody of the street who stands before a car steps out of its way when its horn sounds.
    s, _ = scene('Dev/HornAside', 'day', at=(130.0, 0.2, 291.9), turn=-90, cars=0, walkers=0, police=0.0, freeRide=True, story='seat Player Start wheel\n')
    car(s, 'Calder', 'Grey', 'Start', (129.5, 289.72), -90); prefabs.person(s, 'Man2', (138.0, 0.2, 289.72), 90, title='Idler', mind='Stand'); s.write()
    # Out of town one hears wind and birds and the music of the road, not the town and its tunes.
    s, _ = scene('Dev/Outside', 'day', at=(city.street_x(5), 1.2, city.NORTH - 90.0), turn=0, cars=0, walkers=0, police=0.0); s.write()
    # Over a crossing against the light before an officer's eyes: a fine. The light of this crossing is red for those
    # who come along the street from the seventh second to the thirtieth.
    s, _ = scene('Dev/RedLight', 'day', at=(130.0, 0.2, 291.9), turn=-90, cars=0, walkers=0, police=0.0, story='seat Player Start wheel\n')
    car(s, 'Calder', 'Grey', 'Start', (129.5, city.street_z(4) + city.LANE), -90); someone(s, 'Cop1', 'Officer', (city.street_x(2) - 7.4, 0.05, city.street_z(4) + 7.7), 90, faction='Police', mind='Stand'); s.write()
    # A car that is shot at has its glass in stars before long.
    s, _ = scene('Dev/Glass', 'day', at=(124.6, 0.2, 288.4), turn=90, cars=0, walkers=0, police=0.0, story='wait 0.5\n' + 'hurt Start 2\n' * 16)
    car(s, 'Calder', 'Grey', 'Start', (129.5, 289.72), -90); s.write()
    # East of the channel no two blocks are as wide: the cars of the town and those on foot keep to the streets there all the same.
    ex, ez, _ = city.laid(city.street_x(15) + 10.0, city.street_z(3) + 9.0)      # On the pavement, where the bent street has it.
    s, _ = scene('Dev/East', 'day', at=(ex, 0.2, ez), turn=90, cars=14, walkers=12, police=0.0); s.write()
    # Faces, to be looked at: eyes that blink and heads that turn to whoever speaks.
    s, _ = scene('Dev/Faces', 'day', at=(140.0, 0.2, 280.0), turn=90, cars=0, walkers=0, police=0.0, story='hold\ncamera "Cam Faces"\nwait 1.9\ntalk Two 4\nwait 4\n')
    for name, who, x in (('One', 'Clara', 125.0), ('Two', 'Marchetti', 125.75), ('Three', 'Cop1', 126.5)): someone(s, who, name, (x, 0.05, 283.0), 180, mind='Stand')
    camera(s, 'Cam Faces', (125.75, 1.72, 281.3), (125.75, 1.62, 283.0), 38); s.write()
    # The doors of the other bodies, to be looked at: a roadster, a coupe, a lorry and a car of the police, somebody getting into each.
    s, _ = scene('Dev/DoorShow', 'day', at=(129.0, 0.2, 280.0), turn=0, cars=0, walkers=0, police=0.0, story='hold\ncamera "Cam Doors"\nwait 0.5\n' + ''.join(f'seat Man{k} Show{k} wheel\n' for k in range(1, 5)))
    for k, name in enumerate(('Tolland', 'Lark', 'Hauler', 'Pursuit'), 1):
        x = 111.0 + k * 7.0; tint = next(iter(INFO[name]['colours'])); car(s, name, tint, f'Show{k}', (x, 289.72), -90); someone(s, f'Man{k}', f'Man{k}', (x - 0.4, 0.05, 288.1), 0)
    camera(s, 'Cam Doors', (125.5, 3.4, 279.5), (128.5, 0.8, 289.0), 62); s.write()
    # Into a car by its door, and out of it by its door.
    s, _ = scene('Dev/Enter', 'day', at=(128.2, 0.2, 286.2), turn=0, cars=0, walkers=0, police=0.0, freeRide=True)
    car(s, 'Marlow', 'Maroon', 'Start', (129.5, 289.72), -90); s.write()
    # Whoever sits at the wheel is had out of the car by its door, stands in the street and takes to his heels; one of the
    # mob does not, and the one beside him does not either.
    for name, who, faction in (('PullOut', ('Man2',), 'Civilian'), ('PullMob', ('Gunman1', 'Gunman2'), 'Mob')):
        s, _ = scene('Dev/' + name, 'day', at=(128.2, 0.2, 286.2), turn=0, cars=0, walkers=0, police=0.0, freeRide=True, story=''.join(f'seat Rider{k} Start {seat}\n' for k, seat in zip(range(len(who)), ('wheel', 'beside'))))
        car(s, 'Marlow', 'Maroon', 'Start', (129.5, 289.72), -90)
        for k, one in enumerate(who): prefabs.person(s, one, (120.0 + k, 0.2, 293.0), 90, title=f'Rider{k}', mind='Stand', faction=faction, grit=0.0)
        s.write()
    # And one who will not have it: he has the thief out of his car again, and sees him off with his fists.
    s, _ = scene('Dev/PullBack', 'day', at=(128.2, 0.2, 286.2), turn=0, cars=0, walkers=0, police=0.0, freeRide=True, story='seat Rider0 Start wheel\n')
    car(s, 'Marlow', 'Maroon', 'Start', (129.5, 289.72), -90); prefabs.person(s, 'Man2', (120.0, 0.2, 293.0), 90, title='Rider0', mind='Stand', grit=1.0); s.write()
    # In a race the faster one does not stay behind the slower: it goes past, and neither is the worse for it.
    land = lands.make(); foot = land.place(6, -6.0); s, _ = scene('Dev/Overtake', 'day', at=(foot[0], foot[1] + 0.3, foot[2]), turn=foot[3], cars=0, walkers=0, police=0.0, story='seat N1 Slow wheel\nseat N2 Quick wheel\nroad Slow 12\nroad Quick 24\nrace 2 Slow Quick\n')
    for title, model, tint, who, name, i in (('Slow', 'Lark', 'Red', 'Man1', 'N1', 12), ('Quick', 'Comet', 'Silver', 'Gunman1', 'N2', 9)):
        x, y, z, h = land.place(i, 0.0); prefabs.car(s, model, tint, INFO[model], (x, y + 0.3, z), h, title=title); px, py, pz, ph = land.place(i, 3.4); someone(s, who, name, (px, py, pz), ph)
    s.write()
    # A car with no wheels left goes nowhere, whatever the foot does.
    s, _ = scene('Dev/NoWheels', 'day', at=(130.0, 0.2, 291.9), turn=-90, cars=0, walkers=0, police=0.0, freeRide=True, story='seat Player Start wheel\nwait 0.5\nunwheel Start\n')
    car(s, 'Calder', 'Grey', 'Start', (129.5, 289.72), -90); s.write()
    # The town has wards, each with a tune: whoever walks out of one into another is told its name and hears the other tune come up.
    s, _ = scene('Dev/Quarter', 'day', at=(city.street_x(3) + 30.0, 0.2, city.street_z(2) - 5.0), turn=0, cars=0, walkers=0, police=0.0); s.write()
    # A shot at a wheel lets the air out, a second takes the wheel off, and the car is none the worse for either.
    s, _ = scene('Dev/Wheel', 'day', at=(129.5, 0.2, 285.5), turn=-90, cars=0, walkers=0, police=0.0, story='give Pistol 14\nwait 0.5\nshoot Emil "Wheel RL"\nwait 1.0\nshoot Emil "Wheel RL"\nwait 1.0\nshoot Emil "Wheel FL"\n')
    car(s, 'Calder', 'Grey', 'Start', (129.5, 289.72), -90); s.write()
    # Beasts: pigeons on the path of a park, which go up when somebody runs at them; the dog of the farm, who comes to see
    # who that is; and a herd that hears a shot.
    s, _ = scene('Dev/Flock', 'day', at=(229.2, 0.25, 68.0), turn=180, cars=0, walkers=0, police=0.0); s.write()
    F = lambda lx, lz, turn=0.0: lands.beside(lands.make(), 'farm', lx, lz, turn)
    x, y, z, turn = F(5.0, 19.5, 180); s, _ = scene('Dev/Yard', 'day', at=(x, y + 0.2, z), turn=turn, cars=0, walkers=0, police=0.0); s.write()
    x, y, z, turn = F(10.0, 30.0, 0); s, _ = scene('Dev/Herd', 'day', at=(x, y + 0.2, z), turn=turn, cars=0, walkers=0, police=0.0, story='give Pistol 14\nwait 1.5\nshoot Emil "Cow 3"\n'); s.write()
    # A fence stops whoever walks, and a car goes through it: from the west into the pasture of the farm.
    x, y, z, turn = F(-22.0, 42.0, 90); s, _ = scene('Dev/Fenced', 'day', at=(x, y + 0.2, z), turn=turn, cars=0, walkers=0, police=0.0); s.write()
    x, y, z, turn = F(-34.0, 42.0, -90); s, _ = scene('Dev/Fence', 'day', at=(x, y + 0.2, z + 3.0), turn=turn, cars=0, walkers=0, police=0.0, story='seat Player Rammer wheel\n'); prefabs.car(s, 'Calder', 'Grey', INFO['Calder'], (x, y + 0.3, z), turn, title='Rammer'); s.write()
    # A car of the town that finds another left in its lane does not stand behind it for good: it backs off and goes round.
    s, _ = scene('Dev/Round', 'day', at=(96.0, 0.2, 296.5), turn=-90, cars=0, walkers=0, police=0.0, story='seat Driver Mover wheel\nwait 0.3\ntown Mover\n')
    car(s, 'Calder', 'Grey', 'Mover', (100.0, 289.72), -90); car(s, 'Marlow', 'Blue', 'Left', (120.0, 289.72), -90); someone(s, 'Man1', 'Driver', (100.0, 0.05, 293.0), 90); s.write()

def make():
    trials()
    carshot(); tramshot(); railshow(); levelcrossing(); wheatfield(); showers(); downpour(); gaits(); seats(); tours(); tutorial(); tutorial('Dev/Tutorialwhole', test=True)
    for chapter in TALES: tale(chapter)
    tale(3, test=True)
    for chapter, (talk, hobbs, gift) in BARS.items(): bar(chapter, talk, hobbs, gift); bar(chapter, talk, hobbs, gift, test=True)
    talk = ('say Emil38 "The Heron was dark when I came by in the morning. Chairs on the floor. The mirror behind the bar was in the sink."',
            '''say Clara "Emil! They came at four. Nico opened the yard gate for them himself. I saw him do it."
say Emil "Mr. Marchetti?"
say Clara "They took him. Alive. Rourke wants the ledger, and he wants to be handed it. They have gone to the car depot. Your depot."
say Emil "Nico knows I know that hall."
say Clara "Then he knows you will come. Oh, Emil. Do not go there to be brave. Go there to be quick."''')
    hobbs = 'say Hobbs "They did not think an old man worth a bullet. Take all of it, son. Every drum I have. I will not be needing the shelf space."'
    bar(7, talk, hobbs, 'give Tommy 200\ngive Pistol 35\nheal Emil', who='Clara', evening=False); bar(7, talk, hobbs, 'give Tommy 200\ngive Pistol 35\nheal Emil', who='Clara', evening=False, test=True)
    for build in (harvest, shore_road_race, quiet_car, inventory, last_stop): build(); build(f'Dev/M{build.__defaults__[0][-1]}whole', test=True)
