"""Models and skies of Poly Haven (CC0), taken over as they are."""
import json, shutil
from PIL import Image
from .project import ASSETS, DEPS, sidecar, write_if_new

def model(name, to=None):
    """Copies a model with its pictures to Assets/Models/Props/NAME."""
    source, target = DEPS / 'polyhaven' / 'models' / name, ASSETS / 'Models' / 'Props' / (to or name)
    for path in sorted(source.rglob('*')):
        if path.is_dir(): continue
        out = target / path.relative_to(source); out.parent.mkdir(parents=True, exist_ok=True)
        if not out.exists() or out.stat().st_size != path.stat().st_size: shutil.copyfile(path, out)
        if out.suffix == '.gltf': sidecar(out, 'Model', 'CNA.ModelImporter')
        elif out.suffix in ('.jpg', '.png'): sidecar(out, 'Texture2D', 'CNA.TextureImporter', {'wrapMode': 'Wrap', 'filterMode': 'Linear', 'generateMipmaps': True})
    return f'Models/Props/{to or name}/{name}.gltf'

def sky(name, source, width=2048):
    """A picture of all that is around, and the environment map made of it."""
    out = ASSETS / 'Textures' / 'Sky' / (name + '.jpg')
    if not out.exists():
        out.parent.mkdir(parents=True, exist_ok=True)
        Image.open(DEPS / 'polyhaven' / 'hdris' / (source + '.jpg')).convert('RGB').resize((width, width // 2), Image.LANCZOS).save(out, quality=90)
    sidecar(out, 'Texture2D', 'CNA.TextureImporter', {'wrapMode': 'Clamp', 'filterMode': 'Linear'})
    env = ASSETS / 'Textures' / 'Sky' / (name + '.cnaenv')
    from .project import ident, ROOT
    write_if_new(env, json.dumps({'formatVersion': 1, 'name': name, 'panorama': ident(str(out.relative_to(ROOT)))}, indent=2) + '\n'); sidecar(env, 'EnvironmentMap', 'CNA.EnvironmentMapImporter')
