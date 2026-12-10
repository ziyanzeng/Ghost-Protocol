"""Drive Niagara's actual sprite-scale parameters, not only component scale."""
from shop_common import *
from blueprint_patches import save
SC='/Script/Engine.SceneComponent';PR='/Script/Engine.PrimitiveComponent';NC='/Script/Niagara.NiagaraComponent';NL='/Script/Niagara.NiagaraFunctionLibrary';COMP='/Script/Engine.ActorComponent'
var(W,'AlphaMuzzleParticleScale','float',.035)
run('defaults','/Game/_Project/Props/Weapons/BP_MachineGun',props={'AlphaMuzzleParticleScale':'.035'})
run('defaults','/Game/_Project/Props/Weapons/BP_Shotgun',props={'AlphaMuzzleParticleScale':'.055','AlphaNiagaraMuzzle':'/Game/NiagaraExamples/FX_Weapons/MuzzleFlashes/NS_MuzzleFlash'})
g=Graph(W,'PlayAlphaNiagaraMuzzle')
component=g.do(NL,'SpawnSystemAttached',SystemTemplate=g.get('AlphaNiagaraMuzzle'),AttachToComponent=g.self,AttachPointName='Muzzle',Location='(X=0,Y=0,Z=0)',Rotation='(Pitch=0,Yaw=0,Roll=0)',LocationType='KeepRelativeOffset',bAutoDestroy=True,bAutoActivate=False,PoolingMethod='AutoRelease',bPreCullCheck=False)
def configure():
 scale=g.get('AlphaNiagaraMuzzleScale');g.do(SC,'SetRelativeScale3D',self=component,NewScale3D=g.pure(MATH,'MakeVector',X=scale,Y=scale,Z=scale))
 def machine():
  # Epic example emitters use world-space sprite sizes driven by this User input.
  # Scaling the component alone leaves giant flame sprites and shell meshes.
  g.do(NC,'SetVariableFloat',self=component,InVariableName='User.Global Scale',InValue=g.get('AlphaMuzzleParticleScale'))
  g.do(NC,'SetVariableBool',self=component,InVariableName='User.Use Smoke',InValue=False)
  g.do(NC,'SetVariableBool',self=component,InVariableName='User.Use Bullet Shell',InValue=False)
  g.do(NC,'SetVariableBool',self=component,InVariableName='User.Use Flash Side',InValue=False)
  g.do(NC,'SetVariableBool',self=component,InVariableName='User.Use Sparks',InValue=False)
 g.if_(g.op('BooleanOR',g.op('EqualEqual_ByteByte',g.get('Weapon Class'),4),g.op('EqualEqual_ByteByte',g.get('Weapon Class'),3)),machine)
 g.do(PR,'SetFirstPersonPrimitiveType',self=component,Value='FirstPerson');g.do(COMP,'Activate',self=component,bReset=True)
g.if_(g.valid(component),configure);g.build()
for bp in [W,'/Game/_Project/Props/Weapons/BP_MachineGun','/Game/_Project/Props/Weapons/BP_Shotgun']:save(bp)
(ROOT/'Saved/Presentation/muzzle-particles-authoring.json').write_text(json.dumps({a:run('compile',a) for a in [W,'/Game/_Project/Props/Weapons/BP_MachineGun']},indent=2))
