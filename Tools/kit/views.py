"""The picture postcards one looks at while a scene is loaded: where each was taken, what is written on it, and for which scenes it is.

Tools/postcards.py takes them; `ui.loading` puts the one of a scene into it, and the game knows from Source/City.hpp
which to show on its way to another.
"""
# view: the eye, what it looks at, the time of the day, and how wide.
CARDS = {
    'avenue': {'view': ((177.6, 2.2, 262.0), (187.0, 2.2, 295.0), 'dusk', 55.0), 'says': 'Orpheum Avenue in the evening', 'for': ('Menu', 'Intro')},
    'depot': {'view': ((556.0, 1.6, 281.0), (590.0, 3.0, 262.0), 'night', 58.0), 'says': '1.  The Last Tram', 'for': ('Tale1', 'Mission1')},
    'heron': {'view': ((136.0, 1.8, 281.0), (127.0, 3.0, 297.0), 'overcast', 58.0), 'says': '2.  A Cup of Rye', 'for': ('Mission2',)},
    'harvest': {'view': ((1138.4, 20.8, -709.7), (1108.1, 22.7, -726.5), 'dusk', 48.0), 'says': '3.  Harvest', 'for': ('Tale3', 'Bar3', 'Mission3')},
    'shore': {'view': ((1567.0, 6.0, -960.0), (1552.0, 4.0, -1010.0), 'day', 55.0), 'says': '4.  Shore Road', 'for': ('Bar4', 'Mission4')},
    'elevated': {'view': ((262.0, 1.7, 131.0), (225.0, 7.0, 145.0), 'overcast', 58.0), 'says': '5.  The Quiet Car', 'for': ('Tale5', 'Bar5', 'Mission5')},
    'quay': {'view': ((300.0, 1.75, 446.0), (311.0, 2.4, 441.0), 'dusk', 55.0), 'says': '6.  Inventory', 'for': ('Bar6', 'Mission6')},
    'rails': {'view': ((566.0, 1.7, 259.0), (592.0, 3.2, 276.0), 'dusk', 58.0), 'says': '7.  Last Stop', 'for': ('Tale7', 'Bar7', 'Mission7')},
    'island': {'view': ((640.0, 14.0, -20.0), (760.0, 6.0, 60.0), 'day', 55.0), 'says': 'Port Merrow: the Exchange', 'for': ('FreeRide', 'Tutorial')},
    'night': {'view': ((152.0, 1.8, 294.0), (120.0, 3.2, 283.0), 'night', 58.0), 'says': 'Port Merrow by night', 'for': ('FreeRideNight', 'FreeRideExtreme')},
    'lake': {'view': ((650.0, 3.5, -985.0), (624.0, 3.0, -1018.0), 'day', 55.0), 'says': 'Loon Lake: the boat house', 'for': ('Country',)},
}
