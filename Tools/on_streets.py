#!/usr/bin/env python3
"""Whether everybody in a dumped world is where they belong: cars that drive on a street, those who stroll on a street
or its pavement, and none in the middle of a block. Reckons on the straight plan of the town, so it holds where the
streets are bent too. Prints True, or who is not and False."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import city

world = json.load(open(sys.argv[1])); xs = [city.street_x(i) for i in range(city.COLUMNS + 1)]; zs = [city.street_z(j) for j in range(city.ROWS + 1)]; drivers = strollers = 0; good = True
for one in world['entities']:
    x, z = (float(v) for v in city.straight(one['position'][0], one['position'][2])); off = min(min(abs(x - s) for s in xs), min(abs(z - s) for s in zs))
    car, person = one['components'].get('LastTram.Car', {}), one['components'].get('LastTram.Person', {}); far = None
    if car.get('driver') == 'Traffic': drivers += 1; far = city.ROAD / 2 + 1.5
    if person.get('mind') == 'Stroll': strollers += 1; far = city.ROAD / 2 + city.WALK + 2.0
    if far is not None and off > far: print(f"{one['name']} is {off:.1f} m from the middle of the nearest street, at {one['position']}", file=sys.stderr); good = False
if drivers < 4: print(f'only {drivers} cars drive', file=sys.stderr); good = False
print(good)
