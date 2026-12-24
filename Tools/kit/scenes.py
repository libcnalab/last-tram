"""Scenes as CNA Studio reads them, written by script. They are ordinary ones: open them in Studio and go on there."""
import json, math
from .project import ROOT, asset, ident, write_if_new

class Asset(str):
    """A path below Assets."""
class Ref(str):
    """The id of an entity of the same scene."""
GAME = 'LastTram'

def quaternion(turn):
    """@param turn Degrees to the left about the vertical, or (yaw, pitch) with pitch upwards, or a quaternion."""
    if isinstance(turn, (int, float)): turn = (turn, 0)
    if len(turn) == 4: return list(turn)
    y, p = math.radians(turn[0]) / 2, math.radians(turn[1]) / 2
    # First about X, then about Y.
    return [round(v, 6) for v in (math.cos(y) * math.sin(p), math.sin(y) * math.cos(p), -math.sin(y) * math.sin(p), math.cos(y) * math.cos(p))]

class Scene:
    def __init__(self, name, **environment): self.name, self.environment, self.entities = name, environment, []
    def add(self, name, at=(0, 0, 0), parent=None, turn=0, scale=1.0, enabled=True, **components):
        """@param components CNA's by their names, the game's with G_ before them."""
        entity = {'id': ident(f'{self.name}/{len(self.entities)}/{name}'), 'name': name}
        if parent: entity['parent'] = parent
        if not enabled: entity['enabled'] = False
        made = {'CNA.Transform': {'position': [round(v, 4) for v in at], 'rotation': quaternion(turn), 'scale': list(scale) if isinstance(scale, (tuple, list)) else [scale] * 3}}
        for kind, values in components.items():
            values, refs = dict(values), {}
            for key, value in list(values.items()):
                if isinstance(value, Asset): values[key] = asset(value); refs[key] = 'asset'
                elif isinstance(value, Ref): values[key] = str(value); refs[key] = 'entity'
            if refs: values['$refs'] = refs
            made[GAME + '.' + kind[2:] if kind.startswith('G_') else 'CNA.' + kind] = values
        entity['components'] = made; self.entities.append(entity)
        return Ref(entity['id'])
    def write(self):
        head = {'formatVersion': 2, 'sceneId': ident('scene/' + self.name), 'name': self.name.split('/')[-1], 'coordinates': 'yUp'}
        if self.environment:
            refs = {k: 'asset' for k, v in self.environment.items() if isinstance(v, Asset)}
            head['environment'] = {k: asset(v) if isinstance(v, Asset) else v for k, v in self.environment.items()}
            if refs: head['environment']['$refs'] = refs
        text = json.dumps(head, indent=1)[:-2] + ',\n "entities": [\n' + ',\n'.join('  ' + json.dumps(e, separators=(',', ':')) for e in self.entities) + '\n ]\n}\n'
        return write_if_new(ROOT / 'Scenes' / (self.name + '.cnascene'), text)
