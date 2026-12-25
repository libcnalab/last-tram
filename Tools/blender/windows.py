"""The windows of the shops of Port Merrow, each built as a window dresser would and drawn once, on the processor.

    blender -b --python-use-system-env --python Tools/blender/windows.py -- [names...]

Every shop has a window of 3.13 by 1.95 metres and some depth behind it. What one sees from three metres before the middle
of the glass is the picture: Tools/kit/windows.py puts them all on one sheet, and the town hangs each behind its glass.
The goods are made here of simple shapes, or are models of Poly Haven (CC0) from ~/deps, or what the people of the game wear.
"""
import math, os, pathlib, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
import bpy
from mathutils import Matrix, Vector

ROOT = pathlib.Path(__file__).resolve().parents[2]; DEPS = pathlib.Path(os.environ.get('GAME_SOURCES', os.path.expanduser('~/deps')))
WIDE, HIGH, AWAY = 3.13, 1.95, 3.2
OUT = pathlib.Path(os.environ.get('WINDOWS_OUT', ROOT / 'build' / 'windows'))
R = random.Random(7)

# --- what things are made of -----------------------------------------------------------------------
_made = {}
def stuff(colour, rough=0.6, metal=0.0, glow=0.0, clear=0.0, picture=None, scale=1.0, grey=0.0, tiles=0.0):
    """@param picture The name of a photograph of Poly Haven, laid on from all sides, `scale` metres wide.
    @param grey How much of light the photograph has, where only its grain is wanted and not its colour. @param tiles The side of a glazed tile."""
    key = (tuple(colour), rough, metal, glow, clear, picture, scale, grey, tiles)
    if key in _made: return _made[key]
    m = bpy.data.materials.new('stuff'); m.use_nodes = True; n = m.node_tree.nodes; b = n['Principled BSDF']
    b.inputs['Base Color'].default_value = (*colour, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if glow: b.inputs['Emission Color'].default_value = (*colour, 1); b.inputs['Emission Strength'].default_value = glow
    if clear: b.inputs['Transmission Weight'].default_value = clear; b.inputs['IOR'].default_value = 1.33
    if picture:
        t = n.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(str(DEPS / 'polyhaven' / 'textures' / picture / 'diff.jpg'), check_existing=True); t.projection = 'BOX'; t.projection_blend = 0.2
        c = n.new('ShaderNodeTexCoord'); s = n.new('ShaderNodeMapping'); s.inputs['Scale'].default_value = (1 / scale,) * 3; x = n.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.blend_type = 'MULTIPLY'; x.inputs['Factor'].default_value = 1.0
        l = m.node_tree.links; l.new(c.outputs['Object'], s.inputs['Vector']); l.new(s.outputs['Vector'], t.inputs['Vector']); x.inputs[7].default_value = (*[v / (grey or 1) for v in colour], 1); l.new(x.outputs[2], b.inputs['Base Color'])
        if grey: w = n.new('ShaderNodeRGBToBW'); l.new(t.outputs['Color'], w.inputs[0]); l.new(w.outputs[0], x.inputs[6])
        else: l.new(t.outputs['Color'], x.inputs[6])
    if tiles:
        c = n.new('ShaderNodeTexCoord'); s = n.new('ShaderNodeMapping'); s.inputs['Rotation'].default_value = (math.pi / 2, 0, 0); t = n.new('ShaderNodeTexBrick'); t.offset = 0.5; l = m.node_tree.links
        for a, v in (('Scale', 1.0), ('Brick Width', tiles * 2), ('Row Height', tiles), ('Mortar Size', 0.0035)): t.inputs[a].default_value = v
        for a, k in (('Color1', 1.0), ('Color2', 0.93), ('Mortar', 0.45)): t.inputs[a].default_value = (*[v * k for v in colour], 1)
        l.new(c.outputs['Object'], s.inputs['Vector']); l.new(s.outputs['Vector'], t.inputs['Vector']); l.new(t.outputs['Color'], b.inputs['Base Color'])
    _made[key] = m; return m
def tone(c, by=0.12): k = 1 + R.uniform(-by, by); return tuple(min(max(v * k, 0), 1) for v in c)
WOOD, DARK = lambda: stuff((1.1, 0.85, 0.6), 0.45, picture='oak_veneer_01', scale=1.4), lambda: stuff((0.62, 0.42, 0.3), 0.4, picture='oak_veneer_01', scale=1.4)
BRASS, CHROME, BLACK, PAPER = lambda: stuff((0.83, 0.6, 0.26), 0.25, 1.0), lambda: stuff((0.8, 0.8, 0.82), 0.12, 1.0), lambda: stuff((0.02, 0.02, 0.022), 0.35), lambda: stuff((0.86, 0.82, 0.7), 0.85)
def velvet(c): return stuff(c, 0.95, picture='velour_velvet', scale=0.5, grey=0.12)
def paint(c): return stuff(c, 0.7)
def tiled(c=(0.8, 0.82, 0.78), side=0.075): return stuff(c, 0.18, tiles=side)

# --- shapes ----------------------------------------------------------------------------------------
def put(mesh, material, at=(0, 0, 0), turn=(0, 0, 0), size=(1, 1, 1), smooth=True, bevel=0.0):
    o = bpy.data.objects.new('thing', mesh); bpy.context.scene.collection.objects.link(o); o.location = at; o.rotation_euler = [math.radians(v) for v in turn]; o.scale = size
    if material and not mesh.materials: mesh.materials.append(material)
    if smooth: mesh.polygons.foreach_set('use_smooth', [True] * len(mesh.polygons))
    if bevel: b = o.modifiers.new('b', 'BEVEL'); b.width = bevel; b.segments = 2; b.harden_normals = False
    return o
def box(at, size, material, turn=(0, 0, 0), bevel=0.004):
    """@param at The middle of its underside."""
    x, y, z = size[0] / 2, size[1] / 2, size[2]; m = bpy.data.meshes.new('box')
    m.from_pydata([(-x, -y, 0), (x, -y, 0), (x, y, 0), (-x, y, 0), (-x, -y, z), (x, -y, z), (x, y, z), (-x, y, z)], [], [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
    return put(m, material, at, turn, smooth=False, bevel=min(bevel, min(size) * 0.3))
def lathe(at, profile, material, turn=(0, 0, 0), sides=32, size=1.0):
    """@param profile Pairs of height and radius, from below."""
    P, F = [], []; n = len(profile)
    for z, r in profile: P += [(r * math.cos(2 * math.pi * k / sides), r * math.sin(2 * math.pi * k / sides), z) for k in range(sides)]
    for i in range(n - 1): F += [(i * sides + k, i * sides + (k + 1) % sides, (i + 1) * sides + (k + 1) % sides, (i + 1) * sides + k) for k in range(sides)]
    F += [tuple(range(sides))[::-1], tuple(range((n - 1) * sides, n * sides))]; m = bpy.data.meshes.new('lathe'); m.from_pydata(P, [], F); return put(m, material, at, turn, (size,) * 3)
_ball = {}
def ball(at, size, material, turn=(0, 0, 0)):
    if 'm' not in _ball or _ball['m'].users == 0:
        bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=14); o = bpy.context.object; _ball['m'] = o.data; _ball['m'].use_fake_user = True; bpy.data.objects.remove(o)
    m = _ball['m'].copy(); m.materials.clear(); return put(m, material, at, turn, size if isinstance(size, tuple) else (size,) * 3)
def tube(points, radius, material):
    c = bpy.data.curves.new('tube', 'CURVE'); c.dimensions = '3D'; c.bevel_depth = radius; c.bevel_resolution = 3; s = c.splines.new('NURBS'); s.points.add(len(points) - 1); s.use_endpoint_u = True; s.order_u = min(4, len(points))
    for p, q in zip(s.points, points): p.co = (*q, 1)
    c.materials.append(material); o = bpy.data.objects.new('tube', c); bpy.context.scene.collection.objects.link(o); return o
def words(text, at, high, material, font='OldStandard-Bold', turn=(90, 0, 0), wide=None):
    c = bpy.data.curves.new('words', 'FONT'); c.body = text; c.font = bpy.data.fonts.load(str(DEPS / 'fonts-ofl' / (font + '.ttf')), check_existing=True); c.size = high * 1.4; c.align_x = 'CENTER'; c.align_y = 'CENTER'; c.extrude = 0.0008; c.materials.append(material)
    o = bpy.data.objects.new('words', c); bpy.context.scene.collection.objects.link(o); o.location = at; o.rotation_euler = [math.radians(v) for v in turn]; bpy.context.view_layer.update()
    if wide and o.dimensions.x > wide: o.scale = (wide / o.dimensions.x,) * 3
    return o
def card(text, at, size=(0.16, 0.09), font='OldStandard-Bold', ink=(0.5, 0.05, 0.04), lean=12, ground=(0.88, 0.84, 0.72)):
    """A card with a price or a word on it, leaning back a little. @param at The middle of its foot."""
    w, h = size; box(at, (w, 0.004, h), stuff(ground, 0.8), (-lean, 0, 0), 0.001); a = math.radians(lean); lines = text.split('\n')
    for k, line in enumerate(lines): up = h * (1 - (k + 0.5) / len(lines)); words(line, (at[0], at[1] + math.sin(a) * up - 0.0045, at[2] + math.cos(a) * up), h / len(lines) * 0.62, stuff(ink, 0.7), font, (90 - lean, 0, 0), w * 0.88)

# --- what is brought in ----------------------------------------------------------------------------
_brought = {}
def _import(path):
    before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=str(path)); return [o for o in bpy.data.objects if o not in before]
def _bounds(objects):
    bpy.context.view_layer.update(); P = [o.matrix_world @ Vector(c) for o in objects if o.type == 'MESH' for c in o.bound_box]
    return Vector([min(p[i] for p in P) for i in range(3)]), Vector([max(p[i] for p in P) for i in range(3)])
def bring(name, at, high=None, turn=0.0, wide=None, only=None, lay=(0, 0), tint=None):
    """A model of Poly Haven on its foot at `at`, so high or so wide. @param lay Degrees it is tipped, about x and about y. @param only A word its parts' names must have."""
    parts = _import(DEPS / 'polyhaven' / 'models' / name / f'{name}.gltf')
    if only:
        for o in [o for o in parts if o.type == 'MESH' and only not in o.name]: parts.remove(o); bpy.data.objects.remove(o)
    top = [o for o in parts if o.parent is None]; spin = Matrix.Rotation(math.radians(turn), 4, 'Z') @ Matrix.Rotation(math.radians(lay[0]), 4, 'X') @ Matrix.Rotation(math.radians(lay[1]), 4, 'Y')
    for o in top: o.matrix_world = spin @ o.matrix_world
    lo, hi = _bounds(parts); size = hi - lo; k = high / size.z if high else wide / max(size.x, size.y) if wide else 1.0
    move = Matrix.Translation(Vector(at)) @ Matrix.Scale(k, 4) @ Matrix.Translation(-Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z)))
    for o in top: o.matrix_world = move @ o.matrix_world
    if tint: dye(parts, tint)
    return parts
def dye(parts, tint, grey=0.0):
    """@param grey How light the picture is that is to give its folds and stitches only, and take all its colour from `tint`."""
    for o in parts:
        for slot in getattr(o, 'material_slots', []):
            m = slot.material = slot.material.copy(); b = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None); link = b and next(iter(b.inputs['Base Color'].links), None)
            if not link: continue
            x = m.node_tree.nodes.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.blend_type = 'MULTIPLY'; x.inputs['Factor'].default_value = 1; source = link.from_socket
            if grey: w = m.node_tree.nodes.new('ShaderNodeRGBToBW'); m.node_tree.links.new(source, w.inputs[0]); source = w.outputs[0]
            m.node_tree.links.new(source, x.inputs[6]); x.inputs[7].default_value = (*[v / (grey or 1) for v in tint], 1); m.node_tree.links.new(x.outputs[2], b.inputs['Base Color'])
def loose(m, over):
    """Takes away the pieces of a mesh that reach lower than `over`."""
    import bmesh
    b = bmesh.new(); b.from_mesh(m); b.verts.ensure_lookup_table(); seen, gone = set(), []
    for v in b.verts:
        if v in seen: continue
        piece, todo = [], [v]; seen.add(v)
        while todo:
            a = todo.pop(); piece.append(a)
            for e in a.link_edges:
                w = e.other_vert(a)
                if w not in seen: seen.add(w); todo.append(w)
        if min(a.co.z for a in piece) < over: gone += piece
    bmesh.ops.delete(b, geom=gone, context='VERTS'); b.to_mesh(m); b.free()
def wear(who, part, at, turn=0.0, tint=None, arms=True, high=None, over=None, grey=0.0):
    """Something that one of the people of the game wears, without him. @param part A word of the mesh's name. @param at Where its lowest point is to be. @param over What hangs lower than this is left out: the trousers."""
    parts = _import(ROOT / 'Assets' / 'Models' / 'People' / f'{who}.glb'); rig = next(o for o in parts if o.type == 'ARMATURE'); keep = [o for o in parts if o.type == 'MESH' and part in o.name and o.parent]
    for o in [o for o in parts if o.type == 'MESH' and o not in keep]: parts.remove(o); bpy.data.objects.remove(o)
    if arms:      # Sleeves hang down.
        bpy.context.view_layer.update()
        for side, out in (('Left', 1), ('Right', -1)):
            a, b = rig.pose.bones[side + 'Arm'], rig.pose.bones[side + 'ForeArm']; way = (b.head - a.head).normalized(); down = Vector((0.02 * out * (1 if a.head.x * out > 0 else -1), 0.03, -1)).normalized(); q = way.rotation_difference(down)
            a.matrix = Matrix.Translation(a.head) @ q.to_matrix().to_4x4() @ Matrix.Translation(-a.head) @ a.matrix; bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get(); made = []
    for o in keep:
        m = bpy.data.meshes.new_from_object(o.evaluated_get(deps)); m.transform(o.matrix_world); made.append(m)
        if over: loose(m, over)
    for o in list(parts): bpy.data.objects.remove(o)
    P = [v.co for m in made for v in m.vertices]; lo, hi = Vector([min(p[i] for p in P) for i in range(3)]), Vector([max(p[i] for p in P) for i in range(3)]); k = high / (hi.z - lo.z) if high else 1.0; out = []
    for m in made:
        m.transform(Matrix.Scale(k, 4) @ Matrix.Translation(-Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z)))); o = bpy.data.objects.new('worn', m); bpy.context.scene.collection.objects.link(o); o.location = at; o.rotation_euler = (0, 0, math.radians(turn)); out.append(o)
    if tint: dye(out, tint, grey)
    return out

# --- the window itself -----------------------------------------------------------------------------
def stage(back, floor, deep=1.0, sides=None, warm=1.0, light=1.0, still=False):
    """@param still Whether mirrors are not to show the lamps."""
    bpy.ops.wm.read_factory_settings(use_empty=True); _made.clear(); _ball.clear(); back, floor = back(), floor(); sides = sides() if sides else back
    box((0, deep / 2, -0.05), (WIDE + 1.2, deep + 0.4, 0.05), floor); box((0, deep + 0.03, -0.1), (WIDE + 1.6, 0.06, HIGH + 1.2), back)
    for k in (-1, 1): box((k * (WIDE / 2 + 0.06 + 0.17 * deep), deep / 2, -0.1), (0.06, deep + 0.2, HIGH + 1.2), sides, (0, 0, k * -9))
    box((0, deep / 2 + 0.1, HIGH + 0.25), (WIDE + 1.6, deep + 0.6, 0.05), stuff((0.5, 0.45, 0.38), 0.9))
    def lamp(at, size, power, colour, aim):
        l = bpy.data.lights.new('l', 'AREA'); l.shape = 'RECTANGLE'; l.size, l.size_y = size; l.energy = power; l.color = colour; o = bpy.data.objects.new('l', l); bpy.context.scene.collection.objects.link(o); o.location = at; o.rotation_euler = (Vector(aim) - Vector(at)).to_track_quat('-Z', 'Y').to_euler(); o.visible_glossy = not still
    lamp((0, 0.12, HIGH + 0.16), (WIDE, 0.22), 30 * light * deep ** 0.7, (1.0, 0.86 * (0.93 + 0.07 / warm), 0.66), (0, deep * 0.62, 0.5)); lamp((0, -2.6, 2.6), (4.0, 1.6), 40 * light, (0.93, 0.96, 1.0), (0, 0.5, 0.7))
    w = bpy.data.worlds.new('w'); bpy.context.scene.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (0.75, 0.82, 0.95, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 0.22
    c = bpy.data.cameras.new('c'); c.angle = 2 * math.atan(WIDE / 2 / AWAY); c.sensor_fit = 'HORIZONTAL'; o = bpy.data.objects.new('c', c); bpy.context.scene.collection.objects.link(o); o.location = (0, -AWAY, HIGH / 2); o.rotation_euler = (math.pi / 2, 0, 0); bpy.context.scene.camera = o
def draw(name):
    s = bpy.context.scene; s.render.engine = 'CYCLES'; s.cycles.device = 'CPU'; s.render.threads_mode = 'FIXED'; s.render.threads = 4; s.cycles.samples = int(os.environ.get('SAMPLES', '96')); s.cycles.max_bounces = 6; s.cycles.use_denoising = bool(getattr(bpy.app.build_options, 'openimagedenoise', False))
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = 768, 480, int(os.environ.get('PERCENT', '100')); s.view_settings.view_transform = 'Standard'; s.render.image_settings.file_format = 'PNG'; s.render.filepath = str(OUT / f'{name}.png'); bpy.ops.render.render(write_still=True)

def steps(material, count=3, high=0.2, deep=0.26, start=0.18, wide=WIDE - 0.1):
    """Steps that go up towards the back, for goods to stand on. @return The place of the front of each, and its height."""
    out = []
    for k in range(count): y = start + k * deep; box((0, (y + 1.0) / 2 + 0.02, 0), (wide, 1.04 - y, high * (k + 1)), material); out.append((y + deep / 2, high * (k + 1)))
    return out
def row(n, wide=WIDE - 0.5): return [-wide / 2 + wide * (k + 0.5) / n for k in range(n)]
CURTAIN = lambda c: (lambda: velvet(c))
def drapes(colour, y=0.93, folds=26):
    """Cloth that hangs in folds before the back wall."""
    n = folds * 8; P, F = [], []
    for k in range(n + 1): x = -WIDE / 2 - 0.3 + (WIDE + 0.6) * k / n; d = 0.035 * math.sin(k / 8 * 2 * math.pi) + 0.012 * math.sin(k * 0.37); P += [(x, y + d, -0.02), (x, y + d * 0.7, HIGH + 0.2)]
    F = [(2 * k, 2 * k + 2, 2 * k + 3, 2 * k + 1) for k in range(n)]; m = bpy.data.meshes.new('drapes'); m.from_pydata(P, [], F); put(m, velvet(colour))

# --- the shops -------------------------------------------------------------------------------------
def dummy(at, high=0.9):
    """A tailor's dummy to put a coat on: a foot, a pole and a knob for a head."""
    x, y, z = at; lathe((x, y, z), [(0, 0.17), (0.025, 0.17), (0.04, 0.03), (high, 0.02)], DARK()); return high
def tailor():
    stage(DARK, WOOD); drapes((0.36, 0.07, 0.07))
    for x, y, foot, who, turn in ((-1.12, 0.42, 0.0, 'Emil', 16), (-0.38, 0.62, 0.2, 'Gunman2', 6), (0.38, 0.62, 0.2, 'Man1', -6), (1.12, 0.42, 0.0, 'Silas', -16)):
        if foot: box((x, y, 0), (0.5, 0.44, foot), DARK())
        dummy((x, y + 0.02, foot), 0.75); wear(who, 'suit', (x, y, foot + 0.62), turn, over=0.5); lathe((x, y + 0.02, foot + 1.3), [(0, 0.055), (0.06, 0.05), (0.075, 0.03), (0.08, 0.012), (0.115, 0.02), (0.13, 0.008)], DARK())
    for k, x in enumerate((-0.42, 0.46)):
        for i in range(5): c = R.choice([(0.1, 0.11, 0.16), (0.24, 0.17, 0.1), (0.28, 0.28, 0.28), (0.12, 0.17, 0.12), (0.33, 0.29, 0.22)]); lathe((x - 0.2, 0.2 + 0.105 * (i % 3) + 0.05 * (i // 3), 0.055 + 0.09 * (i // 3)), [(0, 0.052), (0.4, 0.052)], stuff(tone(c), 0.95, picture='velour_velvet', scale=0.2, grey=0.12), (0, 90, R.uniform(-4, 4)))
    card('Suits made to measure\n$22.50', (-0.42, 0.07, 0), (0.42, 0.13)); card('Pressing 25¢', (0.46, 0.07, 0), (0.28, 0.09))
def hats():
    stage(DARK, lambda: velvet((0.06, 0.1, 0.2))); drapes((0.1, 0.2, 0.22)); colours = [(0.3, 0.17, 0.09), (0.16, 0.17, 0.19), (0.03, 0.03, 0.035), (0.1, 0.055, 0.035), (0.6, 0.52, 0.38), (0.07, 0.1, 0.07)]
    for j, (y, z, n) in enumerate(((0.24, 0.16, 5), (0.44, 0.56, 6), (0.62, 0.96, 5), (0.78, 1.36, 6))):
        for k, x in enumerate(row(n, WIDE - 0.35)): t = R.uniform(-28, 28); lathe((x, y, 0), [(0, 0.085), (0.015, 0.085), (0.025, 0.012), (z - 0.02, 0.01), (z, 0.055), (z + 0.05, 0.07)], BRASS() if j % 2 else DARK()); wear('Emil', 'fedora', (x, y, z + 0.005), t, colours[(k * 5 + j * 2) % 6], False, 0.15, grey=0.24)
    for x, c in ((-1.4, (0.5, 0.12, 0.14)), (1.4, (0.16, 0.28, 0.3))):
        for i in range(2): lathe((x, 0.5 - 0.06 * i, 0.19 * i), [(0, 0.16), (0.14, 0.16), (0.141, 0.166), (0.188, 0.166)], stuff(tone(c), 0.7))
    card('Cardew\n$3.95', (0.0, 0.07, 0), (0.24, 0.13)); card('Straws\nfrom $2', (0.86, 0.09, 0), (0.18, 0.11)); card('Fur felt', (-0.86, 0.09, 0), (0.2, 0.08))
def shoes():
    stage(lambda: paint((0.42, 0.46, 0.36)), WOOD); up = steps(velvet((0.12, 0.2, 0.14)), 3, 0.17, 0.2); tints = [(0.02, 0.018, 0.018), (0.13, 0.05, 0.02), (0.3, 0.14, 0.055), (0.06, 0.02, 0.015), (0.5, 0.44, 0.34)]
    for j, (y, z) in enumerate([(0.12, 0.0), *up]):
        for k, x in enumerate(row(7 if j % 2 else 6, WIDE - 0.3)): wear('Emil', 'shoes', (x, y, z + 0.002), R.uniform(-35, 35), tints[(k * 2 + j) % 5], False, 0.135, grey=0.03)
    for z in (0.95, 1.42): box((0, 0.86, z - 0.025), (WIDE + 0.2, 0.3, 0.025), WOOD())
    for z, high in ((0.95, 3), (1.42, 4)):
        for k in range(9):
            if z > 1 or k not in (3, 4, 5):
                for i in range(R.randint(high - 1, high)): box((-1.46 + 0.365 * k, 0.86, z + 0.118 * i), (0.32, 0.18, 0.115), stuff(tone(R.choice([(0.42, 0.13, 0.08), (0.7, 0.62, 0.45), (0.14, 0.2, 0.3), (0.2, 0.28, 0.16)])), 0.8), (0, 0, R.uniform(-3, 3)))
    card("Soles & heels\nwhile you wait\n75¢", (0, 0.78, 0.95), (0.7, 0.36), lean=4); card('$4.85', (-0.48, 0.02, 0), (0.13, 0.07)); card('$3.50', (0.48, 0.02, 0), (0.13, 0.07))
def bread(at, size, turn=0, colour=(0.52, 0.27, 0.1)):
    ball((at[0], at[1], at[2] + size[2] * 0.8), size, stuff(tone(colour), 0.6), (0, 0, turn))
    for k in range(3): a = math.radians(turn); d = (k - 1) * size[0] * 0.5; ball((at[0] + math.cos(a) * d, at[1] + math.sin(a) * d, at[2] + size[2] * 1.72 - abs(d) * 0.12), (size[0] * 0.07, size[1] * 0.5, size[2] * 0.09), stuff((0.8, 0.6, 0.36), 0.8), (0, 0, turn + 25))
def bakery():
    stage(tiled, lambda: paint((0.7, 0.68, 0.6)))
    for z in (0.72, 1.12, 1.5):
        box((0, 0.84, z), (WIDE + 0.2, 0.3, 0.025), WOOD())
        for k, x in enumerate(row(8, WIDE - 0.2)): bread((x, 0.84, z + 0.025), (0.15 + R.uniform(-0.02, 0.03), 0.085, 0.07) if z != 1.12 else (0.105, 0.1, 0.075), R.uniform(-8, 8) if z != 1.5 else 90 + R.uniform(-8, 8), R.choice([(0.52, 0.27, 0.1), (0.42, 0.2, 0.07), (0.6, 0.36, 0.15)]))
    box((0, 0.36, 0), (WIDE - 0.2, 0.44, 0.16), stuff((0.72, 0.7, 0.66), 0.25)); stand = [(0, 0.09), (0.012, 0.09), (0.03, 0.02), (0.12, 0.018), (0.135, 0.15), (0.147, 0.155)]; glass = stuff((0.9, 0.92, 0.9), 0.1)
    for x, cake, tall in ((-1.08, 'strawberry_chocolate_cake', 0.13), (0.0, 'carrot_cake', 0.13), (1.08, 'strawberry_chocolate_cake', 0.13)): lathe((x, 0.36, 0.16), stand, glass); bring(cake, (x, 0.36, 0.308), high=tall, turn=R.uniform(0, 90))
    for x in (-0.55, 0.55):
        lathe((x, 0.34, 0.16), [(0, 0.2), (0.012, 0.22), (0.018, 0.21)], CHROME())
        for k in range(7): a = k * 60; r = 0.12 if k else 0; bring('croissant', (x + r * math.cos(math.radians(a)), 0.34 + r * 0.75 * math.sin(math.radians(a)), 0.18 + (0.035 if not k else 0)), wide=0.14, turn=a + 80)
    for x in (-1.3, 1.3):
        bring('wicker_basket_01', (x, 0.14, 0), wide=0.34)
        for k in range(5): lathe((x - 0.08 + 0.04 * k, 0.14, 0.08), [(0, 0.008), (0.05, 0.028), (0.2, 0.036), (0.36, 0.034), (0.47, 0.022), (0.52, 0.006)], stuff(tone((0.5, 0.26, 0.09)), 0.6), (R.uniform(-14, 4), R.uniform(-16, 16), 0), 14)
    card('Rye 8¢', (-0.62, 0.1, 0), (0.17, 0.08)); card('Cakes to order', (0.12, 0.1, 0), (0.34, 0.09)); card('Rolls 15¢ doz.', (0.75, 0.1, 0), (0.27, 0.08))

# --- small goods -----------------------------------------------------------------------------------
def tin(at, colour, r=0.04, h=0.11, band=(0.86, 0.8, 0.62)): lathe(at, [(0, r), (h, r)], CHROME()); lathe((at[0], at[1], at[2] + 0.006), [(0, r + 0.001), (h - 0.012, r + 0.001)], stuff(colour, 0.5)); lathe((at[0], at[1], at[2] + h * 0.32), [(0, r + 0.0018), (h * 0.3, r + 0.0018)], stuff(band, 0.6))
def pyramid(x, y, n, make, across, high, z=0.0):
    for i in range(n):
        for k in range(n - i): make((x + (k - (n - i - 1) / 2) * across, y, z + i * high))
def bottle(at, glass, h=0.24, r=0.034, label=(0.84, 0.78, 0.6), clear=0.0): lathe(at, [(0, r * 0.94), (0.006, r), (h * 0.58, r), (h * 0.72, r * 0.42), (h * 0.94, r * 0.38), (h * 0.95, r * 0.46), (h, r * 0.46)], stuff(glass, 0.08, clear=clear), sides=20); lathe((at[0], at[1], at[2] + h * 0.16), [(0, r * 1.02), (h * 0.3, r * 1.02)], stuff(label, 0.8), sides=20)
def jar(at, colours, h=0.26, r=0.085):
    """Sweets in a jar: the glass is left out, for one sees no more of it than its lid and its shine."""
    lathe(at, [(0, r), (0.012, r)], stuff((0.7, 0.75, 0.75), 0.05)); lathe((at[0], at[1], at[2] + h * 0.86), [(0, r * 0.8), (0.02, r * 0.86), (h * 0.1, r * 0.8), (h * 0.14, 0.012), (h * 0.2, 0.02), (h * 0.24, 0.004)], CHROME())
    for i in range(7):
        for k in range(10): a = (k + 0.5 * (i % 2)) * 36; ball((at[0] + math.cos(math.radians(a)) * r * 0.82, at[1] + math.sin(math.radians(a)) * r * 0.82, at[2] + 0.03 + i * h * 0.108), 0.0165, stuff(R.choice(colours), 0.15))
def book(at, colour, w=0.035, h=0.23, d=0.16, turn=(0, 0, 0)):
    box(at, (w, d, h), stuff(colour, 0.6), turn, 0.003)
def crate(at, w=0.44, d=0.3, h=0.13, lean=0, full=0.1):
    """An open box of thin boards, tipped towards the glass."""
    m = lambda: stuff(tone((1.15, 0.95, 0.7)), 0.8, picture='oak_veneer_01', scale=0.8); a = math.radians(lean); at = Vector(at); turn = Matrix.Rotation(a, 3, 'X')
    for o, s in (((0, 0, 0), (w, d, 0.012)), ((0, -d / 2, 0), (w, 0.012, h)), ((0, d / 2, 0), (w, 0.012, h)), ((-w / 2, 0, 0), (0.012, d, h)), ((w / 2, 0, 0), (0.012, d, h))): box(at + turn @ Vector(o), s, m(), (lean, 0, 0), 0.002)
    box(at + turn @ Vector((0, 0, full)), (w, d, 0.004), stuff((0.2, 0.17, 0.1), 0.95), (lean, 0, 0), 0)      # Straw, for what lies on it.
    return lambda x, y, z: at + turn @ Vector((x, y, z))
def heap(at, name, n, m, size, w=0.44, d=0.3, lean=0, tints=(None,), only=None):
    """A crate full of what `name` is."""
    place = crate(at, w, d, 0.13, lean)
    for i in range(n):
        for k in range(m): x, y = -w / 2 + w * (i + 0.5) / n, -d / 2 + d * (k + 0.5) / m; bring(name, place(x + R.uniform(-1, 1) * 0.008, y, 0.1 + R.uniform(0, 0.03)), wide=size, turn=R.uniform(0, 360), tint=R.choice(tints), only=only)
def flower(at, colour, r=0.045, heart=(0.8, 0.6, 0.1)):
    for k in range(8): a = k * 45; ball((at[0] + math.cos(math.radians(a)) * r * 0.62, at[1] - 0.012, at[2] + math.sin(math.radians(a)) * r * 0.62), (r * 0.46, r * 0.18, r * 0.46), stuff(tone(colour), 0.8))
    ball((at[0], at[1] - 0.02, at[2]), (r * 0.3, r * 0.2, r * 0.3), stuff(heart, 0.8))
def rose(at, colour, r=0.036):
    ball(at, (r, r, r * 0.9), stuff(tone(colour), 0.75))
    for k in range(5): a = math.radians(k * 72 + 20); ball((at[0] + math.cos(a) * r * 0.55, at[1] - 0.006 + math.sin(a) * r * 0.55, at[2] - r * 0.25), (r * 0.62, r * 0.62, r * 0.7), stuff(tone([v * 0.8 for v in colour]), 0.8))
def bunch(at, n, make, high=0.42, spread=0.16, pot=None):
    """Flowers in a pail or a vase: stems, leaves and heads."""
    x, y, z = at; green = lambda: stuff(tone((0.09, 0.22, 0.06), 0.3), 0.7)
    lathe(at, pot or [(0, 0.075), (0.2, 0.1), (0.205, 0.106), (0.215, 0.1)], stuff((0.5, 0.52, 0.52), 0.35, 0.9) if not pot else stuff((0.7, 0.68, 0.6), 0.2))
    for k in range(n):
        a = R.uniform(0, 2 * math.pi); q = math.sqrt((k + 0.5) / n) * spread; head = (x + math.cos(a) * q, y + math.sin(a) * q * 0.7, z + high + 0.05 * (1 - q / spread) + R.uniform(-0.04, 0.04)); tube([(x + math.cos(a) * 0.03, y, z + 0.15), (x + math.cos(a) * q * 0.6, y + math.sin(a) * q * 0.4, z + high * 0.7), head], 0.0035, green()); make(head)
        for i in range(2): f = R.uniform(0.55, 0.92); ball((x + math.cos(a) * q * f + R.uniform(-0.03, 0.03), y + math.sin(a) * q * f * 0.7, z + high * f), (0.045, 0.01, 0.017), green(), (R.uniform(-40, 40), R.uniform(-60, 60), R.uniform(0, 180)))
def lamp(at, colour=(0.95, 0.75, 0.45), high=0.5, r=0.17): lathe(at, [(0, 0.075), (0.015, 0.075), (0.03, 0.02), (high * 0.3, 0.035), (high * 0.45, 0.012), (high * 0.7, 0.01)], BRASS()); lathe((at[0], at[1], at[2] + high * 0.6), [(0, r), (high * 0.42, r * 0.55)], stuff(colour, 0.9, glow=1.3))
def shelf(z, y=0.84, deep=0.28, material=None): box((0, y, z - 0.025), (WIDE + 0.2, deep, 0.025), material or WOOD())
def rail(z, y=0.12): tube([(-WIDE / 2 - 0.2, y, z), (0, y, z), (WIDE / 2 + 0.2, y, z)], 0.012, BRASS())
def halfcurtain(z, colour, y=0.12):
    """The lower half of the glass is hung with cloth, as where people sit behind it."""
    rail(z, y); n = 320; P, F = [], []
    for k in range(n + 1): x = -WIDE / 2 - 0.1 + (WIDE + 0.2) * k / n; d = 0.02 * math.sin(k / 6 * 2 * math.pi); P += [(x, y + d, -0.02), (x, y + d * 0.6, z)]
    F = [(2 * k, 2 * k + 2, 2 * k + 3, 2 * k + 1) for k in range(n)]; m = bpy.data.meshes.new('half'); m.from_pydata(P, [], F); put(m, stuff(colour, 0.95))

def drugs():
    stage(lambda: paint((0.5, 0.52, 0.44)), lambda: paint((0.62, 0.6, 0.52))); glass = [(0.16, 0.07, 0.02), (0.02, 0.05, 0.16), (0.05, 0.14, 0.08), (0.5, 0.5, 0.46), (0.2, 0.09, 0.03)]
    for j, z in enumerate((0.95, 1.33, 1.68)):
        shelf(z)
        for k, x in enumerate(row(19, WIDE - 0.1)): bottle((x, 0.82, z), glass[(k // 3 + j) % 5], R.choice([0.2, 0.24, 0.27]) if j < 2 else 0.2, 0.036)
    box((0, 0.55, 0), (WIDE - 0.1, 0.5, 0.2), DARK())
    for x, c in ((-1.02, (0.75, 0.02, 0.02)), (1.02, (0.02, 0.42, 0.1))):      # The globes of coloured water by which one knows a druggist.
        lathe((x, 0.42, 0.2), [(0, 0.1), (0.02, 0.1), (0.05, 0.03), (0.12, 0.028), (0.14, 0.05)], BRASS()); ball((x, 0.42, 0.5), (0.17, 0.17, 0.19), stuff(c, 0.04, glow=0.55)); lathe((x, 0.42, 0.67), [(0, 0.05), (0.06, 0.035), (0.1, 0.04), (0.11, 0.05), (0.15, 0.03), (0.24, 0.006)], BRASS())
    for x, c, b in ((-0.45, (0.1, 0.2, 0.42), (0.86, 0.82, 0.7)), (0.45, (0.5, 0.08, 0.06), (0.85, 0.7, 0.3))): pyramid(x, 0.45, 5, lambda p: (box(p, (0.105, 0.06, 0.075), stuff(c, 0.5)), box((p[0], p[1] - 0.0305, p[2] + 0.022), (0.08, 0.002, 0.03), stuff(b, 0.6), bevel=0)), 0.11, 0.076, 0.2)
    lathe((0, 0.36, 0.2), [(0, 0.06), (0.02, 0.065), (0.04, 0.035), (0.07, 0.045), (0.17, 0.095), (0.18, 0.1)], BRASS()); lathe((0.03, 0.34, 0.27), [(0, 0.02), (0.02, 0.024), (0.05, 0.012), (0.24, 0.011), (0.26, 0.018)], BRASS(), (0, 28, 0))
    for x in row(8, WIDE - 0.6): lathe((x, 0.16, 0), [(0, 0.045), (0.035, 0.045), (0.036, 0.047), (0.05, 0.047)], stuff(tone(R.choice([(0.6, 0.3, 0.34), (0.75, 0.72, 0.6), (0.2, 0.36, 0.4)])), 0.4))
    card('Prescriptions\ncompounded', (0, 0.1, 0), (0.42, 0.15)); card('Tonic 60¢', (-0.95, 0.06, 0), (0.24, 0.085)); card('Cold cream 35¢', (0.95, 0.06, 0), (0.32, 0.085))
def books():
    stage(DARK, DARK); hues = [(0.3, 0.05, 0.04), (0.05, 0.12, 0.22), (0.07, 0.17, 0.08), (0.42, 0.32, 0.16), (0.2, 0.08, 0.16), (0.08, 0.08, 0.09), (0.5, 0.44, 0.32)]
    for z in (0.86, 1.22, 1.58):
        shelf(z, material=DARK()); x = -WIDE / 2 - 0.05
        while x < WIDE / 2 + 0.05:
            c, h, n = R.choice(hues), R.uniform(0.2, 0.28), R.randint(2, 7)
            for i in range(n): w = R.uniform(0.022, 0.045); k = tone(c, 0.2); book((x + w / 2, 0.82, z), k, w, h + (0 if n > 4 else R.uniform(-0.02, 0.02)), 0.17); box((x + w / 2, 0.734, z + h * 0.72), (w * 0.8, 0.003, h * 0.09), stuff((0.75, 0.56, 0.24), 0.4, 0.6), bevel=0); x += w + 0.002
            if R.random() < 0.25: x += 0.06
    for j, (y, z) in enumerate(steps(velvet((0.24, 0.05, 0.05)), 2, 0.17, 0.26, 0.2)):
        for k, x in enumerate(row(9 - j, WIDE - 0.35)):
            c = R.choice(hues); a = 14; box((x, y, z), (0.18, 0.028, 0.26), stuff(tone(c), 0.6), (-a, 0, 0)); g = stuff(R.choice([(0.8, 0.62, 0.26), (0.84, 0.8, 0.66)]), 0.6); t = R.choice(['The\nLong\nPier', 'Salt', 'North\nof\nLoon', 'A Lamp\nat Noon', 'The\nQuiet\nMile', 'Tides', 'Mr.\nGrey', 'Ashes']).split('\n')
            for i, w in enumerate(t): u = 0.2 - i * 0.045; words(w, (x, y + math.sin(math.radians(a)) * u - 0.019, z + math.cos(math.radians(a)) * u), 0.026, g, 'PlayfairDisplaySC-Bold', (90 - a, 0, 0), 0.15)
    for x, title in ((-1.12, 'The Merrow Herald'), (-0.38, 'The Lakeshore Post'), (0.38, 'The Merrow Herald'), (1.12, 'Racing Weekly')):
        for i in range(5): box((x + R.uniform(-0.006, 0.006), 0.11, 0.012 * i), (0.4, 0.16, 0.011), PAPER(), (0, 0, R.uniform(-2, 2)), 0.002)
        box((x, 0.115, 0.06), (0.4, 0.004, 0.17), PAPER(), (-30, 0, 0), 0); a = math.radians(30); words(title, (x, 0.115 + math.sin(a) * 0.14 - 0.005, 0.06 + math.cos(a) * 0.14), 0.034, BLACK(), 'OldStandard-Bold', (60, 0, 0), 0.36)
        for c in range(4):
            for l in range(5): u = 0.1 - l * 0.02; box((x - 0.144 + c * 0.096, 0.115 + math.sin(a) * u - 0.005, 0.06 + math.cos(a) * u), (0.08, 0.001, 0.008), stuff((0.3, 0.29, 0.26), 0.9), (-30, 0, 0), 0)
def grocer():
    stage(lambda: paint((0.56, 0.52, 0.36)), lambda: stuff((1.0, 0.8, 0.58), 0.6, picture='oak_veneer_01', scale=1.4)); hues = [(0.5, 0.06, 0.04), (0.08, 0.24, 0.1), (0.62, 0.4, 0.06), (0.06, 0.14, 0.32), (0.55, 0.5, 0.36)]
    for j, z in enumerate((0.98, 1.36, 1.7)):
        shelf(z)
        if j < 2:
            for k, x in enumerate(row(27, WIDE)):
                for i in range(2): tin((x, 0.8, z + 0.112 * i), hues[(k // 4 + j * 2) % 5], 0.045, 0.11)
        else:
            for k, x in enumerate(row(11, WIDE - 0.1)): box((x, 0.8, z), (0.2, 0.12, 0.16), stuff(tone(hues[(k + 1) % 5]), 0.7)); box((x, 0.738, z + 0.05), (0.16, 0.002, 0.06), PAPER(), bevel=0)
    box((0, 0.66, 0), (WIDE - 0.05, 0.62, 0.32), WOOD()); a = 24
    for x, what, n, m, size, tints, only in ((-1.22, 'food_apple_01', 6, 5, 0.086, (None,), None), (-0.73, 'lemon', 6, 5, 0.09, (None,), None), (-0.24, 'food_pears_asian_01', 6, 5, 0.086, (None,), '01_a'), (0.25, 'food_apple_01', 6, 5, 0.086, ((0.55, 1.6, 0.4),), None), (0.74, 'yellow_onion', 6, 5, 0.088, (None,), None), (1.23, 'sweet_potato', 4, 4, 0.13, (None,), None)): heap((x, 0.52, 0.34), what, n, m, size, 0.45, 0.34, a, tints, only)
    for x, c in ((-1.05, 0), (0.0, 2), (1.05, 3)): pyramid(x, 0.17, 3, lambda p: tin(p, hues[c]), 0.093, 0.111)
    for x in (-0.5, 0.52): [bring('bananas', (x + i * 0.15, 0.17 + 0.05 * abs(i), 0.0), high=0.2, turn=R.uniform(-40, 40), only='bunch') for i in (-1, 0, 1)]
    for x, w in ((-1.22, 'Apples 5¢ lb.'), (-0.73, 'Lemons 2 for 5¢'), (-0.24, 'Pears 7¢'), (0.25, 'Greenings 4¢'), (0.74, 'Onions 3¢'), (1.23, 'Yams 4¢')): card(w, (x, 0.32, 0.335), (0.32, 0.085), lean=4)
def barber():
    stage(lambda: paint((0.62, 0.68, 0.62)), lambda: stuff((0.6, 0.6, 0.56), 0.3, picture='marble_tiles', scale=0.8), deep=1.5, still=True); box((0, 1.45, 0), (WIDE + 0.8, 0.08, 0.95), tiled())
    for x in (-0.78, 0.78):
        bring('BarberShopChair_01', (x, 0.72, 0), high=1.22, turn=R.choice([18, -22])); box((x, 1.47, 1.08), (0.95, 0.03, 0.72), DARK(), bevel=0.01); box((x, 1.45, 1.13), (0.85, 0.02, 0.62), stuff((0.7, 0.74, 0.74), 0.03, 1.0), bevel=0)
    shelf(1.0, 1.36, 0.2, stuff((0.75, 0.75, 0.72), 0.15))
    for x in row(15, WIDE): bottle((x, 1.34, 1.0), R.choice([(0.5, 0.26, 0.04), (0.04, 0.2, 0.3), (0.12, 0.3, 0.1), (0.4, 0.05, 0.05)]), R.uniform(0.13, 0.2), 0.026)
    for x in (-1.44, 1.44):      # The pole that says what he is.
        lathe((x, 0.2, 0.55), [(0, 0.05), (0.03, 0.085), (0.06, 0.07)], CHROME()); lathe((x, 0.2, 1.27), [(0, 0.07), (0.03, 0.085), (0.06, 0.05)], CHROME()); ball((x, 0.2, 1.38), 0.07, stuff((0.9, 0.86, 0.72), 0.2, glow=0.8)); lathe((x, 0.2, 0), [(0, 0.12), (0.03, 0.12), (0.05, 0.03), (0.55, 0.03)], CHROME())
        P, F, n = [], [], 240; m = bpy.data.meshes.new('pole')
        for j in range(121):
            for k in range(n): a = 2 * math.pi * k / n; P.append((x + math.cos(a) * 0.065, 0.2 + math.sin(a) * 0.065, 0.61 + 0.66 * j / 120))
        for j in range(120):
            for k in range(n): F.append((j * n + k, j * n + (k + 1) % n, (j + 1) * n + (k + 1) % n, (j + 1) * n + k))
        m.from_pydata(P, [], F)
        for c in ((0.6, 0.03, 0.03), (0.85, 0.83, 0.78), (0.05, 0.1, 0.35), (0.85, 0.83, 0.78)): m.materials.append(stuff(c, 0.25))
        for i, p in enumerate(m.polygons): p.material_index = int(((i % n) / n * 4 + (i // n) / 120 * 6) % 4)
        put(m, None)
    halfcurtain(0.46, (0.72, 0.7, 0.62), 0.05); words("Shave 15¢  ·  Haircut 35¢", (0, 0.02, 0.36), 0.075, stuff((0.45, 0.05, 0.04), 0.7), 'AbrilFatface-Regular')
def pawn():
    stage(DARK, lambda: velvet((0.07, 0.07, 0.1))); drapes((0.12, 0.13, 0.17)); up = steps(velvet((0.24, 0.05, 0.06)), 3, 0.19, 0.24, 0.24)
    for k, (x, z) in enumerate(((0, 1.52), (-0.13, 1.7), (0.13, 1.7))): ball((x, 0.3, z), 0.075, BRASS()); tube([(x, 0.3, z + 0.07), (x * 0.5, 0.3, 1.86), (0, 0.3, 1.95)], 0.006, BRASS())
    y, z = up[2]
    bring('vintage_grandfather_clock_01', (-1.32, 0.74, 0), high=1.75, turn=12); bring('Ukulele_01', (1.18, y, z), high=0.62, turn=-12); bring('mantel_clock_01', (-0.72, y, z), high=0.36); bring('horse_statue_01', (0.0, y, z), high=0.4, turn=60); bring('ornate_mirror_01', (0.66, y + 0.04, z), high=0.6)
    y, z = up[1]
    bring('Camera_01', (-0.86, y, z), high=0.19, turn=-20); bring('brass_goblets', (-0.42, y, z), wide=0.3); bring('vintage_binocular', (0.04, y, z), wide=0.2, turn=20); bring('alarm_clock_01', (0.42, y, z), high=0.17, turn=-10); bring('brass_vase_03', (0.8, y, z), high=0.26); bring('vintage_oil_lamp', (1.2, y, z), high=0.32)
    y, z = up[0]
    for k, x in enumerate(row(5, 1.7)): bring('vintage_pocket_watch', (x - 0.55, y, z), wide=0.1, turn=R.uniform(-20, 20), lay=(35, 0))
    bring('wooden_candlestick', (0.62, y, z), high=0.24); bring('cigarette_case', (0.86, y, z), wide=0.14, turn=20); bring('brass_vase_01', (1.18, y, z), high=0.2)
    for x in (-0.95, 0.95): bring('vintage_suitcase', (x, 0.14, 0), wide=0.5, turn=x * 12, only='01')
    for x in row(12, 1.1): lathe((x, 0.12, 0.03), [(0, 0.011), (0.004, 0.012)], BRASS(), (70, 0, 0)); box((x, 0.13, 0), (0.05, 0.05, 0.03), velvet((0.05, 0.1, 0.2)))
    card('Money to loan', (0, 0.04, 0), (0.36, 0.09)); card('$6', (0.0, up[1][0] - 0.1, up[1][1]), (0.08, 0.05)); card('$14', (-0.72, up[2][0] - 0.1, up[2][1]), (0.08, 0.05))
def butcher():
    stage(tiled, lambda: stuff((0.7, 0.7, 0.66), 0.25)); hot, ham, fat = (0.4, 0.045, 0.03), (0.34, 0.1, 0.045), (0.76, 0.62, 0.48); tube([(-1.8, 0.55, 1.72), (0, 0.55, 1.72), (1.8, 0.55, 1.72)], 0.014, CHROME())
    hook = lambda x: tube([(x, 0.55, 1.735), (x + 0.02, 0.55, 1.75), (x + 0.025, 0.55, 1.7), (x, 0.55, 1.62)], 0.005, CHROME())
    for k, x in enumerate(row(11, WIDE - 0.1)):
        hook(x)
        if k % 3 == 0: lathe((x, 0.55, 1.12), [(0, 0.02), (0.05, 0.1), (0.16, 0.125), (0.3, 0.085), (0.42, 0.032), (0.5, 0.02)], stuff(tone(ham), 0.35)); lathe((x, 0.55, 1.42), [(0, 0.084), (0.012, 0.086), (0.03, 0.07)], stuff((0.1, 0.05, 0.03), 0.8))
        elif k % 3 == 1:
            for i in (-1, 0, 1): lathe((x + i * 0.065, 0.55, 1.12 + abs(i) * 0.08), [(0, 0.004), (0.015, 0.024), (0.38, 0.026), (0.42, 0.004), (0.5 - abs(i) * 0.08, 0.003)], stuff(tone((0.3, 0.07, 0.04)), 0.45))
        else:
            for i in range(3):
                for j in range(4): a = 2 * math.pi * (i / 3); lathe((x + math.cos(a) * 0.04, 0.55 + math.sin(a) * 0.04, 1.05 + j * 0.14), [(0, 0.004), (0.015, 0.018), (0.1, 0.02), (0.13, 0.004)], stuff(tone((0.45, 0.16, 0.08)), 0.4))
    box((0, 0.5, 0), (WIDE - 0.1, 0.75, 0.3), stuff((0.75, 0.76, 0.74), 0.15)); parsley = lambda x, y, z: [ball((x + R.uniform(-0.02, 0.02), y + R.uniform(-0.02, 0.02), z + R.uniform(0, 0.02)), (0.018, 0.018, 0.013), stuff(tone((0.06, 0.24, 0.04), 0.4), 0.8)) for _ in range(4)]
    for k, x in enumerate(row(6, WIDE - 0.2)):
        for j, y in enumerate((0.26, 0.6)):
            z = 0.3 + 0.1 * j; box((x, y, z - 0.004), (0.44, 0.28, 0.018), stuff((0.8, 0.8, 0.78), 0.12), (10, 0, 0)); kind = (k + j * 2) % 3
            for i in range(4 if kind == 0 else 6 if kind == 1 else 1):
                if kind == 0: ball((x - 0.15 + i * 0.1, y, z + 0.045), (0.062, 0.09, 0.022), stuff(tone(hot), 0.3), (14, 0, 25)); ball((x - 0.15 + i * 0.1 + 0.035, y + 0.03, z + 0.05), (0.032, 0.075, 0.018), stuff(fat, 0.4), (14, 0, 25)); ball((x - 0.15 + i * 0.1, y - 0.02, z + 0.064), (0.012, 0.03, 0.006), stuff(fat, 0.4), (14, 0, 25))
                elif kind == 1: lathe((x - 0.17 + i * 0.068, y - 0.1, z + 0.035), [(0, 0.004), (0.015, 0.024), (0.2, 0.026), (0.22, 0.004)], stuff(tone((0.5, 0.2, 0.13)), 0.35), (-80, 0, 0))
                else: lathe((x - 0.17, y, z + 0.085), [(0, 0.04), (0.012, 0.066), (0.05, 0.078), (0.17, 0.084), (0.29, 0.078), (0.328, 0.066), (0.34, 0.04)], stuff((0.33, 0.07, 0.045), 0.45), (0, 90, 0)); [lathe((x - 0.13 + q * 0.065, y, z + 0.085), [(0, 0.083 + 0.002 * (2 - abs(q - 2))), (0.006, 0.083 + 0.002 * (2 - abs(q - 2)))], stuff((0.7, 0.62, 0.48), 0.9), (0, 90, 0)) for q in range(5)]; lathe((x - 0.172, y, z + 0.085), [(0, 0.03), (0.004, 0.03)], stuff(fat, 0.5), (0, 90, 0))
            parsley(x + 0.2, y - 0.1, z + 0.02); parsley(x - 0.2, y - 0.1, z + 0.02)
    for x, w in zip(row(6, WIDE - 0.2), ('Chops 22¢', 'Wurst 18¢', 'Roast 25¢', 'Chops 24¢', 'Franks 15¢', 'Chuck 19¢')): card(w, (x, 0.07, 0.12), (0.22, 0.08), lean=4)
def radio():
    stage(lambda: paint((0.14, 0.24, 0.3)), lambda: paint((0.5, 0.42, 0.28)))
    def wireless(at, w, h, round_=True, colour=(0.62, 0.42, 0.3)):
        x, y, z = at; d = 0.24; wood = stuff(tone(colour), 0.25, picture='oak_veneer_01', scale=0.7); flat = h - w / 2 if round_ else h; prof = [(-w / 2, 0), (w / 2, 0), (w / 2, flat)] + ([(math.cos(a) * w / 2, flat + math.sin(a) * w / 2) for a in [math.pi * k / 24 for k in range(1, 24)]] if round_ else []) + [(-w / 2, flat)]; n = len(prof)
        m = bpy.data.meshes.new('wireless'); m.from_pydata([(p, -d / 2, q) for p, q in prof] + [(p, d / 2, q) for p, q in prof], [], [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(k, k + n, (k + 1) % n + n, (k + 1) % n) for k in range(n)]); put(m, wood, at, smooth=False, bevel=0.012)
        f = y - d / 2; c = z + (h - w / 2 if round_ else h * 0.62); g = min(w * 0.36, h * 0.29); lathe((x, f + 0.004, c), [(0, g), (0.006, g)], stuff((0.4, 0.28, 0.12), 0.9), (90, 0, 0))
        for k in range(-2, 3): t = math.sqrt(max(0, 1 - (k * 0.36) ** 2)) * g; box((x + k * 0.36 * g, f - 0.006, c - t), (0.014, 0.012, 2 * t), wood, bevel=0.002)
        box((x, f - 0.004, z + h * 0.2), (w * 0.3, 0.008, h * 0.1), stuff((1.0, 0.7, 0.3), 0.3, glow=1.6), bevel=0.002)
        for k in (-1, 0, 1): lathe((x + k * w * (0.27 if round_ else 0.4), f, z + h * (0.1 if round_ else 0.2)), [(0, 0.016), (0.02, 0.013)], BLACK(), (90, 0, 0))
    up = steps(DARK(), 2, 0.26, 0.34, 0.26)
    for x, w, h in ((-1.15, 0.34, 0.46), (-0.4, 0.38, 0.52), (0.4, 0.38, 0.52), (1.15, 0.34, 0.46)): wireless((x, up[1][0], up[1][1]), w, h)
    for x, w, h in ((-0.8, 0.44, 0.27), (0.0, 0.5, 0.3), (0.8, 0.44, 0.27)): wireless((x, up[0][0], up[0][1]), w, h, False, (0.5, 0.3, 0.2))
    for x in (-1.36, 1.36):      # A fan for the table.
        lathe((x, 0.24, 0), [(0, 0.09), (0.03, 0.085), (0.05, 0.02), (0.18, 0.018)], BLACK()); lathe((x, 0.26, 0.26), [(0, 0.05), (0.1, 0.03)], BLACK(), (-90, 0, 0))
        for k in range(4): ball((x + math.cos(k * math.pi / 2 + 0.4) * 0.07, 0.2, 0.26 + math.sin(k * math.pi / 2 + 0.4) * 0.07), (0.055, 0.006, 0.036), BRASS(), (0, -90 * k - 23, 0))
        for r in (0.05, 0.1, 0.145): tube([(x + math.cos(a) * r, 0.17, 0.26 + math.sin(a) * r) for a in [2 * math.pi * k / 24 for k in range(26)]], 0.0028, BRASS())
    for x in (-0.95, 0.95): lamp((x, 0.2, 0), (0.95, 0.72, 0.4) if x < 0 else (0.5, 0.75, 0.45), 0.42, 0.13)
    for k, x in enumerate(row(8, 1.3)): box((x, 0.16, 0), (0.07, 0.07, 0.12), stuff((0.6, 0.1, 0.05) if k % 2 else (0.75, 0.6, 0.2), 0.6)); lathe((x, 0.16, 0.12), [(0, 0.014), (0.02, 0.014), (0.025, 0.02), (0.06, 0.026), (0.085, 0.012), (0.09, 0.003)], stuff((0.8, 0.82, 0.84), 0.06))
    words('VOLTA', (0, 0.88, 1.62), 0.24, stuff((1.0, 0.62, 0.2), 0.4, glow=2.2), 'Limelight-Regular'); words('the voice in your parlor', (0, 0.88, 1.36), 0.09, stuff((0.85, 0.78, 0.6), 0.6), 'Lobster-Regular'); card('$39.50\n$4 a month', (0, 0.05, 0), (0.28, 0.12))
def flowers():
    stage(lambda: paint((0.42, 0.5, 0.38)), lambda: stuff((0.6, 0.6, 0.56), 0.5, picture='marble_tiles', scale=0.8)); up = steps(stuff((0.8, 0.8, 0.74), 0.5), 2, 0.26, 0.32, 0.36); hues = [(0.62, 0.03, 0.04), (0.85, 0.72, 0.74), (0.75, 0.24, 0.32), (0.85, 0.62, 0.1), (0.85, 0.83, 0.76), (0.36, 0.16, 0.46)]
    for k, x in enumerate(row(5, WIDE - 0.1)): c = hues[k % 6]; bunch((x, up[1][0], up[1][1]), 26, (lambda p: rose(p, c)) if k % 2 == 0 else (lambda p: flower(p, c, 0.055)), 0.52, 0.24)
    for k, x in enumerate(row(6, WIDE - 0.2)): c = hues[(k * 5 + 3) % 6]; bunch((x, up[0][0], up[0][1]), 20, (lambda p: flower(p, c)) if k % 2 == 0 else (lambda p: rose(p, c)), 0.36, 0.17)
    bring('potted_plant_04', (-1.3, 0.24, 0), high=0.5); bring('potted_plant_01', (1.32, 0.26, 0), high=0.62); bring('anthurium_botany_01', (0.42, 0.24, 0), high=0.34, only='01_a')
    for x, c in ((-0.72, hues[4]), (0.0, hues[0]), (0.86, hues[2])): bunch((x, 0.19, 0), 14, lambda p: rose(p, c, 0.03), 0.24, 0.12, [(0, 0.04), (0.03, 0.06), (0.09, 0.055), (0.13, 0.035), (0.15, 0.045)])
    for x, c in ((-0.95, hues[0]), (0, hues[4]), (0.95, hues[5])):      # Wreaths on the wall.
        for i in range(90): a = i * 0.0698 * 2; q = 0.17 + R.uniform(-0.035, 0.035); ball((x + math.cos(a) * q, 0.93 + R.uniform(-0.03, 0.01), 1.62 + math.sin(a) * q), (0.036, 0.012, 0.016), stuff(tone((0.06, 0.17, 0.05), 0.35), 0.7), (R.uniform(-40, 40), -math.degrees(a) + 90 + R.uniform(-40, 40), 0))
        for i in range(9): a = i * 2 * math.pi / 9; rose((x + math.cos(a) * 0.17, 0.89, 1.62 + math.sin(a) * 0.17), c, 0.026)
    card('Roses 75¢ doz.', (-0.36, 0.05, 0), (0.28, 0.08)); card('Wreaths', (1.02, 0.05, 0), (0.18, 0.08))
def cigars():
    stage(DARK, WOOD); candy = [[(0.7, 0.04, 0.05)], [(0.8, 0.5, 0.05), (0.75, 0.2, 0.04)], [(0.8, 0.78, 0.7), (0.65, 0.05, 0.08)], [(0.1, 0.4, 0.12)], [(0.16, 0.07, 0.03)], [(0.75, 0.35, 0.45), (0.8, 0.75, 0.5)]]
    for z in (0.86, 1.36):
        shelf(z)
        if z < 1:
            for k, x in enumerate(row(12, WIDE - 0.1)): jar((x, 0.82, z), candy[k % 6], 0.3, 0.095)
        else:
            for k, x in enumerate(row(30, WIDE)): bottle((x, 0.8, z), R.choice([(0.1, 0.03, 0.01), (0.12, 0.04, 0.015)]) if k // 10 != 1 else (0.5, 0.2, 0.02), 0.25, 0.034, (0.6, 0.06, 0.04) if k // 10 != 1 else (0.84, 0.78, 0.56))
    up = steps(velvet((0.07, 0.16, 0.11)), 2, 0.2, 0.28, 0.24); wrap = [(0.42, 0.07, 0.04), (0.1, 0.22, 0.12), (0.5, 0.36, 0.1)]
    for j, (y, z) in enumerate(up):
        for k, x in enumerate(row(8 - j, WIDE - 0.25)):
            c = wrap[(k + j) % 3]; box((x, y, z), (0.24, 0.15, 0.05), stuff((1.1, 0.8, 0.55), 0.6, picture='oak_veneer_01', scale=0.5), bevel=0.002); box((x, y + 0.08, z + 0.05), (0.24, 0.008, 0.15), stuff(c, 0.6), (-14, 0, 0), 0.002); words(R.choice(['La Rosa', 'Heron', 'Captain', 'Merrow\'s', 'Corona']), (x, y + 0.092, z + 0.125), 0.04, stuff((0.86, 0.68, 0.3), 0.5), 'AbrilFatface-Regular', (76, 0, 0), 0.2)
            for i in range(9): lathe((x - 0.1 + i * 0.025, y - 0.066, z + 0.055), [(0, 0.005), (0.008, 0.0105), (0.12, 0.0105), (0.13, 0.007)], stuff(tone((0.17, 0.075, 0.03)), 0.7), (-90, 0, 0), 12); lathe((x - 0.1 + i * 0.025, y - 0.03, z + 0.055), [(0, 0.0112), (0.014, 0.0112)], stuff((0.75, 0.5, 0.12), 0.4), (-90, 0, 0), 12)
    pyramid(-1.05, 0.15, 6, lambda p: (box(p, (0.055, 0.024, 0.072), stuff((0.07, 0.2, 0.12), 0.5), bevel=0.001), box((p[0], p[1] - 0.0125, p[2] + 0.024), (0.036, 0.001, 0.03), stuff((0.8, 0.62, 0.25), 0.5), bevel=0)), 0.06, 0.073); pyramid(1.05, 0.15, 6, lambda p: (box(p, (0.055, 0.024, 0.072), stuff((0.62, 0.56, 0.42), 0.5), bevel=0.001), box((p[0], p[1] - 0.0125, p[2] + 0.024), (0.036, 0.001, 0.03), stuff((0.5, 0.05, 0.04), 0.5), bevel=0)), 0.06, 0.073)
    for x in row(5, 1.0): tube([(x - 0.07, 0.18, 0.05), (x - 0.02, 0.17, 0.02), (x + 0.03, 0.17, 0.02)], 0.006, BLACK()); lathe((x + 0.045, 0.17, 0), [(0, 0.012), (0.012, 0.021), (0.05, 0.022), (0.055, 0.018)], stuff((0.2, 0.07, 0.03), 0.3))
    card('Golden Pipe 15¢', (0.0, 0.07, 0), (0.3, 0.085)); words('Drink Sarsa', (0, 0.9, 1.78), 0.13, stuff((0.75, 0.12, 0.08), 0.5, glow=0.25), 'Lobster-Regular')
def furniture():
    stage(lambda: velvet((0.34, 0.3, 0.2)), lambda: stuff((0.9, 0.66, 0.46), 0.35, picture='oak_veneer_01', scale=1.8), deep=1.5); box((0, 0.75, 0), (2.2, 1.1, 0.008), stuff((0.24, 0.06, 0.05), 0.95, picture='velour_velvet', scale=0.6, grey=0.12)); box((0, 0.75, 0.001), (1.98, 0.9, 0.009), stuff((0.42, 0.32, 0.16), 0.95, picture='velour_velvet', scale=0.6, grey=0.12)); box((0, 0.75, 0.002), (1.8, 0.74, 0.01), stuff((0.1, 0.13, 0.2), 0.95, picture='velour_velvet', scale=0.6, grey=0.12))
    bring('Sofa_01', (0.05, 1.08, 0.01), wide=1.6); bring('ArmChair_01', (-1.12, 0.62, 0), high=0.92, turn=36); bring('side_table_01', (1.05, 0.95, 0), high=0.58); lamp((1.05, 0.95, 0.58), (0.95, 0.74, 0.42), 0.52, 0.19); bring('vintage_grandfather_clock_01', (1.44, 1.2, 0), high=1.86, turn=-14)
    bring('WoodenTable_01', (0.1, 0.36, 0), high=0.34); bring('ceramic_vase_03', (0.1, 0.34, 0.34), high=0.24); lathe((-1.46, 1.2, 0), [(0, 0.14), (0.02, 0.14), (0.04, 0.02), (1.35, 0.014)], BRASS()); lathe((-1.46, 1.2, 1.28), [(0, 0.24), (0.26, 0.11)], stuff((0.9, 0.6, 0.36), 0.9, glow=1.2))
    for x, w, h, c in ((-0.42, 0.62, 0.44, (0.18, 0.26, 0.24)), (0.46, 0.5, 0.4, (0.36, 0.26, 0.14))): box((x, 1.5, 1.2), (w, 0.03, h), stuff((0.6, 0.42, 0.16), 0.35, 0.8), bevel=0.012); box((x, 1.48, 1.25), (w - 0.1, 0.012, h - 0.1), stuff(c, 0.5), bevel=0); ball((x - 0.08, 1.475, 1.34), (w * 0.24, 0.004, h * 0.13), stuff([v * 1.7 for v in c], 0.5)); ball((x + 0.12, 1.475, 1.3), (w * 0.2, 0.004, h * 0.1), stuff([v * 0.5 for v in c], 0.5))
    card('This parlor suite\n$79  ·  easy terms', (0.62, 0.16, 0), (0.46, 0.15))
def diner():
    stage(lambda: paint((0.6, 0.52, 0.36)), lambda: stuff((0.6, 0.58, 0.52), 0.3, picture='marble_tiles', scale=0.8), deep=1.9); box((0, 1.25, 0), (WIDE + 1.4, 0.5, 0.92), stuff((0.4, 0.06, 0.05), 0.3)); box((0, 1.2, 0.92), (WIDE + 1.4, 0.62, 0.04), stuff((0.75, 0.74, 0.7), 0.2)); tube([(-2.2, 0.98, 0.9), (0, 0.98, 0.9), (2.2, 0.98, 0.9)], 0.012, CHROME())
    for x in row(5, WIDE - 0.3): lathe((x, 0.66, 0), [(0, 0.16), (0.02, 0.16), (0.04, 0.04), (0.62, 0.035), (0.66, 0.1), (0.68, 0.17), (0.7, 0.17)], CHROME()); lathe((x, 0.66, 0.7), [(0, 0.17), (0.04, 0.185), (0.07, 0.15)], stuff((0.45, 0.05, 0.04), 0.3))
    box((-0.95, 1.3, 0.96), (0.7, 0.34, 0.03), CHROME()); box((-0.95, 1.3, 1.16), (0.7, 0.34, 0.012), stuff((0.8, 0.84, 0.84), 0.05)); box((-0.95, 1.3, 1.38), (0.72, 0.36, 0.025), CHROME())
    for k in (-1, 1):
        for j in (-1, 1): box((-0.95 + k * 0.34, 1.3 + j * 0.16, 0.96), (0.014, 0.014, 0.44), CHROME())
    for z, names in ((0.99, ('strawberry_chocolate_cake', 'carrot_cake')), (1.172, ('carrot_cake', 'strawberry_chocolate_cake'))):
        for k, n in zip((-1, 1), names): bring(n, (-0.95 + k * 0.17, 1.28, z), wide=0.22)
    for x, r, h in ((0.62, 0.13, 0.42), (0.95, 0.13, 0.42)): lathe((x, 1.36, 0.96), [(0, r), (0.02, r), (0.03, r * 0.86), (h, r * 0.86), (h + 0.06, r * 0.5), (h + 0.08, 0.02), (h + 0.11, 0.025), (h + 0.12, 0.004)], CHROME()); lathe((x, 1.22, 1.03), [(0, 0.012), (0.05, 0.012)], BLACK(), (90, 0, 0))
    for x in (-0.3, 0.05, 0.32, 1.3): lathe((x, 1.02, 0.96), [(0, 0.07), (0.006, 0.075)], stuff((0.85, 0.84, 0.8), 0.15)); lathe((x, 1.02, 0.966), [(0, 0.025), (0.02, 0.036), (0.07, 0.042)], stuff((0.85, 0.84, 0.8), 0.15))
    for z in (1.42, 1.72): shelf(z, 1.8, 0.2, stuff((0.75, 0.74, 0.7), 0.3)); [lathe((x, 1.78, z), [(0, 0.03), (0.02, 0.042), (0.09, 0.046)], stuff((0.85, 0.84, 0.8), 0.15)) for x in row(22, WIDE + 0.2) if abs(x - 0.2) > 0.42 or z > 1.5]
    box((0.2, 1.62, 1.3), (0.78, 0.03, 0.42), stuff((0.03, 0.04, 0.035), 0.9))
    for k, w in enumerate(('Hash 20¢', 'Chili 15¢', 'Pie 10¢', 'Coffee 5¢')): words(w, (0.2, 1.6, 1.65 - k * 0.095), 0.06, stuff((0.85, 0.84, 0.78), 0.9), 'SpecialElite-Regular')
    for x in (-1.1, 0.0, 1.1): lathe((x, 0.9, 1.72), [(0, 0.13), (0.03, 0.14), (0.07, 0.11), (0.1, 0.05), (0.13, 0.012), (0.5, 0.008)], stuff((0.95, 0.8, 0.55), 0.3, glow=1.1))
    halfcurtain(0.42, (0.5, 0.07, 0.05)); card('Blue plate 35¢', (-0.95, 0.04, 0.0), (0.4, 0.14), lean=4)

SHOPS = {f.__name__: f for f in (bakery, tailor, drugs, books, grocer, hats, shoes, barber, pawn, butcher, radio, flowers, cigars, furniture, diner)}

if __name__ == '__main__':
    asked = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []; OUT.mkdir(parents=True, exist_ok=True)
    for name in asked or SHOPS: R.seed(name); SHOPS[name](); draw(name); print('window:', name, flush=True)
