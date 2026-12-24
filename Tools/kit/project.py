"""Where things are, and how a file becomes an asset of the project."""
import json, os, uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ASSETS = ROOT / 'Assets'
DEPS = Path(os.environ.get('GAME_SOURCES', Path.home() / 'deps'))   # What was fetched once and is not in the project.
_SPACE = uuid.UUID('5b0f7c1e-6d0b-5f0a-9c61-7d1931cafe06')

def ident(name): return str(uuid.uuid5(_SPACE, name))

def write_if_new(path, data):
    """Leaves a file alone that already holds it: no wear, and no other date."""
    path = Path(path)
    data = data.encode() if isinstance(data, str) else data
    if path.exists() and path.read_bytes() == data: return False
    path.parent.mkdir(parents=True, exist_ok=True); path.write_bytes(data)
    return True

def sidecar(path, kind, importer, settings=None):
    data = {'formatVersion': 1, 'id': ident(str(Path(path).relative_to(ROOT))), 'type': kind, 'importer': importer}
    if settings: data['settings'] = settings
    write_if_new(str(path) + '.cnaasset', json.dumps(data, indent=2) + '\n')

def asset(relative):
    """The identity of what lies at a path below Assets."""
    return ident('Assets/' + relative)
