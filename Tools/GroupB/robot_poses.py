"""Create supplemental Manny poses locally; no external service or gameplay notifies.
Input: Unreal-exported Manny rifle/pistol idle FBX. Output: centimetre FBX clips.
The shipped rifle/pistol/movement/death clips remain the project's Epic assets.
"""
import bpy, math
from pathlib import Path
from mathutils import Vector,Matrix
ROOT=Path(__file__).resolve().parents[2];WORK=ROOT/'Saved/GroupB';OUT=WORK/'RobotRigged/Poses';OUT.mkdir(parents=True,exist_ok=True)
def source(name):
 bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
 bpy.ops.import_scene.fbx(filepath=str(WORK/f'Manny{name}Idle.fbx'))
 rig=next(o for o in bpy.context.scene.objects if o.type=='ARMATURE');rig.parent=None;rig.matrix_world=Matrix.Identity(4);rig.name='Armature'
 bpy.context.scene.frame_set(1);bpy.context.view_layer.update()
 basis={b.name:b.matrix_basis.copy() for b in rig.pose.bones}
 rig.animation_data_clear();bpy.context.view_layer.objects.active=rig
 bpy.ops.object.mode_set(mode='EDIT');root=rig.data.edit_bones.new('root');root.head=(0,0,0);root.tail=(0,10,0)
 for b in rig.data.edit_bones:
  if b!=root and not b.parent:b.parent=root
 bpy.ops.object.mode_set(mode='OBJECT')
 for n,m in basis.items():rig.pose.bones[n].matrix_basis=m
 bpy.context.view_layer.update();return rig

def aim_joint(rig,bone,child,destination):
 b=rig.pose.bones[bone];c=rig.pose.bones[child];p=b.matrix.translation.copy();v=c.matrix.translation-p
 q=v.rotation_difference(Vector(destination)-p);b.matrix=Matrix.Translation(p)@q.to_matrix().to_4x4()@Matrix.Translation(-p)@b.matrix
 bpy.context.view_layer.update()

def solve_limb(rig,upper,lower,end,destination,pole):
 a=rig.pose.bones[upper].matrix.translation.copy();b=rig.pose.bones[lower].matrix.translation.copy();c=rig.pose.bones[end].matrix.translation.copy()
 target=Vector(destination);axis=target-a;d=axis.length;axis.normalize();l1=(b-a).length;l2=(c-b).length;d=min(d,l1+l2-.01)
 along=(l1*l1-l2*l2+d*d)/(2*d);height=math.sqrt(max(0,l1*l1-along*along));side=Vector(pole);side-=axis*side.dot(axis);side.normalize();knee=a+axis*along+side*height
 aim_joint(rig,upper,lower,knee);aim_joint(rig,lower,end,target)

def key(rig,frame):
 for b in rig.pose.bones:
  b.rotation_mode='QUATERNION';b.keyframe_insert('location',frame=frame);b.keyframe_insert('rotation_quaternion',frame=frame);b.keyframe_insert('scale',frame=frame)

def export(rig,name,end):
 scene=bpy.context.scene;scene.frame_start=1;scene.frame_end=end;scene.render.fps=30;scene.unit_settings.scale_length=.01
 bpy.ops.object.select_all(action='DESELECT');rig.select_set(True);bpy.context.view_layer.objects.active=rig
 bpy.ops.export_scene.fbx(filepath=str(OUT/(name+'.fbx')),use_selection=True,object_types={'ARMATURE'},add_leaf_bones=False,bake_anim=True,bake_anim_use_all_actions=False,bake_anim_use_nla_strips=False,bake_anim_simplify_factor=0,axis_forward='-Y',axis_up='Z')

for name,lean in [('CrouchRifle',0),('CoverRifle',-10)]:
 rig=source('Rifle');feet={s:rig.pose.bones['foot_'+s].matrix.copy() for s in ['l','r']}
 b=rig.pose.bones['pelvis'];m=b.matrix.copy();m.translation+=Vector((0,5,-38));b.matrix=m;bpy.context.view_layer.update()
 for s in ['l','r']:
  solve_limb(rig,'thigh_'+s,'calf_'+s,'foot_'+s,feet[s].translation,(0,-1,0))
  foot=rig.pose.bones['foot_'+s];m=feet[s].copy();m.translation=foot.matrix.translation;foot.matrix=m
 if lean:
  b=rig.pose.bones['spine_03'];p=b.matrix.translation.copy();b.matrix=Matrix.Translation(p)@Matrix.Rotation(math.radians(lean),4,'Y')@Matrix.Translation(-p)@b.matrix
 key(rig,1);key(rig,31);export(rig,name,31)
rig=source('Pistol');solve_limb(rig,'upperarm_l','lowerarm_l','hand_l',(22,-38,137),(1,0,-1));key(rig,1);key(rig,31);export(rig,'ShieldUpper',31)
rig=source('Pistol');rest={b.name:b.matrix_basis.copy() for b in rig.pose.bones};key(rig,1)
solve_limb(rig,'upperarm_r','lowerarm_r','hand_r',(-22,-25,155),(-1,0,0));key(rig,9)
solve_limb(rig,'upperarm_r','lowerarm_r','hand_r',(-16,-59,121),(-1,0,-1));key(rig,16)
for n,m in rest.items():rig.pose.bones[n].matrix_basis=m
key(rig,31);export(rig,'KnifeStrike',31)
print('ROBOT_POSES_READY',OUT)
