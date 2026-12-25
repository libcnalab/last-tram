"""The doors one goes through. Everywhere else a door is part of the picture of its house; these three are cut out of the
wall, and have a passage behind them, a leaf that swings into it, and at its end what one sees of the room."""
import math
import numpy as np
from .shapes import Material, Shape

DEEP, SUNK, HINGE = 1.55, 0.2, 86.0      # The passage, from the wall in; how far back the leaf hangs; how far it opens, in degrees.
ROOM = (1.1, 2.2)                        # A door as one sees it from within: how wide, how high.

class Doorway:
    """@ivar x, z The middle of it, at the wall, on the plan. @ivar out Which way it looks: 1 south, -1 north.
    @ivar low, high From the ground under the town. @ivar front The picture of the house and, in metres from where that begins, the middle of the door in it; or none."""
    def __init__(self, name, x, z, out, wide, low, high, front=None):
        self.name, self.x, self.z, self.out, self.wide, self.low, self.high, self.front = name, x, z, out, wide, low, high, front
    def stands(self, away=0.7): return self.name, self.x, self.z + self.out * away, 0 if self.out > 0 else 180

def pierce(shape, x0, x1, y0, y1, z0, z1):
    """Takes out of a shape what lies between these: of a wall, a hole. Only triangles that lie wholly between z0 and z1 are cut."""
    from .city import split
    for material, soups in shape.parts.items():
        rows = np.concatenate([np.hstack(one) for one in soups]).reshape(-1, 3, 8); low, high = rows[:, :, :3].min(1), rows[:, :, :3].max(1)
        here = (low[:, 2] > z0) & (high[:, 2] < z1) & (low[:, 0] < x1) & (high[:, 0] > x0) & (low[:, 1] < y1) & (high[:, 1] > y0)
        if not here.any(): continue
        cut = rows[here]
        for axis, at in ((0, x0), (0, x1), (1, y0), (1, y1)): cut = split(cut, axis, at)
        m = cut[:, :, :3].mean(1); cut = cut[~((m[:, 0] > x0) & (m[:, 0] < x1) & (m[:, 1] > y0) & (m[:, 1] < y1))]; whole = np.concatenate([rows[~here], cut]).reshape(-1, 8)
        shape.parts[material] = [(whole[:, :3], whole[:, 3:6], whole[:, 6:])]

def passage(s, wide, high, jamb, paper, end):
    """Seen from +Z, its foot at y = 0: what is behind the hole. @param end The material of its far end, whose picture lies on it whole."""
    w = wide / 2; floor = Material('floor', 'Ground/floor')
    for a, b, m, metres in ((0.0, -SUNK, jamb, 1.6), (-SUNK, -DEEP, paper, 2.6)):
        s.quad(m, (-w, 0, a), (-w, 0, b), (-w, high, b), (-w, high, a), metres); s.quad(m, (w, 0, b), (w, 0, a), (w, high, a), (w, high, b), metres); s.quad(m, (-w, high, b), (w, high, b), (w, high, a), (-w, high, a), metres)
    s.quad(jamb, (-w, 0.0, 0.0), (w, 0.0, 0.0), (w, 0.0, -SUNK), (-w, 0.0, -SUNK), 1.6); s.quad(floor, (-w, 0.0, -SUNK), (w, 0.0, -SUNK), (w, 0.0, -DEEP), (-w, 0.0, -DEEP), 2.2)
    s.quad(end, (-w, 0, -DEEP), (w, 0, -DEEP), (w, high, -DEEP), (-w, high, -DEEP), ((0, 1), (1, 1), (1, 0), (0, 0)))

def leaf(wide, high, face, back, brass):
    """Hung at x = 0, its outside at z = 0. @param face What draws the outside: given the shape and the four corners."""
    s = Shape(); t = 0.045; face(s, (0, 0, 0), (wide, 0, 0), (wide, high, 0), (0, high, 0)); s.box(back, (0, 0, -t), (wide, high, 0), 1.3, 's'); panels(s, back, wide, high, -t, -1)
    knob = [(0.0, 0.014), (0.035, 0.012), (0.045, 0.03), (0.07, 0.034), (0.085, 0.02), (0.088, 0.0)]; at = (wide - 0.09, min(1.05, high * 0.45), 0.0)
    s.lathe(brass, [(0.0, 0.0)] + knob, 10, at, axis='z'); s.lathe(brass, [(-t - a, r) for a, r in reversed(knob)] + [(-t, 0.0)], 10, at, axis='z')
    return s
def panels(s, wood, wide, high, z, way):
    """Four fields on a side of it, the lower two shorter."""
    for x0, x1 in ((0.13, wide / 2 - 0.05), (wide / 2 + 0.05, wide - 0.13)):
        for y0, y1 in ((0.22, high * 0.42), (high * 0.42 + 0.14, high - 0.16)): s.box(wood, (x0, y0, min(z, z + way * 0.012)), (x1, y1, max(z, z + way * 0.012)), 0.8, 's' if way < 0 else 'n')

def make(doorways, rooms):
    """The passage and the leaf of each, `Rooms/<Name>Passage` and `Rooms/<Name>Leaf`; and what all rooms have on their side, `Rooms/Passage` and `Rooms/Leaf`."""
    from .city import wall, M, BLACK, STREET
    from .facades import WIDE, on_sheets
    brass = Material('doorbrass', colour=(0.62, 0.42, 0.14), rough=0.3, metal=0.9); panel = Material('doorpanel', 'Ground/panel', colour=(0.72, 0.6, 0.52))
    for d in doorways:
        high = d.high - d.low; end = Material('room' + d.name, 'Rooms/' + d.name, rough=1.0, shine=0.0); paper = Material('paper' + d.name, 'Ground/plaster', colour=rooms[d.name].paper); s = Shape()
        passage(s, d.wide, high, M['limestone'] if d.front else M['iron'], paper, end)
        if d.front:
            house, at = d.front
            def face(q, a, b, c, e): u = [(at + v[0] - d.wide / 2) / WIDE for v in (a, b, c, e)]; q.quad(wall(house), a, b, c, e, [(u[k], 1 - (d.low + v[1]) / STREET) for k, v in enumerate((a, b, c, e))])
        else:
            def face(q, a, b, c, e): q.quad(M['planks'], a, b, c, e, 1.3); [q.box(M['iron'], (0.05, y, 0.0), (d.wide - 0.05, y + 0.1, 0.012), 1.0, 'n') for y in (0.3, high - 0.45)]
            for x0, x1, y0, y1 in ((-d.wide / 2 - 0.1, -d.wide / 2, 0, high + 0.1), (d.wide / 2, d.wide / 2 + 0.1, 0, high + 0.1), (-d.wide / 2, d.wide / 2, high, high + 0.1)): s.box(BLACK, (x0, y0, -0.02), (x1, y1, 0.07), 1.0, 'n')
        on_sheets(s).save(f'Rooms/{d.name}Passage'); on_sheets(leaf(d.wide, high, face, panel, brass)).save(f'Rooms/{d.name}Leaf')
    s = Shape(); w, h = ROOM; oak = Material('dooroak', 'Ground/oak'); passage(s, w, h, oak, Material('paperpassage', 'Ground/plaster', colour=(0.3, 0.29, 0.25)), panel)
    for x0, x1, y0, y1 in ((-w / 2 - 0.1, -w / 2, 0, h + 0.1), (w / 2, w / 2 + 0.1, 0, h + 0.1), (-w / 2, w / 2, h, h + 0.1)): s.box(oak, (x0, y0, -0.02), (x1, y1, 0.04), 1.2, 'n')
    s.save('Rooms/Passage'); leaf(w, h, lambda q, a, b, c, e: (q.quad(panel, a, b, c, e, 1.3), panels(q, panel, w, h, 0.0, 1)), panel, brass).save('Rooms/Leaf')

def put(s, name, at, turn, parent, passage_, leaf_, wide, **door):
    """A door into the scene: `Door` where one stands before it, with its passage and its leaf as children. @param at Its foot, at the wall."""
    from .scenes import Asset
    here = s.add(name, at, parent=parent, turn=turn, G_Door=door)
    s.add('Passage', parent=here, ModelRenderer={'model': Asset(f'Models/Rooms/{passage_}.glb'), 'castShadows': False, 'getsWet': False, 'drawDistance': 90.0})
    s.add('Leaf', (-wide / 2, 0, -SUNK), parent=here, ModelRenderer={'model': Asset(f'Models/Rooms/{leaf_}.glb'), 'castShadows': False, 'getsWet': False, 'drawDistance': 90.0})
    s.add('DoorSound', (0, 1, 0), parent=here, AudioSource={'clip': Asset('Sounds/door.wav'), 'volume': 0.8}); return here
