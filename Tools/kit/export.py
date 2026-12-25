"""What the game's own code has to know of what these tools made: written as headers into Source."""
import numpy as np
from . import cars, city, props
from .project import ROOT, asset, write_if_new

def header(town, info):
    out = ['// Written by Tools/make.py from Tools/kit/city.py: the measures of Port Merrow. Do not change it here.', '#pragma once', '', 'namespace City', '{',
           f'    inline constexpr int kColumns = {city.COLUMNS}, kRows = {city.ROWS};',
           '    /** @brief What leads east from each crossing, street by street from the north: - a street, B a bridge, T the way under the river, a blank open water. */',
           '    inline constexpr const char* kEast[] = {' + ', '.join('"' + ''.join(city.link(i, j) for i in range(city.COLUMNS)) + '"' for j in range(city.ROWS + 1)) + '};',
           f'    inline constexpr float kStepX = {city.STEP_X:.3f}f, kStepZ = {city.STEP_Z:.3f}f, kRoad = {city.ROAD:.2f}f, kWalk = {city.WALK:.2f}f, kKerb = {city.KERB:.2f}f, kLane = {city.LANE:.2f}f, kElDeck = {city.City.EL_DECK + 0.95:.2f}f;',
           '    /** @brief Where the middle of each street that runs north and south lies, from the west: the blocks between them are not all as wide. One more than there are columns. */',
           '    inline constexpr float kStreetX[] = {' + ', '.join(f'{city.street_x(i):.3f}f' for i in range(city.COLUMNS + 1)) + '};',
           '    /** @brief What stands in each block, row by row from the north: H homes, R tenements, S shops, D downtown, P park, C church, T theatre, L police, Y depot, B the Blue Heron, W warehouses, O the hospital, G the garage, V water. */',
           '    inline constexpr const char* kLayout[] = {' + ', '.join(f'"{row}"' for row in city.LAYOUT) + '};',
           '    /** @brief The wards of the town, and for each block, row by row from the north, the number of the one it is in. */',
           '    inline constexpr const char* kQuarterNames[] = {' + ', '.join(f'"{name}"' for name, _ in city.WARDS) + '};',
           '    inline constexpr const char* kQuarters[] = {' + ', '.join('"' + ''.join(str(city.ward(i, j)) for i in range(city.COLUMNS)) + '"' for j in range(city.ROWS)) + '};',
           '    struct Place { const char* name; float x, z; };', '    inline constexpr Place kPlaces[] = {']
    out += [f'        {{"{name}", {city.laid(x, z)[0]:.2f}f, {city.laid(x, z)[1]:.2f}f}},' for name, (x, z) in sorted(town.marks.items())] + ['    };']
    out += ['    /** @brief The part of the town whose streets are bent: west, north, east, south; and how far they leave their lines. See Roads::bend. */',
            f'    inline constexpr float kBent[] = {{{city.BENT[0]:.3f}f, {city.BENT[1]:.3f}f, {city.BENT[2]:.3f}f, {city.BENT[3]:.3f}f}}, kSway[] = {{{city.SWAY[0]:.2f}f, {city.SWAY[1]:.2f}f}};']
    for name, loop in (('kTram', town.tram_path), ('kEl', town.el_path)):
        out += [f'    inline constexpr float {name}[][2] = {{' + ', '.join(f'{{{x:.2f}f, {z:.2f}f}}' for x, z in loop) + '};']
    stops = [((city.street_x(a) + city.street_x(b)) / 2, city.street_z(3) + city.LANE) for a, b in ((2, 3), (4, 5))] + [(city.street_x(6) - city.LANE, (city.street_z(3) + city.street_z(5)) / 2)] \
          + [((city.street_x(a) + city.street_x(b)) / 2, city.street_z(5) - city.LANE) for a, b in ((5, 6), (3, 4))] + [(city.street_x(2) + city.LANE, (city.street_z(3) + city.street_z(5)) / 2)]
    out += ['    /** @brief Where the streetcar stops. */', '    inline constexpr float kTramStops[][2] = {' + ', '.join(f'{{{x:.2f}f, {z:.2f}f}}' for x, z in stops) + '};']
    stations = [(city.street_x(3) - city.STEP_X / 2 + 2, city.street_z(2)), (city.street_x(2) - city.STEP_X / 2 + 2, city.street_z(4))]
    out += ['    /** @brief The middle of each station of the elevated. */', '    inline constexpr float kElStops[][2] = {' + ', '.join(f'{{{x:.2f}f, {z:.2f}f}}' for x, z in stations) + '};']
    from . import boats
    for name, loop in boats.rounds().items():
        out += [f'    /** @brief The round of a boat: {name}. */', f'    inline constexpr float kBoat{name}[][2] = {{' + ', '.join(f'{{{x:.1f}f, {z:.1f}f}}' for x, z in loop) + '};']
    out += ['    inline constexpr float kWater = -0.55f;  ///< How high the river and the lake stand.']
    from . import maps
    out += ['    /** @brief What the map of the game shows, in metres of the town; and how large it lies on the window. */',
            f'    inline constexpr float kMapWest = {maps.WEST:.1f}f, kMapNorth = {maps.NORTH:.1f}f, kMapEast = {maps.EAST:.1f}f, kMapSouth = {maps.SOUTH:.1f}f, kMapWide = {maps.WIDE:.1f}f, kMapHigh = {maps.HIGH:.1f}f;',
            '    /** @brief The same of the sheet of the country north of the town; and where the town ends. */',
            f'    inline constexpr float kRegionWest = {maps.RWEST:.1f}f, kRegionNorth = {maps.RNORTH:.1f}f, kRegionEast = {maps.REAST:.1f}f, kRegionSouth = {maps.RSOUTH:.1f}f, kRegionWide = {maps.RWIDE:.1f}f, kRegionHigh = {maps.RHIGH:.1f}f, kNorth = {city.NORTH:.1f}f;']
    out += ['}', '', 'namespace Stock', '{', '    /** @brief The material of a car that has burnt out. */', f'    inline constexpr const char* kBurnt = "{asset("Materials/Burnt.cnamaterial")}";', '    /** @brief The glass of a car that a shot has gone through. */', f'    inline constexpr const char* kShattered = "{asset("Materials/Shattered.cnamaterial")}";', '    /** @brief The glass of a car for whoever looks out through it; and what one sees of oneself then: two arms. */', f'    inline constexpr const char* kPane = "{asset("Materials/Pane.cnamaterial")}";', f'    inline constexpr const char* kArms = "{asset("Models/People/EmilArms.glb")}";', '    /** @brief A model of car: the prefabs it comes as, by colour, and how it goes. */',
            '    struct CarModel { const char* name; const char* prefabs[6]; float topSpeed, length; const char* says; };', '    inline constexpr CarModel kCars[] = {']
    says = {'Marlow': 'Marlow Six, 1929. Four doors, forty horses, and nothing to be ashamed of.', 'Lark': 'Lark Coupe, 1930. Light on its feet, and the rumble seat is a promise.',
            'Comet': 'Comet Speedster, 1931. Built for Shore Road on a Sunday.', 'Regent': 'Regent Eight, 1931. A drawing room that does seventy.',
            'Delmar': 'Delmar Model D, 1926. Half the town learned to drive in one, and it has forgiven them.', 'Sovereign': 'Sovereign Twelve, 1930. Seven seats, a glass behind the driver, and a bill to match.',
            'Wren': 'Wren Runabout, 1928. Two seats, one door that works, all the fun there is for the money.', 'Baron': 'Baron Sport Coupe, 1931. A long bonnet with a short excuse behind it.',
            'Harrow': 'Harrow Tourer, 1929. Four seats and no roof, for those who trust the weather of the lake.', 'Calder': 'Calder Eight, 1931. What a bank manager drives, and a bank robber after him.',
            'Tolland': 'Tolland half-ton pick-up. Every farm north of the town has one, and a dog in the back of it.',
            'Ardent': 'Ardent Streamline, 1931. Three were built. It does a hundred and fifteen, and it looks it standing still.', 'Vandal': 'The Vandal. A Wren with an engine out of something much larger, by a mechanic who should have known better.',
            'Brannock': 'Brannock Special. It won on Shore Road in 1930 and has not been allowed back. A hundred and forty miles an hour.',
            'Cab': 'A cab of the Merrow Cab Company. It knows every street and will not be hurried.', 'Patrol': 'Patrol car of the 9th Precinct. Faster than it looks.',
            'Trooper': 'Highway patrol car of the county. Twelve cylinders, for Shore Road and whoever races on it.',
            'Pursuit': 'Pursuit car of the 9th Precinct, 1931. Eight cylinders, bought after too many Regents got away.',
            'Hauler': 'Hauler one-and-a-half ton lorry. It carries anything, slowly.', 'Parcel': 'Parcel delivery van. Bread in the morning, something else at night.'}
    for name, one in info.items():
        ids = ', '.join(f'"{asset(f"Prefabs/Cars/{name}{tint}.cnaprefab")}"' for tint in one['colours'])
        out.append(f'        {{"{name}", {{{ids}}}, {one["speed"]:.1f}f, {one["rear"] - one["front"]:.2f}f, "{says[name]}"}},')
    out += ['    };', '    struct Figure { const char* name; const char* prefab; };', '    inline constexpr Figure kPeople[] = {']
    from .prefabs import PEOPLE
    out += [f'        {{"{name}", "{asset(f"Prefabs/People/{name}.cnaprefab")}"}},' for name in PEOPLE] + ['    };', '}', '']
    from . import voices
    quoted = lambda words: '"' + words.replace('\\', '\\\\').replace('"', '\\"') + '"'
    out += ['namespace Talk', '{', '    /** @brief What people in the street say when one speaks to them, and what one says first. Each is a sound of the scene too: "Chat T3". */']
    for name, lines in (('kHello', voices.HELLO), ('kTown', voices.TOWN), ('kLaw', voices.LAW), ('kMob', voices.MOB), ('kOwner', voices.OWNER),
                        ('kAsk', voices.ASK), ('kWay', voices.WAY), ('kBeat', voices.BEAT), ('kCoat', voices.COAT), ('kShy', voices.SHY)):
        out += [f'    inline constexpr const char* {name}[] = {{' + ', '.join(quoted(words) for words in lines) + '};']
    out += ['}', '']
    from .views import CARDS
    out += ['namespace Cards', '{', '    /** @brief The postcard one looks at while a scene is loaded, and what is written on it. */', '    struct Card { const char* scene; const char* picture; const char* says; };', '    inline constexpr Card kCards[] = {']
    out += [f'        {{"Scenes/{scene}.cnascene", "{asset(f"Textures/Loading/{name}.jpg")}", {quoted(card["says"])}}},' for name, card in CARDS.items() for scene in card['for']] + ['    };', '}', '']
    write_if_new(ROOT / 'Source' / 'City.hpp', '\n'.join(out))

def lips():
    """Written last, when every scene has asked for what is said in it."""
    from . import lips as read, voices
    chat = voices.chatter(); write_if_new(ROOT / 'Source' / 'Lips.hpp', read.export([(name, name) for name in voices.SAID - {sound for _, sound in chat}] + chat))

def country(land):
    from . import country as lands_; lands_ox, lands_oz = lands_.OX, lands_.OZ
    """The road of the country, for the cars that the game drives there: every other point of it."""
    from . import meadow, railway; rails = land.rails; ends = (railway.MOUTHS[0] - 48.0, railway.MOUTHS[1] + 48.0); stations = list(np.arange(ends[0], ends[1], 6.0)) + [ends[1]]
    out = ['// Written by Tools/make.py from Tools/kit/country.py: the road north of Port Merrow. Do not change it here.', '#pragma once', '', 'namespace Country', '{',
           '    inline constexpr float kRoad[][3] = {' + ', '.join(f'{{{x + lands_ox:.1f}f, {land.level[i] + 0.1:.2f}f, {z + lands_oz:.1f}f}}' for i, (x, z) in enumerate(land.path) if i % 2 == 0) + '};',
           '    /** @brief The roads from the town to that one, each from where a street of the town ends to where it joins: all their points one after another, and how many each has. */',
           '    inline constexpr float kWays[][3] = {' + ', '.join(f'{{{x + lands_ox:.1f}f, {high[i] + 0.1:.2f}f, {z + lands_oz:.1f}f}}' for line, high, _ in land.ways for i, (x, z) in enumerate(line) if i % 2 == 0) + '};',
           '    inline constexpr int kWayPoints[] = {' + ', '.join(str(len(range(0, len(line), 2))) for line, _, _ in land.ways) + '};',
           '    /** @brief The railway from west to east, from forty-eight metres inside the one hill to as far inside the other, a point every six metres; how high it says is where the wheels run. */',
           '    inline constexpr float kTrack[][3] = {' + ', '.join(f'{{{p[0] + lands_ox:.2f}f, {y:.3f}f, {p[1] + lands_oz:.2f}f}}' for p, y, _ in (rails.at(v) for v in stations)) + '};',
           '    /** @brief How far along it the two tunnels end, and where Shore Road goes over it. */', f'    inline constexpr float kMouths[] = {{{railway.MOUTHS[0] - ends[0]:.1f}f, {railway.MOUTHS[1] - ends[0]:.1f}f}}, kLevelCrossing = {rails.crossing - ends[0]:.1f}f;',
           '    /** @brief The trains: how long each is, how fast it goes, when it is first at the end of the line, and whether it goes east; and after how many seconds each comes again. */',
           '    struct Train { const char* name; float length, speed, first; bool east; };', '    inline constexpr Train kTrains[] = {' + ', '.join(f'{{"{name}", {railway.places(cars)[1]:.1f}f, {speed:.1f}f, {first:.1f}f, {str(east).lower()}}}' for name, cars, speed, first, east in railway.TRAINS) + '};',
           f'    inline constexpr float kTrainsEvery = {railway.EVERY:.1f}f;',
           '    /** @brief What grows out there, in squares: rows from north to south, each a letter and how often it comes. g grass, h wheat, f what is under trees, r reeds, a point nothing. */',
           '    inline constexpr const char* kGrows[] = {', *(f'        "{row}",' for row in meadow.packed(land.grows)), '    };',
           '    /** @brief The north-western corner of that, and how wide a square is. */', f'    inline constexpr float kGrowsFrom[] = {{{lands_ox:.1f}f, {lands_oz:.1f}f}}, kGrowsSide = {meadow.PATCH:.1f}f;', '}', '']
    write_if_new(ROOT / 'Source' / 'Country.hpp', '\n'.join(out))
