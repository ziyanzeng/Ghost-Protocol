"""Add ammunition and firing to the team's BP_WeaponMaster component module.

One-time additive migration. Existing variables, models, sockets and graphs are
retained. Functions are ordinary editable Blueprints; no Python is used at run
 time. Inventory ownership remains in BP_ShooterCharacter._Weapons.
"""
import json
from pathlib import Path
import sys
import unreal
ROOT=Path(unreal.Paths.project_dir()).resolve()
sys.path.insert(0,str(ROOT/'Tools/GroupB'))
from graph import Graph, Pin, run, param, signature, cls, ACT, PAWN, SYS, GAME, MATH

MASTER='/Game/_Project/Props/Weapons/BP_WeaponMaster'
PLAYER='/Game/Variant_Shooter/Blueprints/BP_ShooterCharacter'
ENEMY='/Game/GroupB/Enemies/BP_EnemyBase'
SCENE='/Script/Engine.SceneComponent'
COMPONENT='/Script/Engine.ActorComponent'
PRIMITIVE='/Script/Engine.PrimitiveComponent'
FUNCTIONS=['StartFiring','StopFiring','TryFire','UpdateFiring','FireFromCamera',
           'BeginReload','CompleteReload','AddReserveAmmo','CycleFireMode']


def add_variable(name,typ,default,category='Alpha | Weapon',subtype=''):
    run('var',MASTER,name=name,type=typ,default=str(default),subtype=subtype,category=category)


def both(g,a,b): return g.op('BooleanAND',a,b)
def any_of(g,a,b): return g.op('BooleanOR',a,b)
def negate(g,a): return g.pure(MATH,'Not_PreBool',A=a)
def add_int(g,a,b): return g.op('Add_IntInt',a,b)
def sub_int(g,a,b): return g.op('Subtract_IntInt',a,b)
def greater(g,a,b): return g.op('Greater_DoubleDouble',a,b)
def less(g,a,b): return g.op('Less_DoubleDouble',a,b)
def equal(g,a,b): return g.op('EqualEqual_IntInt',a,b)


class WeaponFunction(Graph):
    """Keep each new responsibility in a named, commented function."""
    def __init__(self,name,description):
        super().__init__(MASTER,name)
        self.description=description
    def build(self):
        self.node('comment',text=self.description,x=-400,y=-420,w=2400,h=150)
        return super().build()


def build():
    before=run('inspect',MASTER)
    assert not set(FUNCTIONS).intersection({g['name'] for g in before['graphs']}), 'Functions already exist; preserve later manual edits.'
    for name,typ,value in [
        ('Magazine Ammo','int',18),('Reserve Ammo','int',180),('Magazine Capacity','int',18),
        ('Base Shot Interval','float',.24),('Base Reload Seconds','float',1.5),
        ('Damage Multiplier','float',1),('Fire Rate Multiplier','float',1),
        ('Reload Speed Multiplier','float',1),('Next Shot Time','float',0),
        ('Reloading','bool','false'),('Trigger Held','bool','false'),
        ('Fire Mode','int',0),('Burst Shots Remaining','int',0),
        ('Reload Transfer','int',0),('Shots Fired','int',0),
    ]:
        add_variable(name,typ,value)
    for name in FUNCTIONS:
        signature(MASTER,name,[param('Amount','int')] if name=='AddReserveAmmo' else [])
    # The existing Damage variable remains the editable weapon base value.
    g=WeaponFunction('AddReserveAmmo','Kill resupply enters reserve only. Magazine and reload progress are unchanged. There is no reserve capacity cap.')
    amount=g.pure(MATH,'Max',A=g.inp('Amount'),B=0)
    g.set('Reserve Ammo',add_int(g,g.get('Reserve Ammo'),amount));g.build()

    g=WeaponFunction('StopFiring','Release/holster clears held input and a pending burst. It does not refill or discard ammunition.')
    g.set('Trigger Held',False);g.set('Burst Shots Remaining',0);g.build()

    g=WeaponFunction('StartFiring','Modes: 0 = single, 1 = three-round burst, 2 = automatic. A fresh press starts one single shot or one finite burst.')
    def press():
        g.set('Trigger Held',True)
        g.if_(equal(g,g.get('Fire Mode'),1),lambda:g.set('Burst Shots Remaining',3))
        g.call('TryFire')
    g.if_(negate(g,g.get('Trigger Held')),press);g.build()

    g=WeaponFunction('UpdateFiring','Continue automatic fire while held, or finish the finite burst. TryFire owns cadence, ammunition and alive/equipped guards.')
    auto=both(g,equal(g,g.get('Fire Mode'),2),g.get('Trigger Held'))
    burst=greater(g,g.get('Burst Shots Remaining'),0)
    g.if_(any_of(g,auto,burst),lambda:g.call('TryFire'));g.build()

    g=WeaponFunction('CycleFireMode','Cycle single / burst / automatic. Cancels the previous trigger state; ammunition remains unchanged.')
    g.call('StopFiring')
    g.set('Fire Mode',g.op('Percent_IntInt',add_int(g,g.get('Fire Mode'),1),3));g.build()

    g=WeaponFunction('TryFire','Only the equipped component may shoot, while its owner is alive. Damage/rate multipliers are recomputed from run upgrades; cadence divides by the rate multiplier.')
    owner=g.cast(g.pure(COMPONENT,'GetOwner'),cls(PLAYER))
    equipped=g.op('EqualEqual_ObjectObject',g.get('Active Weapon Component',owner,cls(PLAYER)),g.self)
    eligible=both(g,equipped,both(g,greater(g,g.get('Current HP',owner,cls(PLAYER)),0),
                  both(g,negate(g,g.get('Reloading')),greater(g,g.get('Magazine Ammo'),0))))
    ready=g.op('GreaterEqual_DoubleDouble',g.now(),g.get('Next Shot Time'))
    def fire():
        g.set('Magazine Ammo',sub_int(g,g.get('Magazine Ammo'),1))
        interval=g.op('Divide_DoubleDouble',g.get('Base Shot Interval'),g.pure(MATH,'FMax',A=g.get('Fire Rate Multiplier'),B=.01))
        g.set('Next Shot Time',g.op('Add_DoubleDouble',g.now(),interval))
        g.set('Burst Shots Remaining',g.pure(MATH,'Max',A=sub_int(g,g.get('Burst Shots Remaining'),1),B=0))
        g.set('Shots Fired',add_int(g,g.get('Shots Fired'),1));g.call('FireFromCamera')
    g.if_(both(g,eligible,ready),fire);g.build()

    g=WeaponFunction('BeginReload','Start one timed reload when reserve exists and the magazine is not full. Reserve is debited at completion, so kills during reload count normally.')
    valid=both(g,negate(g,g.get('Reloading')),both(g,greater(g,g.get('Reserve Ammo'),0),less(g,g.get('Magazine Ammo'),g.get('Magazine Capacity'))))
    def begin_reload():
        g.call('StopFiring');g.set('Reloading',True)
        duration=g.op('Divide_DoubleDouble',g.get('Base Reload Seconds'),g.pure(MATH,'FMax',A=g.get('Reload Speed Multiplier'),B=.01))
        g.do(SYS,'K2_SetTimer',Object=g.self,FunctionName='CompleteReload',Time=duration,bLooping=False)
    g.if_(valid,begin_reload);g.build()

    g=WeaponFunction('CompleteReload','Compute the actual magazine deficit and reserve now, not at reload start. Transfer min(deficit, reserve); never create ammunition.')
    def finish_reload():
        deficit=g.pure(MATH,'Max',A=sub_int(g,g.get('Magazine Capacity'),g.get('Magazine Ammo')),B=0)
        g.set('Reload Transfer',g.pure(MATH,'Min',A=deficit,B=g.get('Reserve Ammo')))
        g.set('Magazine Ammo',add_int(g,g.get('Magazine Ammo'),g.get('Reload Transfer')))
        g.set('Reserve Ammo',sub_int(g,g.get('Reserve Ammo'),g.get('Reload Transfer')))
        g.set('Reloading',False)
    g.if_(g.get('Reloading'),finish_reload);g.build()

    g=WeaponFunction('FireFromCamera','Camera trace preserves the source module\'s hitscan design. Resolve the existing enemy hit-region multiplier before applying damage. Shield/bounce upgrades extend this named damage path.')
    owner=g.cast(g.pure(COMPONENT,'GetOwner'),cls(PLAYER))
    camera=g.pure(GAME,'GetPlayerCameraManager',PlayerIndex=0)
    start=g.pure('/Script/Engine.PlayerCameraManager','GetCameraLocation',self=camera)
    rotation=g.pure('/Script/Engine.PlayerCameraManager','GetCameraRotation',self=camera)
    forward=g.pure(MATH,'GetForwardVector',InRot=rotation)
    end=g.op('Add_VectorVector',start,g.pure(MATH,'Multiply_VectorFloat',A=forward,B=g.get('Range')))
    ray=g.do(SYS,'LineTraceSingle',Start=start,End=end,TraceChannel='TraceTypeQuery1',bTraceComplex=False,bIgnoreSelf=True,DrawDebugType='None')
    hit=g.pure(GAME,'BreakHitResult',Hit=ray.out('OutHit'))
    victim=hit.out('HitActor')
    controller=g.pure(PAWN,'GetController',self=owner)
    damage=g.op('Multiply_DoubleDouble',g.get('Damage'),g.get('Damage Multiplier'))
    def apply(multiplier):
        g.do(GAME,'ApplyDamage',DamagedActor=victim,BaseDamage=g.op('Multiply_DoubleDouble',damage,multiplier),EventInstigator=controller,DamageCauser=owner)
    def hit_enemy():
        enemy=g.cast(victim,cls(ENEMY))
        multiplier=g.call('GetHitMultiplier',enemy,cls(ENEMY),HitComponent=hit.out('HitComponent')).out('Multiplier')
        apply(multiplier)
    def hit_anything():
        is_enemy=g.pure(MATH,'ClassIsChildOf',TestClass=g.pure(GAME,'GetObjectClass',Object=victim),ParentClass=cls(ENEMY))
        g.if_(is_enemy,hit_enemy,lambda:apply(1))
    g.if_(g.valid(victim),hit_anything);g.build()

    # Wire the source's empty component tick node, preserving both original
    # Event Graph nodes. Do not introduce a duplicate ReceiveTick event.
    event=next(g for g in before['graphs'] if g['name']=='EventGraph')
    tick=next(n for n in event['nodes'] if n['title']=='Event Tick')
    run('graph',MASTER,graph='EventGraph',clear=False,nodes=[
        dict(id='Continue finite burst or held automatic fire',kind='call',function='UpdateFiring',x=400,y=200),
        dict(id='Alpha component ammunition extension',kind='comment',text='Alpha: source component weapon and presentation retained. StartFiring / StopFiring / BeginReload are called by the owning character. Editable ammunition and cadence live in Class Defaults.',x=-200,y=-120,w=1800,h=130),
    ],links=[[tick['id'],'then','Continue finite burst or held automatic fire','execute']])
    run('defaults',MASTER,props={'PrimaryComponentTick':'(bCanEverTick=True,bStartWithTickEnabled=True)','Damage':'40'})
    for asset,values in [
        ('/Game/_Project/Props/Weapons/BP_SKM_Pistol',{'Damage':'40','Magazine Capacity':'18','Magazine Ammo':'18','Reserve Ammo':'180','Base Shot Interval':'0.24','Base Reload Seconds':'1.5','Fire Mode':'0'}),
        ('/Game/_Project/Props/Weapons/BP_KA47_X',{'Damage':'24','Magazine Capacity':'40','Magazine Ammo':'40','Reserve Ammo':'400','Base Shot Interval':'0.1','Base Reload Seconds':'2','Fire Mode':'2'}),
    ]:
        run('defaults',asset,props=values)
    for asset in [MASTER,'/Game/_Project/Props/Weapons/BP_SKM_Pistol','/Game/_Project/Props/Weapons/BP_KA47_X']:
        p=ROOT/'Content'/(asset.removeprefix('/Game/')+'.uasset');p.chmod(p.stat().st_mode|0o200)
        assert unreal.EditorAssetLibrary.save_asset(asset,only_if_is_dirty=False)
    (ROOT/'Saved/Alpha/component-weapon-extension.json').write_text(json.dumps(dict(
        original_master_variables_retained=[v['name'] for v in before['variables']],
        original_event_nodes_retained=[n['id'] for n in event['nodes']],
        added_functions=FUNCTIONS,runtime_acceptance='pending'),indent=2))


build()
