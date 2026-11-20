"""Extend the component weapon's damage path with bounded ricochet and piercing.

Enemy damage, shield break, death and reward callbacks remain authoritative.
No secondary projectile is spawned; one synchronous chain owns its visited set.
"""
import json,sys
from pathlib import Path
import unreal
ROOT=Path(unreal.Paths.project_dir()).resolve();sys.path.insert(0,str(ROOT/'Tools/GroupB'))
from graph import Graph,run,cls,param,signature,ACT,PAWN,SYS,GAME,MATH,ARRAY
MASTER='/Game/_Project/Props/Weapons/BP_WeaponMaster';PLAYER='/Game/Variant_Shooter/Blueprints/BP_ShooterCharacter'
ENEMY='/Game/GroupB/Enemies/BP_EnemyBase';SHIELD='/Game/GroupB/Enemies/BP_RiotShield'
COMP='/Script/Engine.ActorComponent';PRIMITIVE='/Script/Engine.PrimitiveComponent';SCENE='/Script/Engine.SceneComponent'
VECTOR='/Script/CoreUObject.Vector'
def var(name,typ='float',value=0,subtype='',container=''):
 run('var',MASTER,name=name,type=typ,default=str(value),subtype=subtype,container=container,category='Alpha | Damage Chain')
def both(g,a,b):return g.op('BooleanAND',a,b)
def negate(g,a):return g.pure(MATH,'Not_PreBool',A=a)
def eq(g,a,b):return g.op('EqualEqual_IntInt',a,b)
def same(g,a,b):return g.op('EqualEqual_ObjectObject',a,b)
def greater(g,a,b):return g.op('Greater_DoubleDouble',a,b)
def is_class(g,obj,path):return g.pure(MATH,'ClassIsChildOf',TestClass=g.pure(GAME,'GetObjectClass',Object=obj),ParentClass=cls(path))
def add_unique(g,array,value):return g.do(ARRAY,'Array_AddUnique',TargetArray=g.get(array),NewItem=value)
def body_damage(g,enemy,amount,owner):
 g.do(GAME,'ApplyDamage',DamagedActor=enemy,BaseDamage=amount,EventInstigator=g.pure(PAWN,'GetController',self=owner),DamageCauser=owner)
def describe(g,text):g.node('comment',text=text,x=-400,y=-440,w=2400,h=150)

def main():
 original=run('inspect',MASTER)
 baseline=ROOT/'Saved/Alpha/damage-chain-before.json'
 if 'ResolveProjectileHit' in [g['name'] for g in original['graphs']]:
  assert not (ROOT/'Saved/Alpha/damage-chain-authoring.json').exists() and baseline.exists(), 'Completed migration cannot overwrite later team edits.'
  original=json.loads(baseline.read_text())
 else:baseline.write_text(json.dumps(original))
 for name in ['HitBodyDamage','HitShieldAbsorbed','ChainDamage','ChainPierce','ChainFalloff','NextTargetDistance']:var(name)
 for name in ['HitWasBody','ChainCanContinue','TraceReachesCandidate']:var(name,'bool','false')
 var('ChainBounceCount','int',0)
 for name,path in [('ResolvedHitEnemy',ENEMY),('NextTargetActor',''),('ChainPlayer',PLAYER),('NextTargetComponent','component')]:
  var(name,'object','None',PRIMITIVE if path=='component' else cls(path) if path else ACT)
 for name in ['ChainOrigin','NextTargetPoint']:var(name,'struct','(X=0,Y=0,Z=0)',VECTOR)
 for name in ['ChainVisitedEnemies','ChainTraceIgnored']:var(name,'object','()',ACT,'array')
 signature(MASTER,'ApplyAlphaHit',[param('HitActor','object',ACT),param('HitComponent','object',PRIMITIVE),param('HitDamage'),param('UseRegion','bool')],[param('Enemy','object',cls(ENEMY)),param('BodyHit','bool')])
 signature(MASTER,'RememberChainEnemy',[param('Enemy','object',cls(ENEMY))])
 signature(MASTER,'FindNextRicochetTarget')
 signature(MASTER,'ResolveProjectileHit',[param('HitActor','object',ACT),param('HitComponent','object',PRIMITIVE),param('ImpactPoint','struct',VECTOR),param('ShotDamage')])

 g=Graph(MASTER,'ApplyAlphaHit');g.set('ResolvedHitEnemy','None');g.set('HitWasBody',False);g.set('HitBodyDamage',0);g.set('HitShieldAbsorbed',0)
 owner=g.cast(g.pure(COMP,'GetOwner'),cls(PLAYER))
 def hit_body():
  enemy=g.cast(g.inp('HitActor'),cls(ENEMY));g.set('ResolvedHitEnemy',enemy)
  def alive():
   g.set('HitWasBody',True);g.set('HitBodyDamage',g.inp('HitDamage'))
   def region():
    multiplier=g.call('GetHitMultiplier',enemy,cls(ENEMY),HitComponent=g.inp('HitComponent')).out('Multiplier')
    g.set('HitBodyDamage',g.op('Multiply_DoubleDouble',g.inp('HitDamage'),multiplier))
   g.if_(g.inp('UseRegion'),region);body_damage(g,enemy,g.get('HitBodyDamage'),owner)
  g.if_(both(g,negate(g,g.get('Dead',enemy,cls(ENEMY))),greater(g,g.get('Health',enemy,cls(ENEMY)),0)),alive)
 def hit_shield():
  shield=g.cast(g.inp('HitActor'),cls(SHIELD));enemy=g.get('Tank',shield,cls(SHIELD))
  def valid_tank():
   g.set('ResolvedHitEnemy',enemy)
   def alive():
    remaining=g.pure(MATH,'FMax',A=g.get('ShieldHealth',shield,cls(SHIELD)),B=0)
    budget=g.op('Multiply_DoubleDouble',g.inp('HitDamage'),g.op('Subtract_DoubleDouble',g.pure(SYS,'MakeLiteralDouble',Value=1),g.get('ChainPierce')))
    g.set('HitShieldAbsorbed',g.pure(MATH,'FMin',A=remaining,B=budget))
    g.set('HitBodyDamage',g.op('Subtract_DoubleDouble',g.inp('HitDamage'),g.get('HitShieldAbsorbed')))
    # Capture both budgets before shield damage mutates its health.
    g.if_(greater(g,g.get('HitShieldAbsorbed'),0),lambda:body_damage(g,shield,g.get('HitShieldAbsorbed'),owner))
    g.if_(greater(g,g.get('HitBodyDamage'),0),lambda:body_damage(g,enemy,g.get('HitBodyDamage'),owner))
   g.if_(both(g,negate(g,g.get('Dead',enemy,cls(ENEMY))),greater(g,g.get('Health',enemy,cls(ENEMY)),0)),alive)
  g.if_(g.valid(enemy),valid_tank)
 def known_actor():g.if_(is_class(g,g.inp('HitActor'),ENEMY),hit_body,lambda:g.if_(is_class(g,g.inp('HitActor'),SHIELD),hit_shield,lambda:body_damage(g,g.inp('HitActor'),g.inp('HitDamage'),owner)))
 g.if_(both(g,g.valid(g.inp('HitActor')),greater(g,g.inp('HitDamage'),0)),known_actor)
 g.ret(Enemy=g.get('ResolvedHitEnemy'),BodyHit=g.get('HitWasBody'))
 describe(g,'One hit budget: body region applies only to direct enemy hits. Shield absorbs min(remaining health, damage * (1 - pierce)); all other damage reaches its tank with no head multiplier. Source ApplyDamage owns hurt, break and death callbacks.');g.build()

 g=Graph(MASTER,'RememberChainEnemy')
 def remember():
  add_unique(g,'ChainVisitedEnemies',g.inp('Enemy'));add_unique(g,'ChainTraceIgnored',g.inp('Enemy'))
  shield=g.get('ShieldActor',g.inp('Enemy'),cls(ENEMY))
  g.if_(g.valid(shield),lambda:add_unique(g,'ChainTraceIgnored',shield))
 g.if_(g.valid(g.inp('Enemy')),remember)
 describe(g,'Visit each enemy at most once. Ignore the visited enemy and its own shield when tracing away from that enemy; unvisited enemies and world geometry still block traces.');g.build()

 g=Graph(MASTER,'FindNextRicochetTarget');g.set('NextTargetActor','None');g.set('NextTargetComponent','None');g.set('NextTargetDistance',600.001)
 actors=g.do(GAME,'GetAllActorsOfClass',ActorClass=cls(ENEMY)).out('OutActors')
 def candidate(actor,index):
  enemy=g.cast(actor,cls(ENEMY))
  seen=g.pure(ARRAY,'Array_Contains',TargetArray=g.get('ChainVisitedEnemies'),ItemToFind=actor)
  alive=both(g,negate(g,seen),both(g,negate(g,g.get('Dead',enemy,cls(ENEMY))),greater(g,g.get('Health',enemy,cls(ENEMY)),0)))
  def consider():
   torso=g.get('TorsoHit',enemy,cls(ENEMY));point=g.pure(SCENE,'K2_GetComponentLocation',self=torso)
   distance=g.pure(MATH,'VSize',A=g.op('Subtract_VectorVector',point,g.get('ChainOrigin')))
   near=both(g,g.op('LessEqual_DoubleDouble',distance,600),g.op('Less_DoubleDouble',distance,g.get('NextTargetDistance')))
   def trace():
    g.set('TraceReachesCandidate',False)
    ray=g.do(SYS,'LineTraceSingle',Start=g.get('ChainOrigin'),End=point,TraceChannel='TraceTypeQuery1',bTraceComplex=False,ActorsToIgnore=g.get('ChainTraceIgnored'),bIgnoreSelf=True,DrawDebugType='None')
    hit=g.pure(GAME,'BreakHitResult',Hit=ray.out('OutHit'));victim=hit.out('HitActor')
    def shield_check():
     shield=g.cast(victim,cls(SHIELD));g.set('TraceReachesCandidate',same(g,g.get('Tank',shield,cls(SHIELD)),enemy))
    def blocked_hit():g.if_(same(g,victim,enemy),lambda:g.set('TraceReachesCandidate',True),lambda:g.if_(is_class(g,victim,SHIELD),shield_check))
    g.if_(g.valid(victim),blocked_hit)
    def select():
     g.set('NextTargetActor',victim);g.set('NextTargetComponent',hit.out('HitComponent'));g.set('NextTargetPoint',hit.out('ImpactPoint'));g.set('NextTargetDistance',distance)
    g.if_(g.get('TraceReachesCandidate'),select)
   g.if_(near,trace)
  g.if_(alive,consider)
 g.each(actors,candidate)
 describe(g,'Pick the nearest living, unvisited enemy within 600 cm with a visibility trace reaching its body or its own shield. Walls and other targets block that candidate. No candidate leaves the next actor empty.');g.build()

 g=Graph(MASTER,'ResolveProjectileHit')
 owner=g.cast(g.pure(COMP,'GetOwner'),cls(PLAYER));g.set('ChainPlayer',owner)
 g.do(ARRAY,'Array_Clear',TargetArray=g.get('ChainVisitedEnemies'));g.do(ARRAY,'Array_Clear',TargetArray=g.get('ChainTraceIgnored'));add_unique(g,'ChainTraceIgnored',owner)
 bounce=g.pure(MATH,'Clamp',Value=g.get('BounceLevel',owner,cls(PLAYER)),Min=0,Max=3);g.set('ChainBounceCount',bounce)
 pierce=g.get('PierceLevel',owner,cls(PLAYER));fraction=g.pure(SYS,'MakeLiteralDouble',Value=0)
 for level,value in [(1,.25),(2,.40),(3,.55)]:fraction=g.pure(MATH,'SelectFloat',A=value,B=fraction,bPickA=eq(g,pierce,level))
 g.set('ChainPierce',fraction);g.set('ChainFalloff',g.op('Add_DoubleDouble',g.pure(SYS,'MakeLiteralDouble',Value=.45),g.op('Multiply_DoubleDouble',g.get('ChainBounceCount'),.05)))
 g.set('ChainDamage',g.pure(MATH,'FMax',A=g.inp('ShotDamage'),B=0));g.set('ChainOrigin',g.inp('ImpactPoint'))
 initial=g.call('ApplyAlphaHit',HitActor=g.inp('HitActor'),HitComponent=g.inp('HitComponent'),HitDamage=g.get('ChainDamage'),UseRegion=True)
 g.set('ChainCanContinue',initial.out('BodyHit'));g.call('RememberChainEnemy',Enemy=initial.out('Enemy'))
 for hop in range(3):
  def advance():
   g.call('FindNextRicochetTarget');g.set('ChainCanContinue',g.valid(g.get('NextTargetActor')))
   def apply():
    g.set('ChainDamage',g.op('Multiply_DoubleDouble',g.get('ChainDamage'),g.get('ChainFalloff')))
    hit=g.call('ApplyAlphaHit',HitActor=g.get('NextTargetActor'),HitComponent=g.get('NextTargetComponent'),HitDamage=g.get('ChainDamage'),UseRegion=False)
    g.call('RememberChainEnemy',Enemy=hit.out('Enemy'));g.set('ChainOrigin',g.get('NextTargetPoint'))
   g.if_(g.get('ChainCanContinue'),apply)
  g.if_(both(g,g.get('ChainCanContinue'),g.op('Greater_IntInt',g.get('ChainBounceCount'),hop)),advance)
 describe(g,'One finite synchronous shot chain. Initial enemy body hit may start at most 1/2/3 additional hits. Each hop retains 50/55/60 percent of the previous base damage; the initial head multiplier is never inherited. A shield-first hit does not start ricochet.');g.build()

 # Only replace our Alpha-owned extension function. Source weapon nodes remain.
 g=Graph(MASTER,'FireFromCamera');camera=g.pure(GAME,'GetPlayerCameraManager',PlayerIndex=0)
 start=g.pure('/Script/Engine.PlayerCameraManager','GetCameraLocation',self=camera);rotation=g.pure('/Script/Engine.PlayerCameraManager','GetCameraRotation',self=camera)
 end=g.op('Add_VectorVector',start,g.pure(MATH,'Multiply_VectorFloat',A=g.pure(MATH,'GetForwardVector',InRot=rotation),B=g.get('Range')))
 ray=g.do(SYS,'LineTraceSingle',Start=start,End=end,TraceChannel='TraceTypeQuery1',bTraceComplex=False,bIgnoreSelf=True,DrawDebugType='None')
 hit=g.pure(GAME,'BreakHitResult',Hit=ray.out('OutHit'));damage=g.op('Multiply_DoubleDouble',g.get('Damage'),g.get('Damage Multiplier'))
 g.if_(g.valid(hit.out('HitActor')),lambda:g.call('ResolveProjectileHit',HitActor=hit.out('HitActor'),HitComponent=hit.out('HitComponent'),ImpactPoint=hit.out('ImpactPoint'),ShotDamage=damage))
 describe(g,'Source component weapon camera hitscan enters one named Alpha damage chain. Magazine, fire cadence, source presentation and inventory remain in their existing functions.');g.build()
 current=run('inspect',MASTER)
 for old in original['graphs']:
  if old['name']=='FireFromCamera':continue
  updated=next(g for g in current['graphs'] if g['name']==old['name'])
  assert {n['id'] for n in old['nodes']}.issubset({n['id'] for n in updated['nodes']})
 file=ROOT/'Content'/(MASTER.removeprefix('/Game/')+'.uasset');file.chmod(file.stat().st_mode|0o200)
 assert unreal.EditorAssetLibrary.save_asset(MASTER,only_if_is_dirty=False)
 (ROOT/'Saved/Alpha/damage-chain-authoring.json').write_text(json.dumps(dict(source_graphs_retained=True,alpha_owned_function_revised='FireFromCamera',runtime_acceptance='pending'),indent=2))
main()
