"""Per-weapon ADS timing, angular accuracy and recoil; retain source weapon rules."""
from shop_common import *
from blueprint_patches import prefix,inspect_graph,save
CTRL='/Script/Engine.Controller';COMP='/Script/Engine.ActorComponent'
for n,v in [('AlphaHipSpreadScale',10),('AlphaADSSpreadScale',1),('AlphaHipRecoilScale',1),('AlphaADSRecoilScale',.72),('AlphaShotSpreadScale',1),('AlphaEffectiveSpreadDegrees',0)]:var(W,n,'float',v)
var(P,'AlphaEffectiveShotRecoilMultiplier','float',1)
profiles={
 'BP_SKM_Pistol':dict(AlphaAimInSeconds=.12,AlphaAimOutSeconds=.10,AlphaHipSpreadScale=5,AlphaADSSpreadScale=1,AlphaHipRecoilScale=1,AlphaADSRecoilScale=.75),
 'BP_KA47_X':dict(AlphaAimPoint='(X=0,Y=-4.6,Z=12.55)',AlphaAimInSeconds=.24,AlphaAimOutSeconds=.16,AlphaHipSpreadScale=10,AlphaADSSpreadScale=1,AlphaHipRecoilScale=1,AlphaADSRecoilScale=.72),
 'BP_Shotgun':dict(AlphaAimPoint='(X=0,Y=-1,Z=7.5)',AlphaAimInSeconds=.24,AlphaAimOutSeconds=.16,AlphaHipSpreadScale=1.35,AlphaADSSpreadScale=.9,AlphaHipRecoilScale=1,AlphaADSRecoilScale=.8),
 'BP_MachineGun':dict(AlphaAimPoint='(X=0,Y=.3,Z=11.08)',AlphaAimInSeconds=.42,AlphaAimOutSeconds=.25,AlphaHipSpreadScale=22,AlphaADSSpreadScale=1.4,AlphaHipRecoilScale=1.3,AlphaADSRecoilScale=.5),
}
for name,props in profiles.items():run('defaults','/Game/_Project/Props/Weapons/'+name,props={k:str(v) for k,v in props.items()})
signature(W,'UpdateAlphaAccuracy');g=Graph(W,'UpdateAlphaAccuracy');p=g.cast(g.pure(COMP,'GetOwner'),cls(P))
g.set('AlphaShotSpreadScale',g.pure(MATH,'Lerp',A=g.get('AlphaHipSpreadScale'),B=g.get('AlphaADSSpreadScale'),Alpha=g.pure(MATH,'FClamp',Value=g.get('AlphaAimAmount',p,cls(P)),Min=0,Max=1)));g.build()
g=Graph(W,'PrepareAlphaShotAim');g.call('UpdateAlphaAccuracy');p=g.cast(g.pure(COMP,'GetOwner'),cls(P));pc=g.pure(PAWN,'GetController',self=p)
g.set('AlphaShotAimDirection',g.pure(MATH,'GetForwardVector',InRot=g.pure(CTRL,'GetControlRotation',self=pc)))
base=at(g,g.get('AlphaRecoilSpreadByMode'),g.pure(MATH,'Clamp',Value=g.get('Fire Mode'),Min=0,Max=2))
g.set('AlphaEffectiveSpreadDegrees',g.op('Multiply_DoubleDouble',base,g.get('AlphaShotSpreadScale')))
g.set('AlphaShotSpreadDirection',g.pure(MATH,'RandomUnitVectorInConeInDegreesFromStream',Stream=g.get('AlphaSpreadStream'),ConeDir=g.get('AlphaShotAimDirection'),ConeHalfAngleInDegrees=g.get('AlphaEffectiveSpreadDegrees')));g.build()
# Shotgun retains eight independent pellet draws, range falloff and one ammo/recoil event.
if not any(n.get('function')=='UpdateAlphaAccuracy' for n in inspect_graph(W,'FireAlphaPellets')['nodes']):prefix(W,'FireAlphaPellets',lambda g:g.call('UpdateAlphaAccuracy'))
old=inspect_graph(W,'TraceAlphaPellet');cone=next(n for n in old['nodes'] if 'RandomUnitVectorInCone' in n.get('function',''))
# Snapshot one random direction per pellet; all consumers use that same ray.
var(W,'AlphaLastPelletDirection','struct','(X=1,Y=0,Z=0)','/Script/CoreUObject.Vector')
if not any(n['title']=='Set AlphaLastPelletDirection' for n in old['nodes']):
 def pellet_direction(g):
  g.set('AlphaEffectiveSpreadDegrees',g.op('Multiply_DoubleDouble',g.get('PelletSpreadDegrees'),g.get('AlphaShotSpreadScale')))
  g.set('AlphaLastPelletDirection',g.pure(MATH,'RandomUnitVectorInConeInDegreesFromStream',Stream=g.get('AlphaSpreadStream'),ConeDir=g.inp('Direction'),ConeHalfAngleInDegrees=g.get('AlphaEffectiveSpreadDegrees')))
 prefix(W,'TraceAlphaPellet',pellet_direction)
 g=Graph(W,'TraceAlphaPellet');g.tail=[];direction=g.get('AlphaLastPelletDirection')
 g.links += [[direction.node,direction.name,e['node'],e['other_pin']] for e in cone['edges'] if e['direction']=='out']
 g.build(clear=False)
signature(P,'ComputeAlphaShotRecoilScale',[param('Weapon','object',cls(W))]);g=Graph(P,'ComputeAlphaShotRecoilScale');w=g.inp('Weapon');g.set('AlphaEffectiveShotRecoilMultiplier',g.get('AlphaRecoilMultiplier'))
g.if_(g.valid(w),lambda:g.set('AlphaEffectiveShotRecoilMultiplier',g.op('Multiply_DoubleDouble',g.get('AlphaRecoilMultiplier'),g.pure(MATH,'Lerp',A=g.get('AlphaHipRecoilScale',w,cls(W)),B=g.get('AlphaADSRecoilScale',w,cls(W)),Alpha=g.pure(MATH,'FClamp',Value=g.get('AlphaAimAmount'),Min=0,Max=1)))));g.build()
old=inspect_graph(P,'ApplyAlphaShotRecoil');g=Graph(P,'ApplyAlphaShotRecoil');g.tail=[]
for n in old['nodes']:
 if n['node_class']=='K2Node_VariableGet' and n['title']=='Get AlphaRecoilMultiplier':
  value=g.get('AlphaEffectiveShotRecoilMultiplier');g.links += [[value.node,value.name,e['node'],e['other_pin']] for e in n['edges'] if e['direction']=='out' and e['pin']=='AlphaRecoilMultiplier']
g.build(clear=False)
if not any(n.get('function')=='ComputeAlphaShotRecoilScale' for n in old['nodes']):prefix(P,'ApplyAlphaShotRecoil',lambda g:g.call('ComputeAlphaShotRecoilScale',Weapon=g.inp('Weapon')))
assets=[W,P]+['/Game/_Project/Props/Weapons/'+n for n in profiles]
report={a:run('compile',a) for a in assets}
for a in assets:save(a)
(ROOT/'Saved/Presentation/aim-profiles-authoring.json').write_text(json.dumps(dict(profiles=profiles,compilation=report),indent=2))
