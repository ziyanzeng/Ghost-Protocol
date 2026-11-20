"""Add Lyra enemy specializations without replacing the original role Blueprints.

Existing AI, damage/death, shield and weapon-pose graphs are retained. Alpha
children change presentation defaults; the director gains editable role-class
references so historical maps continue using their existing enemies.
"""
import json
from pathlib import Path
import sys
import unreal
ROOT=Path(unreal.Paths.project_dir()).resolve();sys.path.insert(0,str(ROOT/'Tools/GroupB'))
from graph import Graph, Pin, run, cls, param, signature, ACT, CHAR, SYS, GAME, MATH, ARRAY
E='/Game/GroupB/Enemies/BP_EnemyBase';D='/Game/GroupB/Waves/BP_WaveDirector'
PATH='/Game/GroupB/Enemies/Alpha'
SKEL='/Script/Engine.SkeletalMeshComponent';SCENE='/Script/Engine.SceneComponent'
PRIM='/Script/Engine.PrimitiveComponent';BOX='/Script/Engine.BoxComponent'
ANIM='/Script/Engine.AnimInstance';VECTOR='/Script/CoreUObject.Vector'
MESH='/Game/Characters/Heroes/Mannequin/Meshes/SKM_Manny'
ABP=PATH+'/ABP_LyraEnemy';BLEND=PATH+'/BS_LyraLocomotion'
DIRECTOR='/Game/GroupB/Waves/BP_AlphaWaveDirector'
ROLES=[('Basic','Basic',100,(.025,.24,1)),('Fast','Fast',70,(.04,.8,.12)),
       ('Tank','Tank',300,(1,.68,.025)),('Sniper','Shooter',80,(.95,.025,.035))]


def save(asset):
    path=asset if isinstance(asset,str) else asset.get_path_name().split('.')[0]
    disk=ROOT/'Content'/(path.removeprefix('/Game/')+'.uasset')
    if disk.exists():disk.chmod(disk.stat().st_mode|0o200)
    assert unreal.EditorAssetLibrary.save_asset(path,only_if_is_dirty=False),path


def variable(bp,name,typ='float',default='0',subtype='',container=''):
    run('var',bp,name=name,type=typ,default=str(default),subtype=subtype,container=container,category='Alpha | Enemy Presentation')


def source_graph(asset,name):
    return next(g for g in run('inspect',asset)['graphs'] if g['name']==name)


def main():
    original_enemy=run('inspect',E);original_director=run('inspect',D)
    assert 'ConfigureLyraPresentation' not in [g['name'] for g in original_enemy['graphs']], 'Already migrated; preserve subsequent manual edits.'
    mesh=unreal.load_asset(MESH);assert mesh,'Import the stock Lyra mesh set first.'
    source_skeleton=unreal.load_asset('/Game/Characters/Mannequins/Meshes/SK_Mannequin')
    lyra_skeleton=mesh.get_editor_property('skeleton')
    source_skeleton.add_compatible_skeleton(lyra_skeleton)
    lyra_skeleton.add_compatible_skeleton(source_skeleton)
    save(source_skeleton);save(lyra_skeleton)
    tools=unreal.AssetToolsHelpers.get_asset_tools();materials=[]
    for role,_,_,color in ROLES:
        name='M_Lyra'+role;assert not unreal.load_asset(PATH+'/'+name)
        material=tools.create_asset(name,PATH,unreal.Material,unreal.MaterialFactoryNew())
        material.set_editor_property('used_with_skeletal_mesh',True)
        material.set_editor_property('used_with_nanite',True)
        rgb=unreal.MaterialEditingLibrary.create_material_expression(material,unreal.MaterialExpressionConstant3Vector,-300,0)
        rgb.constant=unreal.LinearColor(*color,1)
        rough=unreal.MaterialEditingLibrary.create_material_expression(material,unreal.MaterialExpressionConstant,-300,180);rough.r=.38
        unreal.MaterialEditingLibrary.connect_material_property(rgb,'',unreal.MaterialProperty.MP_BASE_COLOR)
        unreal.MaterialEditingLibrary.connect_material_property(rough,'',unreal.MaterialProperty.MP_ROUGHNESS)
        unreal.MaterialEditingLibrary.recompile_material(material);save(material);materials.append(material)
    slots=mesh.get_editor_property('materials')
    for index,slot in enumerate(slots):slot.material_interface=materials[0];slots[index]=slot
    mesh.set_editor_property('materials',slots)
    run('robot_sockets',MESH,sockets=[dict(name=name,bone=bone,props={'RelativeLocation':'(X=0,Y=0,Z=0)'}) for name,bone in [('WeaponSocket','hand_r'),('KnifeSocket','hand_r'),('ShieldSocket','hand_l')]])
    save(mesh)

    factory=unreal.AnimBlueprintFactory();factory.set_editor_property('target_skeleton',source_skeleton)
    factory.set_editor_property('preview_skeletal_mesh',mesh);factory.set_editor_property('parent_class',unreal.AnimInstance)
    assert tools.create_asset('ABP_LyraEnemy',PATH,unreal.AnimBlueprint,factory)
    run('blendspace',BLEND,skeleton=source_skeleton.get_path_name(),samples=[dict(animation='/Game/Characters/Mannequins/Anims/Rifle/'+a,speed=s) for a,s in [('MF_Rifle_Idle_ADS',0),('Walk/MF_Rifle_Walk_Fwd',150),('Jog/MF_Rifle_Jog_Fwd',450)]])
    for name,typ,value in [('GroundSpeed','float',0),('Crouching','bool','false'),('ShieldWeight','float',0),('AimPitch','float',0)]:variable(ABP,name,typ,value)
    g=Graph(ABP);g.event('BlueprintUpdateAnimation',ANIM);pawn=g.pure(ANIM,'TryGetPawnOwner')
    def update():
        enemy=g.cast(pawn,cls(E))
        g.set('GroundSpeed',g.pure(MATH,'VSizeXY',A=g.pure(ACT,'GetVelocity',self=enemy)))
        g.set('Crouching',g.get('RobotCrouched',enemy,cls(E)))
        g.set('ShieldWeight',g.pure(MATH,'SelectFloat',A=1,B=0,bPickA=g.get('RobotShielding',enemy,cls(E))))
        g.set('AimPitch',g.get('RobotAimPitch',enemy,cls(E)))
    g.if_(g.valid(pawn),update)
    g.event('BlueprintPostEvaluateAnimation',ANIM);pawn=g.pure(ANIM,'TryGetPawnOwner')
    g.if_(g.valid(pawn),lambda:g.call('RobotUpdateHitZones',g.cast(pawn,cls(E)),cls(E)));g.build()
    g=Graph(ABP,'AnimGraph');g.tail=[]
    def anim(kind,asset='',props=None,expose=()):
        return g.node('anim',**{'class':'/Script/AnimGraph.AnimGraphNode_'+kind},**({'asset':asset} if asset else {}),**({'props':props} if props else {}),expose=list(expose))
    move=anim('BlendSpacePlayer',BLEND,expose=['X']);g.bind(move,{'X':g.get('GroundSpeed')})
    crouch=anim('SequencePlayer','/Game/GroupB/Robots/SourcePoses/CoverRifle')
    selection=anim('BlendListByBool',props={'Node':'(BlendPose=((),()),BlendTime=(0.18,0.18))'})
    g.bind(selection,{'bActiveValue':g.get('Crouching'),'BlendPose_0':crouch.out('Pose'),'BlendPose_1':move.out('Pose')})
    shield=anim('SequencePlayer','/Game/GroupB/Robots/SourcePoses/ShieldUpper')
    layer=anim('LayeredBoneBlend',props={'Node':'(BlendPoses=(()),BlendWeights=(0.0),LayerSetup=((BranchFilters=((BoneName=spine_01,BlendDepth=1)))),bMeshSpaceRotationBlend=True)'})
    g.bind(layer,{'BasePose':selection.out('Pose'),'BlendPoses_0':shield.out('Pose'),'BlendWeights_0':g.get('ShieldWeight')})
    slot=anim('Slot',props={'Node':'(SlotName=DefaultSlot)'});g.bind(slot,{'Source':layer.out('Pose')})
    to_component=anim('LocalToComponentSpace');g.bind(to_component,{'LocalPose':slot.out('Pose')})
    aim=anim('ModifyBone',props={'Node':'(BoneToModify=(BoneName=spine_04),RotationMode=BMM_Additive,RotationSpace=BCS_ComponentSpace)'},expose=['Rotation'])
    g.bind(aim,{'ComponentPose':to_component.out('ComponentPose'),'Rotation':g.pure(MATH,'MakeRotator',Roll=g.get('AimPitch'))})
    local=anim('ComponentToLocalSpace');g.bind(local,{'ComponentPose':aim.out('Pose')})
    output=anim('Root');g.bind(output,{'Result':local.out('Pose')});g.build()

    variable(E,'LyraPresentation','bool','false')
    variable(E,'LyraBoundsMin','struct','(X=0,Y=0,Z=0)',VECTOR)
    variable(E,'LyraBoundsMax','struct','(X=0,Y=0,Z=0)',VECTOR)
    for name,bones in [('LyraHeadBones','(neck_02,head)'),('LyraBodyBones','(pelvis,spine_01,neck_01,upperarm_l,upperarm_r)'),('LyraLegBones','(thigh_l,thigh_r,calf_l,calf_r,foot_l,foot_r)')]:variable(E,name,'name',bones,container='array')
    signature(E,'ConfigureLyraPresentation');signature(E,'UpdateLyraHitBoxes')
    signature(E,'UpdateLyraHitRegion',[param('Region','object',BOX),param('Bones','name',container='array'),param('Padding','struct',VECTOR)])
    g=Graph(E,'UpdateLyraHitRegion');skeletal=g.get('Mesh',owner=CHAR)
    def calculate():
        first=g.pure(ARRAY,'Array_Get',TargetArray=g.inp('Bones'),Index=0).out('Item')
        point=g.pure(SCENE,'GetSocketLocation',self=skeletal,InSocketName=first)
        g.set('LyraBoundsMin',point);g.set('LyraBoundsMax',point)
        def accumulate(bone,index):
            position=g.pure(SCENE,'GetSocketLocation',self=skeletal,InSocketName=bone)
            g.set('LyraBoundsMin',g.op('Vector_ComponentMin',g.get('LyraBoundsMin'),position))
            g.set('LyraBoundsMax',g.op('Vector_ComponentMax',g.get('LyraBoundsMax'),position))
        g.each(g.inp('Bones'),accumulate)
        center=g.pure(MATH,'Multiply_VectorFloat',A=g.op('Add_VectorVector',g.get('LyraBoundsMin'),g.get('LyraBoundsMax')),B=.5)
        extent=g.op('Add_VectorVector',g.pure(MATH,'Multiply_VectorFloat',A=g.op('Subtract_VectorVector',g.get('LyraBoundsMax'),g.get('LyraBoundsMin')),B=.5),g.inp('Padding'))
        g.do(SCENE,'K2_SetWorldLocationAndRotation',self=g.inp('Region'),NewLocation=center,NewRotation='(Pitch=0,Yaw=0,Roll=0)',bSweep=False,bTeleport=True)
        g.do(BOX,'SetBoxExtent',self=g.inp('Region'),InBoxExtent=extent,bUpdateOverlaps=False)
    count=g.pure(ARRAY,'Array_Length',TargetArray=g.inp('Bones'))
    g.if_(g.op('Greater_IntInt',count,0),calculate)
    g.node('comment',text='One query box encloses the configured bones in world space. The visible wireframe is this same collision component, not a separately drawn approximation.',x=-400,y=-420,w=2400,h=140);g.build()
    g=Graph(E,'UpdateLyraHitBoxes')
    for region,bones,padding in [('HeadHit','LyraHeadBones','(X=11,Y=11,Z=10)'),('TorsoHit','LyraBodyBones','(X=10,Y=10,Z=6)'),('LegsHit','LyraLegBones','(X=9,Y=9,Z=5)')]:
        g.call('UpdateLyraHitRegion',Region=g.get(region),Bones=g.get(bones),Padding=padding)
    g.build()
    g=Graph(E,'ConfigureLyraPresentation')
    def configure():
        for index in range(len(slots)):g.do(PRIM,'SetMaterial',self=g.get('Mesh',owner=CHAR),ElementIndex=index,Material=g.get('RobotMaterial'))
        for name in ['PelvisHit','LegRHit','CalfLHit','CalfRHit','UpperArmLHit','UpperArmRHit','ForearmLHit','ForearmRHit']:
            g.do(PRIM,'SetCollisionEnabled',self=g.get(name),NewType='NoCollision')
        for name in ['HeadHit','TorsoHit','LegsHit']:
            region=g.get(name);g.set('ShapeColor','(R=4,G=4,B=4,A=255)',region,'/Script/Engine.ShapeComponent')
            g.do('/Script/Engine.ShapeComponent','SetLineThickness',self=region,Thickness=1)
            g.do(SCENE,'SetVisibility',self=region,bNewVisibility=True,bPropagateToChildren=False)
            g.do(SCENE,'SetHiddenInGame',self=region,NewHidden=False,bPropagateToChildren=False)
        g.call('UpdateLyraHitBoxes')
    g.if_(g.get('LyraPresentation'),configure);g.build()

    # Insert one configuration call before the existing final hit-zone update.
    graph=source_graph(E,'RobotInitialize')
    target=next(n for n in graph['nodes'] if n.get('function')=='RobotUpdateHitZones')
    inputs=[e for e in target['edges'] if e['direction']=='in' and e['pin']=='execute']
    assert len(inputs)==1
    link=inputs[0]
    run('graph',E,graph='RobotInitialize',clear=False,nodes=[dict(id='Configure Alpha Lyra specialization',kind='call',function='ConfigureLyraPresentation',x=200,y=1350)],links=[[link['node'],link['other_pin'],'Configure Alpha Lyra specialization','execute'],['Configure Alpha Lyra specialization','then',target['id'],'execute']])
    # Skip only the old per-limb box transforms for Lyra, then resume the source
    # gun/shield pose logic. Every original node and legacy path remains.
    graph=source_graph(E,'RobotUpdateHitZones');nodes={n['id']:n for n in graph['nodes']}
    entry=next(n for n in graph['nodes'] if n['node_class']=='K2Node_FunctionEntry')
    ready=nodes[next(e['node'] for e in entry['edges'] if e['direction']=='out')]
    original_first=next(e for e in ready['edges'] if e['direction']=='out' and e['pin']=='then')
    gun_rotation=next(n for n in graph['nodes'] if n.get('function')=='K2_SetWorldRotation')
    run('graph',E,graph='RobotUpdateHitZones',clear=False,nodes=[
        dict(id='Use Alpha three-region boxes',kind='get',name='LyraPresentation',x=-1500,y=200),
        dict(id='Lyra or legacy hit regions',kind='branch',x=-1100,y=100),
        dict(id='Update the three visible Lyra hit boxes',kind='call',function='UpdateLyraHitBoxes',x=-700,y=-150),
    ],links=[[ready['id'],'then','Lyra or legacy hit regions','execute'],['Use Alpha three-region boxes','LyraPresentation','Lyra or legacy hit regions','Condition'],['Lyra or legacy hit regions','then','Update the three visible Lyra hit boxes','execute'],['Lyra or legacy hit regions','else',original_first['node'],original_first['other_pin']],['Update the three visible Lyra hit boxes','then',gun_rotation['id'],'execute']])
    for graph in run('inspect',E)['graphs']:
        if graph['name']!='TacticalUpdateAttack':continue
        for n in graph['nodes']:
            if n.get('function')!='DrawDebugLine':continue
            thickness=next(p['default'] for p in n['pins'] if p['name']=='Thickness')
            run('graph',E,graph=graph['name'],clear=False,nodes=[
                dict(id='Thin Alpha sniper aiming line',kind='call',**{'class':MATH},function='SelectFloat',x=n['x']-600,y=n['y']+200,defaults={'A':'0.5','B':thickness}),
                dict(id='Lyra line style',kind='get',name='LyraPresentation',x=n['x']-900,y=n['y']+200),
            ],links=[['Lyra line style','LyraPresentation','Thin Alpha sniper aiming line','bPickA'],['Thin Alpha sniper aiming line','ReturnValue',n['id'],'Thickness']])

    run('create',DIRECTOR,parent=cls(D))
    for (role,source,hp,_),material in zip(ROLES,materials):
        child=PATH+'/BP_AlphaEnemy'+role
        run('create',child,parent=cls('/Game/GroupB/Enemies/BP_Enemy'+source))
        run('defaults',child,props={'LyraPresentation':'True','RobotMesh':MESH,'RobotAnimClass':cls(ABP),'RobotMaterial':material.get_path_name(),'BaseHealth':str(hp),'RobotFireClip':'/Game/Characters/Mannequins/Anims/Rifle/MM_Rifle_Fire','RobotHurtClip':'/Game/Characters/Mannequins/Anims/Rifle/HitReact/MM_HitReact_Front_Lgt_01','RobotDeathClip':'/Game/Characters/Mannequins/Anims/Death/MM_Death_Front_01','RobotKnifeClip':'/Game/GroupB/Robots/SourcePoses/KnifeStrike'})
        variable(D,role+'EnemyClass','class',cls('/Game/GroupB/Enemies/BP_Enemy'+source),cls(E))
        graph=source_graph(D,'SpawnKind')
        spawn=next(n for n in graph['nodes'] if n.get('object_Class')==cls('/Game/GroupB/Enemies/BP_Enemy'+source))
        ident=role+' class configuration'
        run('graph',D,graph='SpawnKind',clear=False,nodes=[dict(id=ident,kind='get',name=role+'EnemyClass',x=spawn['x']-400,y=spawn['y']+200)],links=[[ident,role+'EnemyClass',spawn['id'],'Class']])
        run('defaults',DIRECTOR,props={role+'EnemyClass':cls(child)})
        save(child)
    run('defaults',DIRECTOR,props={'AutoStart':'False','MaxAlive':'40'})
    for before,asset in [(original_enemy,E),(original_director,D)]:
        after=run('inspect',asset)
        for old in before['graphs']:
            current=next(g for g in after['graphs'] if g['name']==old['name'])
            assert {n['id'] for n in old['nodes']}.issubset({n['id'] for n in current['nodes']}),(asset,old['name'])
    for asset in [E,D,ABP,BLEND,DIRECTOR]:save(asset)
    (ROOT/'Saved/Alpha/lyra-presentation-authoring.json').write_text(json.dumps(dict(original_enemy_and_director_nodes_retained=True,role_children=[PATH+'/BP_AlphaEnemy'+r[0] for r in ROLES],stock_mesh=MESH,visible_regions=['HeadHit','TorsoHit','LegsHit'],runtime_acceptance='pending'),indent=2))


main()
