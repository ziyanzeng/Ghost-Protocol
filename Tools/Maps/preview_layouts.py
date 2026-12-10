"""Offline preview of layouts.py using the Blender kit (no Unreal needed).

Run: /Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup --python Tools/Maps/preview_layouts.py [-- L2_Factory ...]
Out: Saved/Maps/preview/<map>_top.png (north up, roofs hidden, cover points marked) and <map>_view.png (oblique).
NewMap kit meshes (SM_*) are drawn as grey bounding boxes. UE (x, y) maps to Blender (x, -y), yaw to -yaw.
"""
import json
import math
import os
import sys

import bpy
import mathutils

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
import layouts  # noqa: E402

OUT = os.path.join(ROOT, 'Saved', 'Maps', 'preview'); os.makedirs(OUT, exist_ok=True)
args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
SM = json.load(open(os.path.join(ROOT, 'Saved', 'Maps', 'survey.json')))['kit']

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=os.path.join(ROOT, 'SourceArt', 'Maps', 'Kit', 'GP_LevelKit.glb'))
src = {o.name.split('.')[0]: o for o in bpy.context.scene.objects if o.type == 'MESH'}
for o in src.values(): o.hide_render = True; o.hide_viewport = True

unit = bpy.data.meshes.new('unit'); unit.from_pydata([(x, y, z) for z in (0, 1) for y in (0, 1) for x in (0, 1)], [],
                                                      [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (1, 3, 7, 5), (3, 2, 6, 7), (2, 0, 4, 6)])
grey = bpy.data.materials.new('grey'); grey.use_nodes = True
grey.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.35, 0.33, 0.30, 1); unit.materials.append(grey)
mk = bpy.data.materials.new('marker'); mk.use_nodes = True
bs = mk.node_tree.nodes['Principled BSDF']; bs.inputs['Emission Color'].default_value = (1, 0.1, 0.1, 1); bs.inputs['Emission Strength'].default_value = 8


def place(col, it):
    yaw = math.radians(-it['yaw']); R = mathutils.Matrix.Rotation(yaw, 3, 'Z')
    pos = mathutils.Vector((it['x'], -it['y'], it['z'])); sx, sy, sz = it['s']
    m = it['mesh']
    if m.startswith('K_'):
        ob = bpy.data.objects.new(m, src[m].data); ob.location = pos; ob.rotation_euler = (0, 0, yaw); ob.scale = (sx, sy, sz)
    else:
        k = SM[m]; size = [v / 100 for v in k['size']]; mn = k['min']
        local = mathutils.Vector((mn[0] / 100 * sx, -(mn[1] / 100 + size[1]) * sy, mn[2] / 100 * sz))
        ob = bpy.data.objects.new(m, unit); ob.location = pos + R @ local; ob.rotation_euler = (0, 0, yaw)
        ob.scale = (size[0] * sx, size[1] * sy, size[2] * sz)
    col.objects.link(ob)
    return ob


def marker(col, x, y, z, high, r=0.9):
    bpy.ops.mesh.primitive_cone_add(radius1=r, depth=2.5 if high else 1.2, location=(x, -y, z + (1.25 if high else 0.6)))
    ob = bpy.context.active_object; ob.data.materials.append(mk)
    for c in ob.users_collection: c.objects.unlink(ob)
    col.objects.link(ob)


sc = bpy.context.scene
eng = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items]
sc.render.engine = 'BLENDER_EEVEE' if 'BLENDER_EEVEE' in eng else 'BLENDER_EEVEE_NEXT'
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sc.collection.objects.link(sun)
sun.rotation_euler = (math.radians(35), math.radians(10), math.radians(-40)); sun.data.energy = 3.5
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[1].default_value = 1.2
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.clip_end = 2000

data = layouts.build()
for name, d in data.items():
    if args and name not in args: continue
    col = bpy.data.collections.new(name); sc.collection.children.link(col)
    roofs = []
    for it in d['items']:
        ob = place(col, it)
        if it.get('roof'): roofs.append(ob)
    for c in d['covers']: marker(col, c['x'], c['y'], c['z'], c['high'])
    sx, sy, _ = d['start']
    bpy.ops.mesh.primitive_cylinder_add(radius=1.5, depth=0.4, location=(sx, -sy, 0.3)); st = bpy.context.active_object
    st.data.materials.append(mk); [c.objects.unlink(st) for c in st.users_collection]; col.objects.link(st)
    # top-down: north (+X) up, east (+Y UE = -Y Blender) right
    for r in roofs: r.hide_render = True
    cam.data.type = 'ORTHO'; cam.data.ortho_scale = d['span']
    cam.location = (0, 0, 300); cam.rotation_euler = (0, 0, math.radians(-90))
    sc.render.resolution_x = sc.render.resolution_y = 1024
    sc.render.filepath = os.path.join(OUT, f'{name}_top.png'); bpy.ops.render.render(write_still=True)
    import minimap_post
    rgb = minimap_post.load(sc.render.filepath)[..., :3]
    minimap_post.save(sc.render.filepath, minimap_post.stylise(rgb, d['outline'], d['span']))
    for r in roofs: r.hide_render = False
    # oblique view from the player start side (south-west, looking north-east)
    cam.data.type = 'PERSP'; cam.data.lens = 24
    h = d['half']
    cam.location = (-h * 1.25, h * 0.55, h * 0.75)
    direction = mathutils.Vector((h * 0.15, -h * 0.05, 0)) - cam.location
    cam.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
    sc.render.resolution_x = 1600; sc.render.resolution_y = 900
    sc.render.filepath = os.path.join(OUT, f'{name}_view.png'); bpy.ops.render.render(write_still=True)
    col.hide_render = True
    print('PREVIEW', name, len(d['items']))
