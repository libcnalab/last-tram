#!/usr/bin/env python3
"""Makes Assets/Models/People/Moves.glb: the animations that all people of the game share, on the 31 joints of the
skeleton that MPFB calls cmu_mb. Needs NumPy and SciPy.

    python3 Tools/moves.py [--whole]

The motions are those of the CMU Graphics Lab Motion Capture Database (mocap.cs.cmu.edu), in the BVH conversion kept at
github.com/una-dinosauria/cmu-mocap; they are read from ~/deps/cmu-mocap/bvh and are not part of this repository. What
is written here is derived from them: put on another skeleton, cut, made to loop, kept in place.
"""
import json, struct, sys
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation as R, Slerp
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit.project import ASSETS, DEPS, sidecar, write_if_new

SOURCE = DEPS / 'cmu-mocap' / 'bvh'
RATE = 30
# What a joint points at, to tell its direction: the next joint of its limb.
TOWARDS = {'LeftUpLeg': 'LeftLeg', 'LeftLeg': 'LeftFoot', 'LeftFoot': 'LeftToeBase', 'RightUpLeg': 'RightLeg', 'RightLeg': 'RightFoot', 'RightFoot': 'RightToeBase',
           'LowerBack': 'Spine', 'Spine': 'Spine1', 'Spine1': 'Neck', 'Neck': 'Neck1', 'Neck1': 'Head', 'LeftShoulder': 'LeftArm', 'LeftArm': 'LeftForeArm', 'LeftForeArm': 'LeftHand',
           'RightShoulder': 'RightArm', 'RightArm': 'RightForeArm', 'RightForeArm': 'RightHand', 'LeftHand': 'LeftFingerBase', 'RightHand': 'RightFingerBase'}
LIMBS = {'LeftArm', 'LeftForeArm', 'LeftHand', 'RightArm', 'RightForeArm', 'RightHand', 'LeftUpLeg', 'LeftLeg', 'LeftFoot', 'RightUpLeg', 'RightLeg', 'RightFoot'}
MOVED = ['Hips', 'LHipJoint', 'RHipJoint', 'LowerBack', 'Spine', 'Spine1', 'Neck', 'Neck1', 'Head', 'LeftShoulder', 'LeftArm', 'LeftForeArm', 'LeftHand', 'RightShoulder', 'RightArm', 'RightForeArm', 'RightHand',
         'LeftUpLeg', 'LeftLeg', 'LeftFoot', 'LeftToeBase', 'RightUpLeg', 'RightLeg', 'RightFoot', 'RightToeBase']
RENAMED = {'LeftHandIndex1': 'LeftHandFinger1', 'RightHandIndex1': 'RightHandFinger1'}

# name: (trial, kind, ...). A cycle is found by itself and kept in place; `long` is the seconds it may last.
# A part is cut from second to second, and stays where it began; with `loop` its end is bent to its beginning.
CLIPS = {
    'Walk': ('91_29', 'cycle', (0.8, 1.5)), 'WalkCasual': ('104_19', 'cycle', (0.8, 1.6)), 'WalkStern': ('104_28', 'cycle', (0.8, 1.6)), 'WalkLady': ('91_30', 'cycle', (0.8, 1.7)),
    'Limp': ('91_16', 'cycle', (0.9, 2.2)), 'Drunk': ('91_09', 'cycle', (1.0, 3.0), 0.3), 'Scared': ('91_32', 'cycle', (0.6, 1.6)), 'Quick': ('91_17', 'cycle', (0.6, 1.3)),
    'Run': ('09_01', 'cycle', (0.5, 0.95), 2.2), 'Jog': ('16_35', 'cycle', (0.5, 1.0), 1.6), 'Sneak': ('77_29', 'cycle', (0.9, 2.4), 0.25), 'Back': ('76_09', 'cycle', (0.8, 2.0), 0.3),
}
# Parts: from second to second of a trial; 'loop' bends the end to the beginning, 'place' keeps it where it began.
PARTS = {
    'Idle': ('77_02', 1.0, 7.0, 'loop place'), 'Wait': ('40_10', 4.0, 16.0, 'loop place'), 'Wait2': ('40_11', 6.0, 18.0, 'loop place'),
    'Talk': ('18_08', 2.0, 12.0, 'loop place'), 'Talk2': ('19_08', 2.0, 12.0, 'loop place'), 'Argue': ('80_48', 1.0, 8.5, 'loop place'),
    'Phone': ('79_36', 0.3, 4.2, ''), 'Drink': ('79_38', 0.3, 4.4, ''), 'Smoke': ('80_28', 0.5, 9.5, ''), 'Shake': ('79_06', 0.5, 4.5, ''), 'Piano': ('79_19', 1.0, 5.0, 'loop place'),
    'Sad': ('79_71', 1.0, 8.0, 'loop place'), 'Happy': ('80_43', 1.0, 7.5, 'loop place'), 'Carry': ('79_25', 0.3, 4.8, ''), 'Shoot': ('79_96', 0.2, 4.4, ''),
}
WHOLE = {}

def read_bvh(path):
    """@return The joints (name, parent, offset, channels) and the numbers of every frame, 120 of them a second."""
    words = path.read_text().split(); joints, stack, i = [], [], 0
    while words[i] != 'MOTION':
        w = words[i]
        if w in ('ROOT', 'JOINT'): joints.append(dict(name=RENAMED.get(words[i + 1], words[i + 1]), parent=stack[-1] if stack else -1, channels=[])); stack.append(len(joints) - 1); i += 2
        elif w == 'End': stack.append(-2); i += 2
        elif w == 'OFFSET':
            if stack[-1] >= 0: joints[stack[-1]]['offset'] = np.array([float(v) for v in words[i + 1:i + 4]])
            i += 4
        elif w == 'CHANNELS': n = int(words[i + 1]); joints[stack[-1]]['channels'] = words[i + 2:i + 2 + n]; i += 2 + n
        elif w == '}': stack.pop(); i += 1
        else: i += 1
    frames = int(words[i + 2]); step = float(words[i + 5]); data = np.array(words[i + 6:], float).reshape(frames, -1)
    return joints, data, step

def pose(joints, data):
    """@return For each joint its turning in the world at every frame, and where the hips are."""
    world, at, hips = {}, 0, None
    for j in joints:
        ch = j['channels']; n = len(ch); values = data[:, at:at + n]; at += n
        if n == 6: hips = values[:, [ch.index('Xposition'), ch.index('Yposition'), ch.index('Zposition')]]; values = values[:, 3:]; ch = ch[3:]
        local = R.from_euler(''.join(c[0] for c in ch), values, degrees=True)      # In the order written: turned about its own axes.
        world[j['name']] = local if j['parent'] < 0 else world[joints[j['parent']]['name']] * local
    return world, hips

def arc(a, b):
    """The shortest turn that brings the direction a to b."""
    if np.linalg.norm(a) < 1e-6 or np.linalg.norm(b) < 1e-6: return R.identity()      # Two joints in one place point nowhere.
    a, b = a / np.linalg.norm(a), b / np.linalg.norm(b); axis = np.cross(a, b); s = np.linalg.norm(axis); c = float(a @ b)
    return R.identity() if s < 1e-8 else R.from_rotvec(axis / s * np.arctan2(s, c))

class Skeleton:
    """The joints of one of the game's people, as its .glb has them."""
    def __init__(self, path):
        data = path.read_bytes(); long = struct.unpack_from('<I', data, 12)[0]; self.doc = doc = json.loads(data[20:20 + long]); self.blob = data[20 + long + 8:]
        self.nodes = doc['nodes']; self.parent = {}
        for i, node in enumerate(self.nodes):
            for child in node.get('children', []): self.parent[child] = i
        self.index = {node['name']: i for i, node in enumerate(self.nodes)}
        self.turn, self.place = {}, {}
        def down(i, turn, place):
            node = self.nodes[i]; place = place + turn.apply(node.get('translation', [0, 0, 0])); turn = turn * R.from_quat(node.get('rotation', [0, 0, 0, 1]))
            self.turn[i], self.place[i] = turn, place
            for child in node.get('children', []): down(child, turn, place)
        for root in doc['scenes'][0]['nodes']: down(root, R.identity(), np.zeros(3))
    def rest(self, name): return self.turn[self.index[name]]
    def at(self, name): return self.place[self.index[name]]
    def above(self, name): i = self.parent[self.index[name]]; return self.turn[i], self.place[i]

CENTRED = ('Hips', 'LowerBack', 'Spine', 'Spine1', 'Neck', 'Neck1', 'Head', 'LeftShoulder', 'RightShoulder')
_read, _upright = {}, {}
def source(trial):
    if trial not in _read:
        joints, data, step = read_bvh(SOURCE / f'{trial}.bvh'); every = max(1, round(1 / RATE / step))
        stood, _ = pose(joints, data[:1]); world, hips = pose(joints, data[1::every])
        _read[trial] = ({j['name']: j['offset'] for j in joints}, stood, world, hips)
    return _read[trial]

def upright(subject):
    """How somebody holds hips, back, neck, head and shoulders when they stand: at the beginning of each of their trials,
    seen by one who looks the way they do.

    Where the markers sat decides what the files call no turning at all, and it is not standing straight. Left as it
    is, everybody would walk with the hips tipped and the back bent to make up for it."""
    if subject not in _upright:
        trials = [t for t in sorted({c[0] for c in CLIPS.values()} | {c[0] for c in PARTS.values()} | set(WHOLE.values()) | {'90_16', '90_18', '75_17', '77_02', '14_01'}) if t.split('_')[0] == subject and (SOURCE / f'{t}.bvh').exists()]; held = {}
        for name in CENTRED:
            seen = []
            for trial in trials:
                _, stood, world, _ = source(trial); hips = world['Hips'] * stood['Hips'][0].inv(); ahead = hips.apply([0.0, 0.0, 1.0])
                level = R.from_rotvec(np.outer(np.arctan2(ahead[:, 0], ahead[:, 2]), [0.0, 1.0, 0.0]))      # Which way they look, and nothing of how they lean.
                seen.append((level.inv() * world[name] * stood[name][0].inv()).as_quat()[:max(int(0.7 * RATE), 4)])
            held[name] = R.from_quat(unroll(np.concatenate(seen))).mean()
        _upright[subject] = held
    return _upright[subject]

def frame(way, side):
    """@return The turning whose first axis is `way` and whose second is as near to `side` as may be, for each row."""
    way = way / np.linalg.norm(way, axis=-1, keepdims=True); side = side - (side * way).sum(-1, keepdims=True) * way; side = side / np.linalg.norm(side, axis=-1, keepdims=True)
    return R.from_matrix(np.stack([way, side, np.cross(way, side)], -1))

# Out of the palm of the left hand, as the figures were made; that of the right one is its mirror image.
PALM = np.array([-0.69, -0.69, -0.24]); FINGERS = np.array([0.57, -0.72, 0.4])
def arms(skeleton, made, sinks=True, hands={}):
    """Turns the arms about their own length as arms do turn, and lays the hands along them.

    Where the wrist and the elbow are the markers tell; how a limb is turned about itself they hardly do, and a wrist they
    do not know at all: everybody stood with the hands bent in before the belly, and the backs of them ahead. An elbow is
    a hinge. What it bends about is told by the upper and the lower arm together, and the palm of a hand at rest looks along
    that hinge, inwards, and a little back. A shoulder sinks when the arm hangs; it was held as high as with the arm raised.

    @param sinks Whether the shoulders are still to do so. @param hands For a side, where its fingers point and where its
    palm looks, if the hand has something to do."""
    for side, sign in (('Left', 1.0), ('Right', -1.0)):
        arm, fore, hand = side + 'Arm', side + 'ForeArm', side + 'Hand'; mirror = np.array([sign, 1.0, 1.0]); long = len(made[arm])
        upper, lower = skeleton.at(fore) - skeleton.at(arm), skeleton.at(hand) - skeleton.at(fore); upper, lower = upper / np.linalg.norm(upper), lower / np.linalg.norm(lower); hinge = np.cross(upper, lower) * sign
        goes = lambda name, what: (made[name] * skeleton.rest(name).inv()).apply(np.tile(what, (long, 1)))
        u, d, carried = goes(arm, upper), goes(fore, lower), goes(arm, hinge / np.linalg.norm(hinge)); about = np.cross(u, d) * sign + 0.25 * carried
        turned = np.radians(20); out = lambda angle: np.cos(angle) * unit(about, d) + np.sin(angle) * sign * np.cross(d, unit(about, d))
        chest = made['Spine1'] * skeleton.rest('Spine1').inv(); down = np.clip(-(u * chest.apply(np.tile([0.0, 1.0, 0.0], (long, 1)))).sum(1), 0, 1)
        if sinks: made[side + 'Shoulder'] = R.from_rotvec(chest.apply(np.tile([0.0, 0.0, 1.0], (long, 1))) * (-sign * np.radians(10) * down)[:, None]) * made[side + 'Shoulder']
        made[arm] = frame(u, about) * frame(upper, hinge).inv() * skeleton.rest(arm)
        points, looks = d, out(turned)
        if side in hands: points, looks = (np.tile(np.array(v, float), (long, 1)) for v in hands[side]); looks = unit(looks, points / np.linalg.norm(points, axis=1, keepdims=True))
        made[fore] = frame(d, unit(looks, d) + out(0.0)) * frame(lower, hinge).inv() * skeleton.rest(fore)      # Half of what the hand is turned by is turned in the forearm.
        made[hand] = frame(points, looks) * frame(FINGERS * mirror, PALM * mirror).inv() * skeleton.rest(hand)
    return made
def unit(side, way):
    side = side - (side * way).sum(-1, keepdims=True) * way; return side / np.linalg.norm(side, axis=-1, keepdims=True)

def retarget(skeleton, trial):
    """@return For each moved joint its turning in the world of the game's skeleton, 30 times a second, and its hips' place.

    The first frame of each file is a T-pose. What a joint has turned since then is what the game's joint turns from
    its own rest; a limb is first laid along the limb of the T-pose, as the game's people rest with their arms lower."""
    offset, stood, world, hips = source(trial); held = upright(trial.split('_')[0])
    scale = (np.linalg.norm(skeleton.at('LeftLeg') - skeleton.at('LeftUpLeg')) + np.linalg.norm(skeleton.at('LeftFoot') - skeleton.at('LeftLeg'))) / (np.linalg.norm(offset['LeftLeg']) + np.linalg.norm(offset['LeftFoot']))
    made = {}
    for name in MOVED:
        fit = R.identity()
        if name in TOWARDS and name in LIMBS: fit = arc(skeleton.at(TOWARDS[name]) - skeleton.at(name), stood[name][0].apply(offset[TOWARDS[name]]))
        if name in held: fit = held[name].inv()
        made[name] = world[name] * stood[name][0].inv() * fit * skeleton.rest(name)
    return arms(skeleton, made), hips * scale

def lowest(skeleton, world, hips):
    """How high the lower of the two feet is at each frame, over where it is when the figure rests."""
    def below(chain):
        at = hips.copy()
        for parent, child in zip(chain, chain[1:]): at = at + (world[parent] * skeleton.rest(parent).inv()).apply(skeleton.at(child) - skeleton.at(parent))
        return at[:, 1] - skeleton.at(chain[-1])[1]
    return np.minimum.reduce([below(['Hips', side + 'HipJoint', long + 'UpLeg', long + 'Leg', long + 'Foot', long + 'ToeBase'][:n]) for side, long in (('L', 'Left'), ('R', 'Right')) for n in (5, 6)])

def unroll(q):
    """Quaternions of one joint without the jumps between a turn and the same turn written with the other sign."""
    q = q.copy()
    for i in range(1, len(q)):
        if q[i] @ q[i - 1] < 0: q[i] = -q[i]
    return q

def locals_of(skeleton, world, hips):
    """What the file holds: each joint's turning as its parent sees it, and where the hips are in what is above them."""
    out = {}
    for name in MOVED:
        parent = skeleton.nodes[skeleton.parent[skeleton.index[name]]]['name']
        above = world[parent] if parent in world else skeleton.above(name)[0]
        out[name] = unroll((above.inv() * world[name]).as_quat())
    turn, place = skeleton.above('Hips')
    return out, turn.inv().apply(hips - place)

def cycle(skeleton, world, hips, long, slowest=0.6):
    """Finds two moments alike, a stride apart, in the middle of the clip. @return First frame, frames, metres a second."""
    local, _ = locals_of(skeleton, world, hips); n = len(hips); best = None
    low, high = int(long[0] * RATE), int(long[1] * RATE)
    stack = np.stack([local[j] for j in MOVED], 1); legs = np.stack([local[j] for j in ('LeftUpLeg', 'RightUpLeg', 'LeftArm', 'RightArm')], 1)
    for a in range(max(2, n // 5) if n > 3 * high else 1, max(3, n - low - 2)):
        for size in range(low, min(high, n - a - 2) + 1):
            b = a + size; d = float((1 - np.abs((stack[a] * stack[b]).sum(1))).sum()) + abs(hips[a][1] - hips[b][1]) * 2
            d += 0.5 * float((1 - np.abs((legs[a + 1] * legs[b + 1]).sum(1))).sum())
            d += 0.004 * abs(a - n * 0.45) / RATE       # Rather from the middle.
            steps = np.diff(hips[a:b + 1, [0, 2]], axis=0); straight = np.linalg.norm(hips[b, [0, 2]] - hips[a, [0, 2]]) / max(np.linalg.norm(steps, axis=1).sum(), 1e-6)
            d += (1 - straight) * 25      # Round a bend the body turns, and bent back to its beginning it would sway.
            gone = hips[b] - hips[a]; gone[1] = 0
            if np.linalg.norm(gone) / (size / RATE) < slowest: continue       # Standing still is alike too.
            if best is None or d < best[0]: best = (d, a, size)
    _, a, size = best; way = hips[a + size] - hips[a]; way[1] = 0
    return a, size, float(np.linalg.norm(way)) / (size / RATE)

def facing(world, a):
    """About the vertical: how far the hips are turned from looking to +Z."""
    ahead = world['Hips'][a].apply(skeleton_front); return np.arctan2(ahead[0], ahead[2])

def cut(skeleton, world, hips, a, size, loop, in_place, yaw=None, ground=True):
    """A piece of a motion, turned to look to +Z at its beginning. @return The joints' local turnings and the hips' places."""
    rows = slice(a, a + size + 1); piece = {name: world[name][rows] for name in MOVED}; where = hips[rows].copy()
    if yaw is None: yaw = facing(world, a)
    back = R.from_euler('y', -yaw); where = back.apply(where - where[0] * [1, 0, 1])
    if in_place:
        t = np.linspace(0, 1, len(where))[:, None]; where[:, [0, 2]] -= t * (where[-1, [0, 2]] - where[0, [0, 2]])
        where[:, [0, 2]] -= where[:, [0, 2]].mean(0)
    piece = {name: back * turn for name, turn in piece.items()}
    if ground: where[:, 1] -= np.percentile(lowest(skeleton, piece, where), 8)      # The feet on the floor, whatever the hips of the one who was filmed.
    local, where = locals_of(skeleton, piece, where + [0, 0, 0])
    if loop:
        t = np.linspace(0, 1, size + 1)
        for name in MOVED:
            q = R.from_quat(local[name]); fix = (q[-1].inv() * q[0]).as_rotvec()
            local[name] = unroll((q * R.from_rotvec(np.outer(t, fix))).as_quat())
        where = where + t[:, None] * (where[0] - where[-1])
    return local, where

# How a head is held in what is only standing about, talking or going somewhere: (how far bowed on the whole, how much of
# what it moves about that is kept). Those who were filmed looked at the floor, at the wall, at whoever filmed them: one
# went his whole way with his head turned aside by sixty degrees, and one who waited had his chin on his chest.
HEADS = {**dict.fromkeys(('Walk', 'WalkCasual', 'WalkStern', 'WalkLady', 'Quick', 'Run', 'Jog', 'Back', 'Carry'), (2.0, 0.5)), **dict.fromkeys(('Idle', 'Wait', 'Wait2'), (3.0, 0.3)),
         **dict.fromkeys(('Talk', 'Talk2', 'Argue', 'Phone', 'Smoke'), (0.0, 0.45))}
def level(skeleton, name, clip):
    """The same clip with the head held up and looking ahead; what it nods and turns is kept in part, and its tilt as it was."""
    if name not in HEADS: return clip
    bowed, keep = HEADS[name]; turns, where = clip; long = len(turns['Head']); line = []; joint = 'Head'
    while joint in turns: line.append(joint); joint = skeleton.nodes[skeleton.parent[skeleton.index[joint]]]['name']
    above = R.from_quat(np.tile(skeleton.above(line[-1])[0].as_quat(), (long, 1)))
    chest = None
    for one in line[:0:-1]:
        above = above * R.from_quat(turns[one])
        if one == 'Spine1': chest = (above * skeleton.rest('Spine1').inv()).apply([0.0, 0.0, 1.0])      # Ahead is where the chest looks: somebody who waits may turn round altogether.
    head = above * R.from_quat(turns['Head']); way = (head * skeleton.rest('Head').inv()).apply([0.0, 0.0, 1.0])
    aside, down = np.unwrap(np.arctan2(way[:, 0], way[:, 2])), np.arctan2(-way[:, 1], np.hypot(way[:, 0], way[:, 2]))
    look = lambda y, x: R.from_euler('yx', np.stack([y, x], 1))
    front = np.unwrap(np.arctan2(chest[:, 0], chest[:, 2])); over = np.angle(np.exp(1j * (aside - front))); usual = np.angle(np.exp(1j * over).mean())
    wanted = look(front + np.angle(np.exp(1j * (over - usual))) * keep, np.radians(bowed) + (down - down.mean()) * keep)
    print(f'{name}: the head was turned by {np.degrees(usual):.0f} against the chest and bowed by {np.degrees(down.mean()):.0f} degrees, at most {np.degrees(down.max()):.0f}')
    return {**turns, 'Head': unroll((above.inv() * wanted * look(aside, down).inv() * head).as_quat())}, where

def write(skeleton, clips, speeds):
    """One .glb: the skeleton, a triangle that hangs on it so that it is a model, and all the animations."""
    doc = skeleton.doc; blob = bytearray(skeleton.blob[:doc['buffers'][0]['byteLength']])
    def add(array, kind, limits=False):
        while len(blob) % 4: blob.append(0)
        array = np.ascontiguousarray(array, np.float32)
        doc['bufferViews'].append({'buffer': 0, 'byteOffset': len(blob), 'byteLength': array.nbytes}); blob.extend(array.tobytes())
        one = {'bufferView': len(doc['bufferViews']) - 1, 'componentType': 5126, 'count': len(array), 'type': kind}
        if limits: one['min'], one['max'] = [float(array.min())], [float(array.max())]
        doc['accessors'].append(one); return len(doc['accessors']) - 1
    doc['animations'] = []
    for name, (local, where) in clips.items():
        if where is None:      # Of one joint only, to be played over whatever the rest does: a mouth that speaks.
            times = add(np.arange(len(next(iter(local.values()))), dtype=np.float32) / RATE, 'SCALAR', True); samplers, channels = [], []
            for joint, turns in local.items():
                samplers.append({'input': times, 'output': add(turns, 'VEC4'), 'interpolation': 'LINEAR'}); channels.append({'sampler': len(samplers) - 1, 'target': {'node': skeleton.index[joint], 'path': 'rotation'}})
            doc['animations'].append({'name': name, 'samplers': samplers, 'channels': channels}); continue
        times = add(np.arange(len(where), dtype=np.float32) / RATE, 'SCALAR', True); samplers, channels = [], []
        for joint in MOVED:
            samplers.append({'input': times, 'output': add(local[joint], 'VEC4'), 'interpolation': 'LINEAR'}); channels.append({'sampler': len(samplers) - 1, 'target': {'node': skeleton.index[joint], 'path': 'rotation'}})
        samplers.append({'input': times, 'output': add(where, 'VEC3'), 'interpolation': 'LINEAR'}); channels.append({'sampler': len(samplers) - 1, 'target': {'node': skeleton.index['Hips'], 'path': 'translation'}})
        doc['animations'].append({'name': name, 'samplers': samplers, 'channels': channels})
    if '--test' in sys.argv:      # The figure itself with the animations in it, to tell a fault of theirs from one of borrowing them.
        text = json.dumps(doc, separators=(',', ':')).encode(); doc['buffers'][0]['byteLength'] = len(blob) + (-len(blob) % 4); blob += b'\0' * (-len(blob) % 4)
        text = json.dumps(doc, separators=(',', ':')).encode(); text += b' ' * (-len(text) % 4); path = ASSETS / 'Models' / 'People' / 'EmilTest.glb'
        write_if_new(path, struct.pack('<III', 0x46546C67, 2, 28 + len(text) + len(blob)) + struct.pack('<II', len(text), 0x4E4F534A) + text + struct.pack('<II', len(blob), 0x004E4942) + bytes(blob)); sidecar(path, 'Model', 'CNA.ModelImporter')
        return
    # Of the figure the skeleton came from, one mesh is kept and cut down to a single triangle.
    keep = next(i for i, node in enumerate(doc['nodes']) if 'mesh' in node and 'skin' in node)
    for i, node in enumerate(doc['nodes']):
        if 'mesh' in node and i != keep: node.pop('mesh'); node.pop('skin', None)
    mesh = doc['meshes'][doc['nodes'][keep]['mesh']]; mesh['primitives'] = mesh['primitives'][:1]; first = mesh['primitives'][0]; first.pop('material', None)
    doc['accessors'][first['indices']]['count'] = 3; doc['meshes'] = [mesh]; doc['nodes'][keep]['mesh'] = 0
    for key in ('materials', 'images', 'textures', 'samplers'): doc.pop(key, None)
    doc['buffers'][0]['byteLength'] = len(blob); text = json.dumps(doc, separators=(',', ':')).encode(); text += b' ' * (-len(text) % 4); blob += b'\0' * (-len(blob) % 4)
    doc['buffers'][0]['byteLength'] = len(blob); text = json.dumps(doc, separators=(',', ':')).encode(); text += b' ' * (-len(text) % 4)
    path = ASSETS / 'Models' / 'People' / 'Moves.glb'
    write_if_new(path, struct.pack('<III', 0x46546C67, 2, 28 + len(text) + len(blob)) + struct.pack('<II', len(text), 0x4E4F534A) + text + struct.pack('<II', len(blob), 0x004E4942) + bytes(blob)); sidecar(path, 'Model', 'CNA.ModelImporter')
    write_if_new(Path(__file__).resolve().parent.parent / 'Source' / 'Moves.hpp', '// Written by Tools/moves.py: how fast each way of going carries a figure, in metres a second, and how long the others last.\n#pragma once\n\nstruct MoveInfo { const char* name; float speed; float seconds; };\ninline constexpr MoveInfo kMoves[] = {\n'
                 + ''.join(f'    {{"{name}", {speeds.get(name, 0.0):.3f}f, {(len(clips[name][1] if clips[name][1] is not None else next(iter(clips[name][0].values()))) - 1) / RATE:.3f}f}},\n' for name in clips) + '};\n')

def places(skeleton, world, hips, chain):
    """Where the last joint of a chain from the hips is at each frame."""
    at = hips.copy()
    for parent, child in zip(chain, chain[1:]): at = at + (world[parent] * skeleton.rest(parent).inv()).apply(skeleton.at(child) - skeleton.at(parent))
    return at
ARM = lambda side: ['Hips', 'LowerBack', 'Spine', 'Spine1', side + 'Shoulder', side + 'Arm', side + 'ForeArm', side + 'Hand']

GRIP = 0.085      # From the wrist to the middle of the fist.
def reach(skeleton, pose_, hips, side, target, elbow):
    """Bends an arm so that its fist comes to `target`, which is seen from the hips; the elbow goes the way `elbow` says."""
    sign = 1.0 if side == 'Left' else -1.0; one = {name: turn if len(turn.as_quat().shape) == 2 else R.from_quat(turn.as_quat()[None]) for name, turn in pose_.items()}; chain = ARM(side)
    shoulder = places(skeleton, one, np.zeros((1, 3)), chain[:-2])[0]; a = np.linalg.norm(skeleton.at(side + 'ForeArm') - skeleton.at(side + 'Arm')); b = np.linalg.norm(skeleton.at(side + 'Hand') - skeleton.at(side + 'ForeArm')) + GRIP
    way = np.array(target, float) - shoulder; far = min(np.linalg.norm(way), (a + b) * 0.995); way = way / np.linalg.norm(way); along = (a * a - b * b + far * far) / (2 * far); aside = np.sqrt(max(a * a - along * along, 0.0))
    pole = np.array(elbow, float); pole = pole - (pole @ way) * way; bend = shoulder + way * along + pole / np.linalg.norm(pole) * aside
    pose_[side + 'Arm'] = arc(skeleton.at(side + 'ForeArm') - skeleton.at(side + 'Arm'), bend - shoulder) * skeleton.rest(side + 'Arm'); pose_[side + 'ForeArm'] = arc(skeleton.at(side + 'Hand') - skeleton.at(side + 'ForeArm'), shoulder + way * far - bend) * skeleton.rest(side + 'ForeArm')

def held(skeleton, world, hips, frame, seconds=2.0, ground=True, upright=False, hands={}, reaches=(), **limbs):
    """One moment of a motion, kept: a pose. Limbs can be laid another way, by where each points, seen from the figure:
    x to its left, y up, z ahead. @param upright The trunk as the figure was made, straight, whatever it was at that
    moment: who was filmed sitting down leans far forward at the lowest. @param hands See `arms`. @param reaches For `reach`, one after the other:
    a side, where its fist goes, or a side whose fist it goes before and how far, and where the elbow goes."""
    yaw = facing(world, frame); back = R.from_euler('y', -yaw); n = int(seconds * RATE) + 1
    pose_ = {name: back * world[name][frame] for name in MOVED}
    if upright:
        for name in ('Hips', 'LHipJoint', 'RHipJoint', 'LowerBack', 'Spine', 'Spine1', 'Neck', 'Neck1', 'Head', 'LeftShoulder', 'RightShoulder'): pose_[name] = skeleton.rest(name)
    for name, towards in limbs.items():
        if towards is None: pose_[name] = pose_['Hips'] * skeleton.rest('Hips').inv() * skeleton.rest(name); continue
        pose_[name] = arc(skeleton.at(TOWARDS[name]) - skeleton.at(name), np.array(towards, float)) * skeleton.rest(name)
    for side, target, elbow in reaches: reach(skeleton, pose_, hips, side, target, elbow)
    pose_ = {name: R.from_quat(np.atleast_2d(turn.as_quat())) for name, turn in pose_.items()}; pose_ = {name: turn[0] for name, turn in arms(skeleton, pose_, sinks=upright, hands=hands).items()}
    still = {name: R.from_quat(np.tile(turn.as_quat(), (n, 1))) for name, turn in pose_.items()}
    where = np.tile(hips[frame] * [0, 1, 0], (n, 1)); where[:, 1] -= lowest(skeleton, still, where)[0] if ground else 0
    return locals_of(skeleton, still, where)

def found(skeleton, clips):
    """The parts that are looked for in what was filmed: a fall, sitting down, a punch, taking aim."""
    for name, trial in (('FallFace', '90_16'), ('FallBack', '90_18')):
        world, hips = retarget(skeleton, trial); high = np.median(hips[:10, 1]); down = int(np.argmax(hips[:, 1] < high * 0.72)); still = down + int(np.argmax(np.linalg.norm(np.diff(hips[down:], axis=0), axis=1) < 0.002)) if down else len(hips) - 2
        a = max(down - int(0.5 * RATE), 0); b = min(max(still + int(0.3 * RATE), down + int(1.2 * RATE)), len(hips) - 2)
        clips[name] = cut(skeleton, world, hips, a, b - a, False, False, ground=False); print(f'{name}: {trial} from {a / RATE:.2f} to {b / RATE:.2f} s')
    world, hips = retarget(skeleton, '75_17'); high = hips[0, 1]; low = int(np.argmin(hips[:, 1])); sat = hips[:, 1] < hips[low, 1] + 0.03; first = int(np.argmax(sat)); last = len(sat) - 1 - int(np.argmax(sat[::-1]))
    begin = max(first - int(1.2 * RATE), 0)
    clips['SitDown'] = cut(skeleton, world, hips, begin, first - begin, False, False, ground=False); clips['StandUp'] = cut(skeleton, world, hips, last, min(last + int(1.3 * RATE), len(hips) - 2) - last, False, False, facing(world, begin), ground=False)
    print(f'Sit: down from {begin / RATE:.2f} to {first / RATE:.2f} s, up from {last / RATE:.2f} s; the hips at {hips[low, 1]:.2f} of {high:.2f} m')
    seat = hips.copy(); seat[:, 1] += 0.0
    ahead, left, up = np.array((0, 0, 1.0)), np.array((1.0, 0, 0)), np.array((0, 1.0, 0))
    # On a chair: the back straight, the thighs level, the hands in the lap. At a wheel: the feet ahead, the hands on it.
    chair = seat.copy(); chair[:, 1] = 0.55      # A chair's seat is 0.46 m up, and the joints of the hips a hand above it.
    clips['Sit'] = held(skeleton, world, chair, low, 2.0, ground=False, upright=True, Spine1=up + ahead * 0.05, Neck=up + ahead * 0.08,
                        LeftUpLeg=ahead - up * 0.05 + left * 0.16, RightUpLeg=ahead - up * 0.05 - left * 0.16, LeftLeg=-up + ahead * 0.06, RightLeg=-up + ahead * 0.06, LeftFoot=ahead - up * 0.3 + left * 0.1, RightFoot=ahead - up * 0.3 - left * 0.1,
                        LeftArm=-up + ahead * 0.28 + left * 0.2, RightArm=-up + ahead * 0.28 - left * 0.2, LeftForeArm=ahead - up * 0.42 - left * 0.28, RightForeArm=ahead - up * 0.42 + left * 0.28, hands={'Left': (ahead - up * 0.4 - left * 0.3, -up), 'Right': (ahead - up * 0.4 + left * 0.3, -up)})
    # Beside the driver or behind: as low as the seat of a car is, the hands in the lap.
    clips['Ride'] = held(skeleton, world, seat, low, 2.0, ground=False, upright=True, LeftUpLeg=ahead + up * 0.2 - left * 0.16, RightUpLeg=ahead + up * 0.2 + left * 0.16, LeftLeg=ahead * 0.3 - up - left * 0.1, RightLeg=ahead * 0.3 - up + left * 0.1,
                         LeftFoot=ahead + up * 0.12, RightFoot=ahead + up * 0.12, LeftArm=-up + ahead * 0.28 + left * 0.2, RightArm=-up + ahead * 0.28 - left * 0.2, LeftForeArm=ahead - up * 0.42 - left * 0.28, RightForeArm=ahead - up * 0.42 + left * 0.28,
                         hands={'Left': (ahead - up * 0.4 - left * 0.3, -up), 'Right': (ahead - up * 0.4 + left * 0.3, -up)})
    clips['Drive'] = held(skeleton, world, seat, low, 2.0, ground=False, upright=True, LeftUpLeg=ahead + up * 0.2 - left * 0.14, RightUpLeg=ahead + up * 0.2 + left * 0.14, LeftLeg=ahead * 0.4 - up - left * 0.08, RightLeg=ahead * 0.4 - up + left * 0.08,
                          LeftFoot=ahead + up * 0.15, RightFoot=ahead + up * 0.15, LeftArm=ahead * 0.75 - up * 0.6 + left * 0.1, LeftForeArm=ahead + up * 0.25 - left * 0.25, RightArm=ahead * 0.75 - up * 0.6 - left * 0.1, RightForeArm=ahead + up * 0.25 + left * 0.25,
                          hands={'Left': (ahead * 0.6 + up * 0.6 - left * 0.5, -left * 0.6 - up * 0.3 + ahead * 0.3), 'Right': (ahead * 0.6 + up * 0.6 + left * 0.5, left * 0.6 - up * 0.3 + ahead * 0.3)})
    # Of standing: hands up, a pistol held out, a long gun at the hip, a blow taken.
    world, hips = retarget(skeleton, '77_02'); f = 200
    clips['HandsUp'] = held(skeleton, world, hips, f, 2.0, LeftArm=left * 0.9 + up * 0.5, LeftForeArm=up + left * 0.15, RightArm=-left * 0.9 + up * 0.5, RightForeArm=up - left * 0.15, hands={'Left': (up, ahead), 'Right': (up, ahead)})
    # What is held out points where one looks, the thumb above; the other hand is laid under the barrel of a long one.
    clips['Aim'] = held(skeleton, world, hips, f, 2.0, reaches=[('Right', ahead * 0.62 + up * 0.5 - left * 0.09, -up - left * 0.6)], hands={'Right': (ahead, left)})
    # An umbrella over the head: the fist before the breast, the elbow at the side. What it holds stands up out of it.
    clips['Umbrella'] = held(skeleton, world, hips, f, 2.0, reaches=[('Right', ahead * 0.27 + up * 0.27 - left * 0.1, -up - left * 0.35)], hands={'Right': (ahead, left)})
    grip = ahead * 0.24 + up * 0.36 - left * 0.15
    clips['AimLong'] = held(skeleton, world, hips, f, 2.0, reaches=[('Right', grip, -up * 0.7 - left * 0.5 - ahead * 0.6), ('Left', grip + ahead * 0.32 - up * 0.045, -up + left * 0.5)], hands={'Right': (ahead, left), 'Left': (ahead * 0.55 - left * 0.8, up)})
    # A punch: where a fist goes ahead fastest, in a bout of boxing.
    world, hips = retarget(skeleton, '14_01'); n = len(hips)
    for name, side in (('Punch', 'Right'), ('Punch2', 'Left')):
        hand = places(skeleton, world, hips, ARM(side)) - hips; heading = np.array([facing(world, i) for i in range(n)]); ahead_ = np.stack([np.sin(heading), np.zeros(n), np.cos(heading)], 1)
        reach = (hand * ahead_).sum(1); speed = np.gradient(reach) * RATE; peak = int(np.argmax(speed[RATE:n - RATE])) + RATE
        a, b = peak - int(0.35 * RATE), peak + int(0.55 * RATE); clips[name] = cut(skeleton, world, hips, a, b - a, False, True); print(f'{name}: 14_01 at {peak / RATE:.2f} s, {speed[peak]:.1f} m/s')
    quiet = np.linalg.norm(np.gradient(places(skeleton, world, hips, ARM('Right')) - hips, axis=0), axis=1) * RATE; calm = np.convolve(quiet, np.ones(2 * RATE) / (2 * RATE), 'valid'); a = int(np.argmin(calm[RATE:len(calm) - RATE])) + RATE
    clips['Guard'] = cut(skeleton, world, hips, a, 2 * RATE, True, True)
    # A blow taken: the back gives way and comes again.
    world, hips = retarget(skeleton, '77_02'); n = int(0.6 * RATE) + 1; yaw = facing(world, 200); back = R.from_euler('y', -yaw); t = np.linspace(0, 1, n); give = np.sin(np.pi * t) ** 0.7 * np.exp(-2 * t) * 2.2
    blow = {name: R.from_quat(np.tile((back * world[name][200]).as_quat(), (n, 1))) for name in MOVED}
    for name, much in (('LowerBack', -9), ('Spine', -10), ('Spine1', -8), ('Neck', 8), ('Head', 10), ('LeftArm', -14), ('RightArm', -14)):
        blow[name] = R.from_rotvec(np.outer(np.radians(give * much), [1.0, 0, 0])) * blow[name]
    where = np.tile(hips[200] * [0, 1, 0], (n, 1)); where[:, 1] -= lowest(skeleton, blow, where)[0]; where[:, 2] -= give * 0.03
    clips['Hit'] = locals_of(skeleton, blow, where)

def closer(skeleton, world, hips, apart=0.13):
    """The legs drawn together, so that on the whole each foot is no further than `apart` aside of the hips: some who were filmed stood
    as if on a ship. The feet keep their turning."""
    for side, sign in (('Left', 1.0), ('Right', -1.0)):
        chain = ['Hips', side[0] + 'HipJoint', side + 'UpLeg', side + 'Leg', side + 'Foot']; foot = places(skeleton, world, hips, chain) - hips; body = world['Hips'] * skeleton.rest('Hips').inv(); n = len(hips)
        aside, up, ahead = (body.apply(np.tile(v, (n, 1))) for v in ([1.0, 0, 0], [0, 1.0, 0], [0, 0, 1.0])); out = (foot * aside).sum(1) * sign; tall = -(foot * up).sum(1); much = max(float(np.median(np.arctan2(out, tall))) - float(np.arctan2(apart, np.median(tall))), 0.0)
        for name in (side + 'UpLeg', side + 'Leg'): world[name] = R.from_rotvec(ahead * (-sign * much)) * world[name]
        print(f'  the {side.lower()} leg drawn in by {np.degrees(much):.0f} degrees')
    return world, hips

def fist(skeleton):
    """Where a thing that lies along +Z, with +Y up, is held in the right hand: its place and its turning as the joint of the hand sees them.
    It goes on where the forearm ends, and the thumb is above. See `hold` in kit/prefabs.py, which has these numbers."""
    mirror = np.array([-1.0, 1.0, 1.0]); way = FINGERS * mirror / np.linalg.norm(FINGERS); palm = unit((PALM * mirror)[None], way[None])[0]; up = np.cross(way, palm); rest = skeleton.rest('RightHand')
    return rest.inv().apply(way * GRIP + palm * 0.03 + up * 0.035), (rest.inv() * R.from_matrix(np.stack([np.cross(up, way), up, way], 1))).as_quat()

skeleton_front = np.array([0.0, 0.0, 1.0])
def main(whole):
    skeleton = Skeleton(ASSETS / 'Models' / 'People' / 'Emil.glb'); clips, speeds = {}, {}
    for name, (trial, kind, *more) in CLIPS.items():
        world, hips = retarget(skeleton, trial)
        if kind == 'cycle':
            a, size, speed = cycle(skeleton, world, hips, *more); way = hips[a + size] - hips[a]
            clips[name] = cut(skeleton, world, hips, a, size, True, True, np.arctan2(way[0], way[2]) if name != 'Back' else np.arctan2(-way[0], -way[2])); speeds[name] = speed
            print(f'{name}: {trial} from {a / RATE:.2f} s, {size / RATE:.2f} s long, {speed:.2f} m/s')
        else:
            a, b = (int(v * RATE) for v in more[0]); clips[name] = cut(skeleton, world, hips, a, min(b, len(hips) - 1) - a, 'loop' in more, 'place' in more)
    for name, (trial, begin, end, how) in PARTS.items():
        world, hips = retarget(skeleton, trial); a = int(begin * RATE)
        if name in ('Idle', 'Wait', 'Wait2', 'Talk', 'Talk2', 'Smoke', 'Phone', 'Drink'): world, hips = closer(skeleton, world, hips)
        b = min(int(end * RATE), len(hips) - 2); clips[name] = cut(skeleton, world, hips, a, b - a, 'loop' in how, 'place' in how)
    found(skeleton, clips)
    # Down on one's heels and still: a moment of the walk of one who steals along, kept.
    world, hips = retarget(skeleton, CLIPS['Sneak'][0]); a, size, _ = cycle(skeleton, world, hips, *CLIPS['Sneak'][2:]); clips['Crouch'] = held(skeleton, world, hips, a + size // 4, 2.0)
    # Speaking: the jaw falls and rises some seven times in two seconds, now more, now less, as syllables do.
    if 'Jaw' in skeleton.index:
        t = np.arange(2 * RATE + 1) / RATE; open_ = np.maximum(np.sin(2 * np.pi * 3.5 * t), 0.0) ** 0.8 * (0.5 + 0.5 * np.sin(2 * np.pi * 0.5 * t + 0.6) ** 2) * np.radians(7.5)
        above = skeleton.above('Jaw')[0]; rest = skeleton.rest('Jaw')
        clips['Speak'] = ({'Jaw': unroll(np.array([(above.inv() * R.from_euler('x', angle) * rest).as_quat() for angle in open_]))}, None)
    # Eyes that stay shut, of those who will not open them again. (A blink the game does by itself: it is too quick to be blended.)
    if 'Lids' in skeleton.index:
        above = skeleton.above('Lids')[0]; rest = skeleton.rest('Lids')
        clips['Shut'] = ({'Lids': unroll(np.array([(above.inv() * R.from_euler('x', np.radians(46)) * rest).as_quat() for _ in range(RATE)]))}, None)
    if '--test' in sys.argv:
        still = {name: R.from_quat(np.tile(skeleton.rest(name).as_quat(), (20, 1))) for name in MOVED}; where = np.tile(skeleton.at('Hips'), (20, 1))
        clips['Rest'] = locals_of(skeleton, still, where)
        world, hips = retarget(skeleton, '77_02'); clips['StandRaw'] = cut(skeleton, world, hips, 200, 19, False, False)
    if whole:
        for name, trial in WHOLE.items():
            if not (SOURCE / f'{trial}.bvh').exists(): print('missing', trial); continue
            world, hips = retarget(skeleton, trial); size = min(len(hips) - 2, 40 * RATE); clips['Raw' + name] = cut(skeleton, world, hips, 0, size, False, False); print(f'Raw{name}: {trial}, {size / RATE:.1f} s')
    clips = {name: level(skeleton, name, clip) for name, clip in clips.items()}; place, turn = fist(skeleton); print('fist: place', [round(float(v), 4) for v in place], 'turn', [round(float(v), 5) for v in turn])
    write(skeleton, clips, speeds)
main('--whole' in sys.argv)
