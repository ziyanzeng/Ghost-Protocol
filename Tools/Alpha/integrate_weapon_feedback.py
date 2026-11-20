"""Adapt approved Fab muzzle and SoundLab1 audio to team component weapons.

No weapon actor, ammunition logic, damage logic or inventory is imported.
Reload cue phases follow the existing component's normalized reload clock,
including upgraded reload speeds and holstered reload completion.
"""
import json,sys
from pathlib import Path
import unreal as u
ROOT=Path(u.Paths.project_dir()).resolve();sys.path.insert(0,str(ROOT/'Tools/GroupB'))
from graph import Graph,Pin,run,cls,signature,ACT,PAWN,GAME,MATH
W='/Game/_Project/Props/Weapons/BP_WeaponMaster'
P='/Game/Variant_Shooter/Blueprints/BP_ShooterCharacter'
COMP='/Script/Engine.ActorComponent';SC='/Script/Engine.SceneComponent';VOICE='/Script/Engine.AudioComponent'
FLASH='/Game/RelayNine/Armory/Effects/BP_ShotFlash';FX='/Game/COMBAT_EQS_AI/Effects/P_Muzzle_Large'
before=run('inspect',W)
assert 'PlayAlphaShotFeedback' not in [g['name'] for g in before['graphs']], 'Already migrated.'
u.AssetRegistryHelpers.get_asset_registry().scan_paths_synchronous(['/Game/FreeWeaponSFX','/Game/COMBAT_EQS_AI/Effects','/Game/RelayNine/Armory/Effects'],True)
for name,typ,value,subtype in [('AlphaReloadAudio','object','None',VOICE),('AlphaReloadAudioStep','int',0,''),('AlphaReloadWasEmpty','bool','false',''),('AlphaShotFeedbackCount','int',0,''),('AlphaReloadCueCount','int',0,''),('AlphaLastReloadCue','string','','')]:
    run('var',W,name=name,type=typ,default=str(value),subtype=subtype,category='Alpha | Weapon Feedback')
for fn in ['PlayAlphaShotFeedback','StartAlphaReloadAudio','StopAlphaReloadAudio','PulseAlphaReloadAudio']:signature(W,fn)
def both(g,a,b):return g.op('BooleanAND',a,b)
def eq(g,a,b):return g.op('EqualEqual_IntInt',a,b)
def player(g):return g.cast(g.pure(COMP,'GetOwner'),cls(P))
def allowed(g,p):
    state=both(g,g.get('AlphaViewShown'),g.op('EqualEqual_ObjectObject',g.get('Active Weapon Component',p,cls(P)),g.self))
    live=both(g,g.get('AlphaRunActive',p,cls(P)),g.op('Greater_DoubleDouble',g.get('Current HP',p,cls(P)),0))
    return both(g,both(g,state,live),g.pure(PAWN,'IsLocallyControlled',self=p))
def cue(rifle,section,name):
    folder,prefix=('AssaultRifle','ar') if rifle else ('Handgun','hgn')
    asset=u.load_asset(f'/Game/FreeWeaponSFX/Cue/{folder}/{section}/sfx_wpn_{prefix}_{name}_Cue')
    assert asset,name
    return asset.get_path_name()
def reload_cue(g,rifle,name):
    g.call('StopAlphaReloadAudio')
    sound=cue(rifle,'Reload','reload_'+name)
    audio=g.do(GAME,'CreateSound2D',Sound=sound,VolumeMultiplier=.59,bAutoDestroy=True,bPersistAcrossLevelTransition=False)
    g.set('AlphaReloadAudio',audio)
    def play():
        g.do(VOICE,'SetUISound',self=g.get('AlphaReloadAudio'),bInUISound=False)
        g.do(VOICE,'Play',self=g.get('AlphaReloadAudio'))
    g.if_(g.valid(g.get('AlphaReloadAudio')),play)
    g.set('AlphaLastReloadCue',sound)
    g.set('AlphaReloadCueCount',g.op('Add_IntInt',g.get('AlphaReloadCueCount'),1))

g=Graph(W,'StopAlphaReloadAudio')
g.if_(g.valid(g.get('AlphaReloadAudio')),lambda:g.do(VOICE,'Stop',self=g.get('AlphaReloadAudio')))
g.set('AlphaReloadAudio','None');g.build()

g=Graph(W,'PlayAlphaShotFeedback');p=player(g)
def present():
    def profile(rifle):
        def sound(index):g.do(GAME,'PlaySound2D',Sound=cue(rifle,'Gunshots',f'gunshot_{index:02d}'),VolumeMultiplier=.79 if rifle else .88,bIsUISound=False)
        choice=g.op('Percent_IntInt',g.get('Shots Fired'),3)
        g.if_(eq(g,choice,1),lambda:sound(1),lambda:g.if_(eq(g,choice,2),lambda:sound(2),lambda:sound(3)))
        location=g.pure(SC,'GetSocketLocation',self=g.self,InSocketName='Muzzle')
        camera=g.get('FirstPersonCamera',p,cls(P));rotation=g.pure(SC,'K2_GetComponentRotation',self=camera)
        scale=1 if rifle else .67
        transform=g.pure(MATH,'MakeTransform',Location=location,Rotation=rotation,Scale=f'(X={scale},Y={scale},Z={scale})')
        flash=g.exec(g.bind(g.node('spawn'),{'Class':cls(FLASH),'SpawnTransform':transform,'CollisionHandlingOverride':'AlwaysSpawn','Owner':p}))
        g.if_(g.valid(flash),lambda:g.do(ACT,'K2_AttachToComponent',self=flash,Parent=g.self,SocketName='Muzzle',LocationRule='SnapToTarget',RotationRule='KeepWorld',ScaleRule='KeepWorld',bWeldSimulatedBodies=False))
        size=.34 if rifle else .23
        emitter=g.do(GAME,'SpawnEmitterAttached',EmitterTemplate=FX,AttachToComponent=g.self,AttachPointName='Muzzle',Scale=f'(X={size},Y={size},Z={size})',bAutoDestroy=True)
        g.if_(g.valid(emitter),lambda:g.do('/Script/Engine.PrimitiveComponent','SetFirstPersonPrimitiveType',self=emitter,Value='FirstPerson'))
    g.if_(g.get('AlphaRiflePresentation'),lambda:profile(True),lambda:profile(False))
    g.set('AlphaShotFeedbackCount',g.op('Add_IntInt',g.get('AlphaShotFeedbackCount'),1))
g.if_(allowed(g,p),present)
g.node('comment',text='Accepted shots only. Source muzzle actor, particle system and six SoundLab1 variants; same tested pistol/rifle scales and levels. Presentation has no damage, ammo or inventory authority.',x=-400,y=-440,w=2300,h=150);g.build()

g=Graph(W,'StartAlphaReloadAudio');p=player(g)
g.call('StopAlphaReloadAudio');g.set('AlphaReloadAudioStep',0)
g.set('AlphaReloadWasEmpty',g.op('LessEqual_IntInt',g.get('Magazine Ammo'),0))
empty_pistol=both(g,g.get('AlphaReloadWasEmpty'),g.pure(MATH,'Not_PreBool',A=g.get('AlphaRiflePresentation')))
g.if_(both(g,allowed(g,p),empty_pistol),lambda:reload_cue(g,False,'01_slideLock'));g.build()

g=Graph(W,'PulseAlphaReloadAudio');p=player(g)
def progress():
    remaining=g.op('Subtract_DoubleDouble',g.get('AlphaReloadEndsAt'),g.now())
    pct=g.op('Subtract_DoubleDouble',1,g.pure(MATH,'SafeDivide',A=remaining,B=g.get('AlphaReloadDuration')))
    phases=[(.16,'02_magOut','01_magOut'),(.38,'03_magDraw','02_magDraw'),(.65,'04_magIn','03_magIn'),(.83,'05_charge','04_charge')]
    for step,(fraction,pistol,rifle) in enumerate(phases,1):
        due=both(g,g.op('GreaterEqual_DoubleDouble',pct,fraction),g.op('Less_IntInt',g.get('AlphaReloadAudioStep'),step))
        def emit(step=step,pistol=pistol,rifle=rifle):
            # Consume elapsed phases even while holstered, so re-equipping does
            # not replay earlier magazine sounds or affect ammunition transfer.
            g.set('AlphaReloadAudioStep',step)
            enabled=allowed(g,p)
            if step==4:enabled=both(g,enabled,g.get('AlphaReloadWasEmpty'))
            g.if_(enabled,lambda:g.if_(g.get('AlphaRiflePresentation'),lambda:reload_cue(g,True,rifle),lambda:reload_cue(g,False,pistol)))
        g.if_(due,emit)
g.if_(g.get('Reloading'),progress)
g.if_(g.pure(MATH,'Not_PreBool',A=allowed(g,p)),lambda:g.call('StopAlphaReloadAudio'));g.build()

def hook(fn,method,anchor_fn=''):
    d=next(x for x in run('inspect',W)['graphs'] if x['name']==fn)
    anchor=next(n for n in d['nodes'] if n.get('function')==anchor_fn) if anchor_fn else next(n for n in d['nodes'] if n['node_class']=='K2Node_FunctionEntry')
    edges=[e for e in anchor['edges'] if e['direction']=='out' and e['pin']=='then']
    g=Graph(W,fn);g.tail=[Pin(anchor['id'],'then')];g.call(method)
    g.links += [[p.node,p.name,e['node'],e['other_pin']] for p in g.tail for e in edges];g.build(clear=False)
hook('TryFire','PlayAlphaShotFeedback','PlayAlphaFirePresentation')
hook('StartAlphaReloadPresentation','StartAlphaReloadAudio','PlayAlphaReloadPresentation')
hook('UpdateAlphaPresentation','PulseAlphaReloadAudio','SyncAlphaWeaponPresentation')
for fn in ['StopAlphaPresentation','FinishAlphaReloadPresentation']:hook(fn,'StopAlphaReloadAudio')
events=next(x for x in run('inspect',W)['graphs'] if x['name']=='EventGraph')['nodes']
end=next((n for n in events if n.get('title')=='Event End Play'),None)
g=Graph(W)
if end:
    edges=[e for e in end['edges'] if e['direction']=='out' and e['pin']=='then']
    g.tail=[Pin(end['id'],'then')];g.call('StopAlphaReloadAudio')
    g.links += [[p.node,p.name,e['node'],e['other_pin']] for p in g.tail for e in edges]
else:g.event('ReceiveEndPlay',COMP);g.call('StopAlphaReloadAudio')
g.build(clear=False)
after=run('inspect',W)
for old in before['graphs']:
    new=next(g for g in after['graphs'] if g['name']==old['name'])
    assert {n['id'] for n in old['nodes']} <= {n['id'] for n in new['nodes']},old['name']
compiled=run('compile',W)
f=ROOT/'Content'/(W.removeprefix('/Game/')+'.uasset');f.chmod(f.stat().st_mode|0o200)
assert u.EditorAssetLibrary.save_asset(W,False)
(ROOT/'Saved/Alpha/weapon-feedback-authoring.json').write_text(json.dumps(dict(source_nodes_retained=True,normalized_reload_phases=[.16,.38,.65,.83],shot_volumes={'pistol':.88,'rifle':.79},reload_volume=.59,compilation=compiled,runtime_acceptance='pending'),indent=2))
