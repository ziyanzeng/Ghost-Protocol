import bpy,bmesh,json,math
from pathlib import Path
from mathutils import Vector
OUT=Path('/tmp/ghost-pistol001');OUT.mkdir(exist_ok=True)
# Source is a high-poly display prop without packed textures or a skeleton.
# Keep its silhouette, rail light and slide geometry; author rigid mechanics.
for o in list(bpy.data.objects):
 if o.name not in ['pistul','light']:bpy.data.objects.remove(o,do_unlink=True)
obj=bpy.data.objects['pistul'];mesh=obj.data
parents=list(range(len(mesh.vertices)))
def root(i):
 while parents[i]!=i:parents[i]=parents[parents[i]];i=parents[i]
 return i
for e in mesh.edges:
 a,b=map(root,e.vertices)
 if a!=b:parents[b]=a
slide_root=root(0)
for name in ['Root','Slide','Magazine']:obj.vertex_groups.new(name=name)
groups={n:[] for n in ['Root','Slide','Magazine']}
for v in mesh.vertices:
 bone='Slide' if root(v.index)==slide_root or v.co.z>.198 else 'Magazine' if v.co.z<.034 else 'Root'
 groups[bone].append(v.index)
for n,ids in groups.items():
 if ids:obj.vertex_groups[n].add(ids,1,'REPLACE')
for o in list(bpy.data.objects):
 if o.type!='MESH':continue
 if o!=obj:o.vertex_groups.new(name='Root').add(list(range(len(o.data.vertices))),1,'REPLACE')
 for v in o.data.vertices:v.co=Vector((v.co.y,-(v.co.x-.09),v.co.z-.12))*.75
 bpy.context.view_layer.objects.active=o;o.select_set(True)
 dec=o.modifiers.new('Game mesh reduction','DECIMATE');dec.ratio=.085;dec.use_collapse_triangulate=True;bpy.ops.object.modifier_apply(modifier=dec.name)
 for p in o.data.polygons:p.use_smooth=True
 o.select_set(False)
# Internal magazine body emerges from the authored base plate during reload.
# It is hidden inside the grip in the rest pose.
bpy.ops.mesh.primitive_cube_add(size=1,location=(0,-.011,-.039));mag=bpy.context.object;mag.name='MagazineBody';mag.dimensions=(.021,.028,.085);mag.rotation_euler[0]=math.radians(12);bpy.ops.object.transform_apply(location=False,rotation=True,scale=True);mag.vertex_groups.new(name='Magazine').add(list(range(len(mag.data.vertices))),1,'REPLACE')
armdata=bpy.data.armatures.new('Pistol001Skeleton');arm=bpy.data.objects.new('Pistol001Rig',armdata);bpy.context.collection.objects.link(arm);bpy.context.view_layer.objects.active=arm;bpy.ops.object.select_all(action='DESELECT');arm.select_set(True);bpy.ops.object.mode_set(mode='EDIT')
for n,p in [('Root',(0,0,0)),('Slide',(0,0,.06)),('Magazine',(0,-.011,-.039))]:
 b=armdata.edit_bones.new(n);b.head=p;b.tail=Vector(p)+Vector((0,.025,0))
 if n!='Root':b.parent=armdata.edit_bones['Root']
bpy.ops.object.mode_set(mode='OBJECT')
objects=[o for o in bpy.data.objects if o.type=='MESH']
for o in objects:
 mod=o.modifiers.new('Rigid weapon bones','ARMATURE');mod.object=arm;o.parent=arm
 o.data.materials.clear();mat=bpy.data.materials.get('Pistol001Metal') or bpy.data.materials.new('Pistol001Metal');o.data.materials.append(mat)
bpy.ops.object.select_all(action='DESELECT')
for o in objects+[arm]:o.select_set(True)
bpy.context.view_layer.objects.active=arm
bpy.ops.export_scene.fbx(filepath=str(OUT/'SK_Pistol001.fbx'),use_selection=True,object_types={'ARMATURE','MESH'},add_leaf_bones=False,bake_anim=False,axis_forward='-Y',axis_up='Z',apply_unit_scale=True,apply_scale_options='FBX_SCALE_NONE',mesh_smooth_type='FACE')
report=dict(source='Pistol_001 by xiaofeiArt',source_vertices=687967,vertices=sum(len(o.data.vertices) for o in objects),triangles=sum(len(p.vertices)-2 for o in objects for p in o.data.polygons),bones=['Root','Slide','Magazine'],texture_files_available=False,changes='Reduced geometry; preserved silhouette and rail light; rigid slide/magazine rig; internal magazine body. Project-authored metal material.')
(OUT/'provenance.json').write_text(json.dumps(report,indent=2));print(report)
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'Pistol001_Game.blend'))
