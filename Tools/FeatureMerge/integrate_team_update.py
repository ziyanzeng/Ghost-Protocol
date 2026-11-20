"""One-time guarded merge of Weapons_System 33fd007 into alpha c2fc79f.

Run only in test/feature-merge with GroupBEditor loaded. Saved Blueprints own
runtime behavior. Original source helper nodes remain; compatibility entries
replace unsafe instantaneous ammo mutations with the existing component API.
"""
import json,re,sys
from pathlib import Path
import unreal as u
ROOT=Path(u.Paths.project_dir()).resolve()
assert ROOT.name=='Ghost-Protocol-Feature-Merge', 'Use the isolated test checkout.'
sys.path[:0]=[str(ROOT/'Tools/GroupB'),str(ROOT/'Tools/Alpha')]
from graph import Graph,Pin,run,signature,param,cls,ACT,CHAR,GAME,MATH,SYS
from blueprint_patches import inspect_graph,after_node,append,prefix,save
FP='/Game/FirstPerson/Blueprints/BP_FirstPersonCharacter'
P='/Game/Variant_Shooter/Blueprints/BP_ShooterCharacter'
W='/Game/_Project/Props/Weapons/BP_WeaponMaster'
ENUM='/Game/_Project/Props/Weapons/Enum_WeaponClass.Enum_WeaponClass'
FM='/Game/_Project/Props/Weapons/Enum_FireMode.Enum_FireMode'
SCENE='/Script/Engine.SceneComponent'
COMP='/Script/Engine.ActorComponent'
assert 'RefreshTeamWeaponState' not in [g['name'] for g in run('inspect',P)['graphs']], 'Already integrated; preserve later edits.'
before={p:run('inspect',p) for p in [FP,P,W]}
def variable(bp,name,typ='int',default='0',subtype=''):
 run('var',bp,name=name,type=typ,default=default,subtype=subtype,category='Team Merge | Compatibility')
# Source parent movement, with the approved mouse multiplier restored.
for axis in ['X','Y']:variable(FP,'MouseSensitivity'+axis,'float','1')
mouse=next(n for n in inspect_graph(FP,'EventGraph')['nodes'] if n['title']=='EnhancedInputAction IA_MouseLook')
g=Graph(FP)
for axis in ['X','Y']:
 edge=next(e for e in mouse['edges'] if e['direction']=='out' and e['pin']=='ActionValue_'+axis)
 scaled=g.op('Multiply_DoubleDouble',Pin(mouse['id'],edge['pin']),g.get('MouseSensitivity'+axis))
 g.links.append([scaled.node,scaled.name,edge['node'],edge['other_pin']])
g.node('comment',text='Merge repair: retain Alpha mouse scaling once; source movement and double jump remain in this parent.',x=-600,y=-900,w=2200,h=150)
g.build(clear=False)
# The source contained two bindings to IA_Jump. Retain one Started event and
# route it through the teammate double-jump gate, then ground-jump otherwise.
run('graph',FP,graph='EventGraph',clear=False,nodes=[],remove_guids=['B31105B44251FE7B5438DE84E213AE82'],links=[
 ['0C13CF374DA39F25944296B3805E0374','Started','75C257F04A6B048246A4539B3723CE18','execute'],
 ['3CE7BD844FEE44842855D0A43D6C2BC6','then','F923268743B7B52D669FFB960CA79833','execute']])
# Bypass unfinished velocity experiment: its delayed write loses Y velocity.
# Keep those source nodes editable, but leave the tested XY dash / Z policy active.
run('graph',FP,graph='AttemptDash',clear=False,nodes=[],links=[
 ['7800DC8B40437C6E3F7C2BA4F1CB4CC4','then','DD7258113241E99C574499A7778DF119','execute']])
run('defaults',P,props={'MouseSensitivityX':'0.1','MouseSensitivityY':'0.1'})
# New enum labels are PISTOL=1, ASSAULT_RIFLE=2; the old alpha used reverse slots.
# Existing Q swap is symmetric between 1 and 2 and needs no graph replacement.
for name,slot in [('BP_SKM_Pistol','NewEnumerator1'),('BP_KA47_X','NewEnumerator2')]:
 run('defaults','/Game/_Project/Props/Weapons/'+name,props={'Weapon Class':slot})
variable(P,'Current Weapon Type','byte','NewEnumerator0',ENUM)
for name in ['CurrPistolAmmo','CurrArAmmo','CurrShotgunAmmo']:variable(P,name)
exports=json.loads((ROOT/'Tools/FeatureMerge/Source/team-weapon-functions-33fd007.json').read_text())
for name,text in exports.items():
 # Current Weapon Type was an upstream rename of Current Weapon Class. Resolve
 # by name here to avoid its old MemberGuid binding to the alpha legacy member.
 text=re.sub(r',?MemberGuid=[A-Fa-f0-9]{32}', '', text)
 run('import_function',P,graph=name,text=text)
# Authoritative state is still the retained component inventory, never a second
# mutable magazine on the character. The teammate fields are read-only mirrors.
signature(P,'RefreshTeamWeaponState')
g=Graph(P,'RefreshTeamWeaponState')
for name,slot in [('CurrPistolAmmo','NewEnumerator1'),('CurrArAmmo','NewEnumerator2')]:
 g.set(name,0)
 found=g.call('Get Weapon of Type',**{'Weapon Type':slot}).out('Current Weapon of Type')
 g.if_(g.valid(found),lambda n=name,w=found:g.set(n,g.get('Magazine Ammo',w,cls(W))))
g.set('CurrShotgunAmmo',0);g.set('Current Weapon Type','NewEnumerator0')
active=g.get('Active Weapon Component')
g.if_(g.valid(active),lambda:g.set('Current Weapon Type',g.get('Weapon Class',active,cls(W))))
g.node('comment',text='CurrPistolAmmo / CurrArAmmo and Current Weapon Type mirror the source component inventory. Do not debit these fields; TryFire and CompleteReload own ammunition.',x=-400,y=-450,w=2400,h=160)
g.build()
# Adapt source query and reload contracts, retaining their original nodes.
# No active path can execute the source PrintString or 16/30 instant refill.
g=Graph(P,'Ammo Manager');g.call('RefreshTeamWeaponState')
active=g.get('Active Weapon Component')
valid=g.op('BooleanAND',g.valid(active),g.op('EqualEqual_ByteByte',g.inp('Weapon Class'),g.get('Current Weapon Type')))
def ammo_status():
 can=g.op('BooleanAND',g.op('Greater_IntInt',g.get('Magazine Ammo',active,cls(W)),0),g.pure(MATH,'Not_PreBool',A=g.get('Reloading',active,cls(W))))
 can=g.op('BooleanAND',can,g.op('Greater_DoubleDouble',g.get('Current HP'),0))
 result=g.node('return',outputs=[param('Class','byte',ENUM),param('Can Shoot','bool')]);g.bind(result,{'Class':g.inp('Weapon Class'),'Can Shoot':can});g.exec(result);g.tail=[]
def unavailable():
 result=g.node('return',outputs=[param('Class','byte',ENUM),param('Can Shoot','bool')]);g.bind(result,{'Class':g.inp('Weapon Class'),'Can Shoot':False});g.exec(result);g.tail=[]
g.if_(valid,ammo_status,unavailable)
g.node('comment',text='Merge adapter: availability query only. Component TryFire owns damage, cadence and the single ammo debit. Original source prototype nodes are retained below but bypassed.',x=-600,y=-600,w=2600,h=160)
g.build(clear=False)
g=Graph(P,'Ammo Reload');g.call('RefreshTeamWeaponState');active=g.get('Active Weapon Component')
valid=g.op('BooleanAND',g.valid(active),g.op('EqualEqual_ByteByte',g.inp('Current Weapon'),g.get('Current Weapon Type')))
g.if_(valid,lambda:g.call('BeginReload',active,cls(W)))
g.node('comment',text='Merge adapter: timed reload on the equipped component, including finite reserve and upgrades. No instant refill and no source debug spam.',x=-600,y=-600,w=2400,h=140)
g.build(clear=False)
# Explicit weapon selection: 1 pistol, 2 rifle; no free grant of an unowned gun.
signature(P,'SelectTeamWeapon',[param('WeaponType','byte',ENUM)])
g=Graph(P,'SelectTeamWeapon')
found=g.call('Get Weapon of Type',**{'Weapon Type':g.inp('WeaponType')}).out('Current Weapon of Type')
active=g.get('Active Weapon Component')
def select():
 g.if_(g.valid(active),lambda:g.call('StopFiring',active,cls(W)))
 g.set('Active Weapon Component',found);g.set('Current Weapon Class',g.get('Weapon Class',found,cls(W)))
 g.set('Current Weapon ENUM',g.get('Weapon Name',found,cls(W)))
 g.call('RefreshTeamWeaponState');g.call('Set Weapon Visibility');g.call('SyncAlphaWeaponPresentation')
allowed=g.op('BooleanAND',g.valid(found),g.op('Greater_DoubleDouble',g.get('Current HP'),0))
g.if_(allowed,select);g.build()
g=Graph(P)
for key,slot in [('One','NewEnumerator1'),('Two','NewEnumerator2')]:
 g.key(key);g.call('SelectTeamWeapon',WeaponType=slot)
g.node('comment',text='Teammate numeric selection: 1 pistol / 2 rifle. Q keeps the Alpha swap action. Missing inventory slots do not grant weapons.',x=-600,y=-1000,w=2200,h=150)
g.build(clear=False)
# Mirror updates happen on the existing player tick and synchronously at equip.
prefix(P,'UpdateAlphaRecoil',lambda g:g.call('RefreshTeamWeaponState'))
append(P,'SwapComponentWeapon',lambda g:(g.call('RefreshTeamWeaponState'),g.call('Set Weapon Visibility')))
append(P,'InitializeAlphaRun',lambda g:g.call('RefreshTeamWeaponState'))
# Expose the teammate Semi/Full enum without breaking Alpha's third burst mode.
signature(W,'SetTeamFireMode',[param('Mode','byte',FM)])
g=Graph(W,'SetTeamFireMode');g.call('StopFiring')
g.set('Fire Mode',g.pure(MATH,'SelectInt',A=2,B=0,bPickA=g.op('EqualEqual_ByteByte',g.inp('Mode'),1)))
g.node('comment',text='Teammate enum adapter: Semi Auto -> Alpha single (0); Full Auto -> Alpha automatic (2). B still supports Alpha burst (1).',x=-400,y=-420,w=2300,h=140)
g.build()
report={}
for p in [FP,P,W,'/Game/_Project/Props/Weapons/BP_SKM_Pistol','/Game/_Project/Props/Weapons/BP_KA47_X']:
 report[p]=run('compile',p);save(p)
# Preserve all alpha shooter/weapon nodes and all copied upstream helper nodes.
for p in [P,W]:
 after=run('inspect',p)
 for old in before[p]['graphs']:
  new=next(g for g in after['graphs'] if g['name']==old['name'])
  assert {n['id'] for n in old['nodes']} <= {n['id'] for n in new['nodes']},(p,old['name'])
(ROOT/'Saved/FeatureMerge/integration.json').write_text(json.dumps({'passed':True,'compilation':report,'upstream':'33fd007','release_base':'c2fc79f','runtime_checks':'pending'},indent=2))
