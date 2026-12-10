from common import *
from blueprint_patches import after_node
E='/Game/GroupB/Enemies/BP_EnemyBase';SH='/Game/GroupB/Enemies/BP_RiotShield';COMP='/Script/Engine.ActorComponent'
def kind(g,obj,bp):return g.pure(MATH,'ClassIsChildOf',TestClass=g.pure(GAME,'GetObjectClass',Object=obj),ParentClass=cls(bp))
def gi(g):return g.cast(g.pure(GAME,'GetGameInstance'),cls(G))
def inc(g,s,n,x):g.set(n,add(g,g.get(n,s,cls(G)),x),s,cls(G))
def inci(g,s,n,x=1):g.set(n,g.op('Add_IntInt',g.get(n,s,cls(G)),x),s,cls(G))
for n in ['CampaignHealthBefore','CampaignShieldBefore','CampaignBodyActual','CampaignShieldActual']:v(W,n,'float',0)
v(W,'CampaignHitEnemy','object','None',cls(E));v(W,'CampaignHitShield','object','None',cls(SH));v(W,'CampaignHitDirect');v(W,'CampaignHitHead')
signature(W,'CaptureCampaignHit',[param('Actor','object',ACT),param('Component','object','/Script/Engine.PrimitiveComponent'),param('Direct','bool')]);signature(W,'RecordCampaignHit');signature(W,'RecordCampaignShot')
g=Graph(W,'CaptureCampaignHit');g.set('CampaignHitEnemy','None');g.set('CampaignHitShield','None');g.set('CampaignHealthBefore',0);g.set('CampaignShieldBefore',0);g.set('CampaignHitDirect',False);g.set('CampaignHitHead',False)
def enemy():
 e=g.cast(g.inp('Actor'),cls(E));g.set('CampaignHitEnemy',e);g.set('CampaignHealthBefore',g.pure(MATH,'FMax',A=0,B=g.get('Health',e,cls(E))))
 g.set('CampaignHitDirect',g.inp('Direct'));g.set('CampaignHitHead',g.op('EqualEqual_ObjectObject',g.inp('Component'),g.get('HeadHit',e,cls(E))))
def shield():
 sh=g.cast(g.inp('Actor'),cls(SH));e=g.get('Tank',sh,cls(SH));g.set('CampaignHitShield',sh);g.set('CampaignHitEnemy',e);g.set('CampaignShieldBefore',g.pure(MATH,'FMax',A=0,B=g.get('ShieldHealth',sh,cls(SH))))
 g.if_(g.valid(e),lambda:g.set('CampaignHealthBefore',g.pure(MATH,'FMax',A=0,B=g.get('Health',e,cls(E)))))
g.if_(g.valid(g.inp('Actor')),lambda:g.if_(kind(g,g.inp('Actor'),E),enemy,lambda:g.if_(kind(g,g.inp('Actor'),SH),shield)));g.build()
g=Graph(W,'RecordCampaignHit');s=gi(g)
def record():
 g.set('CampaignBodyActual',g.get('CampaignHealthBefore'));g.set('CampaignShieldActual',g.get('CampaignShieldBefore'));e=g.get('CampaignHitEnemy');sh=g.get('CampaignHitShield')
 g.if_(g.valid(e),lambda:g.set('CampaignBodyActual',g.pure(MATH,'FClamp',Value=sub(g,g.get('CampaignHealthBefore'),g.get('Health',e,cls(E))),Min=0,Max=g.get('CampaignHealthBefore'))))
 g.if_(g.valid(sh),lambda:g.set('CampaignShieldActual',g.pure(MATH,'FClamp',Value=sub(g,g.get('CampaignShieldBefore'),g.get('ShieldHealth',sh,cls(SH))),Min=0,Max=g.get('CampaignShieldBefore'))))
 inc(g,s,'BodyDamage',g.get('CampaignBodyActual'));inc(g,s,'ShieldDamage',g.get('CampaignShieldActual'))
 for short,bp,k in WEAPONS:g.if_(g.op('EqualEqual_ByteByte',g.get('Weapon Class'),k),lambda short=short:inc(g,s,'Damage'+short,add(g,g.get('CampaignBodyActual'),g.get('CampaignShieldActual'))))
 def region():
  inci(g,s,'ConfirmedHits');g.if_(g.get('CampaignHitHead'),lambda:inci(g,s,'HeadHits'))
 g.if_(both(g,g.get('CampaignHitDirect'),g.op('Greater_DoubleDouble',g.get('CampaignBodyActual'),0)),region)
g.if_(g.get('StatsEnabled',s,cls(G)),record);g.build()
g=Graph(W,'RecordCampaignShot');s=gi(g);g.if_(g.get('StatsEnabled',s,cls(G)),lambda:inci(g,s,'ShotsFired'));g.build()
old=inspect_graph(W,'ApplyAlphaHit')
if not any(n.get('function')=='CaptureCampaignHit' for n in old['nodes']):prefix(W,'ApplyAlphaHit',lambda g:g.call('CaptureCampaignHit',Actor=g.inp('HitActor'),Component=g.inp('HitComponent'),Direct=g.inp('UseRegion')))
old=inspect_graph(W,'ApplyAlphaHit')
if not any(n.get('function')=='RecordCampaignHit' for n in old['nodes']):
 result=next(n for n in old['nodes'] if n['node_class']=='K2Node_FunctionResult');edges=[e for e in result['edges'] if e['direction']=='in' and e['pin']=='execute'];g=Graph(W,'ApplyAlphaHit');g.tail=[Pin(e['node'],e['other_pin']) for e in edges];g.call('RecordCampaignHit');g.links += [[p.node,p.name,result['id'],'execute'] for p in g.tail];g.build(clear=False)
# Hook the accepted-shot counter, not fire input (empty magazines and cooldown rejection count zero).
allgraphs=run('inspect',W)['graphs']
for graph in allgraphs:
 if any(n.get('function')=='RecordCampaignShot' for n in graph['nodes']):continue
 for n in graph['nodes']:
  if n['node_class']=='K2Node_VariableSet' and n['title']=='Set Shots Fired':after_node(W,graph['name'],n,lambda g:g.call('RecordCampaignShot'))
compile_save(W)
# Damage received is captured immediately around the authoritative player health write.
v(P,'CampaignHPBefore','float',0);signature(P,'RecordCampaignInjury')
g=Graph(P,'RecordCampaignInjury');s=gi(g);amount=g.pure(MATH,'FClamp',Value=sub(g,g.get('CampaignHPBefore'),g.get('Current HP')),Min=0,Max=g.get('CampaignHPBefore'))
g.if_(g.get('StatsEnabled',s,cls(G)),lambda:inc(g,s,'DamageTaken',amount));g.build()
old=inspect_graph(P,'EventGraph')
if not any(n.get('function')=='RecordCampaignInjury' for n in old['nodes']):
 ev=next(n for n in old['nodes'] if n['title']=='Event AnyDamage');after_node(P,'EventGraph',ev,lambda g:g.set('CampaignHPBefore',g.pure(MATH,'FMax',A=0,B=g.get('Current HP'))))
 hp=next(n for n in old['nodes'] if n['id']=='5AD1481D4ED9AAEF19E9B8AC1F9B394F');after_node(P,'EventGraph',hp,lambda g:g.call('RecordCampaignInjury'))
compile_save(P)
