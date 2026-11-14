"""Local robot rigging. Run with Blender --background --python ... -- <name>.

Imports the licensed Sotudios mesh and the team's exported Manny reference.
Fits a separate skeleton, transfers anatomical skin weights, and retains the
original UVs. No network service or runtime Python is needed.
"""
import bpy, sys, json, math, heapq
from mathutils.kdtree import KDTree
from pathlib import Path
from mathutils import Vector, Matrix

ROOT = Path(__file__).resolve().parents[2]
WORK = ROOT / 'Saved/GroupB'
SOURCE = WORK / 'RobotSource/humanoid-robot-pack-v1.0.0'
NAME = sys.argv[sys.argv.index('--')+1] if '--' in sys.argv else 'cap'
OUT = WORK / 'RobotRigged' / NAME
OUT.mkdir(parents=True, exist_ok=True)
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
bpy.ops.import_scene.fbx(filepath=str(WORK/'MannySource.fbx'))
rig = next(o for o in bpy.context.scene.objects if o.type == 'ARMATURE')
reference = next(o for o in bpy.context.scene.objects if o.type == 'MESH')
reference.name = 'MannyReference'
# Remove FBX wrapper transforms before converting world coordinates to metres.
for obj in [rig,reference]:
 world=obj.matrix_world.copy();obj.parent=None;obj.matrix_world=world
# Apply FBX centimetres so all fitting is performed in metres.
bpy.ops.object.select_all(action='DESELECT')
rig.select_set(True); reference.select_set(True); bpy.context.view_layer.objects.active=rig
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
bpy.ops.import_scene.fbx(filepath=str(SOURCE/'characters'/NAME/(NAME+'.fbx')))
mesh = next(o for o in bpy.context.selected_objects if o.type == 'MESH')
mesh.name='SK_'+NAME.title()
world=mesh.matrix_world.copy();mesh.parent=None;mesh.matrix_world=world
bpy.context.view_layer.objects.active=mesh
mesh.scale *= 1.8 / mesh.dimensions.z
bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
coords=[mesh.matrix_world@v.co for v in mesh.data.vertices]
minz=min(v.z for v in coords); mesh.location.z-=minz
bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
# Initial actual mesh bounds and cross sections are saved for fitting review.
sections={}
for z in [.12,.5,.9,1.1,1.3,1.45,1.6,1.72]:
 points=[v.co for v in mesh.data.vertices if abs(v.co.z-z)<.025]
 sections[str(z)]={'x':[min(v.x for v in points),max(v.x for v in points)],'y':[min(v.y for v in points),max(v.y for v in points)]} if points else {}
(OUT/'mesh-inspection.json').write_text(json.dumps({'name':NAME,'height':mesh.dimensions.z,'vertices':len(mesh.data.vertices),'triangles':len(mesh.data.polygons),'sections':sections},indent=2))
for o in bpy.context.scene.objects:
 if o.type=='MESH' and o!=mesh:o.hide_render=True
# Fit joint origins while preserving Manny local axes. Each robot owns a skeleton.
# The rest-pose translation changes are retargeted in Unreal; no animation drives AI.
old={b.name:b.head_local.copy() for b in rig.data.bones}
new={n:v.copy() for n,v in old.items()}
profiles={
 'cap':dict(shoulder=(.218,.015,1.47),elbow=(.35,.005,1.20),wrist=(.462,-.012,.982),hip=(.113,-.018,.94),knee=(.184,-.018,.515),ankle=(.245,.015,.105)),
 'crimson':dict(shoulder=(.212,.015,1.47),elbow=(.34,.005,1.20),wrist=(.453,-.012,.982),hip=(.105,-.018,.94),knee=(.17,-.018,.515),ankle=(.225,.015,.105)),
 'titan':dict(shoulder=(.24,.015,1.47),elbow=(.37,.005,1.20),wrist=(.47,-.012,.982),hip=(.13,-.018,.94),knee=(.19,-.018,.515),ankle=(.25,.015,.105)),
 'vision':dict(shoulder=(.205,.015,1.47),elbow=(.335,.005,1.20),wrist=(.45,-.012,.982),hip=(.105,-.018,.94),knee=(.17,-.018,.515),ankle=(.225,.015,.105))}
profile=profiles[NAME]
new['pelvis']=Vector((0,-.02,.96))
new['neck_01']=Vector((0,0,1.55));new['neck_02']=Vector((0,0,1.59));new['head']=Vector((0,0,1.64))
for side,sign in [('l',1),('r',-1)]:
 for bn,key in [('upperarm','shoulder'),('lowerarm','elbow'),('hand','wrist'),('thigh','hip'),('calf','knee'),('foot','ankle')]:
  x,y,z=profile[key];new[bn+'_'+side]=Vector((sign*x,y,z))
 new['ball_'+side]=new['foot_'+side]+Vector((sign*.01,-.13,-.085))
 for n in old:
  if n.endswith('_'+side) and any(n.startswith(f) for f in ['thumb','index','middle','ring','pinky']):
   new[n]=new['hand_'+side]+(old[n]-old['hand_'+side])*.92
 for bone,nextbone in [('upperarm','lowerarm'),('lowerarm','hand'),('thigh','calf'),('calf','foot')]:
  a,b=old[bone+'_'+side],old[nextbone+'_'+side];delta=b-a
  for n in old:
   if n.startswith(bone+'_twist') and n.endswith('_'+side):
    t=max(0,min(1,(old[n]-a).dot(delta)/delta.length_squared))
    new[n]=new[bone+'_'+side].lerp(new[nextbone+'_'+side],t)+(old[n]-a-delta*t)
 for ik,bn in [('ik_hand','hand'),('ik_foot','foot')]:
  if ik+'_'+side in new:new[ik+'_'+side]=new[bn+'_'+side].copy()
if 'ik_hand_gun' in new:new['ik_hand_gun']=new['hand_r'].copy()
# Warp the known-good anatomical donor before interpolating its skin weights.
for v in reference.data.vertices:
 delta=Vector((0,0,0))
 for g in v.groups:
  n=reference.vertex_groups[g.group].name
  if n in old:delta+=(new[n]-old[n])*g.weight
 v.co+=delta
bpy.context.view_layer.objects.active=rig
bpy.ops.object.mode_set(mode='EDIT')
for b in rig.data.edit_bones:
 delta=new[b.name]-old[b.name];b.head+=delta;b.tail+=delta
root=rig.data.edit_bones.new('root');root.head=(0,0,0);root.tail=(0,.1,0)
for b in rig.data.edit_bones:
 if b!=root and not b.parent:b.parent=root
bpy.ops.object.mode_set(mode='OBJECT');rig.name='Armature'
# Transfer weights by nearest surface, not nearest vertex, to avoid seams.
bpy.context.view_layer.objects.active=mesh
for vg in reference.vertex_groups:mesh.vertex_groups.new(name=vg.name)
transfer=mesh.modifiers.new('Anatomical weight transfer','DATA_TRANSFER')
transfer.object=reference;transfer.use_vert_data=True;transfer.data_types_verts={'VGROUP_WEIGHTS'};transfer.vert_mapping='POLYINTERP_NEAREST'
bpy.ops.object.modifier_apply(modifier=transfer.name)
for n in new:
 if n not in mesh.vertex_groups:mesh.vertex_groups.new(name=n)
# Reject nearest-surface transfers across limbs (hands can otherwise inherit thigh
# weights in this A-pose). Preserve within-limb blends and rigid plate interiors.
# Surface distance separates hands from nearby thighs without a hard spatial cut.
# The largest connected shell carries the distances; small detached details borrow
# the nearest shell vertex. Smooth family affinities preserve shoulder transitions.
adj=[[] for _ in mesh.data.vertices]
parents=list(range(len(adj)))
def find(i):
 while parents[i]!=i:parents[i]=parents[parents[i]];i=parents[i]
 return i
for edge in mesh.data.edges:
 i,j=edge.vertices;cost=(mesh.data.vertices[i].co-mesh.data.vertices[j].co).length
 adj[i].append((j,cost));adj[j].append((i,cost));parents[find(j)]=find(i)
components={}
for i in range(len(adj)):components.setdefault(find(i),[]).append(i)
main=max(components.values(),key=len);tree=KDTree(len(main))
for i in main:tree.insert(mesh.data.vertices[i].co,i)
tree.balance()
seeds={'Torso':['pelvis','spine_02','spine_04','spine_05'],'Head':['head','neck_02']}
for side in ['l','r']:
 seeds['Arm_'+side]=['upperarm_'+side,'lowerarm_'+side,'hand_'+side]
 seeds['Leg_'+side]=['thigh_'+side,'calf_'+side,'foot_'+side,'ball_'+side]
distances={}
for family,bones in seeds.items():
 ds=[math.inf]*len(adj);queue=[]
 for n in bones:
  _,idx,_=tree.find(new[n]);ds[idx]=0;heapq.heappush(queue,(0,idx))
 while queue:
  d,i=heapq.heappop(queue)
  if d>ds[i]:continue
  for j,cost in adj[i]:
   nd=d+cost
   if nd<ds[j]:ds[j]=nd;heapq.heappush(queue,(nd,j))
 for i,d in enumerate(ds):
  if not math.isfinite(d):
   _,j,extra=tree.find(mesh.data.vertices[i].co);ds[i]=ds[j]+extra
 distances[family]=ds
families={}
for n in new:
 if n.startswith(('head','neck')):family='Head'
 elif n.startswith(('thigh','calf','foot','ball')):family='Leg_'+n[-1]
 elif n.startswith(('upperarm','lowerarm','hand','thumb','index','middle','ring','pinky')):family='Arm_'+n[-1]
 else:family='Torso'
 families[n]=family
def affinities(index):
 ds={k:v[index]for k,v in distances.items()};best=min(ds.values())
 return {k:max(0,1-(d-best)/.22)**2 for k,d in ds.items()}
corrections=0
for v in mesh.data.vertices:
 affinity=affinities(v.index);permitted={n for n in new if affinity[families[n]]>0 and not n.startswith(('root','ik_'))}
 weights=[(g.group,g.weight*affinity[families[mesh.vertex_groups[g.group].name]]) for g in v.groups if g.weight>1e-5 and mesh.vertex_groups[g.group].name in permitted]
 if sum(w for _,w in weights)<.8:corrections+=1
 if not weights:
  candidates=sorted(permitted,key=lambda n:(new[n]-v.co).length)[:2]
  weights=[(mesh.vertex_groups[n].index,1/max(.015,(new[n]-v.co).length)**4) for n in candidates]
 weights=sorted(weights,key=lambda x:x[1],reverse=True)[:4]
 if not weights:raise RuntimeError(f'Unweighted vertex {v.index}')
 power=1.25 if any(abs(v.co.z-z)<.07 for z in [.515,.98,1.2,1.47]) else 2.5
 total=sum(w**power for _,w in weights)
 for idx in [g.group for g in v.groups]:mesh.vertex_groups[idx].remove([v.index])
 for i,w in weights:mesh.vertex_groups[i].add([v.index],w**power/total,'REPLACE')
arm=mesh.modifiers.new('Robot skeleton','ARMATURE');arm.object=rig;mesh.parent=rig
mesh.data.update();rig.show_in_front=True
(OUT/'rig-report.json').write_text(json.dumps({'model':NAME,'height_m':mesh.dimensions.z,'bone_count':len(rig.data.bones),'vertices':len(mesh.data.vertices),'unweighted':sum(not v.groups for v in mesh.data.vertices),'max_influences':max(len(v.groups) for v in mesh.data.vertices),'cross_region_corrections':corrections,'profile':profile},indent=2))
# Export only game geometry and rig. Cameras, donor and lights remain inspection-only.
bpy.ops.object.select_all(action='DESELECT');mesh.select_set(True);rig.select_set(True);bpy.context.view_layer.objects.active=rig
# Centimetre bone coordinates avoid a 100x root scale which retargeting would erase.
rig.data.transform(Matrix.Scale(100,4));mesh.data.transform(Matrix.Scale(100,4));bpy.context.scene.unit_settings.scale_length=.01
bpy.ops.export_scene.fbx(filepath=str(OUT/('SK_'+NAME.title()+'.fbx')),use_selection=True,object_types={'ARMATURE','MESH'},add_leaf_bones=False,bake_anim=False,axis_forward='-Y',axis_up='Z',apply_scale_options='FBX_SCALE_NONE',use_mesh_modifiers=True,mesh_smooth_type='FACE')

rig.data.transform(Matrix.Scale(.01,4));mesh.data.transform(Matrix.Scale(.01,4));bpy.context.scene.unit_settings.scale_length=1
# Render actual source mesh in a neutral front view, independently of promo art.
for mat in mesh.data.materials:
 mat.use_nodes=True
 nodes=mat.node_tree.nodes;nodes.clear();bs=nodes.new('ShaderNodeBsdfPrincipled');out=nodes.new('ShaderNodeOutputMaterial');mat.node_tree.links.new(bs.outputs['BSDF'],out.inputs['Surface'])
 for suffix,socket in [('basecolor','Base Color'),('roughness','Roughness'),('metallic','Metallic'),('normal','Normal')]:
  p=SOURCE/'characters'/NAME/'textures'/f'{NAME}_{suffix}.png'
  tex=nodes.new('ShaderNodeTexImage');tex.image=bpy.data.images.load(str(p),check_existing=True)
  if suffix!='basecolor':tex.image.colorspace_settings.name='Non-Color'
  if suffix=='normal':
   normal=nodes.new('ShaderNodeNormalMap');mat.node_tree.links.new(tex.outputs['Color'],normal.inputs['Color']);mat.node_tree.links.new(normal.outputs['Normal'],bs.inputs[socket])
  else:mat.node_tree.links.new(tex.outputs['Color'],bs.inputs[socket])
def point(obj,target):obj.rotation_euler=(Vector(target)-obj.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.object.camera_add(location=(0,-4,1));cam=bpy.context.object;point(cam,(0,0,.9));cam.data.type='ORTHO';cam.data.ortho_scale=2.1;bpy.context.scene.camera=cam
for xyz,power,size in [((2,-3,4),650,4),((-3,-1,2),500,3),((0,2,3),800,3)]:
 bpy.ops.object.light_add(type='AREA',location=xyz);light=bpy.context.object;light.data.energy=power;light.data.shape='DISK';light.data.size=size;point(light,(0,0,1))
scene=bpy.context.scene;scene.render.engine='CYCLES';scene.cycles.samples=16;scene.render.resolution_x=600;scene.render.resolution_y=700;scene.render.resolution_percentage=100
scene.world.color=(.12,.12,.12);scene.render.image_settings.file_format='PNG';scene.render.filepath=str(OUT/'source-front.png')
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'inspection.blend'))
bpy.ops.render.render(write_still=True)
print('ROBOT_SOURCE_READY',str(OUT))
